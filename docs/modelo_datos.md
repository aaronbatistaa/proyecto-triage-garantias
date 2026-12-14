# Modelo de datos

Una base SQLite con cuatro tablas: `facturas` y `productos`, lo que vendió la tienda; `reclamos`; y `metas`, la meta diaria que eligió cada técnico. Los campos salen de la [constitución](../constitution.md) y las reglas citadas (`RN`) están en [`business-rules.md`](../specs/business-rules.md).

Las facturas son ficticias. La app carga las de `app/facturas_ficticias.json` al iniciar y el director ingresa otras en la sección Facturas del portal. En una empresa real las generaría y guardaría el sistema de facturación, y esta app solo las consultaría.

No hay más tablas porque hoy nadie las necesita: las áreas, urgencias y estados son listas fijas, el plazo de cada tipo de producto está en `reglas.py`, los usuarios y sus roles están en Clerk, y la política de garantía se lee de [`politicas_garantia.md`](politicas_garantia.md).

## Diagrama ER

```mermaid
erDiagram
    FACTURAS ||--|{ PRODUCTOS : "incluye"
    PRODUCTOS ||--o{ RECLAMOS : "se reclama en"
    FACTURAS ||--o{ RECLAMOS : "respalda"
    FACTURAS {
        TEXT factura PK "FN- y cinco cifras"
        TEXT fecha_compra "AAAA-MM-DD"
        TEXT cliente "Nombre de quien compró"
        TEXT cedula "Quién compró"
        TEXT sucursal "Dónde compró"
        TEXT forma_pago "Efectivo, Tarjeta o Transferencia"
    }
    PRODUCTOS {
        TEXT serie PK "Única: una por unidad"
        TEXT factura FK "En qué factura está"
        TEXT codigo "Modelo: se repite"
        TEXT producto "Nombre del modelo"
        TEXT tipo "De él depende el plazo"
        INTEGER centavos "Precio sin ITBMS"
    }
    RECLAMOS {
        INTEGER id PK "Autoincremental"
        TEXT cedula "Copiada de la factura"
        TEXT factura FK "Factura que se reclama"
        TEXT serie FK "Unidad que se reclama"
        TEXT codigo "Copiado de la factura"
        TEXT producto "Copiado de la factura"
        TEXT tipo "Copiado de la factura"
        TEXT fecha_compra "Copiada de la factura"
        TEXT descripcion "Obligatorio"
        TEXT area "Nulo hasta clasificar"
        TEXT urgencia "Nulo hasta clasificar"
        INTEGER area_manual "1 si la puso una persona"
        INTEGER urgencia_manual "1 si la puso una persona"
        TEXT asignado_a "Nombre del técnico o nulo"
        TEXT tecnico_id "Id del técnico en Clerk o nulo"
        TEXT decidido_por "Quién hizo el último cambio o nulo"
        TEXT estado "Nace Pendiente"
        INTEGER aplica_garantia "1, 0 o nulo hasta evaluar"
        TEXT politica_citada "Título de una sección"
        TEXT recomendacion_ia "Lo que propuso la IA"
        TEXT recomendacion_final "Lo que decidió la persona"
        TEXT triage_origen "claude, simulado o nulo"
        TEXT created_at "ISO 8601 con zona horaria"
        TEXT updated_at "ISO 8601 con zona horaria"
    }
    metas {
        TEXT tecnico_id PK "Id del técnico en Clerk"
        INTEGER diaria "De 1 a 20"
    }
```

## Tablas

La app ejecuta estas sentencias al iniciar. Cada `CHECK` tiene nombre para que el error de SQLite diga qué regla se incumplió.

```sql
CREATE TABLE IF NOT EXISTS facturas (
    factura             TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT factura_no_vacia CHECK (trim(factura) <> ''),
    fecha_compra        TEXT NOT NULL
                        CONSTRAINT fecha_compra_real CHECK (fecha_compra IS date(fecha_compra)),
    cliente             TEXT NOT NULL
                        CONSTRAINT cliente_no_vacio CHECK (trim(cliente) <> ''),
    cedula              TEXT NOT NULL
                        CONSTRAINT cedula_no_vacia CHECK (trim(cedula) <> ''),
    sucursal            TEXT NOT NULL
                        CONSTRAINT sucursal_no_vacia CHECK (trim(sucursal) <> ''),
    forma_pago          TEXT NOT NULL
                        CONSTRAINT forma_pago_valida CHECK (forma_pago IN ('Efectivo', 'Tarjeta', 'Transferencia'))
);

CREATE TABLE IF NOT EXISTS productos (
    serie               TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT serie_no_vacia CHECK (trim(serie) <> ''),
    factura             TEXT NOT NULL REFERENCES facturas (factura),
    codigo              TEXT NOT NULL
                        CONSTRAINT codigo_no_vacio CHECK (trim(codigo) <> ''),
    producto            TEXT NOT NULL
                        CONSTRAINT producto_no_vacio CHECK (trim(producto) <> ''),
    tipo                TEXT NOT NULL
                        CONSTRAINT tipo_valido CHECK (tipo IN (
                            'Electrodoméstico', 'Televisor', 'Laptop', 'Monitor', 'Celular',
                            'Tableta', 'Impresora', 'Audio', 'Equipo de red', 'Accesorio')),
    centavos            INTEGER NOT NULL
                        CONSTRAINT precio_positivo CHECK (centavos > 0)
);

CREATE TABLE IF NOT EXISTS reclamos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cedula              TEXT NOT NULL,
    factura             TEXT NOT NULL REFERENCES facturas (factura),
    serie               TEXT NOT NULL REFERENCES productos (serie),
    codigo              TEXT NOT NULL,
    producto            TEXT NOT NULL,
    tipo                TEXT NOT NULL,
    fecha_compra        TEXT NOT NULL,
    descripcion         TEXT NOT NULL
                        CONSTRAINT descripcion_no_vacia CHECK (trim(descripcion) <> ''),
    area                TEXT
                        CONSTRAINT area_valida CHECK (area IN ('Hardware', 'Software', 'Garantía', 'Facturación')),
    urgencia            TEXT
                        CONSTRAINT urgencia_valida CHECK (urgencia IN ('Baja', 'Media', 'Alta')),
    area_manual         INTEGER NOT NULL DEFAULT 0
                        CONSTRAINT area_manual_valida CHECK (area_manual IN (0, 1)),
    urgencia_manual     INTEGER NOT NULL DEFAULT 0
                        CONSTRAINT urgencia_manual_valida CHECK (urgencia_manual IN (0, 1)),
    asignado_a          TEXT
                        CONSTRAINT asignado_a_no_vacio CHECK (trim(asignado_a) <> ''),
    tecnico_id          TEXT,
    decidido_por        TEXT,
    estado              TEXT NOT NULL DEFAULT 'Pendiente'
                        CONSTRAINT estado_valido CHECK (estado IN ('Pendiente', 'Asignado', 'Atendido', 'Descartado')),
    aplica_garantia     INTEGER
                        CONSTRAINT aplica_garantia_valida CHECK (aplica_garantia IN (0, 1)),
    politica_citada     TEXT,
    recomendacion_ia    TEXT
                        CONSTRAINT recomendacion_ia_no_vacia CHECK (trim(recomendacion_ia) <> ''),
    recomendacion_final TEXT
                        CONSTRAINT recomendacion_final_no_vacia CHECK (trim(recomendacion_final) <> ''),
    triage_origen       TEXT
                        CONSTRAINT triage_origen_valido CHECK (triage_origen IN ('claude', 'simulado')),
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL,

    CONSTRAINT fecha_compra_no_futura CHECK (fecha_compra <= substr(created_at, 1, 10)),
    CONSTRAINT manual_con_valor CHECK (
        (area_manual = 0 OR area IS NOT NULL)
        AND (urgencia_manual = 0 OR urgencia IS NOT NULL)
    ),
    CONSTRAINT tecnico_segun_estado CHECK (
        (estado = 'Pendiente' AND asignado_a IS NULL)
        OR (estado IN ('Asignado', 'Atendido') AND asignado_a IS NOT NULL)
        OR estado = 'Descartado'
    ),
    CONSTRAINT tecnico_con_nombre CHECK (tecnico_id IS NULL OR asignado_a IS NOT NULL),
    CONSTRAINT atendido_con_recomendacion CHECK (
        estado <> 'Atendido' OR recomendacion_final IS NOT NULL
    ),
    CONSTRAINT triage_completo CHECK (
        (triage_origen IS NULL AND aplica_garantia IS NULL AND politica_citada IS NULL)
        OR (triage_origen IS NOT NULL AND aplica_garantia IS NOT NULL AND politica_citada IS NOT NULL
            AND area IS NOT NULL AND urgencia IS NOT NULL AND recomendacion_ia IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS metas (
    tecnico_id          TEXT PRIMARY KEY NOT NULL,
    diaria              INTEGER NOT NULL
                        CONSTRAINT meta_valida CHECK (diaria BETWEEN 1 AND 20)
);
```

## Campos

Son los de `reclamos`. `facturas` y `productos` se escriben una sola vez, al ingresar la factura (RN-36), y no cambian. "Quién lo escribe" indica quién puede dar o cambiar el valor.

| Campo | Qué guarda | Quién lo escribe | Reglas |
|---|---|---|---|
| `id` | Número del reclamo. No se reutiliza | SQLite | RN-22 |
| `cedula` | Quién compró y reclama | Cliente, solo al crear | RN-02, RN-03 |
| `factura` | Factura de la compra | Cliente, solo al crear | RN-02, RN-03 |
| `serie` | Número de serie de la unidad que se reclama | Cliente, solo al crear | RN-02, RN-03 |
| `codigo`, `producto` | Código y nombre del modelo | Código, copiados de la factura | RN-02 |
| `tipo` | Tipo de producto. De él depende el plazo | Código, copiado de la factura | RN-02, RN-14 |
| `fecha_compra` | Fecha de compra. Con ella y el tipo se calcula la vigencia | Código, copiada de la factura | RN-02, RN-14 |
| `descripcion` | Relato del problema en texto libre. Es lo que lee la IA | Cliente, solo al crear | RN-01 |
| `area` | Área responsable | Persona o triage | RN-06, RN-07 |
| `urgencia` | Prioridad del caso | Persona o triage | RN-08 |
| `area_manual` | 1 si el área la puso una persona; el triage ya no la cambia | Código, cuando una persona indica el área | RN-07 |
| `urgencia_manual` | Lo mismo para la urgencia | Código, cuando una persona indica la urgencia | RN-07 |
| `asignado_a` | Nombre del técnico | Persona; con inicio de sesión, el código lo copia de Clerk | RN-10, RN-40 |
| `tecnico_id` | Id de Clerk del técnico. Con él se decide qué reclamos ve. Nulo sin inicio de sesión | Código, cuando el supervisor elige al técnico | RN-40, RN-41 |
| `decidido_por` | Nombre de quien hizo el último cambio. Nulo sin inicio de sesión | Código, en cada edición de una persona | RN-42 |
| `estado` | Etapa del reclamo | Código, según lo que pide la persona | RN-09 a RN-13, RN-20 |
| `aplica_garantia` | 1 si la garantía cubre el producto, 0 si no | Triage | RN-16 |
| `politica_citada` | Título de la sección de la política en que se apoya la sugerencia | Triage | RN-17 |
| `recomendacion_ia` | Texto propuesto por la IA | Triage o MCP | RN-17, RN-19 |
| `recomendacion_final` | Texto que decidió la persona | Persona | RN-11, RN-18 |
| `triage_origen` | `claude` o `simulado`. Nulo significa que aún no hubo triage | Triage | RN-27, RN-28, RN-31 |
| `created_at` | Momento de creación. Nunca cambia | Código | RN-05, RN-14 |
| `updated_at` | Momento del último cambio guardado | Código | RN-05 |

## Detalles que conviene saber explicar

- **El código y la serie no son lo mismo.** El código dice qué modelo es y se repite; la serie identifica una unidad y es la clave de `productos`, así que no puede estar dos veces ni en dos facturas. Cada unidad vendida es una fila, aunque sean iguales: por eso no hay una columna de cantidad.
- **El reclamo se inserta desde la factura.** `db.crear` busca los productos con `WHERE cedula = ... AND factura = ...`. Si no hay ninguno, la compra no existe; si los hay, pero ninguno tiene esa serie, no es un producto facturado ahí. En los dos casos no se crea nada (RN-02).
- **Los precios van en centavos enteros.** Así el ITBMS y los totales se calculan sin errores de redondeo (RN-37). La API los muestra en balboas. Los totales no se guardan, porque salen de los precios.
- **El plazo no se guarda.** Se calcula con el tipo y la fecha de compra (RN-14). Si cambia la política, cambia en un solo lugar del código.
- **Un reclamo `Atendido` no necesita fecha de cierre.** Ya no admite cambios (RN-12), así que su `updated_at` es la hora en que se cerró. Con ella se mide el tiempo de atención (RN-34).
- **`tecnico_id` y `asignado_a` van juntos.** El id dice quién es sin confundir a dos personas con el mismo nombre; el nombre es lo que se muestra, y se conserva aunque la persona deje el equipo. `tecnico_con_nombre` impide guardar un id sin su nombre. Un nombre sin id sí es válido: es lo que se guarda sin inicio de sesión. Por eso un técnico no ve esos reclamos hasta que el supervisor se los asigna de la lista.
- **`decidido_por` es solo el último.** Como un estado final ya no cambia, en un reclamo cerrado dice quién lo atendió o descartó. No hay un historial de cambios (RN-42).
- **Una base anterior no se abre.** Si `reclamos` no tiene la columna `tecnico_id`, o existe la tabla `compras` de la primera versión, la app se detiene con el error `BaseAnterior` y no cambia el archivo. Hay que cambiarle el nombre, y la app crea otra base. No hay migración, porque los datos son de prueba.
- **Datos repetidos a propósito.** El reclamo copia cédula, producto, tipo y fecha para conservar con qué datos se registró y para leerse sin unir tablas.
- **Nulos y `CHECK`.** SQLite solo rechaza una fila si el `CHECK` da falso. Con un nulo, el resultado es nulo y la fila se acepta. Por eso `area IN (...)` permite un reclamo sin área, y los campos obligatorios llevan además `NOT NULL`.
- **`fecha_compra IS date(fecha_compra)`.** `date()` normaliza la fecha: convierte `2026-02-30` en `2026-03-02` y devuelve nulo para `10/03/2026`. Si el resultado no es idéntico al texto guardado, la fecha no es válida. Se usa `IS` y no `=` para que el nulo también se rechace.
- **Fecha local de creación.** `created_at` se guarda con la hora local y su zona, por ejemplo `2026-12-14T22:15:00.123456-05:00`. La fecha que pide RN-14 son sus primeros 10 caracteres. No se debe usar `date(created_at)`, porque SQLite convierte a UTC y en este ejemplo daría `2026-12-15`.
- **Microsegundos.** Se guardan para que dos cambios seguidos tengan `updated_at` distintos.
- **`recomendacion_ia` sin `triage_origen`.** Es válido: ocurre si se propone una recomendación por MCP antes del primer triage (RN-19).
- **Las reglas se validan en Python; los `CHECK` son la última defensa.** Python da el mensaje claro a la persona. Los `CHECK` protegen los datos si un error del código o una edición directa de la base intenta guardar algo inválido. Lo que depende del valor anterior, como las transiciones (RN-13) o los estados finales (RN-12), solo lo valida Python, porque un `CHECK` ve la fila nueva, no la anterior.
- **No hay borrado.** Ninguna parte de la app ejecuta `DELETE FROM reclamos` (RN-20).
