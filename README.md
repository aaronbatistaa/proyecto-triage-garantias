# Portal de reclamos de garantía

Una empresa ficticia, Electrónica Narval, recibe y atiende reclamos de garantía en dos páginas:

- **La pública**, donde el cliente consulta cuánto le queda a la garantía de su producto y registra su reclamo.
- **El portal del equipo**, con tres secciones: Reclamos, donde soporte modifica la recomendación, atiende o descarta; Dashboards; y Facturas, que simula el sistema de facturación de la empresa.

Al crearse un reclamo, la IA sugiere el área, la urgencia, si la garantía lo cubre y una recomendación, apoyada en una sección de la política. **La IA sugiere; una persona siempre decide.**

![Página pública: cuánto le queda a la garantía de cada producto de la factura](docs/capturas/01-plazo.png)

![Portal del equipo: dashboards](docs/capturas/05-dashboards.png)

Proyecto final de Tópicos Especiales II, U.T.P. Lo construyeron agentes de IA con roles definidos, dirigidos por Aaron Batista. Cómo se hizo: [`specs/ai-log.md`](specs/ai-log.md).

## Cómo funciona

1. El cliente escribe su cédula, su factura, el número de serie y qué falla. La app comprueba que los tres datos sean de la misma compra y toma de ahí el producto, su tipo y la fecha. El reclamo se guarda al instante y el resto ocurre en segundo plano.
2. La app avisa a n8n, que pide el triage. Sin n8n, lo ejecuta ella misma.
3. Ollama, en el equipo, encuentra las 7 secciones de la política más parecidas al problema (RAG).
4. Claude recibe la descripción, el tipo de producto, esas secciones y las instrucciones de la Skill, y responde un JSON que la app valida. Los plazos los calcula el código.
5. La persona revisa la sugerencia, escribe la recomendación final, asigna un técnico y atiende o descarta el reclamo.

Si falta la clave o falla Claude u Ollama, la app usa un **modo simulado** con reglas por palabras clave, siempre marcado como `Simulado`. El diagrama está en [`specs/architecture.md`](specs/architecture.md#arquitectura-final).

## Ejecutarlo

Los comandos se probaron en macOS. Necesitas [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala Python 3.13 si falta, y [Ollama](https://ollama.com/download) abierto. Sin Ollama la app también funciona, en modo simulado.

```bash
git clone https://github.com/aaronbatistaa/proyecto-triage-garantias.git
cd proyecto-triage-garantias
cp -n .env.example .env
ollama pull bge-m3
uv run --env-file .env uvicorn app.main:app
```

| Página | Dirección |
|---|---|
| Pública, para el cliente | <http://127.0.0.1:8000> |
| Portal del equipo | <http://127.0.0.1:8000/equipo> |

Para detener la app, pulsa `Ctrl+C`.

- `cp -n` crea `.env` solo si no existe, así que no borra una clave ya guardada.
- `bge-m3` ocupa 1,2 GB y se descarga una sola vez.
- La base se crea sola en `data/reclamos.db`.

### Clave de Claude

Es el único servicio de pago. Sin clave, la app funciona en modo simulado.

1. En la [consola de Claude](https://platform.claude.com), crea una clave personal dentro de un workspace, no una clave de la organización.
2. Escríbela en `.env`, en `ANTHROPIC_API_KEY=`. Ese archivo no se sube al repositorio.
3. Reinicia la app.

Las demás variables están explicadas en [`.env.example`](.env.example).

### Si algo no sale como esperas

| Qué ves | Qué hacer |
|---|---|
| `No environment file found at: .env` | Falta `cp -n .env.example .env` |
| Todo sale `Simulado` | La terminal dice el motivo después de "triage sin Claude": falta la clave, u Ollama está cerrado o sin el modelo |
| La página se ve como antes de actualizar la rama | Recárgala sin caché: `Cmd+Shift+R` en macOS o `Ctrl+Shift+R` en Windows y Linux |
| La app no inicia y la terminal dice que la base `es de una versión anterior` | Cambia de nombre `data/reclamos.db` y reinicia la app, que crea otra |
| Cambiaste `.env` y no pasa nada | Reinicia la app; lo lee solo al iniciar |

## Probarlo

**Pruebas automáticas.** No necesitan clave, Ollama ni n8n:

```bash
uv run pytest
```

Es normal que una salga como `xfailed`: demuestra un [límite conocido](#límites).

**Recorrido a mano**, también con el modo simulado:

1. **Consultar.** En la página pública, escribe la cédula y la factura de la laptop. La factura trae dos productos con plazos distintos: a la laptop le queda más de un año y el cargador ya venció.
2. **Crear.** Pulsa "Reclamar este producto" en la laptop, escribe su serie y la descripción "El cargador saca chispas y tiene un rayón".
3. **Ver la sugerencia.** Abre el reclamo en `/equipo`. Aparece sola, con urgencia `Alta`, la cobertura, la sección citada y el origen del triage.
4. **Decidir.** "Usar la sugerencia", cambia el texto, escribe un técnico y pulsa "Asignar".
5. **Atender.** Pide confirmación y muestra la recomendación con la que se cerrará. Ya no admite cambios.
6. **Descartar otro.** Crea un segundo reclamo y pulsa "Descartar". Sale de los pendientes, pero se conserva y sigue contando en el total.
7. **Ver los dashboards.** Pulsa una cifra o una barra: abre la lista de esos reclamos.
8. **Probar con tu propia factura.** En Facturas, "Ingresar factura". Con un código conocido, como `TEL-P55`, se llenan el producto, el tipo y el precio. Al guardarla, "Reclamar como cliente" abre la página pública con sus datos.

Las facturas son inventadas y están en [`app/facturas_ficticias.json`](app/facturas_ficticias.json). Estas sirven para probar:

| Cédula | Factura | Serie | Qué muestra |
|---|---|---|---|
| `8-000-1001` | `FN-10482` | `LN14-48207` | Laptop en garantía: 24 meses |
| `8-000-1001` | `FN-10482` | `CC65-48211` | Cargador de la misma factura, vencido: 6 meses. Se registra y lo avisa |
| `8-000-1012` | `FN-10036` | `RC40-20418` | Refrigeradora en garantía: 36 meses. El televisor de esa factura ya venció |
| `8-000-1001` | `FN-10482` | `RE50-51702` | La serie es de un producto de otra factura: no se registra |
| `8-000-1002` | `FN-10482` | `LN14-48207` | La factura es de otra persona: no se registra |

**Dashboards con datos.** Este comando llena una base vacía con 23 reclamos ficticios de las últimas tres semanas. No llama a Claude: todos quedan como `Simulado`. Usa una base aparte para no mezclarlos con los tuyos:

```bash
DB_PATH=data/ejemplo.db uv run python -m app.ejemplo
DB_PATH=data/ejemplo.db uv run --env-file .env uvicorn app.main:app
```

Con el ejemplo del cargador se nota para qué sirve la IA: Claude entiende que el rayón no causó la falla y mantiene la cobertura; el modo simulado encuentra la palabra "rayón" y la niega. Las respuestas de Claude están en [`docs/prueba_claude.md`](docs/prueba_claude.md).

## n8n (opcional)

El flujo recibe el aviso de la app, pide el triage y separa los casos de urgencia alta. Estos pasos se probaron con n8n 3.4.1 y Docker Desktop en macOS.

1. Inicia n8n. El puerto queda abierto solo para este equipo, porque el webhook no pide contraseña:

   ```bash
   docker run -d --name n8n-portal -p 127.0.0.1:5678:5678 -e N8N_PERSONALIZATION_ENABLED=false -v n8n_portal:/home/node/.n8n docker.n8n.io/n8nio/n8n:3.4.1
   ```

2. Abre <http://127.0.0.1:5678> y crea la cuenta local que pide la primera vez.
3. Crea un flujo. En el menú "..." junto a su nombre, elige "Import JSON" y abre [`n8n/flujo-triage.json`](n8n/flujo-triage.json). Si pregunta por una herramienta de IA, pulsa "Skip".
4. Pulsa "Publish" y confirma.
5. Pon estos valores en `.env` y reinicia la app:

   ```bash
   N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/triage-reclamo
   APP_URL=http://host.docker.internal:8000
   ```

6. Crea un reclamo y abre "Executions" en n8n: se ve qué rama tomó.

Importa el flujo desde el editor, no con `n8n import:workflow`: por la línea de comandos, la dirección del webhook queda distinta. Si n8n no responde, la app hace el triage directamente y lo anota en la terminal.

Para detenerlo, `docker stop n8n-portal`; para volver a usarlo, `docker start n8n-portal`. Si n8n corre sin Docker, deja `APP_URL` con su valor original.

## MCP

Con el servidor MCP, un asistente consulta los reclamos y propone recomendaciones, aunque la app esté cerrada. Al abrir esta carpeta, Claude Code pide aprobar `portal-reclamos`, registrado en [`.mcp.json`](.mcp.json). Después puedes pedirle, por ejemplo: "Lista los reclamos pendientes y propón una recomendación para el más urgente".

| Herramienta | Qué hace |
|---|---|
| `buscar_politica` | Busca en la política de garantía. Necesita Ollama |
| `listar_reclamos` | Lista los reclamos, con filtros por estado y área |
| `obtener_reclamo` | Muestra un reclamo |
| `proponer_recomendacion` | Cambia solo la recomendación de la IA. No decide ni cambia el estado |

El servidor no lee `.env`. Si cambias `DB_PATH` u `OLLAMA_URL`, añade `--env-file .env` en `.mcp.json` para que use los mismos valores que la app:

```json
"args": ["run", "--env-file", ".env", "python", "-m", "app.mcp_server"]
```

## Skill

[`evaluador-garantias`](.claude/skills/evaluador-garantias/SKILL.md) contiene los criterios con que Claude evalúa un reclamo. La app envía ese mismo archivo en cada triage, así que hay una sola fuente. En Claude Code se usa con `/evaluador-garantias`.

## Entregables

| Entregable | Dónde está |
|---|---|
| Repositorio con ramas | Una rama por entrega, unida a `main` con un PR |
| Issues | [Issues](https://github.com/aaronbatistaa/proyecto-triage-garantias/issues?q=is%3Aissue) |
| Commits identificables | Cada mensaje empieza con su autor: `[Coordinador]` o `[Agente #N]` ([detalle](specs/ai-log.md#cómo-leer-los-commits)) |
| PRs | [PRs](https://github.com/aaronbatistaa/proyecto-triage-garantias/pulls?q=is%3Apr), con la revisión del Agente #5 en los comentarios |
| Pruebas unitarias | [`tests/unit`](tests/unit) |
| Pruebas de integración | [`tests/integration`](tests/integration) |
| Pruebas automatizadas (CI) | [`ci.yml`](.github/workflows/ci.yml) ejecuta toda la suite en cada PR y en cada push a `main` |
| Cobertura de los criterios | [`docs/cobertura_criterios.md`](docs/cobertura_criterios.md): qué prueba comprueba cada uno |
| Sistema visual | [`DESIGN.md`](DESIGN.md) |
| Historial de cambios | [`CHANGELOG.md`](CHANGELOG.md) |
| Modelo de datos | [`docs/modelo_datos.md`](docs/modelo_datos.md) |
| Diagramas de arquitectura, original y final | [`specs/architecture.md`](specs/architecture.md#vista-general) |
| AI Development Log | [`specs/ai-log.md`](specs/ai-log.md) |
| Specs | [Resultado esperado](specs/outcome.md), [arquitectura](specs/architecture.md), [reglas de negocio](specs/business-rules.md), [API](specs/api.md), [criterios de aceptación](specs/acceptance-criteria.md) y [ai-log](specs/ai-log.md) |
| Además | [Constitución](constitution.md), [prompts](specs/prompts), [política de garantía](docs/politicas_garantia.md), [medición del RAG](docs/evaluacion_rag.md) y [prueba con Claude](docs/prueba_claude.md) |

## Temas aplicados

| Tema | En el proyecto |
|---|---|
| Multiagentes | Un coordinador y cinco roles; quien revisa no es quien programa |
| Spec-Driven Development | Reglas y criterios escritos antes que el código; las pruebas citan el criterio que cubren |
| IA en la nube y local | Claude evalúa y redacta; Ollama calcula los embeddings |
| RAG | Búsqueda por significado en la política de garantía |
| Skills y MCP | La Skill que usan la app y Claude Code, y un servidor MCP propio |
| Automatización | Flujo de n8n con respaldo en la app |
| Control humano | La IA no puede cerrar un reclamo ni escribir la recomendación final |

## Límites

- Es una demo local: no tiene usuarios ni contraseñas y solo responde en `127.0.0.1`. La página pública no enlaza el portal, pero cualquiera que conozca la dirección `/equipo` puede abrirlo.
- La cédula, la factura y la serie evitan que alguien reclame solo con saber un nombre, o con un producto que no está en su factura. Quien tenga los tres datos de otra persona sí podría hacerlo.
- Las facturas se ingresan a mano en el portal. No hay conexión con un sistema de facturación real.
- Los plazos por tipo son una decisión de este proyecto, no una lista oficial.
- Si la app se cierra durante un triage, no lo retoma sola; se repite con "Ejecutar triage".
- Con 40 triages a la vez, la app deja de responder hasta que termina alguno ([detalle](docs/cobertura_criterios.md#error-conocido)).
- Lo que no se probó está en el [ai-log](specs/ai-log.md#sin-probar).
