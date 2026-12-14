"""Reglas de negocio: no usan la red ni la base de datos. Los códigos RN están en specs/business-rules.md."""

import calendar
import re
import unicodedata
from datetime import date, datetime
from typing import Literal, get_args

Area = Literal["Hardware", "Software", "Garantía", "Facturación"]
Urgencia = Literal["Baja", "Media", "Alta"]
Estado = Literal["Pendiente", "Asignado", "Atendido", "Descartado"]
Tipo = Literal[
    "Electrodoméstico", "Televisor", "Laptop", "Monitor", "Celular",
    "Tableta", "Impresora", "Audio", "Equipo de red", "Accesorio",
]  # fmt: skip

AREAS = get_args(Area)
URGENCIAS = get_args(Urgencia)
ESTADOS = get_args(Estado)
ESTADOS_FINALES = ("Atendido", "Descartado")
SIN_CLASIFICAR = "Sin clasificar"  # Cómo se nombra un área o una urgencia que todavía es nula.
FiltroArea = Literal[Area, "Sin clasificar"]
FiltroUrgencia = Literal[Urgencia, "Sin clasificar"]
FiltroCobertura = Literal["Cubre", "No cubre", "Sin evaluar"]

# RN-14: los plazos en meses. Los mismos números están en la política que lee la IA; una prueba compara los dos.
MESES_DE_GARANTIA: dict[str, int] = {
    "Electrodoméstico": 36,
    "Televisor": 24,
    "Laptop": 24,
    "Monitor": 24,
    "Celular": 12,
    "Tableta": 12,
    "Impresora": 12,
    "Audio": 12,
    "Equipo de red": 12,
    "Accesorio": 6,
}


class CambioNoPermitido(Exception):
    """Los datos son válidos, pero el estado del reclamo no permite el cambio."""


class FallaIA(Exception):
    """Claude u Ollama no dieron un resultado válido (RN-29). Es la única falla que activa el modo simulado."""


def ahora() -> datetime:
    """Hora local con su zona. Las pruebas la reemplazan para controlar la fecha."""
    return datetime.now().astimezone()


def validar_cedula(texto: str) -> str:
    """RN-03: provincia, tomo y asiento, separados por guiones."""
    cedula = texto.upper()
    if not re.fullmatch(r"(([1-9]|1[0-3])(AV|PI)?|PE|E|N)-[0-9]{1,4}-[0-9]{1,6}", cedula):
        raise ValueError("debe llevar guiones, como 8-000-1001")
    return cedula


def validar_factura(texto: str) -> str:
    """RN-03: FN- y cinco cifras."""
    factura = texto.upper()
    if not re.fullmatch(r"FN-[0-9]{5}", factura):
        raise ValueError("debe ser como FN-10482")
    return factura


def validar_serie(texto: str) -> str:
    """RN-03: de 6 a 24 letras, cifras y guiones."""
    serie = texto.upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{4,22}[A-Z0-9]", serie):
        raise ValueError("debe ser como LN14-48207: de 6 a 24 letras, cifras y guiones")
    return serie


def validar_codigo(texto: str) -> str:
    """RN-03: de 2 a 20 letras, cifras y guiones."""
    codigo = texto.upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,18}[A-Z0-9]", codigo):
        raise ValueError("debe ser como LAP-N14: de 2 a 20 letras, cifras y guiones")
    return codigo


def sin_identidad(reclamo: dict) -> dict:
    """RN-32: el reclamo como sale hacia la IA y hacia n8n, sin decir quién reclama.

    Quita los tres campos y los tapa en los textos, porque el cliente puede repetirlos al describir la falla.
    """
    sep = r"[\W_]*"  # Entre cifra y cifra puede haber guiones, espacios, puntos, barras o nada.
    cedula = sep.join(reclamo["cedula"].replace("-", ""))
    cifras = sep.join(reclamo["factura"].removeprefix("FN-"))
    una_factura = rf"FN{sep}\d({sep}\d){{4}}"  # La persona puede mencionar también otra de sus compras.
    serie = sep.join(reclamo["serie"].replace("-", ""))
    # Los tres pueden ir pegados a una letra, como SNLN14-48207. Pegados a otra cifra son otro número.
    # La cédula va primero: una serie que empiece con sus últimas cifras no debe dejar el resto a la vista.
    tapar = [
        (re.compile(rf"(?<!\d){cedula}(?!\d)", re.IGNORECASE), "[cédula]"),
        (re.compile(rf"(?<!\d){serie}(?!\d)", re.IGNORECASE), "[serie]"),
        (re.compile(rf"({una_factura}|(?<!\d){cifras})(?!\d)", re.IGNORECASE), "[factura]"),
    ]
    limpio = {campo: valor for campo, valor in reclamo.items() if campo not in ("cedula", "factura", "serie")}
    for campo in ("descripcion", "recomendacion_ia", "recomendacion_final"):
        for patron, marca in tapar:
            limpio[campo] = limpio[campo] and patron.sub(marca, limpio[campo])
    return limpio


def sumar_meses(dia: date, meses: int) -> date:
    """El mismo día, unos meses después. Si ese mes no lo tiene, como el 31 de febrero, es su último día."""
    anio, mes = divmod(dia.year * 12 + dia.month - 1 + meses, 12)
    mes += 1  # divmod da el mes de 0 a 11.
    return date(anio, mes, min(dia.day, calendar.monthrange(anio, mes)[1]))


def meses_completos(desde: date, hasta: date) -> int:
    """Cuántos meses enteros caben entre las dos fechas."""
    meses = (hasta.year - desde.year) * 12 + hasta.month - desde.month
    return meses if sumar_meses(desde, meses) <= hasta else meses - 1


def ultimo_dia(tipo: str, fecha_compra: str) -> date:
    """RN-14: el último día cubierto, según el tipo de producto."""
    return sumar_meses(date.fromisoformat(fecha_compra), MESES_DE_GARANTIA[tipo])


def esta_vigente(tipo: str, fecha_compra: str, created_at: str) -> bool:
    """RN-14: cuenta la fecha del reclamo, con el último día incluido."""
    # Los primeros 10 caracteres de created_at son la fecha local en que se creó el reclamo.
    return date.fromisoformat(created_at[:10]) <= ultimo_dia(tipo, fecha_compra)


def garantia(tipo: str, fecha_compra: str) -> dict:
    """RN-35: el plazo de un producto y cuánto le queda hoy."""
    hoy, compra, ultimo = ahora().date(), date.fromisoformat(fecha_compra), ultimo_dia(tipo, fecha_compra)
    total = MESES_DE_GARANTIA[tipo]
    vigente = hoy <= ultimo
    meses = meses_completos(hoy, ultimo) if vigente else 0
    return {
        "meses": total,
        "mes": min(meses_completos(compra, hoy) + 1, total),
        "ultimo_dia": ultimo,
        "vigente": vigente,
        "quedan": {"meses": meses, "dias": (ultimo - sumar_meses(hoy, meses)).days if vigente else 0},
        "dias_restantes": (ultimo - hoy).days if vigente else 0,
    }


META_DIARIA = 3  # RN-43: la meta de casos atendidos al día de un técnico que todavía no eligió la suya.


def totales(precios: list[int]) -> dict:
    """RN-37: en centavos enteros, para no perder ninguno al redondear."""
    subtotal = sum(precios)
    itbms = (subtotal * 7 + 50) // 100  # El 7 %. Sumar 50 antes de dividir redondea al centavo más cercano.
    return {"subtotal": subtotal, "itbms": itbms, "total": subtotal + itbms}


def comprobar_que_admite_cambios(reclamo: dict) -> None:
    """RN-12: un estado final no admite ediciones ni triage."""
    if reclamo["estado"] in ESTADOS_FINALES:
        raise CambioNoPermitido(f"El reclamo está {reclamo['estado']} y ya no admite cambios")


def estado_siguiente(reclamo: dict, cambios: dict) -> str:
    """Devuelve el estado que queda tras la edición, o lanza CambioNoPermitido (RN-10 a RN-13, RN-20)."""
    comprobar_que_admite_cambios(reclamo)
    actual = reclamo["estado"]
    asigna = "asignado_a" in cambios
    nuevo = cambios.get("estado") or ("Asignado" if asigna else actual)

    if nuevo == "Descartado":
        return nuevo
    if (actual, nuevo) in (("Pendiente", "Atendido"), ("Asignado", "Pendiente")):
        raise CambioNoPermitido(f"Un reclamo no puede pasar de {actual} a {nuevo}")
    if nuevo == "Pendiente" and asigna:
        raise CambioNoPermitido("Un reclamo con técnico no puede seguir Pendiente")
    if actual == "Pendiente" and nuevo == "Asignado" and not asigna:
        raise CambioNoPermitido("Para pasar a Asignado hay que indicar un técnico")
    if nuevo == "Atendido" and not (reclamo["recomendacion_final"] or cambios.get("recomendacion_final")):
        raise CambioNoPermitido("Para atender el reclamo hace falta una recomendación final")
    return nuevo


# Modo simulado (RN-30): textos fijos, sin IA. En cada tabla gana la primera fila que coincide.

TEXTOS_AREA = {
    "Facturación": ("factura", "cobro", "cobraron"),
    "Garantía": ("reembolso", "reemplazo", "cobertura"),
    "Software": ("software", "programa", "aplicacion", "actualizacion", "firmware"),
}
TEXTOS_URGENCIA = {
    "Alta": ("humo", "chispa", "quema", "calienta", "hinchad", "no enciende"),
    "Baja": ("rayon", "estetic", "consulta"),
}
TEXTOS_EXCLUSION = {
    "Exclusión por líquidos y humedad": ("liquido", "mojo", "derram"),
    "Exclusión por golpes y caídas": ("golpe", "cayo"),
    "Exclusión por reparación de terceros": ("otro taller", "reparado por"),
    "Exclusión por desgaste normal": ("desgaste", "rayon"),
}
SECCION_DEL_AREA = {
    "Facturación": "Facturación",
    "Garantía": "Reparación, reemplazo o reembolso",
    "Software": "Software y configuración",
    "Hardware": "Defectos cubiertos",
}


def sin_tildes(texto: str) -> str:
    # NFD separa cada letra de su tilde; "Mn" es la categoría de las tildes sueltas.
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _primera_coincidencia(tabla: dict, descripcion: str, por_defecto: str | None) -> str | None:
    for valor, textos in tabla.items():
        if any(texto in descripcion for texto in textos):
            return valor
    return por_defecto


def simular(reclamo: dict, vigente: bool) -> dict:
    """Arma una sugerencia sin IA. El área y la urgencia manuales tienen prioridad (RN-07)."""
    descripcion = sin_tildes(reclamo["descripcion"])
    area = reclamo["area"] if reclamo["area_manual"] else _primera_coincidencia(TEXTOS_AREA, descripcion, "Hardware")
    urgencia = (
        reclamo["urgencia"]
        if reclamo["urgencia_manual"]
        else _primera_coincidencia(TEXTOS_URGENCIA, descripcion, "Media")
    )
    exclusion = _primera_coincidencia(TEXTOS_EXCLUSION, descripcion, None)

    aplica = vigente and exclusion is None
    cita = (exclusion or SECCION_DEL_AREA[area]) if vigente else "Plazo de la garantía"
    return {
        "area": area,
        "urgencia": urgencia,
        "aplica_garantia": int(aplica),
        "politica_citada": cita,
        "recomendacion_ia": (
            f"[Simulado] Área {area}, urgencia {urgencia}. "
            f"La garantía {'cubre' if aplica else 'no cubre'} el producto según «{cita}». "
            "Una persona debe revisar el caso."
        ),
        "triage_origen": "simulado",
    }
