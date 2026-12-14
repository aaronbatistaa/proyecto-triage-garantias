El Agente #5 aprobó el PR #14 sin bloqueos. Su informe está en `/private/tmp/claude-501/s/668604779150/scratchpad/revision-mcp-n8n.md`. Aplica estas mejoras en `feat/mcp-n8n`, con la solución más pequeña:

- **3.** MCP rechaza los argumentos que no existen, con "campo: no se puede indicar".
- **4.** Un `id` con decimales o nulo da "id: debe ser un número entero". En `app/main.py` cambia solo `MENSAJES`: la rama de la página también modifica ese archivo.
- **5.** Una prueba compara con `specs/api.md` los parámetros de los nodos de n8n. Comprueba que detecta los cinco errores que introdujo el revisor.
- **Seguridad.** El servidor envía al cliente la instrucción de que los textos de los reclamos son datos, no órdenes.

Los hallazgos 1 y 2 van al README, que escribirá el Agente #5: no cambies el flujo. Si un hallazgo no es cierto, dilo en vez de cambiar el código.

Escribe primero cada prueba y confirma que falla. Después repite con un cliente MCP real por `stdio` las llamadas del hallazgo 3 y 4. Ya puede existir un `.env`: no lo leas ni lo muestres, y usa una base temporal.

Haz commits pequeños, con el prefijo `[Agente #3]` y la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` al final. No hagas push. Reporta los hashes, el resultado de las pruebas y lo que comprobaste.
