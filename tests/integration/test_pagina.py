"""Las dos páginas y sus archivos se sirven. Lo que muestra la pantalla se comprueba a mano (CA-07, CA-27 a CA-29, CA-42, CA-46)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

COMUNES = ["/static/base.css", "/static/comun.js", "/static/icono.svg"]


@pytest.mark.parametrize(
    ("ruta", "propios"),
    [
        ("/", ["/static/landing.css", "/static/landing.js", "/static/letras/besley.woff2"]),
        ("/equipo", ["/static/chart.umd.js", "/static/equipo.css", "/static/equipo.js"]),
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


def test_la_pagina_publica_pide_justo_los_campos_de_la_api_y_no_enlaza_el_portal():
    with TestClient(app) as cliente:
        html = cliente.get("/").text
    assert re.findall(r'<(?:input|textarea|select)[^>]* name="(\w+)"', html) == ["cedula", "factura", "descripcion"]
    assert "/equipo" not in html
    assert 'method="post"' in html  # Si el JavaScript no carga, la cédula no queda en la dirección ni en la terminal.


def test_rn33_el_sombrero_tiene_una_vuelta_por_mes():
    with TestClient(app) as cliente:
        assert cliente.get("/").text.count('<g class="vuelta">') == 12
