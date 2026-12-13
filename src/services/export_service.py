from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from services.api_client import api
from services import reservas_service

COLOR_ESTADO = {"Confirmada": "C8E6C9", "Pendiente": "FFE0B2", "Cancelada": "FFCDD2"}
FORMATO_DINERO = '"$"#,##0'
ENCABEZADO = PatternFill("solid", fgColor="0F766E")


def carpeta_descargas() -> Path:
    """Descargas es el sitio más fácil de encontrar. En Android se ajusta al hacer el APK."""
    ruta = Path.home() / "Downloads"
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _todas(filtros: dict) -> list:
    out, pagina = [], 1
    while True:
        p = reservas_service.listar(page=pagina, per_page=100, **filtros)
        out += p.items
        if pagina >= p.ultima:
            return out
        pagina += 1


def _fecha(texto):
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        return texto


def _encabezados(ws, titulos):
    for i, t in enumerate(titulos, 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = ENCABEZADO
        c.alignment = Alignment(horizontal="center")


def exportar_excel(filtros: dict) -> Path | None:
    """Genera el .xlsx con el historial filtrado y el resumen. None si no hay registros."""
    filtros = {k: v for k, v in filtros.items() if v not in (None, "")}
    reservas = _todas(filtros)
    if not reservas:
        return None
    resumen = reservas_service.resumen()

    wb = Workbook()

    # ---------- Hoja 1: Historial ----------
    ws = wb.active
    ws.title = "Historial"
    _encabezados(ws, ["N° reserva", "Cliente", "Paquete", "Inicio", "Fin", "Adultos",
                      "Niños", "Total", "Abonos", "Saldo", "Estado"])
    for fila, r in enumerate(reservas, start=2):
        ws.append([r.numero_reserva, r.cliente, r.paquete, _fecha(r.fecha_inicio),
                   _fecha(r.fecha_fin), r.cantidad_adultos, r.cantidad_ninos,
                   r.precio_total, r.abonos_realizados, r.saldo_pendiente, r.estado])
        ws.cell(row=fila, column=4).number_format = "yyyy-mm-dd"
        ws.cell(row=fila, column=5).number_format = "yyyy-mm-dd"
        for col in (8, 9, 10):
            ws.cell(row=fila, column=col).number_format = FORMATO_DINERO
        if r.estado in COLOR_ESTADO:
            ws.cell(row=fila, column=11).fill = PatternFill("solid", fgColor=COLOR_ESTADO[r.estado])
    ultima = len(reservas) + 1
    total = ultima + 2
    ws.cell(row=total, column=7, value="Totales").font = Font(bold=True)
    for col in (8, 9, 10):  # SUBTOTAL respeta los filtros que el usuario aplique en Excel
        letra = get_column_letter(col)
        c = ws.cell(row=total, column=col, value=f"=SUBTOTAL(109,{letra}2:{letra}{ultima})")
        c.number_format = FORMATO_DINERO
        c.font = Font(bold=True)
    ws.auto_filter.ref = f"A1:K{ultima}"
    ws.freeze_panes = "A2"
    for i, ancho in enumerate([14, 24, 24, 12, 12, 9, 8, 12, 12, 12, 13], 1):
        ws.column_dimensions[get_column_letter(i)].width = ancho

    # ---------- Hoja 2: Resumen ----------
    rs = wb.create_sheet("Resumen")
    rs.column_dimensions["A"].width = 32
    rs.column_dimensions["B"].width = 20

    def titulo(fila, texto):
        c = rs.cell(row=fila, column=1, value=texto)
        c.font = Font(bold=True, size=12, color="0F766E")

    rs["A1"] = "Reporte de reservas – Destinos Soñados"
    rs["A1"].font = Font(bold=True, size=14)
    rs["A2"] = "Generado"
    rs["B2"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    titulo(4, "Indicadores generales (API)")
    generales = [("Destinos", resumen["total_destinos"]), ("Clientes", resumen["total_clientes"]),
                 ("Reservas", resumen["total_reservas"]),
                 ("Ingresos esperados", resumen["ingresos_esperados"]),
                 ("Abonos recibidos", resumen["abonos_recibidos"]),
                 ("Saldo pendiente", resumen["saldo_pendiente"])]
    fila = 5
    for nombre, valor in generales:
        rs.cell(row=fila, column=1, value=nombre)
        c = rs.cell(row=fila, column=2, value=valor)
        if nombre in ("Ingresos esperados", "Abonos recibidos", "Saldo pendiente"):
            c.number_format = FORMATO_DINERO
        fila += 1

    fila += 1
    titulo(fila, "Reservas por estado")
    fila += 1
    for e in resumen["reservas_por_estado"]:
        rs.cell(row=fila, column=1, value=e["estado"])
        rs.cell(row=fila, column=2, value=e["total"])
        fila += 1

    fila += 1
    titulo(fila, "Filtros aplicados al historial")
    fila += 1
    nombres = {"q": "N° de reserva", "estado": "Estado", "id_cliente": "Cliente (id)",
               "fecha_desde": "Inicio desde", "fecha_hasta": "Inicio hasta"}
    if not filtros:
        rs.cell(row=fila, column=1, value="Sin filtros (todas las reservas)")
        fila += 1
    for k, v in filtros.items():
        rs.cell(row=fila, column=1, value=nombres.get(k, k))
        rs.cell(row=fila, column=2, value=str(v))
        fila += 1

    fila += 1
    titulo(fila, "Totales del historial exportado")
    fila += 1
    for nombre, valor, dinero in [
        ("Reservas exportadas", len(reservas), False),
        ("Total", sum(r.precio_total for r in reservas), True),
        ("Abonos", sum(r.abonos_realizados for r in reservas), True),
        ("Saldo pendiente", sum(r.saldo_pendiente for r in reservas), True),
    ]:
        rs.cell(row=fila, column=1, value=nombre)
        c = rs.cell(row=fila, column=2, value=valor)
        if dinero:
            c.number_format = FORMATO_DINERO
        fila += 1

    ruta = carpeta_descargas() / f"reservas_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    wb.save(ruta)
    return ruta

def exportar_pdf(filtros: dict) -> Path:
    """Descarga el reporte PDF que genera Laravel (API v2) y lo guarda en Descargas."""
    permitidos = {k: filtros[k] for k in ("q", "estado", "id_cliente", "fecha_desde", "fecha_hasta")
                  if filtros.get(k) not in (None, "")}
    contenido = api.descargar("/reservas/reporte", params=permitidos)
    ruta = carpeta_descargas() / f"reporte_reservas_{datetime.now():%Y%m%d_%H%M%S}.pdf"
    ruta.write_bytes(contenido)
    return ruta