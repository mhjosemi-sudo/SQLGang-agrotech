"""Gestión de parcelas y sensores (parte C): alta, edición, borrado con confirmación y umbrales."""
from typing import TypedDict

import reflex as rx
from sqlmodel import Session, col, delete, select

from ..components.layout import AjustesState, estado_vacio, pagina
from ..db import engine, sensores_nuevos
from ..state.sesion import sin_permiso
from ..models import Alert, Irrigation, Parcel, ParcelShape, Reading, Sensor
from ..state.datos import ETIQUETAS


class ParcelaItem(TypedDict):
    id: int
    name: str
    crop: str
    area: str


class SensorItem(TypedDict):
    id: int
    parcel_id: int
    nombre: str
    unit: str
    min: str
    max: str


class ParcelasState(rx.State):
    lista: list[ParcelaItem] = []
    sensores: list[SensorItem] = []
    editando: int = 0  # id de la parcela abierta en el formulario; -1 = nueva; 0 = formulario cerrado
    nombre: str = ""
    cultivo: str = ""
    area: str = "1000"
    error: str = ""

    def _recargar(self):
        with Session(engine) as s:
            self.lista = [{"id": p.id, "name": p.name, "crop": p.crop or "Sin cultivo", "area": f"{p.area_m2:,.0f} m²".replace(",", ".")} for p in s.exec(select(Parcel))]
            self.sensores = [{"id": x.id, "parcel_id": x.parcel_id, "nombre": ETIQUETAS.get(x.type, x.type), "unit": x.unit,
                              "min": "" if x.min_value is None else str(x.min_value), "max": "" if x.max_value is None else str(x.max_value)}
                             for x in s.exec(select(Sensor))]

    @rx.event
    def cargar(self):
        self._recargar()

    @rx.event
    def set_nombre(self, v: str):
        self.nombre = v

    @rx.event
    def set_cultivo(self, v: str):
        self.cultivo = v

    @rx.event
    def set_area(self, v: str):
        self.area = v

    @rx.event
    async def nueva(self):
        if aviso := await sin_permiso(self):
            return aviso
        self.editando, self.nombre, self.cultivo, self.area, self.error = -1, "", "", "1000", ""

    @rx.event
    async def editar(self, parcela_id: int):
        if aviso := await sin_permiso(self):
            return aviso
        with Session(engine) as s:
            p = s.get(Parcel, parcela_id)
            self.editando, self.nombre, self.cultivo, self.area, self.error = p.id, p.name, p.crop, str(p.area_m2), ""

    @rx.event
    def cancelar(self):
        self.editando, self.error = 0, ""

    @rx.event
    async def guardar(self):
        if aviso := await sin_permiso(self):
            return aviso
        try:
            area = float(self.area.replace(",", "."))
        except ValueError:
            area = 0
        if not self.nombre.strip() or area <= 0:
            self.error = "Pon un nombre y una superficie mayor que 0"
            return
        with Session(engine) as s:
            if self.editando > 0:
                p = s.get(Parcel, self.editando)
                p.name, p.crop, p.area_m2 = self.nombre.strip(), self.cultivo.strip(), area
            else:
                p = Parcel(name=self.nombre.strip(), crop=self.cultivo.strip(), area_m2=area)
                s.add(p)
                s.flush()
                s.add_all(sensores_nuevos(p.id, p.crop))  # sin sensores la parcela no recibiría lecturas ni alertas
            s.commit()
        self.editando = 0
        self._recargar()
        return [AjustesState.cargar, rx.toast.success("Parcela guardada")]

    @rx.event
    async def borrar(self, parcela_id: int):
        if aviso := await sin_permiso(self):
            return aviso
        with Session(engine) as s:
            ids = [x.id for x in s.exec(select(Sensor).where(Sensor.parcel_id == parcela_id))]
            if ids:
                s.exec(delete(Reading).where(col(Reading.sensor_id).in_(ids)))
                s.exec(delete(Alert).where(col(Alert.sensor_id).in_(ids)))
                s.exec(delete(Sensor).where(col(Sensor.parcel_id) == parcela_id))
            s.exec(delete(Irrigation).where(col(Irrigation.parcel_id) == parcela_id))
            s.exec(delete(ParcelShape).where(col(ParcelShape.parcel_id) == parcela_id))
            s.delete(s.get(Parcel, parcela_id))
            s.commit()
        self._recargar()
        return [AjustesState.cargar, rx.toast.info("Parcela borrada")]

    @rx.event
    async def guardar_umbral(self, datos: dict):
        if aviso := await sin_permiso(self):
            return aviso
        sensor_id, minimo, maximo = int(datos["id"]), datos.get("minimo", ""), datos.get("maximo", "")
        try:
            mn = float(minimo.replace(",", ".")) if minimo.strip() else None
            mx = float(maximo.replace(",", ".")) if maximo.strip() else None
        except ValueError:
            return rx.toast.error("Los umbrales deben ser números")
        if mn is not None and mx is not None and mn >= mx:
            return rx.toast.error("El mínimo debe ser menor que el máximo")
        with Session(engine) as s:
            x = s.get(Sensor, sensor_id)
            x.min_value, x.max_value = mn, mx
            s.commit()
        self._recargar()
        return rx.toast.success("Umbrales guardados")


def fila_sensor(x) -> rx.Component:
    return rx.form(
        rx.hstack(
            rx.input(name="id", type="hidden", default_value=x["id"].to(str)),
            rx.text(x["nombre"], size="2", width="8em"),
            rx.input(name="minimo", default_value=x["min"], placeholder="mín", size="1", width="5em", inputmode="decimal"),
            rx.input(name="maximo", default_value=x["max"], placeholder="máx", size="1", width="5em", inputmode="decimal"),
            rx.text(x["unit"], size="1", color="var(--gray-10)"),
            rx.button("Guardar", size="1", variant="soft", type="submit"),
            align="center", wrap="wrap",
        ),
        on_submit=ParcelasState.guardar_umbral,
    )


def tarjeta(p) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.vstack(rx.heading(p["name"], size="4"), rx.hstack(rx.badge(p["crop"]), rx.badge(p["area"], variant="outline")), spacing="1"),
                rx.spacer(),
                rx.icon_button(rx.icon("pencil"), variant="soft", aria_label="Editar", on_click=ParcelasState.editar(p["id"])),
                rx.alert_dialog.root(
                    rx.alert_dialog.trigger(rx.icon_button(rx.icon("trash-2"), variant="soft", color_scheme="red", aria_label="Borrar")),
                    rx.alert_dialog.content(
                        rx.alert_dialog.title("¿Borrar la parcela?"),
                        rx.alert_dialog.description("Se borrarán también sus sensores, lecturas y alertas. No se puede deshacer."),
                        rx.hstack(rx.alert_dialog.cancel(rx.button("Cancelar", variant="soft", color_scheme="gray")),
                                  rx.alert_dialog.action(rx.button("Borrar", color_scheme="red", on_click=ParcelasState.borrar(p["id"]))),
                                  justify="end", margin_top="1em"),
                    ),
                ),
                width="100%", align="start",
            ),
            rx.accordion.root(
                rx.accordion.item(
                    header="Umbrales de alerta",
                    content=rx.vstack(rx.foreach(ParcelasState.sensores, lambda x: rx.cond(x["parcel_id"] == p["id"], fila_sensor(x))), spacing="2"),
                ),
                collapsible=True, variant="ghost", width="100%",
            ),
            width="100%",
        ),
        width="100%",
    )


def formulario() -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.heading(rx.cond(ParcelasState.editando > 0, "Editar parcela", "Nueva parcela"), size="4"),
            rx.input(placeholder="Nombre", value=ParcelasState.nombre, on_change=ParcelasState.set_nombre, width="100%"),
            rx.input(placeholder="Cultivo (aguacate, tomate…)", value=ParcelasState.cultivo, on_change=ParcelasState.set_cultivo, width="100%"),
            rx.input(placeholder="Superficie en m²", value=ParcelasState.area, on_change=ParcelasState.set_area, inputmode="decimal", width="100%"),
            rx.cond(ParcelasState.error != "", rx.callout(ParcelasState.error, icon="triangle-alert", color_scheme="red")),
            rx.hstack(rx.button("Guardar", on_click=ParcelasState.guardar), rx.button("Cancelar", variant="soft", color_scheme="gray", on_click=ParcelasState.cancelar)),
            align="start",
        ),
        width="100%", max_width="520px",
    )


@rx.page(route="/parcelas", title="Agrovivo | Parcelas", on_load=ParcelasState.cargar)
def parcelas() -> rx.Component:
    visibles = rx.foreach(ParcelasState.lista, lambda p: rx.cond((AjustesState.parcela == "") | (AjustesState.parcela == p["name"]), tarjeta(p)))
    return pagina(
        rx.hstack(rx.heading("Parcelas", size="6"), rx.spacer(), rx.button(rx.icon("plus"), "Nueva parcela", on_click=ParcelasState.nueva), width="100%", align="center"),
        rx.cond(ParcelasState.editando != 0, formulario()),
        rx.cond(ParcelasState.lista.length() == 0, estado_vacio("sprout", "Aún no hay parcelas", "Pulsa «Nueva parcela» para crear la primera.")),
        rx.grid(visibles, columns=rx.breakpoints(initial="1", md="2"), spacing="4", width="100%"),
    )
