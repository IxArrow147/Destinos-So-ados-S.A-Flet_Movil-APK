import asyncio
import flet as ft

from services import auth_service
from services.api_client import api, ApiError, NoAutorizado
from ui.screens import destinos, destino_form
from ui.screens import destinos, destino_form, reservas, reserva_form
from ui.screens import destinos, destino_form, reservas, reserva_form, dashboard
from ui.screens import destinos, destino_form, reservas, reserva_form, dashboard, historial
from ui.screens import destinos, destino_form, reservas, reserva_form, dashboard, historial, alertas
from ui.screens import destinos, destino_form, reservas, reserva_form, dashboard, historial, alertas, destino_detalle
from ui.components import alternar_tema
from ui.components import alternar_tema, avisar, abrir_dialogo, cerrar_dialogo
import local_db
from services import auth_service, sync_service, catalogos_service

async def _ejecutar(resultado):
    """Algunas acciones de Flet son síncronas y otras async según la versión."""
    if asyncio.iscoroutine(resultado):
        await resultado


async def main(page: ft.Page):
    prefs = ft.SharedPreferences()
    page.services.append(prefs)
    picker = ft.FilePicker()
    page.services.append(picker)
    sesion = {"correo": None, "tareas": []}
    reautenticando = {"activo": False}

    page.title = "Destinos Soñados"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT
    guardado = await prefs.get("tema")
    if guardado == "dark":
        page.theme_mode = ft.ThemeMode.DARK

    # ---------------- Login ----------------
    async def mostrar_login(mensaje: str | None = None):
        page.appbar = None 
        page.floating_action_button = None
        page.drawer = None
        email = ft.TextField(label="Correo", keyboard_type=ft.KeyboardType.EMAIL)
        clave = ft.TextField(label="Contraseña", password=True, can_reveal_password=True)
        error = ft.Text(mensaje or "", color=ft.Colors.RED)
        cargando = ft.ProgressRing(visible=False)

        async def entrar(e):
            error.value = ""
            if not email.value or not clave.value:
                error.value = "Escribe tu correo y tu contraseña."
                page.update()
                return
            cargando.visible = True
            page.update()
            try:
                u = await asyncio.to_thread(auth_service.login, email.value.strip(), clave.value)
                await prefs.set("token", api.token)
                await mostrar_app(u)
                return
            except ApiError as ex:
                error.value = ex.message
                if ex.status == 422:
                    error.value = " ".join(m for lst in ex.errors.values() for m in lst) or ex.message
            cargando.visible = False
            page.update()

        page.controls.clear()
        page.add(ft.SafeArea(ft.Column(
            [ft.Icon(ft.Icons.TRAVEL_EXPLORE, size=64),
             ft.Text("Destinos Soñados", size=24, weight=ft.FontWeight.BOLD),
             email, clave, error, cargando,
             ft.Button("Iniciar sesión", icon=ft.Icons.LOGIN, on_click=entrar)],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16)))
        page.update()

    async def cerrar_sesion(vencida: bool = False):
        for t in sesion["tareas"]:
            t.cancel()
        sesion["tareas"] = []
        if not vencida:
            await asyncio.to_thread(auth_service.logout)  # revoca el token en el servidor
        api.token = None
        # Datos locales del usuario (el tema es una preferencia del equipo y se conserva)
        await prefs.remove("token")
        await prefs.remove("eventos_alerta")
        local_db.borrar_todo()
        catalogos_service.limpiar()
        await mostrar_login("Tu sesión venció. Inicia sesión de nuevo." if vencida else None)

    async def sesion_vencida():
        # Varias llamadas pueden fallar a la vez: solo se abre un diálogo.
        if reautenticando["activo"]:
            return
        reautenticando["activo"] = True
        api.token = None

        correo = ft.TextField(label="Correo", value=sesion["correo"] or "", read_only=True)
        clave = ft.TextField(label="Contraseña", password=True,
                             can_reveal_password=True, autofocus=True)
        error = ft.Text("", color=ft.Colors.RED)
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Tu sesión venció"),
            content=ft.Column([
                ft.Text("Escribe tu contraseña para continuar. "
                        "No perderás lo que estás haciendo."),
                correo, clave, error], tight=True, width=400))

        async def continuar(e):
            if not clave.value:
                error.value = "Escribe tu contraseña."
                page.update()
                return
            try:
                await asyncio.to_thread(auth_service.login, correo.value, clave.value)
            except ApiError as ex:
                error.value = ex.message
                page.update()
                return
            await prefs.set("token", api.token)
            cerrar_dialogo(page, dlg)
            reautenticando["activo"] = False
            avisar(page, "Sesión renovada. Repite la acción que estabas haciendo.")

        async def ir_login(e):
            cerrar_dialogo(page, dlg)
            reautenticando["activo"] = False
            await cerrar_sesion(vencida=True)

        dlg.actions = [
            ft.TextButton("Ir al inicio de sesión", on_click=ir_login),
            ft.Button("Continuar", on_click=continuar),
        ]
        abrir_dialogo(page, dlg)

    # ---------------- App con menú ----------------
    async def mostrar_app(u):
        # Opciones según el rol: el usuario normal solo ve Destinos.
        sesion["correo"] = u.email
        opciones = [("destinos", "Destinos", ft.Icons.PLACE)]
        if u.es_admin:
            opciones += [("reservas", "Reservas", ft.Icons.CONFIRMATION_NUMBER),
                         ("historial", "Historial", ft.Icons.HISTORY),
                         ("dashboard", "Dashboard", ft.Icons.DASHBOARD),
                         ("alertas", "Alertas", ft.Icons.NOTIFICATIONS_ACTIVE)]
        opciones.append(("salir", "Cerrar sesión", ft.Icons.LOGOUT))

        contenido = ft.Container(expand=True, padding=10)
        titulo = ft.Text("Destinos")

        async def mostrar_destinos():
            titulo.value = "Destinos"
            ctrl, cargar = destinos.construir(page, u.es_admin, sesion_vencida, abrir_form, abrir_detalle)
            contenido.content = ctrl
            page.floating_action_button = (
                ft.FloatingActionButton(icon=ft.Icons.ADD, on_click=nuevo_destino)
                if u.es_admin else None)
            page.update()
            await cargar()

        async def nuevo_destino(e):
            await abrir_form(None)

        async def abrir_form(destino):
            titulo.value = "Editar destino" if destino else "Nuevo destino"
            page.floating_action_button = None
            ctrl, iniciar = destino_form.construir(
                page, destino, volver=mostrar_destinos, on_sesion_vencida=sesion_vencida)
            contenido.content = ctrl
            page.update()
            await iniciar()

        async def mostrar_reservas():
            titulo.value = "Reservas"
            ctrl, cargar = reservas.construir(page, sesion_vencida, abrir_form_reserva)
            contenido.content = ctrl
            page.floating_action_button = ft.FloatingActionButton(
                icon=ft.Icons.ADD, on_click=nueva_reserva)
            page.update()
            await cargar()

        async def mostrar_historial():
            titulo.value = "Historial"
            page.floating_action_button = None
            ctrl, cargar = historial.construir(page, sesion_vencida, abrir_form_reserva_h)
            contenido.content = ctrl
            page.update()
            await cargar()

        async def mostrar_alertas():
            titulo.value = "Alertas"
            page.floating_action_button = None
            ctrl, cargar = alertas.construir(page, prefs, sesion_vencida)
            contenido.content = ctrl
            page.update()
            await cargar()

        async def abrir_form_reserva_h(reserva):
            titulo.value = "Editar reserva"
            page.floating_action_button = None
            ctrl, iniciar = reserva_form.construir(
                page, reserva, volver=mostrar_historial, on_sesion_vencida=sesion_vencida)
            contenido.content = ctrl
            page.update()
            await iniciar()

        async def abrir_detalle(destino):
            titulo.value = "Detalle"
            page.floating_action_button = None
            ctrl, cargar = destino_detalle.construir(
                page, destino, volver=mostrar_destinos,
                on_sesion_vencida=sesion_vencida, es_admin=u.es_admin, picker=picker)
            contenido.content = ctrl
            page.update()
            await cargar()

        async def mostrar_dashboard():
            titulo.value = "Dashboard"
            page.floating_action_button = None
            ctrl, cargar = dashboard.construir(page, sesion_vencida)
            contenido.content = ctrl
            page.update()
            await cargar()

        async def nueva_reserva(e):
            await abrir_form_reserva(None)

        async def abrir_form_reserva(reserva):
            titulo.value = "Editar reserva" if reserva else "Nueva reserva"
            page.floating_action_button = None
            ctrl, iniciar = reserva_form.construir(
                page, reserva, volver=mostrar_reservas, on_sesion_vencida=sesion_vencida)
            contenido.content = ctrl
            page.update()
            await iniciar()

        async def ir_a(clave: str):
            if clave == "salir":
                await cerrar_sesion()
                return
            if clave == "destinos":
                await mostrar_destinos()
                return
            if clave == "reservas" and u.es_admin:
                await mostrar_reservas()
                return
            if clave == "historial" and u.es_admin:
                await mostrar_historial()
                return
            if clave == "dashboard" and u.es_admin:
                await mostrar_dashboard()
                return
            if clave == "alertas" and u.es_admin:
                await mostrar_alertas()
                return

        async def al_cambiar(e):
            clave = opciones[e.control.selected_index][0]
            if hasattr(page, "close_drawer"):
                await _ejecutar(page.close_drawer())
            await ir_a(clave)

        page.drawer = ft.NavigationDrawer(
            selected_index=0,
            on_change=al_cambiar,
            controls=[
                ft.Container(ft.Text(f"{u.name}\n{u.email}", weight=ft.FontWeight.BOLD),
                             padding=20),
                *[ft.NavigationDrawerDestination(label=n, icon=i) for _, n, i in opciones],
            ],
        )

        async def abrir_menu(e):
            await _ejecutar(page.show_drawer())

        async def abrir_menu(e):
            await _ejecutar(page.show_drawer())

        async def cambiar_tema(e):
            oscuro = alternar_tema(page)
            e.control.icon = ft.Icons.LIGHT_MODE if oscuro else ft.Icons.DARK_MODE
            await prefs.set("tema", "dark" if oscuro else "light")
            page.update()

        icono_tema = ft.Icons.LIGHT_MODE if page.theme_mode == ft.ThemeMode.DARK else ft.Icons.DARK_MODE

        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.MENU, on_click=abrir_menu),
            title=titulo,
            actions=[ft.IconButton(icono_tema, tooltip="Tema claro/oscuro", on_click=cambiar_tema)])

        barra = ft.Container(padding=8)

        def pintar_estado():
            sync = local_db.ultima_sync() or "—"
            if api.en_linea:
                barra.bgcolor = ft.Colors.GREEN_200
                icono, texto = ft.Icons.CLOUD_DONE, f"En línea · Última sincronización: {sync}"
            else:
                barra.bgcolor = ft.Colors.ORANGE_200
                icono = ft.Icons.CLOUD_OFF
                texto = f"Sin conexión · datos guardados · Última sincronización: {sync}"
            barra.content = ft.Row([
                ft.Icon(icono, color=ft.Colors.BLACK, size=18),
                ft.Text(texto, color=ft.Colors.BLACK, size=13, expand=True)])
            page.update()

        async def sincronizar_fondo(avisar_ok: bool = False):
            try:
                await asyncio.to_thread(sync_service.sincronizar, u.es_admin)
            except NoAutorizado:
                await sesion_vencida()
                return
            except ApiError:
                return
            if avisar_ok:
                avisar(page, "Conexión recuperada. Copia local actualizada.")

        async def vigilar():
            """Refresca el indicador y, sin conexión, reintenta cada ~8 s."""
            visto, ciclo = None, 0
            try:
                while True:
                    await asyncio.sleep(2)
                    ciclo += 1
                    if not api.en_linea and ciclo % 4 == 0:
                        try:
                            await asyncio.to_thread(api.get, "/me")  # prueba de conexión
                        except NoAutorizado:
                            await sesion_vencida()
                        except ApiError:
                            pass
                        if api.en_linea:
                            await sincronizar_fondo(avisar_ok=True)
                    actual = (api.en_linea, local_db.ultima_sync())
                    if actual != visto:
                        visto = actual
                        pintar_estado()
            except Exception:
                pass
        page.controls.clear()
        page.add(ft.SafeArea(ft.Column([barra, contenido], expand=True), expand=True))
        for t in sesion["tareas"]:
            t.cancel()
        sesion["tareas"] = [asyncio.create_task(sincronizar_fondo()),
                            asyncio.create_task(vigilar())]
        pintar_estado()
        await ir_a("destinos")

    # ---------------- Arranque ----------------
    token = await prefs.get("token")
    if token:
        api.token = token
        try:
            await mostrar_app(await asyncio.to_thread(auth_service.me))
            return
        except NoAutorizado:
            await cerrar_sesion(vencida=True)
            return
        except ApiError as ex:
            await mostrar_login(ex.message)
            return
    await mostrar_login()


ft.run(main)