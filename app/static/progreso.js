// La sección "Mi progreso": la meta de hoy de un técnico, sus casos y su ritmo. Los números los calcula la API.

let progresoMostrado = "";

function mostrarProgreso(progreso) {
  $("progreso").hidden = false;
  const clave = JSON.stringify(progreso);
  if (clave === progresoMostrado) return; // Se consulta cada 2 segundos. Si nada cambió, no se toca.
  progresoMostrado = clave;

  const { hoy, meta, abiertos, urgentes, atendidos, horas_atencion: horas, mas_antiguo: antiguo } = progreso;
  const faltan = meta - hoy;
  $("meta-hoy").textContent = hoy;
  $("meta-diaria").textContent = `de ${meta} ${meta === 1 ? "caso atendido" : "casos atendidos"}`;
  $("meta-tramos").replaceChildren(...Array.from({ length: meta }, (_, i) => crearElemento("span", i < hoy ? "hecho" : "")));
  let mensaje = faltan === 1 ? "Te falta 1 caso para tu meta." : `Te faltan ${faltan} casos para tu meta.`;
  if (faltan <= 0) mensaje = faltan === 0 ? "Cumpliste tu meta de hoy." : `Superaste tu meta de hoy por ${-faltan}.`;
  else if (abiertos === 0) mensaje = "No tienes casos por atender ahora.";
  escribir($("meta-mensaje"), mensaje);
  if (document.activeElement !== $("meta-nueva")) $("meta-nueva").value = meta; // Puede estar escribiendo otra.

  $("cifras-progreso").replaceChildren(
    crearCifra("Por atender", abiertos, { estado: "Asignado" }),
    crearCifra("Por atender, urgencia alta", urgentes, { estado: "Asignado", urgencia: "Alta" }),
    crearCifra("Atendidos en total", atendidos, { estado: "Atendido" }),
    crearCifra("Tiempo medio de atención", horas === null ? "–" : enHoras(horas)),
  );

  $("mas-antiguo").replaceChildren();
  if (antiguo) {
    const enlace = crearElemento("a", "", `Reclamo ${antiguo.id}, ${antiguo.producto}`);
    enlace.href = `#/reclamo/${antiguo.id}`;
    const espera = enHoras((Date.now() - new Date(antiguo.created_at)) / 3600000);
    $("mas-antiguo").append("El que más espera: ", enlace, `. Se registró hace ${espera}.`);
  }

  const porDia = Object.fromEntries(progreso.por_dia.map(({ fecha, cantidad }) => [fecha, cantidad]));
  dibujar("progreso", unaSerie(porDia), { columnas: true, rotulo: (fecha) => FECHA.format(leerFecha(fecha)) });
}

function crearCifra(nombre, valor, filtros) {
  const cifra = crearElemento(filtros ? "a" : "div", "cifra-estado");
  if (filtros) cifra.href = enlaceALaLista(filtros);
  cifra.append(crearElemento("span", "nombre", nombre), crearElemento("strong", "", valor));
  return cifra;
}

$("formulario-meta").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const progreso = await pedir("PUT", "/api/progreso/meta", { diaria: Number($("meta-nueva").value) });
    mostrarProgreso(progreso);
    mostrarMensaje($("mensaje-meta"), "Meta guardada.");
  } catch (error) {
    mostrarMensaje($("mensaje-meta"), error.message, true);
  }
});
