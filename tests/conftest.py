from datetime import datetime, timedelta

import pytest

from app import reglas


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
