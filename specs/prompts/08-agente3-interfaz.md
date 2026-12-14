Eres el Agente #3, Dev. Implementa la página web (Issue #5). Trabajas en un workspace propio que parte de `feat/triage-ia`. Antes de empezar, renombra tu rama con `git branch -m feat/interfaz-web`.

Lee primero `constitution.md`, `specs/architecture.md`, `specs/api.md`, `specs/business-rules.md`, `specs/acceptance-criteria.md` y `app/main.py`. Las specs definen el comportamiento; este prompt solo delimita la entrega.

Quién la usa: técnicos de soporte que revisan reclamos uno tras otro, y el director, que la mostrará proyectada en una demo de 4 minutos. Debe entenderse desde lejos y sin explicación.

Entrega `app/static/` con `index.html`, `estilo.css`, `app.js` y `chart.umd.js`, y la ruta `/` en `main.py`:
- **Dashboard:** Total, Pendientes, Asignados, Atendidos y Descartados, y la gráfica por área con `Sin clasificar`. Se actualiza después de cada cambio.
- **Lista:** filtros por estado y área, con urgencia, estado, técnico y origen del triage a la vista. Los casos de urgencia alta se distinguen sin depender solo del color.
- **Formulario** para crear, con los errores de la API junto al formulario y sin perder lo escrito.
- **Detalle:** la sugerencia de la IA y la decisión de la persona, separadas y sin confundirse. Permite usar la sugerencia como punto de partida de la recomendación final, editarla, corregir área y urgencia, asignar, atender, descartar con confirmación y ejecutar el triage. Muestra la cobertura, la política citada y el "Origen del triage"; lo simulado se identifica de inmediato.
- **Estados:** mientras llega la sugerencia, cuando tarda demasiado, el aviso de Claude no disponible, la lista vacía, un error de red y un reclamo cerrado, que no ofrece acciones.

Diseño: una herramienta de trabajo sobria, con buena jerarquía, texto legible y pocos colores con significado. Evita los adornos: degradados, emojis, tarjetas dentro de tarjetas y textos que expliquen la propia interfaz. Debe funcionar con teclado, tener contraste suficiente y verse bien en una pantalla de 1280 px y en un teléfono. Todo el texto visible va en español y con tildes.

Límites:
- JavaScript sin framework ni compilación, en un solo archivo que el director pueda explicar. Sin dependencias nuevas, salvo Chart.js guardado en el repo con su versión y licencia.
- Respeta los tres detalles de la página que fija `specs/architecture.md`: `textContent`, enviar solo lo que cambió y el rótulo "Origen del triage".
- No cambies el comportamiento de la API. Si el contrato no alcanza para algo, pregunta con `ask`. No edites las specs ni la constitución.

Comprueba en un navegador real, con la app y una base temporal, el ciclo completo: crear, ver llegar la sugerencia, modificar la recomendación, asignar, atender, descartar otro y filtrar. Revisa también los estados de la lista anterior, ambos tamaños de pantalla y que la consola no muestre errores. Sin `.env`, las sugerencias saldrán simuladas: es lo esperado. Para ver una de origen `claude`, cambia la fila en tu base temporal. Mira tus propias capturas y corrige lo que no se vea bien.

Guarda en `docs/capturas/` tres capturas de 1280 px: dashboard con lista, detalle con sugerencia y formulario. Usa datos inventados y verosímiles. Detén los procesos que inicies.

Ejecuta todas las pruebas y agrega una que compruebe que `/` y sus archivos se sirven. Haz commits pequeños, cada uno con un mensaje que empiece con `[Agente #3]` y termine con la línea `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No hagas push.

En tu reporte final incluye: los hashes, el resultado de las pruebas, qué comprobaste en el navegador para CA-07, CA-27 a CA-29 y CA-42, lo que no pudiste comprobar y las decisiones que el director debería conocer.
