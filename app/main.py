"""API HTTP. El contrato de cada endpoint está en specs/api.md."""

import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from fastapi import BackgroundTasks, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

from app import db, ejemplo, personas, reglas, triage
from app.personas import Actual, Supervisor, Tecnico

ESTATICOS = Path(__file__).parent / "static"
registro = logging.getLogger("uvicorn.error")  # El registro que uvicorn ya muestra en la terminal.


@asynccontextmanager
async def al_iniciar(app: FastAPI):
    personas.comprobar_configuracion()
    db.crear_tablas()
    if os.environ.get("DATOS_DE_EJEMPLO"):
        if not db.listar():
            ejemplo.cargar()
        try:
            tecnicos = personas.tecnicos() or []
            enlazados = db.enlazar_tecnicos({tecnico.id: tecnico.nombre for tecnico in tecnicos})
            registro.info("Técnicos: %d. Reclamos de ejemplo enlazados: %d", len(tecnicos), enlazados)
        except personas.SinAcceso as error:  # Sin Clerk no se sabe quién es cada uno. Queda para el próximo inicio.
            registro.warning("Los reclamos de ejemplo quedan sin enlazar. %s", error)
    yield


app = FastAPI(title="Portal de reclamos", lifespan=al_iniciar)


# Datos que entran. Los campos que no están aquí se rechazan (extra="forbid").

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Cedula = Annotated[Texto, AfterValidator(reglas.validar_cedula)]
Factura = Annotated[Texto, AfterValidator(reglas.validar_factura)]
Serie = Annotated[Texto, AfterValidator(reglas.validar_serie)]
Codigo = Annotated[Texto, AfterValidator(reglas.validar_codigo)]
TextoCorto = Annotated[Texto, StringConstraints(max_length=80)]
Periodo = Literal["7", "30", "90"]  # RN-23: días. Llega como texto, en la dirección.


def solo_dia(texto):
    """Sin esto, Pydantic también acepta un número y lo toma como segundos desde 1970."""
    if not isinstance(texto, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", texto):
        raise ValueError("debe ser una fecha como 2026-12-14")
    return texto


Fecha = Annotated[date, BeforeValidator(solo_dia)]


def no_futura(fecha: date) -> date:
    if fecha > reglas.ahora().date():
        raise ValueError("no puede ser una fecha futura")
    return fecha


class Compra(BaseModel):
    """Lo que el cliente escribe para consultar su plazo."""

    model_config = ConfigDict(extra="forbid")

    cedula: Cedula
    factura: Factura


class ReclamoNuevo(Compra):
    serie: Serie
    descripcion: Annotated[Texto, StringConstraints(max_length=1000)]


class ProductoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: Codigo
    producto: TextoCorto
    tipo: reglas.Tipo
    serie: Serie
    precio: Annotated[Decimal, Field(gt=0, le=Decimal("9999999.99"), decimal_places=2)]


class FacturaNueva(BaseModel):
    """RN-36: lo que enviaría el sistema de facturación."""

    model_config = ConfigDict(extra="forbid")

    factura: Factura
    fecha_compra: Annotated[Fecha, AfterValidator(no_futura)]
    cliente: TextoCorto
    cedula: Cedula
    sucursal: TextoCorto
    forma_pago: Literal["Efectivo", "Tarjeta", "Transferencia"]
    productos: Annotated[list[ProductoNuevo], Field(min_length=1, max_length=20)]


class Edicion(BaseModel):
    """El `None` por defecto significa "no se envió". Un null enviado se rechaza, porque el tipo no lo admite."""

    model_config = ConfigDict(extra="forbid")

    recomendacion_final: Texto = None
    asignado_a: Texto = None
    area: reglas.Area = None
    urgencia: reglas.Urgencia = None
    estado: reglas.Estado = None

    @model_validator(mode="after")
    def trae_algun_campo(self):
        if not self.model_fields_set:
            raise ValueError("debe traer al menos un campo")
        return self


# Errores: todos responden {"detail": "texto en español"}.

MENSAJES = {
    "missing": "es obligatorio",
    "extra_forbidden": "no se puede indicar",
    "string_too_short": "no puede estar vacío",
    "string_type": "debe ser un texto",
    "int_parsing": "debe ser un número entero",
    "int_type": "debe ser un número entero",
    "int_from_float": "debe ser un número entero",
    "json_invalid": "no es un JSON válido",
    "model_attributes_type": "debe ser un objeto JSON",
    "date_from_datetime_parsing": "debe ser una fecha como 2026-12-14",
    "date_parsing": "debe ser una fecha como 2026-12-14",
    "decimal_parsing": "debe ser un número",
    "decimal_type": "debe ser un número",
    "decimal_max_places": "admite hasta 2 decimales",
    "greater_than": "debe ser mayor que 0",
    "too_short": "debe traer al menos un producto",
    "too_long": "no puede traer más de 20 productos",
}


def describir(error: dict) -> str:
    """Convierte un error de FastAPI, por ejemplo en "cedula: es obligatorio"."""
    tipo, lugar = error["type"], error["loc"]
    # `lugar` es ("body", "cedula"), o solo ("body",) si el problema es el cuerpo entero.
    campo = "cuerpo" if len(lugar) == 1 or tipo == "json_invalid" else lugar[1]
    if len(lugar) > 2 and campo == "productos":  # ("body", "productos", 0, "precio") es "productos 1 precio".
        campo = " ".join(["productos", str(lugar[2] + 1), *lugar[3:]])
    if tipo == "literal_error":
        mensaje = "debe ser " + error["ctx"]["expected"].replace(" or ", " o ")
    elif tipo == "string_too_long":
        mensaje = f"no puede pasar de {error['ctx']['max_length']} caracteres"
    elif tipo == "less_than_equal":
        mensaje = f"no puede pasar de {error['ctx']['le']}"
    elif tipo == "value_error":  # Los ValueError de nuestras validaciones ya están en español.
        mensaje = str(error["ctx"]["error"])
    else:
        mensaje = MENSAJES.get(tipo, "no es válido")
    return f"{campo}: {mensaje}"


@app.exception_handler(RequestValidationError)
def datos_invalidos(request, error):
    return JSONResponse({"detail": "; ".join(describir(e) for e in error.errors())}, 422)


@app.exception_handler(400)
def cuerpo_ilegible(request, error):
    """FastAPI responde 400 si el cuerpo no está en UTF-8. Para el contrato es otro JSON mal formado."""
    return JSONResponse({"detail": "cuerpo: no es un JSON válido"}, 422)


@app.exception_handler(db.ReclamoNoExiste)
@app.exception_handler(db.CompraNoExiste)
@app.exception_handler(db.SerieNoFacturada)
def no_existe(request, error):
    return JSONResponse({"detail": str(error)}, 404)


@app.exception_handler(reglas.CambioNoPermitido)
@app.exception_handler(db.FacturaRepetida)
def cambio_no_permitido(request, error):
    return JSONResponse({"detail": str(error)}, 409)


@app.exception_handler(personas.SinAcceso)
def sin_acceso(request, error):
    return JSONResponse({"detail": str(error)}, error.codigo)


@app.exception_handler(Exception)
def error_inesperado(request, error):
    # FastAPI vuelve a lanzar el error después de responder, así que el detalle queda en el log.
    return JSONResponse({"detail": "Error inesperado. No se guardó ningún cambio"}, 500)


# Endpoints. Los que no piden una persona (`Actual` o `Supervisor`) son los de la página pública.


@app.post("/api/reclamos", status_code=201)
def crear(nuevo: ReclamoNuevo, tareas: BackgroundTasks):
    reclamo = db.crear(**nuevo.model_dump())
    tareas.add_task(triage.triage_al_crear, reclamo["id"])  # RN-25: corre después de responder.
    # RN-33: lo usa la página pública, así que solo devuelve lo que le interesa al cliente.
    return {
        "id": reclamo["id"],
        "producto": reclamo["producto"],
        "tipo": reclamo["tipo"],
        "fecha_compra": reclamo["fecha_compra"],
        "garantia": reglas.garantia(reclamo["tipo"], reclamo["fecha_compra"]),
    }


@app.get("/api/acceso")
def acceso():
    """La clave pública con la que el navegador inicia sesión en Clerk. Nula si no hay inicio de sesión."""
    return {"clerk": personas.clave_publica()}


@app.get("/api/yo")
def yo(persona: Actual):
    tecnicos = personas.tecnicos() if persona.rol == "supervisor" else None
    return {
        "nombre": persona.nombre,
        "rol": persona.rol,
        "tecnicos": tecnicos and [{"id": t.id, "nombre": t.nombre} for t in tecnicos],
    }


@app.get("/api/reclamos")
def listar(
    persona: Actual,
    estado: reglas.Estado | None = None,
    area: reglas.FiltroArea | None = None,
    urgencia: reglas.FiltroUrgencia | None = None,
    tipo: reglas.Tipo | None = None,
    tecnico: str | None = None,
    fecha: Fecha | None = None,
    dias: Periodo | None = None,
    cobertura: reglas.FiltroCobertura | None = None,
):
    dia = fecha and fecha.isoformat()
    return db.listar(estado, area, urgencia, tipo, tecnico, dia, dias and int(dias), cobertura, persona.solo_lo_suyo)


@app.get("/api/reclamos/{id}")
def obtener(id: int, persona: Actual):
    return db.obtener(id, persona.solo_lo_suyo)


@app.patch("/api/reclamos/{id}")
def actualizar(id: int, edicion: Edicion, persona: Actual):
    cambios = edicion.model_dump(exclude_unset=True)
    if persona.rol == "tecnico" and (
        cambios.keys() - {"recomendacion_final", "estado"} or cambios.get("estado", "Atendido") != "Atendido"
    ):  # RN-41
        raise personas.SinAcceso(403, "Un técnico solo puede registrar la solución y atender el reclamo")
    if "asignado_a" in cambios:
        tecnicos = personas.tecnicos()
        if tecnicos is None:
            cambios["tecnico_id"] = None  # Un nombre escrito a mano no es de ningún usuario.
        else:
            # RN-40: con usuarios, llega el id. Se guarda también el nombre, que es lo que se muestra.
            elegido = next((t for t in tecnicos if t.id == cambios["asignado_a"]), None)
            if elegido is None:
                return JSONResponse({"detail": "asignado_a: elige un técnico de la lista"}, 422)
            cambios |= {"asignado_a": elegido.nombre, "tecnico_id": elegido.id}
    return db.actualizar(id, cambios, persona.nombre, persona.solo_lo_suyo)


@app.delete("/api/reclamos/{id}")
def descartar(id: int, persona: Supervisor):
    """RN-20: borrado lógico. Es la misma edición que enviar el estado Descartado."""
    return db.actualizar(id, {"estado": "Descartado"}, persona.nombre)


@app.post("/api/reclamos/{id}/triage")
def ejecutar_triage(id: int, persona: Supervisor):
    resultado = triage.ejecutar_triage(id)
    return resultado | {"reclamo": reglas.sin_identidad(resultado["reclamo"])}  # RN-32: también lo recibe n8n.


@app.get("/api/metricas")
def metricas(persona: Supervisor, dias: Periodo | None = None):
    return db.metricas(dias and int(dias))


class Meta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    diaria: Annotated[int, Field(strict=True, ge=1, le=20)]


@app.get("/api/progreso")
def progreso(persona: Tecnico):
    return db.progreso(persona.id)


@app.put("/api/progreso/meta")
def cambiar_meta(meta: Meta, persona: Tecnico):
    db.guardar_meta(persona.id, meta.diaria)
    return db.progreso(persona.id)


@app.post("/api/garantia")
def consultar_garantia(compra: Compra):
    """RN-35: es POST, aunque no guarda nada, para que la cédula no quede en la dirección ni en el log."""
    productos = db.productos_comprados(compra.cedula, compra.factura)
    return {
        "factura": compra.factura,
        "fecha_compra": productos[0]["fecha_compra"],
        "productos": [
            {"producto": p["producto"], "tipo": p["tipo"], "garantia": reglas.garantia(p["tipo"], p["fecha_compra"])}
            for p in productos
        ],
    }


@app.get("/api/plazos")
def plazos():
    return reglas.MESES_DE_GARANTIA


@app.post("/api/facturas", status_code=201)
def ingresar_factura(nueva: FacturaNueva, persona: Supervisor):
    return db.crear_factura(nueva.model_dump() | {"fecha_compra": nueva.fecha_compra.isoformat()})


@app.get("/api/facturas")
def listar_facturas(persona: Supervisor):
    return db.listar_facturas()


# Las páginas


@app.get("/", include_in_schema=False)
def pagina_publica():
    return FileResponse(ESTATICOS / "index.html")


@app.get("/equipo", include_in_schema=False)
def portal_del_equipo():
    return FileResponse(ESTATICOS / "equipo.html")


app.mount("/static", StaticFiles(directory=ESTATICOS))
