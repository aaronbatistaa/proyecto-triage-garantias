"""Llena una base vacía con reclamos ficticios de las últimas tres semanas, para ver los dashboards con datos.

    uv run python -m app.ejemplo

Si la app tiene usuarios, cada reclamo queda asignado al técnico que se llame igual que en la tabla.
No llama a Claude ni a n8n: todos los triages quedan marcados como "simulado". Si la base ya tiene
reclamos, no hace nada.
"""

import sys
from datetime import datetime, time, timedelta

from app import db, personas, reglas

# (días atrás, número de serie, falla, técnico, estado en que quedó, horas hasta cerrarlo)
RECLAMOS = [
    (20, "LN14-48207", "La pantalla parpadea al abrir la tapa", "Marta Ríos", "Atendido", 26),
    (19, "RE50-51702", "El router se reinicia solo cada hora", "Luis Gómez", "Atendido", 9),
    (18, "MV24-40377", "No enciende desde ayer", "Marta Ríos", "Atendido", 50),
    (18, "TK20-41926", "Tres teclas dejaron de responder", "Luis Gómez", "Atendido", 30),
    (17, "RC40-20418", "La refrigeradora enfría poco y hace ruido", "Iris Castillo", "Atendido", 44),
    (15, "CB80-50591", "Se cayó al piso y se rompió la pantalla", "Marta Ríos", "Atendido", 5),
    (14, "PE20-52019", "Suena con mucho ruido a volumen medio", "Luis Gómez", "Atendido", 28),
    (14, "PE20-52019", "Reclamo repetido: el parlante suena con ruido", None, "Descartado", 1),
    (12, "N15P-49710", "Después de actualizar el programa no abre ninguna ventana", "Iris Castillo", "Atendido", 20),
    (11, "TP55-20422", "El televisor tiene una línea vertical en la pantalla", "Marta Ríos", "Atendido", 72),
    (10, "CC65-52334", "El cargador se calienta mucho y huele a quemado", "Luis Gómez", "Atendido", 3),
    (9, "MV24-49063", "El puerto HDMI no conecta", "Iris Castillo", "Atendido", 31),
    (8, "IT30-53170", "El precio cobrado en la factura no es el anunciado", "Iris Castillo", "Atendido", 12),
    (7, "TL10-50588", "Se mojó con café y no carga", "Marta Ríos", "Descartado", 6),
    (6, "LN14-31550", "No enciende", "Luis Gómez", "Atendido", 22),
    (5, "IT30-53170", "La impresora no toma el papel", "Iris Castillo", "Asignado", None),
    (4, "CB80-50591", "La batería está hinchada", "Marta Ríos", "Atendido", 2),
    (3, "RE50-51702", "No aparece la red de 5 GHz", "Luis Gómez", "Asignado", None),
    (2, "MV24-49064", "La imagen se ve amarilla", "Iris Castillo", "Asignado", None),
    (2, "PE20-53348", "No se enlaza con el teléfono", "Marta Ríos", "Asignado", None),
    (1, "N15P-49710", "El teclado escribe letras dobles", None, "Pendiente", None),
    (1, "LN14-48207", "El ventilador hace ruido todo el tiempo", None, "Pendiente", None),
    (0, "TL10-50588", "La pantalla no responde en una esquina", None, "Pendiente", None),
]


def cargar() -> int:
    db.crear_tablas()
    if db.listar():
        raise SystemExit("La base ya tiene reclamos. Para usar el ejemplo, indica otra con DB_PATH.")
    compras = {p["serie"]: (f["cedula"], f["factura"]) for f in db.listar_facturas() for p in f["productos"]}
    ids = {tecnico.nombre: tecnico.id for tecnico in personas.tecnicos() or []}
    reloj = reglas.ahora
    hoy = reloj()
    for i, (dias, serie, falla, tecnico, estado, horas) in enumerate(RECLAMOS):
        # La hora varía para que no parezcan registrados de golpe. Nunca queda en el futuro.
        hora = datetime.combine(hoy.date() - timedelta(days=dias), time(8 + i % 10, len(falla)), hoy.tzinfo)
        momento = min(hora, hoy)
        reglas.ahora = lambda: momento
        id = db.crear(*compras[serie], serie, falla)["id"]
        reclamo = db.obtener(id)
        db.guardar_triage(id, reglas.esta_vigente(reclamo["tipo"], reclamo["fecha_compra"], reclamo["created_at"]), None)
        if tecnico:
            db.actualizar(id, {"asignado_a": tecnico, "tecnico_id": ids.get(tecnico)})
        if horas:
            momento = min(hora + timedelta(hours=horas), hoy)
            final = {"recomendacion_final": "Caso revisado."} if estado == "Atendido" else {}
            db.actualizar(id, {"estado": estado, **final})
    reglas.ahora = reloj
    return len(RECLAMOS)


if __name__ == "__main__":
    print(f"{cargar()} reclamos de ejemplo, con triage simulado.", file=sys.stderr)
