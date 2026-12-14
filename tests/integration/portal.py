"""La app en marcha y lo que una persona hace con ella."""

import socket
import threading
import time
from pathlib import Path

import httpx2
import uvicorn

from app.main import app

RAIZ = Path(__file__).parents[2]
VALIDO = {
    "cedula": "8-000-1001",
    "factura": "FN-10482",
    "serie": "LN14-48207",
    "descripcion": "La pantalla parpadea",
}


class Portal:
    """La app en marcha en un servidor real. Lo que hace una persona, lo hace por HTTP."""

    def __init__(self):
        self.abrir()

    def abrir(self):
        self.enchufe = socket.create_server(("127.0.0.1", 0))  # Ya acepta conexiones: no hay que esperar a uvicorn.
        self.url = f"http://127.0.0.1:{self.enchufe.getsockname()[1]}"
        self.http = httpx2.Client(base_url=self.url, timeout=10)
        self.servidor = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        self.hilo = threading.Thread(target=self.servidor.run, kwargs={"sockets": [self.enchufe]})
        self.hilo.start()

    def crear(self, **datos):
        respuesta = self.http.post("/api/reclamos", json=VALIDO | datos)
        assert respuesta.status_code == 201, respuesta.text
        return self.ver(respuesta.json()["id"])

    def ver(self, id):
        return self.http.get(f"/api/reclamos/{id}").json()

    def editar(self, id, **cambios):
        respuesta = self.http.patch(f"/api/reclamos/{id}", json=cambios)
        assert respuesta.status_code == 200, respuesta.text
        return respuesta.json()

    def pedir_triage(self, id):
        respuesta = self.http.post(f"/api/reclamos/{id}/triage")
        assert respuesta.status_code == 200, respuesta.text
        return respuesta.json()

    def metricas(self):
        return self.http.get("/api/metricas").json()

    def esperar_sugerencia(self, id):
        """Como la página: consulta el reclamo hasta que aparece su sugerencia."""
        limite = time.monotonic() + 10
        while (reclamo := self.ver(id))["triage_origen"] is None:
            assert time.monotonic() < limite, f"El reclamo {id} no recibió su sugerencia"
            time.sleep(0.02)
        return reclamo

    def cerrar(self):
        """uvicorn espera a que terminen los triages en segundo plano."""
        self.http.close()
        self.servidor.should_exit = True
        self.hilo.join(20)
        self.enchufe.close()

    def reiniciar(self):
        self.cerrar()
        self.abrir()
