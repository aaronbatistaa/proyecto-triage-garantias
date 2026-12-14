Eres el Agente #5, Reviewer & Docs. Revisa la página pública, la identidad del cliente y el rediseño: rama `feat/landing-cedula` contra `origin/main` (Issues #17 y #18). No participaste en escribirlos.

Lee `constitution.md`, `specs/business-rules.md` (RN-01 a RN-04 y RN-31 a RN-33), `specs/acceptance-criteria.md` (CA-01 a CA-05, CA-45 y CA-46), `specs/api.md`, `PRODUCT.md` y el diff.

Busca, en este orden:
1. Cómo registrar un reclamo sin que la cédula y la factura sean de la misma compra, o averiguar cuál de los dos datos falló. Prueba la API y la página.
2. Por dónde podrían llegar la cédula o la factura a Claude, a n8n, al servidor MCP o a la terminal.
3. Fallas de uso: abre `/` y `/equipo` en el navegador y recorre crear, asignar, atender y descartar. Prueba textos largos, HTML, un doble clic al enviar, volver a registrar, y 390 px de ancho.
4. Pruebas que pasarían aunque la app fallara. Introduce al menos 8 errores en una copia, sobre todo en `db.crear`, `reglas.py` y `mcp_server.py`.
5. Afirmaciones falsas en `README.md`, `CHANGELOG.md`, `specs/architecture.md`, `docs/cobertura_criterios.md` y `specs/ai-log.md`. Código o CSS que nadie usa.

Límites aceptados, no los reportes: el portal no tiene contraseña; quien tenga la cédula y la factura de otra persona puede reclamar; 40 triages a la vez bloquean la app. `DESIGN.md` se está escribiendo y llegará en otro commit. El aspecto visual ya lo revisó otro agente: reporta solo lo que impida usar la página.

Inicia la app sin clave, con una base temporal y un puerto que no sea 8000 ni 8010: `DB_PATH=<ruta temporal> ANTHROPIC_API_KEY= N8N_WEBHOOK_URL= uv run uvicorn app.main:app --port 8021`. No leas ningún `.env` ni abras `data/`. Detén los procesos que inicies.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección. No reportes estilo. Es una revisión de solo lectura: no edites el repo, no hagas commits y no publiques en GitHub.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Forma: veredicto de una línea; hallazgos que bloquean; los que no bloquean; y qué comprobaste. El plazo es corto: prioriza lo que pueda cambiar el veredicto.
