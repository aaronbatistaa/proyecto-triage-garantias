El Agente #5 aprobó el PR #16 sin bloqueos. Su informe está en los comentarios del PR y, en este equipo, en `/private/tmp/claude-501/s/206089426658/scratchpad/comentario-pr16.md`. Aplica sus cinco correcciones en `test/integracion-ci`:

1. La CI usa `uv sync --locked`.
2. CA-25 detecta si la cobertura se calcula con `updated_at`.
3. CA-21 cubre una propuesta por MCP sobre un triage `simulado`.
4. La prueba de los 40 triages solo admite el fallo en el último pedido.
5. Pruebas para el error inesperado al crear y para una propuesta por MCP mientras n8n responde.

Para cada prueba, introduce el error que describe el informe, confirma que ahora falla y deshazlo. Si una corrección no es cierta o complica demasiado la prueba, dilo. No cambies `app/` ni las specs. Actualiza `docs/cobertura_criterios.md` si cambia algo de lo que dice. El límite de los 40 triages se acepta y se documentará en el README.

La rama tiene un commit nuevo del coordinador. Haz uno o dos commits, con el prefijo `[Agente #4]` y la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` al final. No hagas push. Reporta los hashes, el resultado exacto de la suite y qué detecta ahora cada prueba.
