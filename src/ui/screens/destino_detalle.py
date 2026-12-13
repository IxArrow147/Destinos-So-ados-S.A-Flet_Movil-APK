import asyncio
import os
import flet as ft

from services import destinos_service
from services.api_client import ApiError, NoAutorizado, SinPermiso, Validacion
from ui.components import bloque_error, avisar, confirmar

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}
MAX_BYTES = 2 * 1024 * 1024  # 2 MB, igual que la API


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


def construir(page, destino, volver, on_sesion_vencida, es_admin, picker):
    """Devuelve (control, cargar). Detalle con imagen y clima."""
    zona_info = ft.Column(spacing=10)
    zona_imagen = ft.Container()
    zona_clima = ft.Container(padding=8)
    estado = {"destino": destino}

    def fila(icono, texto):
        return ft.Row([ft.Icon(icono, size=18), ft.Text(texto, expand=True)])

    def pintar_destino():
        d = estado["destino"]
        zona_info.controls = [
            fila(ft.Icons.TAG, f"Código: {d.codigo}"),
            fila(ft.Icons.PLACE, f"{d.region}, {d.pais}"),
            fila(ft.Icons.CATEGORY, f"Tipo: {d.tipo}"),
            fila(ft.Icons.STAR, f"Popularidad: {d.nivel_popularidad or '—'}"),
            fila(ft.Icons.WARNING_AMBER, f"Restricciones: {d.restricciones or 'Ninguna'}"),
            fila(ft.Icons.DESCRIPTION, d.descripcion or "Sin descripción"),
        ]
        contenido = []
        if d.imagen_url:
            contenido.append(ft.Image(src=d.imagen_url, height=220, fit=ft.BoxFit.COVER,
                                      border_radius=8))
        else:
            contenido.append(fila(ft.Icons.IMAGE_NOT_SUPPORTED, "Este destino no tiene imagen."))
        if es_admin:
            contenido.append(ft.Button("Cambiar imagen" if d.imagen_url else "Subir imagen",
                                       icon=ft.Icons.UPLOAD, on_click=elegir_imagen))
        zona_imagen.content = ft.Column(contenido, spacing=8)

    async def elegir_imagen(e):
        archivos = await picker.pick_files(
            dialog_title="Elige una imagen",
            file_type=ft.FilePickerFileType.IMAGE,
            allow_multiple=False)
        if not archivos:
            return
        f = archivos[0]
        ruta = f.path
        if not ruta:
            avisar(page, "No se pudo leer la ruta del archivo en esta plataforma.", error=True)
            return
        # Validación local (la API también valida)
        if os.path.splitext(ruta)[1].lower() not in EXTENSIONES:
            avisar(page, "Formato no permitido. Usa JPG, PNG o WEBP.", error=True)
            return
        if os.path.getsize(ruta) > MAX_BYTES:
            avisar(page, "La imagen supera los 2 MB.", error=True)
            return
        if not await confirmar(page, "Subir imagen",
                               f"¿Subir «{f.name}» como imagen de {estado['destino'].nombre}?"):
            return
        zona_imagen.content = ft.ProgressRing()
        page.update()
        try:
            nuevo = await asyncio.to_thread(
                destinos_service.subir_imagen, estado["destino"].id, ruta)
            estado["destino"] = nuevo
            avisar(page, "Imagen actualizada.")
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except Validacion as ex:
            msgs = [m for lst in ex.errors.values() for m in lst]
            avisar(page, " ".join(msgs) or ex.message, error=True)
        except (SinPermiso, ApiError) as ex:
            avisar(page, ex.message, error=True)
        pintar_destino()
        page.update()

    async def cargar_clima():
        zona_clima.content = ft.ProgressRing()
        page.update()
        try:
            data = await asyncio.to_thread(destinos_service.clima, estado["destino"].id)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            async def reintentar(e):
                await cargar_clima()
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

    async def cargar():
        pintar_destino()
        zona_imagen.content = ft.ProgressRing()
        page.update()
        # Se vuelve a pedir el destino: la URL firmada de la imagen caduca.
        try:
            estado["destino"] = await asyncio.to_thread(destinos_service.obtener, destino.id)
        except NoAutorizado:
            await on_sesion_vencida()
            return
        except ApiError as ex:
            avisar(page, ex.message, error=True)
        pintar_destino()
        page.update()
        await cargar_clima()

    async def atras(e):
        await volver()

    cuerpo = ft.Column([
        ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=atras),
                ft.Text(destino.nombre, size=22, weight=ft.FontWeight.BOLD, expand=True)]),
        zona_imagen,
        zona_info,
        ft.Divider(),
        ft.Text("Clima actual", size=16, weight=ft.FontWeight.BOLD),
        ft.Card(zona_clima),
    ], scroll=ft.ScrollMode.AUTO, expand=True, spacing=10)

    return cuerpo, cargar