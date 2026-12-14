"""Contrato HTTP de specs/api.md. Las reglas y los datos se prueban a fondo en tests/unit/."""

import pytest
from fastapi.testclient import TestClient

from app import db, reglas, triage
from app.main import app

VALIDO = {
    "cedula": "8-000-1001",
    "factura": "FN-10482",
    "serie": "LN14-48207",
    "descripcion": "La pantalla parpadea",
}


@pytest.fixture
def api(monkeypatch):
    # El triage que se lanza al crear se prueba en test_flujo_triage.py; aquí cambiaría los datos de cada prueba.
    monkeypatch.setattr(triage, "triage_al_crear", lambda reclamo_id: None)
    # Entrar al cliente ejecuta el inicio de la app, que crea la tabla.
    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente


@pytest.fixture
def pendiente(api):
    return api.get(f"/api/reclamos/{api.post('/api/reclamos', json=VALIDO).json()['id']}").json()


@pytest.fixture
def asignado(api, pendiente):
    return api.patch(f"/api/reclamos/{pendiente['id']}", json={"asignado_a": "Luis Gómez"}).json()


def comprobar_error(respuesta, codigo, texto):
    """Todos los errores tienen la forma {"detail": "texto"}."""
    assert respuesta.status_code == codigo
    assert list(respuesta.json()) == ["detail"]
    assert texto in respuesta.json()["detail"]


# Crear


def test_ca01_crear(api):
    assert api.post("/api/reclamos", json=VALIDO).status_code == 201
    reclamo = api.get("/api/reclamos/1").json()
    assert len(reclamo) == 22
    assert reclamo["estado"] == "Pendiente"
    assert reclamo["asignado_a"] is None
    assert reclamo["recomendacion_final"] is None


def test_ca05_ca46_el_cliente_solo_recibe_lo_que_le_interesa(api, comprar):
    assert api.post("/api/reclamos", json=VALIDO).json() == {
        "id": 1,
        "producto": "Laptop N14",
        "tipo": "Laptop",
        "fecha_compra": "2026-03-10",
        "garantia": {
            "meses": 24,
            "mes": 10,
            "ultimo_dia": "2028-03-10",
            "vigente": True,
            "quedan": {"meses": 14, "dias": 25},
            "dias_restantes": 452,
        },
    }
    vencida = api.post("/api/reclamos", json=VALIDO | comprar("2025-12-13"))
    assert vencida.status_code == 201
    garantia = vencida.json()["garantia"]
    assert (garantia["ultimo_dia"], garantia["vigente"], garantia["dias_restantes"]) == ("2026-12-13", False, 0)


def test_los_textos_se_guardan_sin_espacios_en_los_extremos(api):
    api.post("/api/reclamos", json=VALIDO | {"descripcion": "  La pantalla parpadea \n"})
    assert api.get("/api/reclamos/1").json()["descripcion"] == "La pantalla parpadea"


@pytest.mark.parametrize("campo", VALIDO)
def test_ca02_falta_un_campo_obligatorio(api, campo):
    datos = {clave: valor for clave, valor in VALIDO.items() if clave != campo}
    comprobar_error(api.post("/api/reclamos", json=datos), 422, f"{campo}: es obligatorio")
    assert api.get("/api/reclamos").json() == []


def test_ca02_la_descripcion_tiene_un_maximo(api):
    error = "descripcion: no puede pasar de 1000 caracteres"
    comprobar_error(api.post("/api/reclamos", json=VALIDO | {"descripcion": "a" * 1001}), 422, error)
    assert api.get("/api/reclamos").json() == []
    assert api.post("/api/reclamos", json=VALIDO | {"descripcion": "a" * 1000}).status_code == 201


def test_ca02_un_texto_con_solo_espacios_cuenta_como_ausente(api):
    respuesta = api.post("/api/reclamos", json=VALIDO | {"descripcion": "   "})
    comprobar_error(respuesta, 422, "descripcion: no puede estar vacío")
    assert api.get("/api/reclamos").json() == []


def test_ca02_el_error_nombra_todos_los_campos_con_problemas(api):
    respuesta = api.post("/api/reclamos", json={"cedula": "", "descripcion": 5})
    comprobar_error(respuesta,
        422,
        "cedula: no puede estar vacío; factura: es obligatorio; serie: es obligatorio; descripcion: debe ser un texto",)


def test_ca03_el_error_no_dice_que_dato_fallo(api):
    """Si lo dijera, se podría averiguar qué cédulas compraron algo."""
    respuestas = [
        api.post("/api/reclamos", json=VALIDO | cambio)
        for cambio in ({"cedula": "8-000-1002"}, {"factura": "FN-99999"}, {"cedula": "8-000-9999"})
    ]
    for respuesta in respuestas:
        comprobar_error(respuesta, 404, "No encontramos una compra con esa cédula y esa factura")
    assert len({respuesta.text for respuesta in respuestas}) == 1
    assert api.get("/api/reclamos").json() == []


def test_ca03_el_error_de_la_serie_no_dice_si_existe_en_otra_factura(api):
    respuestas = [api.post("/api/reclamos", json=VALIDO | {"serie": serie}) for serie in ("RE50-51702", "LN14-00000")]
    for respuesta in respuestas:
        comprobar_error(respuesta, 404, "serie: ese número no está en tu factura")
    assert respuestas[0].text == respuestas[1].text
    assert api.get("/api/reclamos").json() == []


@pytest.mark.parametrize(
    ("campo", "valor", "error"),
    [
        ("serie", "LN14 48207", "serie: debe ser como LN14-48207"),
        ("cedula", "80001001", "cedula: debe llevar guiones, como 8-000-1001"),
        ("cedula", "14-000-1001", "cedula: debe llevar guiones, como 8-000-1001"),
        ("factura", "10482", "factura: debe ser como FN-10482"),
    ],
)
def test_ca04_formato_de_cedula_factura_y_serie(api, campo, valor, error):
    comprobar_error(api.post("/api/reclamos", json=VALIDO | {campo: valor}), 422, error)


def test_ca04_acepta_minusculas_y_espacios(api):
    datos = VALIDO | {"factura": " fn-10482 ", "serie": " ln14-48207 "}
    assert api.post("/api/reclamos", json=datos).status_code == 201
    reclamo = api.get("/api/reclamos/1").json()
    assert (reclamo["factura"], reclamo["serie"]) == ("FN-10482", "LN14-48207")


@pytest.mark.parametrize("campo", ["producto", "codigo", "tipo", "fecha_compra", "area", "estado", "urgencia", "asignado_a"])
def test_ca05_crear_no_admite_otros_campos(api, campo):
    comprobar_error(api.post("/api/reclamos", json=VALIDO | {campo: "Alta"}), 422, f"{campo}: no se puede indicar")


# El último no está en UTF-8.
@pytest.mark.parametrize("cuerpo", ["{mal", "", "[]", "null", '{"descripcion": "Se dañó"}'.encode("latin-1")])
def test_un_cuerpo_que_no_es_un_objeto_json_se_rechaza(api, cuerpo):
    respuesta = api.post("/api/reclamos", content=cuerpo, headers={"Content-Type": "application/json"})
    comprobar_error(respuesta, 422, "cuerpo: ")


# Consultar


def test_ca06_listar_y_filtrar(api):
    for area in ("Hardware", "Software", "Hardware"):
        id = api.post("/api/reclamos", json=VALIDO).json()["id"]
        api.patch(f"/api/reclamos/{id}", json={"area": area})
    api.delete("/api/reclamos/3")

    def ids(**filtros):
        return [reclamo["id"] for reclamo in api.get("/api/reclamos", params=filtros).json()]

    assert ids() == [3, 2, 1]
    assert ids(estado="Pendiente") == [2, 1]
    assert ids(area="Hardware") == [3, 1]
    assert ids(estado="Pendiente", area="Hardware") == [1]


@pytest.mark.parametrize("filtro", [{"estado": "Cerrado"}, {"area": "Ventas"}, {"area": ""}, {"urgencia": "Crítica"}, {"tipo": "Dron"}])
def test_ca06_un_filtro_desconocido_se_rechaza(api, filtro):
    comprobar_error(api.get("/api/reclamos", params=filtro), 422, f"{list(filtro)[0]}: debe ser")


def test_ca07_ver_el_detalle(api, pendiente, escribir_fila):
    triage = {
        "area": "Hardware",
        "urgencia": "Media",
        "aplica_garantia": 1,
        "politica_citada": "Defectos cubiertos",
        "recomendacion_ia": "Reparar la pantalla",
        "triage_origen": "claude",
    }
    escribir_fila(1, **triage)
    respuesta = api.get("/api/reclamos/1")
    assert respuesta.status_code == 200
    assert respuesta.json() == pendiente | triage | {"recomendacion_final": None}


def test_ca08_reclamo_inexistente(api):
    for respuesta in (
        api.get("/api/reclamos/999"),
        api.patch("/api/reclamos/999", json={"asignado_a": "Luis Gómez"}),
        api.delete("/api/reclamos/999"),
        api.post("/api/reclamos/999/triage"),
    ):
        comprobar_error(respuesta, 404, "No existe el reclamo 999")
    assert api.get("/api/reclamos").json() == []


def test_un_id_que_no_es_un_numero_se_rechaza(api):
    comprobar_error(api.get("/api/reclamos/abc"), 422, "id: debe ser un número entero")


# Modificar


def test_ca09_modificar_la_recomendacion(api, pendiente, escribir_fila):
    escribir_fila(1, recomendacion_ia="Reparar la pantalla")
    respuesta = api.patch("/api/reclamos/1", json={"recomendacion_final": "Reemplazar la pantalla sin costo"})
    assert respuesta.status_code == 200
    reclamo = respuesta.json()
    assert reclamo["updated_at"] > pendiente["updated_at"]
    assert reclamo == pendiente | {
        "recomendacion_ia": "Reparar la pantalla",
        "recomendacion_final": "Reemplazar la pantalla sin costo",
        "updated_at": reclamo["updated_at"],
    }


@pytest.mark.parametrize("vacio", ["", "   ", None])
@pytest.mark.parametrize("campo", ["recomendacion_final", "asignado_a", "area", "urgencia", "estado"])
def test_ca10_ca15_ningun_campo_se_puede_vaciar(api, asignado, campo, vacio):
    comprobar_error(api.patch("/api/reclamos/1", json={campo: vacio}), 422, f"{campo}: ")
    assert api.get("/api/reclamos/1").json() == asignado


def test_ca11_corregir_area_y_urgencia(api, pendiente, escribir_fila):
    escribir_fila(1, area="Hardware", urgencia="Media")
    reclamo = api.patch("/api/reclamos/1", json={"area": "Software", "urgencia": "Alta"}).json()
    assert (reclamo["area"], reclamo["area_manual"]) == ("Software", 1)
    assert (reclamo["urgencia"], reclamo["urgencia_manual"]) == ("Alta", 1)


@pytest.mark.parametrize(
    "campo",
    ["cedula", "factura", "serie", "codigo", "producto", "tipo", "fecha_compra", "descripcion", "recomendacion_ia", "politica_citada", "area_manual", "id"],
)
def test_ca12_campos_no_editables(api, pendiente, campo):
    comprobar_error(api.patch("/api/reclamos/1", json={campo: "2026-01-01"}), 422, f"{campo}: no se puede indicar")
    assert api.get("/api/reclamos/1").json() == pendiente


def test_ca13_una_edicion_con_un_valor_invalido_no_guarda_nada(api, pendiente):
    antes = api.patch("/api/reclamos/1", json={"urgencia": "Baja"}).json()
    respuesta = api.patch("/api/reclamos/1", json={"recomendacion_final": "Reparar", "urgencia": "Crítica"})
    comprobar_error(respuesta, 422, "urgencia: debe ser 'Baja', 'Media' o 'Alta'")
    assert api.get("/api/reclamos/1").json() == antes


def test_una_edicion_vacia_se_rechaza(api, pendiente):
    comprobar_error(api.patch("/api/reclamos/1", json={}), 422, "cuerpo: debe traer al menos un campo")


# Estados


def test_ca14_ca15_asignar_y_cambiar_de_tecnico(api, asignado):
    assert (asignado["estado"], asignado["asignado_a"]) == ("Asignado", "Luis Gómez")
    reclamo = api.patch("/api/reclamos/1", json={"asignado_a": "Marta Ríos"}).json()
    assert (reclamo["estado"], reclamo["asignado_a"]) == ("Asignado", "Marta Ríos")


def test_ca16_atender_con_la_recomendacion_guardada_antes(api, asignado):
    api.patch("/api/reclamos/1", json={"recomendacion_final": "Reparar"})
    assert api.patch("/api/reclamos/1", json={"estado": "Atendido"}).json()["estado"] == "Atendido"


def test_ca16_atender_y_recomendar_en_la_misma_edicion(api, asignado):
    cambios = {"recomendacion_final": "Reparar", "estado": "Atendido"}
    assert api.patch("/api/reclamos/1", json=cambios).json()["estado"] == "Atendido"


def test_ca17_atender_sin_recomendacion_final(api, asignado, escribir_fila):
    escribir_fila(1, recomendacion_ia="Reparar la pantalla")
    comprobar_error(api.patch("/api/reclamos/1", json={"estado": "Atendido"}), 409, "recomendación final")
    assert api.get("/api/reclamos/1").json()["estado"] == "Asignado"


def test_ca18_transicion_invalida(api, pendiente):
    comprobar_error(api.patch("/api/reclamos/1", json={"estado": "Asignado"}), 409, "técnico")
    assert api.get("/api/reclamos/1").json() == pendiente


def test_ca19_los_estados_finales_no_cambian(api, asignado):
    descartado = api.delete("/api/reclamos/1").json()
    comprobar_error(api.delete("/api/reclamos/1"), 409, "Descartado")
    comprobar_error(api.patch("/api/reclamos/1", json={"recomendacion_final": "Otra"}), 409, "Descartado")
    assert api.get("/api/reclamos/1").json() == descartado


def test_los_datos_invalidos_se_informan_antes_que_el_estado_o_la_existencia(api, pendiente):
    api.delete("/api/reclamos/1")
    comprobar_error(api.patch("/api/reclamos/1", json={"urgencia": "Crítica"}), 422, "urgencia")
    comprobar_error(api.patch("/api/reclamos/999", json={"urgencia": "Crítica"}), 422, "urgencia")


def test_ca20_descartar_conserva_el_reclamo(api, asignado):
    respuesta = api.delete("/api/reclamos/1")
    assert respuesta.status_code == 200
    reclamo = respuesta.json()
    assert reclamo == asignado | {"estado": "Descartado", "updated_at": reclamo["updated_at"]}
    assert api.get("/api/reclamos/1").json() == reclamo
    assert api.get("/api/metricas").json()["total"] == 1


# Métricas y errores inesperados


def test_ca27_ca28_metricas(api, asignado):
    api.post("/api/reclamos", json=VALIDO)
    api.patch("/api/reclamos/2", json={"area": "Garantía"})
    respuesta = api.get("/api/metricas")
    assert respuesta.status_code == 200
    assert list(respuesta.json()) == [
        "total", "por_estado", "por_area", "por_urgencia", "por_tipo", "por_tecnico", "por_dia", "cobertura", "horas_atencion",
    ]  # fmt: skip
    assert respuesta.json()["total"] == 2
    assert respuesta.json()["por_estado"] == {"Pendiente": 1, "Asignado": 1, "Atendido": 0, "Descartado": 0}
    assert respuesta.json()["por_area"] == {"Hardware": 0, "Software": 0, "Garantía": 1, "Facturación": 0, "Sin clasificar": 1}


def test_ca54_el_periodo_llega_a_las_metricas(api):
    assert len(api.get("/api/metricas?dias=7").json()["por_dia"]) == 7
    comprobar_error(api.get("/api/metricas?dias=8"), 422, "dias: debe ser '7', '30' o '90'")


@pytest.mark.parametrize(
    "filtro",
    [{"tecnico": "Luis Gómez"}, {"fecha": "2026-12-14"}, {"dias": "7", "area": "Software"}, {"tipo": "Laptop"}, {"urgencia": "Baja"}, {"area": "Software"}, {"cobertura": "Sin evaluar"}],
)
def test_ca55_los_filtros_llegan_a_la_lista(api, asignado, filtro):
    api.patch("/api/reclamos/1", json={"area": "Software", "urgencia": "Baja"})
    assert len(api.get("/api/reclamos", params=filtro).json()) == 1
    otro = {campo: {"fecha": "2026-12-13", "tipo": "Audio", "dias": "7", "cobertura": "Cubre"}.get(campo, "Sin clasificar") for campo in filtro}
    assert api.get("/api/reclamos", params=otro).json() == []


# Plazo y facturas


def test_ca48_el_cliente_consulta_cuanto_le_queda(api):
    respuesta = api.post("/api/garantia", json={"cedula": "8-000-1001", "factura": "fn-10482"})
    assert respuesta.status_code == 200
    laptop, cargador = respuesta.json()["productos"]
    assert list(laptop) == ["producto", "tipo", "garantia"]
    assert (laptop["producto"], laptop["garantia"]["meses"], laptop["garantia"]["dias_restantes"]) == ("Laptop N14", 24, 452)
    assert (cargador["garantia"]["ultimo_dia"], cargador["garantia"]["vigente"]) == ("2026-09-10", False)
    for privado in ("LN14-48207", "CC65-48211", "Ana", "Solís", "749"):
        assert privado not in respuesta.text
    assert api.get("/api/reclamos").json() == []


def test_ca48_consultar_no_dice_que_dato_fallo(api):
    intentos = ({"cedula": "8-000-1002", "factura": "FN-10482"}, {"cedula": "8-000-1001", "factura": "FN-99999"})
    respuestas = [api.post("/api/garantia", json=intento) for intento in intentos]
    for respuesta in respuestas:
        comprobar_error(respuesta, 404, "No encontramos una compra con esa cédula y esa factura")
    comprobar_error(api.post("/api/garantia", json=VALIDO), 422, "serie: no se puede indicar")


def test_rn14_los_plazos_por_tipo(api):
    assert api.get("/api/plazos").json() == reglas.MESES_DE_GARANTIA


PANTALLA = {"codigo": "tel-p55", "producto": "Televisor Panorama 55", "tipo": "Televisor", "serie": "tp55-00001", "precio": 499.99}
FACTURA = {
    "factura": "FN-30001",
    "fecha_compra": "2026-12-14",
    "cliente": "Elena Pinto",
    "cedula": "8-000-3000",
    "sucursal": "Albrook",
    "forma_pago": "Tarjeta",
    "productos": [PANTALLA, PANTALLA | {"serie": "TP55-00002"}],
}


def test_ca50_ingresar_una_factura_y_reclamar_con_ella(api):
    respuesta = api.post("/api/facturas", json=FACTURA)
    assert respuesta.status_code == 201
    assert respuesta.json() == api.get("/api/facturas").json()[0]
    assert (respuesta.json()["itbms"], respuesta.json()["total"]) == (70.0, 1069.98)
    assert [p["serie"] for p in respuesta.json()["productos"]] == ["TP55-00001", "TP55-00002"]

    compra = {"cedula": "8-000-3000", "factura": "FN-30001"}
    assert len(api.post("/api/garantia", json=compra).json()["productos"]) == 2
    datos = compra | {"serie": "TP55-00002", "descripcion": "No enciende"}
    assert api.post("/api/reclamos", json=datos).status_code == 201
    assert api.get("/api/reclamos/1").json()["tipo"] == "Televisor"
    assert [p["reclamos"] for p in api.get("/api/facturas").json()[0]["productos"]] == [0, 1]


@pytest.mark.parametrize(
    ("cambio", "codigo", "error"),
    [
        ({"fecha_compra": "2026-12-15"}, 422, "fecha_compra: no puede ser una fecha futura"),
        ({"fecha_compra": "2026-02-30"}, 422, "fecha_compra: debe ser una fecha como 2026-12-14"),
        ({"fecha_compra": 0}, 422, "fecha_compra: debe ser una fecha como 2026-12-14"),
        ({"fecha_compra": "0"}, 422, "fecha_compra: debe ser una fecha como 2026-12-14"),
        ({"cliente": " "}, 422, "cliente: no puede estar vacío"),
        ({"cliente": "a" * 81}, 422, "cliente: no puede pasar de 80 caracteres"),
        ({"forma_pago": "Cheque"}, 422, "forma_pago: debe ser 'Efectivo', 'Tarjeta' o 'Transferencia'"),
        ({"total": 5}, 422, "total: no se puede indicar"),
        ({"productos": []}, 422, "productos: debe traer al menos un producto"),
        ({"productos": [PANTALLA | {"serie": f"TP55-{n:05}"} for n in range(21)]}, 422, "productos: no puede traer más de 20"),
        ({"productos": [PANTALLA, PANTALLA | {"precio": 0}]}, 422, "productos 2 precio: debe ser mayor que 0"),
        ({"productos": [PANTALLA | {"precio": 10.999}]}, 422, "productos 1 precio: admite hasta 2 decimales"),
        ({"productos": [PANTALLA | {"precio": 10_000_000}]}, 422, "productos 1 precio: no puede pasar de 9999999.99"),
        ({"productos": [PANTALLA | {"precio": 10_000_000.55}]}, 422, "productos 1 precio: no puede pasar de 9999999.99"),
        ({"productos": [PANTALLA | {"precio": "caro"}]}, 422, "productos 1 precio: debe ser un número"),
        ({"productos": [PANTALLA | {"tipo": "Dron"}]}, 422, "productos 1 tipo: debe ser 'Electrodoméstico'"),
        ({"productos": [PANTALLA | {"serie": "TP 55"}]}, 422, "productos 1 serie: debe ser como LN14-48207"),
        ({"productos": [PANTALLA, PANTALLA]}, 409, "productos 2 serie: TP55-00001 está repetida en esta factura"),
        ({"productos": [PANTALLA | {"serie": "LN14-48207"}]}, 409, "productos 1 serie: LN14-48207 ya está en otra factura"),
        ({"factura": "FN-10482"}, 409, "factura: ya existe la FN-10482"),
    ],
)
def test_ca51_una_factura_invalida_no_se_guarda(api, cambio, codigo, error):
    antes = api.get("/api/facturas").json()
    comprobar_error(api.post("/api/facturas", json=FACTURA | cambio), codigo, error)
    assert api.get("/api/facturas").json() == antes


@pytest.mark.parametrize("campo", FACTURA)
def test_ca51_falta_un_dato_de_la_factura(api, campo):
    datos = {clave: valor for clave, valor in FACTURA.items() if clave != campo}
    comprobar_error(api.post("/api/facturas", json=datos), 422, f"{campo}: es obligatorio")


@pytest.mark.parametrize("campo", PANTALLA)
def test_ca51_falta_un_dato_del_producto(api, campo):
    producto = {clave: valor for clave, valor in PANTALLA.items() if clave != campo}
    comprobar_error(api.post("/api/facturas", json=FACTURA | {"productos": [producto]}), 422, f"productos 1 {campo}: es obligatorio")


def test_ca29_metricas_sin_datos(api):
    metricas = api.get("/api/metricas").json()
    assert metricas["total"] == 0
    assert set(metricas["por_estado"].values()) == set(metricas["por_area"].values()) == {0}


def test_un_error_inesperado_responde_500_sin_mostrar_el_detalle(api, monkeypatch):
    def fallar(dias):
        raise TypeError("detalle interno")

    monkeypatch.setattr(db, "metricas", fallar)
    respuesta = api.get("/api/metricas")
    comprobar_error(respuesta, 500, "Error inesperado")
    assert "detalle interno" not in respuesta.text
