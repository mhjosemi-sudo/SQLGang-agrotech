"""Riego inteligente con previsión de lluvia y exportación de datos (parte D)."""
import reflex as rx

from ..components.layout import AjustesState, estado_vacio, pagina
from ..services.export import csv_historico
from ..state.datos import ParcelaFila, resumen_parcelas


class RiegoState(rx.State):
    parcelas: list[ParcelaFila] = []

    @rx.event
    def cargar(self):
        self.parcelas = resumen_parcelas()

    @rx.event
    async def exportar(self):
        ajustes = await self.get_state(AjustesState)
        nombre = ajustes.parcela
        return rx.download(data=csv_historico(nombre), filename=f"agrovivo_{nombre or 'todas'}.csv".replace(" ", "_"))


def tarjeta(p) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.hstack(rx.heading(p["name"], size="4"), rx.spacer(),
                      rx.badge(rx.cond(p["riego"] == "No regar", rx.icon("circle-check", size=14), rx.icon("droplets", size=14)), p["riego"],
                               color_scheme=rx.cond(p["riego"] == "No regar", "gray", "blue"), size="3"), width="100%", wrap="wrap", align="center"),
            rx.text(p["motivo"], size="2", color="var(--gray-11)"),
            width="100%",
        ),
        width="100%",
    )


@rx.page(route="/inteligencia", title="Agrovivo | Riego inteligente", on_load=RiegoState.cargar)
def inteligencia() -> rx.Component:
    return pagina(
        rx.hstack(rx.heading("Riego inteligente", size="6"), rx.spacer(),
                  rx.button(rx.icon("download", size=16), "Exportar CSV", variant="soft", on_click=RiegoState.exportar), width="100%", align="center"),
        rx.text("Combina la humedad del suelo, el calor y la previsión de lluvia de las próximas 24 h (Open-Meteo).", size="2", color="var(--gray-10)"),
        rx.cond(RiegoState.parcelas.length() == 0, estado_vacio("droplets", "Sin parcelas", "Crea una parcela para ver recomendaciones.")),
        rx.foreach(RiegoState.parcelas, lambda p: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == p["name"]), tarjeta(p))),
    )
