// El portal del equipo. Muestra lo que responde la API y no decide reglas: si algo no se permite, enseña su error.
//
// Cómo está organizado:
//   1. Estado      lo que la página recuerda
//   2. Vistas      qué se ve según la dirección, y actualizar lo que se ve
//   3. Dashboard   4. Lista   5. Detalle   6. Eventos
//
// Pedir datos y mostrar errores está en comun.js.

const CERRADOS = ["Atendido", "Descartado"];
const CADA = 2000; // Cada cuánto se consulta la lista, o un reclamo que espera su sugerencia.
const LIMITE = 2 * 60 * 1000; // Desde que se crea el reclamo. Después se ofrece "Ejecutar triage".

// 1. Estado

let abierto = null; // El reclamo del detalle, tal como lo respondió la API.
let lista = []; // Los reclamos de la última lista mostrada. También da el orden de Anterior y Siguiente.
let consulta = null; // Temporizador de la próxima consulta automática.
let turno = 0; // Número de la última actualización pedida. Las respuestas de turnos anteriores se ignoran.
let guardando = false;

const borradores = new Map(); // id del reclamo -> campos que la persona cambió y aún no guarda.
const triagesEnCurso = new Set(); // id de los reclamos con un triage pedido desde esta página.
const avisosTriage = new Map(); // id del reclamo -> lo que respondió su último triage, si hay algo que avisar.

// 2. Vistas. La dirección dice qué se ve: #/ o #/reclamo/12.

function leerDireccion() {
  const [, vista, id] = location.hash.split("/");
  if (vista === "reclamo" && id) return { vista: "detalle", id };
  return { vista: "lista" };
}

function cambiarVista() {
  $("dialogo").close(); // Preguntaba por el reclamo que se deja de ver. Cuenta como Cancelar.
  const { vista, id } = leerDireccion();
  const anterior = abierto;
  abierto = null;
  document.body.dataset.vista = vista;
  for (const nombre of ["lista", "detalle"]) $(`vista-${nombre}`).hidden = nombre !== vista;
  // Hasta que llegue el reclamo pedido, no se enseña nada del que estaba abierto.
  $("reclamo").hidden = $("anterior").hidden = $("siguiente").hidden = true;
  $("falla").hidden = true;
  avisarBorrador(Number(id));
  limpiarErrores($("formulario-decision"));

  document.title = vista === "detalle" ? `Reclamo ${id}` : "Portal de reclamos";
  scrollTo(0, 0);

  return actualizar().then(() => {
    // El foco sigue a la persona: al título del detalle o, al volver, al reclamo del que viene.
    if (vista === "detalle") $("vista-detalle").querySelector("h1").focus();
    if (vista === "lista" && anterior) $(`abrir-${anterior.id}`)?.focus();
  });
}

// Trae de nuevo lo que se está viendo. Se usa al cambiar de vista, al volver a la pestaña, después de
// cada cambio, siempre en la lista y, en el detalle, mientras se espera una sugerencia.
async function actualizar() {
  clearTimeout(consulta);
  const mio = ++turno;
  const { vista, id } = leerDireccion();
  const ruta = vista === "detalle" ? `/api/reclamos/${id}` : rutaDeLaLista();
  try {
    const [metricas, datos] = await Promise.all([pedir("GET", "/api/metricas"), pedir("GET", ruta)]);
    if (mio !== turno) return;
    mostrarDashboard(metricas);
    if (vista === "lista") mostrarLista(datos);
    if (vista === "detalle") mostrarDetalle(datos);
    $("falla").hidden = true;
  } catch (error) {
    if (mio !== turno) return;
    escribir($("falla-texto"), error.message);
    $("reintentar").hidden = error.codigo < 500; // Reintentar no arregla un reclamo que no existe.
    $("falla").hidden = false;
    $("tabla").hidden = $("lista-vacia").hidden = true; // La lista anterior puede no corresponder a los filtros.
    escribir($("cantidad"), "");
  }
  // Un reclamo nuevo puede no estar en la lista todavía, si hay un filtro de área: por eso se consulta siempre.
  if (vista === "lista" || esperaSugerencia(abierto)) consulta = setTimeout(actualizar, CADA);
}

function esperaSugerencia(reclamo) {
  return (
    reclamo !== null &&
    reclamo.triage_origen === null &&
    !CERRADOS.includes(reclamo.estado) &&
    Date.now() - new Date(reclamo.created_at) < LIMITE
  );
}

const estaEnEspera = (reclamo) => triagesEnCurso.has(reclamo.id) || esperaSugerencia(reclamo);

// 3. Dashboard

let grafica = null;
const CHONTA = "#2a1610"; // Los colores de base.css: el lienzo de la gráfica no lee las variables del CSS.

function mostrarDashboard({ total, por_estado, por_area }) {
  $("total").textContent = total;
  $("pendientes").textContent = por_estado.Pendiente;
  $("asignados").textContent = por_estado.Asignado;
  $("atendidos").textContent = por_estado.Atendido;
  $("descartados").textContent = por_estado.Descartado;

  const areas = Object.keys(por_area);
  const cantidades = Object.values(por_area);
  grafica ??= crearGrafica(areas);
  grafica.data.datasets[0].data = cantidades;
  grafica.update();
  $("grafica").setAttribute("aria-label", areas.map((area, i) => `${area}: ${cantidades[i]}`).join(", "));
}

// Escribe la cantidad al final de cada barra: se lee de lejos y sin pasar el ratón.
const cantidadEnLaBarra = {
  id: "cantidadEnLaBarra",
  afterDatasetsDraw(grafica) {
    const { ctx } = grafica;
    ctx.font = `700 16px ${Chart.defaults.font.family}`;
    ctx.fillStyle = CHONTA;
    ctx.textBaseline = "middle";
    grafica.getDatasetMeta(0).data.forEach((barra, i) => {
      ctx.fillText(grafica.data.datasets[0].data[i], barra.x + 8, barra.y);
    });
  },
};

function crearGrafica(areas) {
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  return new Chart($("grafica"), {
    type: "bar",
    data: {
      labels: areas,
      datasets: [
        {
          label: "Reclamos",
          data: [],
          backgroundColor: areas.map((area) => (area === "Sin clasificar" ? "#b4946c" : "#6d3f26")),
          barThickness: 18,
        },
      ],
    },
    options: {
      indexAxis: "y",
      animation: false,
      maintainAspectRatio: false,
      layout: { padding: { right: 36 } }, // Espacio para la cantidad de la barra más larga.
      plugins: { legend: { display: false } },
      scales: {
        x: { display: false, beginAtZero: true, suggestedMax: 1 },
        y: { grid: { display: false }, border: { display: false }, ticks: { color: CHONTA, font: { size: 16 } } },
      },
    },
    plugins: [cantidadEnLaBarra],
  });
}

// 4. Lista

function rutaDeLaLista() {
  const filtros = new URLSearchParams();
  if ($("filtro-estado").value) filtros.set("estado", $("filtro-estado").value);
  if ($("filtro-area").value) filtros.set("area", $("filtro-area").value);
  return `/api/reclamos?${filtros}`;
}

function mostrarLista(reclamos) {
  lista = reclamos;
  const hayFiltros = Boolean($("filtro-estado").value || $("filtro-area").value);

  // Las filas se reemplazan solo si algo cambió: si se rehacen mientras alguien pulsa una, el clic se pierde.
  const filas = $("filas").cloneNode();
  filas.append(...reclamos.map(crearFila));
  if (!filas.isEqualNode($("filas"))) {
    const conFoco = document.activeElement.id;
    $("filas").replaceWith(filas);
    if (conFoco.startsWith("abrir-")) $(conFoco)?.focus(); // El foco vuelve al mismo reclamo.
  }

  $("tabla").hidden = reclamos.length === 0;
  $("lista-vacia").hidden = reclamos.length > 0;
  $("lista-vacia").textContent = hayFiltros ? "Ningún reclamo cumple estos filtros." : "Todavía no hay reclamos.";
  $("quitar-filtros").hidden = !hayFiltros;
  mostrarMensaje($("cantidad"), reclamos.length === 1 ? "1 reclamo" : `${reclamos.length} reclamos`);
}

function crearFila(reclamo) {
  const fila = crearElemento("tr");
  const cerrado = CERRADOS.includes(reclamo.estado);
  fila.classList.toggle("cerrado", cerrado);
  fila.classList.toggle("urgente", reclamo.urgencia === "Alta" && !cerrado);

  const enlace = crearElemento("a", "", reclamo.producto);
  enlace.href = `#/reclamo/${reclamo.id}`;
  enlace.id = `abrir-${reclamo.id}`;
  const problema = crearElemento("p", "", reclamo.descripcion);

  const celdas = [
    ["numero", "", [String(reclamo.id)]],
    ["caso", "", [enlace, ` · ${reclamo.cedula}`, problema]],
    ["area", "Área", [reclamo.area ?? crearAusente("Sin clasificar")]],
    ["urgencia", "Urgencia", [crearUrgencia(reclamo.urgencia)]],
    ["estado", "Estado", [crearEstado(reclamo.estado)]],
    ["tecnico", "Técnico", [reclamo.asignado_a ?? crearAusente("Sin asignar")]],
    ["origen", "Origen del triage", [crearOrigen(reclamo)]],
  ];
  for (const [clase, rotulo, contenido] of celdas) {
    const celda = crearElemento("td", clase);
    if (rotulo) celda.dataset.rotulo = rotulo; // En el teléfono no hay encabezados: lo muestra el CSS.
    celda.append(...contenido); // append escribe las cadenas como texto, igual que textContent.
    fila.append(celda);
  }
  return fila;
}

// Un anillo que se llena: vacío, a medias, lleno o tachado. El estado se distingue sin depender del color.
const crearEstado = (estado) => crearElemento("span", `anillo ${estado.toLowerCase()}`, estado);

function crearUrgencia(urgencia) {
  // La urgencia alta se distingue por el símbolo y el fondo, además del color.
  if (urgencia === "Alta") return crearElemento("span", "marca alta", "Alta");
  return urgencia === null ? crearAusente("Sin clasificar") : crearElemento("span", "", urgencia);
}

const crearAusente = (texto) => crearElemento("span", "ausente", texto);

function crearOrigen(reclamo) {
  if (reclamo.triage_origen === "simulado") return crearElemento("span", "marca simulado", "Simulado");
  if (reclamo.triage_origen === "claude") return crearElemento("span", "", "Claude");
  return crearAusente(estaEnEspera(reclamo) ? "En espera" : "Sin triage");
}

// 5. Detalle

const FECHA_Y_HORA = new Intl.DateTimeFormat("es", {
  day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
});

function mostrarDetalle(reclamo) {
  abierto = reclamo;
  const cerrado = CERRADOS.includes(reclamo.estado);

  $("reclamo").classList.toggle("cerrado", cerrado);
  $("numero").textContent = `Reclamo ${reclamo.id}`;
  $("estado").replaceChildren(crearEstado(reclamo.estado));
  $("urgencia").replaceChildren(...(reclamo.urgencia === "Alta" ? [crearElemento("span", "marca alta", "Urgencia alta")] : []));
  $("descripcion").textContent = reclamo.descripcion;
  $("cedula").textContent = reclamo.cedula;
  $("factura").textContent = reclamo.factura;
  $("producto").textContent = reclamo.producto;
  $("fecha-compra").textContent = FECHA.format(leerFecha(reclamo.fecha_compra));
  $("creado").textContent = FECHA_Y_HORA.format(new Date(reclamo.created_at));
  $("actualizado").textContent = FECHA_Y_HORA.format(new Date(reclamo.updated_at));

  const posicion = lista.findIndex((otro) => otro.id === reclamo.id);
  enlazar($("anterior"), lista[posicion - 1]);
  enlazar($("siguiente"), posicion === -1 ? undefined : lista[posicion + 1]);

  mostrarSugerencia(reclamo, cerrado);
  $("formulario-decision").hidden = cerrado;
  $("decision-cerrada").hidden = !cerrado;
  if (cerrado) mostrarDecisionCerrada(reclamo);
  else mostrarFormulario(reclamo);
  $("reclamo").hidden = false;
}

function enlazar(enlace, reclamo) {
  enlace.hidden = !reclamo;
  if (reclamo) enlace.href = `#/reclamo/${reclamo.id}`;
}

// Lo que propuso la IA. Solo se lee.
function mostrarSugerencia(reclamo, cerrado) {
  const { triage_origen: origen } = reclamo;
  const enCurso = triagesEnCurso.has(reclamo.id);
  const esperando = estaEnEspera(reclamo);

  $("sugerencia").classList.toggle("es-simulada", origen === "simulado");
  $("titulo-sugerencia").textContent = origen === "simulado" ? "Sugerencia simulada" : "Sugerencia de la IA";
  $("origen").replaceChildren(crearOrigen(reclamo));
  $("origen-nota").textContent = origen === "simulado" ? ". Reglas fijas por palabras clave, sin IA." : "";

  let espera = "";
  if (esperando) espera = "Preparando la sugerencia. Puede tardar hasta 2 minutos.";
  else if (!origen && cerrado) espera = "El reclamo se cerró sin triage.";
  else if (!origen && !reclamo.recomendacion_ia) espera = "La sugerencia no llegó. El reclamo está guardado y se puede decidir sin ella.";
  escribir($("espera"), espera);
  $("espera").classList.toggle("activa", esperando);
  escribir($("aviso"), avisosTriage.get(reclamo.id) ?? "");

  // Sin triage puede haber texto: el que se propuso por MCP.
  $("recomendacion-ia").textContent = reclamo.recomendacion_ia ?? "";
  $("datos-triage").hidden = !origen;
  if (origen) {
    $("cobertura").textContent = reclamo.aplica_garantia ? "La garantía cubre el producto" : "La garantía no cubre el producto";
    $("politica").textContent = reclamo.politica_citada;
    // La API no guarda qué sugirió la IA si una persona puso otro valor.
    $("area-ia").textContent = reclamo.area_manual ? "La indicó una persona" : reclamo.area;
    $("urgencia-ia").textContent = reclamo.urgencia_manual ? "La indicó una persona" : reclamo.urgencia;
  }
  $("ejecutar-triage").hidden = cerrado || (esperando && !enCurso);
  $("ejecutar-triage").disabled = enCurso;
}

// Lo que decide la persona. Cada campo muestra lo que escribió o, si no lo tocó, lo guardado:
// así la sugerencia puede llegar mientras escribe sin borrarle nada.
function mostrarFormulario(reclamo) {
  const borrador = borradores.get(reclamo.id) ?? {};
  const campos = $("formulario-decision").elements;
  for (const nombre of ["recomendacion_final", "area", "urgencia", "asignado_a"]) {
    const valor = borrador[nombre] ?? reclamo[nombre] ?? "";
    if (campos[nombre].value !== valor) campos[nombre].value = valor;
  }
  // "Sin clasificar" solo se ofrece mientras sea verdad: la API no permite vaciar un valor.
  campos.area.options[0].disabled = campos.area.options[0].hidden = reclamo.area !== null;
  campos.urgencia.options[0].disabled = campos.urgencia.options[0].hidden = reclamo.urgencia !== null;
  $("nota-area").textContent = "area" in borrador ? "" : quienLoPuso(reclamo, "area");
  $("nota-urgencia").textContent = "urgencia" in borrador ? "" : quienLoPuso(reclamo, "urgencia");

  $("usar-sugerencia").hidden = !reclamo.recomendacion_ia;
  $("avanzar").textContent = reclamo.estado === "Pendiente" ? "Asignar" : "Atender";
  $("avanzar").disabled = $("descartar").disabled = guardando;
  $("guardar").disabled = guardando || Object.keys(borrador).length === 0;
}

function quienLoPuso(reclamo, campo) {
  if (reclamo[campo] === null) return "";
  if (reclamo[`${campo}_manual`]) return "Indicada por una persona";
  return reclamo.triage_origen === "simulado" ? "Del triage simulado" : "Sugerida por la IA";
}

function mostrarDecisionCerrada(reclamo) {
  // Si lo cerraron en otra parte mientras se escribía aquí, el texto sigue a la vista para poder copiarlo.
  const { recomendacion_final: sinGuardar } = borradores.get(reclamo.id) ?? {};
  if (!sinGuardar) borradores.delete(reclamo.id);
  $("sin-guardar").hidden = !sinGuardar;
  $("texto-sin-guardar").textContent = sinGuardar ?? "";

  $("cierre").textContent = `Reclamo ${reclamo.estado.toLowerCase()}. Ya no admite cambios.`;
  $("final-cerrada").textContent = reclamo.recomendacion_final ?? "Sin recomendación final.";
  for (const campo of ["area", "urgencia"]) {
    const quien = quienLoPuso(reclamo, campo);
    $(`${campo}-cerrada`).textContent = (reclamo[campo] ?? "Sin clasificar") + (quien && `. ${quien}`);
  }
  $("tecnico-cerrada").textContent = reclamo.asignado_a ?? "Sin asignar";
}

// Anota lo que la persona cambió. Si vuelve al valor guardado, deja de ser un cambio.
function anotarCambio({ target: campo }) {
  const borrador = borradores.get(abierto.id) ?? {};
  if (campo.value === (abierto[campo.name] ?? "")) delete borrador[campo.name];
  else borrador[campo.name] = campo.value;
  if (Object.keys(borrador).length) borradores.set(abierto.id, borrador);
  else borradores.delete(abierto.id);
  avisarBorrador(abierto.id);
  mostrarFormulario(abierto);
}

function avisarBorrador(id) {
  mostrarMensaje($("mensaje-decision"), borradores.has(id) ? "Hay cambios sin guardar." : "");
}

async function usarSugerencia() {
  const campo = $("recomendacion-final");
  if (campo.value.trim() && campo.value !== abierto.recomendacion_ia) {
    const seguir = await confirmar("¿Reemplazar el texto?", "La sugerencia reemplazará la recomendación que ya está escrita.", "Reemplazar");
    if (!seguir) return;
  }
  campo.value = abierto.recomendacion_ia;
  anotarCambio({ target: campo });
  campo.focus();
}

// Envía solo los campos que la persona cambió, porque enviar el área o la urgencia las marca como
// manuales (RN-07). `estado` se añade al asignar y al atender.
async function guardarDecision(estado) {
  const { id } = abierto;
  const enviado = { ...borradores.get(id) };
  if (estado === "Atendido") {
    // También va la recomendación que se ve, aunque no la haya cambiado: otra ventana pudo guardar otra,
    // y el reclamo se cierra con lo que leyó quien decide.
    enviado.recomendacion_final = $("recomendacion-final").value;
    const cita = enviado.recomendacion_final.trim(); // Si está vacía, la API rechaza el cierre y explica por qué.
    const cierre = `Ya no se podrá cambiar ni reabrir.${cita && " Se cerrará con esta recomendación:"}`;
    const seguir = await confirmar(`¿Atender el reclamo ${id}?`, cierre, "Atender reclamo", { cita });
    if (!seguir) return;
  }
  await cambiar(id, () => pedir("PATCH", `/api/reclamos/${id}`, estado ? { ...enviado, estado } : enviado), enviado);
}

async function descartar() {
  const { id } = abierto;
  const sinGuardar = borradores.has(id) ? " Los cambios sin guardar se perderán." : "";
  const seguir = await confirmar(
    `¿Descartar el reclamo ${id}?`,
    `Sus datos se conservan, pero ya no se podrá cambiar ni reabrir.${sinGuardar}`,
    "Descartar reclamo",
    { peligro: true },
  );
  // Al descartar, los cambios sin guardar se dan por resueltos: la persona aceptó perderlos.
  if (seguir) await cambiar(id, () => pedir("DELETE", `/api/reclamos/${id}`), { ...borradores.get(id) });
}

// Hace un cambio en el reclamo `id` y actualiza la página con el resultado. `enviado` son los cambios
// de la persona que dejan de estar pendientes si sale bien.
async function cambiar(id, peticion, enviado) {
  const estadoAnterior = abierto.estado;
  const usado = document.activeElement;
  guardando = true;
  limpiarErrores($("formulario-decision"));
  mostrarMensaje($("mensaje-decision"), "Guardando…");
  mostrarFormulario(abierto);
  let reclamo, error;
  try {
    reclamo = await peticion();
    const borrador = borradores.get(id) ?? {};
    for (const campo in enviado) {
      if (borrador[campo] === enviado[campo]) delete borrador[campo]; // Lo escrito mientras se guardaba se conserva.
    }
    if (Object.keys(borrador).length === 0) borradores.delete(id);
  } catch (e) {
    error = e;
  }
  guardando = false;
  // Se muestra ya, sin esperar a `actualizar`: si falla la conexión, los botones quedan listos para reintentar.
  if (reclamo && abierto?.id === id) mostrarDetalle(reclamo);
  else if (abierto) mostrarFormulario(abierto);
  // Con un error también se actualiza: un 409 puede venir de un cambio hecho en otra parte.
  await actualizar();
  if (abierto?.id !== id) return; // La persona ya está viendo otra cosa.
  if (error) {
    mostrarErrores($("formulario-decision"), $("mensaje-decision"), error);
  } else {
    const cambioDeEstado = reclamo.estado !== estadoAnterior;
    mostrarMensaje(
      $("mensaje-decision"),
      CERRADOS.includes(reclamo.estado) ? "" : cambioDeEstado ? `Asignado a ${reclamo.asignado_a}.` : "Cambios guardados.",
    );
  }
  devolverFoco(usado);
}

// Un botón pierde el foco al deshabilitarse. Al terminar, el foco vuelve a él o al control útil más cercano,
// salvo que la persona ya esté en otro campo. La página no se desplaza: puede estar leyendo otra parte.
function devolverFoco(usado) {
  if (![document.body, usado].includes(document.activeElement)) return;
  let destino = usado.disabled ? $("avanzar") : usado;
  if (CERRADOS.includes(abierto.estado)) destino = $("vista-detalle").querySelector("h1"); // Los botones ya no están.
  destino.focus({ preventScroll: true });
}

async function ejecutarTriage() {
  const { id } = abierto;
  const usado = document.activeElement;
  triagesEnCurso.add(id);
  avisosTriage.delete(id);
  mostrarDetalle(abierto);
  try {
    const { aviso } = await pedir("POST", `/api/reclamos/${id}/triage`);
    if (aviso) avisosTriage.set(id, aviso);
  } catch (error) {
    avisosTriage.set(id, error.message);
  }
  triagesEnCurso.delete(id);
  await actualizar();
  if (abierto?.id === id) devolverFoco(usado);
}

function confirmar(titulo, texto, aceptar, { cita = "", peligro = false } = {}) {
  const dialogo = $("dialogo");
  $("dialogo-titulo").textContent = titulo;
  $("dialogo-texto").textContent = texto;
  $("dialogo-cita").textContent = cita;
  $("dialogo-aceptar").textContent = aceptar;
  $("dialogo-aceptar").className = peligro ? "boton peligro" : "boton principal";
  dialogo.returnValue = "no"; // También es la respuesta si se cierra con Escape.
  dialogo.showModal();
  return new Promise((responder) => {
    dialogo.addEventListener("close", () => responder(dialogo.returnValue === "si"), { once: true });
  });
}

// 6. Eventos

addEventListener("hashchange", cambiarVista);
addEventListener("focus", actualizar); // Al volver a la pestaña: pudo haber cambios hechos en otra parte.
addEventListener("beforeunload", (evento) => {
  if (borradores.size) evento.preventDefault(); // El navegador pregunta antes de perder lo escrito.
});

$("reintentar").addEventListener("click", actualizar);
$("filtro-estado").addEventListener("change", actualizar);
$("filtro-area").addEventListener("change", actualizar);
$("quitar-filtros").addEventListener("click", () => {
  $("filtro-estado").value = $("filtro-area").value = "";
  $("filtro-estado").focus();
  actualizar();
});

$("ejecutar-triage").addEventListener("click", ejecutarTriage);
$("usar-sugerencia").addEventListener("click", usarSugerencia);
$("formulario-decision").addEventListener("input", anotarCambio);
$("formulario-decision").addEventListener("submit", (evento) => {
  evento.preventDefault();
  guardarDecision();
});
$("avanzar").addEventListener("click", () => guardarDecision(abierto.estado === "Pendiente" ? "Asignado" : "Atendido"));
$("descartar").addEventListener("click", descartar);

cambiarVista();
document.fonts.ready.then(() => grafica?.update()); // La gráfica pudo dibujarse antes de que cargara la letra.
