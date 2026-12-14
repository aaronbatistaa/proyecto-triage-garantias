"""Búsqueda en la política, con Ollama sustituido."""

import re
import threading
from concurrent.futures import ThreadPoolExecutor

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


@pytest.fixture
def sin_vectores_guardados(monkeypatch):
    """Empieza sin vectores guardados y, al terminar, deja los que había: una prueba no le pasa los suyos a otra."""
    monkeypatch.setattr(politica, "_vectores_guardados", {})


def test_precalentar_calcula_la_politica_una_vez_y_no_cambia_el_resultado(monkeypatch, sin_vectores_guardados):
    pedidos = []

    def vectores(textos, segundos=10):
        pedidos.append((len(textos), segundos))
        return [[len(texto), texto.count("a"), texto.count("e")] for texto in textos]

    monkeypatch.setattr(politica, "calcular_embeddings", vectores)
    consultas = ["No enciende", "Me cobraron dos veces"]
    sin_precalentar = [politica.buscar(consulta) for consulta in consultas]
    politica.precalentar()
    assert [politica.buscar(consulta) for consulta in consultas] == sin_precalentar
    # Antes: la consulta y las 11 secciones cada vez. Después: las 11 una vez, con más tiempo, y solo cada consulta.
    assert pedidos == [(12, 10), (12, 10), (11, 300), (1, 10), (1, 10)]


def test_si_precalentar_falla_no_guarda_nada_y_se_puede_repetir(monkeypatch, sin_vectores_guardados):
    def apagado(textos, segundos=10):
        raise reglas.FallaIA("Ollama apagado")

    with monkeypatch.context() as temporal:
        temporal.setattr(politica, "calcular_embeddings", apagado)
        with pytest.raises(reglas.FallaIA):
            politica.precalentar()
    assert politica._vectores_guardados == {}
    monkeypatch.setattr(politica, "calcular_embeddings", lambda textos, segundos=10: [[1.0] for _ in textos])
    politica.precalentar()
    assert len(politica.buscar("No enciende")) == 7


def test_una_busqueda_espera_a_que_termine_precalentar(monkeypatch, sin_vectores_guardados):
    calculando, seguir = threading.Event(), threading.Event()
    pedidos = []

    def vectores(textos, segundos=10):
        pedidos.append(len(textos))
        if len(textos) == 11:
            calculando.set()
            seguir.wait(5)
        return [[1.0] for _ in textos]

    monkeypatch.setattr(politica, "calcular_embeddings", vectores)
    with ThreadPoolExecutor() as hilos:
        precalentar = hilos.submit(politica.precalentar)
        assert calculando.wait(5)
        busqueda = hilos.submit(politica.buscar, "No enciende")
        with pytest.raises(TimeoutError):
            busqueda.result(timeout=0.1)
        seguir.set()
        precalentar.result(timeout=5)
        assert len(busqueda.result(timeout=5)) == 7
    assert pedidos == [11, 1]


def test_si_la_politica_cambia_no_se_usan_los_vectores_anteriores(monkeypatch, sin_vectores_guardados, tmp_path):
    monkeypatch.setattr(politica, "calcular_embeddings", lambda textos, segundos=10: [[len(t), 1] for t in textos])
    politica.precalentar()
    otra = tmp_path / "politica.md"
    otra.write_text("# Política\n\n## Única sección\n\nTexto nuevo", encoding="utf-8")
    monkeypatch.setattr(politica, "POLITICA", otra)
    assert [seccion["seccion"] for seccion in politica.buscar("No enciende")] == ["Única sección"]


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
