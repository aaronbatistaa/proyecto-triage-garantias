# Proyecto Final: Portal de Soporte Técnico para Gestión y Triage de Reclamos de Garantía

**Asignatura:** Tópicos Especiales II (U.T.P. - F.I.S.C. @ 1GS-242 II 2026)  
**Docente:** Prof. Regis Rivera  
**Estudiante:** Aaron Batista  
**Modalidad:** Individual  
**Enfoque:** Desarrollo de Software Asistido por IA con Multiagentes, MCP, Skills, SDD y Flujos Automatizados (Costo $0)

---

## 1. Descripción Aprobada por el Profesor (MS Teams)

> *"Portal para el equipo de soporte técnico de la empresa, donde se visualizan dashboards de la cantidad de reclamos, reclamos atendidos, asignados y reclamos por área. Incluye CRUD completo para crear los formularios de reclamo, leerlos, modificar la recomendación o descartar el reclamo."*

**Enfoque técnico de construcción:**  
Aplicación construida bajo **Spec-Driven Development (SDD)** y un esquema **multiagente con MCP**, apalancada por un flujo automatizado en **n8n** con IA local/gratuita, **RAG** sobre políticas de garantía y **Skills** que clasifican el área y la urgencia, validan la cobertura y preparan la recomendación para aprobación humana.

---

## 2. Alcance Funcional (Perspectiva de Usuario)

### A. Dashboard del Equipo de Soporte Técnico
Vista principal orientada a la supervisión rápida de la operación con **4 indicadores clave**:
* **Cantidad total de reclamos** registrados en el sistema.
* **Reclamos atendidos** (cerrados / resueltos).
* **Reclamos asignados** (en manos de un técnico).
* **Reclamos por área** (distribución visual por categoría: *Hardware*, *Software*, *Garantía*, *Facturación*, etc.).

### B. CRUD de Reclamos
La entidad principal del sistema es `Reclamo`:

* **Create (Crear):** Formulario para registrar nuevos reclamos (producto, fecha de compra, descripción de la falla y área opcional). Guarda el registro en estado `Pendiente` y activa el flujo de triage en **n8n**.
* **Read (Leer):** Lista y vista de detalle de cada reclamo, junto con la alimentación de los **dashboards** y filtros por estado o área.
* **Update (Actualizar):** Punto de control **Human-in-the-Loop**. Permite **modificar la recomendación** generada por la IA, asignar el reclamo a un técnico (`asignado_a`), ajustar el `area` y cambiar el estado (`Pendiente`, `Asignado`, `Atendido`).
* **Delete (Eliminar):** Permite **descartar el reclamo** (eliminación lógica cambiando a `Descartado` o eliminación física si es duplicado/*spam*).

### Fuera de Alcance
* No incluye pasarelas de pago, logística de envíos ni integraciones con ERP externos.
* No abarca el tema vetado ("Reservas").

---

## 3. Modelo de Datos Mínimo (SQLite)

Tabla principal: `reclamos`

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | `INTEGER PK` | Identificador único autoincremental |
| `producto` | `TEXT` | Nombre o código del producto reportado |
| `fecha_compra` | `TEXT` | Fecha de compra para validar garantía |
| `descripcion` | `TEXT` | Detalle de la falla reportada |
| `area` | `TEXT` | Ej: `Hardware`, `Software`, `Garantía`, `Facturación` (sugerida por IA) |
| `urgencia` | `TEXT` | `Baja`, `Media`, `Alta` (sugerida por IA) |
| `asignado_a` | `TEXT` | Nombre del técnico o `Sin asignar` |
| `estado` | `TEXT` | `Pendiente`, `Asignado`, `Atendido`, `Descartado` |
| `aplica_garantia` | `INTEGER` | `1` (Sí) / `0` (No) según RAG de políticas |
| `recomendacion_ia` | `TEXT` | Borrador de respuesta / resolución editable por el humano |
| `created_at` | `TEXT` | Fecha y hora de creación |

---

## 4. Arquitectura y Stack Tecnológico (Costo $0)

| Componente | Herramienta Seleccionada | Costo |
| :--- | :--- | :---: |
| **Motor de IA (LLM)** | **Ollama / LM Studio** (IA Local offline) o capa gratuita de **Google Gemini API** (IA Nube) | $0 |
| **Orquestador de Flujos** | **n8n** (*self-hosted* local vía Node.js o Docker) | $0 |
| **Integración (MCP)** | **Servidor MCP** conectado a SQLite / sistema de archivos / GitHub | $0 |
| **Base de Datos** | **SQLite** (archivo local ligero) | $0 |
| **Base de Conocimiento (RAG)** | Documentos Markdown/PDF con políticas de garantía + búsqueda vectorial local | $0 |
| **Desarrollo Asistido** | **Antigravity / Cursor / Gemini CLI** (capas gratuitas) | $0 |

---

## 5. Equipo Multiagente y Roles Definidos

El estudiante actúa como **Jefe / Director del Proyecto**, dirigiendo y aprobando el trabajo de los agentes por fase:

| Agente | Rol Asignado | Fase / Responsabilidad Principal |
| :--- | :--- | :--- |
| **Agente #1** | *Product & Specs Agent* | Redacción de `outcome`, `business-rules`, `acceptance-criteria` e `issues`. |
| **Agente #2** | *Architect Agent* | Diseño de `architecture`, modelo de datos SQLite, contratos `api` y diagramas. |
| **Agente #3** | *Dev Agent (Backend/Frontend)* | Implementación del CRUD, dashboards, *Webhook* con n8n y servidor **MCP**. |
| **Agente #4** | *QA & Testing Agent* | Creación y ejecución de pruebas unitarias y pruebas automatizadas de endpoints. |
| **Agente #5** | *Reviewer / Docs Agent* | Revisión de código (*Code Review* en PRs), `README`, `CHANGELOG` y `ai-log`. |

---

## 6. Checklist de Entregables Obligatorios (Rúbrica Oficial)

**Calificación Final = 40% [Repo/Issues/Commits + Specs + Aplicación + Temas Aplicados] + 60% [Presentación + Respuestas a Dudas]**

- [ ] **Repositorio Git con uso de ramas (*branches*)**
- [ ] **Issues** documentando tareas y requerimientos
- [ ] **Commits identificables** (etiquetando `[Humano]` o `[Agente #X]`)
- [ ] **PRs / Equivalente** (revisión por humano y/o agente)
- [ ] **Pruebas unitarias**
- [ ] **Pruebas automatizadas**
- [ ] **Historial de cambios** (`CHANGELOG.md`)
- [ ] **AI Development Log** (`ai-log.md`)
- [ ] **Specs completas:**
  - [ ] `outcome.md`
  - [ ] `architecture.md`
  - [ ] `business-rules.md`
  - [ ] `api.md`
  - [ ] `acceptance-criteria.md`
  - [ ] `ai-log.md`
- [ ] **Modelo de datos** (esquema SQLite / diagrama ER)
- [ ] **Diagrama de arquitectura final** (y original para comparación)
- [ ] **README.md** completo con instrucciones de ejecución

---

## 7. Estructura del Repositorio

```text
proyecto-triage-garantias/
├── README.md
├── CHANGELOG.md                   # Historial de cambios
├── constitution.md                # Principios, stack y reglas no negociables (SDD)
├── specs/
│   ├── outcome.md                 # Objetivo, dashboards y valor esperado
│   ├── architecture.md            # Decisiones técnicas y diagramas (original y final)
│   ├── business-rules.md          # Reglas de negocio de garantías, áreas y triage
│   ├── api.md                     # Contratos de endpoints CRUD, métricas y webhook
│   ├── acceptance-criteria.md     # Criterios Dado / Cuando / Entonces
│   └── ai-log.md                  # AI Development Log (roles, prompts, evidencia)
├── docs/
│   ├── modelo_datos.md            # Esquema / diagrama ER de SQLite
│   ├── diagrama_arquitectura_original.png
│   ├── diagrama_arquitectura_final.png
│   └── politicas_garantia.md      # Fuente de conocimiento para RAG
├── skills/
│   └── evaluador-garantias/
│       └── SKILL.md               # Instrucciones y formato JSON para el agente
├── mcp/
│   └── mcp_config.json            # Configuración del servidor MCP
├── workflows/
│   └── n8n_triage_flow.json       # Flujo exportado de n8n
├── src/                           # Código fuente del portal (Dashboards + CRUD)
└── tests/
    ├── unit/                      # Pruebas unitarias
    └── integration/               # Pruebas automatizadas
```

---

## 8. Plan de Presentación y Fechas Clave

* **Presentación en clase:** **Hoy, 14 de diciembre | 6:30 PM – 8:30 PM | Salón 3-418**
  * **Duración máxima:** 4 minutos.
  * **Límite de diapositivas:** Máximo 5 láminas.
  * **Estructura sugerida de las 5 láminas:**
    1. **Lámina 1 – Problema y Arquitectura:** Portal de soporte + diagrama de arquitectura de alto nivel (original) y final.
    2. **Lámina 2 – Evidencia de Entregables (parte 1):** `Specs` y `Modelo de datos`.
    3. **Lámina 3 – Evidencia de Entregables (parte 2):** `Issues / PRs / Commits identificables` y `Pruebas unitarias/automatizadas`.
    4. **Lámina 4 – AI Development Log:** Roles de los multiagentes, uso de MCP/Skills y decisiones tomadas como director del proyecto.
    5. **Lámina 5 – Demo en vivo:** Dashboards (total, atendidos, asignados, por área) + ciclo CRUD completo (crear → triage IA/RAG → modificar recomendación → descartar).
* **Entrega final en MS Teams:** Máximo el **16 de diciembre a las 5:30 PM** en la asignación `"Proyecto Final"`.