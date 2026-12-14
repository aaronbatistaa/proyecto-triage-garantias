import json
import sqlite3
from datetime import datetime, timedelta

import pytest

from app import db, politica, reglas, triage


class Reloj:
    """Hora controlada: avanza un segundo en cada consulta, para distinguir cambios seguidos."""

    def __init__(self):
        self.poner("2026-12-14")

    def poner(self, fecha):
        self.momento = datetime.fromisoformat(f"{fecha}T12:00:00-05:00")

    def __call__(self):
        self.momento += timedelta(seconds=1)
        return self.momento


@pytest.fixture(autouse=True)
def reloj(monkeypatch):
    """Hoy es 2026-12-14, como en los criterios de aceptación."""
    reloj = Reloj()
    monkeypatch.setattr(reglas, "ahora", reloj)
    return reloj


@pytest.fixture(autouse=True)
def base_temporal(monkeypatch, tmp_path):
    """Ninguna prueba toca la base real."""
    ruta = tmp_path / "datos" / "reclamos.db"
    monkeypatch.setenv("DB_PATH", str(ruta))
    return ruta


class ClaudeFalso:
    """Reemplaza a consultar_claude. Cada prueba cambia `respuesta`; si es una excepción, la lanza."""

    def __init__(self):
        self.respuesta = {
            "area": "Hardware",
            "urgencia": "Media",
            "excluida": False,
            "politica_citada": "Defectos cubiertos",
            "recomendacion": "Reparar la pantalla",
        }
        self.consultas = []

    def __call__(self, instrucciones, mensaje):
        self.consultas.append((instrucciones, mensaje))
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta if isinstance(self.respuesta, str) else json.dumps(self.respuesta)


@pytest.fixture(autouse=True)
def claude(monkeypatch):
    """Ninguna prueba llama a Claude, Ollama ni n8n."""
    claude = ClaudeFalso()
    monkeypatch.setattr(triage, "consultar_claude", claude)
    monkeypatch.setattr(triage, "avisar_n8n", lambda reclamo_id: None)
    # Vectores iguales: la búsqueda devuelve las 7 primeras secciones de la política, en su orden.
    monkeypatch.setattr(politica, "calcular_embeddings", lambda textos: [[1.0] for _ in textos])
    for variable in (
        "ANTHROPIC_API_KEY", "N8N_WEBHOOK_URL", "CLERK_PUBLISHABLE_KEY", "CLERK_SECRET_KEY", "RAILWAY_ENVIRONMENT_ID", "DATOS_DE_EJEMPLO",
    ):  # fmt: skip
        monkeypatch.setenv(variable, "")
    return claude


@pytest.fixture
def comprar(base_temporal):
    """Agrega la factura de un producto y devuelve lo que escribiría el cliente para reclamarlo."""

    def agregar(fecha_compra, tipo="Celular", factura="FN-20000", cedula="8-000-2000", serie="SERIE-20000"):
        db.crear_tablas()
        con = sqlite3.connect(base_temporal)
        with con:
            # Sin pasar por la app, para poder guardar también una fecha que ella rechazaría.
            con.execute(
                "INSERT INTO facturas VALUES (?, ?, 'Elena Pinto', ?, 'Albrook', 'Tarjeta')",
                (factura, fecha_compra, cedula),
            )
            con.execute("INSERT INTO productos VALUES (?, ?, 'COD-1', 'Producto 1', ?, 10000)", (serie, factura, tipo))
        con.close()
        return {"cedula": cedula, "factura": factura, "serie": serie}

    return agregar


@pytest.fixture
def escribir_fila(base_temporal):
    """Cambia una fila sin pasar por la app, para simular lo que guardaría el triage."""

    def escribir(id, **valores):
        columnas = ", ".join(f"{campo} = :{campo}" for campo in valores)
        con = sqlite3.connect(base_temporal)
        with con:
            con.execute(f"UPDATE reclamos SET {columnas} WHERE id = :id", {**valores, "id": id})
        con.close()

    return escribir
