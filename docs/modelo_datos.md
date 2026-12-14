# Modelo de datos

Una base SQLite con dos tablas: `compras`, lo que vendió la tienda, y `reclamos`. Los campos salen de la [constitución](../constitution.md) y las reglas citadas (`RN`) están en [`business-rules.md`](../specs/business-rules.md).

Las compras son ficticias: la app las lee de `app/compras_ficticias.csv` al iniciar. En una empresa real saldrían del sistema de facturación.

No hay más tablas porque hoy nadie las necesita: las áreas, urgencias y estados son listas fijas, el técnico es solo un nombre, y la política de garantía se lee de [`politicas_garantia.md`](politicas_garantia.md).

## Diagrama ER

```mermaid
erDiagram
    COMPRAS ||--o{ RECLAMOS : "se reclama en"
    COMPRAS {
        TEXT factura PK "FN- y cinco cifras"
        TEXT cedula "Quién compró"
        TEXT producto "Obligatorio"
        TEXT fecha_compra "AAAA-MM-DD"
    }
    RECLAMOS {
        INTEGER id PK "Autoincremental"
        TEXT cedula "Copiada de la compra"
        TEXT factura FK "Compra que se reclama"
        TEXT producto "Copiado de la compra"
        TEXT fecha_compra "Copiada de la compra"
        TEXT descripcion "Obligatorio"
        TEXT area "Nulo hasta clasificar"
        TEXT urgencia "Nulo hasta clasificar"
        INTEGER area_manual "1 si la puso una persona"
        INTEGER urgencia_manual "1 si la puso una persona"
        TEXT asignado_a "Nombre del técnico o nulo"
        TEXT estado "Nace Pendiente"
        INTEGER aplica_garantia "1, 0 o nulo hasta evaluar"
        TEXT politica_citada "Título de una sección"
        TEXT recomendacion_ia "Lo que propuso la IA"
        TEXT recomendacion_final "Lo que decidió la persona"
        TEXT triage_origen "claude, simulado o nulo"
        TEXT created_at "ISO 8601 con zona horaria"
        TEXT updated_at "ISO 8601 con zona horaria"
    }
```

## Tablas

La app ejecuta estas sentencias al iniciar. Cada `CHECK` tiene nombre para que el error de SQLite diga qué regla se incumplió.

```sql
CREATE TABLE IF NOT EXISTS compras (
    factura             TEXT PRIMARY KEY NOT NULL
                        CONSTRAINT factura_no_vacia CHECK (trim(factura) <> ''),
    cedula              TEXT NOT NULL
                        CONSTRAINT cedula_no_vacia CHECK (trim(cedula) <> ''),
    producto            TEXT NOT NULL
                        CONSTRAINT producto_no_vacio CHECK (trim(producto) <> ''),
    fecha_compra        TEXT NOT NULL
                        CONSTRAINT fecha_compra_real CHECK (fecha_compra IS date(fecha_compra))
);

CREATE TABLE IF NOT EXISTS reclamos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cedula              TEXT NOT NULL,
    factura             TEXT NOT NULL REFERENCES compras (factura),
    producto            TEXT NOT NULL,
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
    CONSTRAINT atendido_con_recomendacion CHECK (
        estado <> 'Atendido' OR recomendacion_final IS NOT NULL
    ),
    CONSTRAINT triage_completo CHECK (
        (triage_origen IS NULL AND aplica_garantia IS NULL AND politica_citada IS NULL)
        OR (triage_origen IS NOT NULL AND aplica_garantia IS NOT NULL AND politica_citada IS NOT NULL
            AND area IS NOT NULL AND urgencia IS NOT NULL AND recomendacion_ia IS NOT NULL)
    )
);
```

## Campos

Son los de `reclamos`; `compras` solo se lee. "Quién lo escribe" indica quién puede dar o cambiar el valor.

| Campo | Qué guarda | Quién lo escribe | Reglas |
|---|---|---|---|
| `id` | Número del reclamo. No se reutiliza | SQLite | RN-22 |
| `cedula` | Quién compró y reclama | Cliente, solo al crear | RN-02, RN-03 |
| `factura` | Compra que se reclama | Cliente, solo al crear | RN-02, RN-03 |
| `producto` | Producto reclamado | Código, copiado de la compra | RN-02 |
| `fecha_compra` | Fecha de compra. Con ella se calcula la vigencia | Código, copiada de la compra | RN-02, RN-14 |
| `descripcion` | Relato del problema en texto libre. Es lo que lee la IA | Cliente, solo al crear | RN-01 |
| `area` | Área responsable | Persona o triage | RN-06, RN-07 |
| `urgencia` | Prioridad del caso | Persona o triage | RN-08 |
| `area_manual` | 1 si el área la puso una persona; el triage ya no la cambia | Código, cuando una persona indica el área | RN-07 |
| `urgencia_manual` | Lo mismo para la urgencia | Código, cuando una persona indica la urgencia | RN-07 |
| `asignado_a` | Nombre del técnico | Persona | RN-10 |
| `estado` | Etapa del reclamo | Código, según lo que pide la persona | RN-09 a RN-13, RN-20 |
| `aplica_garantia` | 1 si la garantía cubre el producto, 0 si no | Triage | RN-16 |
| `politica_citada` | Título de la sección de la política en que se apoya la sugerencia | Triage | RN-17 |
| `recomendacion_ia` | Texto propuesto por la IA | Triage o MCP | RN-17, RN-19 |
| `recomendacion_final` | Texto que decidió la persona | Persona | RN-11, RN-18 |
| `triage_origen` | `claude` o `simulado`. Nulo significa que aún no hubo triage | Triage | RN-27, RN-28, RN-31 |
| `created_at` | Momento de creación. Nunca cambia | Código | RN-05, RN-14 |
| `updated_at` | Momento del último cambio guardado | Código | RN-05 |

## Detalles que conviene saber explicar

- **El reclamo se inserta desde la compra.** `db.crear` usa `INSERT ... SELECT ... FROM compras WHERE cedula = ... AND factura = ...`. Si los dos datos no coinciden, no hay fila que copiar y no se crea nada (RN-02).
- **Datos repetidos a propósito.** El reclamo copia cédula, producto y fecha para conservar con qué datos se registró y para leerse sin unir tablas.
- **Nulos y `CHECK`.** SQLite solo rechaza una fila si el `CHECK` da falso. Con un nulo, el resultado es nulo y la fila se acepta. Por eso `area IN (...)` permite un reclamo sin área, y los campos obligatorios llevan además `NOT NULL`.
- **`fecha_compra IS date(fecha_compra)`.** `date()` normaliza la fecha: convierte `2026-02-30` en `2026-03-02` y devuelve nulo para `10/03/2026`. Si el resultado no es idéntico al texto guardado, la fecha no es válida. Se usa `IS` y no `=` para que el nulo también se rechace.
- **Fecha local de creación.** `created_at` se guarda con la hora local y su zona, por ejemplo `2026-12-14T22:15:00.123456-05:00`. La fecha que pide RN-14 son sus primeros 10 caracteres. No se debe usar `date(created_at)`, porque SQLite convierte a UTC y en este ejemplo daría `2026-12-15`.
- **Microsegundos.** Se guardan para que dos cambios seguidos tengan `updated_at` distintos.
- **`recomendacion_ia` sin `triage_origen`.** Es válido: ocurre si se propone una recomendación por MCP antes del primer triage (RN-19).
- **Las reglas se validan en Python; los `CHECK` son la última defensa.** Python da el mensaje claro a la persona. Los `CHECK` protegen los datos si un error del código o una edición directa de la base intenta guardar algo inválido. Lo que depende del valor anterior, como las transiciones (RN-13) o los estados finales (RN-12), solo lo valida Python, porque un `CHECK` ve la fila nueva, no la anterior.
- **No hay borrado.** Ninguna parte de la app ejecuta `DELETE FROM reclamos` (RN-20).
