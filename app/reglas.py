"""Reglas de negocio: no usan la red ni la base de datos. Los códigos RN están en specs/business-rules.md."""

from datetime import date, datetime
from typing import Literal, get_args

Area = Literal["Hardware", "Software", "Garantía", "Facturación"]
Urgencia = Literal["Baja", "Media", "Alta"]
Estado = Literal["Pendiente", "Asignado", "Atendido", "Descartado"]

AREAS = get_args(Area)
ESTADOS = get_args(Estado)
ESTADOS_FINALES = ("Atendido", "Descartado")


class CambioNoPermitido(Exception):
    """Los datos son válidos, pero el estado del reclamo no permite el cambio."""


def ahora() -> datetime:
    """Hora local con su zona. Las pruebas la reemplazan para controlar la fecha."""
    return datetime.now().astimezone()


def validar_fecha_compra(texto: str) -> str:
    """RN-02: fecha real, AAAA-MM-DD y no posterior a hoy."""
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        fecha = None
    # fromisoformat también lee formatos como 20260310; por eso se compara con el texto recibido.
    if fecha is None or fecha.isoformat() != texto:
        raise ValueError("debe ser una fecha real con formato AAAA-MM-DD")
    if fecha > ahora().date():
        raise ValueError("no puede ser posterior a hoy")
    return texto


def esta_vigente(fecha_compra: str, created_at: str) -> bool:
    """RN-14: 12 meses desde la compra, con el último día incluido."""
    compra = date.fromisoformat(fecha_compra)
    try:
        ultimo_dia = compra.replace(year=compra.year + 1)
    except ValueError:  # 29 de febrero: el año siguiente no tiene ese día.
        ultimo_dia = date(compra.year + 1, 2, 28)
    # Los primeros 10 caracteres de created_at son la fecha local en que se creó el reclamo.
    return date.fromisoformat(created_at[:10]) <= ultimo_dia


def estado_siguiente(reclamo: dict, cambios: dict) -> str:
    """Devuelve el estado que queda tras la edición, o lanza CambioNoPermitido (RN-10 a RN-13, RN-20)."""
    actual = reclamo["estado"]
    if actual in ESTADOS_FINALES:
        raise CambioNoPermitido(f"El reclamo está {actual} y ya no admite cambios")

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
