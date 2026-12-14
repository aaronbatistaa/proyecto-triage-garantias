// La sección Dashboards: las cifras por estado y las gráficas. Los números los calcula la API;
// aquí solo se dibujan. Cada cifra y cada barra lleva a la lista con ese filtro puesto.

const estilo = getComputedStyle(document.documentElement); // El lienzo de Chart.js no lee las variables del CSS.
const color = (nombre) => estilo.getPropertyValue(`--${nombre}`).trim();
const APAGADO = "#b4946c"; // Para lo que falta clasificar o evaluar.

const enlaceALaLista = (filtros) => `#/?${new URLSearchParams(filtros)}`;

const graficas = new Map(); // id de la figura -> su gráfica de Chart.js
let metricasMostradas = "";

function mostrarDashboards(metricas) {
  const dias = new URLSearchParams(leerDireccion().filtros).get("dias");
  for (const enlace of $("periodo").children) {
    marcarActual(enlace, (enlace.hash.split("dias=")[1] ?? null) === dias);
  }

  // Se consulta cada 2 segundos. Si nada cambió, no se toca: alguien puede estar leyendo una barra.
  const clave = JSON.stringify([dias, metricas]);
  if (clave === metricasMostradas) return;
  metricasMostradas = clave;

  const periodo = dias ? { dias } : {};
  mostrarEstados(metricas, periodo);

  const porDia = Object.fromEntries(metricas.por_dia.map(({ fecha, cantidad }) => [fecha, cantidad]));
  dibujar("dia", unaSerie(porDia), { columnas: true, filtro: (fecha) => ({ fecha }), rotulo: (fecha) => FECHA.format(leerFecha(fecha)) });

  const tecnicos = metricas.por_tecnico;
  dibujar(
    "tecnico",
    {
      nombres: tecnicos.map(({ tecnico }) => tecnico),
      series: ["Asignado", "Atendido", "Descartado"].map((estado) => ({
        nombre: estado,
        valores: tecnicos.map((tecnico) => tecnico[estado]),
      })),
    },
    { filtro: (tecnico, estado) => ({ tecnico, ...(estado && { estado }), ...periodo }), vacia: "Ningún reclamo tiene técnico todavía." },
  );

  const porCampo = (campo) => ({ filtro: (valor) => ({ [campo]: valor, ...periodo }) });
  dibujar("area", unaSerie(metricas.por_area), porCampo("area"));
  dibujar("tipo", unaSerie(metricas.por_tipo), porCampo("tipo"));
  dibujar("urgencia", unaSerie(metricas.por_urgencia), porCampo("urgencia"));
  dibujar("cobertura", unaSerie(metricas.cobertura), porCampo("cobertura"));

  const horas = metricas.horas_atencion;
  $("atencion").textContent = horas === null ? "Sin datos" : enHoras(horas);
  $("atencion-nota").textContent = horas === null ? "Ningún reclamo se ha atendido." : "Desde que se registra hasta que se atiende.";
}

const unaSerie = (cantidades) => ({
  nombres: Object.keys(cantidades),
  series: [{ nombre: "Reclamos", valores: Object.values(cantidades) }],
});

function enHoras(horas) {
  const numero = (n) => new Intl.NumberFormat("es", { maximumFractionDigits: 1 }).format(n);
  if (horas < 1) return `${Math.max(1, Math.round(horas * 60))} min`;
  return horas < 48 ? `${numero(horas)} h` : `${numero(horas / 24)} días`;
}

// Las cifras. Cada estado tiene su color, su relleno y el mismo anillo que en la lista.

function mostrarEstados({ total, por_estado }, periodo) {
  const cifra = (clase, nombre, cantidad, filtros) => {
    const enlace = crearElemento("a", `cifra-estado ${clase}`);
    enlace.href = enlaceALaLista(filtros);
    enlace.append(crearElemento("span", "nombre", nombre), crearElemento("strong", "", cantidad));
    if (clase !== "total") enlace.append(crearElemento("span", "parte", total ? `${Math.round((cantidad / total) * 100)} % del total` : "–"));
    return enlace;
  };
  const conFoco = [...$("estados").children].indexOf(document.activeElement);
  $("estados").replaceChildren(
    cifra("total", "Total", total, periodo),
    ...Object.entries(por_estado).map(([estado, cantidad]) =>
      cifra(estado.toLowerCase(), `${estado}s`, cantidad, { estado, ...periodo }),
    ),
  );
  $("estados").children[conFoco]?.focus();
}

// Las gráficas. `datos` es { nombres, series: [{ nombre, valores }] }.

function dibujar(id, datos, { filtro, rotulo = String, columnas = false, vacia }) {
  const figura = $(`grafica-${id}`);
  if (!graficas.has(id)) graficas.set(id, crearGrafica(figura, columnas));
  const grafica = graficas.get(id);
  const { nombres, series } = datos;

  grafica.opciones = { datos, filtro, rotulo };
  grafica.data.labels = nombres;
  grafica.data.datasets = series.map(({ nombre, valores }) => ({
    label: nombre,
    data: valores,
    backgroundColor: series.length > 1 ? rellenoDe(nombre) : nombres.map((n) => (n.startsWith("Sin ") ? APAGADO : color("cacao"))),
    hoverBackgroundColor: series.length > 1 ? rellenoDe(nombre) : color("chonta"),
    maxBarThickness: 22,
    borderColor: color("leche"), // Un corte de 2 px entre los tramos de una misma barra.
    borderWidth: series.length > 1 ? { right: 2 } : 0,
  }));
  if (!columnas) figura.querySelector(".lienzo").style.height = `${Math.max(nombres.length, 2) * 34 + 8}px`;
  grafica.resize();
  grafica.update();

  figura.querySelector(".lienzo").hidden = figura.querySelector("details").hidden = nombres.length === 0;
  figura.querySelector(".nota").textContent = nombres.length === 0 ? vacia : "";
  if (series.length > 1) figura.querySelector(".leyenda").hidden = nombres.length === 0;
  mostrarTabla(figura, grafica.opciones);
}

// Asignado, Atendido y Descartado llevan aquí el mismo relleno que en las cifras.
function rellenoDe(estado) {
  if (estado === "Asignado") return color("canela");
  if (estado === "Atendido") return color("cacao");
  const lienzo = document.createElement("canvas");
  lienzo.width = lienzo.height = 8;
  const ctx = lienzo.getContext("2d");
  ctx.fillStyle = color("fibra");
  ctx.fillRect(0, 0, 8, 8);
  ctx.strokeStyle = color("cacao");
  ctx.lineWidth = 2;
  for (const x of [-8, 0, 8]) {
    ctx.moveTo(x, 8);
    ctx.lineTo(x + 8, 0);
  }
  ctx.stroke();
  return ctx.createPattern(lienzo, "repeat");
}

function crearGrafica(figura, columnas) {
  const lienzo = crearElemento("div", "lienzo");
  const canvas = crearElemento("canvas");
  canvas.setAttribute("aria-hidden", "true"); // Lo mismo se lee, y se recorre con el teclado, en "Ver como tabla".
  lienzo.append(canvas);
  const detalles = crearElemento("details");
  detalles.append(crearElemento("summary", "", "Ver como tabla"), crearElemento("table"));
  figura.append(lienzo, crearElemento("p", "nota"), detalles);
  if (figura.id === "grafica-tecnico") {
    const leyenda = crearElemento("p", "leyenda");
    leyenda.setAttribute("aria-hidden", "true");
    for (const estado of ["Asignado", "Atendido", "Descartado"]) leyenda.append(crearElemento("span", estado.toLowerCase(), estado));
    lienzo.before(leyenda);
  }

  const texto = { color: color("chonta"), font: { family: "Hanken Grotesk, system-ui, sans-serif", size: 15 } };
  const cantidades = { display: columnas, beginAtZero: true, suggestedMax: 1, ticks: { ...texto, precision: 0 }, grid: { color: color("fibra") }, border: { display: false } };
  const nombres = {
    grid: { display: false },
    border: { display: columnas, color: color("chonta") },
    ticks: columnas ? { ...texto, maxRotation: 0, autoSkipPadding: 24, callback: (_, i) => diaYMes(grafica.data.labels[i]) } : texto,
  };
  const grafica = new Chart(canvas, {
    type: "bar",
    data: { labels: [], datasets: [] },
    options: {
      indexAxis: columnas ? "x" : "y",
      animation: false,
      maintainAspectRatio: false,
      layout: { padding: { right: columnas ? 0 : 36 } }, // Espacio para la cantidad al final de la barra.
      // Al pasar por una fila o un día se lee completo, sin tener que acertar a la barra.
      interaction: { mode: "index", axis: columnas ? "x" : "y", intersect: false },
      onHover: (evento, _, { canvas, opciones }) => (canvas.style.cursor = opciones.filtro && filtroDe(grafica, evento) ? "pointer" : ""),
      onClick: (evento) => {
        const filtros = grafica.opciones.filtro && filtroDe(grafica, evento);
        if (filtros) location.hash = enlaceALaLista(filtros);
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: color("chonta"),
          titleColor: color("leche"),
          bodyColor: color("leche"),
          titleFont: { ...texto.font, weight: 700 },
          bodyFont: texto.font,
          padding: 12,
          cornerRadius: 0,
          displayColors: false,
          callbacks: {
            title: ([punto]) => punto && grafica.opciones.rotulo(grafica.data.labels[punto.dataIndex]),
            label: ({ dataset, raw }) => (grafica.data.datasets.length > 1 ? `${raw} ${dataset.label.toLowerCase()}${raw === 1 ? "" : "s"}` : `${raw} ${raw === 1 ? "reclamo" : "reclamos"}`),
          },
        },
      },
      scales: { x: { ...(columnas ? nombres : cantidades), stacked: true }, y: { ...(columnas ? cantidades : nombres), stacked: true } },
    },
    plugins: columnas ? [] : [cantidadAlFinal],
  });
  return grafica;
}

const DIA_Y_MES = new Intl.DateTimeFormat("es", { day: "numeric", month: "short" });
const diaYMes = (fecha) => DIA_Y_MES.format(leerFecha(fecha));

// Escribe el total al final de cada barra: se lee de lejos y sin pasar el ratón.
const cantidadAlFinal = {
  id: "cantidadAlFinal",
  afterDatasetsDraw(grafica) {
    const { ctx, data } = grafica;
    ctx.font = `700 16px ${estilo.getPropertyValue("--sans")}`;
    ctx.fillStyle = color("chonta");
    ctx.textBaseline = "middle";
    data.labels.forEach((_, i) => {
      const total = data.datasets.reduce((suma, serie) => suma + serie.data[i], 0);
      const extremo = Math.max(...data.datasets.map((_, n) => grafica.getDatasetMeta(n).data[i].x));
      ctx.fillText(total, extremo + 8, grafica.getDatasetMeta(0).data[i].y);
    });
  },
};

// A qué lista lleva el punto donde está el ratón. Sobre un tramo de color, también filtra por ese estado.
// Donde hay 0 reclamos no lleva a ninguna parte.
function filtroDe(grafica, evento) {
  const [fila] = grafica.getElementsAtEventForMode(evento, "index", { axis: grafica.options.indexAxis, intersect: false }, true);
  if (!fila) return null;
  const total = grafica.data.datasets.reduce((suma, serie) => suma + serie.data[fila.index], 0);
  if (total === 0) return null;
  const [tramo] = grafica.getElementsAtEventForMode(evento, "nearest", { intersect: true }, true);
  const serie = grafica.data.datasets.length > 1 && tramo ? grafica.data.datasets[tramo.datasetIndex].label : null;
  return grafica.opciones.filtro(grafica.data.labels[fila.index], serie);
}

// Los mismos datos en texto, con enlaces: para el teclado, los lectores de pantalla o quien prefiera leerlos.
function mostrarTabla(figura, { datos: { nombres, series }, filtro, rotulo }) {
  const encabezado = crearElemento("tr");
  for (const texto of ["", ...series.map(({ nombre }) => nombre)]) encabezado.append(crearElemento("th", "", texto));
  const filas = nombres.map((nombre, i) => {
    const fila = crearElemento("tr");
    const titulo = crearElemento("th");
    const total = series.reduce((suma, { valores }) => suma + valores[i], 0);
    const enlace = crearElemento(filtro && total ? "a" : "span", "", rotulo(nombre));
    if (filtro && total) enlace.href = enlaceALaLista(filtro(nombre));
    titulo.append(enlace);
    fila.append(titulo, ...series.map(({ valores }) => crearElemento("td", "", valores[i])));
    return fila;
  });
  const conFoco = document.activeElement.closest("details") && document.activeElement.getAttribute("href");
  const tabla = figura.querySelector("table");
  tabla.replaceChildren(encabezado, ...filas);
  if (conFoco) [...tabla.querySelectorAll("a")].find((enlace) => enlace.getAttribute("href") === conFoco)?.focus();
}
