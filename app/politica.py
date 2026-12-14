"""Búsqueda en la política de garantía (RAG). Cómo se eligió el modelo y la cantidad: docs/evaluacion_rag.md."""

import math
import os
from pathlib import Path

import httpx2
from pydantic import BaseModel, ValidationError

from app import reglas

POLITICA = Path(__file__).parent.parent / "docs" / "politicas_garantia.md"
MODELO = "bge-m3"
SECCIONES_POR_BUSQUEDA = 6


def leer_secciones() -> list[dict]:
    """Divide la política por sus títulos `##`. Lo que hay antes del primero es la presentación y se omite."""
    _, *partes = POLITICA.read_text(encoding="utf-8").split("\n## ")
    secciones = []
    for parte in partes:
        titulo, texto = parte.split("\n", 1)
        secciones.append({"seccion": titulo.strip(), "texto": texto.strip()})
    return secciones


class RespuestaDeOllama(BaseModel):
    embeddings: list[list[float]]


def calcular_embeddings(textos: list[str]) -> list[list[float]]:
    """Pide a Ollama un vector por texto. Lanza FallaIA si no está disponible."""
    url = (os.environ.get("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")
    try:
        respuesta = httpx2.post(f"{url}/api/embed", json={"model": MODELO, "input": textos}, timeout=10)
    except httpx2.HTTPError as error:
        raise reglas.FallaIA(f"Ollama no respondió: {error}") from error
    if not respuesta.is_success:  # Por ejemplo, 404 si falta descargar el modelo.
        raise reglas.FallaIA(f"Ollama respondió {respuesta.status_code}: {respuesta.text}")
    try:
        embeddings = RespuestaDeOllama.model_validate_json(respuesta.content).embeddings
    except ValidationError as error:
        raise reglas.FallaIA("Ollama respondió, pero no son embeddings") from error
    if len(embeddings) != len(textos):
        raise reglas.FallaIA(f"Ollama devolvió {len(embeddings)} vectores para {len(textos)} textos")
    return embeddings


def _similitud(a: list[float], b: list[float]) -> float:
    """Similitud coseno: 1 si los dos vectores apuntan en la misma dirección."""
    return math.sumprod(a, b) / (math.hypot(*a) * math.hypot(*b))


def buscar(consulta: str) -> list[dict]:
    """Devuelve las 6 secciones más parecidas a la consulta, de mayor a menor similitud. La usan el triage y MCP."""
    secciones = leer_secciones()
    textos = [f"{seccion['seccion']}\n\n{seccion['texto']}" for seccion in secciones]
    vector_consulta, *vectores = calcular_embeddings([consulta, *textos])
    similitudes = [_similitud(vector_consulta, vector) for vector in vectores]
    orden = sorted(range(len(secciones)), key=lambda i: similitudes[i], reverse=True)
    return [{**secciones[i], "similitud": round(similitudes[i], 2)} for i in orden[:SECCIONES_POR_BUSQUEDA]]
