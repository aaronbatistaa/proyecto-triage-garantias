"""Todas las lecturas y escrituras de la base. El diseño de sus dos tablas se explica en docs/modelo_datos.md."""

import csv
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app import reglas

# Las ventas de la tienda. En una empresa real saldrían de su sistema de facturación; aquí son ficticias.
COMPRAS_FICTICIAS = Path(__file__).with_name("compras_ficticias.csv")

TABLAS = """
CREATE TABLE IF NOT EXISTS compras (
    factura             TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT factura_no_vacia CHECK (trim(factura) <> ''),
    cedula              TEXT NOT NULL
                        CONSTRAINT cedula_no_vacia CHECK (trim(cedula) <> ''),
    producto            TEXT NOT NULL
                        CONSTRAINT producto_no_vacio CHECK (trim(producto) <> ''),
    fecha_compra        TEXT NOT NULL
                        CONSTRAINT fecha_compra_real CHECK (fecha_compra IS date(fecha_compra))
);

CREATE TABLE IF NOT EXISTS reclamos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cedula              TEXT NOT NULL,
    factura             TEXT NOT NULL REFERENCES compras (factura),
    producto            TEXT NOT NULL,
    fecha_compra        TEXT NOT NULL,
    descripcion         TEXT NOT NULL
                        CONSTRAINT descripcion_no_vacia CHECK (trim(descripcion) <> ''),
    area                TEXT
                        CONSTRAINT area_valida CHECK (area IN ('Hardware', 'Software', 'Garantía', 'Facturación')),
    urgencia            TEXT
                        CONSTRAINT urgencia_valida CHECK (urgencia IN ('Baja', 'Media', 'Alta')),
    area_manual         INTEGER NOT NULL DEFAULT 0
                        CONSTRAINT area_manual_valida CHECK (area_manual IN (0, 1)),
    urgencia_manual     INTEGER NOT NULL DEFAULT 0
                        CONSTRAINT urgencia_manual_valida CHECK (urgencia_manual IN (0, 1)),
    asignado_a          TEXT
                        CONSTRAINT asignado_a_no_vacio CHECK (trim(asignado_a) <> ''),
    estado              TEXT NOT NULL DEFAULT 'Pendiente'
                        CONSTRAINT estado_valido CHECK (estado IN ('Pendiente', 'Asignado', 'Atendido', 'Descartado')),
    aplica_garantia     INTEGER
                        CONSTRAINT aplica_garantia_valida CHECK (aplica_garantia IN (0, 1)),
    politica_citada     TEXT,
    recomendacion_ia    TEXT
                        CONSTRAINT recomendacion_ia_no_vacia CHECK (trim(recomendacion_ia) <> ''),
    recomendacion_final TEXT
                        CONSTRAINT recomendacion_final_no_vacia CHECK (trim(recomendacion_final) <> ''),
    triage_origen       TEXT
                        CONSTRAINT triage_origen_valido CHECK (triage_origen IN ('claude', 'simulado')),
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL,

    CONSTRAINT fecha_compra_no_futura CHECK (fecha_compra <= substr(created_at, 1, 10)),
    CONSTRAINT manual_con_valor CHECK (
        (area_manual = 0 OR area IS NOT NULL)
        AND (urgencia_manual = 0 OR urgencia IS NOT NULL)
    ),
    CONSTRAINT tecnico_segun_estado CHECK (
        (estado = 'Pendiente' AND asignado_a IS NULL)
        OR (estado IN ('Asignado', 'Atendido') AND asignado_a IS NOT NULL)
        OR estado = 'Descartado'
    ),
    CONSTRAINT atendido_con_recomendacion CHECK (
        estado <> 'Atendido' OR recomendacion_final IS NOT NULL
    ),
    CONSTRAINT triage_completo CHECK (
        (triage_origen IS NULL AND aplica_garantia IS NULL AND politica_citada IS NULL)
        OR (triage_origen IS NOT NULL AND aplica_garantia IS NOT NULL AND politica_citada IS NOT NULL
            AND area IS NOT NULL AND urgencia IS NOT NULL AND recomendacion_ia IS NOT NULL)
    )
);
"""


class ReclamoNoExiste(Exception):
    def __init__(self, id: int):
        super().__init__(f"No existe el reclamo {id}")


class CompraNoExiste(Exception):
    """RN-02: el mensaje no dice qué dato falló, para no revelar las compras de otra persona."""

    def __init__(self):
        super().__init__("No encontramos una compra con esa cédula y esa factura. Revisa los dos datos.")


def _ruta() -> Path:
    return Path(os.environ.get("DB_PATH") or "data/reclamos.db")


@contextmanager
def _conexion():
    """Una conexión por operación."""
    # Con isolation_level=None, sqlite3 no abre transacciones por su cuenta: solo las de _transaccion.
    con = sqlite3.connect(_ruta(), isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")  # SQLite no comprueba las claves foráneas si no se le pide.
    try:
        yield con
    finally:
        con.close()


def crear_tablas() -> None:
    """Prepara la base. Si ya existe, conserva sus datos y solo añade las compras que falten."""
    _ruta().parent.mkdir(parents=True, exist_ok=True)
    with COMPRAS_FICTICIAS.open(encoding="utf-8", newline="") as archivo:
        compras = list(csv.DictReader(archivo))
    with _conexion() as con:
        con.executescript(TABLAS)
        con.executemany("INSERT OR IGNORE INTO compras VALUES (:factura, :cedula, :producto, :fecha_compra)", compras)


@contextmanager
def _transaccion():
    """Guarda todo al terminar o, si hay un error, no guarda nada."""
    with _conexion() as con:
        # IMMEDIATE reserva la escritura desde el inicio: nadie más cambia la fila entre leerla y guardarla.
        con.execute("BEGIN IMMEDIATE")
        with con:  # COMMIT si todo sale bien, ROLLBACK si hay una excepción.
            yield con


def _leer(con: sqlite3.Connection, id: int) -> dict:
    try:
        fila = con.execute("SELECT * FROM reclamos WHERE id = ?", (id,)).fetchone()
    except OverflowError:  # El número no cabe en un entero de SQLite, así que tampoco existe.
        fila = None
    if fila is None:
        raise ReclamoNoExiste(id)
    return dict(fila)


def _hora() -> str:
    return reglas.ahora().isoformat(timespec="microseconds")


def _cambiar(con: sqlite3.Connection, id: int, valores: dict) -> dict:
    # Los nombres de columna salen del código, nunca de la persona; los valores van como parámetros.
    columnas = ", ".join(f"{campo} = :{campo}" for campo in valores)
    con.execute(f"UPDATE reclamos SET {columnas} WHERE id = :id", {**valores, "id": id})
    return _leer(con, id)


def crear(cedula: str, factura: str, descripcion: str) -> dict:
    """RN-02: guarda un reclamo Pendiente con los datos de la compra. Si no hay compra, no se inserta nada."""
    with _transaccion() as con:
        cursor = con.execute(
            """
            INSERT INTO reclamos
                (cedula, factura, producto, fecha_compra, descripcion, created_at, updated_at)
            SELECT cedula, factura, producto, fecha_compra, :descripcion, :hora, :hora
            FROM compras
            WHERE cedula = :cedula AND factura = :factura
            """,
            {"cedula": cedula, "factura": factura, "descripcion": descripcion, "hora": _hora()},
        )
        if cursor.rowcount == 0:
            raise CompraNoExiste
        return _leer(con, cursor.lastrowid)


def listar(estado: str | None = None, area: str | None = None) -> list[dict]:
    """RN-21: un filtro nulo no filtra. El id más alto es el reclamo más reciente."""
    with _conexion() as con:
        filas = con.execute(
            """
            SELECT * FROM reclamos
            WHERE (:estado IS NULL OR estado = :estado)
              AND (:area IS NULL OR area = :area)
            ORDER BY id DESC
            """,
            {"estado": estado, "area": area},
        )
        return [dict(fila) for fila in filas]


def obtener(id: int) -> dict:
    with _conexion() as con:
        return _leer(con, id)


def actualizar(id: int, cambios: dict) -> dict:
    """Aplica una edición de la persona. `cambios` solo trae campos editables ya validados (RN-04)."""
    with _transaccion() as con:
        reclamo = _leer(con, id)
        valores = {**cambios, "estado": reglas.estado_siguiente(reclamo, cambios), "updated_at": _hora()}
        # RN-07: lo que indica una persona ya no lo cambia el triage.
        if "area" in cambios:
            valores["area_manual"] = 1
        if "urgencia" in cambios:
            valores["urgencia_manual"] = 1

        return _cambiar(con, id, valores)


def proponer_recomendacion(id: int, texto: str) -> dict:
    """RN-19: guarda una propuesta hecha por MCP. Solo cambia recomendacion_ia."""
    with _transaccion() as con:
        reglas.comprobar_que_admite_cambios(_leer(con, id))
        return _cambiar(con, id, {"recomendacion_ia": texto, "updated_at": _hora()})


def guardar_triage(id: int, vigente: bool, sugerencia: dict | None) -> dict:
    """Guarda la sugerencia de Claude o, si es None, una simulada. Devuelve el reclamo como quedó.

    Vuelve a leer la fila porque el triage tarda y una persona pudo cambiarla mientras tanto.
    """
    with _transaccion() as con:
        reclamo = _leer(con, id)
        reglas.comprobar_que_admite_cambios(reclamo)
        if sugerencia is None:
            if reclamo["triage_origen"] == "claude":  # RN-28: una simulada no reemplaza a una de Claude.
                return reclamo
            sugerencia = reglas.simular(reclamo, vigente)

        valores = {**sugerencia, "updated_at": _hora()}
        # RN-07: el triage nunca cambia un valor manual.
        if reclamo["area_manual"]:
            del valores["area"]
        if reclamo["urgencia_manual"]:
            del valores["urgencia"]
        return _cambiar(con, id, valores)


def metricas() -> dict:
    """RN-23 y RN-24. Todas las claves aparecen, aunque valgan 0."""
    por_estado = dict.fromkeys(reglas.ESTADOS, 0)
    por_area = dict.fromkeys((*reglas.AREAS, "Sin clasificar"), 0)
    with _conexion() as con:
        # Una sola consulta, para que los dos desgloses cuenten los mismos datos.
        for fila in con.execute("SELECT estado, area, COUNT(*) AS cantidad FROM reclamos GROUP BY estado, area"):
            por_estado[fila["estado"]] += fila["cantidad"]
            por_area[fila["area"] or "Sin clasificar"] += fila["cantidad"]
    return {"total": sum(por_estado.values()), "por_estado": por_estado, "por_area": por_area}
