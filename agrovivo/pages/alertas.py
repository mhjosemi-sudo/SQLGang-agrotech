"""Alertas explicadas en lenguaje sencillo: qué pasa, qué hacer, botón de solución cuando se puede hacer desde la web."""
from datetime import datetime, timezone
from typing import TypedDict

import reflex as rx
from sqlmodel import Session, col, select

from ..components.layout import AjustesState, estado_vacio, pagina
from ..components.vivo import tic
from ..db import engine
from ..models import Alert, Parcel, Sensor
from ..services.alertas import severidad
from ..services.ayuda_alertas import explicar
from ..services.riego_accion import regar
from ..state.sesion import SesionState, sin_permiso
from ..state.datos import _utc, hace_texto

MINUTOS_RIEGO = 20


class AlertaItem(TypedDict):
    id: int
    hace: str
    parcela: str
    parcel_id: int
    titulo: str
    resumen: str
    que_pasa: str
    pasos: list[str]
    manual: list[bool]
    tiene_manual: bool
    puede_regar: bool
    critica: bool
    resuelta: bool


class AlertasState(rx.State):
    lista: list[AlertaItem] = []
    estado: str = "Abiertas"  # Abiertas | Resueltas | Todas

    def _recargar(self):
        with Session(engine) as s:
            parcelas = {p.id: p.name for p in s.exec(select(Parcel))}
            sensores = {x.id: x for x in s.exec(select(Sensor))}
            q = select(Alert).order_by(col(Alert.timestamp).desc()).limit(200)
            if self.estado == "Abiertas":
                q = q.where(Alert.resolved == False)  # noqa: E712
            elif self.estado == "Resueltas":
                q = q.where(Alert.resolved == True)  # noqa: E712
            filas = []
            for a in s.exec(q):
                x = sensores.get(a.sensor_id)
                if not x:
                    continue
                e = explicar(x.type, a.value, x.min_value, x.max_value, x.unit)
                minutos = (datetime.now(timezone.utc) - _utc(a.timestamp)).total_seconds() / 60
                filas.append({"id": a.id, "hace": hace_texto(minutos), "parcela": parcelas.get(x.parcel_id, "?"), "parcel_id": x.parcel_id,
                              "titulo": e["titulo"], "resumen": e["resumen"], "que_pasa": e["que_pasa"], "pasos": e["pasos"], "manual": e["manual"],
                              "tiene_manual": e["tiene_manual"], "puede_regar": e["puede_regar"],
                              "critica": severidad(a.message) == "critica", "resuelta": a.resolved})
            self.lista = filas

    def _resolver(self, alerta_id: int):
        with Session(engine) as s:
            a = s.get(Alert, alerta_id)
            if a:
                a.resolved = True
                s.commit()

    @rx.event
    def cargar(self):
        self._recargar()

    @rx.event
    def set_estado(self, v: str | list[str]):
        self.estado = v if isinstance(v, str) else v[0]
        self._recargar()

    @rx.event
    async def resolver(self, alerta_id: int):
        if aviso := await sin_permiso(self):
            return aviso
        self._resolver(alerta_id)
        self._recargar()
        return [AjustesState.cargar, rx.toast.success("Alerta marcada como resuelta")]

    @rx.event
    async def regar_y_resolver(self, alerta_id: int, parcela_id: int, nombre: str):
        if aviso := await sin_permiso(self):
            return aviso
        regar(parcela_id, MINUTOS_RIEGO)
        self._resolver(alerta_id)
        self._recargar()
        return [AjustesState.cargar, rx.toast.success(f"Riego de {MINUTOS_RIEGO} min en marcha en {nombre}")]


def _paso(texto, manual) -> rx.Component:
    return rx.hstack(
        rx.icon(rx.cond(manual, "wrench", "mouse-pointer-click"), size=16, flex_shrink="0"),
        rx.text(texto, size="2"),
        rx.cond(manual, rx.badge("a mano", color_scheme="amber", size="1"), rx.badge("desde aquí", color_scheme="green", size="1")),
        align="start", spacing="2",
    )


def _explicacion(a) -> rx.Component:
    return rx.popover.root(
        rx.popover.trigger(rx.button(rx.icon("circle-help", size=14), "¿Qué significa?", size="1", variant="soft", color_scheme="gray")),
        rx.popover.content(
            rx.vstack(
                rx.text("Qué pasa", weight="bold", size="2"),
                rx.text(a["que_pasa"], size="2"),
                rx.text("Qué hacer", weight="bold", size="2", margin_top="0.4em"),
                rx.foreach(a["pasos"], lambda texto, i: _paso(texto, a["manual"][i])),
                spacing="2", align="start",
            ),
            max_width="380px",
        ),
    )


def fila(a) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.hstack(  # primero de dónde sale la alerta, para no tener que buscarlo
                rx.badge(rx.icon("map-pin", size=14), "Parcela: ", a["parcela"], color_scheme="green", variant="soft", size="2"),
                rx.spacer(),
                rx.text(a["hace"], size="1", color="var(--gray-10)"),
                width="100%", align="center", wrap="wrap",
            ),
            rx.hstack(
                rx.badge(rx.cond(a["critica"], "Urgente", "Atención"), color_scheme=rx.cond(a["critica"], "red", "amber"), variant="solid"),
                rx.text(a["titulo"], weight="bold", size="3"),
                width="100%", align="center", wrap="wrap",
            ),
            rx.text(a["resumen"], size="2", color="var(--gray-11)"),
            rx.cond(a["tiene_manual"] & ~a["resuelta"], rx.badge(rx.icon("wrench", size=14), "Hay que ir al campo a hacer algo a mano", color_scheme="amber", size="2")),
            rx.cond(
                a["resuelta"],
                rx.badge("Resuelta", color_scheme="gray"),
                rx.hstack(
                    _explicacion(a),
                    rx.cond(a["puede_regar"], rx.button(rx.icon("droplets", size=14), "Regar ahora", size="1",
                                                        on_click=AlertasState.regar_y_resolver(a["id"], a["parcel_id"], a["parcela"]))),
                    rx.button(rx.icon("check", size=14), rx.cond(a["tiene_manual"], "Ya lo hice", "Resuelta"), size="1", variant="outline",
                              on_click=AlertasState.resolver(a["id"])),
                    spacing="2", wrap="wrap",
                ),
            ),
            spacing="2", align="start", width="100%",
        ),
        width="100%",
    )


@rx.page(route="/alertas", title="Agrovivo | Alertas", on_load=AlertasState.cargar)
def alertas() -> rx.Component:
    return pagina(
        tic(AlertasState.cargar, 15000, "alertas"),
        rx.heading("Alertas", size="6"),
        rx.text("Cada aviso dice qué pasa y qué hacer. Si se puede arreglar desde aquí, hay un botón; si hay que ir al campo, lo indicamos.", size="2", color="var(--gray-10)"),
        rx.segmented_control.root(
            rx.segmented_control.item("Abiertas", value="Abiertas"), rx.segmented_control.item("Resueltas", value="Resueltas"),
            rx.segmented_control.item("Todas", value="Todas"), value=AlertasState.estado, on_change=AlertasState.set_estado,
        ),
        rx.cond(AlertasState.lista.length() == 0, estado_vacio("circle-check", "Todo en orden", "No hay alertas con este filtro.")),
        rx.foreach(AlertasState.lista, lambda a: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == a["parcela"]), fila(a))),
    )
