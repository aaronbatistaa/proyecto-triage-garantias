"""Arranque del contenedor: inicia Ollama en segundo plano y la app como proceso principal."""

import logging
import os
import subprocess
import threading
import time

import httpx2
import uvicorn

from app import politica

registro = logging.getLogger("uvicorn.error")  # El registro que uvicorn ya muestra en la terminal.


def preparar_ollama() -> None:
    """Si algo falla aquí, la app sigue funcionando y el triage usa el modo simulado."""
    inicio = time.monotonic()
    try:
        subprocess.Popen(["ollama", "serve"])
        while not ollama_responde():
            if time.monotonic() - inicio > 60:
                raise TimeoutError("Ollama no respondió en 60 s")
            time.sleep(0.5)
        politica.precalentar()
        registro.info("Ollama y la política están listos en %.0f s", time.monotonic() - inicio)
    except Exception as error:
        registro.warning("No se pudo preparar Ollama. %r", error)


def ollama_responde() -> bool:
    try:
        return httpx2.get("http://127.0.0.1:11434", timeout=2).is_success
    except httpx2.HTTPError:
        return False


if __name__ == "__main__":
    # Va en un hilo de este mismo proceso porque los vectores de la política quedan en la memoria de la app.
    threading.Thread(target=preparar_ollama, daemon=True).start()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT") or 8000),
        # En Railway todo llega por su proxy, que indica si el cliente usó HTTPS. Un solo proceso, por SQLite.
        forwarded_allow_ips="*",
    )
