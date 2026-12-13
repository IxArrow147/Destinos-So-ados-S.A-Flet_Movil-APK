import flet as ft
import asyncio
from datetime import datetime


def bloque_error(texto: str, on_reintentar) -> ft.Control:
    """Mensaje de error con botón Reintentar (sin conexión, 5xx, etc.)."""
    return ft.Column(
        [ft.Icon(ft.Icons.CLOUD_OFF, size=48, color=ft.Colors.RED),
         ft.Text(texto, text_align=ft.TextAlign.CENTER),
         ft.Button("Reintentar", icon=ft.Icons.REFRESH, on_click=on_reintentar)],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )


def pantalla_pendiente(titulo: str) -> ft.Control:
    return ft.Container(
        ft.Text(f"{titulo}: próximamente", size=18),
        alignment=ft.Alignment.CENTER, expand=True)

def opcion(key, texto):
    """Opción de Dropdown, tolerante a cambios de nombre entre versiones."""
    cls = getattr(ft, "DropdownOption", None)
    if cls is None:
        return ft.dropdown.Option(key=str(key), text=texto)
    return cls(key=str(key), text=texto)


def _abrir(page, dlg):
    if hasattr(page, "show_dialog"):
        page.show_dialog(dlg)
    else:
        page.open(dlg)


def _cerrar(page, dlg):
    if hasattr(page, "pop_dialog"):
        page.pop_dialog()
    else:
        page.close(dlg)


def avisar(page, texto: str, error: bool = False):
    snack = ft.SnackBar(
        ft.Text(texto),
        bgcolor=ft.Colors.RED_700 if error else ft.Colors.GREEN_700)
    _abrir(page, snack)


async def confirmar(page, titulo: str, mensaje: str) -> bool:
    """Diálogo de confirmación. Devuelve True si el usuario acepta."""
    fut = asyncio.get_running_loop().create_future()
    dlg = ft.AlertDialog(modal=True, title=ft.Text(titulo), content=ft.Text(mensaje))

    def responder(valor):
        _cerrar(page, dlg)
        if not fut.done():
            fut.set_result(valor)

    dlg.actions = [
        ft.TextButton("Cancelar", on_click=lambda e: responder(False)),
        ft.TextButton("Confirmar", on_click=lambda e: responder(True)),
    ]
    _abrir(page, dlg)
    return await fut

COLOR_ESTADO = {
    "Confirmada": ft.Colors.GREEN,
    "Pendiente": ft.Colors.ORANGE,
    "Cancelada": ft.Colors.RED,
}


def color_estado(estado):
    return COLOR_ESTADO.get(estado, ft.Colors.GREY)


def campo_fecha(page, etiqueta: str, valor: str = "", limpiable: bool = False):
    """Campo de fecha de solo lectura: solo se llena con el DatePicker."""
    texto = ft.TextField(label=etiqueta, value=valor or "", read_only=True,
                         expand=True, hint_text="AAAA-MM-DD")

    def elegido(e):
        f = e.control.value
        if f:
            texto.value = f.strftime("%Y-%m-%d")
            texto.error_text = None
            texto.update()

    def abrir(e):
        dp = ft.DatePicker(first_date=datetime(2000, 1, 1),
                           last_date=datetime(2100, 12, 31),
                           on_change=elegido)
        if texto.value:
            try:
                dp.value = datetime.strptime(texto.value, "%Y-%m-%d")
            except ValueError:
                pass
        _abrir(page, dp)

    def limpiar(e):
        texto.value = ""
        texto.update()

    botones = [ft.IconButton(ft.Icons.CALENDAR_MONTH, tooltip="Elegir fecha", on_click=abrir)]
    if limpiable:
        botones.append(ft.IconButton(ft.Icons.CLOSE, tooltip="Quitar", on_click=limpiar))
    return texto, ft.Row([texto, *botones])

def alternar_tema(page):
    """Cambia entre claro y oscuro."""
    oscuro = page.theme_mode == ft.ThemeMode.DARK
    page.theme_mode = ft.ThemeMode.LIGHT if oscuro else ft.ThemeMode.DARK
    page.update()
    return page.theme_mode == ft.ThemeMode.DARK

abrir_dialogo = _abrir
cerrar_dialogo = _cerrar