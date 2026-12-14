# Reglas de negocio

Cada regla está solo aquí; los demás archivos la citan por su código. "Se rechaza" significa que la operación devuelve un error que explica el motivo y el reclamo queda exactamente como estaba. Los nombres de campo son los de la [constitución](../constitution.md).

## Campos

**RN-01. Campos obligatorios.** Para crear un reclamo hacen falta `cliente`, `producto`, `fecha_compra` y `descripcion`. Un texto vacío o con solo espacios cuenta como ausente. Si falta alguno, se rechaza y no se crea nada.

**RN-02. Fecha de compra.** `fecha_compra` es una fecha real con formato `AAAA-MM-DD` y no puede ser posterior a hoy. La fecha de hoy es válida. "Hoy" es la fecha local del equipo donde corre la app.

**RN-03. Área opcional al crear.** La persona puede indicar `area` al crear el reclamo. El resto de los campos los asigna el sistema, el triage o una edición posterior.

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

**RN-14. Plazo.** El producto está vigente durante 12 meses desde `fecha_compra`, con el último día incluido. El último día es el mismo día y mes del año siguiente; si la compra fue un 29 de febrero, es el 28 de febrero. Se compara con la fecha local de creación del reclamo, no con la del triage. Lo calcula el código.

**RN-15. Exclusión.** La IA evalúa solo si la falla descrita está excluida por la [política de garantía](../docs/politicas_garantia.md). No calcula fechas ni plazos.

**RN-16. Resultado de cobertura.** `aplica_garantia` es 1 solo si el producto está vigente (RN-14) y la falla no está excluida (RN-15). En otro caso es 0. Es nulo hasta el triage. Indica si la garantía cubre el producto, no si el reclamo se resuelve a favor del cliente.

## Recomendación

**RN-17. Sugerencia de la IA.** El triage guarda en `recomendacion_ia` un texto no vacío y en `politica_citada` el título exacto de una sección `##` de la política. Una persona no puede editar ninguno de los dos.

**RN-18. Decisión de la persona.** Solo una persona escribe `recomendacion_final`. Puede aceptar el texto sugerido, modificarlo o escribir otro, y cambiarlo mientras el reclamo esté `Pendiente` o `Asignado`. No puede quedar vacío. Guardarlo no cambia el estado ni `recomendacion_ia`.

**RN-19. Propuesta por MCP.** `proponer_recomendacion` escribe solo `recomendacion_ia`. No cambia ningún otro dato de la sugerencia, ni el estado, ni `recomendacion_final`.

## Descarte y consulta

**RN-20. Descartar.** Un reclamo `Pendiente` o `Asignado` puede pasar a `Descartado`. Es un borrado lógico: la fila y sus datos se conservan, se puede consultar y cuenta en las métricas. No existe el borrado físico.

**RN-21. Listar y filtrar.** La lista incluye los reclamos de todos los estados. Se puede filtrar por estado, por área o por ambos; con los dos filtros, se muestran los que cumplen ambos. El detalle muestra todos los campos.

**RN-22. Reclamo inexistente.** Consultar, editar, descartar o hacer triage de un `id` que no existe devuelve "no encontrado" y no crea nada.

## Métricas

**RN-23. Indicadores por estado.** El dashboard muestra Total, Pendientes, Asignados, Atendidos y Descartados. El total cuenta todos los registros y es la suma de los cuatro estados. Los valores se calculan en código a partir de los datos guardados.

**RN-24. Reclamos por área.** Se muestran siempre las cuatro áreas y `Sin clasificar`, que agrupa los reclamos sin área, aunque su valor sea 0. Se cuentan todos los estados, así que la suma es igual al total.

## Triage

**RN-25. Crear no espera al triage.** El reclamo se guarda y se responde de inmediato. El triage corre después, en segundo plano. Si el triage falla, el reclamo sigue guardado y se puede gestionar a mano.

**RN-26. n8n y respaldo directo.** Si n8n está configurado, la app le avisa y espera su respuesta un máximo de 60 segundos. Si n8n falla, responde o agota ese tiempo y el reclamo sigue sin triage, la app lo ejecuta directamente. Si n8n no está configurado, lo ejecuta directamente desde el inicio.

**RN-27. Triage con Claude.** Claude recibe la descripción, la vigencia ya calculada y las secciones relevantes de la política. Su respuesta solo es válida si cumple el formato esperado y las reglas RN-06, RN-08 y RN-17, y si cita una de las secciones que recibió en esa consulta; citar otra sección de la política no es válido. Al guardarla, `triage_origen` es `claude`. El triage nunca cambia `estado`, `asignado_a` ni `recomendacion_final`.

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
