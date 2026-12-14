Eres el Agente #3, Dev. Implementa el servidor MCP (Issue #6) y el flujo de n8n (Issue #7) en la rama `feat/mcp-n8n` del workspace actual, que parte del triage ya aprobado. El director debe poder explicar cada archivo en vivo.

Lee primero `constitution.md`, `specs/architecture.md`, `specs/api.md` (secciones "Webhook de n8n" y "Herramientas MCP"), `specs/business-rules.md`, `specs/acceptance-criteria.md` y el código de `app/`. Las specs definen el comportamiento; este prompt solo delimita la entrega.

Otro agente construye la página web en paralelo, en otro workspace, y cambia `app/main.py` y `app/static/`. No toques esos archivos.

## Servidor MCP
1. `app/mcp_server.py` con `buscar_politica`, `listar_reclamos`, `obtener_reclamo` y `proponer_recomendacion`, sobre `db.py` y `politica.py`, con el SDK oficial `mcp` y por `stdio`. Consulta la documentación de la versión que instales; no escribas su API de memoria.
2. `.mcp.json` en la raíz, sin secretos y sin rutas propias de este equipo. Debe funcionar aunque no exista `.env`.
3. Pruebas de CA-21 y de la parte MCP de CA-19, más los errores de cada herramienta.
4. Comprueba con un cliente MCP real por `stdio`, sobre una base temporal: lista las herramientas y usa las cuatro.

## Flujo de n8n
1. `n8n/flujo-triage.json` con los nodos que fija `specs/api.md`, sin credenciales ni identificadores de una instalación.
2. Pruébalo en un n8n real con Docker, en un contenedor temporal con nombre propio, sin volúmenes del usuario: importa el archivo, actívalo, inicia la app con `N8N_WEBHOOK_URL` y con `APP_URL` en `http://host.docker.internal:<puerto>`, y crea un reclamo de urgencia alta y otro normal. Comprueba en las ejecuciones de n8n que cada uno tomó su rama y que la app no repitió el triage. Después detén n8n y comprueba que el triage sigue funcionando. Si la app solo escucha en `127.0.0.1` y el contenedor no la alcanza, dilo y busca una solución que no la exponga a la red.
3. Si Docker no está disponible, no lo inicies ni instales nada en su lugar: termina todo lo demás y di claramente que el flujo quedó sin probar.
4. Anota los pasos exactos para importarlo y activarlo, para que el Agente #5 los lleve al README. Ponlos en tu reporte, no en un archivo nuevo.

Sin `.env`, las sugerencias saldrán simuladas: es suficiente para probar ambas piezas. Nunca leas ni muestres el contenido de `.env`.

Trabaja con pruebas primero. Las pruebas automáticas no usan servicios reales. Si una spec es ambigua o contradictoria, pregunta con `ask`; no edites las specs ni la constitución. Detén y elimina los procesos y contenedores que inicies, y solo esos.

Haz commits pequeños, cada uno con un mensaje que empiece con `[Agente #3]` y termine con la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No hagas push.

En tu reporte final incluye: los hashes, el resultado exacto de las pruebas, lo comprobado con el cliente MCP y con n8n reales, lo que quedó sin probar, los pasos para activar el flujo y las decisiones que el director debería conocer.
