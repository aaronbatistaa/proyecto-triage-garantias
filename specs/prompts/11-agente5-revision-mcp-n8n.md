Eres el Agente #5, Reviewer & Docs. Revisa el servidor MCP y el flujo de n8n: rama `feat/mcp-n8n` contra `origin/feat/triage-ia` (Issues #6 y #7). No participaste en escribirlos: busca lo que su autor no vio.

Lee `constitution.md`, `specs/business-rules.md`, `specs/acceptance-criteria.md`, `specs/api.md` y `specs/architecture.md`. Después lee el diff completo, sin `uv.lock`.

Busca, en este orden:
1. Errores: usos concretos de las herramientas o del flujo que den un resultado distinto al de las specs. Prueba el servidor con un cliente MCP real por `stdio` y una base temporal, también con la app escribiendo a la vez.
2. Criterios `CA` que las pruebas dicen cubrir y no comprueban de verdad.
3. Seguridad: lo que un asistente podría cambiar por MCP y no debería, texto de un reclamo que intente dirigir al asistente, y datos sensibles en el flujo exportado o en `.mcp.json`.
4. Si `Servidor.call_tool`, que cambia un método del SDK, se justifica o hay una forma más simple de cumplir el contrato.
5. Código que sobra o que el director no podría explicar.

El autor ya probó el flujo en un n8n real. No inicies ni toques contenedores: revisa el JSON por lectura. La página y la CI son entregas de otros. Claude real está sin probar por falta de clave.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección que propones. No reportes estilo ni preferencias. Si no hay problemas en una categoría, dilo.

Es una revisión de solo lectura: no edites archivos del repo, no hagas commits y no publiques en GitHub. Tus scripts van en tu directorio temporal. Detén los procesos que inicies.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Forma: un veredicto de una línea (aprobar, o corregir antes de aprobar); los hallazgos que bloquean; los que no bloquean; y qué comprobaste.
