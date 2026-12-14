---
name: Electrónica Narval
description: Reclamos de garantía contados con un sombrero pintao de doce vueltas.
colors:
  chonta: "#2a1610"
  cacao: "#6d3f26"
  canela: "#b4632a"
  fibra: "#dfcbaa"
  leche: "#f1e5d0"
  espuma: "#fbf6ec"
  achiote: "#8f1d14"
  miel: "#e9b45c"
typography:
  display:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "clamp(1.9rem, 9.4vw, 3.9rem)"
    fontWeight: 700
    lineHeight: 1.02
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "clamp(2.2rem, 5vw, 4rem)"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "1.7rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.5
  portal-headline:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "1.85rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  portal-title:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "1.3rem"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  portal-body:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.45
  portal-label:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 600
    lineHeight: 1.45
  portal-cifra:
    fontFamily: "Hanken Grotesk, system-ui, sans-serif"
    fontSize: "3.5rem"
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.03em"
    fontFeature: "lnum, tnum"
rounded:
  recto: "0"
  anillo: "50%"
spacing:
  acciones: "12px"
  campo: "18px"
  panel: "28px"
  margen: "32px"
  margen-telefono-publica: "20px"
  margen-telefono-portal: "16px"
components:
  boton:
    textColor: "{colors.chonta}"
    rounded: "{rounded.recto}"
    padding: "9px 20px"
  boton-hover:
    backgroundColor: "{colors.chonta}"
    textColor: "{colors.leche}"
  boton-principal:
    backgroundColor: "{colors.chonta}"
    textColor: "{colors.leche}"
    rounded: "{rounded.recto}"
    padding: "9px 20px"
  boton-principal-hover:
    backgroundColor: "{colors.cacao}"
    textColor: "{colors.leche}"
  boton-peligro:
    backgroundColor: "{colors.achiote}"
    textColor: "{colors.espuma}"
    rounded: "{rounded.recto}"
    padding: "9px 20px"
  campo-portal:
    backgroundColor: "{colors.espuma}"
    textColor: "{colors.chonta}"
    rounded: "{rounded.recto}"
    padding: "8px 12px"
  campo-publica:
    backgroundColor: "{colors.leche}"
    textColor: "{colors.chonta}"
    rounded: "{rounded.recto}"
    padding: "8px 12px"
  marca-alta:
    backgroundColor: "{colors.achiote}"
    textColor: "{colors.espuma}"
    padding: "1px 9px"
  marca-simulado:
    backgroundColor: "{colors.miel}"
    textColor: "{colors.chonta}"
    padding: "1px 9px"
  panel-sugerencia:
    backgroundColor: "{colors.fibra}"
    textColor: "{colors.chonta}"
    padding: "24px 28px 28px"
  panel-decision:
    backgroundColor: "{colors.espuma}"
    textColor: "{colors.chonta}"
    padding: "24px 28px 28px"
---

# Design System: Electrónica Narval

## Overview

**Creative North Star: "Doce vueltas, doce meses"**

El sombrero pintao de La Pintada, Coclé, se teje en vueltas. Aquí tiene doce, una por cada mes de garantía. De él salen los colores, los anillos y la cinta tejida.

La página pública (`/`) convence y tiene una sola tarea: registrar el reclamo. El sombrero llena la pantalla y el formulario va en su centro, la copa. Al enviar, la vista se aleja y muestra los meses usados, el actual y los que quedan.

El portal (`/equipo`) es para trabajar. Usa los mismos materiales con más calma: la cinta queda solo en el encabezado y el resto son datos, líneas y dos paneles. Lo que dice la IA y lo que decide la persona nunca se mezclan.

**Key Characteristics:**
- Chocolate y beige, sin blanco ni negro puros.
- Esquinas rectas y líneas de 2 px. Lo redondo es solo para los anillos.
- Superficies planas: ninguna sombra.
- Cada estado se entiende por su texto o su forma, además del color.

## Colors

Los nombres vienen de los materiales del sombrero y de la cocina. Los valores están en `base.css`.

### Primary
- **Chonta** (`chonta`): texto, líneas fuertes y acción principal. También es el fondo del encabezado del portal, de la sección de cobertura y del pie de página.

### Secondary
- **Cacao** (`cacao`): texto secundario, borde de los campos del portal, barras de la gráfica y casos cerrados.
- **Canela** (`canela`): lo que está en curso. Ver la regla de abajo.

### Tertiary
- **Achiote** (`achiote`): errores, urgencia alta y la confirmación para descartar un reclamo.
- **Miel** (`miel`): solo contenido simulado.

### Neutral
- **Fibra** (`fibra`): fondo de la página pública y, en el portal, panel de la IA. También es el texto sobre chonta, la línea entre filas y la fila bajo el puntero.
- **Leche** (`leche`): fondo del portal y de los campos de la página pública.
- **Espuma** (`espuma`): panel de la persona, campos, avisos y diálogos del portal. También resalta las filas de urgencia alta.

Contrastes medidos. El mínimo para texto normal es 4.5:1.

| Combinación | Contraste | Uso |
|---|---|---|
| chonta / fibra | 10.86:1 | Texto de la página pública |
| chonta / miel | 9.13:1 | Texto de lo simulado |
| cacao / leche | 7.06:1 | Texto secundario del portal |
| achiote / fibra | 5.63:1 | Errores en la página pública |
| cacao / fibra | 5.55:1 | Rótulos en el panel de la IA |
| canela / fibra | 2.79:1 | Nunca en texto |

### Named Rules
**La regla de la canela.** Como señal de estado, la canela marca solo lo que está en curso: el mes actual y la espera de la sugerencia. Siempre la acompaña un texto que dice lo mismo. Fuera de eso solo es un hilo fino: el subrayado de los enlaces, el cursor de escritura y una hebra del tejido. Nunca colorea texto.

**La regla de las dos voces.** En los paneles del detalle, fibra es lo que dice la IA y espuma es lo que decide la persona. No se intercambian.

## Typography

**Display Font:** Besley (con Georgia)
**Body Font:** Besley en la página pública; Hanken Grotesk (con system-ui) en el portal

**Character:** Besley es una serif gruesa, como la letra de una caja de sombrero. Hanken Grotesk es sencilla y se lee rápido en tablas y formularios. Las dos se sirven desde `letras/`, sin Internet.

### Hierarchy
- **Display** (`display`): título de la copa. Al registrar el reclamo crece hasta `clamp(2.6rem, 5.4vw, 4.6rem)`.
- **Headline** (`headline`, `portal-headline`): títulos de sección en la página pública y título de cada vista en el portal.
- **Title** (`title`, `portal-title`): pasos del proceso, paneles y diálogos.
- **Body** (`body`, `portal-body`): texto corrido. En la página pública, líneas de 52 a 58 caracteres como máximo; la descripción del caso, 60.
- **Label** (`portal-label`): etiquetas, botones y marcas. En la página pública, las etiquetas van en Besley 700.
- **Cifra** (`portal-cifra`): indicadores del portal. Las cifras tienen todas el mismo ancho.

### Named Rules
**La regla de la serif.** En el portal, Besley queda para la marca y los títulos. Todo lo que se lee, se llena o se pulsa va en Hanken Grotesk.

## Layout

**Página pública.** Contenido de hasta 1180 px. La copa ocupa al menos toda la pantalla y el formulario mide hasta 560 px. Entre secciones hay mucho aire (unos 110 px) y el fondo alterna fibra y chonta. En ventanas anchas y bajas (menos de 860 px de alto) el formulario se compacta para verse sin bajar. Hasta 800 px de ancho, las listas y los pasos pasan a una columna; cédula y factura siguen en fila.

**Portal.** Contenido de hasta 1280 px y más denso. Los indicadores van arriba, junto a la gráfica; en el detalle se reducen a una línea. Los dos paneles miden lo mismo. Hasta 1000 px se apilan y cada fila de la tabla pasa a ser un bloque con sus rótulos. Hasta 600 px, los botones de acción ocupan todo el ancho.

## Elevation & Depth

No hay sombras. La profundidad sale del cambio de fondo y de las líneas: 2 px de chonta para separar zonas, 1 px para filas. El diálogo se distingue con su borde y un velo chonta al 60 %.

## Shapes

Esquinas rectas (0) en botones, campos, paneles y diálogos. Los círculos completos se reservan para el sombrero, los anillos de estado y el anillo de espera.

Las pintas del tejido son rectángulos en filas o escalones. Se dibujan con SVG o CSS; no hay fotos.

### Named Rules
**La regla de la línea cortada.** En el portal, un borde de guiones significa «simulado» y nada más. En la página pública, la única línea de guiones es la que encabeza «No cubre». Las pintas del sombrero son tejido, no bordes.

## Components

### Buttons
- **Shape:** recto, borde de 2 px, al menos 44 px de alto. El de enviar mide 58 px.
- **Primary:** fondo chonta y texto leche. Uno por tarea.
- **Secondary:** transparente con borde chonta.
- **Peligro:** fondo achiote y texto espuma. Aparece en el diálogo que confirma, no en el botón que lo abre.
- **Hover / Focus:** el secundario se llena de chonta y el principal pasa a cacao y el de peligro, a chonta, en 160 ms. El foco es un contorno chonta de 3 px; sobre fondo chonta, es fibra.
- **Disabled:** texto cacao, borde tenue y sin relleno.

### Chips
- **Urgencia alta:** fondo achiote con un triángulo. En un caso cerrado queda solo el contorno. Baja y Media van como texto normal.
- **Simulado:** fondo miel, borde de guiones y la palabra «Simulado».

### Cards / Containers
- **Sugerencia y decisión:** dos paneles unidos dentro de un solo borde chonta de 2 px, sin separación. La sugerencia simulada lleva además una franja miel con guiones de lado a lado.

### Inputs / Fields
- **Style:** borde de 2 px, etiqueta siempre visible encima (al lado en los filtros). En la página pública, borde chonta y fondo leche. En el portal, borde cacao y fondo espuma.
- **Focus:** borde chonta y contorno de 3 px pegado al campo.
- **Error:** borde achiote más grueso y, debajo, un mensaje que dice cómo corregirlo.

### Navigation
- **Enlaces:** color del texto, con subrayado canela de 2 px que toma el color del texto al pasar el puntero.
- **Lista:** toda la fila abre el reclamo y recibe el foco completo.

### Anillo de estado
Un anillo que se llena: vacío es Pendiente, a medias es Asignado, lleno es Atendido y tachado es Descartado. Siempre lleva el nombre al lado.

### Cinta tejida
Banda de 40 px, de borde a borde (`cinta.svg`). Toma el color del texto. Abre las secciones chonta de la página pública y cierra el encabezado del portal.

### Sombrero
Doce vueltas en SVG. La del centro es el mes 1; desde 1100 px de ancho, una fila de números del 1 al 12 ayuda a contarlas. Al registrar el reclamo, las usadas quedan enteras, la actual toma canela y las futuras bajan al 26 %. El centro dice el mes con texto. Si la garantía terminó, las doce quedan enteras y dice «más de 12 meses».

La vista se aleja en 1100 ms con frenado suave. Si la persona prefiere menos movimiento, el cambio es inmediato. En el portal, la espera usa un anillo canela de puntos que gira; con menos movimiento, queda quieto.

## Do's and Don'ts

### Do:
- **Do** usar los colores por su nombre (`var(--chonta)`), desde `base.css`.
- **Do** acompañar cada color de estado con un texto o una forma.
- **Do** mantener doce vueltas: cada una es un mes de garantía.
- **Do** usar la cinta para unir secciones, de borde a borde.
- **Do** respetar la preferencia de menos movimiento en cada animación nueva.

### Don't:
- **Don't** escribir texto en canela.
- **Don't** usar miel ni bordes de guiones en el portal para algo que no sea simulado.
- **Don't** mostrar en el panel de la persona un valor que puso la IA sin decirlo debajo («Sugerida por la IA»).
- **Don't** agregar sombras ni esquinas redondeadas.
- **Don't** usar Besley en tablas, campos o botones del portal.
