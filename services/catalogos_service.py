from services.api_client import api

_cache: dict | None = None


def cargar(forzar: bool = False) -> dict:
    global _cache
    if _cache is None or forzar:
        _cache = api.get("/catalogos")["data"]
    return _cache


def regiones_de(id_pais: int) -> list[dict]:
    """La región debe pertenecer al país: el Dropdown de región se filtra con esto."""
    return [r for r in cargar()["regiones"] if r["id_pais"] == id_pais]

def limpiar() -> None:
    global _cache
    _cache = None