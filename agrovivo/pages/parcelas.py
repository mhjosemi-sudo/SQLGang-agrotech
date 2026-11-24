"""Gestión de parcelas (parte C). Solo el agricultor puede añadir. TODO(C): editar/borrar, CRUD de sensores y umbrales."""
import reflex as rx
from sqlmodel import Session, select

from ..components.layout import pagina
from ..db import engine
from ..models import Parcel
from .login import SesionState


class ParcelasState(rx.State):
    lista: list[dict] = []
    nombre: str = ""
    cultivo: str = ""
    error: str = ""

    @rx.event
    def set_nombre(self, v: str):
        self.nombre = v

    @rx.event
    def set_cultivo(self, v: str):
        self.cultivo = v

    @rx.event
    def cargar(self):
        with Session(engine) as s:
            self.lista = [{"id": p.id, "name": p.name, "crop": p.crop} for p in s.exec(select(Parcel))]

    @rx.event
    async def crear(self):
        sesion = await self.get_state(SesionState)
        if not sesion.es_agricultor:  # también se comprueba aquí, no solo ocultando el botón
            self.error = "Solo el agricultor puede añadir parcelas"
            return
        if not self.nombre.strip():
            self.error = "Pon un nombre a la parcela"
            return
        with Session(engine) as s:
            s.add(Parcel(name=self.nombre.strip(), crop=self.cultivo.strip()))
            s.commit()
        self.nombre, self.cultivo, self.error = "", "", ""
        return ParcelasState.cargar


@rx.page(route="/parcelas", title="Agrovivo | Parcelas", on_load=ParcelasState.cargar)
def parcelas() -> rx.Component:
    return pagina(
        rx.heading("Parcelas", size="6"),
        rx.cond(
            SesionState.es_agricultor,
            rx.hstack(
                rx.input(placeholder="Nombre", value=ParcelasState.nombre, on_change=ParcelasState.set_nombre),
                rx.input(placeholder="Cultivo", value=ParcelasState.cultivo, on_change=ParcelasState.set_cultivo),
                rx.button("Añadir", on_click=ParcelasState.crear),
                wrap="wrap",
            ),
            rx.text("Modo consulta: solo el agricultor puede cambiar parcelas.", size="2", color="var(--gray-11)"),
        ),
        rx.cond(ParcelasState.error != "", rx.callout(ParcelasState.error, icon="triangle_alert", color_scheme="red", role="alert")),
        rx.foreach(ParcelasState.lista, lambda p: rx.card(rx.text(p["name"], weight="bold"), rx.text(p["crop"]), width="100%")),
    )
