import asyncio
import flet as ft
import flet_charts as fch
import config

from services import reservas_service
from services.api_client import ApiError, NoAutorizado
from ui.components import bloque_error, color_estado
from services import alertas_service


def agrupar_por_mes(reservas, ultimos=6):
    """Agrupa por mes de fecha_inicio: cantidad, total y abonos."""
    meses = {}
    for r in reservas:
        d = meses.setdefault(r.fecha_inicio[:7], {"n": 0, "total": 0.0, "abonos": 0.0})
        d["n"] += 1
        d["total"] += r.precio_total
        d["abonos"] += r.abonos_realizados
    claves = sorted(meses)[-ultimos:]
    return claves, meses


def _etiqueta_mes(m):  # "2026-12" -> "12/26"
    return f"{m[5:7]}/{m[2:4]}"


def _tarjeta(titulo, valor, icono, color):
    return ft.Card(ft.Container(padding=12, width=170, content=ft.Column([
        ft.Icon(icono, color=color),
        ft.Text(valor, size=20, weight=ft.FontWeight.BOLD),
        ft.Text(titulo, size=12),
    ], spacing=4)))


def construir(page, on_sesion_vencida):
    """Devuelve (control, cargar)."""
    cuerpo = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=16)

    async def cargar():
        cuerpo.controls = [ft.ProgressRing()]
        page.update()
        try:
            resumen, todas, ultimas = await asyncio.gather(
                asyncio.to_thread(reservas_service.resumen),
                asyncio.to_thread(reservas_service.listar_todas),
                asyncio.to_thread(reservas_service.listar, 1, None, None, None, None, None, None, 5),
            )
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await cargar()
            cuerpo.controls = [bloque_error(ex.message, reintentar)]
            page.update()
            return
        
        activas = alertas_service.detectar(todas)
        banner = ft.Container(
            visible=bool(activas), padding=12, border_radius=8,
            bgcolor=ft.Colors.ORANGE_100,
            content=ft.Row([
                ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.ORANGE_800),
                ft.Text(f"{len(activas)} reserva(s) con saldo pendiente inician en "
                        f"{config.DIAS_ALERTA} días o menos. Revisa Alertas en el menú.",
                        color=ft.Colors.BLACK, expand=True)]))
        
        # ---- Tarjetas de totales ----
        tarjetas = ft.Row([
            _tarjeta("Destinos", str(resumen["total_destinos"]), ft.Icons.PLACE, ft.Colors.TEAL),
            _tarjeta("Clientes", str(resumen["total_clientes"]), ft.Icons.PEOPLE, ft.Colors.BLUE),
            _tarjeta("Reservas", str(resumen["total_reservas"]), ft.Icons.CONFIRMATION_NUMBER, ft.Colors.INDIGO),
            _tarjeta("Ingresos esperados", f"${resumen['ingresos_esperados']:,.0f}", ft.Icons.PAYMENTS, ft.Colors.GREEN),
            _tarjeta("Abonos recibidos", f"${resumen['abonos_recibidos']:,.0f}", ft.Icons.SAVINGS, ft.Colors.GREEN_700),
            _tarjeta("Saldo pendiente", f"${resumen['saldo_pendiente']:,.0f}", ft.Icons.PENDING_ACTIONS, ft.Colors.ORANGE),
        ], wrap=True, spacing=8, run_spacing=8)

        # ---- PieChart: reservas por estado ----
        secciones = [
            fch.PieChartSection(
                value=e["total"], title=f"{e['estado']}\n{e['total']}",
                color=color_estado(e["estado"]), radius=80)
            for e in resumen["reservas_por_estado"] if e["total"] > 0
        ]
        pie = ft.Container(height=240, content=fch.PieChart(sections=secciones, sections_space=2))

        # ---- Datos por mes ----
        claves, meses = agrupar_por_mes(todas)
        etiquetas_x = [fch.ChartAxisLabel(value=i, label=ft.Text(_etiqueta_mes(m), size=11))
                       for i, m in enumerate(claves)]
        eje_x = fch.ChartAxis(labels=etiquetas_x, label_size=28)

        # ---- BarChart: total vs abonos por mes ----
        grupos = [
            fch.BarChartGroup(x=i, rods=[
                fch.BarChartRod(from_y=0, to_y=meses[m]["total"], width=14,
                                color=ft.Colors.TEAL, tooltip=f"Total ${meses[m]['total']:,.0f}"),
                fch.BarChartRod(from_y=0, to_y=meses[m]["abonos"], width=14,
                                color=ft.Colors.ORANGE, tooltip=f"Abonos ${meses[m]['abonos']:,.0f}"),
            ])
            for i, m in enumerate(claves)
        ]
        barras = ft.Container(height=260, content=fch.BarChart(
            groups=grupos, bottom_axis=eje_x,
            left_axis=fch.ChartAxis(label_size=48), min_y=0))

        # ---- LineChart: reservas por mes (tendencia) ----
        puntos = [fch.LineChartDataPoint(i, meses[m]["total"]) for i, m in enumerate(claves)]
        linea = ft.Container(height=240, content=fch.LineChart(
            data_series=[fch.LineChartData(points=puntos, stroke_width=3,
                                           color=ft.Colors.INDIGO, curved=True)],
            bottom_axis=eje_x, left_axis=fch.ChartAxis(label_size=48), min_y=0))

        # ---- Últimas reservas ----
        recientes = [
            ft.ListTile(
                leading=ft.Icon(ft.Icons.CONFIRMATION_NUMBER, color=color_estado(r.estado)),
                title=ft.Text(f"{r.numero_reserva} · {r.cliente}"),
                subtitle=ft.Text(f"{r.paquete} · {r.fecha_inicio}"),
                trailing=ft.Text(f"${r.precio_total:,.0f}"))
            for r in ultimas.items
        ]

        def titulo(t):
            return ft.Text(t, size=16, weight=ft.FontWeight.BOLD)

        cuerpo.controls = [
            banner,
            tarjetas,
            titulo("Reservas por estado"), pie,
            titulo("Total vs abonos por mes"), barras,
            titulo("Tendencia de reservas por mes"), linea,
            titulo("Últimas reservas"), *recientes,
        ]
        page.update()

    return cuerpo, cargar