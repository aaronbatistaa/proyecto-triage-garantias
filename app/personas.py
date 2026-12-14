"""Quién usa el portal del equipo: la sesión de Clerk, los dos roles y los técnicos (RN-39 a RN-42).

Sin claves de Clerk, la app funciona en la computadora sin inicio de sesión, y quien la abre hace de supervisor.
"""

import base64
import os
import time
from functools import cache
from typing import Annotated, NamedTuple

import httpx2
import jwt
from fastapi import Depends, Header

ROLES = ("supervisor", "tecnico")
USUARIOS = "https://api.clerk.com/v1/users?limit=100"
ESPERA = 3  # Segundos para que responda Clerk. Es corta porque cada pedido en espera ocupa un hilo de la app.
VIGENCIA = 60  # Segundos que se recuerda la lista de usuarios. Un cambio de rol en Clerk tarda eso en notarse.


class SinAcceso(Exception):
    """401 sin sesión, 403 sin permiso y 503 si Clerk no responde."""

    def __init__(self, codigo: int, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo


class Persona(NamedTuple):
    id: str | None  # Nulo en la computadora, sin Clerk.
    nombre: str | None
    rol: str

    @property
    def solo_lo_suyo(self) -> str | None:
        """RN-41: a un técnico, la base solo le enseña los reclamos que tiene asignados."""
        return self.id if self.rol == "tecnico" else None


def _clave(nombre: str) -> str:
    return os.environ.get(nombre, "").strip()  # Un espacio pegado por error acabaría en el registro de errores.


def clave_publica() -> str | None:
    return _clave("CLERK_PUBLISHABLE_KEY") or None


def comprobar_configuracion() -> None:
    """RN-39: publicada en internet, la app no arranca sin inicio de sesión."""
    publica, secreta = _clave("CLERK_PUBLISHABLE_KEY"), _clave("CLERK_SECRET_KEY")
    en_internet = bool(os.environ.get("RAILWAY_ENVIRONMENT_ID"))  # La pone Railway.
    if not publica and not secreta and not en_internet:
        return
    # La clave pública llega al navegador: si estuvieran al revés, se publicaría la secreta.
    if not publica.startswith("pk_") or not secreta.startswith("sk_"):
        raise RuntimeError("Revisa CLERK_PUBLISHABLE_KEY, que empieza con pk_, y CLERK_SECRET_KEY, que empieza con sk_.")


def _emisor() -> str:
    """La clave pública lleva dentro la dirección de Clerk de este proyecto, en base64 y terminada en $."""
    direccion = clave_publica().split("_")[2]
    return "https://" + base64.b64decode(direccion + "=" * (-len(direccion) % 4)).decode().rstrip("$")


@cache
def _firmas(emisor: str) -> jwt.PyJWKClient:
    # Guarda las claves de firma, así que no consulta a Clerk en cada pedido.
    return jwt.PyJWKClient(f"{emisor}/.well-known/jwks.json", headers={"User-Agent": "Mozilla/5.0"}, timeout=ESPERA)


def _leer_sesion(token: str) -> str:
    """Comprueba la firma, el emisor y el vencimiento. Devuelve el id de Clerk de la persona."""
    emisor = _emisor()
    try:
        firma = _firmas(emisor).get_signing_key_from_jwt(token)
        datos = jwt.decode(
            token, firma, algorithms=["RS256"], issuer=emisor, leeway=10,
            options={"require": ["exp", "iat", "sub"], "verify_aud": False},
        )  # fmt: skip
    except (jwt.PyJWKClientConnectionError, ValueError) as error:  # ValueError: Clerk no respondió con JSON.
        raise SinAcceso(503, "No se pudo comprobar tu sesión. Vuelve a intentarlo") from error
    except jwt.PyJWTError as error:
        raise SinAcceso(401, "Tu sesión terminó. Vuelve a iniciar sesión") from error
    # `azp` es la página donde se inició la sesión. Una abierta en otra página no sirve aquí.
    dominio = os.environ.get("RAILWAY_PUBLIC_DOMAIN")
    if dominio and datos.get("azp") not in (None, f"https://{dominio}"):
        raise SinAcceso(401, "Tu sesión es de otra página. Inicia sesión en esta")
    return datos["sub"]


def _pedir_usuarios() -> list[dict]:
    respuesta = httpx2.get(
        USUARIOS, headers={"Authorization": f"Bearer {_clave('CLERK_SECRET_KEY')}"}, timeout=ESPERA
    )
    respuesta.raise_for_status()
    return respuesta.json()


_recordado: tuple[float, dict[str, Persona]] = (0, {})


def equipo() -> dict[str, Persona]:
    """RN-40: los usuarios de Clerk con un rol. El rol está en su `public_metadata`, que ellos no pueden cambiar."""
    global _recordado
    leido, personas = _recordado
    if not personas or time.monotonic() - leido > VIGENCIA:
        try:
            usuarios = _pedir_usuarios()
        except (httpx2.HTTPError, ValueError) as error:
            raise SinAcceso(503, "No se pudo comprobar quién eres. Vuelve a intentarlo") from error
        personas = {}
        for usuario in usuarios:
            rol = usuario["public_metadata"].get("rol")
            if rol in ROLES and not usuario["banned"]:
                nombre = f"{usuario['first_name'] or ''} {usuario['last_name'] or ''}".strip()
                correos = [correo["email_address"] for correo in usuario["email_addresses"]]
                personas[usuario["id"]] = Persona(usuario["id"], nombre or (correos or ["Sin nombre"])[0], rol)
        _recordado = (time.monotonic(), personas)
    return personas


def tecnicos() -> list[Persona] | None:
    """Los que se pueden asignar, por nombre. Sin Clerk es None: el nombre se escribe a mano."""
    if clave_publica() is None:
        return None
    return sorted((p for p in equipo().values() if p.rol == "tecnico"), key=lambda p: p.nombre)


def actual(authorization: Annotated[str | None, Header()] = None) -> Persona:
    """Quién hace el pedido."""
    if clave_publica() is None:
        return Persona(None, None, "supervisor")
    tipo, _, token = (authorization or "").partition(" ")
    if tipo != "Bearer" or not token:
        raise SinAcceso(401, "Inicia sesión para usar el portal del equipo")
    id = _leer_sesion(token)  # Primero: un token falso no llega a consultar a Clerk.
    persona = equipo().get(id)
    if persona is None:
        raise SinAcceso(403, "Tu usuario no tiene un rol en el portal. Pídele al supervisor que te lo asigne")
    return persona


Actual = Annotated[Persona, Depends(actual)]


def supervisor(persona: Actual) -> Persona:
    if persona.rol != "supervisor":
        raise SinAcceso(403, "Solo un supervisor puede hacer esto")
    return persona


def tecnico(persona: Actual) -> Persona:
    if persona.rol != "tecnico":
        raise SinAcceso(403, "Esta sección es de los técnicos")
    return persona


Supervisor = Annotated[Persona, Depends(supervisor)]
Tecnico = Annotated[Persona, Depends(tecnico)]
