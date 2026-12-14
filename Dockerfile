# Una sola imagen con la app y Ollama. Solo entra lo que nombran los COPY; .dockerignore deja fuera todo lo demás.

# 1. De la imagen oficial de Ollama salen el programa y el modelo de embeddings.
FROM ollama/ollama:0.40.22 AS ollama
# Las carpetas de /usr/lib/ollama son para tarjetas gráficas (varios GB). Para la CPU bastan los archivos sueltos.
RUN find /usr/lib/ollama -mindepth 1 -maxdepth 1 -type d -exec rm -r {} +
# 790764642607 es la versión de bge-m3 que se midió en docs/evaluacion_rag.md. Si publican otra, la construcción falla.
RUN ollama serve & \
    until ollama list > /dev/null 2>&1; do sleep 1; done; \
    ollama pull bge-m3 && ollama list | grep 790764642607

# 2. La app. La imagen de uv no trae Python: lo instala uv, igual que en CI.
FROM ghcr.io/astral-sh/uv:0.13.10-trixie-slim
WORKDIR /app
# El Python de uv trae un SQLite que rechaza fechas como 2026-02-30 (ver ci.yml).
ENV UV_MANAGED_PYTHON=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

# La imagen no trae los certificados. Sin ellos fallan las conexiones seguras con Clerk y con Claude.
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*

COPY --from=ollama /usr/bin/ollama /usr/bin/ollama
COPY --from=ollama /usr/lib/ollama /usr/lib/ollama
COPY --from=ollama /root/.ollama/models /root/.ollama/models

# Las dependencias van antes que el código: si solo cambia el código, no se vuelven a instalar.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache

COPY app app
COPY arranque.py ./
# La app lee estos dos archivos mientras funciona.
COPY docs/politicas_garantia.md docs/
COPY .claude/skills/evaluador-garantias/SKILL.md .claude/skills/evaluador-garantias/

# TZ: la app usa la hora local para saber qué día es hoy. En UTC, la fecha cambiaría a las 7 p. m. de Panamá.
# OLLAMA_HOST: Ollama solo escucha dentro del contenedor. OLLAMA_KEEP_ALIVE: el modelo no sale de la memoria.
# LLAMA_ARG_THREADS: sin él se abre un hilo por cada núcleo de la máquina, no del contenedor. Con 10 hilos en 2 CPU,
# preparar la política tardaba minutos; con 4, 10 s.
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    TZ=America/Panama \
    DB_PATH=/data/reclamos.db \
    OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_NUM_PARALLEL=1 \
    LLAMA_ARG_THREADS=4

CMD ["python", "arranque.py"]
