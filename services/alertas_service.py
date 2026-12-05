import json
from datetime import date, datetime, timedelta

import config
from models import Reserva

CLAVE = "eventos_alerta"


def detectar(reservas: list[Reserva], hoy: date | None = None) -> list[dict]:
    """Aplica la regla de negocio y devuelve las reservas en alerta."""
    hoy = hoy or date.today()
    limite = hoy + timedelta(days=config.DIAS_ALERTA)
    out = []
    for r in reservas:
        if r.estado == "Cancelada" or r.saldo_pendiente <= 0:
            continue
        try:
            inicio = date.fromisoformat(r.fecha_inicio)
        except ValueError:
            continue
        if hoy <= inicio <= limite:
            out.append({"id": r.id, "numero": r.numero_reserva, "cliente": r.cliente,
                        "inicio": r.fecha_inicio, "saldo": r.saldo_pendiente,
                        "dias": (inicio - hoy).days})
    return sorted(out, key=lambda a: a["dias"])


def registrar_nuevos(alertas: list[dict], historial: list[dict]) -> tuple[list[dict], int]:
    """Agrega al historial las alertas que aún no estaban registradas.
    Devuelve (historial actualizado, cantidad de eventos nuevos)."""
    vistos = {(e["id"], e["inicio"]) for e in historial}
    nuevos = 0
    for a in alertas:
        if (a["id"], a["inicio"]) not in vistos:
            historial.insert(0, {**a, "detectado": datetime.now().strftime("%Y-%m-%d %H:%M")})
            nuevos += 1
    return historial[:100], nuevos


def a_json(historial: list[dict]) -> str:
    return json.dumps(historial, ensure_ascii=False)


def de_json(texto: str | None) -> list[dict]:
    try:
        return json.loads(texto) if texto else []
    except ValueError:
        return []