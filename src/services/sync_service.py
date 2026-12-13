from services import destinos_service, reservas_service, catalogos_service


def sincronizar(es_admin: bool) -> None:
    """Actualiza la copia local con lo que hay en el servidor."""
    pagina = 1
    while True:
        p = destinos_service.listar(page=pagina)
        if pagina >= p.ultima:
            break
        pagina += 1

    if not es_admin:
        return

    catalogos_service.cargar(forzar=True)
    pagina = 1
    while True:
        p = reservas_service.listar(page=pagina)
        if pagina >= p.ultima:
            break
        pagina += 1
    reservas_service.listar(page=1, per_page=5)   # "últimas reservas" del Dashboard
    reservas_service.listar_todas()               # gráficos y alertas
    reservas_service.resumen()