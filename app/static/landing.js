// La página pública: el cliente registra su reclamo. La API comprueba la compra y responde solo lo que le interesa.

function mesDeGarantia(compra) {
  // Del 1 al 12. Solo sirve para pintar el sombrero: si está vigente o no lo dice la API.
  const hoy = new Date();
  let meses = (hoy.getFullYear() - compra.getFullYear()) * 12 + hoy.getMonth() - compra.getMonth();
  if (hoy.getDate() < compra.getDate()) meses -= 1; // El mes en curso todavía no se cumplió.
  return Math.min(Math.max(meses + 1, 1), 12);
}

function mostrarRegistrado({ id, producto, fecha_compra, ultimo_dia, vigente }) {
  const compra = leerFecha(fecha_compra);
  const mes = mesDeGarantia(compra);
  $("numero").textContent = id;
  $("compra").textContent = `${producto}. Compra del ${FECHA.format(compra)}.`;
  $("plazo").textContent = vigente
    ? `Tu garantía está en el mes ${mes} de 12 y llega hasta el ${FECHA.format(leerFecha(ultimo_dia))}, con ese día incluido.`
    : `Tu garantía terminó el ${FECHA.format(leerFecha(ultimo_dia))}. El reclamo queda registrado igual y una persona lo revisará.`;

  const centro = vigente ? ["mes", mes, "de 12"] : ["más de", 12, "meses"];
  ["mes-antes", "mes-numero", "mes-despues"].forEach((linea, i) => ($(linea).textContent = centro[i]));
  document.querySelectorAll(".vuelta").forEach((vuelta, i) => {
    vuelta.classList.toggle("actual", vigente && i + 1 === mes);
    vuelta.classList.toggle("futura", vigente && i + 1 > mes);
  });
  cambiarVista(true);
  $("vista-registrado").querySelector("h1").focus({ preventScroll: true });
}

function cambiarVista(registrado) {
  $("copa").classList.toggle("lejos", registrado);
  $("vista-registrado").hidden = !registrado;
  $("vista-formulario").hidden = registrado;
  scrollTo(0, 0);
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
  document.querySelectorAll(".vuelta").forEach((vuelta) => vuelta.classList.remove("actual", "futura"));
  $("cedula").focus({ preventScroll: true });
});

$("volver").addEventListener("click", () => {
  if (!$("vista-registrado").hidden) $("otro").click();
});
