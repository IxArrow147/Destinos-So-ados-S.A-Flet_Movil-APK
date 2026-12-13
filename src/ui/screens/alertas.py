import asyncio
import flet as ft

from services import reservas_service, alertas_service
from services.api_client import ApiError, NoAutorizado
from ui.components import bloque_error


def construir(page, prefs, on_sesion_vencida):
    """Devuelve (control, cargar). Muestra alertas activas e historial de eventos."""
    cuerpo = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=10)

    async def cargar():
        cuerpo.controls = [ft.ProgressRing()]
        page.update()
        try:
            todas = await asyncio.to_thread(reservas_service.listar_todas)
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
        hist = alertas_service.de_json(await prefs.get(alertas_service.CLAVE))
        hist, _ = alertas_service.registrar_nuevos(activas, hist)
        await prefs.set(alertas_service.CLAVE, alertas_service.a_json(hist))

        async def limpiar(e):
            await prefs.remove(alertas_service.CLAVE)
            await cargar()

        t = lambda s: ft.Text(s, size=16, weight=ft.FontWeight.BOLD)
        cuerpo.controls = [
            t(f"Alertas activas ({len(activas)})"),
            *([ft.Text("Sin alertas: ninguna reserva con saldo pendiente empieza pronto.")]
              if not activas else
              [ft.Card(ft.ListTile(
                  leading=ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.RED if a["dias"] <= 2 else ft.Colors.ORANGE),
                  title=ft.Text(f"{a['numero']} · {a['cliente']}"),
                  subtitle=ft.Text(f"Inicia {a['inicio']} ({'hoy' if a['dias'] == 0 else 'en ' + str(a['dias']) + ' d'}) · "
                                   f"Saldo ${a['saldo']:,.0f}"))) for a in activas]),
            ft.Divider(),
            ft.Row([t(f"Historial de eventos ({len(hist)})"),
                    ft.TextButton("Limpiar", icon=ft.Icons.DELETE_SWEEP, on_click=limpiar)],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            *([ft.Text("Aún no se ha registrado ningún evento.")] if not hist else
              [ft.ListTile(leading=ft.Icon(ft.Icons.HISTORY),
                           title=ft.Text(f"{e['numero']} · {e['cliente']}"),
                           subtitle=ft.Text(f"Detectado {e['detectado']} · inicio {e['inicio']} · saldo ${e['saldo']:,.0f}"))
               for e in hist]),
        ]
        page.update()

    return cuerpo, cargar