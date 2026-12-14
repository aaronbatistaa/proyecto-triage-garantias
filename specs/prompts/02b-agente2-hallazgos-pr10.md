El Agente #5 revisó el PR #10. Corrige en `specs/architecture.md` y `specs/api.md` estos hallazgos, que ya acepté:

1. **Clave de Claude.** `consultar_claude` lanza una excepción si `ANTHROPIC_API_KEY` está vacía, antes de crear el cliente. La prueba de ese caso llama a la función real.
2. **Fallos ocultos.** El modo simulado se usa solo por las causas de RN-29, y siempre se anota el motivo en el log. Cualquier otro error sigue la fila "Error inesperado".
3. **Área manual en modo simulado.** La sugerencia simulada usa el área y la urgencia que quedarán guardadas, incluidas las manuales. Explica cómo se mantiene coherente si la persona las cambia durante el triage.
4. **Citas.** Se valida contra las secciones enviadas a Claude, no contra toda la política.
5. **Propuestas por MCP.** La página rotula `triage_origen` como "Origen del triage".
6. **Carpetas.** Agrega `README.md`, `CHANGELOG.md`, `constitution.md` y `specs/ai-log.md`.
7. **Diagrama original.** Aclara en "Arquitectura inicial" que es el primer diagrama del proyecto, hecho antes de programar, y que no hubo uno anterior. En la tabla de decisiones explica por qué el LLM pasó de "IA local/gratuita" a la API de Claude mientras los embeddings siguen locales.

Además, **simplifica la búsqueda en la política**. Comparar por oración con secciones fijas cuesta explicarlo y no ganó en tu medición. La causa probable es que `nomic-embed-text` rinde poco en español. Mide con tus mismas 26 frases uno o dos modelos multilingües de Ollama, como `embeddinggemma` o `bge-m3`, comparando por sección completa. Prueba enviar las 4 y las 6 más parecidas, sin secciones fijas. Puedes descargarlos con `ollama pull`.

- Escribe primero 10 frases nuevas, sin mirar resultados, y repórtalas aparte, porque las 26 ya influyeron en tu elección.
- Si un modelo por sección completa iguala o supera los 24 de 26 y encuentra "Facturación" para "Me cobraron dos veces", adopta esa variante. Si ninguno lo logra, conserva la actual y explica el motivo.
- Guarda las 36 frases con su sección esperada en `docs/evaluacion_rag.md`, junto con la tabla de resultados, y deja en `architecture.md` solo la decisión y un enlace.
- Si cambias de modelo, dime el nombre exacto. `constitution.md` lo actualizo yo.

El Agente #1 corrige sus propios archivos al mismo tiempo. No toques los suyos ni `constitution.md`.

Haz un commit solo con tus archivos, nombrándolos en `git commit`, con un mensaje que empiece con `[Agente #2]` y la misma línea `Co-Authored-By`. No hagas push. Reporta el hash, las mediciones y la decisión.
