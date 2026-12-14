"""Fixtures de los recorridos: la app en un servidor real, con sus servicios externos sustituidos."""

import os
import sys

import pytest
import servicios
from mcp import StdioServerParameters
from portal import RAIZ, Portal

from app import politica, triage

# La fixture `claude` de tests/conftest.py reemplaza estas funciones; los recorridos usan las reales.
REALES = [
    (triage, "consultar_claude", triage.consultar_claude),
    (triage, "avisar_n8n", triage.avisar_n8n),
    (politica, "calcular_embeddings", politica.calcular_embeddings),
]


@pytest.fixture
def ollama(monkeypatch):
    ollama = servicios.Ollama(monkeypatch)
    yield ollama
    ollama.cerrar()


@pytest.fixture
def claude_http(monkeypatch):
    claude = servicios.Claude(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "clave-falsa")
    yield claude
    claude.cerrar()


@pytest.fixture
def portal(claude, ollama, claude_http, monkeypatch):
    """La app con Claude y Ollama falsos y sin n8n. Depende de `claude` para deshacer sus reemplazos después."""
    for modulo, nombre, funcion in REALES:
        monkeypatch.setattr(modulo, nombre, funcion)
    portal = Portal()
    monkeypatch.setenv("APP_URL", portal.url)
    yield portal
    claude_http.seguir.set()
    portal.cerrar()


@pytest.fixture
def n8n(portal, monkeypatch):
    n8n = servicios.N8n(monkeypatch)
    yield n8n
    n8n.cerrar()


@pytest.fixture
def servidor_mcp(portal, ollama, base_temporal):
    """Cómo iniciar el servidor MCP en su propio proceso, sobre la misma base que el portal."""
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=RAIZ,
        env={"DB_PATH": str(base_temporal), "OLLAMA_URL": os.environ["OLLAMA_URL"]},
    )
