import json
import os
import sqlite3
from datetime import datetime


def _ruta() -> str:
    # En el APK, Flet indica una carpeta de datos propia de la app (se confirma al empaquetar).
    base = os.getenv("FLET_APP_STORAGE_DATA") or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "cache_local.db")


def _con():
    con = sqlite3.connect(_ruta(), timeout=5)
    con.execute("CREATE TABLE IF NOT EXISTS respuestas ("
                "clave TEXT PRIMARY KEY, datos TEXT NOT NULL, actualizado TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS meta (nombre TEXT PRIMARY KEY, valor TEXT)")
    return con


def _ahora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def clave(path: str, params: dict | None) -> str:
    items = sorted((k, str(v)) for k, v in (params or {}).items() if v not in (None, ""))
    return path + "?" + "&".join(f"{k}={v}" for k, v in items)


def guardar(clave_: str, datos) -> None:
    try:
        con = _con()
        with con:
            ahora = _ahora()
            con.execute("INSERT OR REPLACE INTO respuestas VALUES (?, ?, ?)",
                        (clave_, json.dumps(datos, ensure_ascii=False), ahora))
            con.execute("INSERT OR REPLACE INTO meta VALUES ('ultima_sync', ?)", (ahora,))
        con.close()
    except sqlite3.Error:
        pass  # la copia local nunca debe romper una petición exitosa


def leer(clave_: str):
    try:
        con = _con()
        fila = con.execute("SELECT datos, actualizado FROM respuestas WHERE clave = ?",
                           (clave_,)).fetchone()
        con.close()
    except sqlite3.Error:
        return None
    return (json.loads(fila[0]), fila[1]) if fila else None


def ultima_sync() -> str | None:
    try:
        con = _con()
        fila = con.execute("SELECT valor FROM meta WHERE nombre = 'ultima_sync'").fetchone()
        con.close()
    except sqlite3.Error:
        return None
    return fila[0] if fila else None


def borrar_todo() -> None:
    try:
        con = _con()
        with con:
            con.execute("DELETE FROM respuestas")
            con.execute("DELETE FROM meta")
        con.close()
    except sqlite3.Error:
        pass