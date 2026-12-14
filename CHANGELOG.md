# Historial de cambios

Cada entrega es una rama que se une a `main` con un PR. De la más reciente a la más antigua; todas son del 2026-12-14. Quién hizo cada una y cómo se revisó está en el [`ai-log`](specs/ai-log.md).

## Usuarios, roles y publicación · Issues [#25](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/25) a [#27](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/27)

**Agregado**
- Inicio de sesión con Clerk en el portal del equipo. Es opcional en la computadora y obligatorio en Railway: sin las claves, la app no arranca ahí.
- Dos roles. El supervisor ve todo, clasifica, asigna y descarta; el técnico ve solo sus casos, registra la solución y los atiende. La API comprueba cada permiso.
- Sección Mi progreso para cada técnico: meta diaria, casos por atender, tiempo medio y atendidos por día.
- El técnico se elige de una lista de usuarios. El detalle muestra quién tomó la última decisión.
- Rutas `GET /api/acceso` y `GET /api/yo`, y los campos `tecnico_id` y `decidido_por` en el reclamo.
- Archivos para publicar en Railway: un contenedor con la app y Ollama, y `publicar.yml`, que corre las pruebas antes de publicar.
- Variable `DATOS_DE_EJEMPLO`, que carga los reclamos ficticios al iniciar si no hay ninguno.

**Cambiado**
- En el contenedor, los vectores de la política se calculan una sola vez, al arrancar.
- n8n queda solo para la computadora, sin inicio de sesión. Con él, la app ejecuta el triage sola.
- La lista de reclamos ya no se mueve al elegir un filtro.

**Al actualizar**
- Las bases anteriores no sirven: la app lo avisa al iniciar. Cambia de nombre `data/reclamos.db` y la app crea otra.

## Facturas, plazos por tipo y dashboards · [PR #24](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/24) · Issues [#20](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/20) a [#23](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/23)

**Agregado**
- Consulta del plazo en la página pública: con la cédula y la factura, cuánto le queda hoy a cada producto.
- Sección Facturas del portal, que simula el sistema de facturación: ingresar, buscar y reclamar con una factura.
- Sección Dashboards: cinco cifras por estado y gráficas por día, técnico, área, tipo, urgencia y cobertura, con periodo. Cada barra abre la lista de sus reclamos.
- Filtros de la lista por urgencia, tipo, técnico, fecha, cobertura y periodo, que se guardan en la dirección.
- `app/ejemplo.py`: 23 reclamos ficticios para ver los dashboards con datos.

**Cambiado**
- La garantía dura de 6 a 36 meses según el tipo de producto, no siempre 12. Cada vuelta del sombrero son tres meses.
- Una factura puede llevar varios productos. Cada unidad tiene el código de su modelo y un número de serie propio, y el reclamo pide esa serie.
- En la página pública, el reclamo es la última sección. Ya no menciona la IA, el proyecto universitario ni los datos de prueba.
- Claude recibe el tipo de producto y 7 secciones de la política, antes 6 ([medición](docs/evaluacion_rag.md)).

**Al actualizar**
- Las bases anteriores no sirven: la app lo avisa al iniciar. Cambia de nombre `data/reclamos.db` y la app crea otra.

## Página pública y rediseño · [PR #19](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/19) · Issues [#17](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/17) y [#18](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/18)

**Agregado**
- Página pública en `/`, donde el cliente registra su reclamo y ve en qué mes de la garantía está.
- Tabla `compras`, con 12 ventas inventadas, para comprobar que la cédula y la factura son de la misma compra.
- [`DESIGN.md`](DESIGN.md): el sistema visual, en chocolate y beige, basado en el sombrero pintao. Sus doce vueltas son los doce meses de garantía.

**Cambiado**
- El cliente se identifica con su cédula y su factura, no con su nombre. El producto y la fecha salen de la compra.
- El portal del equipo pasa a `/equipo` y ya no crea reclamos.
- Claude, n8n y las herramientas MCP no reciben la cédula ni la factura. Si el cliente las repite en la descripción, se tapan antes de enviarla.
- La descripción admite hasta 1000 caracteres.

**Al actualizar**
- Las bases anteriores no sirven: cambia de nombre `data/reclamos.db` y la app crea otra.

## Documentación final · Issue [#9](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/9)

- `README.md`, este historial y el registro del desarrollo con IA.
- Diagrama de la arquitectura final y sus diferencias con la inicial.

## Pruebas de integración y CI · [PR #16](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/16) · Issue [#8](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/8)

**Agregado**
- Recorridos completos con la app en un servidor real: la demo, el paso por n8n, la caída de cada servicio, una persona que decide durante el triage, y la API y MCP sobre la misma base.
- CI que ejecuta la suite en cada PR y en cada push a `main`.
- Tabla que relaciona los 44 criterios de entonces con sus pruebas, en [`docs/cobertura_criterios.md`](docs/cobertura_criterios.md).

**Cambiado**
- Las pruebas se separan en `tests/unit` y `tests/integration`.

**Corregido en la revisión**
- La CI falla si `uv.lock` no corresponde a `pyproject.toml`.
- Pruebas nuevas o más estrictas para cuatro errores que la suite no detectaba.
- La prueba del límite de 40 triages ya no acepta un bloqueo con menos.

**Límite conocido**
- Con 40 triages a la vez, la app deja de responder hasta que termina alguno.

## Evidencia con Claude real · [`2b54fb4`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/2b54fb4) y [`5f473f8`](https://github.com/aaronbatistaa/proyecto-triage-garantias/commit/5f473f8)

- Resultado de 10 casos con la API real, en [`docs/prueba_claude.md`](docs/prueba_claude.md).
- Capturas con sugerencias reales en lugar de los textos de ejemplo.

## Servidor MCP y flujo de n8n · [PR #14](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/14) · Issues [#6](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/6) y [#7](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/7)

**Agregado**
- Servidor MCP con cuatro herramientas: buscar en la política, listar y obtener reclamos, y proponer una recomendación.
- Flujo de n8n que pide el triage y separa los casos de urgencia alta.
- La búsqueda en la política informa la similitud de cada sección.

**Corregido en la revisión**
- MCP rechaza los argumentos que no existen, en vez de ignorarlos.
- Un `id` que no es entero da el mismo error que la API.
- El servidor avisa al asistente que los textos de los reclamos son datos, no órdenes.
- Una prueba compara los parámetros de los nodos de n8n con la spec.

## Página web · [PR #13](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/13) · Issue [#5](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/5)

**Agregado**
- Dashboard con indicadores y gráfica por área, lista con filtros, formulario y detalle.
- La sugerencia de la IA y la decisión de la persona van en paneles separados, y lo simulado se identifica.

**Corregido en la revisión**
- Atender pide confirmación y muestra la recomendación que se guardará. Antes, un doble clic en "Asignar" cerraba el reclamo.
- El detalle se actualiza al volver a la pestaña.
- No se pierde texto sin guardar, y "Cancelar" vacía el formulario.
- Los botones se reactivan después de un fallo y el foco del teclado no se pierde.
- La lista no se desborda en el teléfono.

## Triage con IA · [PR #12](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/12) · Issue [#4](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/4)

**Agregado**
- Búsqueda en la política con embeddings de Ollama (RAG).
- Skill `evaluador-garantias`, consulta a Claude y validación de su respuesta.
- Modo simulado si falta la clave o falla Claude u Ollama.
- Triage en segundo plano al crear un reclamo, con aviso a n8n y respaldo directo.

**Corregido en la revisión**
- Una respuesta ilegible de Claude u Ollama activa el modo simulado. Antes daba un error 500.
- La Skill aclara que un cobro duplicado se corrige aunque la garantía esté vencida.

## CRUD de reclamos y métricas · [PR #11](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/11) · Issue [#3](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/3)

**Agregado**
- API para crear, listar, obtener, actualizar y descartar reclamos, y para ver las métricas.
- Tabla `reclamos` en SQLite, con restricciones que rechazan datos inválidos.
- Reglas de fecha de compra, plazo de garantía y cambios de estado.

**Corregido en la revisión**
- Dos pruebas, la de los indicadores y la de la hora local, que no detectaban el error que debían detectar.

## Specs, arquitectura y modelo de datos · [PR #10](https://github.com/aaronbatistaa/proyecto-triage-garantias/pull/10) · Issues [#1](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/1) y [#2](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues/2)

**Agregado**
- Constitución, resultado esperado, 31 reglas de negocio, 44 criterios de aceptación y política de garantía ficticia.
- Arquitectura inicial, contrato de la API y modelo de datos.

**Corregido en la revisión**
- El modelo de embeddings pasó de `nomic-embed-text` a `bge-m3`, con una búsqueda más simple.
- Claude solo puede citar las secciones de la política que recibió.
- El modo simulado se usa solo si falla la IA, para no ocultar errores de programación.
