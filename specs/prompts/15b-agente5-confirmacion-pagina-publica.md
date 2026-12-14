Eres el Agente #5, Reviewer & Docs. Confirma las correcciones de tu revisión del PR #19, en la rama `feat/landing-cedula`. Tu informe está publicado como comentario en ese PR. Los cambios están en los commits posteriores a `1f1db33`: léelos con `git log -p 1f1db33..HEAD`.

1. Reproduce cada uno de tus seis hallazgos y di si está resuelto.
2. Intenta que la cédula o la factura lleguen a Claude, a la respuesta del triage, a MCP o a la terminal, escritas de otras formas en la descripción. Escritas con palabras es un límite aceptado y documentado en RN-32.
3. Comprueba que `reglas.sin_identidad` no tape otros números ni vuelva lenta una descripción de 1000 caracteres.
4. Busca errores nuevos causados por estas correcciones, y afirmaciones de los documentos que hayan dejado de ser ciertas.

Las mismas condiciones que antes: app sin clave, con base temporal y en un puerto libre que no sea 8000 ni 8010; no leas `.env` ni abras `data/`; no edites el repo, no hagas commits y no publiques en GitHub; detén lo que inicies.

Escribe el comentario para el PR en un archivo, en español y en Markdown, e indica su ruta con `--report-path`. Empieza con el veredicto en una línea: "Aprobado" o "Corregir antes de aprobar". Prioriza lo que pueda cambiarlo.
