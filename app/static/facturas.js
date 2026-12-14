// La sección Facturas: hace el papel del sistema de facturación de la empresa (RN-36 a RN-38).
// La API valida los datos y calcula el ITBMS, el total y la garantía.

const DINERO = new Intl.NumberFormat("es-PA", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const balboas = (cantidad) => `B/. ${DINERO.format(cantidad)}`;

let facturas = []; // Las últimas que respondió la API.

// Lista

function mostrarFacturas(respuesta) {
  facturas = respuesta;
  const buscado = $("buscar-factura").value.trim().toLowerCase();
  const encontradas = facturas.filter(({ factura, cliente, cedula, productos }) =>
    [factura, cliente, cedula, ...productos.flatMap((p) => [p.serie, p.codigo, p.producto])].some((dato) => dato.toLowerCase().includes(buscado)),
  );
  $("filas-facturas").replaceChildren(...encontradas.map(crearFilaDeFactura));
  $("tabla-facturas").hidden = encontradas.length === 0;
  $("facturas-vacia").hidden = encontradas.length > 0;
}

function crearFilaDeFactura({ factura, fecha_compra, cliente, cedula, productos, sucursal, total }) {
  const enlace = crearElemento("a", "", factura);
  enlace.href = `#/factura/${factura}`;
  const fila = crearElemento("tr");
  const celdas = [
    ["", [enlace]],
    ["Fecha", [FECHA.format(leerFecha(fecha_compra))]],
    ["Cliente", [cliente, crearElemento("p", "ausente", cedula)]],
    ["Productos", [productos.map(({ producto }) => producto).join(", ")]],
    ["Sucursal", [sucursal]],
    ["Total", [balboas(total)]],
  ];
  for (const [rotulo, contenido] of celdas) {
    const celda = crearElemento("td", rotulo === "Total" ? "cifra" : "");
    if (rotulo) celda.dataset.rotulo = rotulo;
    celda.append(...contenido);
    fila.append(celda);
  }
  return fila;
}

// Una factura

function mostrarFactura(respuesta, numero) {
  facturas = respuesta;
  const factura = facturas.find((f) => f.factura === decodeURIComponent(numero).toUpperCase());
  if (!factura) throw Object.assign(new Error(`No existe la factura ${numero}.`), { codigo: 404 });

  const titulo = crearElemento("h1", "", `Factura ${factura.factura}`);
  titulo.tabIndex = -1;
  const datos = crearElemento("dl", "datos");
  for (const [rotulo, valor] of [
    ["Cliente", factura.cliente],
    ["Cédula", factura.cedula],
    ["Fecha de compra", FECHA.format(leerFecha(factura.fecha_compra))],
    ["Sucursal", factura.sucursal],
    ["Forma de pago", factura.forma_pago],
  ]) {
    const fila = crearElemento("div");
    fila.append(crearElemento("dt", "", rotulo), crearElemento("dd", "", valor));
    datos.append(fila);
  }

  const productos = crearElemento("ul", "lineas");
  productos.append(...factura.productos.map((producto) => crearLinea(producto, factura)));

  const totales = crearElemento("dl", "totales");
  for (const [rotulo, valor] of [["Subtotal", factura.subtotal], ["ITBMS (7 %)", factura.itbms], ["Total", factura.total]]) {
    const fila = crearElemento("div");
    fila.append(crearElemento("dt", "", rotulo), crearElemento("dd", "", balboas(valor)));
    totales.append(fila);
  }

  const simulacion = crearElemento("p", "simulacion", "Simula una factura del sistema de facturación. Los datos son ficticios.");
  $("factura-abierta").replaceChildren(titulo, simulacion, datos, productos, totales);
  $("factura-abierta").hidden = false;
}

function crearLinea({ producto, tipo, codigo, serie, precio, reclamos, garantia }, { cedula, factura }) {
  const { vigente, dias_restantes: dias, ultimo_dia, meses } = garantia;
  const nombre = crearElemento("div");
  const unidad = crearElemento("p", "", `${tipo} · Código ${codigo} · `);
  unidad.append(crearElemento("span", "junto", `Serie ${serie}`));
  nombre.append(crearElemento("strong", "", producto), unidad);

  const plazo = crearElemento("div");
  const queda = !vigente ? "Terminó" : dias === 0 ? "Termina hoy" : dias === 1 ? "Queda 1 día" : `Quedan ${dias} días`;
  plazo.append(
    crearElemento("strong", "", queda),
    crearElemento("p", "", `${meses} meses, hasta el ${FECHA.format(leerFecha(ultimo_dia))}`),
  );

  const reclamar = crearElemento("a", "", "Reclamar como cliente");
  // Tras el #, los datos no llegan al servidor. La página pública los quita de la dirección al leerlos.
  reclamar.href = `/#reclamo?${new URLSearchParams({ cedula, factura, serie })}`;
  reclamar.target = "_blank";
  const accion = crearElemento("div");
  accion.append(reclamar, crearElemento("p", "", reclamos === 0 ? "Sin reclamos" : reclamos === 1 ? "1 reclamo" : `${reclamos} reclamos`));

  const linea = crearElemento("li");
  linea.append(nombre, plazo, accion, crearElemento("span", "cifra", balboas(precio)));
  return linea;
}

// Ingresar una factura

const formularioFactura = $("formulario-factura");
const unidades = () => [...$("unidades").children];
const campoDe = (unidad, nombre) => unidad.querySelector(`[data-campo="${nombre}"]`);

// Los productos que ya se han vendido, por código, para completar los datos de un modelo conocido.
const modelos = () => new Map(facturas.flatMap(({ productos }) => productos).map((producto) => [producto.codigo, producto]));

function prepararFormulario(respuesta) {
  facturas = respuesta;
  const hoy = new Date();
  const fecha = $("nueva-fecha");
  fecha.max = [hoy.getFullYear(), hoy.getMonth() + 1, hoy.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
  fecha.value ||= fecha.max;
  $("sucursales").replaceChildren(...[...new Set(facturas.map((f) => f.sucursal))].sort().map((s) => new Option(s)));
  $("codigos").replaceChildren(...[...modelos()].map(([codigo, { producto }]) => new Option(producto, codigo)));
  if (unidades().length === 0) agregarUnidad();
}

function agregarUnidad(datos = {}) {
  const unidad = $("unidad").content.cloneNode(true).firstElementChild;
  for (const nombre in datos) campoDe(unidad, nombre).value = datos[nombre];
  $("unidades").append(unidad);
  numerarUnidades();
  return unidad;
}

// Cada campo se llama como lo nombra la API en sus errores: "productos 2 serie".
function numerarUnidades() {
  unidades().forEach((unidad, i) => {
    unidad.querySelector("legend").textContent = `Producto ${i + 1}`;
    for (const campo of unidad.querySelectorAll("[data-campo]")) {
      campo.name = `productos ${i + 1} ${campo.dataset.campo}`;
      campo.id = `unidad-${i + 1}-${campo.dataset.campo}`;
      campo.closest(".campo").querySelector("label").htmlFor = campo.id;
    }
    unidad.querySelector("[data-accion=quitar]").hidden = unidades().length === 1;
  });
}

function completarModelo(unidad) {
  const modelo = modelos().get(campoDe(unidad, "codigo").value.trim().toUpperCase());
  if (!modelo) return;
  for (const nombre of ["producto", "tipo", "precio"]) campoDe(unidad, nombre).value = modelo[nombre];
}

// Empieza como las demás series de ese modelo o, si es nuevo, como su código. Si se repitiera, la API lo avisa.
function generarSerie(unidad) {
  const codigo = campoDe(unidad, "codigo").value.trim().toUpperCase();
  const inicio = modelos().get(codigo)?.serie.split("-")[0] ?? (codigo.replace(/[^A-Z0-9]/g, "").slice(0, 6) || "SN");
  campoDe(unidad, "serie").value = `${inicio}-${String(Math.floor(Math.random() * 1e5)).padStart(5, "0")}`;
}

$("unidades").addEventListener("input", ({ target }) => {
  if (target.dataset.campo === "codigo") completarModelo(target.closest(".unidad"));
});

$("unidades").addEventListener("click", ({ target }) => {
  const unidad = target.closest(".unidad");
  if (target.dataset.accion === "generar") generarSerie(unidad);
  if (target.dataset.accion === "repetir") {
    const datos = ["codigo", "producto", "tipo", "precio"].map((nombre) => [nombre, campoDe(unidad, nombre).value]);
    campoDe(agregarUnidad(Object.fromEntries(datos)), "serie").focus();
  }
  if (target.dataset.accion === "quitar") {
    unidad.remove();
    limpiarErrores(formularioFactura); // Los números de los demás productos cambian.
    numerarUnidades();
    $("agregar-unidad").focus();
  }
});

$("agregar-unidad").addEventListener("click", () => campoDe(agregarUnidad(), "codigo").focus());

$("generar-factura").addEventListener("click", () => {
  const numeros = facturas.map(({ factura }) => Number(factura.split("-")[1]));
  $("nueva-factura").value = `FN-${String(Math.max(...numeros) + 1).padStart(5, "0")}`;
});

$("buscar-factura").addEventListener("input", () => mostrarFacturas(facturas));

formularioFactura.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const nueva = {};
  for (const nombre of ["factura", "fecha_compra", "cliente", "cedula", "sucursal", "forma_pago"]) {
    nueva[nombre] = formularioFactura.elements[nombre].value;
  }
  nueva.productos = unidades().map((unidad) =>
    Object.fromEntries([...unidad.querySelectorAll("[data-campo]")].map((campo) => [campo.dataset.campo, campo.value])),
  );
  limpiarErrores(formularioFactura);
  mostrarMensaje($("mensaje-factura"), "Guardando…");
  $("guardar-factura").disabled = true;
  try {
    const { factura } = await pedir("POST", "/api/facturas", nueva);
    formularioFactura.reset();
    $("unidades").replaceChildren();
    mostrarMensaje($("mensaje-factura"), "");
    location.hash = `#/factura/${factura}`;
  } catch (error) {
    mostrarErrores(formularioFactura, $("mensaje-factura"), error);
  }
  $("guardar-factura").disabled = false;
});
