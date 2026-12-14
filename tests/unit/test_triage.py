"""Las llamadas a Claude y a n8n, con la red sustituida. El flujo completo se prueba en tests/integration/test_flujo_triage.py."""

import json

import anthropic
import httpx2
import pytest

from app import reglas, triage

# La fixture `claude` reemplaza estas dos; aquí se guardan las reales para probarlas.
consultar_claude_real = triage.consultar_claude
avisar_n8n_real = triage.avisar_n8n

MENSAJE = {
    "descripcion": "La pantalla parpadea",
    "vigente": True,
    "secciones": [
        {"seccion": "Defectos cubiertos", "texto": "La garantía cubre los defectos."},
        {"seccion": "Facturación", "texto": "Los cobros duplicados se revisan."},
    ],
}


@pytest.fixture
def api_de_claude(monkeypatch):
    """El SDK real, con una clave falsa y sin red: `contestar` fija qué recibe y devuelve los pedidos que hizo."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "clave-falsa")
    Anthropic = anthropic.Anthropic

    def contestar(respuesta):
        pedidos = []

        def red(pedido):
            pedidos.append(pedido)
            if isinstance(respuesta, Exception):
                raise respuesta
            return respuesta

        cliente_http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(red))
        monkeypatch.setattr(anthropic, "Anthropic", lambda **opciones: Anthropic(**opciones, http_client=cliente_http))
        return pedidos

    return contestar


def mensaje_de_claude(texto, stop_reason="end_turn"):
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            # Claude puede razonar antes: el primer bloque no siempre es el texto.
            "content": [{"type": "thinking", "thinking": "", "signature": "x"}, {"type": "text", "text": texto}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    )


def test_consultar_claude_envia_las_instrucciones_los_datos_y_el_esquema(api_de_claude, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "modelo-de-prueba")
    pedidos = api_de_claude(mensaje_de_claude('{"area": "Hardware"}'))

    assert consultar_claude_real("Evalúa el reclamo", MENSAJE) == '{"area": "Hardware"}'

    [pedido] = pedidos
    cuerpo = json.loads(pedido.content)
    assert cuerpo["model"] == "modelo-de-prueba"
    assert cuerpo["system"] == "Evalúa el reclamo"
    [mensaje] = cuerpo["messages"]
    assert mensaje["role"] == "user"
    assert json.loads(mensaje["content"]) == MENSAJE
    assert cuerpo["output_config"]["effort"] == "low"
    esquema = cuerpo["output_config"]["format"]["schema"]
    # Claude solo puede citar una de las secciones que recibe.
    assert esquema["properties"]["politica_citada"]["enum"] == ["Defectos cubiertos", "Facturación"]
    assert set(esquema["required"]) == set(esquema["properties"])
    assert esquema["additionalProperties"] is False
    assert pedido.extensions["timeout"]["read"] == 40


def test_ca38_sin_clave_no_se_crea_el_cliente(monkeypatch):
    def no_crear(**opciones):
        pytest.fail("Se creó el cliente de Claude sin clave")

    monkeypatch.setattr(anthropic, "Anthropic", no_crear)
    with pytest.raises(reglas.FallaIA, match="ANTHROPIC_API_KEY"):
        consultar_claude_real("Evalúa el reclamo", MENSAJE)


@pytest.mark.parametrize(
    "respuesta",
    [
        pytest.param(httpx2.Response(529, json={"error": {"type": "overloaded_error"}}), id="error-de-la-api"),
        pytest.param(httpx2.ReadTimeout("tiempo agotado"), id="no-responde"),
        pytest.param(httpx2.ConnectError("sin conexión"), id="sin-conexion"),
        pytest.param(mensaje_de_claude("", "refusal"), id="rechazada"),
        pytest.param(mensaje_de_claude('{"area": "Hard', "max_tokens"), id="cortada"),
    ],
)
def test_ca38_una_falla_de_claude_lanza_fallaia_sin_reintentar(api_de_claude, respuesta):
    pedidos = api_de_claude(respuesta)
    with pytest.raises(reglas.FallaIA) as falla:
        consultar_claude_real("Evalúa el reclamo", MENSAJE)
    assert len(pedidos) == 1
    assert "clave-falsa" not in str(falla.value)


def mensaje_con_contenido(contenido):
    return httpx2.Response(200, json={"type": "message", "stop_reason": "end_turn", "content": contenido})


@pytest.mark.parametrize(
    "respuesta",
    [
        pytest.param(httpx2.Response(200, text="<html>Otra página</html>"), id="html"),
        pytest.param(
            httpx2.Response(200, content=b"{mal", headers={"Content-Type": "application/json"}), id="json-mal-formado"
        ),
        pytest.param(httpx2.Response(200, json=[]), id="no-es-un-mensaje"),
        pytest.param(mensaje_con_contenido(None), id="sin-contenido"),
        pytest.param(mensaje_con_contenido([{"type": "text", "text": None}]), id="bloque-sin-texto"),
    ],
)
def test_ca39_una_respuesta_de_claude_que_no_se_puede_leer_lanza_fallaia(api_de_claude, respuesta):
    api_de_claude(respuesta)
    with pytest.raises(reglas.FallaIA, match="no se pudo leer"):
        consultar_claude_real("Evalúa el reclamo", MENSAJE)


def test_un_error_al_armar_la_consulta_no_se_convierte_en_fallaia(api_de_claude):
    api_de_claude(mensaje_de_claude("{}"))
    with pytest.raises(TypeError):  # Un set no se puede pasar a JSON: sería un error nuestro, no de Claude.
        consultar_claude_real("Evalúa el reclamo", MENSAJE | {"vigente": {True}})


@pytest.mark.parametrize("app_url", ["http://app.prueba:8000", "http://app.prueba:8000/"])
def test_avisar_n8n_envia_el_numero_y_la_direccion_del_triage(monkeypatch, app_url):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook/triage-reclamo")
    monkeypatch.setenv("APP_URL", app_url)
    pedidos = []

    def post(url, **opciones):
        pedidos.append((url, opciones))
        return httpx2.Response(200, request=httpx2.Request("POST", url))

    monkeypatch.setattr(httpx2, "post", post)
    avisar_n8n_real(12)
    aviso = {"reclamo_id": 12, "triage_url": "http://app.prueba:8000/api/reclamos/12/triage"}
    assert pedidos == [("http://n8n.prueba/webhook/triage-reclamo", {"json": aviso, "timeout": 60})]


def test_avisar_n8n_lanza_una_excepcion_si_n8n_responde_con_error(monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook/triage-reclamo")
    error = httpx2.Response(500, request=httpx2.Request("POST", "http://n8n.prueba"))
    monkeypatch.setattr(httpx2, "post", lambda url, **opciones: error)
    with pytest.raises(httpx2.HTTPStatusError):
        avisar_n8n_real(12)
