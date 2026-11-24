"""Gráfico histórico por sensor (parte B). TODO(B): rango de fechas, varios sensores, exportar."""
import reflex as rx
from sqlmodel import Session, select

from ..components.layout import pagina
from ..db import engine
from ..models import Parcel, Sensor
from ..state.datos import ETIQUETAS, serie


class HistoricoState(rx.State):
    opciones: dict[str, int] = {}  # "Parcela · Tipo" -> sensor_id
    elegido: str = ""
    datos: list[dict] = []

    @rx.event
    def cargar(self):
        with Session(engine) as s:
            nombres = {p.id: p.name for p in s.exec(select(Parcel))}
            self.opciones = {f"{nombres[x.parcel_id]} · {ETIQUETAS.get(x.type, x.type)}": x.id for x in s.exec(select(Sensor))}
        if self.opciones and not self.elegido:
            self.elegido = next(iter(self.opciones))
        self._actualizar()

    @rx.event
    def elegir(self, nombre: str):
        self.elegido = nombre
        self._actualizar()

    def _actualizar(self):
        self.datos = serie(self.opciones[self.elegido]) if self.elegido in self.opciones else []


@rx.page(route="/historico", title="Agrovivo | Histórico", on_load=HistoricoState.cargar)
def historico() -> rx.Component:
    return pagina(
        rx.heading("Histórico", size="6"),
        rx.select(HistoricoState.opciones.keys(), value=HistoricoState.elegido, on_change=HistoricoState.elegir),
        rx.cond(
            HistoricoState.datos.length() > 0,
            rx.recharts.responsive_container(
                rx.recharts.line_chart(
                    rx.recharts.line(data_key="valor", stroke="#2f9e44", dot=False),
                    rx.recharts.x_axis(data_key="hora"),
                    rx.recharts.y_axis(),
                    rx.recharts.graphing_tooltip(),
                    data=HistoricoState.datos,
                ),
                width="100%", height=320,
            ),
            rx.text("Aún no hay datos. Arranca el simulador: python scripts/simulador.py --historico 3"),
        ),
    )
