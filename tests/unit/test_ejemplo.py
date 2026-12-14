"""Los reclamos de ejemplo con los que se enseñan los dashboards."""

import pytest

from app import db, ejemplo


def test_el_ejemplo_deja_un_reclamo_por_fila_y_todo_simulado():
    assert ejemplo.cargar() == len(ejemplo.RECLAMOS)
    reclamos = list(reversed(db.listar()))
    assert [(r["serie"], r["asignado_a"], r["estado"]) for r in reclamos] == [
        (serie, tecnico, estado) for _, serie, _, tecnico, estado, _ in ejemplo.RECLAMOS
    ]
    assert {r["triage_origen"] for r in reclamos} == {"simulado"}
    assert all(r["fecha_compra"] < r["created_at"] <= r["updated_at"] for r in reclamos)
    assert len(db.metricas()["por_dia"]) == 21


def test_el_ejemplo_no_toca_una_base_con_reclamos():
    ejemplo.cargar()
    antes = db.listar()
    with pytest.raises(SystemExit, match="ya tiene reclamos"):
        ejemplo.cargar()
    assert db.listar() == antes
