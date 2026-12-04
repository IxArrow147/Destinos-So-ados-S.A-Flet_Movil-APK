from models import Usuario
from services.api_client import api, ApiError
import config


def login(email: str, password: str) -> Usuario:
    r = api.post("/login", json={"email": email, "password": password,
                                 "device_name": config.DEVICE_NAME})
    api.token = r["token"]
    return Usuario.from_json(r["user"])


def me() -> Usuario:
    return Usuario.from_json(api.get("/me")["data"])


def logout() -> None:
    try:
        api.post("/logout")
    except ApiError:
        pass  # si el token ya no servía, igual cerramos la sesión local
    api.token = None