# Resultado esperado

## Problema

El equipo de soporte recibe reclamos de garantía escritos en texto libre. Para cada uno, alguien debe leerlo, decidir a qué área va, qué tan urgente es y si la garantía lo cubre, y revisar la política a mano. Es lento, dos personas pueden decidir distinto y no hay una vista del total de reclamos ni de su estado.

## Usuarios

- **El cliente**, que en la página pública consulta cuánto le queda a su garantía y registra su reclamo con su cédula, el número de factura, el de serie y la falla.
- **El técnico** que revisa la sugerencia, decide la recomendación y cierra el caso.
- **Quien supervisa** la operación desde los dashboards.

Los dos últimos son del equipo de soporte de una empresa ficticia y trabajan en `/equipo`. Son funciones, no permisos: la app no tiene cuentas ni roles.

## Objetivo

Que cada reclamo llegue a la persona con una propuesta de área, urgencia, cobertura y recomendación, apoyada en una sección de la política. **La IA sugiere; una persona siempre decide.**

## Resultado esperado y cómo se comprueba

| Resultado | Se comprueba con |
|---|---|
| El cliente registra un reclamo solo si la cédula, la factura y la serie son de la misma compra | CA-01 a CA-05, CA-46 |
| El cliente sabe cuánto le queda a cada producto de su factura | CA-48, CA-49 |
| El equipo ingresa y consulta facturas para probar | CA-50 a CA-52 |
| El equipo consulta, modifica y descarta reclamos | CA-06 a CA-21 |
| La IA no recibe la cédula, la factura ni la serie | CA-45 |
| La cobertura respeta el plazo de cada tipo de producto, incluido su último día | CA-22 a CA-26, CA-47 |
| Los dashboards muestran cifras que cuadran y llevan a sus reclamos | CA-27 a CA-29, CA-53 a CA-55 |
| Un reclamo nuevo recibe su sugerencia sin hacer esperar al cliente | CA-30 a CA-35 |
| Si n8n, Ollama o Claude fallan, el reclamo no se pierde y lo simulado se identifica | CA-36 a CA-44 |

El proyecto cumple su objetivo si todos los criterios de [`acceptance-criteria.md`](acceptance-criteria.md) pasan y la demo recorre en vivo: consultar el plazo y registrar como cliente, ver la sugerencia, modificar la recomendación, atender un reclamo y descartar otro.

## Alcance

- Dashboards con indicadores por estado y gráficas por día, técnico, área, tipo, urgencia y cobertura.
- Página pública con la consulta del plazo y el formulario de reclamo.
- Ingreso y consulta de facturas, como simulación del sistema de facturación.
- CRUD de reclamos, con descarte lógico.
- Triage con Claude, apoyado en [`politicas_garantia.md`](../docs/politicas_garantia.md), y modo simulado como respaldo.
- Flujo mínimo en n8n y servidor MCP propio.
- Ejecución local, o publicada en Railway con inicio de sesión para el equipo.

El comportamiento exacto está en [`business-rules.md`](business-rules.md).

## Fuera de alcance

Usuarios para los clientes, pagos, envíos, integración con ERP, reservas, adjuntos y notificaciones. La IA tampoco cierra, asigna ni descarta reclamos.
