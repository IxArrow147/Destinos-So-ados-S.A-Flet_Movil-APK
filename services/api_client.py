import httpx
import config
import local_db


class ApiError(Exception):
    def __init__(self, status: int, message: str, errors: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.errors = errors or {}


class NoAutorizado(ApiError): ...        # 401
class SinPermiso(ApiError): ...          # 403
class Validacion(ApiError): ...          # 422
class SinConexion(ApiError): ...         # red caída / timeout


class ApiClient:
    def __init__(self):
        self.token: str | None = None
        self.en_linea = True  # lo actualiza cada petición
        self._http = httpx.Client(base_url=config.BASE_URL, timeout=config.TIMEOUT)

    def _headers(self) -> dict:
        h = {"Accept": "application/json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def request(self, method: str, path: str, **kwargs):
        try:
            resp = self._http.request(method, path, headers=self._headers(), **kwargs)
        except httpx.RequestError:
            self.en_linea = False
            raise SinConexion(0, "No hay conexión con el servidor. Revisa tu internet e intenta de nuevo.")

        self.en_linea = True  # el servidor respondió, aunque sea con un error

        if resp.is_success:
            return resp.json() if resp.content else None

        self._levantar_error(resp)

    def get(self, path, params=None):
        """GET con copia local: guarda la respuesta; sin conexión, devuelve la guardada."""
        k = local_db.clave(path, params)
        try:
            datos = self.request("GET", path, params=params)
        except SinConexion:
            copia = local_db.leer(k)
            if copia is None:
                raise SinConexion(0, "Sin conexión y sin copia guardada de estos datos.")
            return copia[0]
        local_db.guardar(k, datos)
        return datos
    
    def _levantar_error(self, resp):
        try:
            body = resp.json()
        except ValueError:
            body = {}
        msg = body.get("message") or f"Error {resp.status_code}"

        if resp.status_code == 401:
            raise NoAutorizado(401, "Tu sesión venció. Inicia sesión de nuevo.")
        if resp.status_code == 403:
            raise SinPermiso(403, "No tienes permiso para esta acción.")
        if resp.status_code == 422:
            raise Validacion(422, msg, body.get("errors"))
        if resp.status_code == 429:
            raise ApiError(429, "Demasiados intentos. Espera un minuto.")
        if resp.status_code == 503:
            raise ApiError(503, "Servicio externo no disponible. Intenta más tarde.")
        raise ApiError(resp.status_code, msg)
    
    def descargar(self, path, params=None) -> bytes:
        """GET de un archivo (PDF) en la API v2. Requiere conexión: no se guarda copia local."""
        params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        try:
            resp = self._http.get(config.BASE_URL_V2 + path, params=params,
                                  headers=self._headers(), timeout=60)
        except httpx.RequestError:
            self.en_linea = False
            raise SinConexion(0, "No hay conexión con el servidor. Revisa tu internet e intenta de nuevo.")
        self.en_linea = True
        if resp.is_success:
            return resp.content
        self._levantar_error(resp)
    def post(self, path, json=None, **kw):
        return self.request("POST", path, json=json, **kw)

    def put(self, path, json=None):
        return self.request("PUT", path, json=json)

    def delete(self, path):
        return self.request("DELETE", path)


api = ApiClient()