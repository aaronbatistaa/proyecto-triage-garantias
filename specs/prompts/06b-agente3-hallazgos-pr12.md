El Agente #5 revisó el PR #12 y lo aprueba. Aplica estas mejoras, que ya acepté:

1. **Respuestas ilegibles de Ollama y Claude.** Una dirección con barra final, una redirección o una respuesta 200 sin el contenido esperado dan 500. Son fallos del servicio, así que deben lanzar `FallaIA`.
   - En `politica.py`: usa `url.rstrip("/")`, rechaza todo lo que no sea 2xx y convierte en `FallaIA` el error de leer el cuerpo o de no encontrar `embeddings`.
   - En `triage.py`: haz lo mismo con una respuesta de Claude que no se pueda leer.
   - Captura solo alrededor de esa lectura y solo los errores que puede lanzar. Un error de programación debe seguir dando 500.
   - Quita también la barra final de `APP_URL`, que hoy provoca un 404 en n8n.
2. **Skill, cobros con la garantía vencida.** La Skill podría llevar a Claude a no devolver un cobro duplicado. Limita la regla de "solución sin costo" a reparación, reemplazo o reembolso por garantía, y aclara que un error de facturación se corrige aunque el plazo haya vencido, como dice la sección "Facturación" de la política. Revisa que siga siendo coherente con el orden de `politica_citada`.
3. **Dos pruebas.** Comprueba que el esquema enviado tenga `additionalProperties` en `False`, y que un producto vigente no reciba "Plazo de la garantía" si no está entre las 6 secciones más parecidas.

Escribe primero las pruebas y comprueba que fallan por el motivo esperado. No cambies el orden ni el contenido del `enum` de `politica_citada`: se medirá con la API real. No edites las specs.

Haz un commit con un mensaje que empiece con `[Agente #3]` y la misma línea `Co-Authored-By`. No hagas push. Reporta el hash, el resultado de las pruebas y el texto final de la Skill que cambiaste.
