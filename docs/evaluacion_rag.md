# Evaluación de la búsqueda en la política

Medición hecha el 2026-12-14 con Ollama 0.40.19 para elegir el modelo de embeddings y cuántas secciones recibe Claude. La usa [`architecture.md`](../specs/architecture.md#búsqueda-en-la-política).

## Decisión

`bge-m3`, comparando la descripción con cada **sección completa** y enviando las **7 más parecidas**, sin secciones fijas. Encontró la sección esperada en las 36 frases.

La primera versión enviaba 6. Al pasar de un plazo único a uno por tipo de producto, la política cambió y se [volvió a medir](#segunda-medición-con-plazos-por-tipo): con 6 acertaba en 34; con 7, en las 36.

## Cómo se midió

1. Cada frase imita la descripción de un reclamo y tiene una sección esperada de [`politicas_garantia.md`](politicas_garantia.md), que tiene 11.
2. Se ordenan las secciones por similitud coseno con la frase. Hay acierto si la esperada está entre las enviadas.
3. Las frases 1 a 26 se usaron antes para elegir la primera variante, así que ya habían influido en el diseño. Las frases 27 a 36 se escribieron antes de medir cualquier modelo nuevo y se reportan aparte.

## Primera medición, con un plazo único

| Modelo | Cómo compara | Secciones enviadas | Frases 1 a 26 | Frases 27 a 36 | "Facturación" para "Me cobraron dos veces" |
|---|---|---|---|---|---|
| `nomic-embed-text` | Sección completa | 4 | 22 | 8 | No, puesto 7 |
| `nomic-embed-text` | Sección completa | 6 | 22 | 9 | No, puesto 7 |
| `nomic-embed-text` | Sección completa, con los prefijos `search_query:` y `search_document:` | 4 | 20 | 8 | No, puesto 11 |
| `nomic-embed-text` | Sección completa, con esos prefijos | 6 | 21 | 8 | No, puesto 11 |
| `nomic-embed-text` | Por oración (variante anterior) | 2 fijas + 4 | 24 | 9 | Sí |
| `bge-m3` | Sección completa | 4 | 25 | 8 | Sí, puesto 1 |
| **`bge-m3`** | **Sección completa** | **6** | **26** | **10** | **Sí, puesto 1** |

`embeddinggemma` no se pudo medir. Las etiquetas `latest` y `300m-qat-q8_0` se descargaron, pero Ollama no cargó el modelo: `wrong number of tensors; expected 316, got 314`.

Calcular los 12 textos de una consulta tardó 0,22 s con `bge-m3` y 0,11 s con `nomic-embed-text`; la primera vez, al cargar el modelo, 0,79 s y 0,41 s.

## Segunda medición, con plazos por tipo

El mismo día, con la política actual, `bge-m3`, sección completa y las mismas 36 frases:

| Secciones enviadas | Frases 1 a 26 | Frases 27 a 36 | Total |
|---|---|---|---|
| 4 | 24 | 8 | 32 |
| 6 | 25 | 9 | 34 |
| **7** | **26** | **10** | **36** |
| 6, sin contar "Plazo de la garantía" | 26 | 10 | 36 |

- **Por qué empeoró con 6:** "Plazo de la garantía" ahora nombra laptops, cargadores y teclados, así que se parece a más descripciones. Pasó de estar entre las 6 en 6 frases a estarlo en 20, y empujó fuera a la esperada en las frases 24 y 30.
- **Por qué 7:** da el mismo resultado que tratar aparte la sección del plazo, y es cambiar un número en vez de añadir una regla.
- Cambiaron cuatro puestos: la frase 24 pasó del 6 al 7; la 25, del 4 al 6; la 30, del 6 al 7; y la 32, del 1 al 2. Los demás quedaron iguales.

## Límites

- Son pocas frases, y las escribió el mismo agente que diseñó la búsqueda. Sirven para comparar variantes, no para prometer un 100 % de aciertos.
- Enviar 7 de 11 secciones es más de la mitad del documento, así que acertar es más fácil que con 4. Dos frases aciertan justo en el puesto 7 (24 y 30).
- El 7 se eligió mirando estas mismas frases. No hay frases nuevas que lo confirmen.
- Mide si la sección llega a Claude, no si Claude la cita bien.
- "Plazo de la garantía" no siempre queda entre las enviadas, porque la descripción de un problema no suele hablar del plazo. Por eso el triage la añade cuando el producto no está vigente.

## Frases

Los números de las tres últimas columnas son el puesto de la sección esperada en la primera medición; 1 es la más parecida. En la variante por oración, "fija" significa que se enviaba siempre, y el puesto se cuenta sin las dos fijas.

### Frases 1 a 26

| N.º | Frase | Sección esperada | `nomic`, sección | `nomic`, oración | `bge-m3`, sección |
|---|---|---|---|---|---|
| 1 | La pantalla parpadea | Defectos cubiertos | 2 | fija | 1 |
| 2 | Se mojó y no enciende | Exclusión por líquidos y humedad | 4 | 1 | 3 |
| 3 | Falla desde la última actualización | Software y configuración | 1 | 1 | 1 |
| 4 | Me cobraron dos veces | Facturación | 7 | 3 | 1 |
| 5 | Pido el reembolso del equipo | Reparación, reemplazo o reembolso | 1 | 1 | 1 |
| 6 | La tapa tiene un rayón | Exclusión por desgaste normal | 3 | 1 | 1 |
| 7 | El cargador saca chispas y tiene un rayón | Accesorios y baterías | 1 | 1 | 1 |
| 8 | La laptop no enciende | Defectos cubiertos | 7 | fija | 1 |
| 9 | El wifi se desconecta a ratos | Defectos cubiertos | 9 | fija | 3 |
| 10 | La tapa tiene un rayón pero todo funciona | Exclusión por desgaste normal | 1 | 1 | 1 |
| 11 | Se cayó y se rompió la pantalla | Exclusión por golpes y caídas | 1 | 1 | 1 |
| 12 | La abrieron en otro taller | Exclusión por reparación de terceros | 3 | 2 | 1 |
| 13 | Me llegó la factura con otro nombre | Facturación | 1 | 1 | 1 |
| 14 | Quiero que me cambien el equipo por uno nuevo | Reparación, reemplazo o reembolso | 1 | 1 | 1 |
| 15 | La batería está hinchada | Accesorios y baterías | 1 | 1 | 1 |
| 16 | Perdí el recibo de compra | Comprobante de compra | 1 | 1 | 1 |
| 17 | El teclado tiene teclas gastadas | Exclusión por desgaste normal | 2 | 1 | 1 |
| 18 | Derramé café sobre el teclado | Exclusión por líquidos y humedad | 1 | 1 | 1 |
| 19 | No arranca después de instalar un programa | Software y configuración | 1 | 1 | 1 |
| 20 | El botón de volumen no responde | Defectos cubiertos | 2 | fija | 1 |
| 21 | Cobro duplicado en mi tarjeta | Facturación | 1 | 1 | 1 |
| 22 | El monto de la factura está mal | Facturación | 1 | 1 | 1 |
| 23 | El cargador dejó de funcionar | Accesorios y baterías | 1 | 1 | 1 |
| 24 | Me negaron la garantía y no estoy de acuerdo | Reparación, reemplazo o reembolso | 4 | 7 | 6 |
| 25 | Le cambiaron la pantalla en una tienda del barrio | Exclusión por reparación de terceros | 7 | 7 | 4 |
| 26 | Se me cayó al piso y no enciende | Exclusión por golpes y caídas | 1 | 1 | 2 |

### Frases 27 a 36, escritas antes de medir

| N.º | Frase | Sección esperada | `nomic`, sección | `nomic`, oración | `bge-m3`, sección |
|---|---|---|---|---|---|
| 27 | La bisagra de la tapa se partió sola al abrirla | Defectos cubiertos | 7 | fija | 6 |
| 28 | Le entró agua de lluvia en la mochila y ya no carga | Exclusión por líquidos y humedad | 1 | 1 | 1 |
| 29 | Se le resbaló de las manos y la esquina quedó hundida | Exclusión por golpes y caídas | 3 | 5 | 2 |
| 30 | Un técnico de mi barrio le cambió la batería y desde entonces se apaga | Exclusión por reparación de terceros | 3 | 3 | 6 |
| 31 | El color de la carcasa se está borrando | Exclusión por desgaste normal | 1 | 1 | 1 |
| 32 | Le instalé un antivirus y ahora va muy lenta | Software y configuración | 1 | 1 | 1 |
| 33 | El cable del cargador se calienta demasiado | Accesorios y baterías | 1 | 1 | 1 |
| 34 | No encuentro el papel de la tienda donde la compré | Comprobante de compra | 2 | 2 | 1 |
| 35 | Ya la repararon dos veces y quiero que me devuelvan el dinero | Reparación, reemplazo o reembolso | 1 | 1 | 1 |
| 36 | Mi nombre está mal escrito en el documento de pago | Facturación | 6 | 1 | 1 |
