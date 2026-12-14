"""Una persona decide mientras el triage corre. Gana siempre la persona."""

import pytest


@pytest.fixture
def en_triage(portal, claude_http):
    """Un reclamo cuyo triage ya consultó a Claude y espera su respuesta."""
    claude_http.seguir.clear()
    reclamo = portal.crear()
    assert claude_http.pensando.wait(5)
    return reclamo


@pytest.mark.parametrize("claude_falla", [False, True])
def test_lo_que_se_decide_durante_el_triage_se_conserva(portal, claude_http, en_triage, claude_falla):
    decidido = portal.editar(
        en_triage["id"],
        area="Facturación",
        urgencia="Baja",
        asignado_a="Luis Gómez",
        recomendacion_final="Devolver el cobro",
    )
    assert decidido["triage_origen"] is None  # La edición no esperó al triage.

    claude_http.sugerencia = {"area": "Hardware", "urgencia": "Alta", "recomendacion": "Reparar"}
    claude_http.se_corta = claude_falla
    claude_http.seguir.set()
    reclamo = portal.esperar_sugerencia(en_triage["id"])

    sugerencia = ("aplica_garantia", "politica_citada", "recomendacion_ia", "triage_origen")
    assert reclamo == decidido | {campo: reclamo[campo] for campo in (*sugerencia, "updated_at")}
    if claude_falla:  # La simulada se arma con el área y la urgencia que puso la persona.
        assert (reclamo["triage_origen"], reclamo["politica_citada"]) == ("simulado", "Facturación")
        assert "Área Facturación, urgencia Baja" in reclamo["recomendacion_ia"]
    else:
        assert (reclamo["triage_origen"], reclamo["recomendacion_ia"]) == ("claude", "Reparar")


@pytest.mark.parametrize("claude_falla", [False, True])
@pytest.mark.parametrize("final", ["Atendido", "Descartado"])
def test_si_se_cierra_durante_el_triage_no_se_guarda_la_sugerencia(portal, claude_http, en_triage, final, claude_falla):
    portal.editar(en_triage["id"], asignado_a="Luis Gómez", recomendacion_final="Reparar")
    cerrado = portal.editar(en_triage["id"], estado=final)
    claude_http.se_corta = claude_falla
    claude_http.seguir.set()
    portal.reiniciar()  # Espera a que el triage termine.
    assert portal.ver(en_triage["id"]) == cerrado
    assert cerrado["triage_origen"] is None


def test_si_se_descarta_mientras_n8n_pide_el_triage_no_se_repite(portal, n8n, claude_http):
    claude_http.seguir.clear()
    reclamo = portal.crear()
    assert claude_http.pensando.wait(5)
    descartado = portal.http.delete(f"/api/reclamos/{reclamo['id']}").json()
    claude_http.seguir.set()
    portal.reiniciar()
    assert portal.ver(reclamo["id"]) == descartado
    assert [codigo for codigo, _ in n8n.respuestas] == [500]  # El 409 de la app detuvo el flujo.
    assert len(claude_http.pedidos) == 1
