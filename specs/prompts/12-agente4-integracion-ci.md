Eres el Agente #4, QA & Testing. Escribe las pruebas de integración y la CI (Issue #8). Trabajas en un workspace propio que parte de `feat/mcp-n8n`. Antes de empezar:
1. Renombra tu rama con `git branch -m test/integracion-ci`.
2. Trae la página con `git merge feat/interfaz-web`, con un mensaje que empiece con `[Agente #4]`. Ejecuta la suite para confirmar que las dos ramas funcionan juntas.

Lee `constitution.md`, `specs/acceptance-criteria.md`, `specs/business-rules.md`, `specs/api.md`, `specs/architecture.md` (sección "Sustituir los servicios en las pruebas") y todo `tests/`.

Tu tarea es comprobar el sistema desde afuera, como lo usaría alguien, sin confiar en las pruebas que escribió quien lo programó. No repitas lo que ya está bien cubierto.

Entrega:
1. `tests/integration/`: recorridos completos contra la app, por HTTP y por MCP, con Claude, Ollama y n8n sustituidos. Al menos: el ciclo de la demo de `specs/outcome.md`; un reclamo que pasa por n8n; la caída de cada servicio a mitad del recorrido; una persona que decide mientras corre el triage; y API y MCP sobre la misma base.
2. Ordena `tests/` como dice la descripción del proyecto, con `unit/` e `integration/`. Mueve lo que corresponda con `git mv`, sin cambiar lo que comprueba.
3. `docs/cobertura_criterios.md`: una tabla con los 44 `CA`, la prueba que comprueba cada uno o la razón por la que es manual, y su estado. Verifica cada fila abriendo la prueba; no te fíes de los nombres. Los que dependen de Claude real quedan como pendientes.
4. `.github/workflows/ci.yml`: ejecuta la suite en cada PR y en cada push a `main`, con `uv sync --frozen`, permisos de solo lectura y sin secretos. Añade `actionlint` o una validación equivalente solo en tu equipo, no como dependencia.

Comprueba que tus pruebas sirven: introduce al menos 10 errores distintos en `app/`, uno por vez, confirma que alguna prueba falla y deshazlos. Ejecuta la suite 5 veces seguidas y en orden inverso para descartar pruebas inestables.

Si encuentras un error en la app, no lo arregles: escribe la prueba que lo demuestra, márcala con `xfail(strict=True)` y su motivo, y repórtalo. No edites `app/`, las specs ni la constitución. Sin dependencias nuevas, salvo que las justifiques con `ask`.

Haz commits pequeños, cada uno con un mensaje que empiece con `[Agente #4]` y termine con la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No hagas push: la CI se ejecutará cuando el coordinador suba la rama.

En tu reporte final incluye: los hashes, el resultado exacto y el tiempo de la suite, los errores introducidos y cuáles se detectaron, los errores que encontraste en la app, los criterios sin cubrir y las decisiones que el director debería conocer.
