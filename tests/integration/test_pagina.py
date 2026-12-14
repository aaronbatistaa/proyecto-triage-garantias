"""Las dos páginas y sus archivos se sirven. Lo que muestra la pantalla se comprueba a mano (CA-07, CA-27 a CA-29, CA-42, CA-46, CA-48, CA-49, CA-55)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import Compra, ReclamoNuevo, app
from app.reglas import MESES_DE_GARANTIA

COMUNES = ["/static/base.css", "/static/comun.js", "/static/icono.svg"]


@pytest.mark.parametrize(
    ("ruta", "propios"),
    [
        ("/", ["/static/landing.css", "/static/landing.js", "/static/letras/besley.woff2"]),
        ("/equipo", ["/static/chart.umd.js", "/static/dashboards.js", "/static/equipo.css", "/static/equipo.js", "/static/facturas.js", "/static/progreso.js", "/static/sesion.js"]),
    ],
)
def test_cada_pagina_y_sus_archivos_se_sirven(ruta, propios):
    with TestClient(app) as cliente:
        pagina = cliente.get(ruta)
        assert pagina.status_code == 200
        assert pagina.headers["content-type"] == "text/html; charset=utf-8"

        # Los archivos salen del HTML, para que una ruta mal escrita en la página también falle.
        archivos = re.findall(r'(?:src|href)="(/static/[^"]+)"', pagina.text)
        assert sorted(archivos) == sorted(COMUNES + propios)
        for archivo in archivos:
            assert cliente.get(archivo).status_code == 200, archivo


def test_los_archivos_que_pide_el_css_se_sirven():
    with TestClient(app) as cliente:
        archivos = re.findall(r'url\("([^"]+)"\)', cliente.get("/static/base.css").text)
        assert set(archivos) == {"letras/besley.woff2", "letras/hanken-grotesk.woff2", "cinta.svg"}
        for archivo in archivos:
            assert cliente.get(f"/static/{archivo}").status_code == 200, archivo


@pytest.fixture
def publica():
    with TestClient(app) as cliente:
        return cliente.get("/").text


def test_la_pagina_publica_pide_justo_los_campos_de_la_api_y_no_enlaza_el_portal(publica):
    plazo, reclamo = publica.split('id="reclamo"')
    campos = r'<(?:input|textarea|select)[^>]* name="(\w+)"'
    assert re.findall(campos, plazo) == list(Compra.model_fields)
    assert re.findall(campos, reclamo) == list(ReclamoNuevo.model_fields)
    assert "/equipo" not in publica
    # Si el JavaScript no carga, la cédula no queda en la dirección ni en la terminal.
    assert publica.count("<form") == publica.count('method="post"') == 2


def test_rn33_primero_se_consulta_el_plazo_y_al_final_se_reclama(publica):
    secciones = re.findall(r'<section [^>]*aria-labelledby="titulo-([\w-]+)"', publica)
    assert secciones == ["inicio", "plazo", "cobertura", "proceso", "reclamo"]


def test_rn33_la_pagina_publica_no_habla_de_la_ia_ni_de_la_prueba(publica):
    texto = re.sub(r"<!--.*?-->|<[^>]+>", " ", publica, flags=re.S).lower()
    for frase in (" ia ", "inteligencia artificial", "claude", "simulad", "universi", "proyecto", "fictici", "fn-10482", "8-000-1001"):
        assert frase not in texto, frase


def test_rn33_el_sombrero_tiene_una_vuelta_por_trimestre(publica):
    assert publica.count('<g class="vuelta">') * 3 == max(MESES_DE_GARANTIA.values())
