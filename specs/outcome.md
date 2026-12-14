# Resultado esperado

## Problema

El equipo de soporte recibe reclamos de garantía escritos en texto libre. Para cada uno, alguien debe leerlo, decidir a qué área va, qué tan urgente es y si la garantía lo cubre, y revisar la política a mano. Es lento, dos personas pueden decidir distinto y no hay una vista del total de reclamos ni de su estado.

## Usuarios

Los usuarios son los miembros del equipo de soporte técnico de una empresa ficticia:

- **Quien registra** el reclamo con los datos del cliente.
- **El técnico** que revisa la sugerencia, decide la recomendación y cierra el caso.
- **Quien supervisa** la operación desde el dashboard.

Son funciones, no permisos: el portal no tiene cuentas ni roles. El cliente que reclama no usa el portal.

## Objetivo

Que cada reclamo llegue a la persona con una propuesta de área, urgencia, cobertura y recomendación, apoyada en una sección de la política. **La IA sugiere; una persona siempre decide.**

## Resultado esperado y cómo se comprueba

| Resultado | Se comprueba con |
|---|---|
| El equipo crea, consulta, modifica y descarta reclamos | CA-01 a CA-21 |
| La cobertura respeta el plazo exacto, incluido su último día | CA-22 a CA-26 |
| El dashboard muestra total, estados y áreas con cifras que cuadran | CA-27 a CA-29 |
| Un reclamo nuevo recibe su sugerencia sin hacer esperar a quien lo registra | CA-30 a CA-35 |
| Si n8n, Ollama o Claude fallan, el reclamo no se pierde y lo simulado se identifica | CA-36 a CA-44 |

El proyecto cumple su objetivo si todos los criterios de [`acceptance-criteria.md`](acceptance-criteria.md) pasan y la demo recorre en vivo: crear, ver la sugerencia, modificar la recomendación, atender un reclamo y descartar otro.

## Alcance

- Dashboard con indicadores por estado y gráfica por área.
- CRUD de reclamos, con descarte lógico.
- Triage con Claude, apoyado en [`politicas_garantia.md`](../docs/politicas_garantia.md), y modo simulado como respaldo.
- Flujo mínimo en n8n y servidor MCP propio.
- Ejecución local.

El comportamiento exacto está en [`business-rules.md`](business-rules.md).

## Fuera de alcance

Autenticación, pagos, envíos, integración con ERP, reservas, adjuntos, notificaciones y despliegue en la nube. La IA tampoco cierra, asigna ni descarta reclamos.
