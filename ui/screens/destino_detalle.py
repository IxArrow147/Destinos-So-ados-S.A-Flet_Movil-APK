import asyncio
import flet as ft

from services import destinos_service
from services.api_client import ApiError, NoAutorizado
from ui.components import bloque_error


def _icono_clima(condicion: str):
    c = (condicion or "").lower()
    if "lluvia" in c or "llovizna" in c or "chubasco" in c:
        return ft.Icons.UMBRELLA
    if "tormenta" in c:
        return ft.Icons.THUNDERSTORM
    if "nublado" in c or "niebla" in c:
        return ft.Icons.CLOUD
    if "nieve" in c:
        return ft.Icons.AC_UNIT
    return ft.Icons.WB_SUNNY


def construir(page, destino, volver, on_sesion_vencida):
    """Devuelve (control, cargar). Detalle del destino con su clima actual."""
    zona_clima = ft.Container(padding=8)

    async def cargar():
        zona_clima.content = ft.ProgressRing()
        page.update()
        try:
            data = await asyncio.to_thread(destinos_service.clima, destino.id)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await cargar()
            zona_clima.content = bloque_error(
                f"No se pudo obtener el clima. {ex.message}", reintentar)
            page.update()
            return

        c = data["clima"]
        u = c.get("unidades", {})
        zona_clima.content = ft.Column([
            ft.Row([
                ft.Icon(_icono_clima(c.get("condicion")), size=48, color=ft.Colors.AMBER),
                ft.Column([
                    ft.Text(f"{c['temperatura']}{u.get('temperatura', '°C')}",
                            size=32, weight=ft.FontWeight.BOLD),
                    ft.Text(c.get("condicion") or "—"),
                ], spacing=0),
            ]),
            ft.Text(f"Sensación térmica: {c['sensacion']}{u.get('temperatura', '°C')}"),
            ft.Text(f"Humedad: {c['humedad']}{u.get('humedad', '%')}"),
            ft.Text(f"Viento: {c['viento']} {u.get('viento', 'km/h')}"),
            ft.Text(f"Actualizado: {str(c.get('fecha', '')).replace('T', ' ')}", size=12),
        ], spacing=4)
        page.update()

    async def atras(e):
        await volver()

    def fila(icono, texto):
        return ft.Row([ft.Icon(icono, size=18), ft.Text(texto, expand=True)])

    cuerpo = ft.Column([
        ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=atras),
                ft.Text(destino.nombre, size=22, weight=ft.FontWeight.BOLD, expand=True)]),
        fila(ft.Icons.TAG, f"Código: {destino.codigo}"),
        fila(ft.Icons.PLACE, f"{destino.region}, {destino.pais}"),
        fila(ft.Icons.CATEGORY, f"Tipo: {destino.tipo}"),
        fila(ft.Icons.STAR, f"Popularidad: {destino.nivel_popularidad or '—'}"),
        fila(ft.Icons.WARNING_AMBER, f"Restricciones: {destino.restricciones or 'Ninguna'}"),
        fila(ft.Icons.DESCRIPTION, destino.descripcion or "Sin descripción"),
        ft.Divider(),
        ft.Text("Clima actual", size=16, weight=ft.FontWeight.BOLD),
        ft.Card(zona_clima),
    ], scroll=ft.ScrollMode.AUTO, expand=True, spacing=10)

    return cuerpo, cargar