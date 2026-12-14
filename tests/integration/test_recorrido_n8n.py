"""Un reclamo que pasa por n8n: app, webhook, flujo exportado y de vuelta a la app."""

import pytest


def test_n8n_pide_el_triage_y_separa_la_urgencia_alta(portal, n8n, claude_http):
    claude_http.sugerencia = {"urgencia": "Alta"}
    urgente = portal.esperar_sugerencia(portal.crear()["id"])
    claude_http.sugerencia = {"urgencia": "Media"}
    normal = portal.esperar_sugerencia(portal.crear()["id"])
    portal.cerrar()  # Espera a que la app termine de oír a n8n.

    assert (urgente["urgencia"], normal["urgencia"]) == ("Alta", "Media")
    assert n8n.respuestas == [
        (200, {"reclamo_id": urgente["id"], "prioridad": "alta"}),
        (200, {"reclamo_id": normal["id"], "prioridad": "normal"}),
    ]
    assert len(claude_http.pedidos) == 2  # CA-36: la app no repitió ninguno.


def apagar(n8n):
    n8n.apagar()


def cortar_despues_del_triage(n8n):
    n8n.se_corta = True


def contestar_sin_hacer_nada(n8n):
    n8n.hace_el_triage = False


def desactivar_el_flujo(n8n):
    n8n.nodos["Recibir el aviso"]["parameters"]["path"] = "otra-ruta"


@pytest.mark.parametrize("fallar", [apagar, cortar_despues_del_triage, contestar_sin_hacer_nada, desactivar_el_flujo])
def test_si_n8n_falla_el_reclamo_recibe_un_solo_triage(portal, n8n, claude_http, fallar):
    """También si n8n se cae cuando el triage ya está guardado: la app no confía en la respuesta, mira el reclamo."""
    fallar(n8n)
    reclamo = portal.esperar_sugerencia(portal.crear()["id"])
    portal.cerrar()
    assert reclamo["triage_origen"] == "claude"
    assert len(claude_http.pedidos) == 1


def test_con_claude_apagado_n8n_separa_por_la_urgencia_simulada(portal, n8n, claude_http):
    claude_http.apagar()
    reclamo = portal.esperar_sugerencia(portal.crear(descripcion="El cargador saca chispas")["id"])
    portal.cerrar()
    assert (reclamo["triage_origen"], reclamo["urgencia"]) == ("simulado", "Alta")
    assert n8n.respuestas == [(200, {"reclamo_id": reclamo["id"], "prioridad": "alta"})]
