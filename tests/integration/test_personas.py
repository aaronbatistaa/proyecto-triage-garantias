"""Inicio de sesión y roles (RN-39 a RN-42). Clerk se sustituye: las sesiones se firman aquí con otra clave."""

import base64
import time
from types import SimpleNamespace

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app import db, personas, triage
from app.main import app

EMISOR = "https://narval-prueba.clerk.accounts.dev"
CLAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTRA_CLAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
VALIDO = {"cedula": "8-000-1001", "factura": "FN-10482", "serie": "LN14-48207", "descripcion": "No enciende"}


def usuario(id, nombre, rol, **datos):
    nombre, _, apellido = nombre.partition(" ")
    return {
        "id": id, "first_name": nombre, "last_name": apellido, "banned": False,
        "public_metadata": {"rol": rol} if rol else {}, "email_addresses": [{"email_address": f"{id}@example.com"}],
    } | datos  # fmt: skip


def sesion(id, clave=CLAVE, algoritmo="RS256", **datos):
    ahora = int(time.time())
    datos = {"sub": id, "iss": EMISOR, "iat": ahora, "exp": ahora + 60} | datos
    token = jwt.encode({k: v for k, v in datos.items() if v is not None}, clave, algorithm=algoritmo)
    return {"Authorization": f"Bearer {token}"}


ANA, LUIS, IRIS = (sesion(id) for id in ("ana", "luis", "iris"))


@pytest.fixture
def usuarios(monkeypatch):
    """Ana es supervisora; Luis e Iris, técnicos. Las pruebas pueden cambiar la lista."""
    usuarios = [usuario("ana", "Ana Vega", "supervisor"), usuario("luis", "Luis Gómez", "tecnico"), usuario("iris", "Iris Castillo", "tecnico")]
    monkeypatch.setenv("CLERK_PUBLISHABLE_KEY", "pk_test_" + base64.b64encode(f"{EMISOR[8:]}$".encode()).decode().rstrip("="))
    monkeypatch.setenv("CLERK_SECRET_KEY", "sk_test_de_prueba")
    monkeypatch.setattr(personas, "_recordado", (0, {}))
    monkeypatch.setattr(personas, "_pedir_usuarios", lambda: usuarios)
    monkeypatch.setattr(personas, "_firmas", lambda emisor: SimpleNamespace(get_signing_key_from_jwt=lambda token: CLAVE.public_key()))
    return usuarios


@pytest.fixture
def api(usuarios, monkeypatch):
    monkeypatch.setattr(triage, "triage_al_crear", lambda reclamo_id: None)
    with TestClient(app, raise_server_exceptions=False) as cliente:
        for _ in range(3):  # El 1 es de Luis, el 2 de Iris y el 3 sigue pendiente.
            assert cliente.post("/api/reclamos", json=VALIDO).status_code == 201
        for id, tecnico in ((1, "luis"), (2, "iris")):
            assert cliente.patch(f"/api/reclamos/{id}", json={"asignado_a": tecnico}, headers=ANA).status_code == 200
        yield cliente


DEL_EQUIPO = [
    ("GET", "/api/yo"), ("GET", "/api/reclamos"), ("GET", "/api/reclamos/1"), ("PATCH", "/api/reclamos/1"),
    ("DELETE", "/api/reclamos/1"), ("POST", "/api/reclamos/1/triage"), ("GET", "/api/metricas"),
    ("GET", "/api/facturas"), ("POST", "/api/facturas"), ("GET", "/api/progreso"), ("PUT", "/api/progreso/meta"),
]  # fmt: skip
PUBLICAS = {("GET", "/"), ("GET", "/equipo"), ("GET", "/api/acceso"), ("GET", "/api/plazos"), ("POST", "/api/garantia"), ("POST", "/api/reclamos")}


@pytest.mark.parametrize(("metodo", "ruta"), DEL_EQUIPO)
def test_ca56_sin_sesion_no_se_ve_nada(api, metodo, ruta):
    respuesta = api.request(metodo, ruta)
    assert (respuesta.status_code, respuesta.json()["detail"]) == (401, "Inicia sesión para usar el portal del equipo")


def test_ca56_toda_ruta_nueva_debe_decidir_si_es_publica():
    """Si alguien agrega un endpoint y olvida pedir una persona, esta prueba falla."""
    from fastapi.routing import APIRoute

    rutas = {(metodo, r.path.replace("{id}", "1")) for r in app.routes if isinstance(r, APIRoute) for metodo in r.methods}
    assert rutas == PUBLICAS | set(DEL_EQUIPO)


@pytest.mark.parametrize(
    "cabecera",
    [
        pytest.param({"Authorization": "Bearer nada"}, id="no-es-un-token"),
        pytest.param({"Authorization": "Basic YW5h"}, id="otro-tipo"),
        pytest.param(sesion("ana", clave=OTRA_CLAVE), id="otra-firma"),
        pytest.param(sesion("ana", clave="secreto-de-mas-de-treinta-y-dos-letras", algoritmo="HS256"), id="otro-algoritmo"),
        pytest.param(sesion("ana", clave=None, algoritmo="none"), id="sin-firma"),
        pytest.param(sesion("ana", iss="https://otro.clerk.accounts.dev"), id="otro-emisor"),
        pytest.param(sesion("ana", exp=int(time.time()) - 60), id="vencida"),
        pytest.param(sesion("ana", exp=None), id="sin-vencimiento"),
    ],
)
def test_ca56_una_sesion_invalida_no_entra(api, cabecera):
    assert api.get("/api/reclamos", headers=cabecera).status_code == 401


def test_ca56_hace_falta_un_rol(api, usuarios):
    usuarios += [usuario("eva", "Eva Luna", None), usuario("raro", "Raro X", "admin"), usuario("ex", "Ex Y", "supervisor", banned=True)]
    personas._recordado = (0, {})
    for id in ("eva", "raro", "ex", "no-existe"):
        respuesta = api.get("/api/reclamos", headers=sesion(id))
        assert respuesta.status_code == 403 and "no tiene un rol" in respuesta.json()["detail"], id


def test_ca56_si_clerk_no_responde_no_se_entra(api, monkeypatch):
    def falla():
        raise httpx2.ConnectError("sin conexión")

    monkeypatch.setattr(personas, "_pedir_usuarios", falla)
    monkeypatch.setattr(personas, "_recordado", (0, {}))
    assert api.get("/api/reclamos", headers=ANA).status_code == 503


def test_ca56_el_cliente_no_necesita_sesion(api):
    assert api.post("/api/garantia", json={"cedula": "8-000-1001", "factura": "FN-10482"}).status_code == 200
    assert api.get("/api/plazos").status_code == 200
    assert api.get("/api/acceso").json()["clerk"].startswith("pk_test_")


def test_ca57_cada_quien_sabe_su_rol(api):
    assert api.get("/api/yo", headers=LUIS).json() == {"nombre": "Luis Gómez", "rol": "tecnico", "tecnicos": None}
    assert api.get("/api/yo", headers=ANA).json() == {
        "nombre": "Ana Vega",
        "rol": "supervisor",
        "tecnicos": [{"id": "iris", "nombre": "Iris Castillo"}, {"id": "luis", "nombre": "Luis Gómez"}],
    }


def test_ca57_el_supervisor_asigna_a_un_tecnico_de_la_lista(api):
    reclamo = api.patch("/api/reclamos/3", json={"asignado_a": "luis"}, headers=ANA).json()
    assert (reclamo["estado"], reclamo["asignado_a"], reclamo["tecnico_id"]) == ("Asignado", "Luis Gómez", "luis")
    for valor in ("Luis Gómez", "ana", "nadie"):  # Un nombre escrito, una supervisora y alguien que no existe.
        respuesta = api.patch("/api/reclamos/3", json={"asignado_a": valor}, headers=ANA)
        assert (respuesta.status_code, respuesta.json()) == (422, {"detail": "asignado_a: elige un técnico de la lista"})


def test_ca57_si_se_reasigna_cambia_de_manos(api):
    assert api.patch("/api/reclamos/1", json={"asignado_a": "iris"}, headers=ANA).status_code == 200
    assert api.get("/api/reclamos/1", headers=LUIS).status_code == 404
    assert api.get("/api/reclamos/1", headers=IRIS).status_code == 200


def test_ca57_un_nombre_escrito_a_mano_quita_al_tecnico_anterior(api, monkeypatch):
    """Si la misma base se abre sin Clerk y se reasigna, el técnico de antes no puede seguir viendo el reclamo."""
    with monkeypatch.context() as sin_clerk:
        sin_clerk.setenv("CLERK_PUBLISHABLE_KEY", "")
        assert api.patch("/api/reclamos/1", json={"asignado_a": "Iris Castillo"}).json()["tecnico_id"] is None
    assert api.get("/api/reclamos/1", headers=LUIS).status_code == 404


def test_ca58_el_tecnico_solo_ve_sus_casos(api):
    assert [r["id"] for r in api.get("/api/reclamos", headers=LUIS).json()] == [1]
    assert [r["id"] for r in api.get("/api/reclamos", headers=ANA).json()] == [3, 2, 1]
    assert api.get("/api/reclamos?tecnico=Iris Castillo", headers=LUIS).json() == []
    for id in (2, 3, 99):  # El de otro, el de nadie y el que no existe responden igual.
        for metodo, ruta, datos in (("GET", "", None), ("PATCH", "", {"recomendacion_final": "Mía"})):
            respuesta = api.request(metodo, f"/api/reclamos/{id}{ruta}", json=datos, headers=LUIS)
            assert (respuesta.status_code, respuesta.json()["detail"]) == (404, f"No existe el reclamo {id}")
    assert api.get("/api/reclamos/2", headers=ANA).json()["recomendacion_final"] is None


def test_ca58_el_tecnico_atiende_su_caso(api):
    borrador = api.patch("/api/reclamos/1", json={"recomendacion_final": "Pedí un disco"}, headers=LUIS).json()
    assert (borrador["estado"], borrador["recomendacion_final"]) == ("Asignado", "Pedí un disco")
    reclamo = api.patch("/api/reclamos/1", json={"estado": "Atendido", "recomendacion_final": "Cambié el disco"}, headers=LUIS).json()
    assert (reclamo["estado"], reclamo["decidido_por"]) == ("Atendido", "Luis Gómez")
    assert api.patch("/api/reclamos/1", json={"area": "Software"}, headers=ANA).status_code == 409


def test_rn40_los_reclamos_de_ejemplo_son_del_tecnico_que_se_llama_igual(usuarios, monkeypatch):
    """También si el usuario recibió su rol después de que se cargaran: se enlazan en el siguiente inicio."""
    monkeypatch.setenv("DATOS_DE_EJEMPLO", "1")
    usuarios[1]["public_metadata"] = {"role": "tecnico"}
    with TestClient(app) as cliente:
        assert cliente.get("/api/reclamos", headers=LUIS).status_code == 403
    usuarios[1] |= {"public_metadata": {"rol": "tecnico"}, "first_name": "luis ", "last_name": "Gomez"}
    monkeypatch.setattr(personas, "_recordado", (0, {}))
    with TestClient(app) as cliente:
        de_luis = cliente.get("/api/reclamos", headers=LUIS).json()
        todos = cliente.get("/api/reclamos", headers=ANA).json()
    assert de_luis and de_luis == [r for r in todos if r["asignado_a"] == "luis  Gomez"]
    assert {r["tecnico_id"] for r in todos if r["asignado_a"] == "Marta Ríos"} == {None}  # No tiene usuario.


@pytest.mark.parametrize(
    "cambio",
    [
        {"asignado_a": "iris"}, {"asignado_a": "luis"}, {"estado": "Descartado"}, {"estado": "Asignado"}, {"estado": "Pendiente"},
        {"area": "Software"}, {"urgencia": "Alta"}, {"recomendacion_final": "Listo", "estado": "Atendido", "area": "Software"},
    ],
)  # fmt: skip
def test_ca59_el_tecnico_no_clasifica_ni_asigna_ni_descarta(api, cambio):
    antes = api.get("/api/reclamos/1", headers=ANA).json()
    assert api.patch("/api/reclamos/1", json=cambio, headers=LUIS).status_code == 403
    assert api.get("/api/reclamos/1", headers=ANA).json() == antes


@pytest.mark.parametrize(
    ("metodo", "ruta"), [("DELETE", "/api/reclamos/1"), ("POST", "/api/reclamos/1/triage"), ("GET", "/api/metricas"), ("GET", "/api/facturas"), ("POST", "/api/facturas")]
)
def test_ca59_lo_del_supervisor(api, metodo, ruta):
    respuesta = api.request(metodo, ruta, headers=LUIS)
    assert (respuesta.status_code, respuesta.json()["detail"]) == (403, "Solo un supervisor puede hacer esto")


def test_ca61_mi_progreso(api, reloj):
    vacio = api.get("/api/progreso", headers=LUIS).json()
    assert (vacio["meta"], vacio["hoy"], vacio["abiertos"], vacio["atendidos"], vacio["horas_atencion"]) == (3, 0, 1, 0, None)
    assert vacio["mas_antiguo"]["id"] == 1

    api.patch("/api/reclamos/3", json={"asignado_a": "luis", "urgencia": "Alta"}, headers=ANA)
    reloj.poner("2026-12-15")
    atender = {"estado": "Atendido", "recomendacion_final": "Cambié el disco"}
    api.patch("/api/reclamos/1", json=atender, headers=LUIS)
    api.patch("/api/reclamos/2", json=atender, headers=IRIS)  # No cuenta para Luis.
    progreso = api.get("/api/progreso", headers=LUIS).json()
    assert progreso.pop("horas_atencion") == pytest.approx(24, abs=0.1)
    dias = progreso.pop("por_dia")
    assert len(dias) == 14 and dias[-1] == {"fecha": "2026-12-15", "cantidad": 1} and sum(d["cantidad"] for d in dias) == 1
    assert progreso.pop("mas_antiguo")["id"] == 3
    assert progreso == {"meta": 3, "hoy": 1, "abiertos": 1, "urgentes": 1, "atendidos": 1}

    reloj.poner("2026-12-29")  # Al otro día la cuenta empieza en 0, y un cierre de hace 14 días sale de la gráfica.
    despues = api.get("/api/progreso", headers=LUIS).json()
    assert (despues["hoy"], despues["atendidos"], sum(d["cantidad"] for d in despues["por_dia"])) == (0, 1, 0)


def test_ca61_cada_tecnico_elige_su_meta(api):
    assert api.put("/api/progreso/meta", json={"diaria": 5}, headers=LUIS).json()["meta"] == 5
    assert api.put("/api/progreso/meta", json={"diaria": 4}, headers=LUIS).json()["meta"] == 4
    assert api.get("/api/progreso", headers=IRIS).json()["meta"] == 3
    for valor in (0, 21, 2.5, "4", None):
        assert api.put("/api/progreso/meta", json={"diaria": valor}, headers=LUIS).status_code == 422, valor
    assert api.get("/api/progreso", headers=LUIS).json()["meta"] == 4
    for metodo, ruta in (("GET", "/api/progreso"), ("PUT", "/api/progreso/meta")):
        assert api.request(metodo, ruta, json={"diaria": 4}, headers=ANA).status_code == 403


def test_ca60_queda_quien_lo_decidio(api):
    assert api.get("/api/reclamos/1", headers=ANA).json()["decidido_por"] == "Ana Vega"
    assert api.patch("/api/reclamos/1", json={"recomendacion_final": "Listo"}, headers=LUIS).json()["decidido_por"] == "Luis Gómez"
    api.post("/api/reclamos/1/triage", headers=ANA)  # El triage no es una decisión.
    assert api.get("/api/reclamos/1", headers=ANA).json()["decidido_por"] == "Luis Gómez"
    assert api.delete("/api/reclamos/1", headers=ANA).json()["decidido_por"] == "Ana Vega"
    assert api.get("/api/reclamos/3", headers=ANA).json()["decidido_por"] is None


def test_ca56_la_sesion_es_de_esta_pagina(api, monkeypatch):
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "narval.up.railway.app")
    assert api.get("/api/yo", headers=sesion("ana", azp="https://narval.up.railway.app")).status_code == 200
    assert api.get("/api/yo", headers=sesion("ana", azp="https://otra.example")).status_code == 401


def test_ca56_una_sesion_vencida_hace_30_segundos_no_entra(api):
    assert api.get("/api/yo", headers=sesion("ana", exp=int(time.time()) - 30)).status_code == 401


@pytest.mark.parametrize("falla", [jwt.PyJWKClientConnectionError("sin conexión"), ValueError("no es JSON")])
def test_ca56_si_no_llegan_las_claves_de_firma_responde_503(api, monkeypatch, falla):
    def fallar(token):
        raise falla

    monkeypatch.setattr(personas, "_firmas", lambda emisor: SimpleNamespace(get_signing_key_from_jwt=fallar))
    assert api.get("/api/yo", headers=ANA).status_code == 503


def test_rn39_las_claves_de_firma_son_las_de_este_clerk():
    personas._firmas.cache_clear()
    cliente = personas._firmas(EMISOR)
    assert (cliente.uri, cliente.timeout) == (f"{EMISOR}/.well-known/jwks.json", personas.ESPERA)


def test_rn40_los_usuarios_se_piden_con_la_clave_secreta(monkeypatch):
    """También si se pegó con un espacio: con él, httpx la escribiría en el error."""
    pedidos = []

    def get(url, headers, timeout):
        pedidos.append((url, headers, timeout))
        return httpx2.Response(200, json=[], request=httpx2.Request("GET", url))

    monkeypatch.setenv("CLERK_SECRET_KEY", "sk_test_de_prueba \n")
    monkeypatch.setattr(httpx2, "get", get)
    assert personas._pedir_usuarios() == []
    assert pedidos == [(personas.USUARIOS, {"Authorization": "Bearer sk_test_de_prueba"}, personas.ESPERA)]


def test_rn40_un_cambio_de_rol_se_nota_al_minuto(api, usuarios, monkeypatch):
    usuarios[1]["public_metadata"] = {}
    assert api.get("/api/yo", headers=LUIS).status_code == 200
    leido, lista = personas._recordado
    monkeypatch.setattr(personas, "_recordado", (leido - 61, lista))
    assert api.get("/api/yo", headers=LUIS).status_code == 403


def test_rn42_sin_sesion_no_se_atribuye_a_nadie(api, monkeypatch):
    monkeypatch.setenv("CLERK_PUBLISHABLE_KEY", "")
    assert api.patch("/api/reclamos/1", json={"area": "Software"}).json()["decidido_por"] is None


def test_sin_clerk_al_arrancar_la_app_inicia_igual(usuarios, monkeypatch):
    def falla():
        raise httpx2.ConnectError("sin conexión")

    monkeypatch.setenv("DATOS_DE_EJEMPLO", "1")
    monkeypatch.setattr(personas, "_pedir_usuarios", falla)
    with TestClient(app) as cliente:
        assert cliente.get("/").status_code == 200
        assert {r["tecnico_id"] for r in db.listar()} == {None}


def test_rn40_la_lista_de_usuarios_se_recuerda_un_minuto(api, usuarios, monkeypatch):
    consultas = []
    monkeypatch.setattr(personas, "_pedir_usuarios", lambda: consultas.append(1) or usuarios)
    monkeypatch.setattr(personas, "_recordado", (0, {}))
    for _ in range(3):
        api.get("/api/yo", headers=ANA)
    assert len(consultas) == 1


def test_rn40_sin_nombre_se_usa_el_correo(usuarios):
    usuarios[:] = [usuario("sol", "", "tecnico", first_name=None, last_name=None)]
    assert personas.tecnicos() == [personas.Persona("sol", "sol@example.com", "tecnico")]


@pytest.mark.parametrize(
    ("publica", "secreta", "railway", "arranca"),
    [
        ("", "", "", True), ("pk_a", "sk_b", "abc", True), ("", "", "abc", False), ("pk_a", "", "", False),
        ("", "sk_b", "abc", False), ("sk_b", "pk_a", "abc", False), (" ", " ", "abc", False),
    ],  # fmt: skip
)
def test_rn39_en_internet_no_arranca_sin_inicio_de_sesion(monkeypatch, publica, secreta, railway, arranca):
    for nombre, valor in (("CLERK_PUBLISHABLE_KEY", publica), ("CLERK_SECRET_KEY", secreta), ("RAILWAY_ENVIRONMENT_ID", railway)):
        monkeypatch.setenv(nombre, valor)
    if arranca:
        personas.comprobar_configuracion()
    else:
        with pytest.raises(RuntimeError, match="CLERK_PUBLISHABLE_KEY"), TestClient(app):
            pass


def test_rn39_en_la_computadora_no_hace_falta(monkeypatch):
    monkeypatch.setattr(triage, "triage_al_crear", lambda reclamo_id: None)
    with TestClient(app) as cliente:
        assert cliente.get("/api/acceso").json() == {"clerk": None}
        assert cliente.get("/api/yo").json() == {"nombre": None, "rol": "supervisor", "tecnicos": None}
