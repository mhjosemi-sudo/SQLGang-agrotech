"""Riego inteligente (parte D). TODO(D): previsión Open-Meteo, asistente IA, mapa, exportar CSV/PDF."""
import reflex as rx

from ..components.layout import pagina
from ..state.datos import ParcelaFila, resumen_parcelas


class RiegoState(rx.State):
    parcelas: list[ParcelaFila] = []

    @rx.event
    def cargar(self):
        self.parcelas = resumen_parcelas()


@rx.page(route="/inteligencia", title="Agrovivo | Riego IA", on_load=RiegoState.cargar)
def inteligencia() -> rx.Component:
    return pagina(
        rx.heading("Recomendación de riego", size="6"),
        rx.foreach(
            RiegoState.parcelas,
            lambda p: rx.card(
                rx.hstack(rx.heading(p["name"], size="4"), rx.spacer(), rx.badge(p["riego"], color_scheme="green", size="3"), width="100%", wrap="wrap"),
                rx.text(p["motivo"]),
                width="100%",
            ),
        ),
    )
