import asyncio
import flet as ft

import validators as v
import traceback
from services import destinos_service, catalogos_service
from services.api_client import ApiError, NoAutorizado, SinPermiso, Validacion
from ui.components import bloque_error, opcion, avisar, confirmar


def construir(page, destino, volver, on_sesion_vencida):
    """destino=None crea; con un Destino, edita. Devuelve (control, iniciar)."""
    codigo = ft.TextField(label="Código *", max_length=20)
    nombre = ft.TextField(label="Nombre *", max_length=150)
    tipo = ft.Dropdown(label="Tipo de destino *")
    pais = ft.Dropdown(label="País *")
    region = ft.Dropdown(label="Región *")
    latitud = ft.TextField(label="Latitud (-90 a 90)", keyboard_type=ft.KeyboardType.NUMBER)
    longitud = ft.TextField(label="Longitud (-180 a 180)", keyboard_type=ft.KeyboardType.NUMBER)
    popularidad = ft.TextField(label="Popularidad (1 a 10)", keyboard_type=ft.KeyboardType.NUMBER)
    descripcion = ft.TextField(label="Descripción", multiline=True, min_lines=2, max_lines=5)
    restricciones = ft.TextField(label="Restricciones", multiline=True, min_lines=1, max_lines=3)
    cargando = ft.ProgressRing(visible=False, width=20, height=20)
    btn_guardar = ft.Button("Guardar", icon=ft.Icons.SAVE)

    campos = {
        "codigo": codigo, "nombre": nombre, "id_tipo_destino": tipo,
        "id_pais": pais, "id_region": region, "latitud": latitud,
        "longitud": longitud, "nivel_popularidad": popularidad,
        "descripcion": descripcion, "restricciones": restricciones,
    }
    cuerpo = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=12)

    def llenar_regiones(id_pais, seleccionada=None):
        region.options = [opcion(r["id"], r["nombre"])
                          for r in catalogos_service.regiones_de(id_pais)]
        region.value = str(seleccionada) if seleccionada else None

    def al_cambiar_pais(e):
        # La región debe pertenecer al país: se recarga al cambiarlo.
        llenar_regiones(int(pais.value))
        page.update()

    # Flet 1.x usa on_select en Dropdown; en versiones previas, on_change.
    pais.on_select = al_cambiar_pais
    pais.on_change = al_cambiar_pais

    def validar() -> bool:
        for c in campos.values():
            c.error_text = None
        errores = {
            "codigo": v.texto(codigo.value, "El código", 2, 20),
            "nombre": v.texto(nombre.value, "El nombre", 2, 150),
            "latitud": v.numero(latitud.value, "La latitud", -90, 90, obligatorio=False),
            "longitud": v.numero(longitud.value, "La longitud", -180, 180, obligatorio=False),
            "nivel_popularidad": v.numero(popularidad.value, "La popularidad", 1, 10,
                                          entero=True, obligatorio=False),
            "descripcion": v.texto(descripcion.value, "La descripción", 1, 1000, obligatorio=False),
            "restricciones": v.texto(restricciones.value, "Las restricciones", 1, 500, obligatorio=False),
            "id_tipo_destino": None if tipo.value else "Selecciona un tipo de destino.",
            "id_pais": None if pais.value else "Selecciona un país.",
            "id_region": None if region.value else "Selecciona una región.",
        }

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
        def num(c, tipo_=float):
            t = (c.value or "").strip().replace(",", ".")
            return tipo_(t) if t else None

        def txt(c):
            return (c.value or "").strip() or None

        # El PUT exige todos los campos: siempre se envían todos.
        return {
            "codigo": codigo.value.strip(),
            "nombre": nombre.value.strip(),
            "latitud": num(latitud),
            "longitud": num(longitud),
            "descripcion": txt(descripcion),
            "nivel_popularidad": num(popularidad, int),
            "restricciones": txt(restricciones),
            "id_tipo_destino": int(tipo.value),
            "id_pais": int(pais.value),
            "id_region": int(region.value),
        }

    async def guardar(e):
        if not validar():
            return
        verbo = "guardar los cambios de" if destino else "crear"
        if not await confirmar(page, "Confirmar", f"¿Seguro que quieres {verbo} este destino?"):
            return
        cargando.visible = True
        btn_guardar.disabled = True
        page.update()
        try:
            datos = armar_datos()
            if destino:
                await asyncio.to_thread(destinos_service.actualizar, destino.id, datos)
            else:
                await asyncio.to_thread(destinos_service.crear, datos)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except SinPermiso as ex:
            avisar(page, ex.message, error=True)

        # 422: mostrar el mensaje de cada campo en el formulario.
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
            avisar(page, "Destino guardado.")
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

        tipo.options = [opcion(t["id"], t["nombre"]) for t in cat["tipos_destino"]]
        pais.options = [opcion(p["id"], p["nombre"]) for p in cat["paises"]]
        if destino:
            codigo.value = destino.codigo
            nombre.value = destino.nombre
            tipo.value = str(destino.id_tipo_destino)
            pais.value = str(destino.id_pais)
            llenar_regiones(destino.id_pais, destino.id_region)
            latitud.value = "" if destino.latitud is None else str(destino.latitud)
            longitud.value = "" if destino.longitud is None else str(destino.longitud)
            popularidad.value = "" if destino.nivel_popularidad is None else str(destino.nivel_popularidad)
            descripcion.value = destino.descripcion or ""
            restricciones.value = destino.restricciones or ""
        cuerpo.controls = [
            codigo, nombre, tipo, pais, region, latitud, longitud,
            popularidad, descripcion, restricciones,
            ft.Row([ft.OutlinedButton("Cancelar", on_click=cancelar), btn_guardar, cargando]),
        ]
        page.update()

    return cuerpo, iniciar