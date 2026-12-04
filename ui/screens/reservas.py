import asyncio
import flet as ft

import config
from services import reservas_service
from services.api_client import ApiError, NoAutorizado, SinPermiso
from ui.components import (bloque_error, opcion, avisar, confirmar,
                           campo_fecha, color_estado)


def construir(page, on_sesion_vencida, on_editar):
    """Devuelve (control, cargar)."""
    est = {"pagina": 1, "ultima": 1}
    lista = ft.ListView(expand=True, spacing=8)
    resumen = ft.Text("")
    cargando = ft.ProgressRing(visible=False, width=20, height=20)
    buscar = ft.TextField(label="Número de reserva", prefix_icon=ft.Icons.SEARCH, expand=True)
    filtro_estado = ft.Dropdown(
        label="Estado", value="todos",
        options=[opcion("todos", "Todos")] + [opcion(e, e) for e in config.ESTADOS_RESERVA])
    desde, fila_desde = campo_fecha(page, "Desde", limpiable=True)
    hasta, fila_hasta = campo_fecha(page, "Hasta", limpiable=True)
    filtros = ft.Column([filtro_estado, fila_desde, fila_hasta], visible=False)
    btn_ant = ft.IconButton(ft.Icons.CHEVRON_LEFT, disabled=True)
    btn_sig = ft.IconButton(ft.Icons.CHEVRON_RIGHT, disabled=True)

    def hacer_editar(r):
        async def h(e):
            await on_editar(r)
        return h

    def hacer_eliminar(r):
        async def h(e):
            if not await confirmar(page, "Eliminar reserva",
                                   f"¿Eliminar la reserva {r.numero_reserva}? No se puede deshacer."):
                return
            try:
                await asyncio.to_thread(reservas_service.eliminar, r.id)
            except NoAutorizado:
                await on_sesion_vencida()
                return
            except (SinPermiso, ApiError) as ex:
                avisar(page, ex.message, error=True)
                return
            avisar(page, "Reserva eliminada.")
            await cargar()
        return h

    def tarjeta(r):
        return ft.Card(ft.Container(padding=8, content=ft.Column([
            ft.ListTile(
                leading=ft.Icon(ft.Icons.CONFIRMATION_NUMBER, color=color_estado(r.estado)),
                title=ft.Text(f"{r.numero_reserva} · {r.cliente}"),
                subtitle=ft.Text(f"{r.paquete}\n{r.fecha_inicio} → {r.fecha_fin}\n"
                                 f"Total ${r.precio_total:,.0f} · Saldo ${r.saldo_pendiente:,.0f}"),
                is_three_line=True,
            ),
            ft.Row([
                ft.Chip(label=ft.Text(r.estado or "—"), bgcolor=color_estado(r.estado)),
                ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=hacer_editar(r)),
                ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar",
                              icon_color=ft.Colors.RED, on_click=hacer_eliminar(r)),
            ], alignment=ft.MainAxisAlignment.END),
        ])))

    async def cargar():
        if desde.value and hasta.value and desde.value > hasta.value:
            avisar(page, "La fecha 'Desde' no puede ser mayor que 'Hasta'.", error=True)
            return
        cargando.visible = True
        lista.controls.clear()
        page.update()
        try:
            p = await asyncio.to_thread(
                reservas_service.listar,
                page=est["pagina"],
                q=buscar.value.strip() or None,
                estado=None if filtro_estado.value in (None, "todos") else filtro_estado.value,
                fecha_desde=desde.value or None,
                fecha_hasta=hasta.value or None)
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

        est["ultima"] = p.ultima
        lista.controls.extend(tarjeta(r) for r in p.items)
        if not p.items:
            lista.controls.append(ft.Text("No se encontraron reservas."))
        resumen.value = f"Página {p.pagina} de {p.ultima} · {p.total} reservas"
        btn_ant.disabled = p.pagina <= 1
        btn_sig.disabled = p.pagina >= p.ultima
        cargando.visible = False
        page.update()

    async def aplicar(e):
        est["pagina"] = 1
        await cargar()

    async def anterior(e):
        est["pagina"] -= 1
        await cargar()

    async def siguiente(e):
        est["pagina"] += 1
        await cargar()

    def alternar_filtros(e):
        filtros.visible = not filtros.visible
        page.update()

    buscar.on_submit = aplicar
    btn_ant.on_click = anterior
    btn_sig.on_click = siguiente

    control = ft.Column([
        ft.Row([buscar,
                ft.IconButton(ft.Icons.FILTER_LIST, tooltip="Filtros", on_click=alternar_filtros),
                ft.IconButton(ft.Icons.SEARCH, tooltip="Buscar", on_click=aplicar)]),
        filtros,
        ft.Row([btn_ant, resumen, btn_sig, cargando], alignment=ft.MainAxisAlignment.CENTER),
        lista,
    ], expand=True)
    return control, cargar