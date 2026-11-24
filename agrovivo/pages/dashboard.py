"""Panel en tiempo real (parte B): una tarjeta por parcela que se refresca sola cada 5 s."""
import reflex as rx

from ..components.layout import pagina
from ..state.datos import ParcelaFila, resumen_parcelas


class PanelState(rx.State):
    parcelas: list[ParcelaFila] = []

    @rx.event
    def cargar(self):
        self.parcelas = resumen_parcelas()

    @rx.event(background=True)
    async def refrescar(self):
        import asyncio

        while True:
            async with self:
                self.parcelas = resumen_parcelas()
            await asyncio.sleep(5)


def tarjeta(p) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.heading(p["name"], size="4"),
            rx.badge(p["crop"], color_scheme="green"),
            rx.foreach(p["sensores"], lambda x: rx.hstack(rx.text(x["nombre"]), rx.spacer(), rx.text(x["valor"], weight="bold"), width="100%")),
            rx.divider(),
            rx.text(p["riego"], weight="bold", color="var(--green-10)"),
            rx.text(p["motivo"], size="1", color="var(--gray-11)"),
            width="100%",
        ),
        width="100%",
    )


@rx.page(route="/", title="Agrovivo | Panel", on_load=[PanelState.cargar, PanelState.refrescar])
def dashboard() -> rx.Component:
    return pagina(
        rx.heading("Panel en tiempo real", size="6"),
        rx.grid(rx.foreach(PanelState.parcelas, tarjeta), columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%"),
    )
