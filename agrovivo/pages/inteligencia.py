"""Riego inteligente con previsión de lluvia y exportación de datos (parte D)."""
from typing import TypedDict

import reflex as rx

from ..components.layout import AjustesState, estado_vacio, pagina
from ..components.vivo import tic
from ..services.analisis import resumen_analisis
from ..services.export import csv_historico
from ..services.riego_accion import historial
from ..state.datos import ParcelaFila, resumen_parcelas


class AnalisisFila(TypedDict):
    name: str
    anomalias: int
    litros: str
    gastados: str


class RiegoFila(TypedDict):
    parcela: str
    fecha: str
    minutos: int
    litros: int
    origen: str


class RiegoState(rx.State):
    riegos: list[RiegoFila] = []
    parcelas: list[ParcelaFila] = []
    analisis: list[AnalisisFila] = []

    @rx.event
    def cargar(self):
        self.parcelas = resumen_parcelas()
        self.riegos = historial(8)
        self.analisis = [{"name": f["name"], "anomalias": f["anomalias"], "litros": f"{f['litros']:,}".replace(",", "."), "gastados": f"{f['gastados']:,}".replace(",", ".")} for f in resumen_analisis()]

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


def tarjeta_analisis(a) -> rx.Component:
    return rx.card(
        rx.hstack(rx.heading(a["name"], size="3"), rx.spacer(),
                  rx.badge(rx.icon("droplets", size=14), a["gastados"], " L gastados", color_scheme="gray", size="2"),
                  rx.badge(rx.icon("droplet", size=14), a["litros"], " L ahorrados", color_scheme="blue", size="2"),
                  rx.badge(rx.cond(a["anomalias"] == 0, rx.icon("circle-check", size=14), rx.icon("triangle-alert", size=14)),
                           a["anomalias"], " lecturas raras", color_scheme=rx.cond(a["anomalias"] == 0, "gray", "orange"), size="2"),
                  width="100%", wrap="wrap", align="center"),
        width="100%",
    )


@rx.page(route="/inteligencia", title="Agrovivo | Riego inteligente", on_load=RiegoState.cargar)
def inteligencia() -> rx.Component:
    return pagina(
        tic(RiegoState.cargar, 30000, "riego"),
        rx.hstack(rx.heading("Riego inteligente", size="6"), rx.spacer(),
                  rx.button(rx.icon("download", size=16), "Exportar CSV", variant="soft", on_click=RiegoState.exportar), width="100%", align="center"),
        rx.text("Combina la humedad del suelo, el calor y la previsión de lluvia de las próximas 24 h (Open-Meteo).", size="2", color="var(--gray-10)"),
        rx.cond(RiegoState.parcelas.length() == 0, estado_vacio("droplets", "Sin parcelas", "Crea una parcela para ver recomendaciones.")),
        rx.foreach(RiegoState.parcelas, lambda p: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == p["name"]), tarjeta(p))),
        rx.heading("Historial de riegos", size="4", margin_top="1em"),
        rx.cond(RiegoState.riegos.length() == 0, rx.text("Todavía no se ha regado. Cuando riegues desde el Panel o el sistema riegue solo, aparecerá aquí.", size="2", color="var(--gray-10)")),
        rx.foreach(RiegoState.riegos, lambda r: rx.card(rx.hstack(
            rx.icon("droplets", size=16), rx.text(r["parcela"], weight="bold", size="2"), rx.text(r["minutos"], " min · ", r["litros"], " L", size="2"),
            rx.badge(r["origen"], color_scheme=rx.cond(r["origen"] == "Automático", "blue", "gray")), rx.spacer(),
            rx.text(r["fecha"], size="1", color="var(--gray-10)"), width="100%", align="center", wrap="wrap"), width="100%")),
        rx.heading("Análisis de la última semana", size="4", margin_top="1em"),
        rx.text("Lecturas anómalas (picos que se salen de lo normal) y agua que un riego fijo diario habría gastado en días con el suelo ya húmedo (estimación a 4 L/m²).", size="2", color="var(--gray-10)"),
        rx.foreach(RiegoState.analisis, lambda a: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == a["name"]), tarjeta_analisis(a))),
    )
