import asyncio
import flet as ft

import config
from services import reservas_service, catalogos_service, export_service
from services.api_client import ApiError, NoAutorizado, SinPermiso
from ui.components import (bloque_error, opcion, avisar, confirmar,
                           campo_fecha, color_estado)


COLUMNAS = [
    ("numero_reserva", "N°", False),
    ("cliente", "Cliente", False),
    ("paquete", "Paquete", False),
    ("fecha_inicio", "Inicio", False),
    ("precio_total", "Total", True),
    ("saldo_pendiente", "Saldo", True),
    ("estado", "Estado", False),
]


def construir(page, on_sesion_vencida, on_editar):
    """Devuelve (control, cargar)."""
    est = {"pagina": 1, "ultima": 1, "items": [], "orden": "fecha_inicio", "asc": False}
    tabla = ft.DataTable(columns=[], rows=[], column_spacing=18)
    contenedor = ft.Row([tabla], scroll=ft.ScrollMode.AUTO)
    resumen = ft.Text("")
    cargando = ft.ProgressRing(visible=False, width=20, height=20)
    buscar = ft.TextField(label="N° de reserva", prefix_icon=ft.Icons.SEARCH, expand=True)
    filtro_estado = ft.Dropdown(
        label="Estado", value="todos",
        options=[opcion("todos", "Todos")] + [opcion(e, e) for e in config.ESTADOS_RESERVA])
    filtro_cliente = ft.Dropdown(label="Cliente", value="todos",
                                 options=[opcion("todos", "Todos")])
    desde, fila_desde = campo_fecha(page, "Desde", limpiable=True)
    hasta, fila_hasta = campo_fecha(page, "Hasta", limpiable=True)
    filtros = ft.Column([filtro_estado, filtro_cliente, fila_desde, fila_hasta], visible=False)
    filtros = ft.Column([filtro_estado, fila_desde, fila_hasta], visible=False)
    btn_ant = ft.IconButton(ft.Icons.CHEVRON_LEFT, disabled=True)
    btn_sig = ft.IconButton(ft.Icons.CHEVRON_RIGHT, disabled=True)
    area_error = ft.Column()


    def ordenar(campo):
        def h(e):
            if est["orden"] == campo:
                est["asc"] = not est["asc"]
            else:
                est["orden"], est["asc"] = campo, True
            pintar()
            page.update()
        return h

    def _columnas():
        return [
            ft.DataColumn(ft.Text(t), numeric=num, on_sort=ordenar(campo))
            for campo, t, num in COLUMNAS
        ] + [ft.DataColumn(ft.Text("Acciones"))]

    tabla = ft.DataTable(columns=_columnas(), rows=[], column_spacing=18)
    contenedor = ft.Row([tabla], scroll=ft.ScrollMode.AUTO)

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

    def pintar():
        orden = est["orden"]
        idx = next(i for i, c in enumerate(COLUMNAS) if c[0] == orden)
        tabla.sort_column_index = idx
        tabla.sort_ascending = est["asc"]
        tabla.columns = _columnas()
        items = sorted(est["items"], key=lambda r: (getattr(r, orden) is None, getattr(r, orden)),
                       reverse=not est["asc"])
        tabla.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(r.numero_reserva)),
                ft.DataCell(ft.Text(r.cliente)),
                ft.DataCell(ft.Text(r.paquete)),
                ft.DataCell(ft.Text(r.fecha_inicio)),
                ft.DataCell(ft.Text(f"${r.precio_total:,.0f}")),
                ft.DataCell(ft.Text(f"${r.saldo_pendiente:,.0f}")),
                ft.DataCell(ft.Text(r.estado or "—", color=color_estado(r.estado),
                                    weight=ft.FontWeight.BOLD)),
                ft.DataCell(ft.Row([
                    ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=hacer_editar(r)),
                    ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar",
                                  icon_color=ft.Colors.RED, on_click=hacer_eliminar(r)),
                ], tight=True)),
            ]) for r in items
        ]

    def filtros_actuales() -> dict:
        return {
            "q": buscar.value.strip() or None,
            "estado": None if filtro_estado.value in (None, "todos") else filtro_estado.value,
            "id_cliente": None if filtro_cliente.value in (None, "todos") else int(filtro_cliente.value),
            "fecha_desde": desde.value or None,
            "fecha_hasta": hasta.value or None,
        }

    def exportador(funcion, nombre):
        async def h(e):
            if desde.value and hasta.value and desde.value > hasta.value:
                avisar(page, "La fecha 'Desde' no puede ser mayor que 'Hasta'.", error=True)
                return
            cargando.visible = True
            page.update()
            try:
                ruta = await asyncio.to_thread(funcion, filtros_actuales())
            except NoAutorizado:
                await on_sesion_vencida()
                return
            except (SinPermiso, ApiError) as ex:
                avisar(page, ex.message, error=True)
            except OSError:
                avisar(page, "No se pudo guardar el archivo. Si está abierto, ciérralo.", error=True)
            else:
                if ruta is None:
                    avisar(page, "No hay reservas con esos filtros para exportar.", error=True)
                else:
                    avisar(page, f"{nombre} guardado en: {ruta}")
            cargando.visible = False
            page.update()
        return h
    
    exportar_excel = exportador(export_service.exportar_excel, "Excel")
    exportar_pdf = exportador(export_service.exportar_pdf, "PDF")
            
    async def cargar():
        if desde.value and hasta.value and desde.value > hasta.value:
            avisar(page, "La fecha 'Desde' no puede ser mayor que 'Hasta'.", error=True)
            return
        if not est.get("cat"):
            try:
                cat = await asyncio.to_thread(catalogos_service.cargar)
                filtro_cliente.options = [opcion("todos", "Todos")] + [
                    opcion(c["id"], c["nombre"]) for c in cat["clientes"]]
                est["cat"] = True
            except NoAutorizado:
                await on_sesion_vencida()
                return
            except ApiError:
                pass  # el filtro de cliente queda solo con "Todos"
        cargando.visible = True
        area_error.controls.clear()
        page.update()
        try:
            p = await asyncio.to_thread(
                reservas_service.listar,
                page=est["pagina"],
                q=buscar.value.strip() or None,
                estado=None if filtro_estado.value in (None, "todos") else filtro_estado.value,
                id_cliente=None if filtro_cliente.value in (None, "todos") else int(filtro_cliente.value),
                fecha_desde=desde.value or None,
                fecha_hasta=hasta.value or None)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await cargar()
            area_error.controls.append(bloque_error(ex.message, reintentar))
            cargando.visible = False
            page.update()
            return

        est["ultima"], est["items"] = p.ultima, p.items
        pintar()
        resumen.value = (f"Página {p.pagina} de {p.ultima} · {p.total} registros"
                         if p.items else "Sin resultados")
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

    def alternar(e):
        filtros.visible = not filtros.visible
        page.update()

    buscar.on_submit = aplicar
    btn_ant.on_click = anterior
    btn_sig.on_click = siguiente

    control = ft.Column([
        ft.Row([buscar,
                ft.IconButton(ft.Icons.FILTER_LIST, tooltip="Filtros", on_click=alternar),
                ft.IconButton(ft.Icons.SEARCH, tooltip="Buscar", on_click=aplicar),
                ft.IconButton(ft.Icons.TABLE_VIEW, tooltip="Exportar a Excel", on_click=exportar_excel),
                ft.IconButton(ft.Icons.PICTURE_AS_PDF, tooltip="Exportar a PDF", on_click=exportar_pdf)]),
        filtros,
        ft.Row([btn_ant, resumen, btn_sig, cargando], alignment=ft.MainAxisAlignment.CENTER),
        area_error,
        ft.Column([contenedor], scroll=ft.ScrollMode.AUTO, expand=True),
    ], expand=True)
    return control, cargar