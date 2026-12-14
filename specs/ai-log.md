# AI Development Log

Cómo se construyó el proyecto con agentes de IA. Todo lo que está aquí se puede comprobar en los commits, en los comentarios de los PRs, en los [prompts](prompts) o en los documentos enlazados. Las fechas son del 2026-12-14.

## En resumen

- Un director humano, un coordinador y cinco roles de agente. Todos los agentes usaron Claude Opus 5.5.
- Primero las specs, después el código. Los PRs #10 a #14, el #16, el #19, el #24 y el #28 los revisó un agente que no los había escrito.
- Las revisiones de los nueve PRs dejaron 84 hallazgos. Tres bloqueaban, dos en la página y uno de privacidad, y se corrigieron antes de aprobar.
- Lo más útil fue separar a quien escribe de quien revisa, y pedir que cada hallazgo viniera con los pasos para reproducirlo.

## Equipo y herramientas

| Rol | Qué hizo |
|---|---|
| Director: Aaron Batista | Decidió el alcance, el costo y las fusiones ([decisiones](#decisiones-del-director)) |
| Coordinador | Escribió la constitución y los prompts, repartió los hallazgos e integró las ramas |
| Agente #1, Product & Specs | Resultado esperado, reglas, criterios y política de garantía |
| Agente #2, Architect | Arquitectura, contrato de la API, modelo de datos y medición del RAG |
| Agente #3, Dev | API, triage, Skill, página, MCP y n8n |
| Agente #4, QA | Pruebas de integración, tabla de cobertura y CI |
| Agente #5, Reviewer & Docs | Revisión de los nueve PRs y esta documentación |

| Herramienta | Para qué |
|---|---|
| Claude Code con Claude Opus 5.5 | Ejecutar a cada agente |
| Orca | Repartir las tareas y dar a los agentes workspaces separados |
| GitHub | Issues, ramas, PRs y comentarios de revisión |
| Ollama con `bge-m3` | Embeddings de la app, y medirlos para elegir el modelo |

La app usa el mismo modelo de Claude, pero por la API y con otra función: evaluar reclamos.

### Cómo se trabajó

1. El coordinador escribe un prompt con la entrega, los límites y lo que hay que comprobar. Se guarda en [`specs/prompts/`](prompts).
2. Un agente trabaja en su rama y reporta qué comprobó y qué no.
3. El Agente #5 revisa sin editar nada, y su informe se publica en el PR.
4. El coordinador decide qué se corrige y el autor lo corrige, con una prueba cuando es posible.
5. El PR se fusiona con la autorización del director.

### Cómo leer los commits

Los agentes trabajaron en el equipo del director, así que Git lo muestra como autor de todos los commits. Quién hizo cada uno lo dice el prefijo del mensaje: `[Coordinador]` o `[Agente #N]`. La línea `Co-Authored-By` indica el modelo. `[Humano]` se reserva para cambios hechos por el director. El suyo es [`b56a4bf`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/b56a4bf), que agrega su [reflexión](reflexion-director.md): lo hizo desde GitHub y quedó sin la etiqueta. Partió de un borrador del Coordinador.

## Qué hizo cada agente

| Entrega | Quién | Prompts | Commits | PR |
|---|---|---|---|---|
| Constitución | Coordinador | — | [`2593d82`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/2593d82), [`b5aa73e`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/b5aa73e) | [PR #10](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/10) |
| Specs del producto | Agente #1 | [01](prompts/01-agente1-specs-producto.md), [01b](prompts/01b-agente1-correccion.md), [01c](prompts/01c-agente1-hallazgos-pr10.md) | [`e11b885`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/e11b885), [`4244859`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/4244859), [`5ddb440`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5ddb440) | [PR #10](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/10) |
| Arquitectura y datos | Agente #2 | [02](prompts/02-agente2-arquitectura.md), [02b](prompts/02b-agente2-hallazgos-pr10.md) | [`5b4d173`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5b4d173), [`85543f0`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/85543f0) | [PR #10](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/10) |
| CRUD y métricas | Agente #3 | [04](prompts/04-agente3-crud.md), [04b](prompts/04b-agente3-hallazgos-pr11.md) | [`2498e27`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/2498e27) a [`73f4b72`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/73f4b72), [`a6e3a3f`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/a6e3a3f) | [PR #11](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/11) |
| Triage y Skill | Agente #3 | [06](prompts/06-agente3-triage.md), [06b](prompts/06b-agente3-hallazgos-pr12.md) | [`5f9b15a`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5f9b15a) a [`7ac6f96`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/7ac6f96), [`1ca5746`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/1ca5746) | [PR #12](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/12) |
| Página web | Agente #3 | [08](prompts/08-agente3-interfaz.md), [08b](prompts/08b-agente3-interfaz-correcciones.md), [08c](prompts/08c-agente3-interfaz-retoques.md) | [`92eb7f8`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/92eb7f8) a [`95c7a95`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/95c7a95), [`4359327`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/4359327) a [`9bbda1b`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/9bbda1b), [`eb3b8b9`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/eb3b8b9) | [PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13) |
| MCP y n8n | Agente #3 | [09](prompts/09-agente3-mcp-n8n.md), [09b](prompts/09b-agente3-mcp-n8n-mejoras.md) | [`7f5ec12`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/7f5ec12) a [`0b0b290`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/0b0b290), [`44af12c`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/44af12c) a [`e3a9869`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/e3a9869) | [PR #14](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/14) |
| Prueba con Claude real | Coordinador | — | [`2b54fb4`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/2b54fb4), [`5f473f8`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5f473f8) | [PR #12](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/12) y [PR #16](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/16) |
| Integración y CI | Agente #4 | [12](prompts/12-agente4-integracion-ci.md), [12b](prompts/12b-agente4-refuerzos-pr16.md) | [`29dc7c3`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/29dc7c3) a [`1eb955c`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/1eb955c), [`61ca8e4`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/61ca8e4) y [`9d0732d`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/9d0732d) | [PR #16](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/16) |
| Página pública y rediseño | Coordinador, con dos subagentes de diseño | — | [`7fafec5`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/7fafec5) en adelante | [PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19) |
| Facturas, plazos y dashboards | Coordinador | — | Rama `feat/facturas-y-plazos` | [PR #24](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/24) |
| Usuarios, publicación y Mi progreso | Coordinador, con dos subagentes | — | [`722d9b0`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/722d9b0) en adelante | [PR #28](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/28) |
| Documentación | Agente #5 | [13](prompts/13-agente5-documentacion.md), [13b](prompts/13b-agente5-documentacion-cierre.md) | Commits con `[Agente #5]` | Issue [#9](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/9) |

Las revisiones del Agente #5 son comentarios en cada PR, no commits:

| PR | Prompt | Resultado |
|---|---|---|
| [PR #10](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/10) | [03](prompts/03-agente5-revision-specs.md) | Aprobado, 10 hallazgos |
| [PR #11](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/11) | [05](prompts/05-agente5-revision-crud.md) | Aprobado, 3 hallazgos. De 62 errores introducidos a propósito, las pruebas detectaron 43; de los demás salieron 2 hallazgos |
| [PR #12](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/12) | [07](prompts/07-agente5-revision-triage.md) | Aprobado, 5 hallazgos. Las pruebas detectaron 36 de 38 errores introducidos |
| [PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13) | [10](prompts/10-agente5-revision-interfaz.md), [10b](prompts/10b-agente5-confirmacion-interfaz.md) | **Corregir antes de aprobar:** 13 hallazgos, 2 bloqueaban. Aprobado en la segunda vuelta, con 2 nuevos |
| [PR #14](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/14) | [11](prompts/11-agente5-revision-mcp-n8n.md) | Aprobado, 5 hallazgos. Las pruebas detectaron los 7 errores introducidos en el código de MCP |
| [PR #16](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/16) | [14](prompts/14-agente5-revision-integracion-ci.md) | Aprobado, 5 hallazgos. Las pruebas detectaron 35 de 39 errores introducidos; desde [`9d0732d`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/9d0732d) detectan también los otros cuatro |
| [PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19) | [15](prompts/15-agente5-revision-pagina-publica.md), [15b](prompts/15b-agente5-confirmacion-pagina-publica.md) | **Corregir antes de aprobar:** 6 hallazgos, 1 bloqueaba. En la segunda vuelta ese seguía a medias y hubo 3 nuevos. Aprobado en la tercera, con 2 observaciones. De 28 errores introducidos, las pruebas detectaron 22; de los demás, tres pasaron a ser pruebas |
| [PR #24](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/24) | [16](prompts/16-agente5-revision-facturas-y-dashboards.md), [16b](prompts/16b-agente5-confirmacion-facturas-y-dashboards.md) | Aprobado, 10 hallazgos. Aprobado también en la segunda vuelta, con 4 nuevos que se corrigieron después. De 32 errores introducidos, las pruebas detectaron 28; dos de los demás pasaron a ser pruebas |
| [PR #28](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/28) | [17](prompts/17-agente5-revision-usuarios-y-publicacion.md), [17b](prompts/17b-agente5-confirmacion-usuarios-y-progreso.md) | Aprobado, 11 hallazgos, ya atendidos. Aprobado también en la segunda vuelta, con 5 nuevos: dos corregidos y tres [pendientes](#lo-que-no-se-corrigió). De 24 errores introducidos, las pruebas detectaron 15; casi todos los demás pasaron a ser pruebas |

## Errores de la IA y cómo se detectaron

### La IA podía recibir la cédula

La página prometía que Claude no recibe la cédula ni la factura. La app quitaba esos dos campos, pero si el cliente los escribía en la descripción ("soy 8-000-1001…"), llegaban igual. La prueba pasaba porque su descripción no los incluía.

- **Detección:** el Agente #5, al registrar un reclamo con esa descripción ([PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19)).
- **Corrección:** la app los tapa en los textos antes de enviarlos a Claude, a n8n o por MCP, aunque estén escritos sin guiones. La página pide no repetirlos. En la segunda vuelta, el Agente #5 mostró que formas tan comunes como `Nº10482` o `8/000/1001` todavía pasaban, y se ampliaron. Los límites que quedan están en [RN-32](business-rules.md).

### Un doble clic cerraba el reclamo

"Asignar" y "Atender" eran el mismo botón. Al asignar, se convertía enseguida en "Atender" y el segundo clic cerraba el reclamo, sin vuelta atrás. La suite pasaba, porque ninguna prueba automática ejecuta la página.

- **Detección:** el Agente #5 usó la página en un navegador, con clics separados por 80, 150 y 250 ms. Las tres veces quedó `Atendido`.
- **Corrección:** atender pide confirmación ([`4359327`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/4359327)). En la segunda vuelta se vio que la recomendación podía cambiar detrás del diálogo, y ahora el diálogo muestra el texto que se guardará ([`eb3b8b9`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/eb3b8b9)).

### El modelo de embeddings fallaba en español

El coordinador eligió `nomic-embed-text`. Comparando secciones completas, dejaba "Facturación" en el puesto 7 para "Me cobraron dos veces". El Agente #2 lo compensó con una búsqueda por oración y dos secciones fijas, más difícil de explicar.

- **Detección:** el Agente #5 señaló que esa complejidad no mostraba ventaja en la medición. El coordinador pidió medir modelos multilingües, con 10 frases nuevas escritas antes de ver resultados.
- **Corrección:** `bge-m3`, comparando secciones completas, acertó las 36 frases; la variante anterior, 33 ([`85543f0`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/85543f0), [`3b958b1`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/3b958b1)). La muestra es pequeña: los límites están en [`evaluacion_rag.md`](../docs/evaluacion_rag.md).

### La spec contradecía a `uv`

La arquitectura pedía iniciar el servidor MCP con `uv run --env-file .env`, y el encargo pedía que funcionara sin `.env`. No se puede: `uv` falla si el archivo no existe.

- **Detección:** el Agente #3, al programarlo. No cambió la spec por su cuenta.
- **Corrección:** el coordinador ajustó la spec ([`cf5c7f5`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/cf5c7f5)). El servidor se inicia sin ese archivo y, de paso, no recibe la clave de Claude.

### Pruebas que pasaban sin comprobar nada

La prueba de los indicadores pasaba aunque la suma estuviera mal, porque todos sus reclamos estaban sin área y no había nada que sumar. La de la hora local también pasaba con la hora UTC.

- **Detección:** el Agente #5 introdujo errores en una copia del código y miró qué pruebas fallaban.
- **Corrección:** el Agente #3 reforzó las dos y comprobó que ahora fallan con el error ([`a6e3a3f`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/a6e3a3f)).

### Una barra al final de la dirección impedía el triage

Con `OLLAMA_URL` terminada en `/`, cada triage daba un error 500 en vez de usar el modo simulado. Pasaba lo mismo con cualquier respuesta ilegible de Ollama o de Claude.

- **Detección:** el Agente #5 lo reprodujo con Ollama real.
- **Corrección:** esos casos cuentan como falla de la IA; un error de programación sigue dando 500 ([`1ca5746`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/1ca5746)).

### La Skill podía negar la devolución de un cobro duplicado

Con la garantía vencida, la Skill impedía proponer "una solución sin costo", y eso alcanzaba a un cobro repetido, que la política sí corrige.

- **Detección:** el Agente #5, comparando los dos textos.
- **Corrección:** la regla quedó limitada a reparación, reemplazo o reembolso por garantía ([`1ca5746`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/1ca5746)). Con Claude real, el caso 8 de [`prueba_claude.md`](../docs/prueba_claude.md) propone devolver el cobro.

### MCP aceptaba órdenes que no cumplía

`proponer_recomendacion` con `estado="Atendido"` respondía bien e ignoraba el estado. No dañaba datos, pero el asistente podía creer que había cerrado el reclamo.

- **Detección:** el Agente #5, con un cliente MCP real.
- **Corrección:** el servidor rechaza los argumentos que no existen ([`44af12c`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/44af12c)).

### El rediseño pasaba las pruebas, pero no una revisión de diseño

El Coordinador construyó las dos páginas y las revisó en capturas. Un subagente que no las había escrito las comparó con la dirección elegida y encontró 8 problemas. Los más visibles:

- Los ejemplos dentro de los campos parecían datos ya escritos, justo encima de "No puede estar vacío".
- En una ventana baja, como la de un portátil con las barras del navegador, el botón de enviar podía quedar fuera de la vista.
- El mes en curso, lo más importante del sombrero, era la vuelta que menos se distinguía.
- **Corrección:** los 8, con capturas nuevas en cada tamaño.

### Una prueba dependía de la velocidad del equipo

Al cambiar la respuesta de crear, el Coordinador hizo que las pruebas crearan el reclamo y luego lo consultaran. Una esperaba que en ese momento no hubiera sugerencia. En su equipo pasaba; en GitHub, la sugerencia llegó antes y la prueba falló.

- **Detección:** la CI, en la primera ejecución del [PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19).
- **Corrección:** se quitó esa parte, que CA-30 ya comprueba sin depender del tiempo. Se confirmó con medio segundo de retraso añadido a propósito.

### Las primeras capturas no eran de Claude

Las sugerencias con origen "Claude" eran textos de ejemplo del Agente #3, porque aún no había clave. El PR lo advertía.

- **Corrección:** el coordinador las repitió con respuestas reales ([`5f473f8`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5f473f8)).

### Con 40 triages a la vez, la app deja de responder

Cada triage ocupa uno de los 40 hilos que FastAPI usa también para atender pedidos. Con todos ocupados, crear un reclamo espera a que termine alguno, y RN-25 pide responder de inmediato.

- **Detección:** el Agente #4, con una prueba que deja 40 triages esperando a un Claude falso y crea otro reclamo ([`bec7bf4`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/bec7bf4)). El Agente #5 vio que esa prueba también aceptaba un bloqueo con menos triages, y se ajustó ([`9d0732d`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/9d0732d)).
- **Sin corregir:** el coordinador recomendó aceptarlo, por ser una demo local. La prueba queda marcada con `xfail` y avisará si alguien lo corrige.

### Con más texto en la política, el RAG dejó fuera la sección correcta

Al agregar los plazos por tipo, la búsqueda con 6 secciones incluyó la esperada en 34 de las 36 frases de prueba; antes, en las 36.

- **Detección:** el Coordinador, al repetir la medición con Ollama real.
- **Corrección:** se envían 7 secciones y vuelve a 36 de 36 ([`evaluacion_rag.md`](../docs/evaluacion_rag.md)).

### Una corrección de privacidad abrió otro hueco

La serie del producto llegaba a Claude si el cliente la escribía pegada a otras letras. Al corregirlo, una serie que empezara con las últimas cifras de la cédula podía dejar el resto de la cédula a la vista.

- **Detección:** el Agente #5, las dos veces ([PR #24](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/24)).
- **Corrección:** la cédula se tapa primero. Los dos casos son ahora pruebas.

### El contenedor no podía conectarse con Clerk ni con Claude

La app funcionaba en la computadora, pero en Railway nadie podía entrar: la imagen no traía los certificados de las conexiones seguras. Ninguna prueba construye la imagen, así que la suite pasaba.

- **Detección:** el Coordinador, al probar la dirección publicada.
- **Corrección:** [`22cce03`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/22cce03) instala los certificados. Se comprobó en la imagen y en internet.

### Un técnico no veía ninguno de sus casos

Los reclamos de ejemplo se enlazaban al usuario del mismo nombre, una sola vez y letra por letra. En Clerk el técnico se llamaba "Luis Gomez", sin tilde, y había recibido su rol después.

- **Detección:** el director, al entrar como técnico en la versión publicada.
- **Corrección:** [`95d8502`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/95d8502) y [`8b505c0`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/8b505c0): se enlazan en cada inicio, sin contar tildes ni mayúsculas. Tiene prueba.

### Las claves de Clerk al revés habrían publicado la secreta

La app comprobaba que las dos claves existieran, pero no cuál era cuál. Con los valores intercambiados, una ruta pública habría mostrado la secreta.

- **Detección:** el Agente #5, antes de publicar.
- **Corrección:** [`0c4fdd6`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/0c4fdd6): si no empiezan por `pk_` y `sk_`, la app no arranca en internet.

### Lo que no se corrigió

- Al ocultar la cédula y la factura se tapan también algunos textos parecidos, como "teclas Fn, 1, 2, 3, 4, 5". El equipo ve el original ([PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19)).
- Si la sesión termina o el caso se reasigna mientras el técnico escribe la solución, el texto sin guardar deja de verse ([PR #28](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/28)).
- Si dos técnicos se llaman igual, los reclamos de ejemplo quedan todos en uno. En Mi progreso, "Meta guardada" sigue visible aunque después se escriba una meta que no vale (mismo PR).
- Una ruta que no existe responde en inglés: está fuera del contrato ([PR #11](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/11)).
- El esquema que recibe Claude cambia en casi cada reclamo y podía añadir demora. Se midió con la API real, entre 2,2 y 7,8 s, y se dejó igual ([PR #12](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/12)).
- Con dos ventanas visibles a la vez, asignar puede reemplazar al técnico que la otra acaba de guardar ([PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13)).

## Decisiones del director

- Pidió un proyecto sencillo que cumpliera todos los requisitos, sin láminas y explicado con la demo.
- Aceptó que el único servicio de pago sea la API de Claude, y creó la clave.
- Aprobó las recomendaciones del coordinador sobre el stack y el uso de Orca.
- Autorizó la fusión del PR #10. Para los siguientes, autorizó fusionar los que el Agente #5 aprobara, con las pruebas en verde y sin hallazgos que bloqueen.
- Probó la app y pidió rehacer el aspecto visual con una paleta de chocolate y beige, y una página pública para los clientes.
- Pidió que el cliente se identifique con su cédula y no con su nombre, para que nadie reclame por otro. Entre las opciones que le propuso el Coordinador, eligió comprobarla junto con el número de factura.
- Entre dos propuestas visuales eligió el sombrero pintao, que no era la que el Coordinador recomendaba.
- Después de la primera versión pidió facturas para probar, un plazo por tipo de producto, dashboards aparte y que la página pública no hablara de la IA ni inventara cifras.
- Decidió que una factura lleve varios productos y que cada unidad tenga un número de serie, para no aceptar un producto que no es el facturado.
- Aclaró que las facturas vendrían de otro sistema, así que esa sección se presenta como simulación.
- Pidió que el plazo se calcule en el momento desde la fecha de la factura, y aprobó los meses por tipo que propuso el Coordinador.
- Pidió publicar el portal en Railway, con usuarios de Clerk y dos roles. Creó las dos cuentas, las claves y los usuarios.
- Al probar como técnico, decidió que ese rol no ejecute el triage ni cambie el área, la urgencia o el estado: se informa, registra la solución y marca el caso como atendido.
- Pidió Mi progreso: que cada técnico vea su tiempo de atención y tenga una meta diaria.
- Respondió los permisos que pidieron los agentes y aprobó el servidor MCP en Claude Code.

## Comprobaciones

### Automáticas

`uv run pytest`: 518 pruebas pasan y 1 falla de forma esperada, la de los [40 triages](#con-40-triages-a-la-vez-la-app-deja-de-responder). Ninguna llama a Claude, Clerk, Ollama ni n8n.

- **CI:** ejecuta la suite en Ubuntu 24.04, en cada PR y en cada push a `main`. Pasó en el [PR #16](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/16).
- **Cobertura:** qué prueba comprueba cada uno de los 61 criterios está en [`cobertura_criterios.md`](../docs/cobertura_criterios.md).
- **Errores introducidos por el Agente #4:** las pruebas detectaron 23 de 24. El otro estaba en el JavaScript de la página, que ninguna prueba ejecuta. Fue antes del rediseño.
- **Estabilidad:** el Agente #4 repitió la suite cinco veces y en orden inverso; el Agente #5, también en órdenes al azar.

### A mano

| Qué | Quién | Resultado |
|---|---|---|
| CA-35: urgencia con Claude real | Coordinador | Los 5 casos del criterio y otros 9 dieron lo esperado: [`prueba_claude.md`](../docs/prueba_claude.md) |
| Consultar el plazo, ingresar una factura, reclamar, usar la sugerencia de Claude, modificarla, asignar, atender y descartar, en Chrome | Coordinador | Funcionó, sin mensajes en la consola |
| La versión publicada: entrar con cada rol, la lista del supervisor, los casos del técnico y un triage con origen Claude | Director | Funcionó, después de corregir lo que encontró |
| Lo que ve cada rol y Mi progreso, a 1440 y 390 px | Coordinador | Funcionó en Chrome, con un Clerk sustituido y sin mensajes en la consola |
| Los mismos criterios de pantalla sobre las páginas rediseñadas, y los errores de la página pública | Coordinador | Se cumplen ([detalle](../docs/cobertura_criterios.md#comprobación-a-mano-de-la-pantalla)) |
| CA-07, CA-27 a CA-29 y CA-42: lo que muestra la pantalla | Agente #3 | Se cumplen, en Chromium a 1280, 800 y 390 px ([PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13)) |
| Los mismos cinco criterios, con las cifras de CA-27 y CA-28 | Agente #4 | Se cumplen, en el navegador de Orca y con Claude y Ollama sustituidos. Fue antes del rediseño |
| Los 13 hallazgos de la página, después de corregirlos | Agente #5 | Ninguno se reproduce, en Chrome ([PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13)) |
| Búsqueda con Ollama real | Agente #3 | Sección esperada en las 36 frases |
| Flujo en n8n 3.4.1 | Agente #3, y el #5 al escribir el README | Un reclamo de urgencia alta y uno normal, con un solo triage cada uno. Con n8n detenido, la app lo hizo directamente |
| Las cuatro herramientas con un cliente MCP | Agentes #3 y #5 | Funcionan ([PR #14](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/14)) |
| MCP dentro de Claude Code | Agente #5 | Funcionaron `buscar_politica`, `listar_reclamos` y `obtener_reclamo`, con una base vacía |

### Sin probar

- `proponer_recomendacion` desde una sesión de Claude Code; sí con un cliente MCP aparte.
- Con qué frecuencia acierta Claude: se hizo una sola ejecución por caso.
- Si Claude resiste cualquier intento de darle órdenes: se probó uno y no lo siguió.
- Safari, Firefox, un teléfono físico y un lector de pantalla.
- La app en Windows y en Linux; en Linux solo se ejecutó la suite. En Docker sobre Linux, `host.docker.internal` no existe por defecto.
