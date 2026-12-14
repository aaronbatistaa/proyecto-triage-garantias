"""Un servicio se cae con el portal en uso y después vuelve. Nadie pierde trabajo y lo simulado se distingue."""

import socket
import subprocess
import sys

import httpx2
import pytest
from portal import RAIZ, VALIDO

from app import reglas


def apagar_claude(claude, ollama, monkeypatch):
    claude.apagar()


def cortar_a_claude(claude, ollama, monkeypatch):
    claude.se_corta = True


def quitar_la_clave(claude, ollama, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")


def apagar_ollama(claude, ollama, monkeypatch):
    ollama.apagar()


def cortar_a_ollama(claude, ollama, monkeypatch):
    ollama.se_corta = True


@pytest.mark.parametrize("caer", [apagar_claude, cortar_a_claude, quitar_la_clave, apagar_ollama, cortar_a_ollama])
def test_un_servicio_de_ia_se_cae_y_vuelve(portal, claude_http, ollama, monkeypatch, caer):
    antes = portal.esperar_sugerencia(portal.crear()["id"])
    assert antes["triage_origen"] == "claude"

    caer(claude_http, ollama, monkeypatch)

    # Un reclamo nuevo recibe una sugerencia simulada, que se identifica como tal.
    durante = portal.esperar_sugerencia(portal.crear(descripcion="Me cobraron dos veces")["id"])
    assert (durante["triage_origen"], durante["area"]) == ("simulado", "Facturación")
    assert durante["recomendacion_ia"].startswith("[Simulado]")

    # El reclamo que ya tenía la de Claude la conserva.
    assert portal.pedir_triage(antes["id"]) == {
        "reclamo": reglas.sin_identidad(antes),
        "aviso": "Claude no está disponible. Se conservó la sugerencia anterior.",
    }

    # Se sigue trabajando con normalidad.
    decidido = portal.editar(durante["id"], asignado_a="Luis Gómez", recomendacion_final="Devolver el cobro")

    claude_http.encender()
    ollama.encender()
    claude_http.se_corta = ollama.se_corta = False
    monkeypatch.setenv("ANTHROPIC_API_KEY", "clave-falsa")

    # Al volver el servicio, repetir el triage cambia la sugerencia, no lo que decidió la persona.
    claude_http.sugerencia = {"area": "Facturación", "recomendacion": "Anular el segundo cobro"}
    despues = portal.pedir_triage(durante["id"])
    assert despues["aviso"] is None
    assert despues["reclamo"] == reglas.sin_identidad(decidido) | {
        "recomendacion_ia": "Anular el segundo cobro",
        "politica_citada": despues["reclamo"]["politica_citada"],
        "triage_origen": "claude",
        "updated_at": despues["reclamo"]["updated_at"],
    }


def iniciar_la_app(enchufe):
    """La app en su propio proceso, para poder matarla. Hereda el puerto ya abierto, así que no hay que esperarla."""
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--fd", str(enchufe.fileno()), "--log-level", "warning"],
        cwd=RAIZ,
        pass_fds=[enchufe.fileno()],
    )


def test_si_la_app_se_cierra_durante_el_triage_el_reclamo_sigue_ahi(ollama, claude_http):
    claude_http.seguir.clear()
    with socket.create_server(("127.0.0.1", 0)) as enchufe:
        http = httpx2.Client(base_url=f"http://127.0.0.1:{enchufe.getsockname()[1]}", timeout=20)
        proceso = iniciar_la_app(enchufe)
        try:
            creado = http.post("/api/reclamos", json=VALIDO).json()
            assert claude_http.pensando.wait(10)
        finally:
            proceso.kill()
            proceso.wait()
        claude_http.seguir.set()

        proceso = iniciar_la_app(enchufe)
        try:
            (guardado,) = http.get("/api/reclamos").json()
            assert (guardado["id"], guardado["estado"], guardado["triage_origen"]) == (creado["id"], "Pendiente", None)
            resultado = http.post(f"/api/reclamos/{creado['id']}/triage").json()
            assert resultado["reclamo"]["triage_origen"] == "claude"
        finally:
            proceso.kill()
            proceso.wait()
            http.close()


@pytest.mark.xfail(
    raises=httpx2.ReadTimeout,
    strict=True,
    reason="RN-25: cada triage ocupa uno de los 40 hilos de FastAPI; con 40 a la vez, la app deja de responder",
)
def test_rn25_crear_responde_aunque_haya_40_triages_en_curso(portal, claude_http):
    claude_http.seguir.clear()
    portal.http.timeout = 5  # Menos que los 10 s tras los que el Claude falso contesta solo.
    try:
        for _ in range(40):
            assert portal.http.post("/api/reclamos", json=VALIDO).status_code == 201
    except httpx2.ReadTimeout:
        pytest.fail("La app dejó de responder antes de tener 40 triages en curso")
    # Solo este pedido puede dar el fallo conocido.
    portal.http.post("/api/reclamos", json=VALIDO, timeout=1)
