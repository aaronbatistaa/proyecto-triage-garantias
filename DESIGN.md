---
name: Electrónica Narval
description: Reclamos de garantía contados con un sombrero pintao: cada vuelta son tres meses.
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
    fontSize: "clamp(2.9rem, 6.2vw, 5.2rem)"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Besley, Georgia, serif"
    fontSize: "clamp(2.1rem, 4.4vw, 3.5rem)"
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
    fontSize: "3.6rem"
    fontWeight: 700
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

**Creative North Star: "Tu garantía, vuelta por vuelta"**

El sombrero pintao de La Pintada, Coclé, se teje en vueltas. Aquí cada vuelta son tres meses de garantía: dos para un cargador, ocho para una laptop, doce para una refrigeradora. De él salen los colores, los anillos y la cinta tejida.

La página pública (`/`) va de saber a actuar: cuánto te queda, qué cubre, quién te atiende y, al final, el reclamo. El sombrero acompaña la consulta y teje las vueltas del producto elegido. En la última sección llena la pantalla y el formulario va en su centro, la copa. Al enviar, la vista se aleja y se ve el sombrero de ese producto.

El portal (`/equipo`) es para trabajar. Usa los mismos materiales con más calma: la cinta queda solo en el encabezado y el resto son datos, líneas y paneles. Tiene cuatro secciones: Reclamos, Dashboards y Facturas para el supervisor; Mis casos y Mi progreso para el técnico. Lo que dice la IA y lo que decide la persona nunca se mezclan.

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
- **Cacao** (`cacao`): texto secundario, borde de los campos del portal, barras de las gráficas, reclamos atendidos y casos cerrados.
- **Canela** (`canela`): lo que está en curso, incluidos los reclamos asignados. Ver la regla de abajo.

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
| espuma / cacao | 8.16:1 | Cifra de Atendidos |
| espuma / canela | 4.10:1 | Cifra de Asignados, solo en letra grande y negrita (mínimo 3:1) |
| canela / fibra | 2.79:1 | Nunca en texto |

### Named Rules
**La regla de la canela.** Como señal de estado, la canela marca solo lo que está en curso: la vuelta actual, los reclamos asignados y la espera de la sugerencia. Siempre la acompaña un texto que dice lo mismo. Fuera de eso solo es un hilo fino: el subrayado de los enlaces, el cursor de escritura y una hebra del tejido. Nunca colorea texto.

**La regla de las dos voces.** En los paneles del detalle, fibra es lo que dice la IA y espuma es lo que decide la persona. No se intercambian.

## Typography

**Display Font:** Besley (con Georgia)
**Body Font:** Besley en la página pública; Hanken Grotesk (con system-ui) en el portal

**Character:** Besley es una serif gruesa, como la letra de una caja de sombrero. Hanken Grotesk es sencilla y se lee rápido en tablas y formularios. Las dos se sirven desde `letras/`, sin Internet.

### Hierarchy
- **Display** (`display`): título del inicio. El de reclamo registrado usa `clamp(2.6rem, 5.4vw, 4.6rem)`.
- **Headline** (`headline`, `portal-headline`): títulos de sección en la página pública y título de cada vista en el portal.
- **Title** (`title`, `portal-title`): pasos del proceso, paneles y diálogos.
- **Body** (`body`, `portal-body`): texto corrido. En la página pública, líneas de 52 a 58 caracteres como máximo; la descripción del caso, 60.
- **Label** (`portal-label`): etiquetas, botones y marcas. En la página pública, las etiquetas van en Besley 700.
- **Cifra** (`portal-cifra`): totales de los dashboards. Las cifras tienen todas el mismo ancho.

### Named Rules
**La regla de la serif.** En el portal, Besley queda para la marca y los títulos. Todo lo que se lee, se llena o se pulsa va en Hanken Grotesk.

## Layout

**Página pública.** Contenido de hasta 1180 px. El inicio y la consulta van a la izquierda; el sombrero se queda fijo a la derecha mientras se baja por las dos. La copa del reclamo ocupa al menos 900 px de alto y su formulario mide hasta 560 px. Entre secciones hay mucho aire (unos 110 px) y el fondo alterna fibra y chonta. Hasta 800 px de ancho todo pasa a una columna, con el sombrero arriba; en el reclamo, cédula y factura siguen en fila.

**Portal.** Contenido de hasta 1280 px y más denso. Cada sección ocupa toda la página. En los dashboards, las cinco cifras van primero y las gráficas debajo, en dos columnas. Los dos paneles del detalle miden lo mismo. Hasta 1000 px se apilan y cada fila de la tabla pasa a ser un bloque con sus rótulos. Hasta 600 px, los botones de acción ocupan todo el ancho.

## Elevation & Depth

No hay sombras. La profundidad sale del cambio de fondo y de las líneas: 2 px de chonta para separar zonas, 1 px para filas. El diálogo se distingue con su borde y un velo chonta al 60 %.

## Shapes

Esquinas rectas (0) en botones, campos, paneles y diálogos. Los círculos completos se reservan para el sombrero, los anillos de estado y el anillo de espera.

Las pintas del tejido son rectángulos en filas o escalones. Se dibujan con SVG o CSS; no hay fotos.

### Named Rules
**La regla de la línea cortada.** En el portal, un borde de guiones significa «simulado» y nada más: una sugerencia sin IA o una pantalla que hace el papel de otro sistema. En la página pública, la única línea de guiones es la que encabeza «No cubre». Las pintas del sombrero son tejido, no bordes.

## Components

### Buttons
- **Shape:** recto, borde de 2 px, al menos 44 px de alto. El de enviar mide 56 px.
- **Primary:** fondo chonta y texto leche. Uno por tarea.
- **Secondary:** transparente con borde chonta.
- **Peligro:** fondo achiote y texto espuma. Aparece en el diálogo que confirma, no en el botón que lo abre.
- **Hover / Focus:** el secundario se llena de chonta y el principal pasa a cacao y el de peligro, a chonta, en 160 ms. El foco es un contorno chonta de 3 px; sobre fondo chonta, es fibra.
- **Disabled:** texto cacao, borde tenue y sin relleno.

### Chips
- **Urgencia alta:** fondo achiote con un triángulo. En un caso cerrado queda solo el contorno. Baja y Media van como texto normal.
- **Simulado:** fondo miel, borde de guiones y la palabra «Simulado». En Facturas, la misma combinación es una franja que explica que esa sección simula el sistema de facturación.

### Cards / Containers
- **Sugerencia y decisión:** dos paneles unidos dentro de un solo borde chonta de 2 px, sin separación. La sugerencia simulada lleva además una franja miel con guiones de lado a lado.

### Inputs / Fields
- **Style:** borde de 2 px, etiqueta siempre visible encima (al lado en los filtros). En la página pública, borde chonta y fondo leche. En el portal, borde cacao y fondo espuma.
- **Focus:** borde chonta y contorno de 3 px pegado al campo.
- **Error:** borde achiote más grueso y, debajo, un mensaje que dice cómo corregirlo.

### Navigation
- **Secciones del portal:** en el encabezado chonta. La actual toma el fondo leche de la página, como una pestaña abierta.
- **Enlaces:** color del texto, con subrayado canela de 2 px que toma el color del texto al pasar el puntero.
- **Lista:** toda la fila abre el reclamo y recibe el foco completo.

### Anillo de estado
Un anillo que se llena: vacío es Pendiente, a medias es Asignado, lleno es Atendido y tachado es Descartado. Siempre lleva el nombre al lado.

### Cifras por estado
Cinco bloques que no se confunden ni sin color: cada uno tiene su relleno, su anillo y su nombre.

| Estado | Relleno | Texto |
|---|---|---|
| Total | chonta | leche |
| Pendientes | espuma | chonta |
| Asignados | canela | espuma |
| Atendidos | cacao | espuma |
| Descartados | fibra con rayas diagonales | chonta |

### Mi progreso
- **Meta de hoy:** panel espuma con borde chonta de 2 px. La cifra grande es lo atendido; debajo, una barra con un tramo por caso de la meta, cacao si ya se atendió y espuma si falta. Una frase dice lo mismo con palabras.
- **Cifras:** cuatro bloques iguales de fondo fibra. No usan los rellenos de los estados porque no son una división del total.

### Gráficas
Barras rectas de hasta 22 px. Una sola serie va en cacao; lo que falta clasificar o evaluar, en un cacao apagado (`#b4946c`). Solo la de técnicos tiene varias series y usa los rellenos de sus estados, con leyenda y un corte de 2 px entre tramos. Al final de cada barra va su cantidad. Al pasar el puntero se lee el detalle, y al pulsar se abre la lista de esos reclamos. «Ver como tabla» da los mismos datos en texto, con enlaces, para el teclado y los lectores de pantalla.

### Factura
Una hoja: fondo espuma con un solo borde chonta, una línea por unidad y el total al pie, a la derecha.

### Cinta tejida
Banda de 40 px, de borde a borde (`cinta.svg`). Toma el color del texto. Abre las secciones chonta de la página pública y cierra el encabezado del portal.

### Sombrero
Doce vueltas en SVG de tres meses cada una, desde el centro. Se tejen las que dura la garantía del producto y las demás quedan como una huella al 7 %. Las usadas van enteras, la actual toma canela y las que quedan bajan al 30 %. El centro dice con texto cuánto queda. Desde 1100 px de ancho, los números 12, 24 y 36 ayudan a contar los meses.

Cada producto de la lista lleva además su tira: una marca por vuelta, con los mismos tres aspectos. Así se comparan sin elegirlos uno por uno, y en el teléfono se ven sin volver arriba.

Al abrir la página, las vueltas se tejen desde el centro. Al registrar el reclamo, la vista se aleja en 1100 ms con frenado suave. Si la persona prefiere menos movimiento, el cambio es inmediato. En el portal, la espera usa un anillo canela de puntos que gira; con menos movimiento, queda quieto.

## Do's and Don'ts

### Do:
- **Do** usar los colores por su nombre (`var(--chonta)`), desde `base.css`.
- **Do** acompañar cada color de estado con un texto o una forma.
- **Do** mantener la cuenta: cada vuelta son tres meses. Un plazo nuevo debe ser múltiplo de tres y no pasar de 36.
- **Do** usar la cinta para unir secciones, de borde a borde.
- **Do** respetar la preferencia de menos movimiento en cada animación nueva.

### Don't:
- **Don't** escribir texto en canela.
- **Don't** usar miel ni bordes de guiones en el portal para algo que no sea simulado.
- **Don't** mostrar en el panel de la persona un valor que puso la IA sin decirlo debajo («Sugerida por la IA»).
- **Don't** agregar sombras ni esquinas redondeadas.
- **Don't** usar Besley en tablas, campos o botones del portal.
