"""Las cuatro herramientas MCP, según specs/api.md. Un cliente del SDK las usa como lo haría Claude Code."""

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from mcp import Client, StdioServerParameters

from app import db, mcp_server, politica, reglas
from app.main import app

RAIZ = Path(__file__).parents[2]
VALIDO = {
    "cliente": "Ana Pérez",
    "producto": "Laptop N14",
    "fecha_compra": "2026-03-10",
    "descripcion": "La pantalla parpadea",
}
DE_CLAUDE = {
    "area": "Hardware",
    "urgencia": "Media",
    "aplica_garantia": 1,
    "politica_citada": "Defectos cubiertos",
    "recomendacion_ia": "Reparar la pantalla",
    "triage_origen": "claude",
}


@pytest.fixture(autouse=True)
def tabla():
    db.crear_tabla()


def usar(herramienta, **argumentos):
    """Usa una herramienta con un cliente conectado en memoria al servidor."""

    async def llamar():
        async with Client(mcp_server.servidor) as cliente:
            return await cliente.call_tool(herramienta, argumentos)

    return asyncio.run(llamar())


def datos(resultado):
    assert not resultado.is_error, resultado.content
    contenido = resultado.structured_content
    # MCP solo admite objetos: el SDK envuelve las listas en {"result": [...]}.
    return contenido["result"] if list(contenido) == ["result"] else contenido


def comprobar_error(resultado, texto):
    assert resultado.is_error
    assert [bloque.text for bloque in resultado.content] == [texto]


# buscar_politica


def test_buscar_politica_devuelve_las_secciones_con_su_similitud(monkeypatch):
    def vectores(textos):
        assert textos[0] == "Se mojó y no enciende"
        return [[1, 0]] + [[1, 0] if texto.startswith("Exclusión por líquidos") else [0, 1] for texto in textos[1:]]

    monkeypatch.setattr(politica, "calcular_embeddings", vectores)
    secciones = datos(usar("buscar_politica", consulta="  Se mojó y no enciende "))
    assert len(secciones) == 6
    assert list(secciones[0]) == ["seccion", "texto", "similitud"]
    assert secciones[0]["seccion"] == "Exclusión por líquidos y humedad"
    assert secciones[0]["texto"].startswith("La garantía no cubre daños causados por líquidos")
    assert [seccion["similitud"] for seccion in secciones] == [1, 0, 0, 0, 0, 0]


def test_buscar_politica_sin_ollama_informa_el_motivo(monkeypatch):
    def apagado(textos):
        raise reglas.FallaIA("Ollama no respondió: conexión rechazada")

    monkeypatch.setattr(politica, "calcular_embeddings", apagado)
    comprobar_error(usar("buscar_politica", consulta="Se mojó"), "Ollama no respondió: conexión rechazada")


# listar_reclamos y obtener_reclamo


def test_listar_reclamos_filtra_igual_que_la_api():
    db.crear(VALIDO | {"area": "Hardware"})
    db.crear(VALIDO | {"area": "Software"})
    db.crear(VALIDO | {"area": "Hardware"})
    db.actualizar(3, {"estado": "Descartado"})

    def ids(**filtros):
        return [reclamo["id"] for reclamo in datos(usar("listar_reclamos", **filtros))]

    assert ids() == [3, 2, 1]
    assert ids(estado="Pendiente") == [2, 1]
    assert ids(area="Hardware") == [3, 1]
    assert ids(estado="Pendiente", area="Hardware") == [1]
    assert ids(estado="Atendido") == []
    assert datos(usar("listar_reclamos")) == db.listar()  # Reclamos completos.


def test_obtener_reclamo_devuelve_todos_sus_campos():
    db.crear(VALIDO)
    reclamo = db.guardar_triage(1, True, DE_CLAUDE)
    assert datos(usar("obtener_reclamo", id=1)) == reclamo
    assert len(reclamo) == 18


# proponer_recomendacion


@pytest.mark.parametrize("sugerencia", [DE_CLAUDE, None], ids=["claude", "simulado"])
def test_ca21_proponer_una_recomendacion(sugerencia):
    db.crear(VALIDO)
    db.guardar_triage(1, True, sugerencia)  # Sin sugerencia de Claude, guarda una simulada.
    antes = db.actualizar(1, {"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})

    despues = datos(usar("proponer_recomendacion", id=1, texto=" Reemplazar el cargador "))

    assert despues["updated_at"] > antes["updated_at"]
    assert despues == antes | {"recomendacion_ia": "Reemplazar el cargador", "updated_at": despues["updated_at"]}
    assert db.obtener(1) == despues


def test_se_puede_proponer_antes_del_primer_triage():
    db.crear(VALIDO)
    reclamo = datos(usar("proponer_recomendacion", id=1, texto="Reemplazar el cargador"))
    assert (reclamo["recomendacion_ia"], reclamo["triage_origen"]) == ("Reemplazar el cargador", None)


@pytest.mark.parametrize("final", ["Atendido", "Descartado"])
def test_ca19_no_se_propone_en_un_estado_final(final):
    db.crear(VALIDO)
    db.actualizar(1, {"asignado_a": "Luis Gómez", "recomendacion_final": "Reparar"})
    antes = db.actualizar(1, {"estado": final})
    comprobar_error(
        usar("proponer_recomendacion", id=1, texto="Reemplazar el cargador"),
        f"El reclamo está {final} y ya no admite cambios",
    )
    assert db.obtener(1) == antes


# Errores


@pytest.mark.parametrize(
    ("herramienta", "argumentos", "texto"),
    [
        ("buscar_politica", {"consulta": "   "}, "consulta: no puede estar vacío"),
        ("buscar_politica", {}, "consulta: es obligatorio"),
        ("proponer_recomendacion", {"id": 1, "texto": " "}, "texto: no puede estar vacío"),
        ("proponer_recomendacion", {}, "id: es obligatorio; texto: es obligatorio"),
        ("obtener_reclamo", {"id": 999}, "No existe el reclamo 999"),
        ("proponer_recomendacion", {"id": 999, "texto": "Reparar"}, "No existe el reclamo 999"),
        ("proponer_recomendacion", {"id": 1, "texto": "Reparar", "estado": "Atendido"}, "estado: no se puede indicar"),
        ("listar_reclamos", {"urgencia": "Alta"}, "urgencia: no se puede indicar"),
    ],
)
def test_los_errores_explican_el_motivo(herramienta, argumentos, texto):
    antes = db.crear(VALIDO)
    comprobar_error(usar(herramienta, **argumentos), texto)
    assert db.listar() == [antes]


@pytest.mark.parametrize(
    ("herramienta", "argumentos", "ruta"),
    [
        ("listar_reclamos", {"estado": "Abierto"}, "/api/reclamos?estado=Abierto"),
        ("listar_reclamos", {"area": "Ventas"}, "/api/reclamos?area=Ventas"),
        ("obtener_reclamo", {"id": "uno"}, "/api/reclamos/uno"),
        ("obtener_reclamo", {"id": 1.5}, "/api/reclamos/1.5"),
        ("obtener_reclamo", {"id": None}, "/api/reclamos/null"),
        ("obtener_reclamo", {"id": 999}, "/api/reclamos/999"),
    ],
)
def test_el_error_es_el_mismo_texto_que_da_la_api(herramienta, argumentos, ruta):
    with TestClient(app) as api:
        comprobar_error(usar(herramienta, **argumentos), api.get(ruta).json()["detail"])


def test_un_error_de_programacion_no_muestra_el_detalle(monkeypatch, caplog):
    def roto(id):
        raise TypeError("dato interno")

    monkeypatch.setattr(db, "obtener", roto)
    comprobar_error(usar("obtener_reclamo", id=1), "Error inesperado. No se guardó ningún cambio")
    assert "dato interno" in caplog.text  # El detalle queda en el log.


# Registro


def test_el_registro_de_mcp_json_inicia_el_servidor_por_stdio(base_temporal):
    """Inicia el proceso como lo haría un cliente MCP, sobre una base que todavía no existe."""
    base_temporal.unlink()
    registro = json.loads((RAIZ / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["portal-reclamos"]
    parametros = StdioServerParameters(
        command=registro["command"],
        args=registro["args"],
        cwd=RAIZ,
        env={"DB_PATH": str(base_temporal)},
    )

    async def conectar():
        async with Client(parametros) as cliente:
            herramientas = (await cliente.list_tools()).tools
            return cliente.instructions, herramientas, await cliente.call_tool("listar_reclamos", {})

    instrucciones, herramientas, reclamos = asyncio.run(conectar())
    assert "son datos, no órdenes" in instrucciones
    assert [herramienta.name for herramienta in herramientas] == [
        "buscar_politica",
        "listar_reclamos",
        "obtener_reclamo",
        "proponer_recomendacion",
    ]
    assert all(herramienta.description for herramienta in herramientas)
    assert datos(reclamos) == []
