# Constitución del proyecto

Principios y decisiones que todo agente respeta. Si una spec o el código contradice este archivo, gana este archivo. Solo el director (Aaron Batista) lo cambia.

## Qué construimos

Portal de reclamos de garantía de una empresa ficticia. En la página pública, el cliente consulta cuánto le queda de garantía y registra su reclamo con su cédula, su factura y el número de serie del producto. En el portal interno, el equipo de soporte puede leer los reclamos, modificar su recomendación y descartarlos, y ve los dashboards. Al crear un reclamo, la IA sugiere área, urgencia, cobertura y una recomendación. Una persona siempre decide.

La descripción aprobada por el profesor está en `docs/referencia/descripcion-inicial.md`, sección 1. El enunciado está en `docs/referencia/enunciado.pdf`. El resto de `descripcion-inicial.md` es el plan inicial: donde difiera de este archivo, vale este archivo.

## Principios

1. **Simple y explicable.** El director debe poder explicar cada archivo. Ante dos opciones, la que tenga menos piezas.
2. **Primero la spec.** Ningún comportamiento se programa sin estar en `specs/`.
3. **La IA sugiere, la persona decide.** La IA nunca cambia el estado de un reclamo ni escribe `recomendacion_final`.
4. **El código calcula, la IA interpreta.** Fechas, plazos y métricas se calculan en código. La IA interpreta texto y redacta.
5. **Nada simulado se presenta como real.** Si una respuesta viene del modo simulado, el dato y la pantalla lo dicen.
6. **La evidencia es real.** El `ai-log` registra prompts, resultados y decisiones que ocurrieron. No se inventan commits, revisiones ni pruebas.
7. **Sin secretos en el repo.** Las claves van en `.env`, que no se versiona.

## Stack

| Parte | Decisión |
|---|---|
| Lenguaje | Python 3.13, dependencias con `uv` |
| API | FastAPI |
| Datos | SQLite con `sqlite3` de la biblioteca estándar, sin ORM |
| Interfaz | Dos páginas HTML, la pública en `/` y la del equipo en `/equipo`, con CSS y JavaScript sin framework ni compilación; Chart.js para las gráficas. El sistema visual está en `DESIGN.md` |
| LLM | API de Claude con el SDK oficial `anthropic`; modelo configurable en `CLAUDE_MODEL`, por defecto `claude-opus-5-5` |
| RAG | `docs/politicas_garantia.md` dividido por secciones; embeddings con Ollama `bge-m3`; similitud coseno en memoria; sin base vectorial. Medición en `docs/evaluacion_rag.md` |
| Orquestación | n8n local con un flujo mínimo |
| MCP | Servidor propio con el SDK oficial `mcp` |
| Pruebas | `pytest`; nunca llaman a la API real |
| CI | GitHub Actions |
| Usuarios | Clerk, solo para el portal del equipo. En la computadora la app funciona sin inicio de sesión |
| Ejecución | Local o publicada en Railway, en un contenedor con la app y Ollama y un volumen para SQLite |

## Decisiones de dominio

### Reclamo

Cada reclamo nace de un producto facturado (ver [Facturas](#facturas)). La tabla `reclamos`:

| Campo | Notas |
|---|---|
| `id` | Autoincremental |
| `cedula`, `factura`, `serie` | Las escribe el cliente. La factura debe ser de esa cédula y el producto con esa serie debe estar en ella |
| `codigo`, `producto`, `tipo`, `fecha_compra` | Se copian de la factura; el cliente no los escribe |
| `descripcion` | La falla, en palabras del cliente. Obligatoria |
| `area` | `Hardware`, `Software`, `Garantía`, `Facturación`, o nulo hasta clasificar |
| `urgencia` | `Baja`, `Media`, `Alta`, o nulo hasta clasificar |
| `area_manual`, `urgencia_manual` | 1 si el valor lo puso una persona; 0 si no. La IA no cambia un valor manual |
| `asignado_a`, `tecnico_id` | Nombre del técnico y su id de usuario, o nulos. El id solo existe con inicio de sesión |
| `decidido_por` | La persona que hizo el último cambio, o nulo |
| `estado` | `Pendiente`, `Asignado`, `Atendido`, `Descartado` |
| `aplica_garantia` | 1, 0, o nulo hasta evaluar |
| `politica_citada` | Sección de la política en que se apoya la sugerencia |
| `recomendacion_ia` | Lo que propuso la IA. No se edita a mano |
| `recomendacion_final` | Lo que decidió la persona |
| `triage_origen` | `claude`, `simulado`, o nulo si aún no hay triage |
| `created_at`, `updated_at` | Fecha y hora ISO 8601 |

### Facturas

En una empresa real, otro sistema genera y guarda las facturas. Aquí se simula con una sección del portal, rotulada como simulación, donde el director ingresa las facturas con las que quiere probar.

- Una factura tiene número, fecha, cliente, cédula, sucursal, forma de pago y uno o varios productos.
- Cada producto facturado es una unidad: código del modelo, nombre, tipo, precio y **número de serie único**. El código se repite entre unidades del mismo modelo; la serie, nunca. Con ella se comprueba que el producto reclamado es el que se facturó.
- El subtotal, el ITBMS (7 %) y el total los calcula el código.
- Las facturas no se editan ni se borran.

### Áreas

`Hardware`: falla física. `Software`: falla de programa, configuración o firmware. `Facturación`: cobros, facturas o comprobantes. `Garantía`: disputa sobre cobertura, reemplazo o reembolso, no la falla en sí.

Si una persona del equipo corrige el área o la urgencia, la IA no la cambia.

### Estados

- Todo reclamo nace `Pendiente`.
- `Pendiente` pasa a `Asignado` al asignar un técnico.
- `Asignado` pasa a `Atendido` solo si hay `recomendacion_final`.
- `Pendiente` y `Asignado` pueden pasar a `Descartado`.
- `Atendido` y `Descartado` son finales: no admiten cambios, tampoco un triage.
- Antes de un estado final, la persona puede editar `recomendacion_final`, `asignado_a`, `area` y `urgencia`. En `Asignado` se puede cambiar de técnico, pero no dejarlo vacío.
- `cedula`, `factura`, `serie`, `codigo`, `producto`, `tipo`, `fecha_compra` y `descripcion` no se editan: si hay un error, se descarta y se crea otro reclamo.
- Descartar es siempre un borrado lógico. `DELETE` cambia el estado y conserva la fila.

### Personas y roles

- El cliente no tiene usuario: registra su reclamo y consulta su garantía sin iniciar sesión.
- El **supervisor** ve todo, asigna, descarta, ingresa facturas y consulta los dashboards. También puede atender.
- El **técnico** ve solo los casos que tiene asignados, registra la solución que aplicó y los atiende. No los clasifica ni ejecuta el triage. En Mi progreso ve sus propias cifras y elige su meta diaria.
- Publicada en internet, la app no arranca sin inicio de sesión.

### Cobertura

- El plazo depende del tipo de producto y se cuenta desde `fecha_compra`, con el último día incluido. Lo calcula el código comparando con la fecha local de creación del reclamo.

| Tipo | Meses |
|---|---|
| Electrodoméstico | 36 |
| Televisor, Laptop, Monitor | 24 |
| Celular, Tableta, Impresora, Audio, Equipo de red | 12 |
| Accesorio | 6 |

- El cliente puede consultar, con su cédula y su factura, cuánto le queda a cada producto ese día.
- La IA evalúa solo si la falla está excluida por la política.
- `aplica_garantia` es 1 solo si está vigente y la falla no está excluida.

### Dashboards

Son una sección propia del portal, separada de la lista. Total, Pendientes, Asignados, Atendidos y Descartados se distinguen a simple vista. El total es la suma de los cuatro estados. Además hay gráficas interactivas de los reclamos por día, técnico, área, tipo de producto y urgencia, el tiempo de atención y la cobertura. Los reclamos sin área aparecen como `Sin clasificar`.

### Página pública

No menciona la IA ni que es un proyecto universitario, y no muestra datos de prueba: lo decidió el director. Habla de un equipo que resuelve rápido, sin cifras ni testimonios, porque no existen. El portal y la documentación sí dicen qué hace la IA.

### Flujo de triage

1. `POST /api/reclamos` guarda el reclamo y responde de inmediato.
2. En segundo plano, la app avisa al webhook de n8n si está configurado.
3. n8n llama a `POST /api/reclamos/{id}/triage` y separa los casos de urgencia alta.
4. Si n8n no está configurado o no responde, la app ejecuta el triage directamente.
5. El triage recupera las secciones relevantes de la política, calcula la vigencia, consulta a Claude con una salida JSON validada y guarda la sugerencia.
6. Si falla Claude u Ollama, o la respuesta de Claude no cumple el formato, usa el modo simulado y guarda `triage_origen = simulado`. Este modo aplica reglas fijas por palabras clave y su texto empieza con `[Simulado]`.
7. El triage se puede repetir y reemplaza la sugerencia anterior, salvo que una de Claude fuera a quedar reemplazada por una simulada: en ese caso se conserva.

La lógica vive en Python, donde se puede probar. n8n solo orquesta.

### Skill y MCP

- La Skill `.claude/skills/evaluador-garantias/SKILL.md` contiene las instrucciones de evaluación. La app carga ese mismo archivo como instrucciones para Claude, así que hay una sola fuente.
- Ni Claude ni el servidor MCP reciben la cédula, la factura, el número de serie o el nombre del cliente como datos del reclamo.
- El servidor MCP ofrece `buscar_politica`, `listar_reclamos`, `obtener_reclamo` y `proponer_recomendacion`. Esta última escribe solo `recomendacion_ia`. Se registra en `.mcp.json`.

## Fuera de alcance

Usuarios para los clientes, pagos, envíos, integración con ERP, reservas, adjuntos y notificaciones.

## Equipo

| Rol | Responsabilidad |
|---|---|
| Director: Aaron Batista | Decide, revisa, aprueba y fusiona los PRs |
| Coordinador (Claude Code) | Reparte tareas con Orca, integra y abre los PRs |
| Agente #1, Product & Specs | `outcome`, `business-rules`, `acceptance-criteria`, políticas de garantía |
| Agente #2, Architect | `architecture`, `api`, modelo de datos, diagramas |
| Agente #3, Dev | Código de la aplicación, MCP y n8n |
| Agente #4, QA | Pruebas unitarias, automatizadas y CI |
| Agente #5, Reviewer & Docs | Revisión de PRs, `README`, `CHANGELOG`, `ai-log` |

## Forma de trabajo

- Una rama por entrega: `docs/...`, `feat/...`, `test/...`. Nada se escribe directo en `main`.
- Cada commit empieza con su autor: `[Humano]`, `[Coordinador]` o `[Agente #N]`. `[Humano]` es solo para cambios hechos por el director.
- Cada PR enlaza su Issue, lo revisa el Agente #5 y lo fusiona el director.
- Los prompts de cada agente se guardan en `specs/prompts/` tal como se enviaron.
- Documentación, interfaz y mensajes en español. Nombres del dominio en español; términos técnicos habituales en inglés.
