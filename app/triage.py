"""Triage de un reclamo: busca en la política, consulta a Claude, valida su respuesta y guarda la sugerencia."""

import json
import logging
import os
from pathlib import Path
from typing import Annotated

import anthropic
import httpx2
from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError

from app import db, politica, reglas

SKILL = Path(__file__).parent.parent / ".claude" / "skills" / "evaluador-garantias" / "SKILL.md"
PLAZO = "Plazo de la garantía"
AVISO_CONSERVADA = "Claude no está disponible. Se conservó la sugerencia anterior."

registro = logging.getLogger(__name__)


def triage_al_crear(reclamo_id: int) -> None:
    """Corre en segundo plano después de crear. Avisa a n8n y, si él no hizo el triage, lo hace aquí (RN-26)."""
    if os.environ.get("N8N_WEBHOOK_URL"):
        try:
            avisar_n8n(reclamo_id)
        except Exception as error:  # Sea cual sea la falla de n8n, el triage se hace igual.
            registro.warning("Reclamo %s: n8n falló y el triage se hace directamente. %r", reclamo_id, error)

    # No importa qué respondió n8n: cuenta si la sugerencia está guardada.
    if db.obtener(reclamo_id)["triage_origen"] is not None:
        return
    try:
        ejecutar_triage(reclamo_id)
    except reglas.CambioNoPermitido as motivo:  # Una persona lo descartó mientras tanto: no es un error.
        registro.warning("Reclamo %s: no se guardó el triage. %s", reclamo_id, motivo)


def avisar_n8n(reclamo_id: int) -> None:
    """Espera hasta 60 s a que n8n pida el triage y responda. Lanza una excepción si falla."""
    app_url = (os.environ.get("APP_URL") or "http://127.0.0.1:8000").rstrip("/")
    aviso = {"reclamo_id": reclamo_id, "triage_url": f"{app_url}/api/reclamos/{reclamo_id}/triage"}
    httpx2.post(os.environ["N8N_WEBHOOK_URL"], json=aviso, timeout=60).raise_for_status()


def ejecutar_triage(reclamo_id: int) -> dict:
    """El mismo triage para n8n, el respaldo directo y el botón. Devuelve el reclamo y un aviso o None."""
    reclamo = db.obtener(reclamo_id)
    reglas.comprobar_que_admite_cambios(reclamo)
    vigente = reglas.esta_vigente(reclamo["tipo"], reclamo["fecha_compra"], reclamo["created_at"])
    try:
        sugerencia = _pedir_sugerencia(reglas.sin_identidad(reclamo)["descripcion"], reclamo["tipo"], vigente)
    except reglas.FallaIA as falla:  # Solo esta: un error de programación no debe parecer un triage simulado.
        registro.warning("Reclamo %s: triage sin Claude. %s", reclamo_id, falla)
        sugerencia = None

    reclamo = db.guardar_triage(reclamo_id, vigente, sugerencia)
    conservada = sugerencia is None and reclamo["triage_origen"] == "claude"
    return {"reclamo": reclamo, "aviso": AVISO_CONSERVADA if conservada else None}


def _pedir_sugerencia(descripcion: str, tipo: str, vigente: bool) -> dict:
    """Busca las secciones, consulta a Claude y devuelve los campos que se guardan. Lanza FallaIA si no se puede."""
    # Claude recibe el título y el texto; la similitud solo sirve para elegir las secciones.
    secciones = [{"seccion": s["seccion"], "texto": s["texto"]} for s in politica.buscar(descripcion)]
    titulos = [seccion["seccion"] for seccion in secciones]
    if not vigente and PLAZO not in titulos:
        # La descripción casi nunca habla del plazo, y Claude solo puede citar lo que recibe.
        secciones += [seccion for seccion in politica.leer_secciones() if seccion["seccion"] == PLAZO]
        titulos.append(PLAZO)

    instrucciones = SKILL.read_text(encoding="utf-8")
    mensaje = {"descripcion": descripcion, "tipo": tipo, "vigente": vigente, "secciones": secciones}
    respuesta = _validar(consultar_claude(instrucciones, mensaje), titulos)
    return {
        "area": respuesta.area,
        "urgencia": respuesta.urgencia,
        "aplica_garantia": int(vigente and not respuesta.excluida),  # RN-16: lo calcula el código.
        "politica_citada": respuesta.politica_citada,
        "recomendacion_ia": respuesta.recomendacion,
        "triage_origen": "claude",
    }


def consultar_claude(instrucciones: str, mensaje: dict) -> str:
    """Devuelve el texto de la respuesta, sin validar. Lanza FallaIA si no la consigue."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise reglas.FallaIA("Falta ANTHROPIC_API_KEY")
    # 40 s de Claude y 10 s de Ollama caben en los 60 s de n8n. Un reintento podría pasarse.
    cliente = anthropic.Anthropic(timeout=40, max_retries=0)
    try:
        # with_raw_response separa hacer la consulta de leer la respuesta: cada parte falla por motivos distintos.
        cruda = cliente.messages.with_raw_response.create(
            model=os.environ.get("CLAUDE_MODEL") or "claude-opus-5-5",
            max_tokens=16000,
            system=instrucciones,
            # En JSON, la descripción queda entre comillas y no se confunde con el resto del mensaje.
            messages=[{"role": "user", "content": json.dumps(mensaje, ensure_ascii=False)}],
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": _esquema(mensaje["secciones"])},
            },
        )
    except anthropic.APIError as error:
        raise reglas.FallaIA(f"La API de Claude falló: {error}") from error
    try:
        respuesta = cruda.parse()
        if respuesta.stop_reason != "end_turn":
            raise reglas.FallaIA(f"Claude no completó la respuesta: {respuesta.stop_reason}")
        return "".join(bloque.text for bloque in respuesta.content if bloque.type == "text")
    except (ValueError, AttributeError, TypeError) as error:
        # ValueError: no es JSON. Los otros dos: el SDK no valida la forma, y falta el contenido o no es un mensaje.
        raise reglas.FallaIA(f"La respuesta de Claude no se pudo leer: {error}") from error


def _esquema(secciones: list[dict]) -> dict:
    """El formato que se le exige a Claude. Solo puede citar las secciones que recibe."""
    campos = {
        "area": {"type": "string", "enum": list(reglas.AREAS)},
        "urgencia": {"type": "string", "enum": list(reglas.URGENCIAS)},
        "excluida": {"type": "boolean"},
        "politica_citada": {"type": "string", "enum": [seccion["seccion"] for seccion in secciones]},
        "recomendacion": {"type": "string"},
    }
    return {"type": "object", "properties": campos, "required": list(campos), "additionalProperties": False}


class RespuestaDeClaude(BaseModel):
    """Lo que debe cumplir la respuesta (RN-27), aunque la API ya haya aplicado el esquema."""

    model_config = ConfigDict(extra="forbid", strict=True)

    area: reglas.Area
    urgencia: reglas.Urgencia
    excluida: bool
    politica_citada: str
    recomendacion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def _validar(texto: str, titulos_enviados: list[str]) -> RespuestaDeClaude:
    try:
        respuesta = RespuestaDeClaude.model_validate_json(texto)
    except ValidationError as error:
        problemas = "; ".join(f"{e['loc']}: {e['msg']}" for e in error.errors())
        raise reglas.FallaIA(f"La respuesta de Claude no es válida. {problemas}") from error
    if respuesta.politica_citada not in titulos_enviados:
        raise reglas.FallaIA(f"Claude citó una sección que no recibió: {respuesta.politica_citada!r}")
    return respuesta
