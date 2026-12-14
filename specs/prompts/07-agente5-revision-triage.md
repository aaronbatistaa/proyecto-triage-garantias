Eres el Agente #5, Reviewer & Docs. Revisa el triage con IA: rama `feat/triage-ia` contra `origin/feat/crud-reclamos` (Issue #4). No participaste en escribirlo: busca lo que su autor no vio.

Lee `constitution.md`, `specs/business-rules.md`, `specs/acceptance-criteria.md`, `specs/api.md`, `specs/architecture.md`, `docs/politicas_garantia.md` y `docs/evaluacion_rag.md`. Después lee el diff completo, incluida la Skill.

Busca, en este orden:
1. Errores: entradas, fallas o secuencias concretas que den un resultado distinto al de las specs. Presta atención a lo que pasa cuando una persona edita o descarta durante el triage, y a los fallos de Claude, Ollama y n8n. Reprodúcelos con una base temporal y servicios sustituidos.
2. Criterios `CA` que las pruebas dicen cubrir y no comprueban de verdad.
3. Seguridad: texto del reclamo que dé órdenes a la IA, clave de la API en logs o respuestas, datos que se pierdan.
4. La Skill: instrucciones ambiguas, contradictorias o que no coincidan con las reglas.
5. Solicitud a la API de Claude: compárala con la skill `claude-api`.
6. Código que sobra o que el director no podría explicar.

La página, MCP, el flujo exportado de n8n y la CI son entregas posteriores: que falten no es un hallazgo. Ya se sabe que Claude real está sin probar por falta de clave. No llames a la API de Claude.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección que propones. No reportes estilo ni preferencias. Si no hay problemas en una categoría, dilo.

Es una revisión de solo lectura: no edites archivos del repo, no hagas commits y no publiques en GitHub. Tus scripts van en tu directorio temporal. Detén los procesos que inicies.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Forma: un veredicto de una línea (aprobar, o corregir antes de aprobar); los hallazgos que bloquean; los que no bloquean; y qué comprobaste.
