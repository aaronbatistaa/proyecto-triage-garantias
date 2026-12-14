Completa la documentación en `docs/documentacion-final`. El PR #16 (Issue #8) ya está en `main`, con la CI en verde.

1. Trae `origin/main` con `git merge` y confirma que la suite da 290 pruebas en verde y 1 `xfail`.
2. `specs/ai-log.md`: sustituye "Pendiente de completar" por lo que hizo el Agente #4, con sus commits, prompts (12 y 12b), PR, revisión (prompt 14), errores introducidos por él (24, detectó 23) y por el revisor (39, detectó 35), y el resultado de la CI. Pasa aquí sus comprobaciones a mano, que están en `docs/cobertura_criterios.md`. Actualiza los totales: PRs revisados, hallazgos y pruebas. Añade como error de la IA el límite de los 40 triages: cómo se detectó y que el coordinador recomendó aceptarlo. No digas que el director lo decidió.
3. `README.md`: en "Entregables", la CI, `tests/unit`, `tests/integration` y la tabla de cobertura. En "Límites", el de los 40 triages. Corrige lo que haya cambiado.
4. `CHANGELOG.md`: la entrega del Issue #8.
5. `specs/architecture.md`: corrige la sección de pruebas y el árbol de carpetas si ya no describen lo que hay; por ejemplo, los recorridos usan servidores falsos locales en vez de reemplazar funciones.

El coordinador ya corrigió las descripciones de los PRs #13 y #14. Los diagramas se mirarán en GitHub. Solo hechos comprobables y sin repetir información. Vuelve a comprobar los enlaces internos.

El historial de los PRs está actualizado en `historial-prs.md`. Haz commits pequeños, con el prefijo `[Agente #5]` y la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` al final. No hagas push. Reporta los hashes y lo que comprobaste.
