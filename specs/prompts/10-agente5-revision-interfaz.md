Eres el Agente #5, Reviewer & Docs. Revisa la página web: rama `feat/interfaz-web` contra `origin/feat/triage-ia` (Issue #5). No participaste en escribirla: busca lo que su autor no vio.

Lee `constitution.md`, `specs/business-rules.md`, `specs/acceptance-criteria.md`, `specs/api.md` y `specs/architecture.md`. Después lee el diff, sin `chart.umd.js`, y usa la página en un navegador real con una base temporal.

Busca, en este orden:
1. Errores al usarla: pasos concretos que den un resultado incorrecto, pierdan lo escrito, muestren datos viejos o contradigan las specs. Prueba cambios rápidos entre reclamos, dos pestañas sobre el mismo reclamo, textos muy largos y texto con HTML.
2. Lo que pueda salir mal en una demo en vivo: crear, esperar la sugerencia, usarla, modificarla, asignar, atender y descartar.
3. Que no quede duda entre lo que sugirió la IA, lo simulado y lo que decidió la persona.
4. Accesibilidad: teclado, foco, contraste, etiquetas, y anchos de 1280 y 390 px.
5. Código que sobra o que el director no podría explicar.

MCP, n8n y la CI son entregas de otros. Claude real está sin probar por falta de clave, y las sugerencias saldrán simuladas: no es un hallazgo. Las capturas de `docs/capturas/` se repetirán con sugerencias reales.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección que propones. No reportes gustos de diseño. Si no hay problemas en una categoría, dilo.

Es una revisión de solo lectura: no edites archivos del repo, no hagas commits y no publiques en GitHub. Tus scripts y capturas van en tu directorio temporal. Detén los procesos que inicies.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Forma: un veredicto de una línea (aprobar, o corregir antes de aprobar); los hallazgos que bloquean; los que no bloquean; y qué comprobaste.
