// La página pública: el cliente consulta su plazo y registra su reclamo. Los plazos los calcula la API;
// aquí solo se muestran, con palabras y en el sombrero.

const MESES_POR_VUELTA = 3;

// El sombrero

// El reclamo usa otro sombrero igual. Se copia aquí para no repetir el dibujo en el HTML.
const sombrero = $("sombrero");
const sombreroDelReclamo = sombrero.cloneNode(true);
sombreroDelReclamo.removeAttribute("id");
$("reclamo").prepend(sombreroDelReclamo);

// Teje una vuelta por cada 3 meses de garantía. Con `mes`, distingue las usadas, la actual y las que quedan.
function tejer(dibujo, { meses, mes = null, vigente = true }, centro) {
  const vueltas = meses / MESES_POR_VUELTA;
  const actual = mes !== null && vigente ? Math.ceil(mes / MESES_POR_VUELTA) : null;
  dibujo.querySelectorAll(".vuelta").forEach((vuelta, i) => {
    vuelta.classList.toggle("sin-tejer", i + 1 > vueltas);
    vuelta.classList.toggle("actual", i + 1 === actual);
    vuelta.classList.toggle("futura", actual !== null && i + 1 > actual && i + 1 <= vueltas);
  });
  // La regla marca 12, 24 y 36 meses.
  dibujo.querySelectorAll(".regla g").forEach((marca, i) => marca.classList.toggle("sin-tejer", (i + 1) * 12 > meses));
  dibujo.querySelectorAll(".centro text").forEach((linea, i) => (linea.textContent = centro[i]));
}

tejer(sombrero, { meses: 36 }, ["hasta", 36, "meses"]);

const contar = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;

// { meses: 14, dias: 25 } es "1 año, 2 meses y 25 días".
function enPalabras({ meses, dias }) {
  const partes = [];
  if (meses >= 12) partes.push(contar(Math.floor(meses / 12), "año", "años"));
  if (meses % 12) partes.push(contar(meses % 12, "mes", "meses"));
  if (dias) partes.push(contar(dias, "día", "días"));
  return partes.length > 1 ? `${partes.slice(0, -1).join(", ")} y ${partes.at(-1)}` : partes[0];
}

function loQueQueda({ vigente, quedan, dias_restantes: dias }) {
  if (!vigente) return "La garantía terminó";
  return dias === 0 ? "Hoy es el último día" : `${quedan.meses + quedan.dias === 1 ? "Queda" : "Quedan"} ${enPalabras(quedan)}`;
}

function hasta({ vigente, ultimo_dia, meses }) {
  const dia = FECHA.format(leerFecha(ultimo_dia));
  return `Garantía de ${meses} meses. ${vigente ? `Cubierto hasta el ${dia}, con ese día incluido` : `Terminó el ${dia}`}.`;
}

// Las tres líneas del centro del sombrero.
function centroDe({ vigente, quedan, dias_restantes: dias }) {
  if (!vigente) return ["quedan", 0, "meses"];
  if (dias === 0) return ["", "hoy", "último día"];
  if (quedan.meses) return quedan.meses === 1 ? ["queda", 1, "mes"] : ["quedan", quedan.meses, "meses"];
  return quedan.dias === 1 ? ["queda", 1, "día"] : ["quedan", quedan.dias, "días"];
}

// Consultar el plazo

function crearTira({ meses, mes, vigente }) {
  const tira = crearElemento("span", "tira");
  tira.setAttribute("aria-hidden", "true"); // Repite lo que ya dice el texto.
  const actual = vigente ? Math.ceil(mes / MESES_POR_VUELTA) : Infinity;
  for (let vuelta = 1; vuelta <= meses / MESES_POR_VUELTA; vuelta++) {
    tira.append(crearElemento("i", vuelta === actual ? "actual" : vuelta > actual ? "futura" : ""));
  }
  return tira;
}

// Pone en el sombrero lo que se pulsó. Solo un botón queda marcado a la vez.
function elegir(boton, garantia, centro) {
  for (const otro of document.querySelectorAll(".escena [aria-pressed=true]")) otro.setAttribute("aria-pressed", "false");
  boton.setAttribute("aria-pressed", "true");
  tejer(sombrero, garantia, centro);
}

function crearProducto({ producto, tipo, garantia }, compra) {
  const boton = crearElemento("button", garantia.vigente ? "" : "terminada");
  boton.type = "button";
  boton.setAttribute("aria-pressed", "false");
  boton.append(
    crearElemento("span", "nombre", `${producto} · ${tipo}`),
    crearElemento("strong", "", loQueQueda(garantia)),
    crearTira(garantia),
    crearElemento("span", "", hasta(garantia)),
  );
  boton.addEventListener("click", () => elegir(boton, garantia, centroDe(garantia)));

  const reclamar = crearElemento("a", "", "Reclamar este producto");
  reclamar.href = "#reclamo";
  reclamar.addEventListener("click", (evento) => {
    evento.preventDefault(); // El navegador, al ir a la sección, quitaría el foco que pone rellenar().
    $("reclamo").scrollIntoView();
    rellenar({ ...compra, serie: "" });
  });
  const fila = crearElemento("li");
  fila.append(boton, reclamar);
  return fila;
}

$("formulario-plazo").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = evento.target;
  const compra = Object.fromEntries(new FormData(formulario));
  const enviar = formulario.querySelector("button");
  limpiarErrores(formulario);
  mostrarMensaje($("mensaje-plazo"), "Buscando tu factura…");
  enviar.disabled = true;
  try {
    const { factura, fecha_compra, productos } = await pedir("POST", "/api/garantia", compra);
    mostrarMensaje($("mensaje-plazo"), "");
    $("titulo-resultado").textContent = `Factura ${factura}, del ${FECHA.format(leerFecha(fecha_compra))}`;
    $("productos").replaceChildren(...productos.map((producto) => crearProducto(producto, compra)));
    $("resultado").hidden = false;
    $("productos").querySelector("button").click();
    $("titulo-resultado").focus({ preventScroll: true });
    $("resultado").scrollIntoView({ block: "nearest" });
  } catch (error) {
    $("resultado").hidden = true;
    mostrarErrores(formulario, $("mensaje-plazo"), error);
  }
  enviar.disabled = false;
});

// Los plazos salen de la API, que es la única que los conoce. Se agrupan los tipos que duran lo mismo.
const tipos = pedir("GET", "/api/plazos").then((plazos) => {
  const grupos = Map.groupBy(Object.keys(plazos), (tipo) => plazos[tipo]);
  for (const [meses, tipos] of grupos) {
    const boton = crearElemento("button");
    boton.type = "button";
    boton.setAttribute("aria-pressed", "false");
    boton.append(crearElemento("strong", "", `${meses} meses`), crearElemento("span", "", tipos.join(", ")));
    boton.addEventListener("click", () => elegir(boton, { meses }, ["", meses, "meses"]));
    const fila = crearElemento("li");
    fila.append(boton);
    $("tipos").append(fila);
  }
}, () => ($("tipos").textContent = SIN_CONEXION));

// Registrar el reclamo

function rellenar(datos) {
  if (!$("vista-registrado").hidden) cambiarVista(false);
  for (const [campo, valor] of Object.entries(datos)) $(campo).value = valor;
  const vacio = ["cedula", "factura", "serie", "descripcion"].find((campo) => !$(campo).value);
  $(vacio ?? "descripcion").focus({ preventScroll: true });
}

function mostrarRegistrado({ id, producto, fecha_compra, garantia }) {
  $("numero").textContent = id;
  $("compra").textContent = `${producto}. Compra del ${FECHA.format(leerFecha(fecha_compra))}.`;
  $("plazo-registrado").textContent = garantia.vigente
    ? `${loQueQueda(garantia)}. ${hasta(garantia)}`
    : `${hasta(garantia)} El reclamo queda registrado igual.`;
  tejer(sombreroDelReclamo, garantia, centroDe(garantia));
  cambiarVista(true);
  $("vista-registrado").querySelector("h2").focus({ preventScroll: true });
}

function cambiarVista(registrado) {
  $("reclamo").classList.toggle("lejos", registrado);
  $("vista-registrado").hidden = !registrado;
  $("vista-formulario").hidden = registrado;
  if (!registrado) tejer(sombreroDelReclamo, { meses: 36 }, ["", "", ""]);
  $("reclamo").scrollIntoView();
}

$("formulario").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = evento.target;
  limpiarErrores(formulario);
  mostrarMensaje($("mensaje"), "Buscando tu compra…");
  $("enviar").disabled = true;
  try {
    const reclamo = await pedir("POST", "/api/reclamos", Object.fromEntries(new FormData(formulario)));
    formulario.reset();
    mostrarMensaje($("mensaje"), "");
    mostrarRegistrado(reclamo);
  } catch (error) {
    mostrarErrores(formulario, $("mensaje"), error); // Lo escrito sigue en el formulario.
  }
  $("enviar").disabled = false;
});

$("otro").addEventListener("click", () => {
  cambiarVista(false);
  $("cedula").focus({ preventScroll: true });
});

// Una factura puede abrir esta página con sus datos ya escritos, en #reclamo?cedula=…&factura=…&serie=…
// Lo que va después de # no llega al servidor, y se quita de la dirección al leerlo.
const [seccion, datos] = location.hash.split("?");
if (seccion === "#reclamo" && datos) {
  history.replaceState(null, "", location.pathname);
  const campos = new URLSearchParams(datos);
  // Espera la lista de plazos, que está más arriba y al llenarse mueve la página, y que el navegador termine
  // de cargar, porque al ir a la sección de la dirección quita el foco.
  const cargada = new Promise((listo) => addEventListener("load", () => setTimeout(listo, 100)));
  Promise.all([tipos, cargada]).then(() => {
    $("reclamo").scrollIntoView();
    rellenar(Object.fromEntries(["cedula", "factura", "serie"].map((campo) => [campo, campos.get(campo) ?? ""])));
  });
}
