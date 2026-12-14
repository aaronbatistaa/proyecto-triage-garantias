"""Lecturas y escrituras sobre una base temporal."""

import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest

from app import db, reglas
from app.main import FacturaNueva

VALIDO = {
    "cedula": "8-000-1001",
    "factura": "FN-10482",
    "serie": "LN14-48207",
    "descripcion": "La pantalla parpadea",
}

def crear(area=None, **cambios):
    """Crea el reclamo válido y, si se pide, le pone un área como lo haría una persona."""
    reclamo = db.crear(**(VALIDO | cambios))
    return db.actualizar(reclamo["id"], {"area": area}) if area else reclamo



@pytest.fixture(autouse=True)
def tabla():
    db.crear_tablas()


def test_crear_las_tablas_dos_veces_conserva_los_datos():
    crear()
    db.crear_tablas()
    assert len(db.listar()) == 1


def test_crear_las_tablas_repone_las_facturas_que_faltan_y_no_cambia_las_demas(base_temporal):
    con = sqlite3.connect(base_temporal)
    with con:
        con.execute("DELETE FROM productos WHERE factura = 'FN-10517'")
        con.execute("DELETE FROM facturas WHERE factura = 'FN-10517'")
        con.execute("UPDATE productos SET producto = 'Otro' WHERE serie = 'LN14-48207'")
    db.crear_tablas()
    productos = dict(con.execute("SELECT serie, producto FROM productos"))
    con.close()
    assert (productos["RE50-51702"], productos["LN14-48207"]) == ("Router Enlace 5", "Otro")


@pytest.mark.parametrize("tabla", ["compras", "reclamos"])  # La primera versión, y la que no tenía usuarios.
def test_una_base_de_la_version_anterior_no_se_toca(monkeypatch, tmp_path, tabla):
    """El error dice qué hacer."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "anterior.db"))
    con = sqlite3.connect(tmp_path / "anterior.db")
    con.execute(f"CREATE TABLE {tabla} (factura TEXT)")
    with pytest.raises(db.BaseAnterior, match="anterior.db es de una versión anterior"):
        db.crear_tablas()
    assert con.execute("SELECT name FROM sqlite_master").fetchall() == [(tabla,)]
    con.close()


# Crear


def test_ca01_crear_guarda_el_reclamo_pendiente():
    creado = crear()
    assert creado == VALIDO | {
        "id": 1,
        "codigo": "LAP-N14",
        "producto": "Laptop N14",
        "tipo": "Laptop",
        "fecha_compra": "2026-03-10",
        "area": None,
        "urgencia": None,
        "area_manual": 0,
        "urgencia_manual": 0,
        "asignado_a": None,
        "tecnico_id": None,
        "decidido_por": None,
        "estado": "Pendiente",
        "aplica_garantia": None,
        "politica_citada": None,
        "recomendacion_ia": None,
        "recomendacion_final": None,
        "triage_origen": None,
        "created_at": "2026-12-14T12:00:01.000000-05:00",
        "updated_at": "2026-12-14T12:00:01.000000-05:00",
    }
    assert db.obtener(1) == creado


@pytest.mark.parametrize(
    ("cedula", "factura"),
    [
        ("8-000-1002", "FN-10482"),  # Las dos existen, pero son de compras distintas.
        ("8-000-1001", "FN-99999"),
        ("8-000-9999", "FN-10482"),
    ],
)
def test_ca03_la_cedula_y_la_factura_deben_ser_de_la_misma_compra(cedula, factura):
    with pytest.raises(db.CompraNoExiste):
        crear(cedula=cedula, factura=factura)
    assert db.listar() == []


@pytest.mark.parametrize(
    "serie",
    ["RE50-51702", "PE20-53348", "LN14-00000"],  # De otra persona, de otra factura suya y de ninguna.
)
def test_ca03_la_serie_debe_estar_en_la_factura(serie):
    with pytest.raises(db.SerieNoFacturada):
        crear(serie=serie)
    assert db.listar() == []


def test_ca03_si_tambien_falla_la_cedula_no_se_habla_de_la_serie():
    with pytest.raises(db.CompraNoExiste):
        crear(cedula="8-000-1002", serie="LN14-00000")


def test_una_factura_con_dos_productos_reclama_el_de_la_serie():
    reclamo = crear(serie="CC65-48211")
    assert (reclamo["producto"], reclamo["tipo"], reclamo["codigo"]) == ("Cargador C65", "Accesorio", "ACC-C65")


def test_cada_producto_de_ejemplo_se_puede_reclamar():
    """Comprueba el archivo con la misma validación que una factura ingresada en el portal."""
    facturas = json.loads(db.FACTURAS_FICTICIAS.read_text(encoding="utf-8"))
    for factura in facturas:
        FacturaNueva.model_validate(factura)
        for producto in factura["productos"]:
            reclamo = crear(cedula=factura["cedula"], factura=factura["factura"], serie=producto["serie"])
            assert reclamo["fecha_compra"] == factura["fecha_compra"]
            assert {campo: reclamo[campo] for campo in ("codigo", "producto", "tipo")} == {
                campo: producto[campo] for campo in ("codigo", "producto", "tipo")
            }


# Facturas

PANTALLA = {"codigo": "TEL-P55", "producto": "Televisor Panorama 55", "tipo": "Televisor", "precio": 499.99}
NUEVA = {
    "factura": "FN-30001",
    "fecha_compra": "2026-12-01",
    "cliente": "Elena Pinto",
    "cedula": "8-000-3000",
    "sucursal": "Albrook",
    "forma_pago": "Tarjeta",
    "productos": [PANTALLA | {"serie": "TP55-00001"}, PANTALLA | {"serie": "TP55-00002"}],
}


def test_ca50_ingresar_una_factura_y_reclamar_con_ella():
    guardada = db.crear_factura(NUEVA)
    assert (guardada["subtotal"], guardada["itbms"], guardada["total"]) == (999.98, 70.0, 1069.98)
    assert [producto["precio"] for producto in guardada["productos"]] == [499.99, 499.99]
    assert guardada == db.listar_facturas()[0]  # Es la más reciente.
    assert crear(cedula="8-000-3000", factura="FN-30001", serie="TP55-00002")["tipo"] == "Televisor"


@pytest.mark.parametrize(
    ("cambio", "error"),
    [
        ({"factura": "FN-10482"}, "factura: ya existe la FN-10482"),
        ({"productos": [PANTALLA | {"serie": "TP55-00001"}] * 2}, "productos 2 serie: TP55-00001"),
        ({"productos": [PANTALLA | {"serie": "TP55-00001"}, PANTALLA | {"serie": "LN14-48207"}]}, "productos 2 serie: LN14-48207"),
    ],
)
def test_ca51_una_factura_repetida_no_guarda_nada(cambio, error):
    antes = db.listar_facturas()
    with pytest.raises(db.FacturaRepetida, match=error):
        db.crear_factura(NUEVA | cambio)
    assert db.listar_facturas() == antes
    db.crear_factura(NUEVA)  # Ni la factura ni su primer producto quedaron a medias.


def test_ca52_consultar_las_facturas():
    crear()
    facturas = db.listar_facturas()
    assert len(facturas) == 13
    fechas = [factura["fecha_compra"] for factura in facturas]
    assert fechas == sorted(fechas, reverse=True)
    [factura] = [factura for factura in facturas if factura["factura"] == "FN-10482"]
    assert (factura["cliente"], factura["total"]) == ("Ana Solís", 844.18)
    laptop, cargador = factura["productos"]
    assert (laptop["reclamos"], cargador["reclamos"]) == (1, 0)
    assert (laptop["garantia"], cargador["garantia"]) == (
        reglas.garantia("Laptop", "2026-03-10"),
        reglas.garantia("Accesorio", "2026-03-10"),
    )


@pytest.mark.parametrize("fecha", ["2026-02-30", "10/03/2026"])
def test_la_tabla_rechaza_una_compra_con_fecha_imposible(comprar, fecha):
    with pytest.raises(sqlite3.IntegrityError, match="fecha_compra_real"):
        comprar(fecha)


def test_la_tabla_rechaza_reclamar_una_compra_futura(comprar):
    with pytest.raises(sqlite3.IntegrityError, match="fecha_compra_no_futura"):
        crear(**comprar("2026-12-15"))
    assert db.listar() == []


@pytest.mark.parametrize(
    ("campo", "valor", "error"),
    [
        ("area", "Ventas", "area_valida"),
        ("descripcion", "   ", "descripcion_no_vacia"),
        ("factura", "FN-99999", "FOREIGN KEY"),
        ("serie", "LN14-00000", "FOREIGN KEY"),
    ],
)
def test_la_tabla_rechaza_datos_invalidos_aunque_python_falle(campo, valor, error):
    antes = crear()
    with pytest.raises(sqlite3.IntegrityError, match=error):
        db.actualizar(1, {campo: valor})
    assert db.obtener(1) == antes


# Consultar


def test_ca06_listar_y_filtrar():
    crear(area="Hardware")
    crear(area="Software")
    crear(area="Hardware")
    db.actualizar(3, {"estado": "Descartado"})

    def ids(**filtros):
        return [reclamo["id"] for reclamo in db.listar(**filtros)]

    assert ids() == [3, 2, 1]  # del más reciente al más antiguo
    assert ids(estado="Pendiente") == [2, 1]
    assert ids(area="Hardware") == [3, 1]
    assert ids(estado="Pendiente", area="Hardware") == [1]


# 2**63 no cabe en un entero de SQLite.
@pytest.mark.parametrize("id", [999, 0, -1, 2**63])
def test_ca08_un_reclamo_inexistente_se_informa(id):
    with pytest.raises(db.ReclamoNoExiste):
        db.obtener(id)
    with pytest.raises(db.ReclamoNoExiste):
        db.actualizar(id, {"asignado_a": "Luis Gómez"})
    assert db.listar() == []


# Modificar


def test_ca09_guardar_la_recomendacion_final(escribir_fila):
    crear()
    escribir_fila(1, recomendacion_ia="Reparar la pantalla")
    antes = db.obtener(1)

    despues = db.actualizar(1, {"recomendacion_final": "Reemplazar la pantalla sin costo"})

    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | {
        "recomendacion_final": "Reemplazar la pantalla sin costo",
        "updated_at": despues["updated_at"],
    }
    assert db.obtener(1) == despues


def test_ca11_corregir_area_y_urgencia_las_marca_como_manuales(escribir_fila):
    crear()
    escribir_fila(1, area="Hardware", urgencia="Media")

    reclamo = db.actualizar(1, {"area": "Software"})
    assert (reclamo["area"], reclamo["area_manual"], reclamo["urgencia_manual"]) == ("Software", 1, 0)

    reclamo = db.actualizar(1, {"urgencia": "Alta"})
    assert (reclamo["urgencia"], reclamo["urgencia_manual"]) == ("Alta", 1)


def test_rn07_confirmar_el_valor_de_la_ia_tambien_lo_marca_como_manual(escribir_fila):
    crear()
    escribir_fila(1, area="Hardware")
    assert db.actualizar(1, {"area": "Hardware"})["area_manual"] == 1


def test_ca13_un_cambio_rechazado_no_guarda_nada():
    crear()
    antes = db.obtener(1)
    with pytest.raises(reglas.CambioNoPermitido):
        db.actualizar(1, {"recomendacion_final": "Reparar", "estado": "Atendido"})
    with pytest.raises(sqlite3.IntegrityError, match="urgencia_valida"):
        db.actualizar(1, {"recomendacion_final": "Reparar", "urgencia": "Crítica"})
    assert db.obtener(1) == antes


def test_ca14_asignar_un_tecnico_cambia_el_estado():
    crear()
    reclamo = db.actualizar(1, {"asignado_a": "Luis Gómez"})
    assert (reclamo["estado"], reclamo["asignado_a"]) == ("Asignado", "Luis Gómez")


def test_ca20_descartar_conserva_la_fila():
    crear()
    antes = db.actualizar(1, {"asignado_a": "Luis Gómez"})
    db.actualizar(1, {"estado": "Descartado"})
    despues = db.obtener(1)
    assert despues == antes | {"estado": "Descartado", "updated_at": despues["updated_at"]}


def test_rn12_dos_cambios_a_la_vez_no_se_pisan(monkeypatch):
    """Descartar a la vez desde dos hilos: el segundo debe ver el estado que dejó el primero."""
    crear()
    original = reglas.estado_siguiente

    def lenta(*args):
        time.sleep(0.1)
        return original(*args)

    monkeypatch.setattr(reglas, "estado_siguiente", lenta)

    def descartar(_):
        try:
            return db.actualizar(1, {"estado": "Descartado"})["estado"]
        except reglas.CambioNoPermitido:
            return "rechazado"

    with ThreadPoolExecutor(2) as hilos:
        assert sorted(hilos.map(descartar, range(2))) == ["Descartado", "rechazado"]


# Propuesta por MCP


def test_ca21_proponer_una_recomendacion_solo_cambia_recomendacion_ia():
    crear()
    antes = db.actualizar(1, {"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})
    despues = db.proponer_recomendacion(1, "Reemplazar el cargador")
    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | {"recomendacion_ia": "Reemplazar el cargador", "updated_at": despues["updated_at"]}
    assert db.obtener(1) == despues


def test_rn12_no_se_propone_en_un_estado_final():
    crear()
    antes = db.actualizar(1, {"estado": "Descartado"})
    with pytest.raises(reglas.CambioNoPermitido, match="Descartado"):
        db.proponer_recomendacion(1, "Reemplazar el cargador")
    assert db.obtener(1) == antes


# Triage

DE_CLAUDE = {
    "area": "Hardware",
    "urgencia": "Media",
    "aplica_garantia": 1,
    "politica_citada": "Defectos cubiertos",
    "recomendacion_ia": "Reparar la pantalla",
    "triage_origen": "claude",
}


def test_ca31_guardar_la_sugerencia_solo_cambia_los_datos_del_triage():
    antes = crear()
    despues = db.guardar_triage(1, True, DE_CLAUDE)
    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | DE_CLAUDE | {"updated_at": despues["updated_at"]}
    assert db.obtener(1) == despues


def test_ca32_guardar_la_sugerencia_respeta_los_valores_manuales():
    crear(area="Garantía")
    db.actualizar(1, {"urgencia": "Baja"})
    reclamo = db.guardar_triage(1, True, DE_CLAUDE)
    assert (reclamo["area"], reclamo["area_manual"]) == ("Garantía", 1)
    assert (reclamo["urgencia"], reclamo["urgencia_manual"]) == ("Baja", 1)
    assert reclamo["recomendacion_ia"] == "Reparar la pantalla"


def test_sin_respuesta_de_claude_se_guarda_una_sugerencia_simulada():
    crear(area="Facturación")
    reclamo = db.guardar_triage(1, True, None)
    assert reclamo["triage_origen"] == "simulado"
    assert reclamo["politica_citada"] == "Facturación"  # Usa el área manual de la fila recién leída.
    assert db.guardar_triage(1, False, None)["politica_citada"] == "Plazo de la garantía"


def test_ca44_sin_respuesta_de_claude_se_conserva_su_sugerencia_anterior():
    crear()
    antes = db.guardar_triage(1, True, DE_CLAUDE)
    assert db.guardar_triage(1, True, None) == antes
    assert db.obtener(1) == antes


@pytest.mark.parametrize("sugerencia", [DE_CLAUDE, None])
def test_ca34_un_estado_final_no_guarda_el_triage(sugerencia):
    crear()
    antes = db.actualizar(1, {"estado": "Descartado"})
    with pytest.raises(reglas.CambioNoPermitido, match="Descartado"):
        db.guardar_triage(1, True, sugerencia)
    assert db.obtener(1) == antes


# Métricas


def test_ca27_indicadores_por_estado():
    # Áreas alternadas, para que el total de un estado sume reclamos de varias áreas.
    for area in ["Hardware", "Software"] * 5:
        crear(area=area)
    for id in range(5, 10):
        db.actualizar(id, {"asignado_a": "Luis Gómez"})
    for id in (8, 9):
        db.actualizar(id, {"recomendacion_final": "Reparar", "estado": "Atendido"})
    db.actualizar(10, {"estado": "Descartado"})

    metricas = db.metricas()
    assert metricas["total"] == 10
    assert metricas["por_estado"] == {"Pendiente": 4, "Asignado": 3, "Atendido": 2, "Descartado": 1}


def test_ca28_reclamos_por_area():
    for area in ["Hardware"] * 5 + ["Software"] * 2 + ["Facturación"] + [None] * 2:
        crear(area=area)
    db.actualizar(1, {"estado": "Descartado"})  # RN-24: se cuentan todos los estados

    assert db.metricas()["por_area"] == {
        "Hardware": 5,
        "Software": 2,
        "Garantía": 0,
        "Facturación": 1,
        "Sin clasificar": 2,
    }


def test_ca29_metricas_sin_datos():
    metricas = db.metricas()
    por_dia = metricas.pop("por_dia")
    assert metricas == {
        "total": 0,
        "por_estado": {"Pendiente": 0, "Asignado": 0, "Atendido": 0, "Descartado": 0},
        "por_area": {"Hardware": 0, "Software": 0, "Garantía": 0, "Facturación": 0, "Sin clasificar": 0},
        "por_urgencia": {"Baja": 0, "Media": 0, "Alta": 0, "Sin clasificar": 0},
        "por_tipo": dict.fromkeys(reglas.MESES_DE_GARANTIA, 0),
        "por_tecnico": [],
        "cobertura": {"Cubre": 0, "No cubre": 0, "Sin evaluar": 0},
        "horas_atencion": None,
    }
    assert [dia["cantidad"] for dia in por_dia] == [0] * 14
    assert (por_dia[0]["fecha"], por_dia[-1]["fecha"]) == ("2026-12-01", "2026-12-14")


@pytest.fixture
def reclamos_ca53(reloj):
    """Uno del 20 de noviembre sin triage y dos de hoy: el 2, asignado, y el 3, atendido a las 6 horas."""
    reloj.poner("2026-11-20")
    crear(serie="CC65-48211")
    reloj.poner("2026-12-14")
    crear()
    db.actualizar(2, {"asignado_a": "Luis Gómez"})
    crear()
    db.guardar_triage(3, True, DE_CLAUDE)
    db.actualizar(3, {"asignado_a": "Marta Ríos", "recomendacion_final": "Reparar"})
    registrado = datetime.fromisoformat(db.obtener(3)["created_at"])
    reloj.momento = registrado + timedelta(hours=6, seconds=-1)  # El reloj avanza un segundo al consultarlo.
    db.actualizar(3, {"estado": "Atendido"})


def test_ca53_reclamos_por_dia_tecnico_tipo_y_urgencia(reclamos_ca53):
    metricas = db.metricas()
    por_dia = {dia["fecha"]: dia["cantidad"] for dia in metricas["por_dia"]}
    assert len(por_dia) == 25
    assert list(por_dia)[0] == "2026-11-20" and list(por_dia)[-1] == "2026-12-14"
    assert {fecha: cantidad for fecha, cantidad in por_dia.items() if cantidad} == {"2026-11-20": 1, "2026-12-14": 2}
    assert metricas["por_tecnico"] == [
        {"tecnico": "Luis Gómez", "Asignado": 1, "Atendido": 0, "Descartado": 0},
        {"tecnico": "Marta Ríos", "Asignado": 0, "Atendido": 1, "Descartado": 0},
    ]
    assert {tipo: n for tipo, n in metricas["por_tipo"].items() if n} == {"Laptop": 2, "Accesorio": 1}
    assert metricas["por_urgencia"] == {"Baja": 0, "Media": 1, "Alta": 0, "Sin clasificar": 2}
    assert metricas["cobertura"] == {"Cubre": 1, "No cubre": 0, "Sin evaluar": 2}
    assert metricas["horas_atencion"] == 6.0


def test_ca54_limitar_el_periodo(reclamos_ca53):
    metricas = db.metricas(7)
    assert metricas["total"] == 2
    for desglose in ("por_estado", "por_area", "por_urgencia", "por_tipo", "cobertura"):
        assert sum(metricas[desglose].values()) == 2, desglose
    assert [dia["cantidad"] for dia in metricas["por_dia"]] == [0, 0, 0, 0, 0, 0, 2]
    assert metricas["por_dia"][0]["fecha"] == "2026-12-08"
    assert db.metricas(30)["total"] == 3  # Hace 24 días.


def test_ca55_filtrar_los_que_la_garantia_no_cubre(reclamos_ca53):
    db.guardar_triage(1, False, {**DE_CLAUDE, "aplica_garantia": False})
    assert [reclamo["id"] for reclamo in db.listar(cobertura="No cubre")] == [1]
    assert [reclamo["id"] for reclamo in db.listar(cobertura="Cubre")] == [3]


def test_rn34_un_descartado_no_cuenta_en_el_tiempo_de_atencion(reclamos_ca53, reloj):
    reloj.momento += timedelta(hours=40)
    db.actualizar(2, {"estado": "Descartado"})
    assert db.metricas()["horas_atencion"] == 6.0


def test_rn34_si_el_reloj_se_atrasa_los_dashboards_siguen(reloj):
    reloj.poner("2026-12-16")
    crear()
    reloj.poner("2026-12-14")
    assert [(dia["fecha"], dia["cantidad"]) for dia in db.metricas()["por_dia"]][-3:] == [
        ("2026-12-14", 0),
        ("2026-12-15", 0),
        ("2026-12-16", 1),
    ]
    assert db.metricas(7)["total"] == 1


def test_rn34_el_tecnico_con_mas_reclamos_va_primero():
    for tecnico in ("Ana", "Zoe", "Zoe", "Beto"):
        db.actualizar(crear()["id"], {"asignado_a": tecnico})
    db.actualizar(3, {"estado": "Descartado"})
    assert [(t["tecnico"], t["Asignado"], t["Descartado"]) for t in db.metricas()["por_tecnico"]] == [
        ("Zoe", 1, 1),
        ("Ana", 1, 0),
        ("Beto", 1, 0),
    ]


@pytest.mark.parametrize(
    ("filtro", "ids"),
    [
        ({"tecnico": "Luis Gómez"}, [2]),
        ({"fecha": "2026-12-14"}, [3, 2]),
        ({"tipo": "Laptop"}, [3, 2]),
        ({"urgencia": "Sin clasificar"}, [2, 1]),
        ({"area": "Sin clasificar"}, [2, 1]),
        ({"area": "Hardware"}, [3]),
        ({"dias": 7}, [3, 2]),
        ({"dias": 30, "tipo": "Accesorio"}, [1]),
        ({"cobertura": "Cubre"}, [3]),
        ({"cobertura": "No cubre"}, []),
        ({"cobertura": "Sin evaluar", "dias": 7}, [2]),
        ({"urgencia": "Sin clasificar", "fecha": "2026-11-20"}, [1]),
    ],
)
def test_ca55_filtrar_por_los_datos_de_las_graficas(reclamos_ca53, filtro, ids):
    assert [reclamo["id"] for reclamo in db.listar(**filtro)] == ids
