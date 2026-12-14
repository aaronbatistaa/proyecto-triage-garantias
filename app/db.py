"""Todas las lecturas y escrituras de la base. El diseño de sus cuatro tablas se explica en docs/modelo_datos.md."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from app import reglas

# En una empresa real, las facturas saldrían de su sistema de facturación. Aquí son ficticias: estas vienen con la app
# y el director ingresa otras en el portal.
FACTURAS_FICTICIAS = Path(__file__).with_name("facturas_ficticias.json")

TABLAS = """
CREATE TABLE IF NOT EXISTS facturas (
    factura             TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT factura_no_vacia CHECK (trim(factura) <> ''),
    fecha_compra        TEXT NOT NULL
                        CONSTRAINT fecha_compra_real CHECK (fecha_compra IS date(fecha_compra)),
    cliente             TEXT NOT NULL
                        CONSTRAINT cliente_no_vacio CHECK (trim(cliente) <> ''),
    cedula              TEXT NOT NULL
                        CONSTRAINT cedula_no_vacia CHECK (trim(cedula) <> ''),
    sucursal            TEXT NOT NULL
                        CONSTRAINT sucursal_no_vacia CHECK (trim(sucursal) <> ''),
    forma_pago          TEXT NOT NULL
                        CONSTRAINT forma_pago_valida CHECK (forma_pago IN ('Efectivo', 'Tarjeta', 'Transferencia'))
);

CREATE TABLE IF NOT EXISTS productos (
    serie               TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT serie_no_vacia CHECK (trim(serie) <> ''),
    factura             TEXT NOT NULL REFERENCES facturas (factura),
    codigo              TEXT NOT NULL
                        CONSTRAINT codigo_no_vacio CHECK (trim(codigo) <> ''),
    producto            TEXT NOT NULL
                        CONSTRAINT producto_no_vacio CHECK (trim(producto) <> ''),
    tipo                TEXT NOT NULL
                        CONSTRAINT tipo_valido CHECK (tipo IN (
                            'Electrodoméstico', 'Televisor', 'Laptop', 'Monitor', 'Celular',
                            'Tableta', 'Impresora', 'Audio', 'Equipo de red', 'Accesorio')),
    centavos            INTEGER NOT NULL
                        CONSTRAINT precio_positivo CHECK (centavos > 0)
);

CREATE TABLE IF NOT EXISTS reclamos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cedula              TEXT NOT NULL,
    factura             TEXT NOT NULL REFERENCES facturas (factura),
    serie               TEXT NOT NULL REFERENCES productos (serie),
    codigo              TEXT NOT NULL,
    producto            TEXT NOT NULL,
    tipo                TEXT NOT NULL,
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
    tecnico_id          TEXT,
    decidido_por        TEXT,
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
    CONSTRAINT tecnico_con_nombre CHECK (tecnico_id IS NULL OR asignado_a IS NOT NULL),
    CONSTRAINT atendido_con_recomendacion CHECK (
        estado <> 'Atendido' OR recomendacion_final IS NOT NULL
    ),
    CONSTRAINT triage_completo CHECK (
        (triage_origen IS NULL AND aplica_garantia IS NULL AND politica_citada IS NULL)
        OR (triage_origen IS NOT NULL AND aplica_garantia IS NOT NULL AND politica_citada IS NOT NULL
            AND area IS NOT NULL AND urgencia IS NOT NULL AND recomendacion_ia IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS metas (
    tecnico_id          TEXT PRIMARY KEY NOT NULL,
    diaria              INTEGER NOT NULL
                        CONSTRAINT meta_valida CHECK (diaria BETWEEN 1 AND 20)
);
"""


class ReclamoNoExiste(Exception):
    def __init__(self, id: int):
        super().__init__(f"No existe el reclamo {id}")


class CompraNoExiste(Exception):
    """RN-02: el mensaje no dice qué dato falló, para no revelar las compras de otra persona."""

    def __init__(self):
        super().__init__("No encontramos una compra con esa cédula y esa factura. Revisa los dos datos.")


class SerieNoFacturada(Exception):
    """RN-02: la cédula y la factura ya coincidieron, así que decirlo no revela nada de otra persona."""

    def __init__(self):
        super().__init__("serie: ese número no está en tu factura. Revísalo en la etiqueta del producto")


class FacturaRepetida(Exception):
    """RN-36: el número de la factura o una serie ya están guardados."""


class BaseAnterior(Exception):
    def __init__(self):
        super().__init__(f"{_ruta()} es de una versión anterior. Cámbiale el nombre y la app creará otra base.")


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
    """Prepara la base. Si ya existe, conserva sus datos y solo añade las facturas de ejemplo que falten."""
    _ruta().parent.mkdir(parents=True, exist_ok=True)
    with _conexion() as con:
        columnas = [columna["name"] for columna in con.execute("PRAGMA table_info(reclamos)")]
        primera = con.execute("SELECT 1 FROM sqlite_master WHERE name = 'compras'").fetchone()
        if primera or (columnas and "tecnico_id" not in columnas):
            raise BaseAnterior
        con.executescript(TABLAS)
    for factura in json.loads(FACTURAS_FICTICIAS.read_text(encoding="utf-8")):
        try:
            _guardar_factura(factura)
        except FacturaRepetida:  # Ya se cargó en un inicio anterior.
            pass


@contextmanager
def _transaccion():
    """Guarda todo al terminar o, si hay un error, no guarda nada."""
    with _conexion() as con:
        # IMMEDIATE reserva la escritura desde el inicio: nadie más cambia la fila entre leerla y guardarla.
        con.execute("BEGIN IMMEDIATE")
        with con:  # COMMIT si todo sale bien, ROLLBACK si hay una excepción.
            yield con


def _leer(con: sqlite3.Connection, id: int, solo_de: str | None = None) -> dict:
    """RN-41: con `solo_de`, el reclamo de otro técnico responde lo mismo que uno que no existe."""
    try:
        fila = con.execute("SELECT * FROM reclamos WHERE id = ?", (id,)).fetchone()
    except OverflowError:  # El número no cabe en un entero de SQLite, así que tampoco existe.
        fila = None
    if fila is None or (solo_de and fila["tecnico_id"] != solo_de):
        raise ReclamoNoExiste(id)
    return dict(fila)


def _hora() -> str:
    return reglas.ahora().isoformat(timespec="microseconds")


def _cambiar(con: sqlite3.Connection, id: int, valores: dict) -> dict:
    # Los nombres de columna salen del código, nunca de la persona; los valores van como parámetros.
    columnas = ", ".join(f"{campo} = :{campo}" for campo in valores)
    con.execute(f"UPDATE reclamos SET {columnas} WHERE id = :id", {**valores, "id": id})
    return _leer(con, id)


def _guardar_factura(datos: dict) -> None:
    """RN-36: guarda la factura con todos sus productos, o nada."""
    with _transaccion() as con:
        if con.execute("SELECT 1 FROM facturas WHERE factura = :factura", datos).fetchone():
            raise FacturaRepetida(f"factura: ya existe la {datos['factura']}")
        con.execute(
            "INSERT INTO facturas VALUES (:factura, :fecha_compra, :cliente, :cedula, :sucursal, :forma_pago)", datos
        )
        for numero, producto in enumerate(datos["productos"], 1):
            otra = con.execute("SELECT factura FROM productos WHERE serie = :serie", producto).fetchone()
            if otra:
                donde = "está repetida en esta factura" if otra["factura"] == datos["factura"] else "ya está en otra factura"
                raise FacturaRepetida(f"productos {numero} serie: {producto['serie']} {donde}")
            con.execute(
                "INSERT INTO productos VALUES (:serie, :factura, :codigo, :producto, :tipo, :centavos)",
                {**producto, "factura": datos["factura"], "centavos": round(producto["precio"] * 100)},
            )


def crear_factura(datos: dict) -> dict:
    _guardar_factura(datos)
    return next(factura for factura in listar_facturas() if factura["factura"] == datos["factura"])


def listar_facturas() -> list[dict]:
    """RN-38: cada factura con sus productos, sus totales y la garantía de cada producto a la fecha de hoy."""
    with _conexion() as con:
        facturas = [dict(f) for f in con.execute("SELECT * FROM facturas ORDER BY fecha_compra DESC, factura DESC")]
        productos = [dict(p) for p in con.execute(
            """
            SELECT productos.*, (SELECT COUNT(*) FROM reclamos WHERE reclamos.serie = productos.serie) AS reclamos
            FROM productos
            ORDER BY productos.rowid
            """
        )]  # fmt: skip
    for factura in facturas:
        suyos = [producto for producto in productos if producto["factura"] == factura["factura"]]
        totales = reglas.totales([producto["centavos"] for producto in suyos])
        factura |= {nombre: centavos / 100 for nombre, centavos in totales.items()}
        factura["productos"] = [
            {
                **{campo: producto[campo] for campo in ("serie", "codigo", "producto", "tipo", "reclamos")},
                "precio": producto["centavos"] / 100,
                "garantia": reglas.garantia(producto["tipo"], factura["fecha_compra"]),
            }
            for producto in suyos
        ]
    return facturas


def _productos_comprados(con: sqlite3.Connection, cedula: str, factura: str) -> list[dict]:
    """RN-02: los productos de una factura, solo si es de esa cédula."""
    filas = con.execute(
        """
        SELECT productos.*, facturas.cedula, facturas.fecha_compra
        FROM productos JOIN facturas USING (factura)
        WHERE facturas.cedula = ? AND facturas.factura = ?
        ORDER BY productos.rowid
        """,
        (cedula, factura),
    ).fetchall()
    if not filas:
        raise CompraNoExiste
    return [dict(fila) for fila in filas]


def productos_comprados(cedula: str, factura: str) -> list[dict]:
    with _conexion() as con:
        return _productos_comprados(con, cedula, factura)


def crear(cedula: str, factura: str, serie: str, descripcion: str) -> dict:
    """RN-02: guarda un reclamo Pendiente con los datos de la factura. Si algo no coincide, no se inserta nada."""
    with _transaccion() as con:
        comprados = _productos_comprados(con, cedula, factura)
        producto = next((p for p in comprados if p["serie"] == serie), None)
        if producto is None:
            raise SerieNoFacturada
        cursor = con.execute(
            """
            INSERT INTO reclamos
                (cedula, factura, serie, codigo, producto, tipo, fecha_compra, descripcion, created_at, updated_at)
            VALUES (:cedula, :factura, :serie, :codigo, :producto, :tipo, :fecha_compra, :descripcion, :hora, :hora)
            """,
            {**producto, "descripcion": descripcion, "hora": _hora()},
        )
        return _leer(con, cursor.lastrowid)


def _primer_dia(dias: int | None) -> str | None:
    """RN-23: los últimos 7 días son hoy y los 6 anteriores."""
    return (reglas.ahora().date() - timedelta(days=dias - 1)).isoformat() if dias else None


def listar(
    estado=None, area=None, urgencia=None, tipo=None, tecnico=None, fecha=None, dias=None, cobertura=None,
    solo_de=None,
) -> list[dict]:  # fmt: skip
    """RN-21: un filtro nulo no filtra. El id más alto es el reclamo más reciente."""
    with _conexion() as con:
        filas = con.execute(
            """
            SELECT * FROM reclamos
            WHERE (:estado IS NULL OR estado = :estado)
              AND (:area IS NULL OR coalesce(area, :sin) = :area)
              AND (:urgencia IS NULL OR coalesce(urgencia, :sin) = :urgencia)
              AND (:tipo IS NULL OR tipo = :tipo)
              AND (:tecnico IS NULL OR asignado_a = :tecnico)
              AND (:solo_de IS NULL OR tecnico_id = :solo_de)
              AND (:fecha IS NULL OR substr(created_at, 1, 10) = :fecha)
              AND (:inicio IS NULL OR substr(created_at, 1, 10) >= :inicio)
              AND (:cobertura IS NULL OR :cobertura =
                   CASE aplica_garantia WHEN 1 THEN 'Cubre' WHEN 0 THEN 'No cubre' ELSE 'Sin evaluar' END)
            ORDER BY id DESC
            """,
            {
                "estado": estado, "area": area, "urgencia": urgencia, "tipo": tipo, "tecnico": tecnico, "solo_de": solo_de,
                "fecha": fecha, "inicio": _primer_dia(dias), "cobertura": cobertura, "sin": reglas.SIN_CLASIFICAR,
            },  # fmt: skip
        )
        return [dict(fila) for fila in filas]


def obtener(id: int, solo_de: str | None = None) -> dict:
    with _conexion() as con:
        return _leer(con, id, solo_de)


def actualizar(id: int, cambios: dict, quien: str | None = None, solo_de: str | None = None) -> dict:
    """Aplica una edición de la persona `quien`. `cambios` solo trae campos editables ya validados (RN-04)."""
    with _transaccion() as con:
        reclamo = _leer(con, id, solo_de)
        valores = {**cambios, "estado": reglas.estado_siguiente(reclamo, cambios), "updated_at": _hora()}
        valores["decidido_por"] = quien  # RN-42. Un estado final ya no cambia, así que dice quién lo cerró.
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


def enlazar_tecnicos(nombres: dict[str, str]) -> int:
    """Para los ejemplos: asigna cada reclamo sin usuario al técnico que se llama igual. `nombres` va por id.

    No cuentan las tildes, las mayúsculas ni los espacios. Devuelve cuántos enlazó.
    """

    def igualar(nombre):
        return " ".join(reglas.sin_tildes(nombre).split())

    ids = {igualar(nombre): id for id, nombre in nombres.items()}
    enlazados = 0
    with _transaccion() as con:
        for (nombre,) in con.execute("SELECT DISTINCT asignado_a FROM reclamos WHERE asignado_a <> '' AND tecnico_id IS NULL").fetchall():
            if id := ids.get(igualar(nombre)):
                enlazados += con.execute(
                    "UPDATE reclamos SET tecnico_id = ?, asignado_a = ? WHERE asignado_a = ? AND tecnico_id IS NULL",
                    (id, nombres[id], nombre),
                ).rowcount
    return enlazados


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


def _horas_de_atencion(reclamo) -> float:
    """RN-12: un reclamo atendido ya no cambia, así que su último cambio fue el cierre."""
    abierto = datetime.fromisoformat(reclamo["updated_at"]) - datetime.fromisoformat(reclamo["created_at"])
    return abierto.total_seconds() / 3600


def _promedio(horas: list[float]) -> float | None:
    return round(sum(horas) / len(horas), 2) if horas else None


def progreso(tecnico_id: str) -> dict:
    """RN-43: cómo va un técnico, solo con sus reclamos."""
    with _conexion() as con:
        meta = con.execute("SELECT diaria FROM metas WHERE tecnico_id = ?", (tecnico_id,)).fetchone()
    suyos = listar(solo_de=tecnico_id)
    abiertos = [r for r in suyos if r["estado"] == "Asignado"]
    atendidos = [r for r in suyos if r["estado"] == "Atendido"]
    hoy = reglas.ahora().date()
    por_dia = {(hoy - timedelta(days=n)).isoformat(): 0 for n in range(13, -1, -1)}
    for reclamo in atendidos:
        cierre = reclamo["updated_at"][:10]
        if cierre in por_dia:
            por_dia[cierre] += 1
    antiguo = min(abiertos, key=lambda r: r["created_at"], default=None)
    return {
        "meta": meta["diaria"] if meta else reglas.META_DIARIA,
        "hoy": por_dia[hoy.isoformat()],
        "por_dia": [{"fecha": fecha, "cantidad": cantidad} for fecha, cantidad in por_dia.items()],
        "abiertos": len(abiertos),
        "urgentes": sum(r["urgencia"] == "Alta" for r in abiertos),
        "mas_antiguo": antiguo and {campo: antiguo[campo] for campo in ("id", "producto", "created_at")},
        "atendidos": len(atendidos),
        "horas_atencion": _promedio([_horas_de_atencion(r) for r in atendidos]),
    }


def guardar_meta(tecnico_id: str, diaria: int) -> None:
    with _transaccion() as con:
        con.execute("INSERT OR REPLACE INTO metas VALUES (?, ?)", (tecnico_id, diaria))


def metricas(dias: int | None = None) -> dict:
    """RN-23, RN-24 y RN-34. Con `dias`, solo los reclamos registrados en ese periodo, contando hoy."""
    primer_dia = _primer_dia(dias)
    with _conexion() as con:
        # Una sola consulta, para que todos los desgloses cuenten los mismos datos.
        filas = con.execute(
            """
            SELECT substr(created_at, 1, 10) AS fecha, estado, area, urgencia, tipo, asignado_a,
                   aplica_garantia, created_at, updated_at
            FROM reclamos
            WHERE :inicio IS NULL OR substr(created_at, 1, 10) >= :inicio
            """,
            {"inicio": primer_dia},
        ).fetchall()

    # Termina hoy. Si se atrasó el reloj del equipo, puede haber reclamos de un día posterior.
    ultimo = date.fromisoformat(max([reglas.ahora().date().isoformat(), *(fila["fecha"] for fila in filas)]))
    # Sin límite, desde el reclamo más antiguo y al menos 14 días.
    primer_dia = primer_dia or min([_primer_dia(14), *(fila["fecha"] for fila in filas)])
    inicio = date.fromisoformat(primer_dia)

    # Todas las claves aparecen, aunque valgan 0.
    por_estado = dict.fromkeys(reglas.ESTADOS, 0)
    por_area = dict.fromkeys((*reglas.AREAS, reglas.SIN_CLASIFICAR), 0)
    por_urgencia = dict.fromkeys((*reglas.URGENCIAS, reglas.SIN_CLASIFICAR), 0)
    por_tipo = dict.fromkeys(reglas.MESES_DE_GARANTIA, 0)
    por_dia = {(inicio + timedelta(days=n)).isoformat(): 0 for n in range((ultimo - inicio).days + 1)}
    cobertura = {"Cubre": 0, "No cubre": 0, "Sin evaluar": 0}
    por_tecnico = {}
    horas = []
    for fila in filas:
        por_estado[fila["estado"]] += 1
        por_area[fila["area"] or reglas.SIN_CLASIFICAR] += 1
        por_urgencia[fila["urgencia"] or reglas.SIN_CLASIFICAR] += 1
        por_tipo[fila["tipo"]] += 1
        por_dia[fila["fecha"]] += 1
        cobertura[{1: "Cubre", 0: "No cubre", None: "Sin evaluar"}[fila["aplica_garantia"]]] += 1
        if fila["asignado_a"]:
            suyos = por_tecnico.setdefault(fila["asignado_a"], {"Asignado": 0, "Atendido": 0, "Descartado": 0})
            suyos[fila["estado"]] += 1
        if fila["estado"] == "Atendido":
            horas.append(_horas_de_atencion(fila))

    tecnicos = sorted(por_tecnico.items(), key=lambda par: (-sum(par[1].values()), par[0]))
    return {
        "total": len(filas),
        "por_estado": por_estado,
        "por_area": por_area,
        "por_urgencia": por_urgencia,
        "por_tipo": por_tipo,
        "por_tecnico": [{"tecnico": tecnico, **estados} for tecnico, estados in tecnicos],
        "por_dia": [{"fecha": fecha, "cantidad": cantidad} for fecha, cantidad in por_dia.items()],
        "cobertura": cobertura,
        "horas_atencion": _promedio(horas),
    }
