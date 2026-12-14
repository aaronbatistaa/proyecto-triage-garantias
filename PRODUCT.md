# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Clientes** de Electrónica Narval, una empresa ficticia. Tienen un producto que falla, la factura a mano y quieren saber si la garantía responde. Llegan una vez, muchas veces desde el teléfono.
- **Equipo de soporte.** Revisa los reclamos desde una computadora, corrige lo que sugirió la IA, decide y cierra el caso. Son dos roles: el **supervisor** ve todo, asigna, descarta, ingresa facturas y consulta los indicadores; el **técnico** ve solo sus casos, registra la solución y los atiende.

## Product Purpose

Que cada reclamo de garantía llegue a una persona del equipo con una propuesta de área, urgencia, cobertura y recomendación. Tiene éxito si el cliente registra su reclamo sin ayuda y el equipo decide más rápido y con el mismo criterio.

## Positioning

El cliente no escribe qué compró ni cuándo: lo dice su factura. Sabe en el momento cuánto le queda a cada producto, y la app solo acepta el reclamo si la cédula, la factura y el número de serie son de la misma compra. Después, la IA sugiere con la política de garantía a la vista y una persona siempre decide.

## Operating Context

- El cliente consulta su plazo con la cédula y la factura, y reclama con esos datos, el número de serie y la falla. Todo en la página pública, en `/`.
- El equipo trabaja en `/equipo`, con tres secciones: Reclamos (lista, detalle y decisión), Dashboards y Facturas. Un técnico solo ve la primera, con el nombre "Mis casos".
- Facturas simula el sistema de facturación, que en la empresa sería otro programa.
- Es un proyecto universitario que se presenta en vivo, proyectado, en unos 4 minutos, y se ejecuta en una sola computadora o publicado en Railway.

## Capabilities and Constraints

- Python, FastAPI y SQLite. HTML, CSS y JavaScript sin framework ni compilación. Chart.js se sirve localmente.
- En la computadora y sin inicio de sesión, debe funcionar sin Internet salvo la llamada a Claude: las fuentes y los recursos van en el repositorio. El inicio de sesión sí se carga desde Clerk.
- El director debe poder explicar cada archivo.
- Una sugerencia simulada siempre se identifica como `Simulado`.
- El portal del equipo pide iniciar sesión con Clerk. En la computadora puede usarse sin él, y entonces la app solo atiende ahí. El cliente nunca necesita un usuario.
- El cliente no recibe correos ni puede consultar el estado después.

## Brand Commitments

- Nombre: Electrónica Narval. No hay logotipo ni fotos.
- Todo en español, con tuteo.
- Pedido del director: minimalista pero interesante, con una paleta definida derivada del chocolate y el beige.
- La página pública no habla de la IA ni de que es un proyecto universitario. Dice que hay un equipo excelente que resuelve rápido, sin cifras ni testimonios.

## Evidence on Hand

- Política de garantía en `docs/politicas_garantia.md`: de 6 a 36 meses desde la compra, según el tipo de producto, con el último día incluido.
- Facturas, productos y cédulas ficticios, incluidas en el repositorio.
- No existen clientes, testimonios, cifras de atención, premios ni tiempos de respuesta reales. No se inventan.

## Product Principles

1. La factura manda: lo que la app ya sabe, no se le pregunta al cliente.
2. La IA sugiere y la persona decide; la pantalla nunca confunde una cosa con la otra.
3. Nada simulado se presenta como real.
4. Un error dice qué pasó y cómo corregirlo, sin revelar datos de otra persona.
5. Cada pantalla tiene una tarea principal.

## Accessibility & Inclusion

Contraste AA, uso completo con teclado, foco visible, etiquetas en todos los campos y respeto a la preferencia de reducir el movimiento.
