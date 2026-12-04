import re
from datetime import date

# Letras (con tildes), números, espacios y signos comunes. Rechaza <, >, {, }, etc.
_TEXTO = re.compile(r"^[\w\s.,;:!?()'\-/&#áéíóúüñÁÉÍÓÚÜÑ]*$", re.UNICODE)


def requerido(valor: str, campo: str) -> str | None:
    if not valor or not valor.strip():
        return f"{campo} es obligatorio."


def texto(valor: str, campo: str, minimo=1, maximo=150, obligatorio=True) -> str | None:
    valor = (valor or "").strip()
    if not valor:
        return f"{campo} es obligatorio." if obligatorio else None
    if len(valor) < minimo:
        return f"{campo} debe tener al menos {minimo} caracteres."
    if len(valor) > maximo:
        return f"{campo} no puede pasar de {maximo} caracteres."
    if not _TEXTO.match(valor):
        return f"{campo} contiene caracteres no permitidos."


def numero(valor: str, campo: str, minimo=None, maximo=None, entero=False, obligatorio=True) -> str | None:
    valor = (valor or "").strip().replace(",", ".")
    if not valor:
        return f"{campo} es obligatorio." if obligatorio else None
    patron = r"^-?\d+$" if entero else r"^-?\d+(\.\d+)?$"
    if not re.match(patron, valor):
        return f"{campo} debe ser un número{' entero' if entero else ''}."
    n = float(valor)
    if minimo is not None and n < minimo:
        return f"{campo} debe ser mayor o igual a {minimo}."
    if maximo is not None and n > maximo:
        return f"{campo} debe ser menor o igual a {maximo}."

def fecha(valor: str, campo: str) -> str | None:
    if not valor:
        return f"{campo} es obligatoria."
    try:
        date.fromisoformat(valor)
    except ValueError:
        return f"{campo} no es una fecha válida."