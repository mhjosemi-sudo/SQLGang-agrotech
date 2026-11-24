"""Alertas abiertas con botón de resolver (parte C). TODO(C): histórico de alertas, filtros."""
import reflex as rx
from sqlmodel import Session

from ..components.layout import pagina
from ..db import engine
from ..models import Alert
from ..state.datos import alertas_abiertas


class AlertasState(rx.State):
    lista: list[dict] = []

    @rx.event
    def cargar(self):
        self.lista = alertas_abiertas()

    @rx.event
    def resolver(self, alerta_id: int):
        with Session(engine) as s:
            a = s.get(Alert, alerta_id)
            if a:
                a.resolved = True
                s.commit()
        self.lista = alertas_abiertas()


@rx.page(route="/alertas", title="Agrovivo | Alertas", on_load=AlertasState.cargar)
def alertas() -> rx.Component:
    return pagina(
        rx.heading("Alertas", size="6"),
        rx.cond(AlertasState.lista.length() == 0, rx.text("✅ Sin alertas abiertas")),
        rx.foreach(
            AlertasState.lista,
            lambda a: rx.card(
                rx.hstack(
                    rx.badge("⚠", color_scheme="red"), rx.text(a["fecha"]), rx.text(a["message"]), rx.spacer(),
                    rx.button("Resuelta", size="1", on_click=AlertasState.resolver(a["id"])),
                    width="100%", align="center", wrap="wrap",
                ),
                width="100%",
            ),
        ),
    )
