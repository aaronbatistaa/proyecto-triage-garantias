"""Búsqueda en la política, con Ollama sustituido."""

import re

import httpx2
import pytest

from app import politica, reglas

# La fixture `claude` reemplaza calcular_embeddings; aquí se guarda la función real para probarla.
calcular_embeddings_real = politica.calcular_embeddings


def test_la_politica_se_divide_en_sus_11_secciones():
    secciones = politica.leer_secciones()
    assert len(secciones) == 11
    assert secciones[0]["seccion"] == "Plazo de la garantía"
    assert secciones[0]["texto"].startswith("La duración de la garantía depende del tipo de producto")
    assert secciones[-1]["seccion"] == "Facturación"
    assert not any("##" in seccion["texto"] for seccion in secciones)


def test_rn14_la_politica_dice_los_mismos_plazos_que_el_codigo():
    """Claude lee la política y la app usa reglas.MESES_DE_GARANTIA: los dos deben coincidir."""
    plazos = {}
    for linea in politica.leer_secciones()[0]["texto"].splitlines():
        if encontrado := re.fullmatch(r"- (.+): (\d+) meses\.", linea):
            nombres = encontrado[1].split(" comprado por separado")[0]
            for nombre in re.split(", | y ", nombres):
                plazos[nombre[0].upper() + nombre[1:]] = int(encontrado[2])
    assert plazos == reglas.MESES_DE_GARANTIA


def test_buscar_devuelve_las_7_secciones_mas_parecidas_en_orden(monkeypatch):
    parecido = {
        "Facturación": [1, 0],
        "Software y configuración": [9, 1],  # Vector largo: cuenta la dirección, no el tamaño.
        "Defectos cubiertos": [1, 1],
        "Accesorios y baterías": [1, 2],
        "Comprobante de compra": [1, 3],
        "Plazo de la garantía": [1, 9],
        "Exclusión por golpes y caídas": [0, 1],
    }

    def vectores(textos):
        assert textos[0] == "Me cobraron dos veces"
        return [[1, 0]] + [parecido.get(texto.split("\n")[0], [-1, 0]) for texto in textos[1:]]

    monkeypatch.setattr(politica, "calcular_embeddings", vectores)
    encontradas = politica.buscar("Me cobraron dos veces")
    assert [seccion["seccion"] for seccion in encontradas] == list(parecido)
    assert encontradas[0]["texto"].startswith("Los cobros duplicados")
    # La similitud coseno va de 1 (misma dirección) a -1 y se redondea a dos decimales.
    assert [seccion["similitud"] for seccion in encontradas] == [1.0, 0.99, 0.71, 0.45, 0.32, 0.11, 0.0]


def responder(monkeypatch, respuesta):
    """Sustituye la red: guarda lo que se pide a Ollama y devuelve `respuesta` o la lanza."""
    pedidos = []

    def post(url, **opciones):
        pedidos.append((url, opciones))
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    monkeypatch.setattr(httpx2, "post", post)
    return pedidos


@pytest.mark.parametrize("direccion", ["http://ollama.prueba:1234", "http://ollama.prueba:1234/"])
def test_calcular_embeddings_pide_los_vectores_a_ollama(monkeypatch, direccion):
    monkeypatch.setenv("OLLAMA_URL", direccion)
    pedidos = responder(monkeypatch, httpx2.Response(200, json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]}))
    assert calcular_embeddings_real(["uno", "dos"]) == [[0.1, 0.2], [0.3, 0.4]]
    assert pedidos == [
        ("http://ollama.prueba:1234/api/embed", {"json": {"model": "bge-m3", "input": ["uno", "dos"]}, "timeout": 10})
    ]


@pytest.mark.parametrize(
    ("respuesta", "motivo"),
    [
        (httpx2.ConnectError("conexión rechazada"), "conexión rechazada"),
        (httpx2.ReadTimeout("tiempo agotado"), "tiempo agotado"),
        (httpx2.Response(404, json={"error": 'model "bge-m3" not found'}), "not found"),
        (httpx2.Response(301, headers={"location": "http://otra.prueba"}), "301"),
        (httpx2.Response(200, text="<html>Otra página</html>"), "no son embeddings"),
        (httpx2.Response(200, json={"otro": "contenido"}), "no son embeddings"),
        (httpx2.Response(200, json={"embeddings": None}), "no son embeddings"),
        (httpx2.Response(200, json=[]), "no son embeddings"),
        (httpx2.Response(200, json={"embeddings": []}), "0 vectores para 1 textos"),
    ],
)
def test_ca40_si_ollama_falla_se_lanza_fallaia_con_el_motivo(monkeypatch, respuesta, motivo):
    responder(monkeypatch, respuesta)
    with pytest.raises(reglas.FallaIA, match=motivo):
        calcular_embeddings_real(["uno"])
