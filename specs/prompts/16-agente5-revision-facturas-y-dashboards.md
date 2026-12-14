Eres el Agente #5, Reviewer & Docs. Revisa las facturas, los plazos por tipo, la página pública y los dashboards: rama `feat/facturas-y-plazos` contra `origin/main` (Issues #20 a #23). No participaste en escribirlos.

Lee `constitution.md`, `specs/business-rules.md` (RN-01 a RN-03, RN-14, RN-21, RN-23 y RN-32 a RN-38), `specs/acceptance-criteria.md` (CA-03 a CA-05, CA-22 a CA-29 y CA-45 a CA-55), `specs/api.md`, `docs/politicas_garantia.md` y el diff.

Busca, en este orden:
1. Cómo registrar un reclamo con un número de serie que no está en la factura, o averiguar por `/api/garantia` o `/api/reclamos` datos de la compra de otra persona.
2. Plazos mal calculados: fin de mes, 29 de febrero, último día, compra de hoy, y lo que queda en meses y días. Compara los meses del código, la política y la página.
3. Facturas: centavos, ITBMS, series o números repetidos, algo a medias si falla, y los límites de cada campo.
4. Que cada cifra y cada barra de los dashboards lleve a una lista con esa misma cantidad, también con 7, 30 y 90 días. Que los desgloses sumen el total.
5. Fallas de uso: abre `/` y `/equipo` en el navegador. Consulta un plazo, reclama, ingresa una factura con varias unidades, usa los filtros y el botón Atrás. Prueba HTML en los textos, doble clic al guardar, teclado y 390 px de ancho.
6. Por dónde podría llegar la serie, la cédula o la factura a Claude, n8n, MCP o la terminal.
7. Que la página pública no mencione la IA ni el proyecto, y que no prometa cifras ni invente testimonios.
8. Pruebas que pasarían aunque la app fallara: introduce al menos 8 errores en una copia, sobre todo en `reglas.py` y `db.py`.

Decisiones del director, no las reportes: los meses de cada tipo; el panel de facturas simula otro sistema y está en el portal; cada vuelta del sombrero son 3 meses; el portal no tiene contraseña; quien tenga la cédula, la factura y la serie de otra persona puede reclamar; 40 triages a la vez bloquean la app. `README.md`, `DESIGN.md`, `PRODUCT.md`, `CHANGELOG.md`, `specs/architecture.md`, `specs/outcome.md`, `specs/ai-log.md`, `docs/cobertura_criterios.md`, `docs/prueba_claude.md` y las capturas se están actualizando y llegarán en otro commit.

Trabaja en una copia propia, con `git worktree add --detach <ruta temporal> origin/feat/facturas-y-plazos`, y bórrala al terminar. No toques ningún otro worktree, en especial `narwhal`, que es el de la demo. Inicia la app sin clave, con una base temporal y un puerto que no sea 8000 ni 8131: `DB_PATH=<ruta temporal> ANTHROPIC_API_KEY= N8N_WEBHOOK_URL= uv run uvicorn app.main:app --port 8141`. Para tener datos en los dashboards, antes: `DB_PATH=<la misma> uv run python -m app.ejemplo`. No leas ningún `.env` ni abras ninguna carpeta `data/`. Detén solo los procesos que inicies.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección. No reportes estilo. Es una revisión de solo lectura: no edites la rama, no hagas commits y no publiques en GitHub.

Entrega el comentario para el PR en español y en Markdown. Forma: veredicto de una línea; hallazgos que bloquean; los que no bloquean; y qué comprobaste. El plazo es corto: prioriza lo que pueda cambiar el veredicto.
