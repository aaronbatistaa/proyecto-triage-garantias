# Criterios de aceptación

Cada criterio indica entre paréntesis las reglas de [`business-rules.md`](business-rules.md) que comprueba.

Salvo que se diga otra cosa, hoy es 2026-12-14 y la cédula `8-000-1001` tiene la factura `FN-10482`, del `2026-03-10`, con una `Laptop N14` de serie `LN14-48207` y un `Cargador C65` de serie `CC65-48211`, que es un accesorio. Un **reclamo válido** tiene esa cédula, esa factura, la serie de la laptop y la descripción `La pantalla parpadea`. "Se rechaza" tiene el significado definido en las reglas. En las pruebas, Claude, Ollama y n8n se sustituyen por versiones controladas.

Algunos criterios necesitan una comprobación a mano, cuyo resultado se anota en `specs/ai-log.md`:

- **CA-07, CA-27 a CA-29, CA-42, CA-48, CA-49, CA-55 y CA-59 a CA-61:** los datos se comprueban en la API con pruebas automáticas; lo que muestra la pantalla, a mano.
- **CA-35:** se comprueba a mano con la API real de Claude.

## Crear

**CA-01. Crear un reclamo válido** (RN-01, RN-09)
- **Dado** que no hay reclamos
- **Cuando** se crea el reclamo válido
- **Entonces** se guarda con un `id`, estado `Pendiente`, sin técnico y sin recomendación final.

**CA-02. Falta un campo obligatorio** (RN-01)
- **Dado** el reclamo válido
- **Cuando** se envía cuatro veces, cada vez sin uno de `cedula`, `factura`, `serie` o `descripcion`, una quinta con `descripcion` igual a tres espacios y una sexta con 1001 caracteres
- **Entonces** las seis se rechazan, el error nombra el campo y no se crea ningún reclamo.

**CA-03. La cédula, la factura y la serie deben coincidir** (RN-02)
- **Dado** que la cédula `8-000-1002` tiene otra factura, con un router de serie `RE50-51702`
- **Cuando** se envía la cédula `8-000-1002` con la factura `FN-10482`, la cédula `8-000-1001` con una factura que no existe, y una cédula sin compras con la factura `FN-10482`
- **Entonces** las tres se rechazan con el mismo mensaje y no se crea ningún reclamo.
- **Cuando** se envía el reclamo válido con la serie `RE50-51702` y con la serie `LN14-00000`, que no existe
- **Entonces** las dos se rechazan con un mismo mensaje sobre la serie y no se crea ningún reclamo.

**CA-04. Formato de cédula, factura y serie** (RN-03)
- **Dado** el reclamo válido
- **Cuando** se envía con cédula `80001001` o `14-000-1001`, con factura `10482`, o con serie `LN14 48207`, `-LN14-48207` o `LN14`
- **Entonces** se rechaza y el error muestra un ejemplo; con ` fn-10482 ` y ` ln14-48207 ` se acepta y se guardan en mayúsculas.

**CA-05. El producto, el tipo y la fecha salen de la factura** (RN-01, RN-02, RN-33)
- **Dado** el reclamo válido
- **Cuando** se crea, y después se intenta crear otro enviando también `producto`, `codigo`, `tipo`, `fecha_compra` o `area`
- **Entonces** el primero queda con `Laptop N14`, `LAP-N14`, tipo `Laptop`, `2026-03-10` y sin área, el cliente ve que su garantía llega al `2028-03-10`, y los demás se rechazan.

## Consultar

**CA-06. Listar y filtrar** (RN-21)
- **Dado** tres reclamos: uno `Pendiente` de `Hardware`, uno `Pendiente` de `Software` y uno `Descartado` de `Hardware`
- **Cuando** se lista sin filtros, por estado `Pendiente`, por área `Hardware` y por ambos
- **Entonces** se obtienen 3, 2, 2 y 1 reclamos.

**CA-07. Ver el detalle** (RN-21)
- **Dado** un reclamo con triage
- **Cuando** se abre su detalle
- **Entonces** se ven todos sus campos, con `recomendacion_ia` separada de `recomendacion_final`.

**CA-08. Reclamo inexistente** (RN-22)
- **Dado** que no existe el reclamo 999
- **Cuando** se intenta consultar, editar, descartar o hacer triage del 999
- **Entonces** cada operación responde "no encontrado" y no se crea nada.

## Modificar

**CA-09. Modificar la recomendación** (RN-05, RN-18)
- **Dado** un reclamo `Pendiente` con `recomendacion_ia` "Reparar la pantalla"
- **Cuando** una persona guarda la recomendación final "Reemplazar la pantalla sin costo"
- **Entonces** se guarda en `recomendacion_final`, cambia `updated_at`, y `created_at`, `recomendacion_ia` y el estado quedan iguales.

**CA-10. Recomendación final vacía** (RN-18)
- **Dado** un reclamo con recomendación final "Reparar"
- **Cuando** se intenta guardar una recomendación final vacía
- **Entonces** se rechaza.

**CA-11. Corregir área y urgencia** (RN-06, RN-07, RN-08)
- **Dado** un reclamo `Pendiente` con área `Hardware` y urgencia `Media` sugeridas por la IA
- **Cuando** una persona las cambia a `Software` y `Alta`
- **Entonces** se guardan y `area_manual` y `urgencia_manual` pasan a 1.

**CA-12. Campos no editables** (RN-04, RN-17)
- **Dado** un reclamo `Pendiente`
- **Cuando** se intenta editar `cedula`, `factura`, `serie`, `codigo`, `producto`, `tipo`, `fecha_compra`, `descripcion`, `recomendacion_ia` o `politica_citada`
- **Entonces** se rechaza en cada caso.

**CA-13. Una edición con un valor inválido no guarda nada** (RN-05, RN-08)
- **Dado** un reclamo con urgencia `Baja` y sin recomendación final
- **Cuando** se envía juntas la recomendación final "Reparar" y la urgencia `Crítica`
- **Entonces** se rechaza, la urgencia sigue `Baja`, no hay recomendación final y `updated_at` no cambia.

## Estados

**CA-14. Asignar un técnico** (RN-10)
- **Dado** un reclamo `Pendiente`
- **Cuando** se asigna a `Luis Gómez`
- **Entonces** queda `Asignado` y `asignado_a` es `Luis Gómez`.

**CA-15. Cambiar o quitar el técnico** (RN-10)
- **Dado** un reclamo `Asignado` a `Luis Gómez`
- **Cuando** se cambia a `Marta Ríos` y después se intenta dejar vacío
- **Entonces** el cambio se guarda y sigue `Asignado`; el vacío se rechaza y conserva a `Marta Ríos`.

**CA-16. Atender** (RN-11)
- **Dado** dos reclamos `Asignado` sin recomendación final
- **Cuando** en uno se guarda primero la recomendación final "Reparar" y luego se atiende, y en el otro se envían ambas cosas en la misma edición
- **Entonces** los dos quedan `Atendido`.

**CA-17. Atender sin recomendación final** (RN-11)
- **Dado** un reclamo `Asignado` que tiene `recomendacion_ia` pero no `recomendacion_final`
- **Cuando** se intenta atender
- **Entonces** se rechaza y sigue `Asignado`.

**CA-18. Transiciones inválidas** (RN-13)
- **Dado** un reclamo en el estado inicial de la tabla
- **Cuando** se intenta el cambio indicado
- **Entonces** se rechaza y conserva su estado.

| Estado inicial | Cambio intentado |
|---|---|
| `Pendiente`, con recomendación final | `Atendido` |
| `Pendiente`, sin técnico | `Asignado` |
| `Asignado` | `Pendiente` |

**CA-19. Los estados finales no cambian** (RN-12)
- **Dado** un reclamo `Atendido` y otro `Descartado`
- **Cuando** en cada uno se intenta editar la recomendación final, cambiar de técnico, cambiar a cualquier otro estado, descartar o proponer una recomendación por MCP
- **Entonces** todo se rechaza.

## Descartar

**CA-20. Descartar conserva el reclamo** (RN-20)
- **Dado** un reclamo `Pendiente` y otro `Asignado`
- **Cuando** se descartan
- **Entonces** ambos quedan `Descartado`, se pueden consultar con todos sus datos y el total de reclamos no cambia.

## MCP

**CA-21. Proponer una recomendación por MCP** (RN-19, RN-31)
- **Dado** un reclamo `Asignado` con recomendación final "Reparar"
- **Cuando** se usa `proponer_recomendacion` con "Reemplazar el cargador"
- **Entonces** cambia `recomendacion_ia`, y el estado, la recomendación final, el área, la urgencia, la cobertura y `triage_origen` quedan iguales.

## Cobertura

En CA-22 a CA-25 el producto es un celular, con 12 meses de garantía.

**CA-22. Último día cubierto** (RN-14, RN-16)
- **Dado** un producto comprado el `2025-12-14` con una falla no excluida
- **Cuando** el reclamo se crea el `2026-12-14` y corre el triage
- **Entonces** `aplica_garantia` es 1.

**CA-23. Día siguiente al último** (RN-14, RN-16)
- **Dado** el mismo producto, comprado el `2025-12-14`
- **Cuando** el reclamo se crea el `2026-12-15` y corre el triage
- **Entonces** `aplica_garantia` es 0.

**CA-24. Compra un 29 de febrero** (RN-14)
- **Dado** un producto comprado el `2024-02-29` con una falla no excluida
- **Cuando** se crea un reclamo el `2025-02-28` y otro el `2025-03-01`
- **Entonces** tras el triage `aplica_garantia` es 1 en el primero y 0 en el segundo.

**CA-25. Cuenta la fecha del reclamo, no la del triage** (RN-14, RN-28)
- **Dado** un reclamo creado el `2026-12-14` de un producto comprado el `2025-12-14`, con una falla no excluida
- **Cuando** el triage se repite el `2026-12-20`
- **Entonces** `aplica_garantia` es 1.

**CA-26. Falla excluida dentro del plazo** (RN-15, RN-16, RN-27)
- **Dado** un producto vigente con la descripción `Se mojó y no enciende`, y que a Claude se le envían las secciones "Defectos cubiertos" y "Exclusión por líquidos y humedad"
- **Cuando** Claude responde que la falla está excluida y cita "Exclusión por líquidos y humedad"
- **Entonces** `aplica_garantia` es 0 y `politica_citada` es ese título.

## Dashboards

**CA-27. Indicadores por estado** (RN-23)
- **Dado** 4 reclamos `Pendiente`, 3 `Asignado`, 2 `Atendido` y 1 `Descartado`
- **Cuando** se abre la sección Dashboards
- **Entonces** muestra Total 10, Pendientes 4, Asignados 3, Atendidos 2 y Descartados 1.

**CA-28. Reclamos por área** (RN-24)
- **Dado** 10 reclamos: 5 de `Hardware`, 2 de `Software`, 1 de `Facturación` y 2 sin área
- **Cuando** se abre la sección Dashboards
- **Entonces** muestra `Hardware` 5, `Software` 2, `Garantía` 0, `Facturación` 1 y `Sin clasificar` 2, que suman 10.

**CA-29. Dashboards sin datos** (RN-23, RN-24, RN-34)
- **Dado** que no hay reclamos
- **Cuando** se abre la sección Dashboards
- **Entonces** todos los indicadores y todas las áreas muestran 0, el registro por día trae 14 días en 0, no hay técnicos y el tiempo de atención es nulo.

## Triage

**CA-30. Crear no espera al triage** (RN-25)
- **Dado** un triage que tarda 10 segundos
- **Cuando** se crea el reclamo válido
- **Entonces** la respuesta llega antes de que el triage termine, con `triage_origen` nulo.

**CA-31. Triage con Claude** (RN-17, RN-27)
- **Dado** el reclamo válido y una respuesta de Claude con área `Hardware`, urgencia `Media`, falla no excluida, cita de "Defectos cubiertos", que es una de las secciones enviadas, y un texto de recomendación
- **Cuando** corre el triage
- **Entonces** se guardan esos valores, `aplica_garantia` es 1 y `triage_origen` es `claude`; el reclamo sigue `Pendiente`, sin técnico ni recomendación final.

**CA-32. El triage respeta los valores manuales** (RN-07)
- **Dado** un reclamo con área `Garantía` y urgencia `Baja` puestas por una persona
- **Cuando** corre un triage que sugiere `Hardware` y `Alta`
- **Entonces** conserva `Garantía` y `Baja`, y se guarda el resto de la sugerencia.

**CA-33. Repetir el triage** (RN-28)
- **Dado** un reclamo `Asignado` con triage `simulado`, área `Hardware` sugerida por la IA y recomendación final "Reparar"
- **Cuando** el triage se repite y Claude sugiere `Software`
- **Entonces** el área pasa a `Software`, la recomendación de la IA se reemplaza, `triage_origen` pasa a `claude` y la recomendación final sigue "Reparar".

**CA-34. Triage en un estado final** (RN-12, RN-28)
- **Dado** un reclamo `Atendido`, otro `Descartado` y un tercero `Pendiente` con un triage en curso
- **Cuando** se pide el triage de los dos primeros y se descarta el tercero antes de que su triage termine
- **Entonces** los dos primeros pedidos se rechazan y el tercero queda `Descartado` sin ningún dato del triage.

**CA-35. Criterios de urgencia** (RN-08)
- **Dado** las descripciones de la tabla
- **Cuando** Claude las clasifica siguiendo la Skill
- **Entonces** la urgencia es la indicada. Se comprueba a mano con la API real, porque las pruebas automáticas no la llaman.

| Descripción | Urgencia |
|---|---|
| `El cargador saca chispas y tiene un rayón` | `Alta` |
| `La laptop no enciende` | `Alta` |
| `El wifi se desconecta a ratos` | `Media` |
| `Me cobraron dos veces` | `Media` |
| `La tapa tiene un rayón pero todo funciona` | `Baja` |

## Fallos de n8n

**CA-36. n8n responde bien** (RN-26)
- **Dado** n8n configurado y funcionando
- **Cuando** se crea el reclamo válido y n8n ejecuta el triage antes de responder
- **Entonces** el reclamo tiene su sugerencia y la app no ejecuta un segundo triage.

**CA-37. n8n no hace el triage** (RN-25, RN-26)
- **Dado** cuatro casos: n8n sin configurar, n8n apagado, n8n que no responde en 60 segundos y n8n que responde sin haber hecho el triage
- **Cuando** se crea el reclamo válido en cada caso
- **Entonces** el reclamo se guarda siempre y la app ejecuta el triage directamente.

## Fallos de Claude y Ollama

**CA-38. Claude no disponible** (RN-29, RN-31)
- **Dado** tres casos: falta la clave, la API devuelve un error y la API no responde
- **Cuando** corre el triage del reclamo válido
- **Entonces** en cada caso se guarda una sugerencia con `triage_origen` `simulado` y un texto que empieza con `[Simulado]`.

**CA-39. Respuesta inválida de Claude** (RN-27, RN-29)
- **Dado** que a Claude se le envían las secciones "Defectos cubiertos" y "Exclusión por golpes y caídas", y cuatro respuestas suyas: un texto que no es JSON, una con urgencia `Crítica`, una que cita la sección inexistente "Garantía extendida" y una que cita "Facturación", que existe pero no se envió
- **Cuando** corre el triage con cada una
- **Entonces** no se guarda ningún dato de esa respuesta y se usa el modo simulado.

**CA-40. Ollama no disponible** (RN-29)
- **Dado** que Ollama está apagado y Claude disponible
- **Cuando** corre el triage
- **Entonces** `triage_origen` es `simulado`.

**CA-41. Decisiones del modo simulado** (RN-07, RN-30)
- **Dado** el modo simulado y reclamos de celulares creados el `2026-12-14`
- **Cuando** corre el triage de cada fila; "Área manual" es la que puso una persona, si la hay
- **Entonces** el resultado es el indicado.

| Compra | Descripción | Área manual | Área | Urgencia | `aplica_garantia` | `politica_citada` |
|---|---|---|---|---|---|---|
| `2026-03-10` | `La pantalla parpadea` | — | `Hardware` | `Media` | 1 | Defectos cubiertos |
| `2026-03-10` | `Se mojó y no enciende` | — | `Hardware` | `Alta` | 0 | Exclusión por líquidos y humedad |
| `2026-03-10` | `Falla desde la última actualización` | — | `Software` | `Media` | 1 | Software y configuración |
| `2026-03-10` | `Me cobraron dos veces` | — | `Facturación` | `Media` | 1 | Facturación |
| `2026-03-10` | `Pido el reembolso del equipo` | — | `Garantía` | `Media` | 1 | Reparación, reemplazo o reembolso |
| `2026-03-10` | `La tapa tiene un rayón` | — | `Hardware` | `Baja` | 0 | Exclusión por desgaste normal |
| `2025-12-13` | `La pantalla parpadea` | — | `Hardware` | `Media` | 0 | Plazo de la garantía |
| `2026-03-10` | `La pantalla parpadea` | `Facturación` | `Facturación` | `Media` | 1 | Facturación |

**CA-42. La pantalla identifica lo simulado** (RN-31)
- **Dado** un reclamo con triage `simulado` y otro con triage `claude`
- **Cuando** se ven en la lista y en el detalle
- **Entonces** cada uno muestra su origen y solo el primero aparece como simulado.

**CA-43. Un fallo del triage no pierde el reclamo** (RN-25)
- **Dado** un reclamo recién creado cuyo triage termina con un error inesperado
- **Cuando** una persona le pone área, recomendación final y técnico, y lo atiende
- **Entonces** todo se guarda y el reclamo queda `Atendido`.

**CA-44. Un fallo no reemplaza una sugerencia de Claude** (RN-28, RN-29)
- **Dado** tres reclamos `Pendiente`: uno con triage `claude` y recomendación de la IA "Reparar la pantalla", otro con triage `simulado` y otro sin triage
- **Cuando** se pide el triage de los tres con Claude apagado, y se repite la prueba con Ollama apagado
- **Entonces** el primero conserva toda su sugerencia, con `triage_origen` `claude`, y la operación informa que Claude no está disponible; los otros dos reciben el resultado simulado.

## Datos de la persona

**CA-45. La IA no recibe la identidad** (RN-32)
- **Dado** el reclamo válido, con la descripción "Soy 8-000-1001, factura fn 10482, serie ln14 48207: la pantalla parpadea"
- **Cuando** se ejecuta su triage y se consulta con las herramientas MCP
- **Entonces** ni la cédula, ni la factura, ni la serie aparecen en lo que recibe Claude, en la respuesta del triage ni en los resultados de las herramientas; en su lugar se lee "Soy [cédula], factura [factura], serie [serie]: la pantalla parpadea".

**CA-46. Lo que ve el cliente** (RN-33)
- **Dado** un celular comprado el `2025-12-13`, un día fuera de plazo
- **Cuando** el cliente registra su reclamo
- **Entonces** se crea, y la respuesta trae solo el número, el producto, su tipo, la fecha de compra, los 12 meses, el último día `2026-12-13`, que la garantía no está vigente y que no le queda tiempo.

## Plazo por tipo de producto

**CA-47. Cada tipo tiene su plazo** (RN-14)
- **Dado** un producto de cada tipo comprado el `2026-08-31`
- **Cuando** se calcula su último día
- **Entonces** es el de la tabla, la garantía está vigente ese día y no lo está al siguiente.

| Tipo | Último día |
|---|---|
| `Electrodoméstico` | `2029-08-31` |
| `Televisor`, `Laptop`, `Monitor` | `2028-08-31` |
| `Celular`, `Tableta`, `Impresora`, `Audio`, `Equipo de red` | `2027-08-31` |
| `Accesorio` | `2027-02-28` |

**CA-48. El cliente consulta cuánto le queda** (RN-35)
- **Dado** la factura `FN-10482`
- **Cuando** el cliente la consulta con la cédula `8-000-1001`
- **Entonces** ve la `Laptop N14` con 24 meses, último día `2028-03-10` y 1 año, 2 meses y 25 días restantes (452 días), y el `Cargador C65` con 6 meses y una garantía que terminó el `2026-09-10`; la respuesta no trae series, nombre ni precios, y no se crea ningún reclamo. Con la cédula `8-000-1002` se rechaza con el mismo error que CA-03.

**CA-49. El último día** (RN-14, RN-35)
- **Dado** un celular comprado el `2025-12-14` y otro comprado el `2025-12-13`
- **Cuando** el cliente consulta los dos
- **Entonces** el primero sigue vigente con 0 días restantes y la página dice que hoy es el último día; el segundo terminó ayer.

## Facturas

**CA-50. Ingresar una factura y reclamar con ella** (RN-02, RN-36, RN-37)
- **Dado** que no existe la factura `FN-30001`
- **Cuando** el director la ingresa con la cédula `8-000-3000`, fecha `2026-12-01`, un `Televisor` de `499.99` y serie `TP55-00001`, y otro del mismo código, de `499.99` y serie `TP55-00002`
- **Entonces** se guarda con subtotal `999.98`, ITBMS `70.00` y total `1069.98`; el cliente puede consultarla y reclamar la serie `TP55-00002`, y el reclamo queda con tipo `Televisor`.

**CA-51. Una factura inválida no se guarda** (RN-03, RN-36)
- **Dado** la factura `FN-30001` de CA-50 sin guardar todavía
- **Cuando** se envía sin un dato obligatorio, con fecha `2026-12-15`, sin productos, con precio `0` o `10.999`, con un tipo que no existe, con la misma serie en dos unidades, con una serie que ya está en otra factura o con un número que ya existe
- **Entonces** se rechaza en cada caso, el error dice qué corregir y no se guarda ni la factura ni ninguno de sus productos.

**CA-52. Consultar las facturas** (RN-38)
- **Dado** las facturas de ejemplo y un reclamo de la laptop de `FN-10482`
- **Cuando** se abre la sección Facturas
- **Entonces** aparecen de la más reciente a la más antigua, con todos sus datos, sus totales y la garantía de cada producto; la laptop tiene 1 reclamo y el cargador, 0.

## Dashboards: otras métricas

**CA-53. Reclamos por día, técnico, tipo y urgencia** (RN-34)
- **Dado** un reclamo creado el `2026-11-20` y dos el `2026-12-14`; uno de estos `Asignado` a `Luis Gómez` y el otro `Atendido` por `Marta Ríos` 6 horas después de registrarse
- **Cuando** se consultan las métricas
- **Entonces** el registro por día va del `2026-11-20` al `2026-12-14` sin saltar días, con 1 y 2 en esas fechas y 0 en las demás; cada técnico tiene 1 en su estado; los tipos y las urgencias suman 3; el tiempo de atención es 6 horas.

**CA-54. Limitar el periodo** (RN-23)
- **Dado** los reclamos de CA-53
- **Cuando** se piden los últimos 7 días
- **Entonces** el total es 2, todos los desgloses suman 2 y el registro por día trae 7 días, del `2026-12-08` al `2026-12-14`.

**CA-55. De la gráfica a la lista** (RN-21)
- **Dado** los reclamos de CA-53
- **Cuando** se filtra la lista por técnico `Luis Gómez`, por día `2026-12-14`, por tipo `Laptop`, por urgencia `Sin clasificar` o por cobertura `Cubre`, o se pulsa ese dato en una gráfica
- **Entonces** se ven solo los reclamos que cumplen el filtro, y la cantidad es la que mostraba la gráfica.

## Personas y roles

En estos criterios, Ana es supervisora y Luis e Iris son técnicos. El reclamo 1 está asignado a Luis, el 2 a Iris y el 3 sigue `Pendiente`.

**CA-56. Sin sesión no se entra** (RN-39, RN-40)
- **Dado** la app con inicio de sesión
- **Cuando** se pide cualquier dato del portal sin sesión, con una sesión vencida o con una firma que no es de Clerk
- **Entonces** responde 401; con un usuario sin rol, 403. El cliente sigue registrando reclamos y consultando su garantía sin iniciar sesión.

**CA-57. Asignar a un técnico de la lista** (RN-40)
- **Dado** el reclamo 3
- **Cuando** Ana elige a Luis en la lista de técnicos y pulsa Asignar
- **Entonces** queda `Asignado` a `Luis Gómez`, y Luis lo ve. Si después lo reasigna a Iris, Luis deja de verlo.

**CA-58. El técnico atiende sus casos** (RN-41)
- **Dado** que Luis inició sesión
- **Cuando** abre el portal
- **Entonces** ve solo el reclamo 1, puede leer la sugerencia, escribir la solución que aplicó y marcarlo como atendido. El 2 y el 3 responden 404 al consultarlos y al editarlos.

**CA-59. Lo que un técnico no puede hacer** (RN-41)
- **Dado** que Luis inició sesión
- **Cuando** intenta asignar o descartar el reclamo 1, cambiar su área o su urgencia, ejecutar su triage, o ver los dashboards o las facturas
- **Entonces** responde 403 y no cambia nada. La página no le muestra esas opciones.

**CA-60. Queda quién decidió** (RN-42)
- **Dado** el reclamo 1
- **Cuando** Luis lo atiende
- **Entonces** el detalle muestra `Luis Gómez` como última decisión, también para Ana.

**CA-61. Mi progreso** (RN-43)
- **Dado** que Luis tiene asignados los reclamos 1 y 3, registrados el `2026-12-14`, y el 3 es de urgencia `Alta`
- **Cuando** el `2026-12-15` atiende el 1 y abre Mi progreso
- **Entonces** ve 1 de 3 casos atendidos hoy, 1 por atender, 1 de urgencia alta, el 3 como el que más espera y un tiempo medio de 24 horas. Si cambia su meta a 5, la de Iris sigue en 3. Ana recibe 403 y no ve la sección.
