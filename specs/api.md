# API

Contratos de la app, del webhook de n8n, de la respuesta de Claude y de las herramientas MCP. Las reglas `RN` están en [`business-rules.md`](business-rules.md) y los campos en [`modelo_datos.md`](../docs/modelo_datos.md).

Dirección base en la computadora: `http://127.0.0.1:8000`. Publicada, la que asigna Railway. Todo es JSON en UTF-8.

| Método | Ruta | Uso | Quién |
|---|---|---|---|
| `POST` | `/api/reclamos` | [Crear](#crear) | Público |
| `GET` | `/api/reclamos` | [Listar y filtrar](#listar) | Equipo; un técnico, solo los suyos |
| `GET` | `/api/reclamos/{id}` | [Obtener](#obtener) | Equipo; un técnico, solo los suyos |
| `PATCH` | `/api/reclamos/{id}` | [Actualizar](#actualizar) | Equipo; un técnico, los suyos y solo `recomendacion_final` y `estado` `Atendido` |
| `DELETE` | `/api/reclamos/{id}` | [Descartar](#descartar) | Supervisor |
| `POST` | `/api/reclamos/{id}/triage` | [Ejecutar el triage](#ejecutar-el-triage) | Supervisor |
| `GET` | `/api/metricas` | [Métricas](#métricas) | Supervisor |
| `POST` | `/api/garantia` | [Consultar el plazo](#consultar-el-plazo) | Público |
| `GET` | `/api/plazos` | [Plazos por tipo](#plazos-por-tipo) | Público |
| `POST` | `/api/facturas` | [Ingresar una factura](#ingresar-una-factura) | Supervisor |
| `GET` | `/api/facturas` | [Listar las facturas](#listar-las-facturas) | Supervisor |
| `GET` | `/api/acceso` | [Saber si hay que iniciar sesión](#saber-si-hay-que-iniciar-sesión) | Público |
| `GET` | `/api/yo` | [Quién soy](#quién-soy) | Equipo |
| `GET` | `/api/progreso` | [Mi progreso](#mi-progreso) | Técnico |
| `PUT` | `/api/progreso/meta` | [Elegir mi meta](#mi-progreso) | Técnico |
| `GET` | `/` | La página pública, con el formulario | Público |
| `GET` | `/equipo` | El portal del equipo. La página no trae datos: los pide a la API | Público |

También son públicos los archivos de `/static` y la documentación que genera FastAPI en `/docs`, `/redoc` y `/openapi.json`. Describen la API, sin datos.

## Acceso

Si la app tiene las claves de Clerk, las rutas de "Equipo" y "Supervisor" piden la sesión de la persona en cada pedido (RN-39):

```text
Authorization: Bearer <token de sesión de Clerk>
```

La app comprueba la firma, quién emitió el token y su vencimiento. Después busca a la persona en la lista de usuarios de Clerk y toma su rol, `supervisor` o `tecnico`, de `public_metadata.rol` (RN-40). La lista se recuerda 60 segundos. El token no dice el rol.

Sin las claves de Clerk no se mira esa cabecera: todo pedido tiene los permisos de un supervisor. Solo sirve en la computadora propia.

## El reclamo

Al consultar o cambiar un reclamo, la respuesta es siempre el mismo objeto, con los 24 campos de la tabla; la del triage omite `cedula`, `factura` y `serie`. Este es un reclamo ya evaluado por Claude:

```json
{
  "id": 12,
  "cedula": "8-000-1001",
  "factura": "FN-10482",
  "serie": "LN14-48207",
  "codigo": "LAP-N14",
  "producto": "Laptop N14",
  "tipo": "Laptop",
  "fecha_compra": "2026-03-10",
  "descripcion": "La pantalla parpadea",
  "area": "Hardware",
  "urgencia": "Media",
  "area_manual": 0,
  "urgencia_manual": 0,
  "asignado_a": null,
  "tecnico_id": null,
  "decidido_por": null,
  "estado": "Pendiente",
  "aplica_garantia": 1,
  "politica_citada": "Defectos cubiertos",
  "recomendacion_ia": "Revisar la pantalla y repararla sin costo, porque el parpadeo es un defecto cubierto.",
  "recomendacion_final": null,
  "triage_origen": "claude",
  "created_at": "2026-12-14T18:30:00.123456-05:00",
  "updated_at": "2026-12-14T18:30:06.654321-05:00"
}
```

`tecnico_id` es el id de Clerk del técnico y `decidido_por`, el nombre de quien hizo el último cambio. Sin inicio de sesión, los dos son nulos (RN-40, RN-42).

## Errores

Todos tienen la misma forma, con un texto en español que explica el motivo:

```json
{ "detail": "factura: debe ser como FN-10482" }
```

| Código | Cuándo |
|---|---|
| 401 | Falta la sesión, venció o no es válida (RN-39) |
| 403 | El usuario no tiene un rol en el portal, o su rol no permite la operación (RN-40, RN-41) |
| 404 | El reclamo no existe (RN-22) o es de otro técnico (RN-41), ninguna factura tiene ese número y esa cédula, o la serie no está en ella (RN-02) |
| 409 | Los datos son válidos, pero el estado del reclamo no permite la operación (RN-11 a RN-13, RN-28), o la factura o una serie ya existen (RN-36) |
| 422 | Los datos son inválidos: falta un campo, sobra uno, el valor no se acepta o el JSON está mal formado. El texto nombra el campo |
| 500 | Error inesperado. No se guarda nada y el detalle queda en el log |
| 503 | Clerk no responde y no se puede comprobar quién hace el pedido |

Se comprueban en este orden: la sesión y el rol (401, 503 y 403), 422, 404 y 409. Hay dos excepciones:

- Un JSON mal formado da 422 antes de mirar la sesión.
- Lo que un técnico no puede pedir en [actualizar](#actualizar) se rechaza con 403 después de validar los datos y antes de buscar el reclamo.

Los 401, 403 y 503 solo ocurren con inicio de sesión y en las rutas que no son públicas. Por eso las secciones siguientes solo nombran los 403 propios de cada una.

Por defecto, FastAPI devuelve el 422 como una lista en inglés; la app lo convierte a esta forma.

Los textos se guardan sin espacios al inicio ni al final.

## Crear

`POST /api/reclamos`. Lo usa el formulario de la página pública.

| Campo | Obligatorio | Valor |
|---|---|---|
| `cedula` | Sí | Con guiones, como `8-000-1001` |
| `factura` | Sí | Como `FN-10482` |
| `serie` | Sí | El número de serie del producto, como `LN14-48207` |
| `descripcion` | Sí | Texto no vacío, de hasta 1000 caracteres |

```json
{
  "cedula": "8-000-1001",
  "factura": "FN-10482",
  "serie": "LN14-48207",
  "descripcion": "La pantalla parpadea"
}
```

**201.** Solo lo que le interesa al cliente. El reclamo completo se consulta con [obtener](#obtener).

```json
{
  "id": 12,
  "producto": "Laptop N14",
  "tipo": "Laptop",
  "fecha_compra": "2026-03-10",
  "garantia": {
    "meses": 24,
    "mes": 10,
    "ultimo_dia": "2028-03-10",
    "vigente": true,
    "quedan": { "meses": 14, "dias": 25 },
    "dias_restantes": 452
  }
}
```

### La garantía

El mismo objeto aparece al crear, al consultar el plazo y en cada producto de una factura. Se calcula con la fecha local de hoy (RN-14, RN-35).

| Campo | Qué es |
|---|---|
| `meses` | El plazo de ese tipo de producto |
| `mes` | El mes en curso, de 1 a `meses`. Si la garantía terminó, es `meses` |
| `ultimo_dia` | El último día cubierto |
| `vigente` | `true` hasta el último día, incluido |
| `quedan` | Meses completos y días sueltos hasta el último día. Ceros si terminó |
| `dias_restantes` | Los mismos días, contados uno a uno. El último día es 0 |

El triage empieza después de responder. Para ver el resultado, el portal consulta `GET /api/reclamos/{id}` hasta que `triage_origen` tenga valor.

**Errores:** 404 si ninguna factura tiene ese número y esa cédula; 404 con un texto que empieza por `serie:` si la serie no está en esa factura; 422 si un dato falta, sobra, no tiene el formato o es demasiado largo.

**Reglas:** RN-01, RN-02, RN-03, RN-09, RN-25, RN-26, RN-33.

## Listar

`GET /api/reclamos?estado=Pendiente&area=Hardware`

| Parámetro | Obligatorio | Valor |
|---|---|---|
| `estado` | No | `Pendiente`, `Asignado`, `Atendido` o `Descartado` |
| `area` | No | Una de las cuatro áreas, o `Sin clasificar` |
| `urgencia` | No | `Baja`, `Media`, `Alta` o `Sin clasificar` |
| `tipo` | No | Un tipo de producto (RN-14) |
| `tecnico` | No | El nombre exacto del técnico |
| `fecha` | No | El día en que se registró, como `2026-12-14` |
| `dias` | No | `7`, `30` o `90`: los registrados en los últimos días, contando hoy |
| `cobertura` | No | `Cubre`, `No cubre` o `Sin evaluar`: lo que sugirió el triage |

**200.** Una lista de reclamos completos, del más reciente al más antiguo. Sin resultados, es `[]`. No hay paginación.

```json
[
  { "id": 12, "cedula": "8-000-1001", "estado": "Pendiente", "area": "Hardware", "triage_origen": "claude" }
]
```

El ejemplo está abreviado: cada elemento trae los 24 campos.

Un técnico recibe solo los reclamos que tiene asignados, con cualquier filtro. Se comparan por `tecnico_id`, no por el nombre.

**Errores:** 422 si un filtro tiene un valor que no está en la tabla.

**Reglas:** RN-21, RN-31, RN-41.

## Obtener

`GET /api/reclamos/{id}`

**200.** [El reclamo](#el-reclamo).

**Errores:** 404. Para un técnico, el reclamo de otro o sin asignar da el mismo 404 que uno que no existe.

**Reglas:** RN-21, RN-22, RN-31, RN-41.

## Actualizar

`PATCH /api/reclamos/{id}`

Se envían solo los campos que cambian. Debe haber al menos uno.

| Campo | Valor | Efecto adicional |
|---|---|---|
| `recomendacion_final` | Texto no vacío | Ninguno |
| `asignado_a` | Con inicio de sesión, el id de un técnico de [`/api/yo`](#quién-soy). Sin él, su nombre: texto no vacío | Un `Pendiente` pasa a `Asignado` (RN-10). Con el id, se guardan `tecnico_id` y el nombre en `asignado_a` (RN-40) |
| `area` | Una de las cuatro áreas | `area_manual` pasa a 1 (RN-07) |
| `urgencia` | `Baja`, `Media` o `Alta` | `urgencia_manual` pasa a 1 (RN-07) |
| `estado` | Uno de los cuatro estados | Ver la tabla siguiente |

`null` se rechaza en todos: ningún campo se puede vaciar. Enviar `area` o `urgencia` con el mismo valor que sugirió la IA cuenta como confirmación de la persona y también la marca como manual.

Con inicio de sesión, cada edición guarda en `decidido_por` el nombre de quien la hizo (RN-42). `tecnico_id` y `decidido_por` no se pueden enviar.

Ejemplo: atender y guardar la recomendación en la misma edición.

```json
{
  "recomendacion_final": "Reemplazar la pantalla sin costo",
  "estado": "Atendido"
}
```

El resultado depende del estado guardado antes de la edición:

| Estado guardado | `estado` enviado | Resultado |
|---|---|---|
| `Pendiente` | Ninguno o `Asignado`, con `asignado_a` | `Asignado` |
| `Pendiente` | `Asignado`, sin `asignado_a` | 409 |
| `Pendiente` | Ninguno o `Pendiente`, sin `asignado_a` | Sigue `Pendiente` |
| `Pendiente` | `Pendiente`, con `asignado_a` | 409: las dos cosas se contradicen |
| `Pendiente` | `Atendido`, con o sin `asignado_a` | 409. Primero se asigna y después se atiende |
| `Asignado` | Ninguno o `Asignado` | Sigue `Asignado` |
| `Asignado` | `Atendido`, con `recomendacion_final` guardada o enviada | `Atendido` |
| `Asignado` | `Atendido`, sin `recomendacion_final` | 409 |
| `Asignado` | `Pendiente` | 409 |
| `Pendiente` o `Asignado` | `Descartado` | `Descartado`, igual que [descartar](#descartar) |
| `Atendido` o `Descartado` | Cualquier edición | 409 |

**200.** El reclamo actualizado.

**Errores:** 403 si un técnico envía algo distinto de `recomendacion_final` o el estado `Atendido`; 404, 409 y 422. Con inicio de sesión, un `asignado_a` que no es el id de un técnico da 422: `asignado_a: elige un técnico de la lista`. Los demás campos del reclamo, como `cedula` o `recomendacion_ia`, dan 422. Si hay un error, no se guarda ningún campo.

**Reglas:** RN-04 a RN-08, RN-10 a RN-13, RN-18, RN-20, RN-22, RN-40 a RN-42.

## Descartar

`DELETE /api/reclamos/{id}`, sin cuerpo. Cambia el estado; no borra la fila.

**200.** El reclamo con `"estado": "Descartado"` y el resto de sus datos.

**Errores:** 403 si no es un supervisor; 404; 409 si ya está `Atendido` o `Descartado`.

**Reglas:** RN-12, RN-20, RN-22, RN-41, RN-42.

## Ejecutar el triage

`POST /api/reclamos/{id}/triage`, sin cuerpo. Lo usan el botón "Ejecutar triage" y, sin inicio de sesión, n8n. Responde cuando el triage termina; puede tardar hasta 50 segundos, o más si el contenedor acaba de arrancar y todavía prepara Ollama.

**200.** El reclamo y un aviso:

```json
{
  "reclamo": { "id": 12, "area": "Hardware", "urgencia": "Media", "triage_origen": "claude" },
  "aviso": null
}
```

El ejemplo está abreviado: `reclamo` trae los demás campos, menos `cedula`, `factura` y `serie`, porque esta respuesta también la recibe n8n (RN-32).

| Resultado | `triage_origen` | `aviso` |
|---|---|---|
| Sugerencia de Claude guardada | `claude` | `null` |
| Sugerencia simulada guardada | `simulado` | `null` |
| Claude u Ollama fallaron y se conservó la sugerencia anterior de Claude | `claude` | `"Claude no está disponible. Se conservó la sugerencia anterior."` |

Una sugerencia simulada, con `recomendacion_ia` de ejemplo: `"[Simulado] Área Hardware, urgencia Media. La garantía cubre el producto según «Defectos cubiertos». Una persona debe revisar el caso."`. El área y la urgencia del texto son las que quedan guardadas, también si son manuales (RN-30).

**Errores:** 403 si no es un supervisor; 404; 409 si el reclamo está en un estado final, o si llegó a uno mientras el triage corría. En ese caso no se guarda nada. Los fallos de Claude u Ollama que describe RN-29 no son un error de este endpoint: responde 200 y el motivo queda en el log. Cualquier otro error es un 500 y no activa el modo simulado.

**Reglas:** RN-07, RN-12, RN-14 a RN-17, RN-22, RN-27 a RN-32, RN-41.

## Métricas

`GET /api/metricas?dias=7`

| Parámetro | Obligatorio | Valor |
|---|---|---|
| `dias` | No | `7`, `30` o `90`: solo los reclamos registrados en esos días, contando hoy. Sin él, todos |

**200.** Siempre están todas las claves, aunque valgan 0. En `por_tecnico` solo aparecen los técnicos con reclamos.

```json
{
  "total": 10,
  "por_estado": { "Pendiente": 4, "Asignado": 3, "Atendido": 2, "Descartado": 1 },
  "por_area": { "Hardware": 5, "Software": 2, "Garantía": 0, "Facturación": 1, "Sin clasificar": 2 },
  "por_urgencia": { "Baja": 1, "Media": 5, "Alta": 2, "Sin clasificar": 2 },
  "por_tipo": { "Electrodoméstico": 1, "Televisor": 2, "Laptop": 4, "Monitor": 0, "Celular": 2, "Tableta": 0, "Impresora": 0, "Audio": 0, "Equipo de red": 0, "Accesorio": 1 },
  "por_tecnico": [{ "tecnico": "Luis Gómez", "Asignado": 2, "Atendido": 1, "Descartado": 0 }],
  "por_dia": [{ "fecha": "2026-12-13", "cantidad": 4 }, { "fecha": "2026-12-14", "cantidad": 6 }],
  "cobertura": { "Cubre": 6, "No cubre": 2, "Sin evaluar": 2 },
  "horas_atencion": 6.5
}
```

`por_dia` está abreviado. `horas_atencion` es nulo si no hay reclamos atendidos.

**Errores:** 403 si no es un supervisor; 422 si `dias` tiene otro valor.

**Reglas:** RN-23, RN-24, RN-34, RN-41.

## Consultar el plazo

`POST /api/garantia`. Lo usa la sección "Descubre el plazo" de la página pública. Es `POST` aunque no guarda nada, para que la cédula no quede en la dirección ni en el log.

```json
{ "cedula": "8-000-1001", "factura": "FN-10482" }
```

**200.** Los productos, en el orden de la factura, con [la garantía](#la-garantía) de cada uno.

```json
{
  "factura": "FN-10482",
  "fecha_compra": "2026-03-10",
  "productos": [
    { "producto": "Laptop N14", "tipo": "Laptop", "garantia": { "meses": 24, "vigente": true, "dias_restantes": 452 } }
  ]
}
```

El ejemplo está abreviado: `garantia` trae todos sus campos.

**Errores:** 404 si ninguna factura tiene ese número y esa cédula; 422.

**Reglas:** RN-02, RN-03, RN-14, RN-35.

## Plazos por tipo

`GET /api/plazos`. Los usan las dos páginas, para no repetir los plazos en el HTML.

**200.** `{ "Electrodoméstico": 36, "Televisor": 24, "Accesorio": 6 }`, con los diez tipos de RN-14.

## Ingresar una factura

`POST /api/facturas`. Simula el sistema de facturación de la tienda (RN-36).

```json
{
  "factura": "FN-30001",
  "fecha_compra": "2026-12-01",
  "cliente": "Elena Pinto",
  "cedula": "8-000-3000",
  "sucursal": "Albrook",
  "forma_pago": "Tarjeta",
  "productos": [
    { "codigo": "TEL-P55", "producto": "Televisor Panorama 55", "tipo": "Televisor", "serie": "TP55-00001", "precio": 499.99 }
  ]
}
```

**201.** La factura como en [listar](#listar-las-facturas).

**Errores:** 403 si no es un supervisor; 409 si el número de factura o una serie ya existen; 422 si un dato falta, sobra o no es válido. Si el problema está en un producto, el texto lo numera desde 1: `productos 2 precio: debe ser mayor que 0`.

**Reglas:** RN-03, RN-14, RN-36, RN-37, RN-41.

## Listar las facturas

`GET /api/facturas`

**200.** De la más reciente a la más antigua.

```json
[
  {
    "factura": "FN-30001",
    "fecha_compra": "2026-12-01",
    "cliente": "Elena Pinto",
    "cedula": "8-000-3000",
    "sucursal": "Albrook",
    "forma_pago": "Tarjeta",
    "productos": [
      {
        "serie": "TP55-00001",
        "codigo": "TEL-P55",
        "producto": "Televisor Panorama 55",
        "tipo": "Televisor",
        "precio": 499.99,
        "reclamos": 0,
        "garantia": { "meses": 24, "vigente": true, "dias_restantes": 718 }
      }
    ],
    "subtotal": 499.99,
    "itbms": 35.0,
    "total": 534.99
  }
]
```

`garantia` está abreviada. `reclamos` cuenta los reclamos de esa serie, en cualquier estado.

**Errores:** 403 si no es un supervisor.

**Reglas:** RN-37, RN-38, RN-41.

## Saber si hay que iniciar sesión

`GET /api/acceso`. Es lo primero que pide el portal.

**200.** `{ "clerk": "<clave pública de Clerk>" }`. Con ella, el navegador carga el inicio de sesión de Clerk. Esa clave no es secreta. Si la app no tiene Clerk, es `{ "clerk": null }` y el portal entra directo.

**Reglas:** RN-39.

## Quién soy

`GET /api/yo`. El portal la usa para mostrar el nombre, ocultar lo que el rol no permite y llenar la lista de técnicos.

**200.** Para un supervisor:

```json
{
  "nombre": "Ana Vega",
  "rol": "supervisor",
  "tecnicos": [
    { "id": "user_iris", "nombre": "Iris Castillo" },
    { "id": "user_luis", "nombre": "Luis Gómez" }
  ]
}
```

Los ids del ejemplo son inventados. `nombre` es el de Clerk o, si no tiene, el correo. `tecnicos` va en orden alfabético y es nulo para un técnico. Sin inicio de sesión responde `{ "nombre": null, "rol": "supervisor", "tecnicos": null }`, y el nombre del técnico se escribe a mano.

**Errores:** 403 si el usuario no tiene un rol.

**Reglas:** RN-39 a RN-41.

## Mi progreso

`GET /api/progreso`. Solo con los reclamos del técnico que la pide.

**200.**

```json
{
  "meta": 3,
  "hoy": 1,
  "por_dia": [{ "fecha": "2026-12-14", "cantidad": 0 }, { "fecha": "2026-12-15", "cantidad": 1 }],
  "abiertos": 1,
  "urgentes": 1,
  "mas_antiguo": { "id": 3, "producto": "Laptop N14", "created_at": "2026-12-14T12:00:03.000000-05:00" },
  "atendidos": 1,
  "horas_atencion": 24.0
}
```

`por_dia` trae siempre 14 días; aquí se muestran dos. `mas_antiguo` es nulo si no tiene casos por atender, y `horas_atencion`, si no ha atendido ninguno.

`PUT /api/progreso/meta` con `{ "diaria": 5 }` guarda su meta y responde lo mismo que arriba.

**Errores:** 403 si no es un técnico; 422 si `diaria` no es un entero de 1 a 20.

**Reglas:** RN-43.

## Webhook de n8n

Lo llama la app después de crear un reclamo, si `N8N_WEBHOOK_URL` tiene valor (RN-26).

`POST {N8N_WEBHOOK_URL}`

```json
{
  "reclamo_id": 12,
  "triage_url": "http://127.0.0.1:8000/api/reclamos/12/triage"
}
```

`triage_url` se arma con `APP_URL`. Así el flujo de n8n no guarda ninguna dirección y la exportación funciona en cualquier equipo.

El flujo tiene estos nodos:

1. **Webhook**: recibe el aviso. Responde al final, con el nodo "Respond to Webhook".
2. **HTTP Request**: hace `POST` a `triage_url`.
3. **IF**: compara `reclamo.urgencia` con `Alta`.
4. **Respond to Webhook**, uno por rama: responde 200 con la prioridad.

```json
{ "reclamo_id": 12, "prioridad": "alta" }
```

La otra rama responde `"prioridad": "normal"`. La separación se ve en el historial de ejecuciones de n8n; no envía notificaciones, que están fuera de alcance.

**Lo que espera la app:** una respuesta en 60 segundos. No usa el contenido: comprueba en la base si el reclamo tiene triage y, si no lo tiene, lo ejecuta. Si el nodo HTTP Request falla, n8n responde con un error y la app actúa igual.

**Con inicio de sesión, este flujo no sirve.** `triage_url` pide una sesión y n8n no tiene: recibe un 401 y la app ejecuta el triage sola. Por eso n8n es solo para la versión local sin Clerk, y en las demás `N8N_WEBHOOK_URL` va vacía.

## Respuesta de Claude

Formato que se le pide a Claude con `output_config.format` y que la app valida (RN-27). La Skill describe cómo decidir cada campo.

```json
{
  "area": "Hardware",
  "urgencia": "Media",
  "excluida": false,
  "politica_citada": "Defectos cubiertos",
  "recomendacion": "Revisar la pantalla y repararla sin costo, porque el parpadeo es un defecto cubierto."
}
```

| Campo | Válido si |
|---|---|
| `area` | Es una de las cuatro áreas (RN-06) |
| `urgencia` | Es `Baja`, `Media` o `Alta` (RN-08) |
| `excluida` | Es `true` o `false` (RN-15) |
| `politica_citada` | Es el título exacto de una de las secciones enviadas a Claude en esa consulta (RN-17, RN-27). El esquema ya lista solo esos títulos |
| `recomendacion` | Es un texto no vacío; se guarda en `recomendacion_ia` (RN-17) |

No hay campos opcionales ni adicionales. Si algo no cumple, o la respuesta quedó cortada o fue rechazada por el modelo, se descarta completa (RN-29). Claude no devuelve `aplica_garantia`: lo calcula el código con `excluida` y la vigencia (RN-16).

## Herramientas MCP

El servidor corre por `stdio` y se registra en `.mcp.json`. Trabaja sobre la misma base y con las mismas reglas que la API, aunque la app esté cerrada. En estas herramientas, el reclamo no trae `cedula`, `factura` ni `serie` (RN-32). Si algo falla, la herramienta devuelve un error MCP con el mismo texto que usaría la API.

No pide sesión ni distingue roles: lee la base directamente, así que solo lo usa quien tiene acceso a esa computadora. No forma parte de la versión publicada.

### `buscar_politica`

Devuelve las 7 secciones más parecidas al texto, de mayor a menor similitud. Es la misma búsqueda del triage; este añade además "Plazo de la garantía" si el producto no está vigente.

| Parámetro | Tipo | Valor |
|---|---|---|
| `consulta` | Texto | No vacío |

```json
[
  {
    "seccion": "Exclusión por líquidos y humedad",
    "texto": "La garantía no cubre daños causados por líquidos, derrames o humedad. [...]",
    "similitud": 0.37
  }
]
```

El ejemplo muestra una de las 7 secciones para la consulta "Se mojó y no enciende".

**Errores:** consulta vacía; Ollama no disponible.

### `listar_reclamos`

| Parámetro | Tipo | Valor |
|---|---|---|
| `estado` | Texto, opcional | Igual que en [listar](#listar) |
| `area` | Texto, opcional | Igual que en [listar](#listar) |

Devuelve la misma lista que `GET /api/reclamos`, sin la identidad. **Errores:** filtro inválido. **Reglas:** RN-21.

### `obtener_reclamo`

| Parámetro | Tipo | Valor |
|---|---|---|
| `id` | Entero | Número del reclamo |

Devuelve [el reclamo](#el-reclamo). **Errores:** no existe. **Reglas:** RN-21, RN-22.

### `proponer_recomendacion`

| Parámetro | Tipo | Valor |
|---|---|---|
| `id` | Entero | Número del reclamo |
| `texto` | Texto | No vacío |

Guarda el texto en `recomendacion_ia`, actualiza `updated_at` y devuelve el reclamo. No cambia nada más: `triage_origen` sigue describiendo el último triage, no este texto (RN-31). Funciona también si el reclamo aún no tiene triage.

**Errores:** no existe; está en un estado final; texto vacío. **Reglas:** RN-12, RN-17, RN-19, RN-22.

## Qué criterio se cumple con qué contrato

| Criterios | Se cumplen con |
|---|---|
| CA-01 a CA-05 | `POST /api/reclamos` |
| CA-06, CA-07 | `GET /api/reclamos` y `GET /api/reclamos/{id}` |
| CA-08 | `GET`, `PATCH`, `DELETE` y `POST .../triage` con un `id` que no existe |
| CA-09 a CA-18 | `PATCH /api/reclamos/{id}` |
| CA-19 | `PATCH`, `DELETE` y `proponer_recomendacion` |
| CA-20 | `DELETE`, después `GET` y `GET /api/metricas` |
| CA-21 | `proponer_recomendacion` |
| CA-22 a CA-26 | `POST .../triage`, con la fecha y la respuesta de Claude controladas |
| CA-27 a CA-29 | `GET /api/metricas` y la página |
| CA-30 | `POST /api/reclamos` |
| CA-31 a CA-33 | `POST .../triage` |
| CA-34 | `POST .../triage` y `DELETE` durante el triage |
| CA-35 | `POST .../triage` con la API real, a mano |
| CA-36, CA-37 | `POST /api/reclamos` y el webhook de n8n |
| CA-38 a CA-41 | `POST .../triage`, con Claude u Ollama controlados |
| CA-42 | `triage_origen` en la lista y el detalle, y la página, que lo rotula "Origen del triage" |
| CA-43 | `POST /api/reclamos` y `PATCH` |
| CA-44 | `POST .../triage` y su `aviso` |
| CA-45 | `POST .../triage` y las herramientas MCP |
| CA-46 | `POST /api/reclamos` y la página pública |
| CA-47 a CA-49 | `POST /api/garantia` y la página pública |
| CA-50 a CA-52 | `POST /api/facturas`, `GET /api/facturas` y la sección Facturas del portal |
| CA-53, CA-54 | `GET /api/metricas` y la sección Dashboards |
| CA-55 | `GET /api/reclamos` con sus filtros, y la sección Dashboards |
| CA-56 | Todas las rutas que no son públicas, sin sesión, con una inválida y con un usuario sin rol |
| CA-57 | `GET /api/yo` y `PATCH /api/reclamos/{id}` con el id del técnico |
| CA-58 | `GET /api/reclamos`, y `GET` y `PATCH /api/reclamos/{id}` con la sesión de un técnico |
| CA-59 | `PATCH`, `DELETE`, `POST .../triage`, `GET /api/metricas` y `/api/facturas` con la sesión de un técnico, y el portal |
| CA-60 | `decidido_por` en `PATCH`, `DELETE` y `GET`, y el detalle del portal |
| CA-61 | `GET /api/progreso`, `PUT /api/progreso/meta` y el portal |
