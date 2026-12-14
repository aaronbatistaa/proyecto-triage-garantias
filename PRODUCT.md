# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Clientes** de Electrónica Narval, una empresa ficticia. Tienen un producto que falla, la factura a mano y quieren saber si la garantía responde. Llegan una vez, muchas veces desde el teléfono.
- **Equipo de soporte.** Revisa los reclamos desde una computadora, corrige lo que sugirió la IA, decide y cierra el caso. Un supervisor consulta los indicadores.

## Product Purpose

Que cada reclamo de garantía llegue a una persona del equipo con una propuesta de área, urgencia, cobertura y recomendación. Tiene éxito si el cliente registra su reclamo sin ayuda y el equipo decide más rápido y con el mismo criterio.

## Positioning

El cliente no escribe qué compró ni cuándo: lo dice su factura. La app solo acepta el reclamo si la cédula y la factura son de la misma compra. Después, la IA sugiere con la política de garantía a la vista y una persona siempre decide.

## Operating Context

- El cliente escribe cédula, número de factura y descripción de la falla en la página pública, en `/`.
- El equipo trabaja en `/equipo`: indicadores, lista, detalle, decisión.
- Es un proyecto universitario que se presenta en vivo, proyectado, en unos 4 minutos, y se ejecuta en una sola computadora.

## Capabilities and Constraints

- Python, FastAPI y SQLite. HTML, CSS y JavaScript sin framework ni compilación. Chart.js se sirve localmente.
- Debe funcionar sin Internet salvo la llamada a Claude: las fuentes y los recursos van en el repositorio.
- El director debe poder explicar cada archivo.
- Una sugerencia simulada siempre se identifica como `Simulado`.
- El portal del equipo no tiene contraseña. Es un límite conocido: la app solo atiende en la propia computadora.
- El cliente no recibe correos ni puede consultar el estado después.

## Brand Commitments

- Nombre: Electrónica Narval. No hay logotipo ni fotos.
- Todo en español, con tuteo.
- Pedido del director: minimalista pero interesante, con una paleta definida derivada del chocolate y el beige.

## Evidence on Hand

- Política de garantía en `docs/politicas_garantia.md`: 12 meses desde la compra, con el último día incluido.
- Compras, cédulas y facturas ficticias, incluidas en el repositorio.
- No existen clientes, testimonios, cifras de atención, premios ni tiempos de respuesta reales. No se inventan.

## Product Principles

1. La factura manda: lo que la app ya sabe, no se le pregunta al cliente.
2. La IA sugiere y la persona decide; la pantalla nunca confunde una cosa con la otra.
3. Nada simulado se presenta como real.
4. Un error dice qué pasó y cómo corregirlo, sin revelar datos de otra persona.
5. Cada pantalla tiene una tarea principal.

## Accessibility & Inclusion

Contraste AA, uso completo con teclado, foco visible, etiquetas en todos los campos y respeto a la preferencia de reducir el movimiento.
