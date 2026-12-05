from models import Destino, Pagina
from services.api_client import api
import config
import mimetypes
import os

def listar(page=1, q=None, id_tipo_destino=None, id_pais=None, id_region=None,
           popularidad_min=None, per_page=config.PER_PAGE) -> Pagina:
    params = {"page": page, "per_page": per_page, "q": q,
              "id_tipo_destino": id_tipo_destino, "id_pais": id_pais,
              "id_region": id_region, "popularidad_min": popularidad_min}
    params = {k: v for k, v in params.items() if v not in (None, "")}
    r = api.get("/destinos", params=params)
    m = r["meta"]
    return Pagina([Destino.from_json(d) for d in r["data"]],
                  m["current_page"], m["last_page"], m["total"])


def obtener(id_: int) -> Destino:
    return Destino.from_json(api.get(f"/destinos/{id_}")["data"])


def crear(datos: dict) -> Destino:
    return Destino.from_json(api.post("/destinos", json=datos)["data"])


def actualizar(id_: int, datos: dict) -> Destino:
    return Destino.from_json(api.put(f"/destinos/{id_}", json=datos)["data"])


def eliminar(id_: int) -> None:
    api.delete(f"/destinos/{id_}")


def subir_imagen(id_: int, ruta: str) -> Destino:
    with open(ruta, "rb") as f:
        r = api.post(f"/destinos/{id_}/imagen", files={"imagen": f})
    return Destino.from_json(r["data"])


def clima(id_: int) -> dict:
    return api.get(f"/destinos/{id_}/clima")["data"]

def subir_imagen(id_: int, ruta: str) -> Destino:
    nombre = os.path.basename(ruta)
    mime = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
    with open(ruta, "rb") as f:
        r = api.post(f"/destinos/{id_}/imagen", files={"imagen": (nombre, f, mime)})
    return Destino.from_json(r["data"])