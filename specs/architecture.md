# Arquitectura

Cómo se construye lo que piden [`business-rules.md`](business-rules.md) (`RN`) y [`acceptance-criteria.md`](acceptance-criteria.md) (`CA`). El contrato de cada endpoint está en [`api.md`](api.md) y la tabla en [`modelo_datos.md`](../docs/modelo_datos.md).

## Vista general

El plan con el que empezó el proyecto estaba solo en texto, en [`descripcion-inicial.md`](../docs/referencia/descripcion-inicial.md). Este diagrama lo representa y se dibujó el 2026-12-14, al terminar:

![Arquitectura original: el portal envía el reclamo a n8n, que usa una IA local o gratuita, Skills y RAG](../docs/diagrama_arquitectura_original.png)

Y esta es la arquitectura final, con lo que cambió:

![Arquitectura final: la app Python hace el triage con la API de Claude, Clerk da los usuarios y roles, n8n es opcional y hay una página para el cliente](../docs/diagrama_arquitectura_final.png)

La imagen muestra la versión publicada y marca lo que solo corre en la computadora. Los diagramas siguientes son los detallados: el inicial, el final en la computadora y la [versión publicada](#versión-publicada).

## Arquitectura inicial

Fecha: 2026-12-14.

Es el primer diagrama técnico del proyecto, hecho por el Agente #2 antes de programar.

```mermaid
flowchart LR
    persona(["Equipo de soporte"])
    cliente_mcp(["Cliente MCP<br/>por ejemplo, Claude Code"])

    subgraph local["Computadora local"]
        web["Página web<br/>HTML, CSS, JS y Chart.js"]
        n8n["n8n<br/>flujo de triage"]
        mcp["Servidor MCP<br/>mcp_server.py<br/>proceso aparte"]
        subgraph app["App Python"]
            api["API FastAPI<br/>main.py"]
            triage["Triage<br/>triage.py"]
            rag["Búsqueda en la política<br/>politica.py"]
            datos["Reglas y datos<br/>reglas.py y db.py"]
        end
        bd[("SQLite<br/>reclamos")]
        docs["politicas_garantia.md"]
        skill["SKILL.md<br/>evaluador-garantias"]
        ollama["Ollama<br/>bge-m3"]
    end
    claude["API de Claude"]

    persona --> web
    web -->|"HTTP JSON"| api
    api --> datos
    datos --> bd
    api -->|"en segundo plano"| triage
    triage -->|"1. avisa"| n8n
    n8n -->|"2. pide el triage"| api
    triage --> rag
    triage --> datos
    triage -->|"lee"| skill
    triage -->|"descripción, vigencia y secciones"| claude
    rag -->|"lee"| docs
    rag -->|"embeddings"| ollama
    cliente_mcp --> mcp
    mcp --> datos
    mcp --> rag
```

## Arquitectura final

Fecha: 2026-12-14. Muestra lo que existe en el código al terminar el desarrollo, ejecutado en la computadora.

```mermaid
flowchart LR
    cliente(["Cliente"])
    persona(["Equipo de soporte"])
    cliente_mcp(["Cliente MCP<br/>por ejemplo, Claude Code"])

    subgraph local["Computadora local"]
        publica["Página pública<br/>/"]
        web["Portal del equipo<br/>/equipo, con Chart.js"]
        n8n["n8n<br/>flujo-triage.json"]
        mcp["Servidor MCP<br/>mcp_server.py<br/>proceso aparte"]
        subgraph app["App Python"]
            api["API FastAPI<br/>main.py"]
            personas["Sesión y roles<br/>personas.py"]
            triage["Triage<br/>triage.py"]
            rag["Búsqueda en la política<br/>politica.py"]
            datos["Datos<br/>db.py"]
            reglas["Reglas y modo simulado<br/>reglas.py"]
        end
        bd[("SQLite<br/>facturas, productos, reclamos y metas")]
        docs["politicas_garantia.md"]
        skill["SKILL.md<br/>evaluador-garantias"]
        ollama["Ollama<br/>bge-m3"]
    end
    claude["API de Claude"]
    clerk["Clerk<br/>opcional en la computadora"]

    cliente --> publica
    publica -->|"plazo: cédula y factura<br/>reclamo: además serie y falla"| api
    persona --> web
    web -->|"HTTP JSON"| api
    api --> personas
    personas -.->|"usuarios, si hay claves"| clerk
    api --> datos
    api -->|"en segundo plano"| triage
    triage -->|"1. avisa, si está configurado"| n8n
    n8n -->|"2. pide el triage"| api
    triage --> rag
    triage -->|"lee"| skill
    triage -->|"descripción, tipo, vigencia y secciones"| claude
    triage -->|"sugerencia, o nada si falló la IA"| datos
    datos -->|"aplica las reglas y simula"| reglas
    datos --> bd
    rag -->|"lee"| docs
    rag -->|"embeddings"| ollama
    cliente_mcp -->|"stdio"| mcp
    mcp --> datos
    mcp --> rag
    mcp -.->|"reutiliza validación y mensajes"| api
```

`reglas.py` también da la lista de valores, la vigencia y la excepción `FallaIA` a los demás módulos. Esas flechas se omiten para que el diagrama se lea.

### Diferencias con la inicial

El recorrido del triage es el previsto. Cambió esto:

| Cambio | Motivo |
|---|---|
| Hay una página pública para el cliente | El director lo pidió al probar la app: el cliente registra su propio reclamo y se identifica con cédula y factura, para que nadie reclame la compra de otra persona |
| Hay tablas `facturas` y `productos`, y una sección para ingresarlas | También lo pidió: una factura lleva varios productos, y el número de serie demuestra que el reclamado es uno de ellos. La sección hace el papel del sistema de facturación, que en la empresa sería otro programa |
| El servidor MCP importa de `main.py` la validación de textos y los mensajes de error | Así responde lo mismo que la API sin repetir código. Por eso su proceso también carga FastAPI, pero no abre ningún puerto |
| El servidor MCP se inicia sin `.env` | `uv` falla si el archivo no existe, y el servidor debe funcionar sin él. De paso, no recibe la clave de Claude |
| Reglas y datos aparecen separados, y el modo simulado está a la vista | Es más fiel al código: `db.py` arma la sugerencia simulada al guardar, con los valores que la persona tenga en ese momento |
| n8n aparece como opcional | Sin `N8N_WEBHOOK_URL`, la app hace el triage directamente |
| El portal puede pedir inicio de sesión, con dos roles | Publicada en internet, cualquiera podría ver las cédulas. Además, cada técnico ve solo sus casos |
| Cada técnico tiene una sección con sus cifras y su meta diaria | La pidió el director: que cada persona vea su rendimiento sin compararse con otras |
| La app se puede publicar en un contenedor | Al principio solo corría en la computadora. Ver [Versión publicada](#versión-publicada) |

El modelo de embeddings cambió antes de programar, en la revisión del PR #10: la primera versión del diagrama (commit `5b4d173`) decía `nomic-embed-text`, y el diagrama inicial de arriba ya muestra `bge-m3`.

Frente al plan de [`descripcion-inicial.md`](../docs/referencia/descripcion-inicial.md), anterior a este diagrama, lo principal es que el LLM pasó de local o gratuito a la API de Claude. El motivo está en [Decisiones](#decisiones).

## Versión publicada

Así queda al publicarla en Railway. Los pasos están en el [README](../README.md#publicarlo-en-railway).

```mermaid
flowchart LR
    cliente(["Cliente"])
    persona(["Supervisor o técnico"])
    github["GitHub Actions<br/>publicar.yml"]
    clerk["Clerk<br/>usuarios y roles"]
    claude["API de Claude"]

    subgraph railway["Railway"]
        subgraph contenedor["Contenedor"]
            arranque["arranque.py"]
            app["App Python<br/>las dos páginas y la API"]
            ollama["Ollama<br/>bge-m3"]
        end
        volumen[("Volumen /data<br/>reclamos.db")]
    end

    cliente -->|"HTTPS, sin sesión"| app
    persona -->|"inicia sesión"| clerk
    persona -->|"HTTPS, con su sesión"| app
    app -->|"claves de firma y usuarios"| clerk
    arranque -->|"inicia"| app
    arranque -->|"inicia y prepara"| ollama
    app -->|"embeddings"| ollama
    app --> volumen
    app -->|"descripción, tipo, vigencia y secciones"| claude
    github -->|"si pasan las pruebas"| railway
```

- **La imagen** la describe el `Dockerfile`. Lleva la app, Ollama y el modelo `bge-m3`, ya descargado. `.dockerignore` excluye todo y nombra lo que entra, así que no se cuela un `.env` ni una base de datos.
- **Al arrancar**, `arranque.py` inicia la app sin esperar a Ollama. En otro hilo inicia Ollama, carga el modelo y calcula los vectores de la política, que quedan en memoria. Mientras tanto la app atiende, y un triage espera a que termine. Si Ollama falla, sale simulado.
- **Los datos** están en un volumen montado en `/data`. El contenedor se reemplaza en cada publicación; el volumen se conserva.
- **Railway** construye con el `Dockerfile` que encuentra en la raíz, comprueba que `/` responda antes de usar la versión nueva y reinicia la app si se cae. La ruta de comprobación se configura en su panel.
- **Al publicar**, `publicar.yml` corre primero las pruebas. Solo se activa si cambió algo que entra en la imagen. Si falta el secreto `RAILWAY_TOKEN`, avisa y no publica.
- **n8n y el servidor MCP no se publican.** Son para la computadora. Con inicio de sesión, n8n no puede pedir el triage; la app lo ejecuta sola.

### Inicio de sesión

1. `/equipo` se entrega a cualquiera, pero sin datos. `sesion.js` pide `GET /api/acceso`: si hay una clave de Clerk, carga su inicio de sesión.
2. Con la sesión abierta, cada pedido lleva el token de Clerk en `Authorization`.
3. `personas.py` comprueba la firma, quién lo emitió y el vencimiento. Busca a la persona en la lista de usuarios de Clerk, que recuerda 60 segundos, y toma su rol.
4. El endpoint pide una persona (`Actual`) o un supervisor (`Supervisor`). Si es un técnico, `db.py` filtra por su id.

La página oculta lo que el rol no puede usar, pero quien decide es la API (RN-41).

## Componentes

La app son siete módulos de Python y dos páginas, más un script para llenar los dashboards y otro que arranca el contenedor.

| Pieza | Responsabilidad | No hace |
|---|---|---|
| `app/main.py` | Define los endpoints, valida el formato de lo que entra, traduce los errores a códigos HTTP, lanza el triage en segundo plano y sirve las dos páginas | Reglas de negocio ni SQL |
| `app/reglas.py` | Reglas sin red ni base de datos: listas de valores, formato de cédula, factura, serie y código (RN-03), ocultarlos antes de salir hacia la IA o n8n (RN-32), plazo de cada tipo y lo que queda (RN-14, RN-35), totales de la factura (RN-37), transiciones (RN-10 a RN-13, RN-20) y modo simulado (RN-30). También da la hora actual con `ahora()` y define la excepción `FallaIA` | Leer ni guardar datos |
| `app/personas.py` | Dice quién hace cada pedido: comprueba la sesión de Clerk, lee los usuarios y sus roles, y da la lista de técnicos (RN-39 a RN-42). Impide arrancar en Railway sin las claves | Guardar usuarios ni contraseñas |
| `app/db.py` | Crea las tablas, carga las facturas ficticias y hace todas las lecturas y escrituras. Cada cambio lee la fila, aplica las reglas y guarda en una sola transacción. A un técnico le da solo sus reclamos (RN-41). Calcula las métricas (RN-23, RN-24, RN-34) | Llamar a servicios |
| `app/politica.py` | Divide la política por secciones, pide los embeddings a Ollama y devuelve las secciones relevantes | Decidir la cobertura |
| `app/triage.py` | Avisa a n8n, consulta a Claude, valida su respuesta, recurre al modo simulado y entrega el resultado a `db.py` | Calcular fechas ni cambiar el estado |
| `app/mcp_server.py` | Expone las cuatro herramientas MCP sobre `db.py` y `politica.py`, con la validación y los mensajes de `main.py`. Responde sin la cédula, la factura ni la serie (RN-32) | Repetir reglas |
| `app/ejemplo.py` | Llena una base vacía con reclamos ficticios de triage simulado, para ver los dashboards. Se ejecuta a mano, o al iniciar la app si `DATOS_DE_EJEMPLO` tiene valor | Llamar a servicios ni tocar una base con reclamos |
| `app/static/` | La página pública, con la consulta del plazo y el reclamo, y el portal, con el inicio de sesión, Reclamos, Dashboards y Facturas | Decidir reglas ni permisos; muestran lo que responde la API |
| `arranque.py` | En el contenedor, inicia Ollama y la app. En la computadora no se usa | Detener la app si Ollama falla |
| `n8n/flujo-triage.json` | Recibe el aviso, pide el triage a la app y separa los casos de urgencia alta | Clasificar ni guardar datos |
| `.claude/skills/evaluador-garantias/SKILL.md` | Instrucciones de evaluación para Claude. Es la única copia: la app la lee en cada triage | — |

Cuatro detalles del portal:

- Los filtros van en la dirección, como `/equipo#/?tipo=Laptop&dias=7`. Por eso una barra de una gráfica puede enlazar a su lista, y el botón Atrás funciona.
- Muestra los textos de las personas y de la IA con `textContent`, nunca como HTML, porque son texto libre.
- Al editar envía solo los campos que la persona cambió, porque enviar `area` o `urgencia` las marca como manuales (RN-07).
- En la lista y en el detalle rotula `triage_origen` como "Origen del triage", no como origen del texto: una recomendación propuesta después por MCP no lo cambia (RN-19, RN-31).

## Carpetas

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── personas.py             Sesión de Clerk y roles
│   ├── reglas.py
│   ├── db.py
│   ├── politica.py
│   ├── triage.py
│   ├── mcp_server.py
│   ├── ejemplo.py
│   ├── facturas_ficticias.json Ventas inventadas para la demo
│   └── static/
│       ├── base.css            Colores, letra, botones y campos comunes
│       ├── index.html          Página pública, con landing.css y landing.js
│       ├── equipo.html         Portal: equipo.css, sesion.js, equipo.js (Reclamos), progreso.js, dashboards.js y facturas.js
│       ├── comun.js            Pedidos, fechas y errores de campo comunes
│       ├── cinta.svg, icono.svg
│       ├── letras/             Besley y Hanken Grotesk, con sus licencias
│       └── chart.umd.js        Chart.js guardado en el repo
├── n8n/
│   └── flujo-triage.json       Flujo exportado
├── tests/
│   ├── conftest.py             Reemplazos comunes a todas las pruebas
│   ├── unit/                   Cada módulo por separado, y el flujo de n8n
│   └── integration/            API, roles, triage, MCP y página; recorridos completos
│       ├── portal.py           Inicia la app en un servidor real
│       └── servicios.py        Claude, Ollama y n8n falsos
├── .claude/skills/evaluador-garantias/SKILL.md
├── .github/workflows/
│   ├── ci.yml                  Ejecuta las pruebas en cada PR
│   └── publicar.yml            Las repite y publica en Railway
├── Dockerfile                  Imagen con la app y Ollama
├── .dockerignore               Lo único que entra en la imagen
├── arranque.py                 Inicia el contenedor
├── .mcp.json                   Registro del servidor MCP
├── .env.example                Variables sin secretos
├── pyproject.toml
├── uv.lock
├── README.md                   Instalación y uso
├── CHANGELOG.md                Historial de cambios
├── constitution.md             Principios y decisiones; es la autoridad
├── PRODUCT.md                  Para quién es el producto, según el director
├── DESIGN.md                   Sistema visual de las dos páginas
├── data/reclamos.db            Se crea al iniciar; no se versiona
├── docs/
│   ├── politicas_garantia.md   Fuente de la búsqueda
│   ├── modelo_datos.md
│   ├── evaluacion_rag.md       Medición de la búsqueda
│   ├── prueba_claude.md        Prueba con Claude real
│   ├── cobertura_criterios.md  Qué prueba comprueba cada criterio
│   ├── capturas/               Imágenes de la página
│   ├── diagrama_arquitectura_original.png y _final.png
│   └── referencia/             Enunciado y descripción inicial
└── specs/
    ├── outcome.md
    ├── business-rules.md
    ├── acceptance-criteria.md
    ├── architecture.md
    ├── api.md
    ├── ai-log.md               Registro del trabajo con agentes
    └── prompts/                Prompts enviados a cada agente
```

## Flujo de creación y triage

```mermaid
sequenceDiagram
    actor C0 as Cliente
    participant L as Página pública
    actor P as Equipo
    participant W as Portal
    participant A as App
    participant N as n8n
    participant O as Ollama
    participant C as Claude

    C0->>L: Cédula, factura y falla
    L->>A: POST /api/reclamos
    A->>A: Busca la compra y guarda como Pendiente
    A-->>L: 201 con el número y el último día de garantía
    Note over A: Desde aquí, en segundo plano
    opt n8n configurado
        A->>N: Aviso al webhook, máximo 60 s
        N->>A: POST /api/reclamos/ID/triage
        A->>O: Embeddings
        O-->>A: Vectores
        A->>C: Descripción, vigencia y secciones
        C-->>A: Sugerencia en JSON
        A->>A: Valida y guarda la sugerencia
        A-->>N: 200 con el reclamo
        N-->>A: 200, con la prioridad
    end
    opt El reclamo sigue sin triage
        A->>A: Ejecuta el mismo triage directamente
    end
    loop Cada 2 s, hasta ver la sugerencia
        W->>A: GET /api/reclamos/ID
    end
    W-->>P: Muestra la sugerencia y su origen
```

### Al crear

1. La página pública envía `POST /api/reclamos`. La app valida el formato, busca el producto con esa cédula, esa factura y esa serie, guarda el reclamo como `Pendiente` y responde 201 con lo que le interesa al cliente (RN-01 a RN-03, RN-09, RN-25, RN-33).
2. Después de responder, FastAPI ejecuta la tarea en segundo plano con `BackgroundTasks`.
3. Si `N8N_WEBHOOK_URL` tiene valor, la app avisa a n8n y espera hasta 60 segundos (RN-26). n8n llama a `POST /api/reclamos/{id}/triage` y, con el resultado, separa los casos de urgencia `Alta`.
4. La app vuelve a leer el reclamo. Si `triage_origen` sigue nulo y el reclamo no está en un estado final, ejecuta el triage directamente. No le importa por qué falló n8n ni qué respondió: lo que cuenta es si la sugerencia está guardada.
5. El portal consulta el reclamo cada 2 segundos hasta que aparece la sugerencia, con un límite de 2 minutos. Si no llega, ofrece el botón "Ejecutar triage". La lista se consulta cada 2 segundos mientras está abierta, porque un reclamo nuevo puede no aparecer todavía en un filtro de área.

### El triage

Es una sola función, `triage.ejecutar_triage(id)`. La usan n8n, el respaldo directo y el botón de la página, todos con el mismo resultado.

1. Lee el reclamo. Si no existe o está en un estado final, lo rechaza (RN-22, RN-28).
2. Calcula la vigencia con el tipo de producto, `fecha_compra` y la fecha local de `created_at` (RN-14).
3. `politica.py` busca las secciones relevantes (ver [Búsqueda en la política](#búsqueda-en-la-política)).
4. Llama a Claude con `SKILL.md` como instrucciones y con la descripción, el tipo, la vigencia y las secciones como datos. Pide la salida en JSON con el esquema de [`api.md`](api.md#respuesta-de-claude).
5. Valida la respuesta, incluida la cita contra las secciones enviadas (RN-27), y calcula `aplica_garantia` en código (RN-16).
6. Si los pasos 3 a 5 lanzan `FallaIA`, anota el motivo en el log y marca el resultado como simulado (RN-29). Cualquier otro error no se captura aquí (ver [Cuando algo falla](#cuando-algo-falla)).
7. Guarda en una transacción que **vuelve a leer la fila**. En ese momento comprueba que el reclamo no esté en un estado final (RN-28), respeta los valores manuales (RN-07) y, si el resultado es simulado y ya hay una sugerencia de Claude, conserva la anterior (RN-28). Si no la hay, arma aquí la sugerencia simulada (RN-30, RN-31).

El paso 7 vuelve a leer porque el triage tarda varios segundos y una persona puede editar o descartar el reclamo mientras tanto.

La sugerencia simulada se arma dentro de esa misma transacción, con la fila recién leída. Primero se fijan el área y la urgencia que quedarán guardadas: la manual si existe o, si no, la de las tablas de RN-30. Con ellas se arman la cita y el texto. Así, si la persona cambia el área durante el triage, la sugerencia ya usa la nueva; y si lo intenta justo mientras se guarda, su edición espera a que termine. Es posible porque `reglas.simular(reclamo, vigente)` no usa la red y tarda muy poco. Una edición hecha después del triage no recalcula la cita: para eso se repite el triage.

### Búsqueda en la política

1. El documento se divide por sus títulos `##`: hoy son 11 secciones.
2. Ollama convierte en vectores la descripción y cada sección completa, con su título, usando `bge-m3`. En el contenedor, los de las secciones se calculan una sola vez, al arrancar.
3. Se eligen las 7 secciones más parecidas a la descripción, por similitud coseno.
4. Si el producto no está vigente, el triage añade "Plazo de la garantía" cuando no está entre las 7. La descripción del problema casi nunca habla del plazo, y sin esa sección Claude no podría citarla.

Claude solo puede citar una de las secciones que recibió (RN-27). La elección del modelo y de las 7 secciones se midió con 36 frases: ver [`evaluacion_rag.md`](../docs/evaluacion_rag.md).

## Cuando algo falla

El reclamo ya está guardado antes de que intervenga cualquier servicio, así que ningún fallo lo pierde (RN-25).

| Falla | Qué hace la app | Qué ve la persona | Criterio |
|---|---|---|---|
| n8n sin configurar | Ejecuta el triage directamente | Nada distinto | CA-37 |
| n8n apagado, con error o sin respuesta en 60 s | Lo anota en el log y ejecuta el triage directamente | La sugerencia tarda más | CA-37 |
| n8n responde, pero no hizo el triage | Lo detecta al leer el reclamo y lo ejecuta | Nada distinto | CA-37 |
| Ollama apagado, sin el modelo o sin respuesta en 10 s | No llama a Claude; usa el modo simulado | Sugerencia marcada como simulada | CA-40 |
| Falta la clave de Claude | `consultar_claude` lanza `FallaIA` sin crear el cliente; usa el modo simulado | Igual | CA-38 |
| Claude da error, no responde en 40 s o rechaza la solicitud | Usa el modo simulado | Igual | CA-38 |
| Claude responde algo inválido | Descarta toda la respuesta y usa el modo simulado | Igual | CA-39 |
| Falla Ollama o Claude y ya había una sugerencia de Claude | Conserva la anterior | Aviso de que Claude no está disponible | CA-44 |
| n8n configurado en una app con inicio de sesión | n8n recibe 401 al pedir el triage. La app lo ejecuta directamente | Nada distinto | CA-37 |
| Ollama todavía está arrancando en el contenedor, o no pudo iniciar | La app atiende igual; usa el modo simulado | Sugerencia marcada como simulada | CA-40 |
| Clerk no responde | Las rutas del equipo responden 503. No deja entrar a nadie sin comprobar quién es. La página pública sigue, salvo que muchos pedidos del equipo queden esperando a la vez: cada uno espera hasta 3 s | Un aviso para volver a intentarlo | CA-56 |
| Falta una clave de Clerk en Railway, o solo hay una en cualquier equipo | No arranca, y el log dice qué claves faltan | La app no responde | — |
| La base es de una versión anterior | No arranca y no la cambia (`BaseAnterior`) | La terminal dice que hay que cambiarle el nombre | — |
| Error inesperado en el triage | Anota el error completo en el log y no guarda nada. `POST .../triage` responde 500 | El reclamo como estaba, editable, con el botón "Ejecutar triage" | CA-43 |
| La app se cierra durante un triage, también al publicar otra versión | Nada: la tarea se pierde y no se retoma sola | El reclamo sin sugerencia, editable, con el botón "Ejecutar triage" | — |

Los tiempos están elegidos para que un triage completo quepa en la espera de n8n: 10 s de Ollama más 40 s de Claude son menos que 60 s. Son límites de espera sin recibir datos, no de duración total: un servicio que responde muy lento, pero sin detenerse, puede tardar más. Por eso el cliente de Claude va sin reintentos (`max_retries=0`): un reintento podría pasar del límite y la app lanzaría un segundo triage. Si aun así coinciden dos, no se daña nada: cada uno guarda en su propia transacción y se aplican las mismas comprobaciones del paso 7.

### Qué cuenta como falla de la IA

El modo simulado no puede ocultar un error de programación. Por eso hay una sola excepción propia, `reglas.FallaIA`, y `ejecutar_triage` captura solo esa. Se lanza con un motivo en estos casos, los de RN-29:

| Dónde | Causa |
|---|---|
| `triage.consultar_claude` | `ANTHROPIC_API_KEY` está vacía. Se comprueba antes de crear el cliente |
| `triage.consultar_claude` | El SDK lanza `anthropic.APIError`: error de la API, sin conexión o tiempo agotado |
| `triage.consultar_claude` | La respuesta fue rechazada por el modelo o quedó cortada (`stop_reason` distinto de `end_turn`) |
| Validación en `triage.py` | La respuesta no es válida según RN-27 |
| `politica.calcular_embeddings` | Ollama no responde, agota el tiempo o devuelve un error, por ejemplo porque falta el modelo |

Cada vez que se captura, se anota una advertencia en el log con el número del reclamo y el motivo, también cuando se conserva una sugerencia anterior (RN-28). La clave nunca se escribe en el log.

Cualquier otra excepción sigue la fila "Error inesperado": no activa el modo simulado.

## Variables de entorno

En la computadora, antes de iniciar hay que descargar el modelo de embeddings una vez, con `ollama pull bge-m3` (1,2 GB).

Las variables van en `.env`, que no se versiona; `.env.example` muestra los nombres. La app se inicia con `uv run --env-file .env`, así que no hace falta otra dependencia para leerlas. El servidor MCP se inicia sin ese archivo, con `uv run python -m app.mcp_server`: usa solo `DB_PATH` y `OLLAMA_URL` con sus valores por defecto, funciona aunque no exista `.env` y no recibe la clave de Claude ni las de Clerk. Si alguien cambia una de esas dos variables, debe añadir `--env-file .env` en `.mcp.json` para que la app y el servidor usen la misma base.

| Variable | Por defecto | Uso |
|---|---|---|
| `ANTHROPIC_API_KEY` | vacía | Clave de Claude. Vacía: modo simulado |
| `CLAUDE_MODEL` | `claude-opus-5-5` | Modelo de Claude |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Dirección de Ollama |
| `N8N_WEBHOOK_URL` | vacía | Webhook de n8n, por ejemplo `http://127.0.0.1:5678/webhook/triage-reclamo`. Vacía: triage directo |
| `APP_URL` | `http://127.0.0.1:8000` | Dirección con la que n8n llama a la app. Si n8n corre en Docker Desktop: `http://host.docker.internal:8000` |
| `DB_PATH` | `data/reclamos.db` | Archivo de SQLite |
| `CLERK_PUBLISHABLE_KEY` | vacía | Clave pública de Clerk. La recibe el navegador. Vacía: sin inicio de sesión |
| `CLERK_SECRET_KEY` | vacía | Clave secreta de Clerk, para leer los usuarios. Van las dos o ninguna |
| `DATOS_DE_EJEMPLO` | vacía | Con cualquier valor, carga los reclamos de ejemplo al iniciar si no hay ninguno |

En Railway, las claves van en las variables del servicio, no en un archivo. Además se usan estas:

| Variable | Quién la pone | Uso |
|---|---|---|
| `RAILWAY_ENVIRONMENT_ID` | Railway | Indica que la app está publicada: sin las claves de Clerk, no arranca |
| `PORT` | Railway | Puerto en el que atiende la app. Sin él, 8000 |
| `DB_PATH` | `Dockerfile` | `/data/reclamos.db`, dentro del volumen |
| `TZ` | `Dockerfile` | `America/Panama`, para que "hoy" sea el día local |
| `OLLAMA_HOST`, `OLLAMA_KEEP_ALIVE`, `OLLAMA_NUM_PARALLEL` | `Dockerfile` | Ollama atiende solo dentro del contenedor, no saca el modelo de la memoria y resuelve un pedido a la vez |
| `RAILWAY_TOKEN` | Secreto de GitHub, no de Railway | Permite que `publicar.yml` publique |

En la computadora, la app escucha solo en `127.0.0.1`: sin las claves de Clerk, quien abra `/equipo` ve las cédulas. En el contenedor escucha en todas las direcciones, detrás del proxy de Railway, y exige iniciar sesión. Falta un límite de intentos en la página pública: hoy nada impide probar facturas hasta acertar.

## Sustituir los servicios en las pruebas

Ninguna prueba llama a Claude, Ollama ni n8n. Se sustituyen de dos formas: casi todas las pruebas reemplazan funciones, y los recorridos completos usan servidores falsos.

### Reemplazar funciones

Los servicios del triage, y también la hora, pasan por cuatro funciones normales. La app no tiene interfaces ni clases para esto: la prueba reemplaza la función con `monkeypatch.setattr` de `pytest`.

| Función | Devuelve | En las pruebas |
|---|---|---|
| `triage.consultar_claude(instrucciones, mensaje)` | El texto de la respuesta, sin validar; lanza `FallaIA` si no la consigue | Un JSON fijo, un texto inválido, `FallaIA` u otra excepción |
| `politica.calcular_embeddings(textos, segundos=10)` | Una lista de vectores; lanza `FallaIA` si Ollama falla | Vectores fijos, `FallaIA` u otra excepción |
| `triage.avisar_n8n(reclamo_id)` | Nada; lanza una excepción si falla | Ejecuta el triage, no hace nada o falla |
| `reglas.ahora()` | Fecha y hora local con zona | La fecha que pide el criterio |

Reglas para que funcione:

- Estas funciones se llaman siempre a través de su módulo, por ejemplo `politica.calcular_embeddings(...)`. Con `from app.politica import calcular_embeddings`, el reemplazo no tendría efecto.
- `consultar_claude` devuelve texto sin validar para que las pruebas cubran también la validación (CA-39).
- Las fixtures automáticas de `tests/conftest.py` dejan las cuatro con un reemplazo seguro, vacían `ANTHROPIC_API_KEY` y `N8N_WEBHOOK_URL`, y usan una base temporal. Así, una prueba que olvide sustituirlas tampoco llama a un servicio real.
- **`tests/unit/` prueba las funciones reales** que llaman a Claude, Ollama y n8n, con la red sustituida. Para CA-38 usa el SDK de Claude con una clave falsa y respuestas fijas, y comprueba que cada fallo se traduce a `FallaIA`. Con la clave vacía, comprueba además que no se crea el cliente.
- Otra prueba hace que `consultar_claude` lance un error cualquiera, como `TypeError`, y comprueba que no se guarda nada simulado.
- Clerk se sustituye aparte, en `test_personas.py`: se reemplazan `personas._pedir_usuarios` y `personas._firmas`, y las sesiones se firman con una clave creada en la prueba. Así se comprueba de verdad que se rechacen una firma ajena y una sesión vencida.
- Otra prueba compara todas las rutas de la app con la lista de las públicas y las del equipo. Si alguien añade una y no decide de cuál es, falla.
- `TestClient` espera a que terminen las tareas en segundo plano. Es útil para casi todas las pruebas, pero CA-30 necesita un servidor `uvicorn` real en un puerto libre para medir que la respuesta llega antes que el triage.

### Servidores falsos en los recorridos

Los archivos `tests/integration/test_recorrido_*.py` prueban el sistema desde afuera. La app corre en un servidor `uvicorn` real y usa su código de red sin reemplazos, con el SDK de Claude incluido. Solo cambian sus variables de entorno: las direcciones a las que llama y una clave falsa.

| Servidor falso | Variable que lo apunta | Qué hace |
|---|---|---|
| `Claude` | `ANTHROPIC_BASE_URL`, del SDK | Responde con el formato de la API. Puede quedarse "pensando" hasta que la prueba lo permita |
| `Ollama` | `OLLAMA_URL` | Devuelve vectores que cuentan las palabras de cada texto |
| `N8n` | `N8N_WEBHOOK_URL` | Sigue los nodos de `n8n/flujo-triage.json` y llama a la app |

Los tres se pueden apagar o cortar a mitad de un pedido. El servidor MCP de estos recorridos corre en su propio proceso, sobre la misma base que la app.

## Decisiones

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Siete módulos en una carpeta | Capas de servicios, repositorios y modelos | Para cuatro tablas y quince endpoints, las capas solo añaden archivos que explicar |
| Cédula, factura y serie, comprobadas contra las facturas | Pedir solo la cédula | Cualquiera puede escribir la cédula de otra persona. Con la factura hace falta además un dato que tiene quien compró, y el producto y la fecha ya no se pueden inventar. La serie demuestra que el producto es el que se vendió, y no otro igual |
| El error no dice si falló la cédula o la factura | Un mensaje para cada caso | Serviría para averiguar quién compró. Si las dos coinciden, sí dice que falló la serie: quien escribe ya tiene la factura |
| Una fila por unidad, con la serie como clave | Una columna de cantidad | Dos televisores iguales tienen series distintas, y cada reclamo es de uno |
| El plazo de cada tipo está en el código y en la política | Que Claude lea el plazo y calcule | Las fechas se calculan igual siempre y se pueden probar. Una prueba comprueba que los dos digan los mismos meses |
| Dinero en centavos enteros | Decimales de coma flotante | 0.1 + 0.2 no da 0.3; con centavos, el total siempre cuadra |
| Una función de triage para n8n, respaldo y botón | Lógica dentro de n8n | En Python se prueba y hay un solo comportamiento |
| La app decide el respaldo leyendo `triage_origen` | Confiar en la respuesta de n8n | n8n puede responder bien sin haber hecho el triage (CA-37) |
| `BackgroundTasks` de FastAPI | Celery, Redis o una cola propia | No añade procesos. El costo es que un triage interrumpido no se retoma solo; se repite con el botón |
| Endpoints `def` normales | `async` en toda la app | `sqlite3` y los clientes son síncronos; FastAPI ya los ejecuta en hilos |
| La página pregunta cada 2 s | WebSocket o eventos del servidor | Es una consulta simple a un endpoint que ya existe |
| Una conexión por operación, y `BEGIN IMMEDIATE` al escribir | Una conexión global compartida | El triage, la página y el servidor MCP pueden escribir a la vez; así cada cambio lee y guarda sin que otro se meta en medio |
| Funciones reemplazables con `monkeypatch` | Clases abstractas o inyección de dependencias | Mismo resultado con menos piezas |
| Salida JSON con esquema, y además validación en código | Confiar solo en el esquema | El esquema ya limita la cita a los títulos enviados, pero no garantiza un texto con contenido, y en las pruebas la respuesta no pasa por él |
| API de Claude para evaluar y redactar | Un LLM local o gratuito, como decía la descripción inicial ("IA local/gratuita") | La tarea pide entender español libre, aplicar criterios, redactar y devolver un JSON exacto, y los LLM que caben en una computadora personal son mucho más pequeños. No se midió un LLM local en este proyecto. El costo es que necesita clave, internet y pago por uso; sin ellos queda el modo simulado. El enunciado permite combinar IA local y en la nube |
| Embeddings locales con Ollama | Un servicio de embeddings en la nube | Comparar textos es una tarea más simple: un modelo local encontró la sección esperada en las 36 frases de la medición, sin clave ni costo por uso. Además, Claude no ofrece embeddings, así que haría falta otro proveedor |
| `bge-m3` como modelo de embeddings | `nomic-embed-text`, el elegido al principio; `embeddinggemma` | Es multilingüe y acertó más con una búsqueda más simple. `embeddinggemma` no cargó en Ollama 0.40.19. El costo es una descarga de 1,2 GB en vez de 274 MB ([medición](../docs/evaluacion_rag.md)) |
| Comparar por sección completa | Comparar por oración, con dos secciones fijas | Era más difícil de explicar y solo hacía falta para compensar a `nomic-embed-text` |
| Una excepción propia, `FallaIA` | Capturar cualquier error y pasar al modo simulado | Un error de programación quedaría oculto detrás de una sugerencia simulada |
| Claude recibe las 7 secciones más parecidas | Enviar la política completa | La política actual cabría entera, pero la constitución pide RAG y así funciona igual si el documento crece |
| Calcular los embeddings en cada triage | Guardarlos en caché o en una base vectorial | Son 12 textos cortos y en la computadora Ollama tarda unos 0,2 s, o menos de 1 s si debe cargar el modelo; sin caché no hay nada que invalidar. La excepción es el contenedor: su CPU es más lenta y podría pasar de los 10 s, así que `arranque.py` guarda en memoria los de la política. Si el texto cambia, no se usan |
| El servidor MCP usa `db.py` directamente | Que llame a la API HTTP | Funciona con la app cerrada y aplica las mismas reglas |
| Esfuerzo `low` en la llamada a Claude | El valor por defecto del modelo, `medium` | Es una clasificación corta y debe terminar en menos de 40 s. Se revisa si CA-35 no se cumple |
| Chart.js guardado en el repo | Cargarlo desde un CDN | La gráfica funciona sin internet durante la demo |
| `PATCH` para editar y cambiar de estado | Un endpoint por acción | RN-11 permite atender y guardar la recomendación en la misma edición |
| Clerk para el inicio de sesión | Guardar usuarios y contraseñas en la base | Las contraseñas, los códigos por correo y las sesiones son fáciles de hacer mal. El costo es depender de un servicio externo: si no responde, el equipo no entra |
| El rol en `public_metadata` de Clerk | Una tabla de roles en SQLite, o `unsafe_metadata` | El usuario no puede cambiar `public_metadata`, y no hace falta una pantalla para administrar roles. El costo es que un cambio tarda hasta un minuto en notarse |
| Los permisos comparan el id del técnico | Comparar el nombre | Dos personas pueden llamarse igual, y un nombre puede cambiar. El nombre se guarda solo para mostrarlo |
| El reclamo de otro técnico responde 404 | Responder 403 | Un 403 confirmaría que ese reclamo existe |
| Cerrado por defecto: sin claves, la app no arranca en Railway | Arrancar sin inicio de sesión y avisar en el log | Un olvido en la configuración dejaría las cédulas a la vista de cualquiera |
| Sin claves, en la computadora no se pide sesión | Exigir Clerk siempre | La demo y las pruebas funcionan sin internet ni cuentas |
| Un solo contenedor con la app y Ollama | Dos servicios, o embeddings de otro proveedor | Hay una sola pieza que publicar, se conserva el modelo que se midió y Ollama no queda expuesto. El costo es una imagen más grande y más memoria |
| SQLite en un volumen de Railway | PostgreSQL | Es el mismo código que en la computadora. El costo es que solo puede correr una copia de la app |
