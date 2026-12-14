# Reglas de negocio

Cada regla está solo aquí; los demás archivos la citan por su código. "Se rechaza" significa que la operación devuelve un error que explica el motivo y el reclamo queda exactamente como estaba. Los nombres de campo son los de la [constitución](../constitution.md).

## Campos

**RN-01. Campos obligatorios.** El cliente registra su reclamo con `cedula`, `factura`, `serie` y `descripcion`, y nada más. Un texto vacío o con solo espacios cuenta como ausente. La descripción admite hasta 1000 caracteres. Si falta alguno o sobra otro, se rechaza y no se crea nada. El área la sugiere el triage o la corrige una persona del equipo.

**RN-02. El producto debe estar en la factura.** El reclamo solo se crea si existe una factura con ese número y esa cédula, y si una de sus unidades tiene ese número de serie. `codigo`, `producto`, `tipo` y `fecha_compra` se copian de ahí: el cliente no los escribe. Hay dos errores:

- La cédula y la factura no coinciden: el error no dice cuál de los dos datos falló, para no revelar las compras de otra persona. No menciona la serie, aunque también esté mal.
- La cédula y la factura coinciden, pero la serie no es de esa factura: el error lo dice. No indica si esa serie existe en otra factura.

**RN-03. Formato de cédula, factura, serie y código.** La cédula lleva guiones y empieza por la provincia (1 a 13, sola o seguida de `AV` o `PI`), `PE`, `E` o `N`; por ejemplo, `8-000-1001`. La factura es `FN-` y cinco cifras; por ejemplo, `FN-10482`. La serie y el código del modelo llevan letras sin tilde, cifras y guiones, y empiezan y terminan con letra o cifra: la serie, de 6 a 24 caracteres, como `LN14-48207`; el código, de 2 a 20, como `LAP-N14`. Se aceptan minúsculas y se guardan en mayúsculas. Otro formato se rechaza.

**RN-04. Campos editables.** Una persona solo puede editar `recomendacion_final`, `asignado_a`, `area` y `urgencia`. Intentar editar otro campo se rechaza. El cambio de `estado` sigue las reglas RN-09 a RN-13 y RN-20.

**RN-05. Ediciones completas.** Una edición se guarda entera o no se guarda: si un valor es inválido, no se aplica ninguno. Todo cambio guardado actualiza `updated_at`; `created_at` nunca cambia.

## Áreas

**RN-06. Valores de área.** Solo se aceptan estos cuatro:

| Área | Cuándo corresponde |
|---|---|
| `Hardware` | Falla física del producto |
| `Software` | Falla de programa, configuración o firmware |
| `Facturación` | Cobros, facturas o comprobantes |
| `Garantía` | Disputa sobre cobertura, reemplazo o reembolso, no la falla en sí |

**RN-07. La persona tiene prioridad.** Cuando una persona indica o corrige `area` o `urgencia`, se guarda `area_manual` o `urgencia_manual` en 1. El triage nunca cambia un valor manual; sí reemplaza uno que sugirió la IA.

## Urgencia

**RN-08. Valores y criterios de urgencia.** Solo se aceptan `Baja`, `Media` y `Alta`. Basta con que se cumpla un criterio del nivel:

| Urgencia | Criterios |
|---|---|
| `Alta` | Hay riesgo para personas (humo, chispas, quemaduras, descarga eléctrica, sobrecalentamiento o batería hinchada); o el producto no se puede usar en absoluto (no enciende o no arranca); o se perdieron datos |
| `Media` | El producto se usa, pero una función falla siempre o a ratos; o hay un cobro o una factura incorrectos; o hay una disputa de cobertura, reemplazo o reembolso |
| `Baja` | El problema es estético; o es una consulta y el producto funciona con normalidad |

Si se cumplen criterios de varios niveles, gana el más alto. Si la descripción no permite decidir, es `Media`.

## Estados y transiciones

```text
Pendiente ──asignar técnico──> Asignado ──atender──> Atendido
    └──────────descartar───────────┴───────────────> Descartado
```

**RN-09. Estado inicial.** Todo reclamo nace `Pendiente`.

**RN-10. Asignar.** Guardar un técnico en `asignado_a` pasa el reclamo de `Pendiente` a `Asignado`. En `Asignado` se puede cambiar por otro técnico y el estado no cambia. Un técnico vacío se rechaza.

**RN-11. Atender.** `Asignado` pasa a `Atendido` solo si hay `recomendacion_final`, guardada antes o en la misma edición.

**RN-12. Estados finales.** Un reclamo `Atendido` o `Descartado` no admite ningún cambio, ni de una persona, ni del triage, ni por MCP.

**RN-13. Transiciones inválidas.** Cualquier transición que no esté en RN-10, RN-11 o RN-20 se rechaza. Por ejemplo, `Pendiente` a `Atendido`, `Asignado` a `Pendiente`, o `Pendiente` a `Asignado` sin técnico.

## Cobertura

**RN-14. Plazo.** El plazo depende del tipo de producto y se cuenta desde `fecha_compra`, con el último día incluido:

| Tipo | Meses |
|---|---|
| `Electrodoméstico` | 36 |
| `Televisor`, `Laptop`, `Monitor` | 24 |
| `Celular`, `Tableta`, `Impresora`, `Audio`, `Equipo de red` | 12 |
| `Accesorio` | 6 |

No se aceptan otros tipos. El último día es el mismo día del mes en que se cumple el plazo; si ese mes no tiene ese día, es su último día. Por ejemplo, 6 meses desde el `2026-08-31` terminan el `2027-02-28`. Se compara con la fecha local de creación del reclamo, no con la del triage. Lo calcula el código.

**RN-15. Exclusión.** La IA evalúa solo si la falla descrita está excluida por la [política de garantía](../docs/politicas_garantia.md). No calcula fechas ni plazos.

**RN-16. Resultado de cobertura.** `aplica_garantia` es 1 solo si el producto está vigente (RN-14) y la falla no está excluida (RN-15). En otro caso es 0. Es nulo hasta el triage. Indica si la garantía cubre el producto, no si el reclamo se resuelve a favor del cliente.

## Recomendación

**RN-17. Sugerencia de la IA.** El triage guarda en `recomendacion_ia` un texto no vacío y en `politica_citada` el título exacto de una sección `##` de la política. Una persona no puede editar ninguno de los dos.

**RN-18. Decisión de la persona.** Solo una persona escribe `recomendacion_final`. Puede aceptar el texto sugerido, modificarlo o escribir otro, y cambiarlo mientras el reclamo esté `Pendiente` o `Asignado`. No puede quedar vacío. Guardarlo no cambia el estado ni `recomendacion_ia`.

**RN-19. Propuesta por MCP.** `proponer_recomendacion` escribe solo `recomendacion_ia`. No cambia ningún otro dato de la sugerencia, ni el estado, ni `recomendacion_final`.

## Descarte y consulta

**RN-20. Descartar.** Un reclamo `Pendiente` o `Asignado` puede pasar a `Descartado`. Es un borrado lógico: la fila y sus datos se conservan, se puede consultar y cuenta en las métricas. No existe el borrado físico.

**RN-21. Listar y filtrar.** La lista incluye los reclamos de todos los estados. Se puede filtrar por estado, área, urgencia, tipo de producto, técnico, día de registro, cobertura (RN-34) y últimos 7, 30 o 90 días, como en RN-23; con varios filtros, se muestran los que cumplen todos. `Sin clasificar` filtra los que no tienen área o urgencia. El detalle muestra todos los campos.

**RN-22. Reclamo inexistente.** Consultar, editar, descartar o hacer triage de un `id` que no existe devuelve "no encontrado" y no crea nada.

## Métricas

**RN-23. Indicadores por estado.** Los dashboards muestran Total, Pendientes, Asignados, Atendidos y Descartados. El total es la suma de los cuatro estados. Los valores se calculan en código a partir de los datos guardados. Se pueden limitar a los reclamos registrados en los últimos 7, 30 o 90 días, contando hoy; sin ese límite, se cuentan todos. El límite se aplica a todas las métricas a la vez.

**RN-24. Reclamos por área.** Se muestran siempre las cuatro áreas y `Sin clasificar`, que agrupa los reclamos sin área, aunque su valor sea 0. Se cuentan todos los estados, así que la suma es igual al total.

**RN-34. Otras métricas.** Se calculan sobre los mismos reclamos que RN-23:

- **Por día:** cuántos se registraron en cada fecha local, sin saltar los días con 0. Con límite, desde su primer día; sin él, desde el reclamo más antiguo y al menos los últimos 14 días. Termina hoy o, si el reloj del equipo se atrasó, en el reclamo más reciente.
- **Por técnico:** cuántos tiene cada uno en `Asignado`, `Atendido` y `Descartado`, del que más tiene al que menos. Los que no tienen técnico no aparecen.
- **Por tipo de producto** y **por urgencia:** con todos los valores posibles, aunque valgan 0. La urgencia incluye `Sin clasificar`.
- **Cobertura:** cuántos cubre la garantía, cuántos no y cuántos están `Sin evaluar`.
- **Tiempo de atención:** promedio de horas entre el registro y el cierre de los `Atendido`. Es nulo si no hay ninguno. La hora de cierre es `updated_at`, porque un reclamo atendido ya no cambia (RN-12).

## Triage

**RN-25. Crear no espera al triage.** El reclamo se guarda y se responde de inmediato. El triage corre después, en segundo plano. Si el triage falla, el reclamo sigue guardado y se puede gestionar a mano.

**RN-26. n8n y respaldo directo.** Si n8n está configurado, la app le avisa y espera su respuesta un máximo de 60 segundos. Si n8n falla, responde o agota ese tiempo y el reclamo sigue sin triage, la app lo ejecuta directamente. Si n8n no está configurado, lo ejecuta directamente desde el inicio.

**RN-27. Triage con Claude.** Claude recibe la descripción, el tipo de producto, la vigencia ya calculada y las secciones relevantes de la política. Su respuesta solo es válida si cumple el formato esperado y las reglas RN-06, RN-08 y RN-17, y si cita una de las secciones que recibió en esa consulta; citar otra sección de la política no es válido. Al guardarla, `triage_origen` es `claude`. El triage nunca cambia `estado`, `asignado_a` ni `recomendacion_final`.

**RN-28. Repetir el triage.** Se puede repetir en `Pendiente` y `Asignado`. El resultado nuevo reemplaza toda la sugerencia anterior, incluido `triage_origen`, salvo los valores manuales (RN-07). Excepción: si `triage_origen` ya es `claude` y el nuevo triage terminaría en modo simulado (RN-29), se conserva toda la sugerencia anterior y la operación informa que Claude no está disponible. En un estado final se rechaza; si el reclamo llegó a ese estado mientras el triage corría, el resultado no se guarda.

### Modo simulado

**RN-29. Cuándo se usa.** El triage usa el modo simulado si falta la clave de Claude, si Claude devuelve un error o no responde, si su respuesta no es válida según RN-27, o si Ollama no está disponible y no se pueden recuperar las secciones de la política. La excepción de RN-28 protege una sugerencia anterior de Claude.

**RN-30. Cómo decide.** No usa IA. Busca textos fijos dentro de la descripción, sin distinguir mayúsculas ni tildes. En cada tabla gana la primera fila que coincide.

| Área | Textos |
|---|---|
| `Facturación` | factura, cobro, cobraron |
| `Garantía` | reembolso, reemplazo, cobertura |
| `Software` | software, programa, aplicacion, actualizacion, firmware |
| `Hardware` | Por defecto, si nada coincide |

| Urgencia | Textos |
|---|---|
| `Alta` | humo, chispa, quema, calienta, hinchad, no enciende |
| `Baja` | rayon, estetic, consulta |
| `Media` | Por defecto, si nada coincide |

| Exclusión: sección citada | Textos |
|---|---|
| Exclusión por líquidos y humedad | liquido, mojo, derram |
| Exclusión por golpes y caídas | golpe, cayo |
| Exclusión por reparación de terceros | otro taller, reparado por |
| Exclusión por desgaste normal | desgaste, rayon |
| No está excluida | Por defecto, si nada coincide |

Los valores manuales tienen prioridad (RN-07): la cita y el texto de la sugerencia usan el área y la urgencia que quedan guardadas, no las que darían las tablas. La cobertura sigue RN-14 y RN-16, así que no depende del área ni de la urgencia. `politica_citada` es, en este orden: "Plazo de la garantía" si no está vigente; la sección de la exclusión, si la hay; o la del área guardada: "Facturación", "Reparación, reemplazo o reembolso" para `Garantía`, "Software y configuración" para `Software`, y "Defectos cubiertos" para `Hardware`.

Es un respaldo aproximado: no entiende negaciones ni contexto ("no se mojó" cuenta como líquido). Por eso se identifica (RN-31) y una persona lo revisa.

**RN-31. Siempre identificado.** En modo simulado, `triage_origen` es `simulado` y `recomendacion_ia` empieza con `[Simulado]`. La lista y el detalle muestran `triage_origen`. Ese campo describe el último triage guardado, no un texto propuesto después por MCP (RN-19).

## Datos de la persona

**RN-32. La IA no recibe la identidad.** La cédula, la factura y el número de serie no se envían a Claude durante el triage, y no están en la respuesta del triage, que también recibe n8n, ni en lo que devuelven las herramientas MCP. Si la persona las repite en un texto del reclamo, ahí aparecen como `[cédula]`, `[factura]` y `[serie]`, aunque las escriba con otros separadores, sin ellos o pegadas a otras letras. También se tapa cualquier otra factura escrita con `FN`. En la base y en el portal el texto queda como se escribió. No se detectan escritas con palabras, con ceros añadidos, ni la cédula o la serie de otra compra. El nombre del cliente está solo en la factura, pero si lo escribe en la descripción, no se tapa.

**RN-33. Lo que ve el cliente.** Al registrar su reclamo, el cliente ve el número de reclamo, el producto, su tipo, la fecha de compra y su garantía (RN-35). No ve la sugerencia de la IA ni los datos internos. Un reclamo fuera de plazo también se registra, y la página lo avisa.

**RN-35. Consulta del plazo.** Con su cédula y su factura, el cliente ve todos los productos de esa factura y, de cada uno, los meses de garantía de su tipo, el último día y cuánto le queda hoy: en meses y días, y en días totales. El último día quedan 0 días y sigue vigente. Si terminó, dice desde cuándo. Si los datos no coinciden, el error es el de RN-02. La respuesta no trae números de serie, el nombre del cliente ni precios, y la consulta no guarda nada.

## Facturas

**RN-36. Ingresar una factura.** Simula el sistema de facturación de la tienda, y el portal lo dice. Todos los datos son obligatorios:

| Dato | Se acepta |
|---|---|
| `factura`, `cedula` | El formato de RN-03 |
| `fecha_compra` | Un texto como `2026-12-14`, con una fecha real que no sea futura |
| `cliente`, `sucursal` | Texto de hasta 80 caracteres |
| `forma_pago` | `Efectivo`, `Tarjeta` o `Transferencia` |
| `productos` | De 1 a 20 unidades, cada una con `codigo`, `producto` (hasta 80 caracteres), `tipo`, `serie` y `precio` mayor que 0 y hasta 9999999.99, con dos decimales como máximo |

Se rechaza si el número de factura ya existe o si una serie ya está en otra factura o se repite en esta. Se guarda entera o no se guarda.

**RN-37. Totales.** El subtotal es la suma de los precios; el ITBMS, el 7 % del subtotal redondeado al centavo, con medio centavo hacia arriba; el total, la suma de los dos. Se calculan en centavos enteros.

**RN-38. Consultar facturas.** El portal muestra todas, de la más reciente a la más antigua, con todos sus datos, la garantía de cada producto a la fecha de hoy y cuántos reclamos tiene cada uno. No se editan ni se borran: las del cliente llegarían de otro sistema.

## Personas y roles

**RN-39. Inicio de sesión.** El portal del equipo y sus datos piden iniciar sesión con Clerk cuando la app tiene sus claves. Sin ellas funciona sin inicio de sesión, solo para la computadora propia, y quien la abre hace de supervisor. Publicada en Railway, la app no arranca si falta alguna clave. La página pública, el registro del reclamo, la consulta de la garantía y los plazos no piden sesión.

**RN-40. Roles.** El rol está en Clerk, en los metadatos públicos del usuario, que solo cambia quien administra Clerk: `supervisor` o `tecnico`. Un usuario sin uno de esos roles no entra al portal. Con inicio de sesión, el técnico de un reclamo se elige entre los usuarios con ese rol, y se guardan su id y su nombre. Un cambio en Clerk puede tardar un minuto en notarse.

**RN-41. Lo que puede cada rol.**

| Acción | Supervisor | Técnico |
|---|---|---|
| Ver reclamos | Todos | Solo los que tiene asignados |
| Escribir la recomendación final y atender | Sí | En los suyos |
| Corregir el área y la urgencia; ejecutar el triage | Sí | No |
| Asignar, reasignar y descartar | Sí | No |
| Dashboards y facturas | Sí | No |

El técnico lee el caso y la sugerencia, registra la solución que aplicó y lo marca como atendido; su solución es la recomendación final. Para él, el reclamo de otro responde igual que uno que no existe. Si el supervisor lo reasigna, deja de verlo. Los permisos los comprueba la API; la página solo oculta lo que no se puede usar.

**RN-42. Quién decidió.** Con inicio de sesión, cada cambio hecho por una persona guarda su nombre en `decidido_por`. Como un estado final no admite cambios, ahí queda quién atendió o descartó el reclamo. El triage no lo cambia. No se guarda el historial completo.

**RN-43. Mi progreso.** Cada técnico ve cómo va, solo con los reclamos que tiene asignados y sin compararse con sus compañeros:

- **Meta de hoy:** cuántos se atendieron hoy y cuántos faltan. Cada técnico elige su meta, un entero de 1 a 20; mientras no la elija, es 3.
- **Por atender:** cuántos tiene `Asignado`, cuántos de esos con urgencia `Alta` y cuál se registró primero.
- **Atendidos** en total, y por día de cierre en los últimos 14 días.
- **Tiempo medio de atención,** como en RN-34: desde que se registra hasta que se atiende, no desde que se le asigna.

Un reclamo cuenta para quien lo tiene asignado, aunque lo cierre el supervisor. Sin inicio de sesión no hay técnicos, así que esta sección no aparece.
