import asyncio
import flet as ft

from services import destinos_service
from services.api_client import ApiError, NoAutorizado, SinPermiso
from ui.components import bloque_error, avisar, confirmar


def construir(page, es_admin, on_sesion_vencida, on_editar, on_ver):
    """Devuelve (control, cargar). main llama a `await cargar()` tras mostrarlo."""
    estado = {"pagina": 1, "ultima": 1}
    lista = ft.ListView(expand=True, spacing=8)
    resumen = ft.Text("")
    cargando = ft.ProgressRing(visible=False, width=20, height=20)
    buscar = ft.TextField(label="Buscar por nombre o código",
                          prefix_icon=ft.Icons.SEARCH, expand=True)
    btn_ant = ft.IconButton(ft.Icons.CHEVRON_LEFT, disabled=True)
    btn_sig = ft.IconButton(ft.Icons.CHEVRON_RIGHT, disabled=True)

    def hacer_editar(d):
        async def h(e):
            await on_editar(d)
        return h

    def hacer_eliminar(d):
        async def h(e):
            if not await confirmar(page, "Eliminar destino",
                                   f"¿Eliminar «{d.nombre}»? Esta acción no se puede deshacer."):
                return
            try:
                await asyncio.to_thread(destinos_service.eliminar, d.id)
            except NoAutorizado:
                await on_sesion_vencida()
                return
            except SinPermiso as ex:
                avisar(page, ex.message, error=True)
                return
            except ApiError as ex:
                # 409: el destino tiene registros asociados.
                avisar(page, ex.message, error=True)
                return
            avisar(page, "Destino eliminado.")
            await cargar()
        return h

    def tarjeta(d):
        acciones = []
        if es_admin:
            acciones = [
                ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=hacer_editar(d)),
                ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar",
                              icon_color=ft.Colors.RED, on_click=hacer_eliminar(d)),
            ]
        async def ver(e, d=d):
            await on_ver(d)

        return ft.Card(ft.ListTile(
            leading=ft.Icon(ft.Icons.PLACE),
            title=ft.Text(d.nombre),
            subtitle=ft.Text(f"{d.region}, {d.pais} · {d.tipo}"),
            trailing=ft.Row([ft.Text(f"★ {d.nivel_popularidad}" if d.nivel_popularidad else ""),
                             *acciones], tight=True),
            on_click=ver,
        ))

    async def cargar():
        cargando.visible = True
        lista.controls.clear()
        page.update()
        try:
            p = await asyncio.to_thread(
                destinos_service.listar,
                page=estado["pagina"], q=buscar.value.strip() or None)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await cargar()
            lista.controls.append(bloque_error(ex.message, reintentar))
            cargando.visible = False
            page.update()
            return

        estado["ultima"] = p.ultima
        lista.controls.extend(tarjeta(d) for d in p.items)
        if not p.items:
            lista.controls.append(ft.Text("No se encontraron destinos."))
        resumen.value = f"Página {p.pagina} de {p.ultima} · {p.total} destinos"
        btn_ant.disabled = p.pagina <= 1
        btn_sig.disabled = p.pagina >= p.ultima
        cargando.visible = False
        page.update()

    async def buscar_click(e):
        estado["pagina"] = 1
        await cargar()

    async def anterior(e):
        estado["pagina"] -= 1
        await cargar()

    async def siguiente(e):
        estado["pagina"] += 1
        await cargar()

    buscar.on_submit = buscar_click
    btn_ant.on_click = anterior
    btn_sig.on_click = siguiente

    control = ft.Column([
        ft.Row([buscar, ft.IconButton(ft.Icons.SEARCH, on_click=buscar_click)]),
        ft.Row([btn_ant, resumen, btn_sig, cargando],
               alignment=ft.MainAxisAlignment.CENTER),
        lista,
    ], expand=True)
    return control, cargar