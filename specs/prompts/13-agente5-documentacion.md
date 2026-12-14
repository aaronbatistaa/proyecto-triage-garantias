Eres el Agente #5, Reviewer & Docs. Escribe la documentación final (Issue #9). Trabajas en un workspace propio que parte de `feat/mcp-n8n`. Antes de empezar:
1. Renombra tu rama con `git branch -m docs/documentacion-final`.
2. Trae la página con `git merge feat/interfaz-web`, con un mensaje que empiece con `[Agente #5]`, y confirma que la suite pasa.

Lee `docs/referencia/enunciado.pdf` y `docs/referencia/descripcion-inicial.md`: son lo que se evalúa. Después, `constitution.md`, `specs/`, el código y `git log`. El historial de los PRs, con sus revisiones y respuestas, está exportado en `historial-prs.md`.

Los lectores son el profesor, que evalúa, y el director, que defenderá el proyecto en una demo de 4 minutos. Escribe en español claro y breve.

Entrega:
1. **`README.md`:** qué es, cómo ejecutarlo en un equipo limpio, cómo probarlo, n8n, MCP, la Skill y dónde está cada entregable. Comprueba cada comando. Incluye:
   - **Clave de Claude:** clave personal de un workspace, no de la organización, en `.env`. Crear `.env` sin sobrescribir uno que ya exista. Sin clave, la app funciona en modo simulado.
   - **Ollama** con `bge-m3`, que ocupa 1,2 GB.
   - **n8n:** importar desde el editor, no por la línea de comandos; si se usa Docker, publicar el puerto con `-p 127.0.0.1:5678:5678` y poner `APP_URL=http://host.docker.internal:8000` (Docker Desktop). Los pasos probados en n8n 3.4.1: crear un flujo, "Import JSON" en el menú "...", "Publish", y poner `N8N_WEBHOOK_URL` en `.env`.
   - **MCP:** Claude Code pide aprobar `portal-reclamos` al abrir el proyecto. Si se cambia `DB_PATH` u `OLLAMA_URL`, hay que añadir `--env-file .env` en `.mcp.json`.
   - **Al actualizar la rama:** recargar la página sin caché.
2. **`CHANGELOG.md`:** cambios por entrega, enlazados a sus PRs.
3. **`specs/ai-log.md`:** el registro del desarrollo con IA. Roles, modelo y herramientas; qué hizo cada agente, con enlaces a su prompt, commits y PR; errores de la IA y cómo se detectaron; decisiones del director; comprobaciones manuales y lo que quedó sin probar. Los casos reales valen más que las generalidades: por ejemplo, el doble clic que cerraba un reclamo, el cambio de `nomic-embed-text` a `bge-m3` y la spec que contradecía a `uv`.
4. **`specs/architecture.md`:** completa "Arquitectura final" con un diagrama Mermaid de lo que existe hoy y las diferencias con la inicial. No cambies la inicial. Corrige solo lo que el código contradiga y repórtalo.

**Solo hechos comprobables.** No inventes decisiones, pruebas ni fechas. Las decisiones del director que constan son:
- Pidió un proyecto sencillo que cumpliera todos los requisitos, sin láminas y explicado con la demo.
- Aceptó que el único servicio de pago sea la API de Claude.
- Aprobó las recomendaciones del coordinador sobre el stack y el uso de Orca.
- Autorizó la fusión del PR #10.
- Respondió los permisos que pidieron los agentes y aprobó el servidor MCP en Claude Code.

No escribas que revisó código o probó la app: eso lo añadirá si ocurre. No incluyas su correo, rutas de su equipo ni identificadores de Orca.

El Agente #4 escribe en paralelo `tests/integration/`, `docs/cobertura_criterios.md` y `.github/workflows/ci.yml`, y mueve pruebas dentro de `tests/`. No los toques. La prueba con Claude real también está pendiente. Deja esos dos resultados en un solo lugar del `ai-log`, marcados como pendientes, para completarlos después.

Trabaja sobre una base temporal. Nunca leas ni muestres un `.env`. No edites el código, las pruebas ni las demás specs: si encuentras un error, repórtalo. Detén los procesos que inicies.

Antes de terminar, sigue tu propio README en una copia limpia, fuera de este workspace y sin `.env`, y comprueba que los enlaces internos y los diagramas Mermaid funcionan.

Haz commits pequeños, con el prefijo `[Agente #5]` y la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` al final. No hagas push. En tu reporte incluye: los hashes, lo que comprobaste y lo que no, los errores que encontraste y lo que el director debe completar o saber explicar.
