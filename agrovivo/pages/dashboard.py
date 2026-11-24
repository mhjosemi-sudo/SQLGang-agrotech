"""Panel en tiempo real: una ficha por parcela y una por sensor, que se refrescan solas cada 5 s."""
import asyncio

import reflex as rx

from ..components.estilo import barra, consulta, estado, etiqueta_sql, numero, tarjeta, titulo_seccion
from ..components.layout import pagina
from ..state.datos import ParcelaFila, resumen_parcelas


class PanelState(rx.State):
    parcelas: list[ParcelaFila] = []
    cargado: bool = False
    _refrescando: bool = False

    # resumen_parcelas() consulta la BD y la previsión de lluvia: va en un hilo para no frenar al servidor.
    @rx.event(background=True)
    async def cargar(self):
        datos = await asyncio.to_thread(resumen_parcelas)
        async with self:
            self.parcelas = datos
            self.cargado = True

    @rx.event(background=True)
    async def refrescar(self):
        async with self:  # volver al panel no arranca un segundo bucle
            if self._refrescando:
                return
            self._refrescando = True
        while True:
            await asyncio.sleep(5)
            datos = await asyncio.to_thread(resumen_parcelas)
            async with self:
                self.parcelas = datos


def _color_barra(e) -> rx.Var:
    return rx.match(e, ("critica", "red"), ("aviso", "amber"), ("sin_datos", "gray"), "green")


def _estado_sensor(x) -> rx.Component:
    return rx.cond(
        x["estado"] == "sin_datos",
        rx.badge(rx.icon("wifi-off", size=14), "Sin datos", color_scheme="gray", variant="soft", size="2"),
        estado(x["estado"]),
    )


def ficha_sensor(x) -> rx.Component:
    return tarjeta(
        rx.vstack(
            rx.hstack(consulta(x["tipo"]), rx.spacer(), rx.text(x["tendencia"], size="4", weight="bold",
                      title="Tendencia de las últimas horas"), width="100%", align="center"),
            numero(x["cifra"], x["unidad"]),
            barra(x["pct"], _color_barra(x["estado"])),
            rx.hstack(_estado_sensor(x), rx.spacer(), rx.text(x["hace"], size="1", class_name="agro-consulta"),
                      width="100%", align="center", wrap="wrap"),
            rx.text(x["resumen"], size="1", class_name="agro-unidad"),
            spacing="2",
            width="100%",
        ),
        padding="1rem",
    )


def bloque_parcela(p) -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.vstack(etiqueta_sql(p["crop"]), rx.heading(p["name"], size="6"), spacing="0"),
            rx.spacer(),
            tarjeta(
                rx.hstack(
                    rx.icon("droplets", color="var(--agro-oro)"),
                    rx.vstack(rx.text(p["riego"], weight="bold"), rx.text(p["motivo"], size="1", class_name="agro-unidad"), spacing="0"),
                    align="center",
                    spacing="3",
                ),
                oscura=True,
                padding="0.75rem 1rem",
            ),
            width="100%",
            align="center",
            wrap="wrap",
            spacing="3",
        ),
        rx.cond(
            p["sensores"].length() > 0,
            rx.grid(rx.foreach(p["sensores"], ficha_sensor), columns=rx.breakpoints(initial="1", sm="2", lg="4"),
                    spacing="3", width="100%"),
            tarjeta(rx.text("Esta parcela aún no tiene sensores. Añádelos en Parcelas.", class_name="agro-unidad")),
        ),
        spacing="3",
        width="100%",
        padding_bottom="1em",
    )


@rx.page(route="/", title="Agrovivo | Panel", on_load=[PanelState.cargar, PanelState.refrescar])
def dashboard() -> rx.Component:
    return pagina(
        titulo_seccion("Panel en tiempo real", "panel · se actualiza cada 5 s"),
        rx.cond(
            PanelState.cargado,
            rx.cond(
                PanelState.parcelas.length() > 0,
                rx.vstack(rx.foreach(PanelState.parcelas, bloque_parcela), spacing="5", width="100%"),
                tarjeta(rx.text("Todavía no hay parcelas. Crea la primera en Parcelas o arranca el simulador.",
                                class_name="agro-unidad")),
            ),
            rx.center(rx.spinner(size="3"), padding="3em", width="100%"),
        ),
    )
