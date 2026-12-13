from dataclasses import dataclass


@dataclass
class Usuario:
    id: int
    name: str
    email: str
    role: str

    @property
    def es_admin(self) -> bool:
        return self.role == "admin"

    @classmethod
    def from_json(cls, d: dict):
        return cls(d["id"], d["name"], d["email"], d["role"])


@dataclass
class Destino:
    id: int
    codigo: str
    nombre: str
    latitud: float | None
    longitud: float | None
    descripcion: str | None
    nivel_popularidad: int | None
    restricciones: str | None
    imagen_url: str | None
    id_tipo_destino: int
    tipo: str | None
    id_pais: int
    pais: str | None
    id_region: int
    region: str | None

    @classmethod
    def from_json(cls, d: dict):
        return cls(
            id=d["id"], codigo=d["codigo"], nombre=d["nombre"],
            latitud=d.get("latitud"), longitud=d.get("longitud"),
            descripcion=d.get("descripcion"),
            nivel_popularidad=d.get("nivel_popularidad"),
            restricciones=d.get("restricciones"),
            imagen_url=d.get("imagen_url"),
            id_tipo_destino=d["tipo"]["id"], tipo=d["tipo"]["nombre"],
            id_pais=d["pais"]["id"], pais=d["pais"]["nombre"],
            id_region=d["region"]["id"], region=d["region"]["nombre"],
        )


@dataclass
class Reserva:
    id: int
    numero_reserva: str
    fecha_creacion: str | None
    fecha_inicio: str
    fecha_fin: str
    cantidad_adultos: int | None
    cantidad_ninos: int | None
    solicitudes_especiales: str | None
    precio_total: float
    abonos_realizados: float
    saldo_pendiente: float
    estado: str | None
    id_metodo_pago: int | None
    id_guia: int | None
    id_cliente: int
    cliente: str
    id_paquete: int
    paquete: str

    @classmethod
    def from_json(cls, d: dict):
        return cls(
            id=d["id"], numero_reserva=d["numero_reserva"],
            fecha_creacion=d.get("fecha_creacion"),
            fecha_inicio=d["fecha_inicio"], fecha_fin=d["fecha_fin"],
            cantidad_adultos=d.get("cantidad_adultos"),
            cantidad_ninos=d.get("cantidad_ninos"),
            solicitudes_especiales=d.get("solicitudes_especiales"),
            precio_total=float(d["precio_total"]),
            abonos_realizados=float(d["abonos_realizados"]),
            saldo_pendiente=float(d.get("saldo_pendiente") or 0),
            estado=d.get("estado"),
            id_metodo_pago=d.get("id_metodo_pago"),
            id_guia=d.get("id_guia"),
            id_cliente=d["cliente"]["id"], cliente=d["cliente"]["nombre"],
            id_paquete=d["paquete"]["id"], paquete=d["paquete"]["nombre"],
        )


@dataclass
class Pagina:
    items: list
    pagina: int
    ultima: int
    total: int