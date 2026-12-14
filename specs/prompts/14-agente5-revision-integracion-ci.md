Eres el Agente #5, Reviewer & Docs. Revisa las pruebas de integración y la CI: rama `test/integracion-ci` contra `origin/main` (Issue #8). No participaste en escribirlas. El diff incluye la evidencia de `docs/evidencia-real`, que no es de esta entrega.

Lee `constitution.md`, `specs/acceptance-criteria.md`, `specs/business-rules.md`, `docs/cobertura_criterios.md`, `tests/` y `.github/workflows/ci.yml`.

Busca, en este orden:
1. Filas de la tabla de cobertura que no sean ciertas: abre la prueba que citan. Comprueba a fondo al menos 12, con prioridad para IA, permisos humanos, estados y MCP.
2. Pruebas que pasarían aunque la app fallara. Introduce al menos 8 errores distintos de los que probó el Agente #4, en una copia.
3. Pruebas inestables, que dependan de la hora, el orden, un puerto fijo o servicios reales. Confirma que la suite no puede llamar a Claude aunque exista una clave en el entorno.
4. La CI: permisos, secretos, versiones fijadas y si algo puede hacerla pasar en falso.
5. Pruebas movidas que hayan cambiado lo que comprueban, y código que sobra.

Límite conocido: con 40 triages a la vez la app deja de responder (RN-25, marcado con `xfail`). Se acepta para una demo local; comprueba solo que la prueba lo demuestra.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección. No reportes estilo. Es una revisión de solo lectura: no edites el repo, no hagas commits y no publiques en GitHub. No leas ningún `.env`. Detén los procesos que inicies.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Forma: veredicto de una línea; hallazgos que bloquean; los que no bloquean; y qué comprobaste. El plazo es corto: prioriza lo que pueda cambiar el veredicto.
