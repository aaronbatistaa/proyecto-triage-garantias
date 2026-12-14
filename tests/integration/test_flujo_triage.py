"""El triage de principio a fin, a través de la API. Claude, Ollama y n8n se sustituyen en conftest.py."""

import socket
import threading
import time

import httpx2
import pytest
import uvicorn
from fastapi.testclient import TestClient

from app import db, politica, reglas, triage
from app.main import app

VALIDO = {
    "cedula": "8-000-1001",
    "factura": "FN-10482",
    "serie": "LN14-48207",
    "descripcion": "La pantalla parpadea",
}
CAMPOS_DEL_TRIAGE = ("area", "urgencia", "aplica_garantia", "politica_citada", "recomendacion_ia", "triage_origen")
AVISO = "Claude no está disponible. Se conservó la sugerencia anterior."


@pytest.fixture
def api():
    # TestClient espera a que termine la tarea en segundo plano, así que después de crear ya corrió el triage.
    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente


@pytest.fixture
def sin_triage(api, comprar):
    """Crea reclamos directamente en la base, para pedir el triage a mano. Con otra fecha, ingresa antes la factura de un celular."""

    def crear(fecha_compra=None, area=None, **datos):
        compra = comprar(fecha_compra) if fecha_compra else {}
        reclamo = db.crear(**(VALIDO | compra | datos))
        return db.actualizar(reclamo["id"], {"area": area}) if area else reclamo

    return crear


def pedir_triage(api, id=1):
    respuesta = api.post(f"/api/reclamos/{id}/triage")
    assert respuesta.status_code == 200
    assert list(respuesta.json()) == ["reclamo", "aviso"]
    guardado = db.obtener(id)
    assert respuesta.json()["reclamo"] == reglas.sin_identidad(guardado)
    return respuesta.json() | {"reclamo": guardado}  # El completo, para compararlo con lo que había antes.


def apagar_claude(claude, monkeypatch):
    claude.respuesta = reglas.FallaIA("Claude apagado")


def apagar_ollama(claude, monkeypatch):
    def fallar(textos):
        raise reglas.FallaIA("Ollama apagado")

    monkeypatch.setattr(politica, "calcular_embeddings", fallar)


# Triage con Claude


def test_ca45_claude_no_recibe_la_cedula_la_factura_ni_la_serie(api, claude, caplog):
    caplog.set_level("DEBUG")
    descripcion = "Soy 8-000-1001, factura fn 10482, serie ln14 48207: la pantalla parpadea"
    api.post("/api/reclamos", json=VALIDO | {"descripcion": descripcion})
    respuesta = api.post("/api/reclamos/1/triage").json()  # La misma que recibe n8n.
    claude.respuesta = reglas.FallaIA("Claude apagado")  # Una falla se anota en la terminal.
    api.post("/api/reclamos/1/triage")
    assert "Claude apagado" in caplog.text

    sin_identidad = "Soy [cédula], factura [factura], serie [serie]: la pantalla parpadea"
    assert [mensaje["descripcion"] for _, mensaje in claude.consultas] == [sin_identidad] * 3
    assert respuesta["reclamo"]["descripcion"] == sin_identidad
    for texto in (str(claude.consultas), str(respuesta), caplog.text):
        assert "1001" not in texto and "10482" not in texto and "48207" not in texto
    assert api.get("/api/reclamos/1").json()["descripcion"] == descripcion  # El equipo lo ve como se escribió.


def test_ca31_triage_con_claude(api, sin_triage, claude):
    antes = sin_triage()
    resultado = pedir_triage(api)
    assert resultado["aviso"] is None
    assert resultado["reclamo"] == antes | {
        "area": "Hardware",
        "urgencia": "Media",
        "aplica_garantia": 1,
        "politica_citada": "Defectos cubiertos",
        "recomendacion_ia": "Reparar la pantalla",
        "triage_origen": "claude",
        "updated_at": resultado["reclamo"]["updated_at"],
    }


def test_rn27_claude_recibe_la_skill_y_solo_los_datos_del_caso(api, sin_triage, claude):
    sin_triage()
    pedir_triage(api)
    [(instrucciones, mensaje)] = claude.consultas
    assert "name: evaluador-garantias" in instrucciones
    assert list(mensaje) == ["descripcion", "tipo", "vigente", "secciones"]
    assert mensaje["descripcion"] == "La pantalla parpadea"
    assert (mensaje["tipo"], mensaje["vigente"]) == ("Laptop", True)
    assert len(mensaje["secciones"]) == 6
    assert all(list(seccion) == ["seccion", "texto"] for seccion in mensaje["secciones"])  # Sin la similitud.


def test_la_skill_se_lee_en_cada_triage(api, sin_triage, claude, monkeypatch, tmp_path):
    skill = tmp_path / "SKILL.md"
    monkeypatch.setattr(triage, "SKILL", skill)
    sin_triage()
    for texto in ("versión 1", "versión 2"):
        skill.write_text(texto, encoding="utf-8")
        pedir_triage(api)
    assert [instrucciones for instrucciones, _ in claude.consultas] == ["versión 1", "versión 2"]


@pytest.mark.parametrize("plazo_encontrado", [True, False])
def test_sin_vigencia_claude_recibe_siempre_el_plazo_de_la_garantia(
    api, sin_triage, claude, monkeypatch, plazo_encontrado
):
    if not plazo_encontrado:  # "Plazo de la garantía" es la primera sección: se la aleja de la descripción.
        monkeypatch.setattr(politica, "calcular_embeddings", lambda textos: [[1.0], [-1.0]] + [[1.0]] * 10)
    sin_triage(fecha_compra="2025-12-13")
    claude.respuesta["politica_citada"] = "Plazo de la garantía"
    assert pedir_triage(api)["reclamo"]["politica_citada"] == "Plazo de la garantía"
    [(_, mensaje)] = claude.consultas
    assert mensaje["vigente"] is False
    titulos = [seccion["seccion"] for seccion in mensaje["secciones"]]
    assert titulos.count("Plazo de la garantía") == 1
    assert len(titulos) == (6 if plazo_encontrado else 7)


def test_un_producto_vigente_no_recibe_el_plazo_si_la_busqueda_no_lo_encuentra(api, sin_triage, claude, monkeypatch):
    monkeypatch.setattr(politica, "calcular_embeddings", lambda textos: [[1.0], [-1.0]] + [[1.0]] * 10)
    sin_triage()
    pedir_triage(api)
    titulos = [seccion["seccion"] for seccion in claude.consultas[0][1]["secciones"]]
    assert len(titulos) == 6
    assert "Plazo de la garantía" not in titulos


def test_ca32_el_triage_respeta_los_valores_manuales(api, sin_triage, claude):
    sin_triage(area="Garantía")
    api.patch("/api/reclamos/1", json={"urgencia": "Baja"})
    claude.respuesta |= {"area": "Hardware", "urgencia": "Alta"}
    reclamo = pedir_triage(api)["reclamo"]
    assert (reclamo["area"], reclamo["urgencia"]) == ("Garantía", "Baja")
    assert (reclamo["recomendacion_ia"], reclamo["triage_origen"]) == ("Reparar la pantalla", "claude")


def test_ca33_repetir_el_triage(api, sin_triage, claude):
    sin_triage()
    buena = claude.respuesta
    claude.respuesta = reglas.FallaIA("Claude apagado")
    assert pedir_triage(api)["reclamo"]["triage_origen"] == "simulado"
    api.patch("/api/reclamos/1", json={"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})

    claude.respuesta = buena | {"area": "Software", "recomendacion": "Reinstalar el sistema"}
    reclamo = pedir_triage(api)["reclamo"]
    assert reclamo["area"] == "Software"
    assert reclamo["recomendacion_ia"] == "Reinstalar el sistema"
    assert reclamo["triage_origen"] == "claude"
    assert (reclamo["estado"], reclamo["recomendacion_final"]) == ("Asignado", "Reparar")


# Cobertura


@pytest.mark.parametrize(
    ("compra", "creacion", "aplica"),
    [
        pytest.param("2025-12-14", "2026-12-14", 1, id="ca22"),
        pytest.param("2025-12-14", "2026-12-15", 0, id="ca23"),
        pytest.param("2024-02-29", "2025-02-28", 1, id="ca24-ultimo-dia"),
        pytest.param("2024-02-29", "2025-03-01", 0, id="ca24-dia-siguiente"),
    ],
)
def test_cobertura_segun_el_plazo(api, sin_triage, reloj, compra, creacion, aplica):
    reloj.poner(creacion)
    sin_triage(fecha_compra=compra)
    assert pedir_triage(api)["reclamo"]["aplica_garantia"] == aplica


def test_ca25_cuenta_la_fecha_del_reclamo_y_no_la_del_triage(api, sin_triage, reloj):
    sin_triage(fecha_compra="2025-12-14")
    pedir_triage(api)
    reloj.poner("2026-12-20")
    db.actualizar(1, {"asignado_a": "Luis Gómez"})  # Tampoco cuenta la fecha de la última edición.
    assert pedir_triage(api)["reclamo"]["aplica_garantia"] == 1


def test_ca26_falla_excluida_dentro_del_plazo(api, sin_triage, claude):
    sin_triage(descripcion="Se mojó y no enciende")
    claude.respuesta |= {"excluida": True, "politica_citada": "Exclusión por líquidos y humedad"}
    reclamo = pedir_triage(api)["reclamo"]
    titulos = [seccion["seccion"] for seccion in claude.consultas[0][1]["secciones"]]
    assert {"Defectos cubiertos", "Exclusión por líquidos y humedad"} <= set(titulos)
    assert reclamo["aplica_garantia"] == 0
    assert reclamo["politica_citada"] == "Exclusión por líquidos y humedad"
    assert reclamo["triage_origen"] == "claude"


# Reclamos que no admiten triage


@pytest.mark.parametrize("final", ["Atendido", "Descartado"])
def test_ca34_triage_en_un_estado_final(api, sin_triage, claude, final):
    sin_triage()
    db.actualizar(1, {"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})
    antes = db.actualizar(1, {"estado": final})
    respuesta = api.post("/api/reclamos/1/triage")
    assert respuesta.status_code == 409
    assert final in respuesta.json()["detail"]
    assert db.obtener(1) == antes
    assert claude.consultas == []  # Se rechaza antes de gastar una llamada.


def descartar_durante_el_triage(claude, monkeypatch):
    """La persona descarta el reclamo mientras Claude está respondiendo."""

    def responder(instrucciones, mensaje):
        db.actualizar(1, {"estado": "Descartado"})
        return claude(instrucciones, mensaje)

    monkeypatch.setattr(triage, "consultar_claude", responder)


def test_ca34_descartar_durante_el_triage(api, sin_triage, claude, monkeypatch):
    sin_triage()
    descartar_durante_el_triage(claude, monkeypatch)
    assert api.post("/api/reclamos/1/triage").status_code == 409
    reclamo = db.obtener(1)
    assert reclamo["estado"] == "Descartado"
    assert {reclamo[campo] for campo in CAMPOS_DEL_TRIAGE} == {None}


def test_ca34_descartar_durante_el_triage_al_crear_no_es_un_error(claude, monkeypatch):
    descartar_durante_el_triage(claude, monkeypatch)
    with TestClient(app) as api:  # Este cliente lanza los errores de la tarea en segundo plano.
        api.post("/api/reclamos", json=VALIDO)
    reclamo = db.obtener(1)
    assert reclamo["estado"] == "Descartado"
    assert reclamo["triage_origen"] is None


# Al crear: segundo plano y n8n


def test_ca30_crear_no_espera_al_triage(claude, monkeypatch):
    """Con un servidor real, porque TestClient espera a la tarea en segundo plano."""
    empezo, terminar = threading.Event(), threading.Event()

    def claude_lento(instrucciones, mensaje):
        empezo.set()
        terminar.wait(10)
        return claude(instrucciones, mensaje)

    monkeypatch.setattr(triage, "consultar_claude", claude_lento)
    with socket.socket() as enchufe:
        enchufe.bind(("127.0.0.1", 0))
        enchufe.listen()  # Desde aquí los pedidos esperan a uvicorn; sin esto, Linux los rechaza si aún no arrancó.
        servidor = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        hilo = threading.Thread(target=servidor.run, kwargs={"sockets": [enchufe]})
        hilo.start()
        try:
            url = f"http://127.0.0.1:{enchufe.getsockname()[1]}/api/reclamos"
            creado = httpx2.post(url, json=VALIDO, timeout=5)
            assert creado.status_code == 201
            assert empezo.wait(5)  # El triage ya corre y todavía no terminó.
            assert httpx2.get(f"{url}/1", timeout=5).json()["triage_origen"] is None
            terminar.set()
            limite = time.monotonic() + 5
            while db.obtener(1)["triage_origen"] is None and time.monotonic() < limite:
                time.sleep(0.02)
            assert db.obtener(1)["triage_origen"] == "claude"
        finally:
            terminar.set()
            servidor.should_exit = True
            hilo.join(10)


def test_ca36_si_n8n_hace_el_triage_la_app_no_lo_repite(api, claude, monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook")
    monkeypatch.setattr(triage, "avisar_n8n", triage.ejecutar_triage)
    api.post("/api/reclamos", json=VALIDO)
    assert db.obtener(1)["triage_origen"] == "claude"
    assert len(claude.consultas) == 1


@pytest.mark.parametrize(
    "falla",
    [
        pytest.param(httpx2.ConnectError("conexión rechazada"), id="apagado"),
        pytest.param(httpx2.ReadTimeout("60 segundos sin respuesta"), id="no-responde"),
        pytest.param(None, id="responde-sin-triage"),
    ],
)
def test_ca37_si_n8n_no_hace_el_triage_lo_hace_la_app(api, claude, monkeypatch, caplog, falla):
    avisos = []

    def avisar(reclamo_id):
        avisos.append(reclamo_id)
        if falla:
            raise falla

    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook")
    monkeypatch.setattr(triage, "avisar_n8n", avisar)
    assert api.post("/api/reclamos", json=VALIDO).status_code == 201
    assert avisos == [1]
    assert db.obtener(1)["triage_origen"] == "claude"
    assert len(claude.consultas) == 1
    if falla:
        assert "Reclamo 1" in caplog.text
        assert str(falla) in caplog.text


def test_ca37_sin_n8n_configurado_no_se_le_avisa(api, monkeypatch):
    monkeypatch.setattr(triage, "avisar_n8n", lambda reclamo_id: pytest.fail("Se avisó a n8n"))
    api.post("/api/reclamos", json=VALIDO)
    assert db.obtener(1)["triage_origen"] == "claude"


def test_si_se_descarta_mientras_n8n_responde_no_se_consulta_a_claude(claude, monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook")
    monkeypatch.setattr(triage, "avisar_n8n", lambda reclamo_id: db.actualizar(reclamo_id, {"estado": "Descartado"}))
    with TestClient(app) as api:
        api.post("/api/reclamos", json=VALIDO)
    assert claude.consultas == []


def test_una_propuesta_por_mcp_mientras_n8n_responde_no_reemplaza_al_triage(api, claude, monkeypatch):
    """Ya hay una recomendación, pero el reclamo sigue sin triage: la app debe hacerlo (RN-26)."""
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://n8n.prueba/webhook")
    monkeypatch.setattr(triage, "avisar_n8n", lambda reclamo_id: db.proponer_recomendacion(reclamo_id, "Otra cosa"))
    api.post("/api/reclamos", json=VALIDO)
    reclamo = db.obtener(1)
    assert (reclamo["triage_origen"], reclamo["recomendacion_ia"]) == ("claude", "Reparar la pantalla")


# Fallos de Claude y Ollama


@pytest.mark.parametrize("apagar", [apagar_claude, apagar_ollama])
def test_ca38_ca40_sin_claude_u_ollama_se_usa_el_modo_simulado(api, sin_triage, claude, monkeypatch, caplog, apagar):
    apagar(claude, monkeypatch)
    sin_triage()
    resultado = pedir_triage(api)
    assert resultado["aviso"] is None
    assert resultado["reclamo"]["triage_origen"] == "simulado"
    assert resultado["reclamo"]["recomendacion_ia"].startswith("[Simulado]")
    assert "Reclamo 1" in caplog.text
    assert "apagado" in caplog.text
    if apagar is apagar_ollama:
        assert claude.consultas == []


@pytest.mark.parametrize(
    "cambio",
    [
        pytest.param("La pantalla se repara sin costo", id="no-es-json"),
        pytest.param('["Hardware"]', id="no-es-un-objeto"),
        pytest.param({"urgencia": "Crítica"}, id="urgencia-critica"),
        pytest.param({"area": "Ventas"}, id="area-desconocida"),
        pytest.param({"politica_citada": "Garantía extendida"}, id="seccion-inexistente"),
        pytest.param({"politica_citada": "Facturación"}, id="seccion-no-enviada"),
        pytest.param({"recomendacion": "   "}, id="recomendacion-vacia"),
        pytest.param({"excluida": "no"}, id="excluida-no-es-booleano"),
        pytest.param({"aplica_garantia": 1}, id="campo-adicional"),
    ],
)
def test_ca39_una_respuesta_invalida_se_descarta_completa(api, sin_triage, claude, caplog, cambio):
    texto_de_claude = "Texto que no se debe guardar"
    claude.respuesta |= {"area": "Garantía", "recomendacion": texto_de_claude}
    claude.respuesta = cambio if isinstance(cambio, str) else claude.respuesta | cambio
    sin_triage()
    reclamo = pedir_triage(api)["reclamo"]
    titulos = [seccion["seccion"] for seccion in claude.consultas[0][1]["secciones"]]
    assert {"Defectos cubiertos", "Exclusión por golpes y caídas"} <= set(titulos)
    assert "Facturación" not in titulos
    assert reclamo["triage_origen"] == "simulado"
    assert reclamo["recomendacion_ia"].startswith("[Simulado]")
    assert (reclamo["area"], reclamo["urgencia"]) == ("Hardware", "Media")  # Los valores simulados.
    assert "Reclamo 1" in caplog.text


def test_ca39_falta_un_campo_en_la_respuesta(api, sin_triage, claude):
    del claude.respuesta["excluida"]
    sin_triage()
    assert pedir_triage(api)["reclamo"]["triage_origen"] == "simulado"


def test_ca41_el_modo_simulado_usa_el_area_que_una_persona_puso_durante_el_triage(api, sin_triage, monkeypatch):
    def fallar(instrucciones, mensaje):
        db.actualizar(1, {"area": "Facturación"})
        raise reglas.FallaIA("Claude apagado")

    monkeypatch.setattr(triage, "consultar_claude", fallar)
    sin_triage()
    reclamo = pedir_triage(api)["reclamo"]
    assert (reclamo["area"], reclamo["politica_citada"]) == ("Facturación", "Facturación")
    assert "Área Facturación" in reclamo["recomendacion_ia"]


def test_ca41_el_modo_simulado_calcula_la_vigencia(api, sin_triage, claude):
    claude.respuesta = reglas.FallaIA("Claude apagado")
    sin_triage(fecha_compra="2025-12-13")
    reclamo = pedir_triage(api)["reclamo"]
    assert (reclamo["aplica_garantia"], reclamo["politica_citada"]) == (0, "Plazo de la garantía")


@pytest.mark.parametrize("apagar", [apagar_claude, apagar_ollama])
def test_ca44_un_fallo_no_reemplaza_una_sugerencia_de_claude(api, sin_triage, claude, monkeypatch, apagar):
    for _ in range(3):
        sin_triage()
    pedir_triage(api, 1)
    buena, claude.respuesta = claude.respuesta, reglas.FallaIA("Claude apagado")
    pedir_triage(api, 2)
    claude.respuesta = buena
    con_claude = db.obtener(1)

    apagar(claude, monkeypatch)
    assert pedir_triage(api, 1) == {"reclamo": con_claude, "aviso": AVISO}
    for id in (2, 3):
        resultado = pedir_triage(api, id)
        assert resultado["aviso"] is None
        assert resultado["reclamo"]["triage_origen"] == "simulado"


# Errores inesperados


def test_un_error_de_programacion_no_activa_el_modo_simulado(api, sin_triage, claude):
    antes = sin_triage()
    claude.respuesta = TypeError("detalle interno")
    respuesta = api.post("/api/reclamos/1/triage")
    assert respuesta.status_code == 500
    assert "detalle interno" not in respuesta.text
    assert db.obtener(1) == antes


def test_un_error_inesperado_al_crear_no_se_oculta(claude):
    """Si la tarea en segundo plano lo capturara, el error completo no llegaría al log."""
    claude.respuesta = TypeError("error inesperado")
    with TestClient(app) as api, pytest.raises(TypeError, match="error inesperado"):
        api.post("/api/reclamos", json=VALIDO)
    assert db.obtener(1)["triage_origen"] is None


def test_ca43_un_fallo_del_triage_no_pierde_el_reclamo(api, claude):
    claude.respuesta = TypeError("error inesperado")
    assert api.post("/api/reclamos", json=VALIDO).status_code == 201
    reclamo = db.obtener(1)
    assert (reclamo["estado"], reclamo["triage_origen"]) == ("Pendiente", None)

    cambios = {"area": "Hardware", "recomendacion_final": "Reparar", "asignado_a": "Luis Gómez"}
    assert api.patch("/api/reclamos/1", json=cambios).status_code == 200
    reclamo = api.patch("/api/reclamos/1", json={"estado": "Atendido"}).json()
    assert reclamo["estado"] == "Atendido"
    assert {campo: reclamo[campo] for campo in cambios} == cambios
