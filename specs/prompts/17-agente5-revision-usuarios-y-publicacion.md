Eres el Agente #5, Reviewer & Docs. Revisa el inicio de sesión, los roles y la publicación: rama `feat/despliegue-y-usuarios` contra `origin/feat/facturas-y-plazos`, que ya aprobaste. No participaste en escribirlos. El portal se publica en internet hoy: lo principal es que nadie entre ni vea lo que no debe. Tienes unos 25 minutos.

Lee `constitution.md`, `specs/business-rules.md` (RN-39 a RN-42), `specs/acceptance-criteria.md` (CA-56 a CA-60), `specs/api.md` y el diff.

Busca, en este orden:
1. Cómo leer o cambiar algo del portal sin sesión, con una sesión falsa o vencida, o sin rol (`app/personas.py`). Compara la verificación con la documentación de Clerk.
2. Cómo un técnico podría ver, editar, evaluar o atender un reclamo ajeno, asignar, descartar o ver facturas y métricas. Incluye reasignaciones, filtros, textos de error y cambios simultáneos.
3. Configuraciones que dejen el portal abierto en Railway, o que publiquen una clave en la imagen, el log, el navegador o GitHub (`Dockerfile`, `.dockerignore`, `arranque.py`, `publicar.yml`).
4. Fallas de uso por rol en la página: sesión que termina, técnico que deja el equipo, borradores, 390 px. En `tests/integration/test_personas.py` está cómo sustituir a Clerk.
5. Fallas si Clerk u Ollama no responden, o tardan.
6. Afirmaciones falsas en `README.md`, `specs/architecture.md`, `specs/api.md` y `docs/modelo_datos.md`.
7. Pruebas que pasarían aunque la app fallara: introduce al menos 8 errores en una copia, sobre todo en `personas.py`, `main.py` y `db.py`.

Decisiones del director, no las reportes: la página del cliente es pública y sin límite de intentos; el rol se edita en el panel de Clerk; un cambio de rol tarda hasta un minuto; `/docs` es público; sin claves de Clerk, en la computadora, todo está permitido; un solo contenedor con Ollama; Clerk en modo de desarrollo; no se guarda el historial de cambios; n8n y MCP no se publican. `specs/ai-log.md` y las capturas se actualizan después.

Trabaja en una copia propia, con `git worktree add --detach <ruta temporal> origin/feat/despliegue-y-usuarios`, y bórrala al terminar. No toques ningún otro worktree, en especial `narwhal`, que es el de la demo. Inicia la app sin claves, con una base temporal y un puerto que no sea 8000, 8001 ni 8136. No construyas la imagen de Docker ni toques contenedores: ya se probó. No leas ningún `.env` ni abras ninguna carpeta `data/`. No uses los conectores ni las cuentas de Railway o Clerk de este equipo. Detén solo los procesos que inicies.

Reporta solo lo que comprobaste, con archivo y línea, cómo reproducirlo y la corrección. No reportes estilo. Es una revisión de solo lectura: no edites la rama, no hagas commits y no publiques en GitHub.

Entrega el comentario para el PR en español y en Markdown. Forma: veredicto de una línea; hallazgos que bloquean; los que no bloquean; y qué comprobaste. Si encuentras algo que bloquea, avísalo en cuanto lo confirmes, sin esperar al final.
