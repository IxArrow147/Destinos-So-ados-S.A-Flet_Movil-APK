from models import Reserva, Pagina
from services.api_client import api
import config


def listar(page=1, q=None, estado=None, id_cliente=None, id_paquete=None,
           fecha_desde=None, fecha_hasta=None, per_page=config.PER_PAGE) -> Pagina:
    params = {"page": page, "per_page": per_page, "q": q, "estado": estado,
              "id_cliente": id_cliente, "id_paquete": id_paquete,
              "fecha_desde": fecha_desde, "fecha_hasta": fecha_hasta}
    params = {k: v for k, v in params.items() if v not in (None, "")}
    r = api.get("/reservas", params=params)
    m = r["meta"]
    return Pagina([Reserva.from_json(x) for x in r["data"]],
                  m["current_page"], m["last_page"], m["total"])


def listar_todas() -> list[Reserva]:
    """Para el LineChart: trae todas las reservas (máx. 100 por página)."""
    out, pagina = [], 1
    while True:
        p = listar(page=pagina, per_page=100)
        out += p.items
        if pagina >= p.ultima:
            return out
        pagina += 1


def obtener(id_: int) -> Reserva:
    return Reserva.from_json(api.get(f"/reservas/{id_}")["data"])


def crear(datos: dict) -> Reserva:
    return Reserva.from_json(api.post("/reservas", json=datos)["data"])


def actualizar(id_: int, datos: dict) -> Reserva:
    return Reserva.from_json(api.put(f"/reservas/{id_}", json=datos)["data"])


def eliminar(id_: int) -> None:
    api.delete(f"/reservas/{id_}")


def resumen() -> dict:
    return api.get("/resumen")["data"]