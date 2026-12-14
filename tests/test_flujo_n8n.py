"""El archivo del flujo de n8n. Que el flujo funcione se comprueba a mano, importándolo en un n8n real."""

import json
from pathlib import Path

RAIZ = Path(__file__).parent.parent
FLUJO = json.loads((RAIZ / "n8n" / "flujo-triage.json").read_text(encoding="utf-8"))
NODOS = {nodo["name"]: nodo for nodo in FLUJO["nodes"]}


def siguientes(nombre):
    """Los nodos conectados a cada salida del nodo. El IF tiene dos: verdadero y falso."""
    return [[conexion["node"] for conexion in salida] for salida in FLUJO["connections"][nombre]["main"]]


def test_el_flujo_tiene_los_nodos_de_la_spec_en_orden():
    assert {nombre: nodo["type"].removeprefix("n8n-nodes-base.") for nombre, nodo in NODOS.items()} == {
        "Recibir el aviso": "webhook",
        "Pedir el triage": "httpRequest",
        "¿Urgencia alta?": "if",
        "Prioridad alta": "respondToWebhook",
        "Prioridad normal": "respondToWebhook",
    }
    assert siguientes("Recibir el aviso") == [["Pedir el triage"]]
    assert siguientes("Pedir el triage") == [["¿Urgencia alta?"]]
    assert siguientes("¿Urgencia alta?") == [["Prioridad alta"], ["Prioridad normal"]]


def test_el_webhook_escucha_en_la_ruta_que_documenta_env_example():
    ruta = NODOS["Recibir el aviso"]["parameters"]["path"]
    assert f"/webhook/{ruta}." in (RAIZ / ".env.example").read_text(encoding="utf-8")


def test_el_flujo_no_guarda_direcciones_credenciales_ni_datos_de_una_instalacion():
    assert set(FLUJO) == {"name", "nodes", "connections", "settings"}  # Sin id, versión ni instanceId.
    assert not any({"credentials", "webhookId"} & set(nodo) for nodo in FLUJO["nodes"])
    assert "http://" not in json.dumps(FLUJO)
    assert "https://" not in json.dumps(FLUJO)
