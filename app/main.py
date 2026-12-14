"""API HTTP. El contrato de cada endpoint está en specs/api.md."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, model_validator

from app import db, reglas, triage

ESTATICOS = Path(__file__).parent / "static"


@asynccontextmanager
async def al_iniciar(app: FastAPI):
    db.crear_tablas()
    yield


app = FastAPI(title="Portal de reclamos", lifespan=al_iniciar)


# Datos que entran. Los campos que no están aquí se rechazan (extra="forbid").

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Cedula = Annotated[Texto, AfterValidator(reglas.validar_cedula)]
Factura = Annotated[Texto, AfterValidator(reglas.validar_factura)]


class ReclamoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cedula: Cedula
    factura: Factura
    descripcion: Annotated[Texto, StringConstraints(max_length=1000)]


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
    "string_too_long": "no puede pasar de 1000 caracteres",
    "string_type": "debe ser un texto",
    "int_parsing": "debe ser un número entero",
    "int_type": "debe ser un número entero",
    "int_from_float": "debe ser un número entero",
    "json_invalid": "no es un JSON válido",
    "model_attributes_type": "debe ser un objeto JSON",
}


def describir(error: dict) -> str:
    """Convierte un error de FastAPI, por ejemplo en "cedula: es obligatorio"."""
    tipo, lugar = error["type"], error["loc"]
    # `lugar` es ("body", "cedula"), o solo ("body",) si el problema es el cuerpo entero.
    campo = "cuerpo" if len(lugar) == 1 or tipo == "json_invalid" else lugar[1]
    if tipo == "literal_error":
        mensaje = "debe ser " + error["ctx"]["expected"].replace(" or ", " o ")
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
def no_existe(request, error):
    return JSONResponse({"detail": str(error)}, 404)


@app.exception_handler(reglas.CambioNoPermitido)
def cambio_no_permitido(request, error):
    return JSONResponse({"detail": str(error)}, 409)


@app.exception_handler(Exception)
def error_inesperado(request, error):
    # FastAPI vuelve a lanzar el error después de responder, así que el detalle queda en el log.
    return JSONResponse({"detail": "Error inesperado. No se guardó ningún cambio"}, 500)


# Endpoints


@app.post("/api/reclamos", status_code=201)
def crear(nuevo: ReclamoNuevo, tareas: BackgroundTasks):
    reclamo = db.crear(**nuevo.model_dump())
    tareas.add_task(triage.triage_al_crear, reclamo["id"])  # RN-25: corre después de responder.
    # RN-33: lo usa la página pública, así que solo devuelve lo que le interesa al cliente.
    return {
        "id": reclamo["id"],
        "producto": reclamo["producto"],
        "fecha_compra": reclamo["fecha_compra"],
        "ultimo_dia": reglas.ultimo_dia(reclamo["fecha_compra"]),
        "vigente": reglas.esta_vigente(reclamo["fecha_compra"], reclamo["created_at"]),
    }


@app.get("/api/reclamos")
def listar(estado: reglas.Estado | None = None, area: reglas.Area | None = None):
    return db.listar(estado, area)


@app.get("/api/reclamos/{id}")
def obtener(id: int):
    return db.obtener(id)


@app.patch("/api/reclamos/{id}")
def actualizar(id: int, edicion: Edicion):
    return db.actualizar(id, edicion.model_dump(exclude_unset=True))


@app.delete("/api/reclamos/{id}")
def descartar(id: int):
    """RN-20: borrado lógico. Es la misma edición que enviar el estado Descartado."""
    return db.actualizar(id, {"estado": "Descartado"})


@app.post("/api/reclamos/{id}/triage")
def ejecutar_triage(id: int):
    resultado = triage.ejecutar_triage(id)
    return resultado | {"reclamo": reglas.sin_identidad(resultado["reclamo"])}  # RN-32: también lo recibe n8n.


@app.get("/api/metricas")
def metricas():
    return db.metricas()


# Las páginas


@app.get("/", include_in_schema=False)
def pagina_publica():
    return FileResponse(ESTATICOS / "index.html")


@app.get("/equipo", include_in_schema=False)
def portal_del_equipo():
    return FileResponse(ESTATICOS / "equipo.html")


app.mount("/static", StaticFiles(directory=ESTATICOS))
