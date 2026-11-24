"""Alertas con severidad, filtros por estado y parcela activa, e historial (parte C)."""
from typing import TypedDict

import reflex as rx
from sqlmodel import Session, col, select

from ..components.layout import AjustesState, estado_vacio, pagina
from ..db import engine
from ..models import Alert, Parcel, Sensor
from ..services.alertas import severidad


class AlertaItem(TypedDict):
    id: int
    fecha: str
    message: str
    parcela: str
    critica: bool
    resuelta: bool


class AlertasState(rx.State):
    lista: list[AlertaItem] = []
    estado: str = "Abiertas"  # Abiertas | Resueltas | Todas

    def _recargar(self, parcela: str = ""):
        with Session(engine) as s:
            nombres = {p.id: p.name for p in s.exec(select(Parcel))}
            sensores = {x.id: nombres.get(x.parcel_id, "?") for x in s.exec(select(Sensor))}
            q = select(Alert).order_by(col(Alert.timestamp).desc()).limit(200)
            if self.estado == "Abiertas":
                q = q.where(Alert.resolved == False)  # noqa: E712
            elif self.estado == "Resueltas":
                q = q.where(Alert.resolved == True)  # noqa: E712
            self.lista = [{"id": a.id, "fecha": a.timestamp.strftime("%d/%m %H:%M"), "message": a.message, "parcela": sensores.get(a.sensor_id, "?"),
                           "critica": severidad(a.message) == "critica", "resuelta": a.resolved} for a in s.exec(q)]

    @rx.event
    async def cargar(self):
        self._recargar()

    @rx.event
    def set_estado(self, v: str | list[str]):
        self.estado = v if isinstance(v, str) else v[0]
        self._recargar()

    @rx.event
    def resolver(self, alerta_id: int):
        with Session(engine) as s:
            a = s.get(Alert, alerta_id)
            if a:
                a.resolved = True
                s.commit()
        self._recargar()
        return [AjustesState.cargar, rx.toast.success("Alerta resuelta")]


def fila(a) -> rx.Component:
    return rx.card(
        rx.hstack(
            rx.badge(rx.cond(a["critica"], "Crítica", "Aviso"), color_scheme=rx.cond(a["critica"], "red", "amber"), variant="solid"),
            rx.vstack(rx.text(a["message"], size="2"), rx.text(a["parcela"], " · ", a["fecha"], size="1", color="var(--gray-10)"), spacing="0", align="start"),
            rx.spacer(),
            rx.cond(a["resuelta"], rx.badge("Resuelta", color_scheme="gray"),
                    rx.button(rx.icon("check", size=14), "Resuelta", size="1", on_click=AlertasState.resolver(a["id"]))),
            width="100%", align="center", wrap="wrap",
        ),
        width="100%",
    )


@rx.page(route="/alertas", title="Agrovivo | Alertas", on_load=AlertasState.cargar)
def alertas() -> rx.Component:
    return pagina(
        rx.heading("Alertas", size="6"),
        rx.segmented_control.root(
            rx.segmented_control.item("Abiertas", value="Abiertas"), rx.segmented_control.item("Resueltas", value="Resueltas"),
            rx.segmented_control.item("Todas", value="Todas"), value=AlertasState.estado, on_change=AlertasState.set_estado,
        ),
        rx.cond(AlertasState.lista.length() == 0, estado_vacio("circle-check", "Todo en orden", "No hay alertas con este filtro.")),
        rx.foreach(AlertasState.lista, lambda a: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == a["parcela"]), fila(a))),
    )
