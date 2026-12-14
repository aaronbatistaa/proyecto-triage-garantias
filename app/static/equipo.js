// El portal del equipo. Muestra lo que responde la API y no decide reglas: si algo no se permite, enseña su error.
//
// Cómo está organizado:
//   1. Estado    lo que la página recuerda
//   2. Vistas    qué se ve según la dirección, y actualizar lo que se ve
//   3. Lista     4. Detalle    5. Eventos
//
// Pedir datos y mostrar errores está en comun.js. Las otras secciones, en progreso.js, dashboards.js y facturas.js.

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

// 2. Vistas. La dirección dice qué se ve y con qué filtros:
//      #/?estado=Pendiente&area=Hardware    #/reclamo/12    #/dashboards?dias=7
//      #/facturas    #/facturas/nueva       #/factura/FN-10482

const VISTAS = ["lista", "detalle", "progreso", "dashboards", "facturas", "factura", "nueva"];
const SECCION = { detalle: "reclamos", lista: "reclamos", progreso: "progreso", dashboards: "dashboards" }; // Las demás son de facturas.
let filtrosDeLaLista = ""; // Los de la última lista vista, para volver a ella.

function leerDireccion() {
  const [ruta, filtros = ""] = location.hash.split("?");
  const [, seccion, id] = ruta.split("/");
  if (seccion === "reclamo" && id) return { vista: "detalle", id };
  if (seccion === "factura" && id) return { vista: "factura", id };
  if (seccion === "facturas") return { vista: id === "nueva" ? "nueva" : "facturas" };
  if (seccion === "progreso") return { vista: "progreso" };
  if (seccion === "dashboards") return { vista: "dashboards", filtros };
  return { vista: "lista", filtros };
}

// Qué pide cada vista a la API y qué hace con la respuesta.
const CONTENIDO = {
  lista: ({ filtros }) => [`/api/reclamos?${filtros}`, mostrarLista],
  detalle: ({ id }) => [`/api/reclamos/${id}`, mostrarDetalle],
  progreso: () => ["/api/progreso", mostrarProgreso],
  dashboards: ({ filtros }) => [`/api/metricas?${filtros}`, mostrarDashboards],
  facturas: () => ["/api/facturas", mostrarFacturas],
  factura: ({ id }) => ["/api/facturas", (facturas) => mostrarFactura(facturas, id)],
  nueva: () => ["/api/facturas", prepararFormulario],
};
const TITULO = { lista: "Reclamos", progreso: "Mi progreso", dashboards: "Dashboards", facturas: "Facturas", nueva: "Ingresar factura" };

function marcarActual(enlace, actual) {
  if (actual) enlace.setAttribute("aria-current", "page");
  else enlace.removeAttribute("aria-current");
}

function cambiarVista() {
  $("dialogo").close(); // Preguntaba por el reclamo que se deja de ver. Cuenta como Cancelar.
  const { vista, id, filtros } = leerDireccion();
  const anterior = abierto;
  const cambia = $(`vista-${vista}`).hidden;
  abierto = null;
  for (const nombre of VISTAS) $(`vista-${nombre}`).hidden = nombre !== vista;
  for (const enlace of document.querySelectorAll("[data-seccion]")) {
    marcarActual(enlace, enlace.dataset.seccion === (SECCION[vista] ?? "facturas"));
  }
  // Hasta que llegue lo pedido, no se enseña nada del reclamo o la factura que estaba abierta.
  $("reclamo").hidden = $("anterior").hidden = $("siguiente").hidden = $("factura-abierta").hidden = true;
  $("falla").hidden = true;
  avisarBorrador(Number(id));
  limpiarErrores($("formulario-decision"));
  if (vista === "lista") {
    filtrosDeLaLista = filtros;
    ponerFiltros(new URLSearchParams(filtros));
  }
  $("volver").href = `#/?${filtrosDeLaLista}`;

  document.title = `${TITULO[vista] ?? (vista === "detalle" ? `Reclamo ${id}` : `Factura ${id}`)} · Portal del equipo`;
  if (cambia || vista === "detalle" || vista === "factura") scrollTo(0, 0);

  return actualizar().then(() => {
    // El foco sigue a la persona: al título de la vista o, al volver, al reclamo del que viene.
    const origen = vista === "lista" && anterior && $(`abrir-${anterior.id}`);
    if (origen) origen.focus();
    else if (cambia || vista === "detalle" || vista === "factura") $(`vista-${vista}`).querySelector("h1")?.focus();
  });
}

// Trae de nuevo lo que se está viendo. Se usa al cambiar de vista, al volver a la pestaña, después de
// cada cambio, siempre en la lista y en los dashboards y, en el detalle, mientras se espera una sugerencia.
async function actualizar() {
  clearTimeout(consulta);
  const mio = ++turno;
  const direccion = leerDireccion();
  const { vista } = direccion;
  const [ruta, mostrar] = CONTENIDO[vista](direccion);
  try {
    const datos = await pedir("GET", ruta);
    if (mio !== turno) return;
    $("falla").hidden = true;
    mostrar(datos);
  } catch (error) {
    if (mio !== turno) return;
    escribir($("falla-texto"), error.message);
    const sinSesion = error.codigo === 401;
    $("reintentar").hidden = error.codigo < 500 && !sinSesion; // Reintentar no arregla un reclamo que no existe.
    $("reintentar").textContent = sinSesion ? "Iniciar sesión" : "Reintentar";
    if (error.codigo < 500) $("reclamo").hidden = true; // Terminó la sesión, o el reclamo pasó a otro técnico.
    $("falla").hidden = false;
    $("tabla").hidden = $("lista-vacia").hidden = true; // La lista anterior puede no corresponder a los filtros.
    escribir($("cantidad"), "");
  }
  // Un reclamo nuevo puede no estar en la lista todavía, si hay un filtro de área: por eso se consulta siempre.
  if (["lista", "progreso", "dashboards"].includes(vista) || esperaSugerencia(abierto)) consulta = setTimeout(actualizar, CADA);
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

// 3. Lista

// Los filtros viven en la dirección: así una gráfica puede enlazar a su lista, y se puede guardar o compartir.
const SELECTORES = ["estado", "area", "urgencia", "tipo"];

function ponerFiltros(filtros) {
  for (const nombre of SELECTORES) $(`filtro-${nombre}`).value = filtros.get(nombre) ?? "";
  // Estos solo llegan desde los dashboards, así que se dicen con palabras.
  const otros = [];
  if (filtros.get("tecnico")) otros.push(`Técnico: ${filtros.get("tecnico")}`);
  const dia = filtros.get("fecha") && leerFecha(filtros.get("fecha"));
  if (dia && !isNaN(dia)) otros.push(`Registrados el ${FECHA.format(dia)}`); // Si no es una fecha, lo dice la API.
  if (filtros.get("dias")) otros.push(`Últimos ${filtros.get("dias")} días`);
  if (filtros.get("cobertura")) otros.push(`Garantía: ${filtros.get("cobertura").toLowerCase()}`);
  $("otros-filtros").textContent = otros.map((texto) => `${texto} · `).join("");
  $("quitar-filtros").hidden = filtros.size === 0;
}

function filtrar() {
  const filtros = new URLSearchParams(filtrosDeLaLista);
  for (const nombre of SELECTORES) {
    if ($(`filtro-${nombre}`).value) filtros.set(nombre, $(`filtro-${nombre}`).value);
    else filtros.delete(nombre);
  }
  location.hash = `#/?${filtros}`; // El cambio de dirección actualiza la lista.
}

function mostrarLista(reclamos) {
  lista = reclamos;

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
  $("lista-vacia").textContent = filtrosDeLaLista ? "Ningún reclamo cumple estos filtros." : yo.rol === "tecnico" ? "No tienes casos asignados." : "Todavía no hay reclamos.";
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

// 4. Detalle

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
  if (yo.rol === "supervisor") $("factura").href = `#/factura/${reclamo.factura}`; // Un técnico no ve las facturas.
  $("producto").textContent = `${reclamo.producto} · ${reclamo.tipo}`;
  $("unidad-reclamada").textContent = `${reclamo.codigo} · ${reclamo.serie}`;
  $("fecha-compra").textContent = FECHA.format(leerFecha(reclamo.fecha_compra));
  $("creado").textContent = FECHA_Y_HORA.format(new Date(reclamo.created_at));
  $("actualizado").textContent = FECHA_Y_HORA.format(new Date(reclamo.updated_at));

  $("area-caso").textContent = reclamo.area ?? "Sin clasificar";
  $("urgencia-caso").textContent = reclamo.urgencia ?? "Sin clasificar";
  $("fila-decidido").hidden = !reclamo.decidido_por;
  $("decidido").textContent = reclamo.decidido_por ?? "";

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

// El técnico se guarda con su nombre y, si se eligió de la lista, también con su id.
const guardado = (reclamo, campo) => (campo === "asignado_a" && yo.tecnicos ? reclamo.tecnico_id : reclamo[campo]) ?? "";

// Lo que decide la persona. Cada campo muestra lo que escribió o, si no lo tocó, lo guardado:
// así la sugerencia puede llegar mientras escribe sin borrarle nada.
function mostrarFormulario(reclamo) {
  const borrador = borradores.get(reclamo.id) ?? {};
  const campos = $("formulario-decision").elements;
  // Los reclamos de ejemplo tienen técnicos sin usuario: se ve su nombre, pero no se puede volver a elegir.
  if (yo.tecnicos) campos.asignado_a.options[0].textContent = reclamo.asignado_a && !reclamo.tecnico_id ? reclamo.asignado_a : "Elige un técnico";
  // Quien lo tiene asignado puede haber dejado el equipo: sigue en su reclamo, aunque ya no esté en la lista.
  const id = yo.tecnicos && reclamo.tecnico_id;
  if (id && ![...campos.asignado_a.options].some((opcion) => opcion.value === id)) campos.asignado_a.append(new Option(reclamo.asignado_a, id));
  for (const nombre of ["recomendacion_final", "area", "urgencia", "asignado_a"]) {
    const valor = borrador[nombre] ?? guardado(reclamo, nombre);
    if (campos[nombre].value !== valor) campos[nombre].value = valor;
  }
  // "Sin clasificar" solo se ofrece mientras sea verdad: la API no permite vaciar un valor.
  campos.area.options[0].disabled = campos.area.options[0].hidden = reclamo.area !== null;
  campos.urgencia.options[0].disabled = campos.urgencia.options[0].hidden = reclamo.urgencia !== null;
  $("nota-area").textContent = "area" in borrador ? "" : quienLoPuso(reclamo, "area");
  $("nota-urgencia").textContent = "urgencia" in borrador ? "" : quienLoPuso(reclamo, "urgencia");

  $("usar-sugerencia").hidden = !reclamo.recomendacion_ia;
  $("avanzar").textContent = reclamo.estado === "Pendiente" ? "Asignar" : yo.rol === "tecnico" ? "Marcar como atendido" : "Atender";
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
  if (campo.value === guardado(abierto, campo.name)) delete borrador[campo.name];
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
    if (!cita && yo.rol === "tecnico") {
      mostrarMensaje($("mensaje-decision"), "Escribe qué hiciste antes de cerrar el caso.", true);
      return $("recomendacion-final").focus();
    }
    const texto = yo.rol === "tecnico" ? "solución" : "recomendación";
    const cierre = `Ya no se podrá cambiar ni reabrir.${cita && ` Se cerrará con esta ${texto}:`}`;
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

// 5. Eventos

addEventListener("beforeunload", (evento) => {
  if (borradores.size) evento.preventDefault(); // El navegador pregunta antes de perder lo escrito.
});

$("reintentar").addEventListener("click", () => ($("reintentar").textContent === "Reintentar" ? actualizar() : location.reload()));
for (const nombre of SELECTORES) $(`filtro-${nombre}`).addEventListener("change", filtrar);
$("quitar-filtros").addEventListener("click", () => {
  location.hash = "#/";
  $("filtro-estado").focus();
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

// Los tipos de producto salen de la API. La primera vista los espera, porque la dirección puede traer uno.
async function empezar() {
  if (!(await entrar())) return;
  const plazos = await pedir("GET", "/api/plazos").catch(() => ({}));
  for (const tipo of Object.keys(plazos)) {
    $("filtro-tipo").append(new Option(tipo));
    $("unidad").content.querySelector("[data-campo=tipo]").append(new Option(tipo));
  }
  addEventListener("hashchange", cambiarVista);
  addEventListener("focus", actualizar); // Al volver a la pestaña: pudo haber cambios hechos en otra parte.
  cambiarVista();
}

empezar();
