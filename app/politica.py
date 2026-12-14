"""Búsqueda en la política de garantía (RAG). Cómo se eligió el modelo y la cantidad: docs/evaluacion_rag.md."""

import math
import os
import threading
from pathlib import Path

import httpx2
from pydantic import BaseModel, ValidationError

from app import reglas

POLITICA = Path(__file__).parent.parent / "docs" / "politicas_garantia.md"
MODELO = "bge-m3"
SECCIONES_POR_BUSQUEDA = 7

# Los vectores de la política que dejó listos `precalentar`, según sus textos: si la política cambia, no se usan.
_vectores_guardados: dict[tuple[str, ...], list[list[float]]] = {}
# Mientras `precalentar` los calcula, las búsquedas esperan. Si compitieran por la CPU, pasarían de los 10 s.
_candado = threading.Lock()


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


def calcular_embeddings(textos: list[str], segundos: int = 10) -> list[list[float]]:
    """Pide a Ollama un vector por texto. Lanza FallaIA si no está disponible o tarda más de `segundos`."""
    url = (os.environ.get("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")
    try:
        respuesta = httpx2.post(f"{url}/api/embed", json={"model": MODELO, "input": textos}, timeout=segundos)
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


def _textos(secciones: list[dict]) -> list[str]:
    """Lo que se compara con la consulta: el título y el texto de cada sección."""
    return [f"{seccion['seccion']}\n\n{seccion['texto']}" for seccion in secciones]


def precalentar() -> None:
    """Calcula una sola vez los vectores de la política, que no cambian. La llama arranque.py al iniciar el contenedor.

    Con 2 CPU, calcularlos en cada búsqueda tarda de 8 a 10 s, justo el límite; con ellos guardados, menos de 3 s.
    Sin esta llamada, `buscar` da el mismo resultado.
    """
    textos = _textos(leer_secciones())
    # El límite es amplio porque la primera vez Ollama también tiene que cargar el modelo.
    with _candado:
        _vectores_guardados[tuple(textos)] = calcular_embeddings(textos, segundos=300)


def buscar(consulta: str) -> list[dict]:
    """Devuelve las 7 secciones más parecidas a la consulta, de mayor a menor similitud. La usan el triage y MCP."""
    secciones = leer_secciones()
    textos = _textos(secciones)
    with _candado:
        vectores = _vectores_guardados.get(tuple(textos))
    if vectores:
        [vector_consulta] = calcular_embeddings([consulta])
    else:
        vector_consulta, *vectores = calcular_embeddings([consulta, *textos])
    similitudes = [_similitud(vector_consulta, vector) for vector in vectores]
    orden = sorted(range(len(secciones)), key=lambda i: similitudes[i], reverse=True)
    return [{**secciones[i], "similitud": round(similitudes[i], 2)} for i in orden[:SECCIONES_POR_BUSQUEDA]]
