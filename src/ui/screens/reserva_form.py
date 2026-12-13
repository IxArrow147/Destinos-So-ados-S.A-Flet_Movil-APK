import asyncio
import traceback
import flet as ft

import config
import validators as v
from services import reservas_service, catalogos_service
from services.api_client import ApiError, NoAutorizado, SinPermiso, Validacion
from ui.components import bloque_error, opcion, avisar, confirmar, campo_fecha


def construir(page, reserva, volver, on_sesion_vencida):
    """reserva=None crea; con una Reserva, edita. Devuelve (control, iniciar)."""
    numero = ft.TextField(label="Número de reserva *", max_length=20)
    f_inicio, fila_inicio = campo_fecha(page, "Fecha de inicio *")
    f_fin, fila_fin = campo_fecha(page, "Fecha de fin *")
    adultos = ft.TextField(label="Adultos (mínimo 1)", value="1", keyboard_type=ft.KeyboardType.NUMBER)
    ninos = ft.TextField(label="Niños (mínimo 0)", value="0", keyboard_type=ft.KeyboardType.NUMBER)
    precio = ft.TextField(label="Precio total *", keyboard_type=ft.KeyboardType.NUMBER)
    abonos = ft.TextField(label="Abonos realizados *", keyboard_type=ft.KeyboardType.NUMBER)
    saldo = ft.Text("Saldo pendiente: $0", weight=ft.FontWeight.BOLD)
    estado = ft.Dropdown(label="Estado *",
                         options=[opcion(e, e) for e in config.ESTADOS_RESERVA],
                         value="Confirmada")
    cliente = ft.Dropdown(label="Cliente *")
    paquete = ft.Dropdown(label="Paquete *")
    metodo = ft.Dropdown(label="Método de pago *")
    guia = ft.Dropdown(label="Guía *")
    solicitudes = ft.TextField(label="Solicitudes especiales", multiline=True, min_lines=1, max_lines=4)
    cargando = ft.ProgressRing(visible=False, width=20, height=20)
    btn_guardar = ft.Button("Guardar", icon=ft.Icons.SAVE)

    campos = {
        "numero_reserva": numero, "fecha_inicio": f_inicio, "fecha_fin": f_fin,
        "cantidad_adultos": adultos, "cantidad_ninos": ninos,
        "precio_total": precio, "abonos_realizados": abonos, "estado": estado,
        "id_cliente": cliente, "id_paquete": paquete,
        "id_metodo_pago": metodo, "id_guia": guia,
        "solicitudes_especiales": solicitudes,
    }
    cuerpo = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=12)

    def a_float(txt):
        try:
            return float((txt or "").strip().replace(",", "."))
        except ValueError:
            return None

    def actualizar_saldo(e=None):
        p, a = a_float(precio.value), a_float(abonos.value)
        if p is not None and a is not None:
            saldo.value = f"Saldo pendiente: ${p - a:,.0f}"
        else:
            saldo.value = "Saldo pendiente: —"
        page.update()

    precio.on_change = actualizar_saldo
    abonos.on_change = actualizar_saldo

    def validar() -> bool:
        for c in campos.values():
            c.error_text = None
        errores = {
            "numero_reserva": v.texto(numero.value, "El número de reserva", 2, 20),
            "fecha_inicio": v.fecha(f_inicio.value, "La fecha de inicio"),
            "fecha_fin": v.fecha(f_fin.value, "La fecha de fin"),
            "cantidad_adultos": v.numero(adultos.value, "Los adultos", 1, entero=True),
            "cantidad_ninos": v.numero(ninos.value, "Los niños", 0, entero=True),
            "precio_total": v.numero(precio.value, "El precio total", 0),
            "abonos_realizados": v.numero(abonos.value, "Los abonos", 0),
            "solicitudes_especiales": v.texto(solicitudes.value, "Las solicitudes", 1, 500, obligatorio=False),
            "estado": None if estado.value else "Selecciona un estado.",
            "id_cliente": None if cliente.value else "Selecciona un cliente.",
            "id_paquete": None if paquete.value else "Selecciona un paquete.",
            "id_metodo_pago": None if metodo.value else "Selecciona un método de pago.",
            "id_guia": None if guia.value else "Selecciona un guía.",
        }
        # Reglas cruzadas (solo si cada campo es válido por separado)
        if not errores["fecha_inicio"] and not errores["fecha_fin"] and f_fin.value < f_inicio.value:
            errores["fecha_fin"] = "La fecha de fin no puede ser anterior a la de inicio."
        if not errores["precio_total"] and not errores["abonos_realizados"]:
            if a_float(abonos.value) > a_float(precio.value):
                errores["abonos_realizados"] = "El abono no puede ser mayor al precio total."

        primer_error = None
        for campo, msg in errores.items():
            if msg:
                campos[campo].error_text = msg
                primer_error = primer_error or msg
        page.update()
        if primer_error:
            avisar(page, primer_error, error=True)
        return primer_error is None

    def armar_datos() -> dict:
        # El PUT exige todos los campos obligatorios: siempre se envían todos.
        # saldo_pendiente NO se envía: lo calcula el procedimiento almacenado.
        return {
            "numero_reserva": numero.value.strip(),
            "fecha_inicio": f_inicio.value,
            "fecha_fin": f_fin.value,
            "cantidad_adultos": int(adultos.value),
            "cantidad_ninos": int(ninos.value),
            "solicitudes_especiales": (solicitudes.value or "").strip() or None,
            "precio_total": a_float(precio.value),
            "abonos_realizados": a_float(abonos.value),
            "estado": estado.value,
            "id_cliente": int(cliente.value),
            "id_paquete": int(paquete.value),
            "id_metodo_pago": int(metodo.value),
            "id_guia": int(guia.value),
        }

    async def guardar(e):
        if not validar():
            return
        verbo = "guardar los cambios de" if reserva else "crear"
        if not await confirmar(page, "Confirmar", f"¿Seguro que quieres {verbo} esta reserva?"):
            return
        cargando.visible = True
        btn_guardar.disabled = True
        page.update()
        try:
            datos = armar_datos()
            if reserva:
                await asyncio.to_thread(reservas_service.actualizar, reserva.id, datos)
            else:
                await asyncio.to_thread(reservas_service.crear, datos)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except SinPermiso as ex:
            avisar(page, ex.message, error=True)
        except Validacion as ex:
            detalle = []
            for campo, mensajes in ex.errors.items():
                if campo in campos:
                    campos[campo].error_text = " ".join(mensajes)
                detalle.append(" ".join(mensajes))
            avisar(page, " | ".join(detalle) or ex.message, error=True)
        except ApiError as ex:
            avisar(page, ex.message, error=True)
        except Exception:
            traceback.print_exc()
            avisar(page, "Ocurrió un error inesperado.", error=True)
        else:
            avisar(page, "Reserva guardada.")
            await volver()
            return
        cargando.visible = False
        btn_guardar.disabled = False
        page.update()

    async def cancelar(e):
        await volver()

    btn_guardar.on_click = guardar

    async def iniciar():
        cuerpo.controls = [ft.ProgressRing()]
        page.update()
        try:
            cat = await asyncio.to_thread(catalogos_service.cargar)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await iniciar()
            cuerpo.controls = [bloque_error(ex.message, reintentar)]
            page.update()
            return

        cliente.options = [opcion(c["id"], c["nombre"]) for c in cat["clientes"]]
        paquete.options = [opcion(p["id"], p["nombre"]) for p in cat["paquetes"]]
        metodo.options = [opcion(m["id"], m["nombre"]) for m in cat["metodos_pago"]]
        guia.options = [opcion(g["id"], g["nombre"]) for g in cat["guias"]]

        if reserva:
            numero.value = reserva.numero_reserva
            f_inicio.value = reserva.fecha_inicio
            f_fin.value = reserva.fecha_fin
            adultos.value = str(reserva.cantidad_adultos or 1)
            ninos.value = str(reserva.cantidad_ninos or 0)
            precio.value = f"{reserva.precio_total:g}"
            abonos.value = f"{reserva.abonos_realizados:g}"
            estado.value = reserva.estado or "Confirmada"
            cliente.value = str(reserva.id_cliente)
            paquete.value = str(reserva.id_paquete)
            metodo.value = str(reserva.id_metodo_pago) if reserva.id_metodo_pago else None
            guia.value = str(reserva.id_guia) if reserva.id_guia else None
            solicitudes.value = reserva.solicitudes_especiales or ""
            saldo.value = f"Saldo pendiente: ${reserva.saldo_pendiente:,.0f}"

        cuerpo.controls = [
            numero, fila_inicio, fila_fin, cliente, paquete, metodo, guia,
            adultos, ninos, precio, abonos, saldo, estado, solicitudes,
            ft.Row([ft.OutlinedButton("Cancelar", on_click=cancelar), btn_guardar, cargando]),
        ]
        page.update()

    return cuerpo, iniciar