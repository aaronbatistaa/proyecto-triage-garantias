Revisé tus cuatro archivos y están aprobados por el coordinador, con una corrección en RN-28.

Problema: si el triage se repite y Claude u Ollama fallan, una sugerencia de Claude se reemplaza por una simulada. La persona pierde una sugerencia mejor por una falla temporal.

Cambio: cuando el reclamo ya tiene `triage_origen` `claude` y el nuevo triage terminaría en modo simulado, se conserva toda la sugerencia anterior y la operación informa que Claude no está disponible. Una sugerencia `simulado`, o un reclamo sin triage, sí recibe el resultado simulado.

Actualiza RN-28 y, si hace falta para que no se contradigan, RN-29. Agrega el criterio CA-44 que lo comprueba y ajusta en `specs/outcome.md` el rango de criterios que cite esa sección. No cambies nada más. Repite tu comprobación de RN y CA.

Haz un commit solo con esos archivos, con un mensaje que empiece con `[Agente #1]` y la misma línea `Co-Authored-By`. No hagas push. Reporta el hash y el resultado de la comprobación.
