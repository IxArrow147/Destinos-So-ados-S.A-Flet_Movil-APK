import getpass
import config
from services.api_client import api, ApiError
from models import Usuario, Destino, Reserva

email = input("Email: ")
password = input("Password: ")

try:
    r = api.post("/login", json={"email": email, "password": password,
                                 "device_name": config.DEVICE_NAME})
    api.token = r["token"]
    user = Usuario.from_json(r["user"])
    print("Rol:", user.role, "| admin:", user.es_admin)

    me = Usuario.from_json(api.get("/me")["data"])
    print("Me:", me)

    res = api.get("/destinos", params={"per_page": 5})
    destinos = [Destino.from_json(d) for d in res["data"]]
    print("Total:", res["meta"]["total"], "| primero:", destinos[0].nombre)

    if user.es_admin:
        rs = api.get("/reservas", params={"per_page": 3})
        print("Reserva:", Reserva.from_json(rs["data"][0]))
    api.post("/logout")
    print("Logout OK")
except ApiError as e:
    print(f"Error {e.status}: {e.message}", e.errors)