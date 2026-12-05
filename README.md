# Destinos Soñados – Cliente móvil (Flet)

Aplicación cliente en **Flet (Python)** para la API REST v1 de *TourSystem* (Laravel + Sanctum), desplegada en producción. La app **no tiene base de datos propia ni datos quemados**: todo se obtiene y se guarda a través de la API, por lo que lo creado en el móvil se ve en la web y viceversa.

- API: `https://www.toursystem.site/api/v1`
- Objetivo: escritorio, web y (siguiente trabajo) Android/APK.

## Requisitos

- Python 3.14 (probado) y Windows.
- Conexión a internet.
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
| Inicio de sesión | todos | Login contra `POST /login`, token guardado en el dispositivo, sesión persistente y cierre de sesión que revoca el token |
| Destinos | todos | Lista con búsqueda y paginación, detalle con imagen y clima |
| Destinos (CRUD) | admin | Crear, editar, eliminar y subir imagen, con validaciones y confirmaciones |
| Reservas | admin | Lista con filtros (estado, fechas con DatePicker), crear, editar y eliminar |
| Historial | admin | DataTable con columnas ordenables, paginación y filtros de la API |
| Dashboard | admin | Totales, PieChart, BarChart, LineChart y últimas reservas |
| Alertas | admin | Regla de negocio: reservas no canceladas con saldo pendiente que inician en 7 días o menos, con historial de eventos |
| Tema | todos | Claro/oscuro con interruptor, se recuerda al reabrir |

El menú hamburguesa (`NavigationDrawer`) muestra las opciones según el rol devuelto por `/me`.

## Manejo de errores de la API

| Código | Comportamiento |
|---|---|
| 401 | Sesión vencida: vuelve al inicio de sesión |
| 403 | Aviso de falta de permiso; la acción no se ofrece |
| 409 | Aviso: el registro tiene datos asociados y no se puede eliminar |
| 422 | Mensaje de cada campo bajo su control en el formulario |
| 429 | Aviso de demasiados intentos (login: 5 por minuto) |
| Sin conexión / 503 | Aviso con botón **Reintentar**, sin cerrar la app |

## Estructura del proyecto

```
destinos_movil/
├── main.py                  # Punto de entrada, tema, menú y navegación
├── config.py                # URL base, constantes y colores
├── models.py                # Usuario, Destino, Reserva, Pagina
├── validators.py            # Validaciones de texto, número y fecha
├── requirements.txt
├── services/
│   ├── api_client.py        # Cliente HTTP central (URL, token, errores)
│   ├── auth_service.py
│   ├── destinos_service.py
│   ├── reservas_service.py
│   ├── catalogos_service.py
│   └── alertas_service.py   # Regla de negocio y registro de eventos
└── ui/
    ├── components.py        # Controles y utilidades reutilizables
    └── screens/             # Una pantalla por módulo
```

## Dependencias principales

`flet`, `flet-charts` (gráficos) y `httpx` (cliente HTTP). Lista completa en `requirements.txt`.

## Notas

- La URL de la API está definida **solo** en `config.py`.
- Los Dropdown (tipo, país, región, cliente, paquete, método de pago, guía) se cargan desde `GET /catalogos`.
- Los estados de reserva (Confirmada, Pendiente, Cancelada) son opciones fijas porque la API no tiene catálogo de estados.
- El historial de alertas se guarda en el almacenamiento local del dispositivo (`SharedPreferences`), igual que el token; no hay base de datos local.