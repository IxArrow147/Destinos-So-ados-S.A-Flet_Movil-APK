# Destinos Soñados – Cliente móvil (Flet)

Aplicación cliente en **Flet (Python)** para la API REST de *TourSystem* (Laravel + Sanctum), desplegada en producción. Los datos viven en el servidor: lo creado en el móvil se ve en la web y viceversa. La app guarda además una **copia local de lectura en SQLite** para seguir mostrando datos cuando no hay conexión.

- API v1 (la que usa la app): `https://www.toursystem.site/api/v1`
- API v2 (reporte PDF): `https://www.toursystem.site/api/v2`
- Objetivo: escritorio, web y Android (APK).

## Requisitos

- Python 3.14 (probado) y Windows.
- Conexión a internet para sincronizar.
- Un usuario válido en la API (rol `admin` o `user`).

## Instalación y ejecución

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

> Ejecuta siempre desde la raíz del proyecto, con el entorno virtual activo (debe verse `(venv)` en la terminal).

## Funcionalidades

| Módulo | Rol | Descripción |
|---|---|---|
| Inicio de sesión | todos | Login contra `POST /login`, token guardado en el dispositivo y sesión persistente |
| Cierre de sesión | todos | Revoca el token en el servidor y borra los datos locales del usuario (token, alertas y copia SQLite) |
| Destinos | todos | Lista con búsqueda y paginación, detalle con imagen y clima |
| Destinos (CRUD) | admin | Crear, editar, eliminar y subir imagen, con validaciones y confirmaciones |
| Reservas | admin | Lista con filtros (estado, fechas con DatePicker), crear, editar y eliminar |
| Historial | admin | DataTable con columnas ordenables, paginación, filtros y exportación a Excel y PDF |
| Dashboard | admin | Totales, PieChart, BarChart, LineChart y últimas reservas |
| Alertas | admin | Reservas no canceladas con saldo pendiente que inician en 7 días o menos, con historial de eventos |
| Tema | todos | Claro/oscuro con interruptor, se recuerda al reabrir |

El menú hamburguesa (`NavigationDrawer`) muestra las opciones según el rol devuelto por `/me`.

## Modo sin conexión (SQLite)

La app guarda en `cache_local.db` una copia de las respuestas GET que descarga de la API.

- **Sin conexión:** las pantallas muestran los datos guardados en lugar de fallar.
- **Indicador:** una barra superior indica **En línea** (verde) o **Sin conexión** (naranja), junto con la **fecha de la última sincronización**.
- **Sincronización:** al iniciar sesión se descargan en segundo plano destinos, catálogos, reservas y resumen. Sin conexión, la app comprueba la conexión cada pocos segundos y, al recuperarla, actualiza la copia local y lo avisa.
- **Alcance:** solo hay copia de lo ya consultado o sincronizado. Una búsqueda con filtros nuevos, el detalle de un destino que nunca se abrió o su clima no están disponibles sin conexión.
- **Escritura:** crear, editar y eliminar requieren conexión; sin ella se muestra un aviso. No hay cola de pendientes, por lo tanto **no existen conflictos** entre cambios locales y cambios hechos en la web: la app nunca guarda cambios que no haya confirmado el servidor.
- **Privacidad:** al cerrar sesión se borra toda la copia local.

> Esta base SQLite es solo un caché de lectura de lo que ya entregó la API. No es una réplica de la base de datos del servidor ni contiene datos propios de la app.

## Manejo de sesión

- **Token vencido (401):** aparece un diálogo para escribir de nuevo la contraseña, sin cerrar la app ni perder lo que estaba en pantalla (por ejemplo un formulario a medio llenar). También ofrece ir al inicio de sesión.
- **Cierre de sesión:** llama a `POST /logout` y limpia los datos locales.

## Exportación y reportes

Desde el **Historial** (botones de Excel y PDF), respetando los filtros activos: número de reserva, estado, cliente y rango de fechas.

| Formato | Cómo se genera | Contenido |
|---|---|---|
| Excel (.xlsx) | En la app con `openpyxl` | Hoja *Historial* (con totales y filtros) y hoja *Resumen* (indicadores, reservas por estado y filtros aplicados) |
| PDF | En Laravel, endpoint `GET /api/v2/reservas/reporte` | Reporte con filtros, tabla con color por estado y totales |

El PDF se genera en el servidor porque las librerías de PDF con código nativo pueden no funcionar en Android. La app solo descarga el archivo con su token. Los archivos se guardan en la carpeta **Descargas**.

Sin conexión, el Excel se genera con la última copia sincronizada; el PDF requiere conexión.

## API v2

La app sigue usando la **v1, que no cambió**. La v2 agrega:

| Endpoint | Cambio de contrato respecto a la v1 |
|---|---|
| `GET /api/v2/reservas` | Respuesta reestructurada (`periodo`, `personas`, `montos`), paginación en `paginacion` (con `hay_mas`) en vez de `links` y `meta`, y filtro nuevo `con_saldo` |
| `GET /api/v2/reservas/reporte` | Endpoint nuevo que devuelve un PDF filtrable por estado, cliente y fechas |

Ambas versiones usan el mismo token Bearer y son solo para administradores. Documentación en Scramble, una por versión: `/docs/api` (v1) y `/docs/v2` (v2). La carpeta `V2` está en la colección de Bruno.

## Manejo de errores de la API

| Código | Comportamiento |
|---|---|
| 401 | Diálogo de sesión vencida (reautenticar sin perder la pantalla) |
| 403 | Aviso de falta de permiso; la acción no se ofrece |
| 404 | Aviso con el mensaje del servidor (por ejemplo, reporte sin resultados) |
| 409 | Aviso: el registro tiene datos asociados y no se puede eliminar |
| 422 | Mensaje de cada campo bajo su control en el formulario |
| 429 | Aviso de demasiados intentos (login: 5 por minuto) |
| Sin conexión / 503 | Se muestran los datos guardados cuando existen; si no, aviso con botón **Reintentar**, sin cerrar la app |

## Estructura del proyecto

```
destinos_movil/
├── main.py                  # Punto de entrada, tema, menú, sesión y sincronización
├── config.py                # URLs de la API, constantes y colores
├── local_db.py              # Copia local de lectura en SQLite
├── models.py                # Usuario, Destino, Reserva, Pagina
├── validators.py            # Validaciones de texto, número y fecha
├── requirements.txt
├── services/
│   ├── api_client.py        # Cliente HTTP central (URL, token, errores, copia local)
│   ├── auth_service.py
│   ├── destinos_service.py
│   ├── reservas_service.py
│   ├── catalogos_service.py
│   ├── alertas_service.py   # Regla de negocio y registro de eventos
│   ├── sync_service.py      # Sincronización de la copia local
│   └── export_service.py    # Exportación a Excel y descarga del PDF
└── ui/
    ├── components.py        # Controles y utilidades reutilizables
    └── screens/             # Una pantalla por módulo
```

## Dependencias principales

`flet`, `flet-charts` (gráficos), `httpx` (cliente HTTP) y `openpyxl` (Excel). Lista completa en `requirements.txt`.

## Notas

- Las URL de la API están definidas **solo** en `config.py`.
- Los Dropdown (tipo, país, región, cliente, paquete, método de pago, guía) se cargan desde `GET /catalogos`.
- Los estados de reserva (Confirmada, Pendiente, Cancelada) son opciones fijas porque la API no tiene catálogo de estados.
- El historial de alertas se guarda en `SharedPreferences`, igual que el token. La base SQLite es un caché de lectura y no se usa para datos propios.
- `cache_local.db` está en `.gitignore`.
- Generación del APK (`flet build apk`): pendiente.