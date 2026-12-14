Eres el Agente #3, Dev. Implementa el CRUD de reclamos y las métricas (Issue #3) en la rama `feat/crud-reclamos` del workspace actual. El director debe poder explicar cada archivo en vivo.

Lee primero `constitution.md`, `specs/architecture.md`, `specs/api.md`, `docs/modelo_datos.md`, `specs/business-rules.md` y `specs/acceptance-criteria.md`. Son la fuente de todo el comportamiento; este prompt solo delimita la entrega.

Entrega:
1. La base del proyecto: `pyproject.toml` con Python 3.13 y `uv.lock`, `.env.example` con las variables de la arquitectura y la carpeta `app/`.
2. `app/reglas.py`, `app/db.py` y `app/main.py` con los endpoints de crear, listar, obtener, actualizar, descartar y métricas, según `specs/api.md`. En `reglas.py` incluye también la vigencia (RN-14), que el triage usará después.
3. `tests/unit/` con pruebas de las reglas y de los datos, y las pruebas de la API que necesites para comprobar tu trabajo. Nombra en cada prueba el criterio `CA` que cubre. El Agente #4 escribirá después la suite de integración completa.

Trabaja con pruebas primero: escribe la prueba, comprueba que falla por el motivo esperado y después el código.

Límites:
- El triage, la Skill, la página, MCP, n8n y la CI son entregas posteriores. No dejes archivos vacíos ni código sin uso para ellas. `POST /api/reclamos` guarda y responde, sin tarea en segundo plano todavía.
- Solo las dependencias que esta entrega usa.
- Sin capas ni abstracciones que la arquitectura no pida. Comenta solo lo que el código no deja claro.
- Si una spec es ambigua, imposible o contradictoria, pregunta con `ask`. No edites las specs ni la constitución.

Antes de terminar, ejecuta todas las pruebas, inicia el servidor en un puerto libre y recorre con peticiones reales, sobre una base temporal: crear, listar con filtros, asignar, guardar recomendación, atender, descartar otro y métricas, más un 404, un 409 y un 422. Detén el servidor que iniciaste.

Haz commits pequeños y con sentido, cada uno con un mensaje que empiece con `[Agente #3]` y termine con la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No hagas push.

En tu reporte final incluye: los hashes, el resultado exacto de las pruebas, lo que comprobaste con el servidor real, qué criterios `CA` quedan cubiertos y cuáles no, y las decisiones que el director debería conocer.
