// Lo que usan las dos páginas: pedir datos a la API y mostrar sus errores junto a cada campo.
//
// Los textos de las personas y de la IA se escriben siempre con textContent, nunca como HTML.

const $ = (id) => document.getElementById(id);

const FECHA = new Intl.DateTimeFormat("es", { day: "numeric", month: "short", year: "numeric" });
const leerFecha = (texto) => new Date(`${texto}T00:00`); // Sin la hora, JavaScript la tomaría en UTC y podría mostrar el día anterior.

const SIN_CONEXION = "No se pudo conectar con la aplicación. Comprueba que esté en marcha y vuelve a intentarlo.";

async function pedir(metodo, ruta, datos) {
  let respuesta, cuerpo;
  try {
    const sesion = await window.Clerk?.session?.getToken(); // Solo en el portal, si pide iniciar sesión.
    respuesta = await fetch(ruta, {
      method: metodo,
      headers: { ...(datos && { "Content-Type": "application/json" }), ...(sesion && { Authorization: `Bearer ${sesion}` }) },
      body: datos && JSON.stringify(datos),
    });
    cuerpo = await respuesta.json();
  } catch {
    throw new Error(SIN_CONEXION);
  }
  if (!respuesta.ok) {
    const error = new Error(cuerpo.detail);
    error.codigo = respuesta.status;
    throw error;
  }
  return cuerpo;
}

function limpiarErrores(formulario) {
  for (const campo of formulario.querySelectorAll("[aria-invalid]")) {
    campo.removeAttribute("aria-invalid");
    describir(campo, campo.dataset.nota);
  }
  for (const error of formulario.querySelectorAll(".error-campo")) error.remove();
}

// Une al campo los textos que lo explican: su error y, en el área y la urgencia, la nota de quién lo puso.
function describir(campo, ...ids) {
  campo.setAttribute("aria-describedby", ids.filter(Boolean).join(" "));
}

// La API responde "cedula: es obligatorio; factura: debe ser como FN-10482".
// Cada parte va debajo de su campo; lo que no es de un campo va en `general`.
function mostrarErrores(formulario, general, error) {
  limpiarErrores(formulario);
  const sueltos = [];
  for (const parte of error.message.split("; ")) {
    const [, nombre, mensaje] = parte.match(/^([\w ]+): (.+)$/) || []; // Con espacios: "productos 2 serie: …".
    const campo = nombre && formulario.elements[nombre];
    if (!campo) {
      sueltos.push(parte);
      continue;
    }
    // Un campo vacío puede decir qué escribir en él, con data-vacio.
    const texto = (!campo.value.trim() && campo.dataset.vacio) || mensaje[0].toUpperCase() + mensaje.slice(1);
    const p = crearElemento("p", "error-campo", texto);
    p.id = `error-${campo.id}`;
    campo.after(p);
    campo.setAttribute("aria-invalid", "true");
    describir(campo, p.id, campo.dataset.nota);
  }
  mostrarMensaje(general, sueltos.join(". "), true);
  formulario.querySelector("[aria-invalid]")?.focus();
}

// Escribe solo si el texto cambia, para que un lector de pantalla no lo anuncie en cada consulta.
function escribir(elemento, texto) {
  if (elemento.textContent !== texto) elemento.textContent = texto;
}

function mostrarMensaje(elemento, texto, esError = false) {
  escribir(elemento, texto);
  elemento.classList.toggle("error", esError);
}

function crearElemento(etiqueta, clase, texto) {
  const elemento = document.createElement(etiqueta);
  if (clase) elemento.className = clase;
  if (texto !== undefined) elemento.textContent = texto;
  return elemento;
}
