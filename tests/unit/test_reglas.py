"""Reglas de negocio sin red ni base de datos."""

import time
from datetime import datetime, timedelta

import pytest

from app import reglas

# La fixture `reloj` reemplaza reglas.ahora; aquí se guarda la función real para probarla.
ahora_real = reglas.ahora


@pytest.fixture
def zona_est5(monkeypatch):
    """Zona fija, distinta de UTC. Se restaura al final aunque la prueba falle."""
    with monkeypatch.context() as entorno:
        entorno.setenv("TZ", "EST5")
        time.tzset()
        yield
    time.tzset()


def test_ahora_es_la_hora_local_con_zona(zona_est5):
    momento = ahora_real()
    assert momento.isoformat().endswith("-05:00")
    assert abs(momento - datetime.now().astimezone()) < timedelta(seconds=5)


# Cédula y factura


@pytest.mark.parametrize(
    "cedula", ["8-000-1001", "13-1-1", "10-1234-123456", "PE-000-1005", "E-8-12345", "N-19-1234", "8AV-12-345", "1PI-1-23"]
)
def test_ca04_cedulas_con_formato_valido(cedula):
    assert reglas.validar_cedula(cedula) == reglas.validar_cedula(cedula.lower()) == cedula


@pytest.mark.parametrize(
    "cedula",
    ["80001001", "0-000-1001", "14-000-1001", "8-000", "8-000-1001-1", "8-000-1234567", "8 000 1001", "PEAV-1-1", "A-1-1", "8-٠٠٠-1001", "8-000-1001\n"],
)
def test_ca04_cedulas_con_formato_invalido(cedula):
    with pytest.raises(ValueError, match="8-000-1001"):
        reglas.validar_cedula(cedula)


@pytest.mark.parametrize(
    ("texto", "limpio"),
    [
        ("8 000 1001", "[cédula]"),
        ("80001001 y FN10482", "[cédula] y [factura]"),
        ("factura N.º 10482.", "factura N.º [factura]."),
        ("el 8.000.1001", "el [cédula]"),
        ("Factura Nº10482, cédula8/000/1001", "Factura Nº[factura], cédula[cédula]"),
        ("8_000_1001, 8\u2011000\u20111001 y fn_10482", "[cédula], [cédula] y [factura]"),
        ("8-000-10 01, FN-10.482", "[cédula], [factura]"),
        ("También compré el de FN-10571.", "También compré el de [factura]."),  # Otra compra suya.
        ("modelo 104821, serie 18-000-1001", "modelo 104821, serie 18-000-1001"),  # Son otros números.
    ],
)
def test_ca45_tapa_la_identidad_escrita_de_otras_formas(texto, limpio):
    reclamo = {"cedula": "8-000-1001", "factura": "FN-10482", "descripcion": texto, "recomendacion_ia": texto, "recomendacion_final": texto}
    assert reglas.sin_identidad(reclamo) == {"descripcion": limpio, "recomendacion_ia": limpio, "recomendacion_final": limpio}


def test_ca04_formato_de_factura():
    assert reglas.validar_factura("fn-10482") == "FN-10482"
    for texto in ("10482", "FN10482", "FN-1048", "FN-104821", "FA-10482"):
        with pytest.raises(ValueError, match="FN-10482"):
            reglas.validar_factura(texto)


# Vigencia (RN-14)


@pytest.mark.parametrize(
    ("compra", "creacion", "vigente"),
    [
        pytest.param("2025-12-14", "2026-12-14", True, id="ca22-ultimo-dia"),
        pytest.param("2025-12-14", "2026-12-15", False, id="ca23-dia-siguiente"),
        pytest.param("2024-02-29", "2025-02-28", True, id="ca24-29-de-febrero-ultimo-dia"),
        pytest.param("2024-02-29", "2025-03-01", False, id="ca24-29-de-febrero-dia-siguiente"),
        pytest.param("2026-12-14", "2026-12-14", True, id="rn14-comprado-hoy"),
    ],
)
def test_vigencia(compra, creacion, vigente):
    assert reglas.esta_vigente(compra, f"{creacion}T12:00:00.000000-05:00") is vigente


def test_rn14_la_vigencia_usa_la_fecha_local_y_no_la_utc():
    # En UTC ya es 15 de diciembre, pero en el equipo sigue siendo el último día.
    assert reglas.esta_vigente("2025-12-14", "2026-12-14T22:15:00.000000-05:00") is True


@pytest.mark.parametrize(("compra", "ultimo"), [("2026-03-10", "2027-03-10"), ("2024-02-29", "2025-02-28")])
def test_rn14_ultimo_dia_cubierto(compra, ultimo):
    assert reglas.ultimo_dia(compra).isoformat() == ultimo


# Estados: la tabla de "Actualizar" en specs/api.md


def reclamo(estado, recomendacion_final=None):
    return {"estado": estado, "recomendacion_final": recomendacion_final}


@pytest.mark.parametrize(
    ("actual", "cambios", "esperado"),
    [
        pytest.param(reclamo("Pendiente"), {"asignado_a": "Luis"}, "Asignado", id="ca14"),
        pytest.param(
            reclamo("Pendiente"), {"asignado_a": "Luis", "estado": "Asignado"}, "Asignado", id="ca14-explicito"
        ),
        pytest.param(reclamo("Pendiente"), {"recomendacion_final": "Reparar"}, "Pendiente", id="ca09"),
        pytest.param(reclamo("Pendiente"), {"area": "Software"}, "Pendiente", id="ca11"),
        pytest.param(reclamo("Pendiente"), {"estado": "Pendiente"}, "Pendiente", id="rn10-sin-cambio"),
        pytest.param(reclamo("Asignado"), {"asignado_a": "Marta"}, "Asignado", id="ca15"),
        pytest.param(reclamo("Asignado"), {"estado": "Asignado"}, "Asignado", id="rn10-sigue-asignado"),
        pytest.param(reclamo("Asignado", "Reparar"), {"estado": "Atendido"}, "Atendido", id="ca16-guardada"),
        pytest.param(
            reclamo("Asignado"),
            {"recomendacion_final": "Reparar", "estado": "Atendido"},
            "Atendido",
            id="ca16-misma-edicion",
        ),
        pytest.param(reclamo("Pendiente"), {"estado": "Descartado"}, "Descartado", id="ca20-pendiente"),
        pytest.param(reclamo("Asignado"), {"estado": "Descartado"}, "Descartado", id="ca20-asignado"),
    ],
)
def test_transiciones_permitidas(actual, cambios, esperado):
    assert reglas.estado_siguiente(actual, cambios) == esperado


@pytest.mark.parametrize(
    ("actual", "cambios", "motivo"),
    [
        pytest.param(reclamo("Asignado"), {"estado": "Atendido"}, "recomendación final", id="ca17"),
        pytest.param(reclamo("Pendiente", "Reparar"), {"estado": "Atendido"}, "Pendiente a Atendido", id="ca18-atender"),
        pytest.param(
            reclamo("Pendiente", "Reparar"),
            {"asignado_a": "Luis", "estado": "Atendido"},
            "Pendiente a Atendido",
            id="ca18-asignar-y-atender",
        ),
        pytest.param(reclamo("Pendiente"), {"estado": "Asignado"}, "técnico", id="ca18-sin-tecnico"),
        pytest.param(reclamo("Asignado"), {"estado": "Pendiente"}, "Asignado a Pendiente", id="ca18-volver"),
        pytest.param(
            reclamo("Pendiente"), {"asignado_a": "Luis", "estado": "Pendiente"}, "técnico", id="rn13-contradiccion"
        ),
    ],
)
def test_transiciones_rechazadas(actual, cambios, motivo):
    with pytest.raises(reglas.CambioNoPermitido, match=motivo):
        reglas.estado_siguiente(actual, cambios)


@pytest.mark.parametrize("final", ["Atendido", "Descartado"])
@pytest.mark.parametrize(
    "cambios",
    [
        {"recomendacion_final": "Otra"},
        {"asignado_a": "Marta"},
        {"area": "Software"},
        {"urgencia": "Alta"},
        {"estado": "Pendiente"},
        {"estado": "Asignado"},
        {"estado": "Atendido"},
        {"estado": "Descartado"},
    ],
    ids=str,
)
def test_ca19_un_estado_final_no_admite_cambios(final, cambios):
    with pytest.raises(reglas.CambioNoPermitido, match=final):
        reglas.estado_siguiente(reclamo(final, "Reparar"), cambios)


# Modo simulado (RN-30)


def simular(descripcion, vigente=True, **manuales):
    reclamo = {"descripcion": descripcion, "area": None, "area_manual": 0, "urgencia": None, "urgencia_manual": 0}
    return reglas.simular(reclamo | manuales, vigente)


@pytest.mark.parametrize(
    ("descripcion", "vigente", "area_manual", "area", "urgencia", "aplica", "cita"),
    [
        ("La pantalla parpadea", True, None, "Hardware", "Media", 1, "Defectos cubiertos"),
        ("Se mojó y no enciende", True, None, "Hardware", "Alta", 0, "Exclusión por líquidos y humedad"),
        ("Falla desde la última actualización", True, None, "Software", "Media", 1, "Software y configuración"),
        ("Me cobraron dos veces", True, None, "Facturación", "Media", 1, "Facturación"),
        ("Pido el reembolso del equipo", True, None, "Garantía", "Media", 1, "Reparación, reemplazo o reembolso"),
        ("La tapa tiene un rayón", True, None, "Hardware", "Baja", 0, "Exclusión por desgaste normal"),
        ("La pantalla parpadea", False, None, "Hardware", "Media", 0, "Plazo de la garantía"),
        ("La pantalla parpadea", True, "Facturación", "Facturación", "Media", 1, "Facturación"),
    ],
)
def test_ca41_decisiones_del_modo_simulado(descripcion, vigente, area_manual, area, urgencia, aplica, cita):
    manuales = {"area": area_manual, "area_manual": 1} if area_manual else {}
    sugerencia = simular(descripcion, vigente, **manuales)
    texto = sugerencia.pop("recomendacion_ia")
    assert sugerencia == {
        "area": area,
        "urgencia": urgencia,
        "aplica_garantia": aplica,
        "politica_citada": cita,
        "triage_origen": "simulado",
    }
    assert texto.startswith(f"[Simulado] Área {area}, urgencia {urgencia}. ")
    assert ("no cubre" in texto) is (aplica == 0)
    assert f"«{cita}»" in texto


def test_rn30_un_valor_que_sugirio_la_ia_no_cuenta_como_manual():
    sugerencia = simular("La pantalla parpadea", area="Software", urgencia="Alta")
    assert (sugerencia["area"], sugerencia["urgencia"]) == ("Hardware", "Media")


def test_rn30_la_urgencia_manual_tambien_se_conserva():
    sugerencia = simular("La pantalla parpadea", urgencia="Baja", urgencia_manual=1)
    assert sugerencia["urgencia"] == "Baja"
    assert "urgencia Baja" in sugerencia["recomendacion_ia"]


def test_rn30_no_distingue_mayusculas_ni_tildes():
    assert simular("FALLÓ LA APLICACIÓN")["area"] == "Software"
    # La tilde también puede llegar como un carácter aparte, por ejemplo en textos copiados de macOS.
    assert simular("Se mojó")["politica_citada"] == "Exclusión por líquidos y humedad"


@pytest.mark.parametrize(
    ("descripcion", "campo", "valor"),
    [
        ("La factura del programa", "area", "Facturación"),
        ("Pido el reemplazo, falla el software", "area", "Garantía"),
        ("Tiene un rayón y saca chispas", "urgencia", "Alta"),
        ("Se derramó agua y tiene un golpe", "politica_citada", "Exclusión por líquidos y humedad"),
        ("Se cayó y tiene un rayón", "politica_citada", "Exclusión por golpes y caídas"),
        ("La abrieron en otro taller y hay desgaste", "politica_citada", "Exclusión por reparación de terceros"),
    ],
)
def test_rn30_gana_la_primera_fila_que_coincide(descripcion, campo, valor):
    assert simular(descripcion)[campo] == valor
