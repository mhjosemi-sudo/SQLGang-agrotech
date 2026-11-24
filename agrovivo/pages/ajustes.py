"""Ajustes de la persona: parcela activa. Colores y modo los fija el estilo del equipo (docs/estilo.md)."""
import reflex as rx

from ..components.estilo import etiqueta_sql, tarjeta, titulo_seccion
from ..components.layout import AjustesState, pagina


@rx.page(route="/ajustes", title="Agrovivo | Ajustes")
def ajustes() -> rx.Component:
    return pagina(
        titulo_seccion("Ajustes", "ajustes · se guardan en este navegador"),
        tarjeta(rx.vstack(
            etiqueta_sql("parcela activa"),
            rx.text("Elige qué parcela quieres ver por defecto.", size="2", class_name="agro-unidad"),
            rx.select(AjustesState.opciones, value=AjustesState.parcela_visible, on_change=AjustesState.elegir_parcela),
            align="start", spacing="2"), width="100%", max_width="520px"),
    )
