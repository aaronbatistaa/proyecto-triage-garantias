"""Una persona por HTTP y un asistente por MCP trabajan a la vez, cada uno en su proceso, sobre la misma base."""

import asyncio
import json

from mcp import Client


def recorrer(servidor_mcp, pasos):
    """Ejecuta `pasos(usar)` con el servidor MCP en marcha. `usar` devuelve los datos, o el texto si es un error."""

    async def conectar():
        async with Client(servidor_mcp) as cliente:

            async def usar(herramienta, **argumentos):
                resultado = await cliente.call_tool(herramienta, argumentos)
                if resultado.is_error:
                    return resultado.content[0].text
                contenido = resultado.structured_content
                return contenido["result"] if list(contenido) == ["result"] else contenido

            await pasos(usar)

    asyncio.run(conectar())


def visto(reclamo):
    """RN-32: el asistente ve lo mismo que la persona, menos la cédula, la factura y la serie."""
    return {campo: valor for campo, valor in reclamo.items() if campo not in ("cedula", "factura", "serie")}


def test_la_persona_y_el_asistente_ven_y_respetan_lo_mismo(portal, claude_http, servidor_mcp):
    async def pasos(usar):
        id = portal.crear()["id"]
        reclamo = portal.esperar_sugerencia(id)
        assert await usar("obtener_reclamo", id=id) == visto(reclamo)
        assert portal.http.get("/api/reclamos").json() == [reclamo]
        assert await usar("listar_reclamos") == [visto(reclamo)]

        # El asistente encuentra las mismas secciones que recibió Claude en el triage.
        encontradas = await usar("buscar_politica", consulta=reclamo["descripcion"])
        enviadas = json.loads(claude_http.pedidos[0]["messages"][0]["content"])["secciones"]
        assert [{"seccion": s["seccion"], "texto": s["texto"]} for s in encontradas] == enviadas

        # Propone, la persona lo ve y decide otra cosa.
        propuesto = await usar("proponer_recomendacion", id=id, texto="Reemplazar el cable de video")
        assert propuesto == visto(reclamo) | {
            "recomendacion_ia": "Reemplazar el cable de video",
            "updated_at": propuesto["updated_at"],
        }
        assert visto(portal.ver(id)) == propuesto
        portal.editar(id, asignado_a="Luis Gómez")
        atendido = portal.editar(id, recomendacion_final="Reemplazar la pantalla", estado="Atendido")
        assert await usar("listar_reclamos", estado="Atendido", area="Hardware") == [visto(atendido)]

        # Cerrado para uno, cerrado para los dos, y con el mismo motivo.
        motivo = "El reclamo está Atendido y ya no admite cambios"
        assert await usar("proponer_recomendacion", id=id, texto="Otra cosa") == motivo
        for metodo, ruta, datos in (
            ("PATCH", "", {"recomendacion_final": "Otra"}),
            ("PATCH", "", {"asignado_a": "Marta Ríos"}),
            ("PATCH", "", {"estado": "Pendiente"}),
            ("DELETE", "", None),
            ("POST", "/triage", None),
        ):
            respuesta = portal.http.request(metodo, f"/api/reclamos/{id}{ruta}", json=datos)
            assert (respuesta.status_code, respuesta.json()) == (409, {"detail": motivo})
        assert portal.ver(id) == atendido
        assert await usar("obtener_reclamo", id=id) == visto(atendido)

    recorrer(servidor_mcp, pasos)


def test_escribir_a_la_vez_por_http_y_por_mcp_no_pierde_ningun_cambio(portal, servidor_mcp):
    ids = [portal.crear()["id"] for _ in range(10)]
    for id in ids:
        portal.esperar_sugerencia(id)

    async def pasos(usar):
        await asyncio.gather(
            *(asyncio.to_thread(portal.editar, id, asignado_a=f"Técnico {id}") for id in ids),
            *(usar("proponer_recomendacion", id=id, texto=f"Propuesta {id}") for id in ids),
        )

    recorrer(servidor_mcp, pasos)
    for id in ids:
        reclamo = portal.ver(id)
        assert (reclamo["estado"], reclamo["asignado_a"]) == ("Asignado", f"Técnico {id}")
        assert reclamo["recomendacion_ia"] == f"Propuesta {id}"


def test_el_asistente_trabaja_con_la_app_cerrada_y_sin_ollama(portal, ollama, servidor_mcp):
    id = portal.crear()["id"]
    portal.esperar_sugerencia(id)
    portal.cerrar()
    ollama.se_corta = True

    async def pasos(usar):
        assert (await usar("buscar_politica", consulta="Se mojó")).startswith("Ollama no respondió")
        await usar("proponer_recomendacion", id=id, texto="Reemplazar el cable de video")

    recorrer(servidor_mcp, pasos)
    portal.abrir()
    assert portal.ver(id)["recomendacion_ia"] == "Reemplazar el cable de video"
