"""Claude, Ollama y n8n falsos: servidores HTTP locales.

Las demás pruebas reemplazan las funciones de la app que salen a la red. Los recorridos no reemplazan ninguna: la app
usa su código real, con el SDK de Claude incluido, y solo cambian las direcciones a las que llama.
"""

import json
import re
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx2

FLUJO_N8N = Path(__file__).parents[2] / "n8n" / "flujo-triage.json"
APAGADO = "http://127.0.0.1:1"  # Nadie escucha en el puerto 1: la conexión se rechaza.


class Servicio:
    """Un servidor en un puerto libre. Cada subclase contesta un pedido con un código y un cuerpo JSON."""

    variable = ""  # La variable de entorno con la que la app lo encuentra.
    ruta = ""  # Lo que esa variable lleva después del puerto.

    def __init__(self, monkeypatch):
        self.monkeypatch = monkeypatch
        self.pedidos = []  # Los cuerpos recibidos, en orden.
        self.se_corta = False  # True: recibe el pedido, pero cierra la conexión sin responder.
        servicio = self

        class Manejador(BaseHTTPRequestHandler):
            def do_POST(self):
                pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                servicio.pedidos.append(pedido)
                codigo, cuerpo = servicio.contestar(self.path, pedido)
                if servicio.se_corta:
                    return
                datos = json.dumps(cuerpo).encode()
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def log_message(self, *args):
                pass

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.hilo = threading.Thread(target=self.servidor.serve_forever, kwargs={"poll_interval": 0.02})
        self.hilo.start()
        self.encender()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.servidor.server_port}{self.ruta}"

    def encender(self):
        self.monkeypatch.setenv(self.variable, self.url)

    def apagar(self):
        self.monkeypatch.setenv(self.variable, APAGADO)

    def cerrar(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.hilo.join()


class Ollama(Servicio):
    variable = "OLLAMA_URL"

    def contestar(self, ruta, pedido):
        """Un vector por texto con cuántas veces aparece cada palabra: los textos que las comparten se parecen."""
        if ruta != "/api/embed" or pedido["model"] != "bge-m3":
            return 404, {"error": "model not found"}
        conteos = [Counter(re.findall(r"\w+", texto.lower())) for texto in pedido["input"]]
        palabras = sorted(set().union(*conteos))
        return 200, {"embeddings": [[float(conteo[palabra]) for palabra in palabras] for conteo in conteos]}


class Claude(Servicio):
    variable = "ANTHROPIC_BASE_URL"

    def __init__(self, monkeypatch):
        self.sugerencia = {}  # Lo que una prueba quiere cambiar de la respuesta.
        self.seguir = threading.Event()  # Mientras no esté activo, Claude "piensa" y no contesta.
        self.seguir.set()
        self.pensando = threading.Event()  # Se activa cuando recibe una consulta.
        super().__init__(monkeypatch)

    def contestar(self, ruta, pedido):
        self.pensando.set()
        self.seguir.wait(10)
        if ruta != "/v1/messages":
            return 404, {"type": "error", "error": {"type": "not_found_error", "message": ruta}}
        caso = json.loads(pedido["messages"][0]["content"])
        sugerencia = {
            "area": "Hardware",
            "urgencia": "Media",
            "excluida": False,
            "politica_citada": caso["secciones"][0]["seccion"],  # Siempre una de las que recibió.
            "recomendacion": f"Revisar: {caso['descripcion']}",
        } | self.sugerencia
        return 200, {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": pedido["model"],
            "content": [{"type": "text", "text": json.dumps(sugerencia)}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }

    def cerrar(self):
        self.seguir.set()  # Si la prueba falló mientras Claude pensaba, no deja a nadie esperando.
        super().cerrar()


class N8n(Servicio):
    """Hace lo que dicen los nodos de n8n/flujo-triage.json, así que un error en el flujo también se nota."""

    variable = "N8N_WEBHOOK_URL"
    ruta = "/webhook/triage-reclamo"

    def __init__(self, monkeypatch):
        flujo = json.loads(FLUJO_N8N.read_text(encoding="utf-8"))
        self.nodos = {nodo["name"]: nodo for nodo in flujo["nodes"]}
        self.conexiones = flujo["connections"]
        self.hace_el_triage = True  # False: contesta 200, pero sin ejecutar el flujo.
        self.respuestas = []
        super().__init__(monkeypatch)

    def contestar(self, ruta, aviso):
        respuesta = self.ejecutar(ruta, aviso) if self.hace_el_triage else (200, {})
        self.respuestas.append(respuesta)
        return respuesta

    def ejecutar(self, ruta, aviso):
        [nodo] = [nodo for nodo in self.nodos.values() if nodo["type"].endswith(".webhook")]
        if ruta != f"/webhook/{nodo['parameters']['path']}":
            return 404, {"message": "webhook not registered"}
        datos, salida = {"body": aviso}, 0
        while True:
            siguiente = self.conexiones[nodo["name"]]["main"][salida][0]["node"]
            nodo, salida = self.nodos[siguiente], 0
            parametros = nodo["parameters"]
            match nodo["type"].removeprefix("n8n-nodes-base."):
                case "httpRequest":
                    respuesta = httpx2.request(parametros["method"], evaluar(parametros["url"], datos), timeout=20)
                    if not respuesta.is_success:
                        return 500, {"message": "Error in workflow"}
                    datos = respuesta.json()
                case "if":
                    [condicion] = parametros["conditions"]["conditions"]
                    salida = 0 if evaluar(condicion["leftValue"], datos) == condicion["rightValue"] else 1
                case "respondToWebhook":
                    cuerpo = json.loads(evaluar(parametros["responseBody"], datos))
                    return parametros["options"]["responseCode"], cuerpo


def evaluar(expresion, datos):
    """Resuelve una expresión de n8n: en "={{ $json.reclamo.id }}" pone el dato que está en esa ruta."""

    def buscar(coincidencia):
        valor = datos
        for clave in coincidencia[1].split("."):
            valor = valor[clave]
        return str(valor)

    assert expresion.startswith("=")
    return re.sub(r"\{\{ \$json\.([\w.]+) \}\}", buscar, expresion[1:])
