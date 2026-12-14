Corrige la página según la revisión del Agente #5 en el PR #13, en la rama `feat/interfaz-web`. El informe completo está en `/private/tmp/claude-501/s/746722680010/scratchpad/revision-interfaz.md`. Comprueba cada hallazgo antes de corregirlo; si alguno no es cierto, dilo en vez de cambiar el código.

Bloquean:
- **1. Doble clic en "Asignar":** pide confirmación al atender, con el mismo diálogo de descartar.
- **2. Dos pestañas:** actualiza el detalle al volver a la pestaña y, al atender, envía también la `recomendacion_final` que la persona tiene en pantalla. Se cierra con lo que vio quien decide.

Corrige también del 3 al 13, con la solución más pequeña. En el 6, si otra pestaña cerró el reclamo, basta con mostrar el texto no guardado junto al error para poder copiarlo.

No añadas funciones nuevas ni dependencias. La rama tiene commits nuevos del coordinador desde tu entrega: parte de su estado actual. Otro agente trabaja en MCP, n8n y pruebas: cambia solo `app/static/` y, si hace falta, `tests/test_pagina.py`.

Comprueba en un navegador real, con una base temporal: los pasos para reproducir los hallazgos 1 a 12, los atributos del 13, y otra vez el ciclo completo de crear, usar la sugerencia, modificar, asignar, atender y descartar, a 1280 y 390 px. Repite una captura solo si lo que muestra cambió. Detén los procesos que inicies.

Haz commits pequeños, con el prefijo `[Agente #3]` y la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` al final. No hagas push.

En tu reporte final incluye: los hashes, el resultado exacto de las pruebas, qué pasó con cada hallazgo y lo que quedó sin probar.
