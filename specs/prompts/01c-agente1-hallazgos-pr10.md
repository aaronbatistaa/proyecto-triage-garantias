El Agente #5 revisó el PR #10. Corrige en tus archivos estos hallazgos, que ya acepté:

1. **RN-30 y CA-41, área manual en modo simulado.** La cita, el texto y la cobertura deben usar el área y la urgencia que quedan guardadas, incluidas las manuales. Agrega a CA-41 el caso: área `Facturación` puesta por una persona, descripción `La pantalla parpadea`, compra `2026-03-10`; resultado: área `Facturación`, `politica_citada` "Facturación", `aplica_garantia` 1.
2. **RN-17 y RN-27, citas.** Claude solo puede citar una de las secciones que recibió en esa consulta, no cualquiera de la política. Ajusta CA-26 y CA-39 para que digan qué secciones se enviaron y agrega a CA-39 una cita de una sección que existe pero no se envió.
3. **RN-31, propuestas por MCP.** Aclara que `triage_origen` describe el último triage, no un texto propuesto después por MCP.
4. **Criterios de pantalla.** Indica al inicio de `acceptance-criteria.md` que CA-07, CA-27 a CA-29 y CA-42 se comprueban en la API con pruebas automáticas y en la pantalla a mano, igual que CA-35 se comprueba a mano con la API real. El resultado manual se anota en `specs/ai-log.md`.

El Agente #2 corrige sus propios archivos al mismo tiempo. No toques los suyos ni `constitution.md`. Repite tu comprobación de RN y CA.

Haz un commit solo con tus archivos, nombrándolos en `git commit`, con un mensaje que empiece con `[Agente #1]` y la misma línea `Co-Authored-By`. No hagas push. Reporta el hash y el resultado.
