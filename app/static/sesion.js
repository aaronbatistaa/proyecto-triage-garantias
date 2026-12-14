// Quién usa el portal. Si la app tiene Clerk, primero pide iniciar sesión; en la computadora, entra directo.
// Esto solo decide qué se enseña: los permisos los comprueba la API en cada pedido.

let yo = null; // { nombre, rol, tecnicos }. `tecnicos` es null si el nombre del técnico se escribe a mano.

const TEXTOS_DE_CLERK = {
  signIn: {
    start: { title: "Portal del equipo", subtitle: "Entra con el usuario que te dio el supervisor", actionText: "", actionLink: "" },
    password: { title: "Escribe tu contraseña", subtitle: "", actionLink: "Usar otro método" },
    emailCode: { title: "Revisa tu correo", subtitle: "Te enviamos un código", formTitle: "Código", resendButton: "Enviar otro código" },
    emailCodeMfa: { title: "Revisa tu correo", subtitle: "Te enviamos un código", formTitle: "Código", resendButton: "Enviar otro código" },
    newDeviceVerificationNotice: "Es la primera vez que entras desde este equipo. Comprobamos que seas tú.",
  },
  formFieldLabel__emailAddress: "Correo",
  formFieldLabel__password: "Contraseña",
  formFieldInputPlaceholder__emailAddress: "Escribe tu correo",
  formFieldInputPlaceholder__password: "Escribe tu contraseña",
  formFieldAction__forgotPassword: "¿La olvidaste?",
  formButtonPrimary: "Continuar",
  backButton: "Volver",
  dividerText: "o",
  unstable__errors: {
    form_identifier_not_found: "No hay un usuario con ese correo.",
    form_password_incorrect: "La contraseña no es correcta.",
    form_code_incorrect: "El código no es correcto.",
    too_many_requests: "Demasiados intentos. Espera un momento.",
  },
};

function cargarScript(direccion, datos = {}) {
  return new Promise((listo, falla) => {
    const script = crearElemento("script");
    Object.assign(script.dataset, datos);
    script.crossOrigin = "anonymous";
    script.onload = listo;
    script.onerror = () => falla(new Error("No se pudo cargar el inicio de sesión. Comprueba tu conexión y recarga la página."));
    script.src = direccion;
    document.head.append(script);
  });
}

// Devuelve true si ya se sabe quién es. Si no, deja en pantalla el inicio de sesión o el motivo.
async function entrar() {
  try {
    const { clerk: clave } = await pedir("GET", "/api/acceso");
    if (clave) {
      const direccion = `https://${atob(clave.split("_")[2]).replace("$", "")}/npm/@clerk`; // La clave lleva dentro el dominio.
      await cargarScript(`${direccion}/ui@1/dist/ui.browser.js`);
      await cargarScript(`${direccion}/clerk-js@6/dist/clerk.browser.js`, { clerkPublishableKey: clave });
      await Clerk.load({ ui: { ClerkUI: window.__internal_ClerkUICtor }, localization: TEXTOS_DE_CLERK });
      if (!Clerk.session) return pedirSesion();
      $("salir").hidden = false;
      $("salir").addEventListener("click", () => Clerk.signOut({ redirectUrl: "/equipo" }));
    }
    yo = await pedir("GET", "/api/yo");
  } catch (error) {
    $("entrada").hidden = false;
    const correo = window.Clerk?.user?.primaryEmailAddress?.emailAddress; // Pudo entrar con otro de sus usuarios.
    $("entrada-falla").textContent = error.message + (correo ? `. Entraste como ${correo}.` : "");
    return false;
  }

  const esTecnico = yo.rol === "tecnico";
  document.body.classList.toggle("es-tecnico", esTecnico); // equipo.css oculta lo que solo usa un supervisor.
  $("quien").textContent = yo.nombre ? `${yo.nombre} · ${esTecnico ? "Técnico" : "Supervisor"}` : "";
  $("navegacion").hidden = false;
  if (esTecnico) {
    $("vista-lista").querySelector("h1").textContent = "Mis casos";
    document.querySelector("[data-seccion=reclamos]").textContent = "Mis casos";
    $("titulo-decision").textContent = "Tu solución";
    document.querySelector("[for=recomendacion-final]").textContent = "Solución aplicada";
    $("titulo-final").textContent = "Solución aplicada";
  }
  if (yo.tecnicos) {
    // Con usuarios, el técnico se elige de la lista. El valor es su id: dos personas pueden llamarse igual.
    const lista = crearElemento("select");
    lista.id = "tecnico";
    lista.name = "asignado_a";
    lista.append(new Option("Elige un técnico", ""), ...yo.tecnicos.map(({ id, nombre }) => new Option(nombre, id)));
    $("tecnico").replaceWith(lista);
  }
  return true;
}

function pedirSesion() {
  $("entrada").hidden = false;
  Clerk.mountSignIn($("entrada-clerk"), {
    routing: "virtual", // Sin tocar la dirección, que es del portal.
    forceRedirectUrl: "/equipo",
    appearance: {
      variables: {
        colorPrimary: color("chonta"), colorBackground: color("espuma"), colorForeground: color("chonta"),
        colorMutedForeground: color("cacao"), colorDanger: color("achiote"), colorInput: color("espuma"),
        borderRadius: "0", fontFamily: estilo.getPropertyValue("--sans"), fontSize: "1.0625rem",
      },
      elements: { footerAction: { display: "none" } },
    },
  });
  return false;
}
