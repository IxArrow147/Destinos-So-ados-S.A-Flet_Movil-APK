import flet as ft
import asyncio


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