"""La demo de specs/outcome.md: crear, ver la sugerencia, modificar la recomendación, atender uno y descartar otro."""


def test_la_demo_de_principio_a_fin(portal, claude_http):
    assert portal.metricas()["total"] == 0

    # Quien registra crea dos reclamos. Cada uno recibe su sugerencia sin que nadie la pida.
    claude_http.sugerencia = {"area": "Hardware", "urgencia": "Alta", "recomendacion": "Reparar la fuente"}
    fuente = portal.crear(descripcion="La laptop no enciende")
    assert (fuente["estado"], fuente["triage_origen"]) == ("Pendiente", None)
    fuente = portal.esperar_sugerencia(fuente["id"])
    claude_http.sugerencia = {"area": "Facturación", "recomendacion": "Anular el segundo cobro"}
    cobro = portal.esperar_sugerencia(portal.crear(descripcion="Me cobraron dos veces")["id"])

    assert (fuente["area"], fuente["urgencia"], fuente["aplica_garantia"]) == ("Hardware", "Alta", 1)
    assert (fuente["recomendacion_ia"], fuente["recomendacion_final"]) == ("Reparar la fuente", None)
    assert portal.metricas() == {
        "total": 2,
        "por_estado": {"Pendiente": 2, "Asignado": 0, "Atendido": 0, "Descartado": 0},
        "por_area": {"Hardware": 1, "Software": 0, "Garantía": 0, "Facturación": 1, "Sin clasificar": 0},
    }

    # El técnico toma el primero, escribe su propia recomendación y lo cierra.
    portal.editar(fuente["id"], asignado_a="Luis Gómez")
    portal.editar(fuente["id"], recomendacion_final="Reemplazar la fuente sin costo")
    atendido = portal.editar(fuente["id"], estado="Atendido")
    assert atendido == fuente | {
        "estado": "Atendido",
        "asignado_a": "Luis Gómez",
        "recomendacion_final": "Reemplazar la fuente sin costo",
        "updated_at": atendido["updated_at"],
    }

    # El otro se descarta, pero no desaparece.
    descartado = portal.http.delete(f"/api/reclamos/{cobro['id']}").json()
    assert descartado == cobro | {"estado": "Descartado", "updated_at": descartado["updated_at"]}
    assert portal.metricas() == {
        "total": 2,
        "por_estado": {"Pendiente": 0, "Asignado": 0, "Atendido": 1, "Descartado": 1},
        "por_area": {"Hardware": 1, "Software": 0, "Garantía": 0, "Facturación": 1, "Sin clasificar": 0},
    }

    # Todo sigue igual después de cerrar la app y volver a abrirla.
    portal.reiniciar()
    assert portal.http.get("/api/reclamos").json() == [descartado, atendido]


def test_ca18_no_se_puede_saltar_ni_deshacer_un_paso(portal):
    id = portal.crear()["id"]
    portal.esperar_sugerencia(id)

    def rechazar(estado):
        antes = portal.ver(id)
        assert portal.http.patch(f"/api/reclamos/{id}", json={"estado": estado}).status_code == 409
        assert portal.ver(id) == antes

    rechazar("Asignado")  # Sin técnico.
    portal.editar(id, recomendacion_final="Reparar")
    rechazar("Atendido")  # Sin asignar antes.
    portal.editar(id, asignado_a="Luis Gómez")
    rechazar("Pendiente")
