"""Lecturas y escrituras sobre una base temporal."""

import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import db, reglas

VALIDO = {
    "cliente": "Ana Pérez",
    "producto": "Laptop N14",
    "fecha_compra": "2026-03-10",
    "descripcion": "La pantalla parpadea",
}


@pytest.fixture(autouse=True)
def tabla():
    db.crear_tabla()


def test_crear_tabla_dos_veces_conserva_los_datos():
    db.crear(VALIDO)
    db.crear_tabla()
    assert len(db.listar()) == 1


# Crear


def test_ca01_crear_guarda_el_reclamo_pendiente():
    creado = db.crear(VALIDO)
    assert creado == VALIDO | {
        "id": 1,
        "area": None,
        "urgencia": None,
        "area_manual": 0,
        "urgencia_manual": 0,
        "asignado_a": None,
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


def test_ca05_el_area_indicada_al_crear_queda_como_manual():
    creado = db.crear(VALIDO | {"area": "Software"})
    assert (creado["area"], creado["area_manual"]) == ("Software", 1)


def test_ca05_un_area_nula_no_cuenta_como_manual():
    creado = db.crear(VALIDO | {"area": None})
    assert (creado["area"], creado["area_manual"]) == (None, 0)


@pytest.mark.parametrize(
    ("campo", "valor", "check"),
    [
        ("cliente", "   ", "cliente_no_vacio"),
        ("fecha_compra", "2026-02-30", "fecha_compra_real"),
        ("fecha_compra", "2026-12-15", "fecha_compra_no_futura"),
        ("area", "Ventas", "area_valida"),
    ],
)
def test_la_tabla_rechaza_datos_invalidos_aunque_python_falle(campo, valor, check):
    with pytest.raises(sqlite3.IntegrityError, match=check):
        db.crear(VALIDO | {campo: valor})
    assert db.listar() == []


# Consultar


def test_ca06_listar_y_filtrar():
    db.crear(VALIDO | {"area": "Hardware"})
    db.crear(VALIDO | {"area": "Software"})
    db.crear(VALIDO | {"area": "Hardware"})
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
    db.crear(VALIDO)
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
    db.crear(VALIDO)
    escribir_fila(1, area="Hardware", urgencia="Media")

    reclamo = db.actualizar(1, {"area": "Software"})
    assert (reclamo["area"], reclamo["area_manual"], reclamo["urgencia_manual"]) == ("Software", 1, 0)

    reclamo = db.actualizar(1, {"urgencia": "Alta"})
    assert (reclamo["urgencia"], reclamo["urgencia_manual"]) == ("Alta", 1)


def test_rn07_confirmar_el_valor_de_la_ia_tambien_lo_marca_como_manual(escribir_fila):
    db.crear(VALIDO)
    escribir_fila(1, area="Hardware")
    assert db.actualizar(1, {"area": "Hardware"})["area_manual"] == 1


def test_ca13_un_cambio_rechazado_no_guarda_nada():
    db.crear(VALIDO)
    antes = db.obtener(1)
    with pytest.raises(reglas.CambioNoPermitido):
        db.actualizar(1, {"recomendacion_final": "Reparar", "estado": "Atendido"})
    with pytest.raises(sqlite3.IntegrityError, match="urgencia_valida"):
        db.actualizar(1, {"recomendacion_final": "Reparar", "urgencia": "Crítica"})
    assert db.obtener(1) == antes


def test_ca14_asignar_un_tecnico_cambia_el_estado():
    db.crear(VALIDO)
    reclamo = db.actualizar(1, {"asignado_a": "Luis Gómez"})
    assert (reclamo["estado"], reclamo["asignado_a"]) == ("Asignado", "Luis Gómez")


def test_ca20_descartar_conserva_la_fila():
    db.crear(VALIDO)
    antes = db.actualizar(1, {"asignado_a": "Luis Gómez"})
    db.actualizar(1, {"estado": "Descartado"})
    despues = db.obtener(1)
    assert despues == antes | {"estado": "Descartado", "updated_at": despues["updated_at"]}


def test_rn12_dos_cambios_a_la_vez_no_se_pisan(monkeypatch):
    """Descartar a la vez desde dos hilos: el segundo debe ver el estado que dejó el primero."""
    db.crear(VALIDO)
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
    db.crear(VALIDO)
    antes = db.actualizar(1, {"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})
    despues = db.proponer_recomendacion(1, "Reemplazar el cargador")
    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | {"recomendacion_ia": "Reemplazar el cargador", "updated_at": despues["updated_at"]}
    assert db.obtener(1) == despues


def test_rn12_no_se_propone_en_un_estado_final():
    db.crear(VALIDO)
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
    antes = db.crear(VALIDO)
    despues = db.guardar_triage(1, True, DE_CLAUDE)
    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | DE_CLAUDE | {"updated_at": despues["updated_at"]}
    assert db.obtener(1) == despues


def test_ca32_guardar_la_sugerencia_respeta_los_valores_manuales():
    db.crear(VALIDO | {"area": "Garantía"})
    db.actualizar(1, {"urgencia": "Baja"})
    reclamo = db.guardar_triage(1, True, DE_CLAUDE)
    assert (reclamo["area"], reclamo["area_manual"]) == ("Garantía", 1)
    assert (reclamo["urgencia"], reclamo["urgencia_manual"]) == ("Baja", 1)
    assert reclamo["recomendacion_ia"] == "Reparar la pantalla"


def test_sin_respuesta_de_claude_se_guarda_una_sugerencia_simulada():
    db.crear(VALIDO | {"area": "Facturación"})
    reclamo = db.guardar_triage(1, True, None)
    assert reclamo["triage_origen"] == "simulado"
    assert reclamo["politica_citada"] == "Facturación"  # Usa el área manual de la fila recién leída.
    assert db.guardar_triage(1, False, None)["politica_citada"] == "Plazo de la garantía"


def test_ca44_sin_respuesta_de_claude_se_conserva_su_sugerencia_anterior():
    db.crear(VALIDO)
    antes = db.guardar_triage(1, True, DE_CLAUDE)
    assert db.guardar_triage(1, True, None) == antes
    assert db.obtener(1) == antes


@pytest.mark.parametrize("sugerencia", [DE_CLAUDE, None])
def test_ca34_un_estado_final_no_guarda_el_triage(sugerencia):
    db.crear(VALIDO)
    antes = db.actualizar(1, {"estado": "Descartado"})
    with pytest.raises(reglas.CambioNoPermitido, match="Descartado"):
        db.guardar_triage(1, True, sugerencia)
    assert db.obtener(1) == antes


# Métricas


def test_ca27_indicadores_por_estado():
    # Áreas alternadas, para que el total de un estado sume reclamos de varias áreas.
    for area in ["Hardware", "Software"] * 5:
        db.crear(VALIDO | {"area": area})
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
        db.crear(VALIDO | {"area": area})
    db.actualizar(1, {"estado": "Descartado"})  # RN-24: se cuentan todos los estados

    assert db.metricas()["por_area"] == {
        "Hardware": 5,
        "Software": 2,
        "Garantía": 0,
        "Facturación": 1,
        "Sin clasificar": 2,
    }


def test_ca29_metricas_sin_datos():
    assert db.metricas() == {
        "total": 0,
        "por_estado": {"Pendiente": 0, "Asignado": 0, "Atendido": 0, "Descartado": 0},
        "por_area": {"Hardware": 0, "Software": 0, "Garantía": 0, "Facturación": 0, "Sin clasificar": 0},
    }
