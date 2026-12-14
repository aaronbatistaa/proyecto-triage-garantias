"""La página y sus archivos se sirven. Lo que muestra la pantalla se comprueba a mano (CA-07, CA-27 a CA-29, CA-42)."""

import re

from fastapi.testclient import TestClient

from app.main import app


def test_la_pagina_y_sus_archivos_se_sirven():
    with TestClient(app) as cliente:
        pagina = cliente.get("/")
        assert pagina.status_code == 200
        assert pagina.headers["content-type"] == "text/html; charset=utf-8"

        # Los archivos salen del HTML, para que una ruta mal escrita en la página también falle.
        archivos = re.findall(r'(?:src|href)="(/static/[^"]+)"', pagina.text)
        assert sorted(archivos) == ["/static/app.js", "/static/chart.umd.js", "/static/estilo.css"]
        for archivo in archivos:
            respuesta = cliente.get(archivo)
            assert respuesta.status_code == 200, archivo
            assert respuesta.headers["content-type"].startswith("text/css" if archivo.endswith(".css") else "text/javascript")
