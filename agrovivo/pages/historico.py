"""Histórico: varios sensores de una parcela en el mismo gráfico, por rango de fechas, con resumen y descarga en CSV."""
from datetime import datetime, timezone

import reflex as rx
from sqlmodel import Session, select

from ..components.estilo import COLORES, COLORES_SENSOR, consulta, etiqueta_sql, tarjeta, titulo_seccion
from ..components.layout import pagina
from ..components.vivo import tic
from ..db import engine
from ..models import Parcel
from ..state.datos import ETIQUETAS
from ..state.historico import RANGOS, TIPOS, ResumenTipo, a_csv, etiquetas_riegos, historico_parcela, intervalo

COLOR_TIPO = {"temperature": COLORES_SENSOR["temperatura"], "air_humidity": COLORES_SENSOR["humedad_ambiente"],
              "soil_moisture": COLORES_SENSOR["humedad_suelo"], "light": COLORES_SENSOR["luminosidad"]}
UNIDAD = {"temperature": "°C", "air_humidity": "%", "soil_moisture": "%", "light": "lx"}
PERSONALIZADO = "Fechas"  # rango a mano (corto para que quepa en el móvil)


class HistoricoState(rx.State):
    parcelas: dict[str, int] = {}  # nombre -> id
    parcela: str = ""
    rango: str = "24 h"
    desde_txt: str = ""  # AAAA-MM-DD (solo en «Personalizado»)
    hasta_txt: str = ""
    tipos: list[str] = ["temperature", "soil_moisture"]
    puntos: list[dict] = []
    resumen: list[ResumenTipo] = []
    riegos: list[str] = []  # tramos del gráfico en los que se regó
    error: str = ""
    cargado: bool = False

    @rx.event
    def cargar(self):
        with Session(engine) as s:
            self.parcelas = {p.name: p.id for p in s.exec(select(Parcel))}
        if self.parcela not in self.parcelas:
            self.parcela = next(iter(self.parcelas), "")
        hoy = datetime.now().date().isoformat()
        self.desde_txt = self.desde_txt or hoy
        self.hasta_txt = self.hasta_txt or hoy
        self._actualizar()
        self.cargado = True

    @rx.event
    def refrescar(self):
        """Reloj de la página: pone al día el gráfico con las últimas lecturas (no en rangos de fechas elegidas a mano)."""
        if self.cargado and self.rango != PERSONALIZADO:
            self._actualizar()

    @rx.event
    def elegir_parcela(self, nombre: str):
        self.parcela = nombre
        self._actualizar()

    @rx.event
    def elegir_rango(self, rango: str | list[str]):
        self.rango = rango if isinstance(rango, str) else rango[0]  # el control de segmentos admite lista
        self._actualizar()

    @rx.event
    def set_desde(self, v: str):
        self.desde_txt = v
        self._actualizar()

    @rx.event
    def set_hasta(self, v: str):
        self.hasta_txt = v
        self._actualizar()

    @rx.event
    def alternar_tipo(self, tipo: str):
        if tipo in self.tipos:
            if len(self.tipos) > 1:  # siempre queda al menos una línea
                self.tipos = [t for t in self.tipos if t != tipo]
        else:
            self.tipos = [t for t in TIPOS if t in self.tipos or t == tipo]

    @rx.event
    def descargar_csv(self):
        nombre = self.parcela.lower().replace(" ", "-") or "parcela"
        return rx.download(data=a_csv(self.puntos, self.tipos), filename=f"historico-{nombre}.csv")

    def _actualizar(self):
        self.puntos, self.resumen, self.riegos, self.error = [], [], [], ""
        if self.parcela not in self.parcelas:
            return
        rango = intervalo(self.rango, self.desde_txt, self.hasta_txt, datetime.now(timezone.utc))
        if isinstance(rango, str):
            self.error = rango
            return
        self.puntos, self.resumen = historico_parcela(self.parcelas[self.parcela], *rango)
        self.riegos = etiquetas_riegos(self.parcelas[self.parcela], *rango)


def _chip(tipo: str) -> rx.Component:
    activo = HistoricoState.tipos.contains(tipo)
    return rx.button(
        rx.box(width="10px", height="10px", border_radius="50%", background=COLOR_TIPO[tipo]),
        ETIQUETAS[tipo],
        rx.cond(activo, rx.icon("check", size=14), rx.fragment()),
        variant=rx.cond(activo, "soft", "outline"), color_scheme="gray", size="2", radius="full",
        on_click=HistoricoState.alternar_tipo(tipo), aria_pressed=activo,
    )


def _linea(tipo: str) -> rx.Component:
    return rx.recharts.line(
        data_key=tipo, name=f"{ETIQUETAS[tipo]} ({UNIDAD[tipo]})", stroke=COLOR_TIPO[tipo], stroke_width=2, dot=False,
        y_axis_id="luz" if tipo == "light" else "izq", hide=~HistoricoState.tipos.contains(tipo),
        connect_nulls=True, is_animation_active=False, type_="monotone",
    )


def _grafico() -> rx.Component:
    eje = COLORES["tierra"]
    return tarjeta(
        rx.recharts.line_chart(
            *[_linea(t) for t in TIPOS],
            rx.recharts.cartesian_grid(stroke_dasharray="3 3", stroke=COLORES["paja"]),
            rx.recharts.x_axis(data_key="hora", stroke=eje, min_tick_gap=24, tick={"fontSize": 11}),
            rx.recharts.y_axis(y_axis_id="izq", stroke=eje, width=36, tick={"fontSize": 11}),
            # la luz va en su propio eje (llega a 80 000 lx y aplastaría las demás líneas)
            rx.recharts.y_axis(y_axis_id="luz", orientation="right", stroke=COLOR_TIPO["light"],
                               width=48, tick={"fontSize": 11}, hide=~HistoricoState.tipos.contains("light")),
            rx.foreach(HistoricoState.riegos, lambda x: rx.recharts.reference_line(x=x, y_axis_id="izq", stroke=COLORES["azul"], stroke_dasharray="4 3", label="Riego")),
            rx.recharts.graphing_tooltip(),  # la leyenda son los botones de colores de arriba
            data=HistoricoState.puntos,
            margin={"top": 8, "right": 4, "left": 0, "bottom": 0},
            # Reflex ya lo mete en un ResponsiveContainer: no envolverlo en otro (se quedan en bucle)
            width="100%", height=340,
        ),
        padding="1rem 0.5rem 0.5rem 0",
        width="100%", min_width="0", overflow="hidden",  # sin ancho el gráfico mide 0
    )


def _ficha_resumen(r: ResumenTipo) -> rx.Component:
    return tarjeta(
        rx.vstack(
            consulta(r["tipo"]),
            rx.text(r["nombre"], weight="bold"),
            rx.text("mín ", r["minimo"], " · máx ", r["maximo"], size="2"),
            rx.text("media ", r["media"], " · ", r["lecturas"], " lecturas", size="1", class_name="agro-unidad"),
            spacing="1",
        ),
        padding="0.9rem",
    )


def _filtros() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.select(HistoricoState.parcelas.keys(), value=HistoricoState.parcela, on_change=HistoricoState.elegir_parcela,
                      aria_label="Parcela"),
            rx.segmented_control.root(
                *[rx.segmented_control.item(r, value=r) for r in [*RANGOS, PERSONALIZADO]],
                value=HistoricoState.rango, on_change=HistoricoState.elegir_rango, size="1",
                width=rx.breakpoints(initial="100%", sm="auto"),
            ),
            wrap="wrap", spacing="3", align="center",
        ),
        rx.cond(
            HistoricoState.rango == PERSONALIZADO,
            rx.hstack(
                rx.text("Desde", size="2"), rx.input(type="date", value=HistoricoState.desde_txt, on_change=HistoricoState.set_desde),
                rx.text("hasta", size="2"), rx.input(type="date", value=HistoricoState.hasta_txt, on_change=HistoricoState.set_hasta),
                wrap="wrap", spacing="2", align="center",
            ),
        ),
        rx.hstack(*[_chip(t) for t in TIPOS], wrap="wrap", spacing="2"),
        spacing="3", width="100%", min_width="0",
    )


def _vacio(texto) -> rx.Component:
    return tarjeta(rx.hstack(rx.icon("chart-no-axes-combined", class_name="agro-unidad"), rx.text(texto, class_name="agro-unidad"),
                             align="center", spacing="3"))


@rx.page(route="/historico", title="Agrovivo | Histórico", on_load=HistoricoState.cargar)
def historico() -> rx.Component:
    return pagina(
        tic(HistoricoState.refrescar, 15000, "historico"),
        titulo_seccion("Histórico", "historico · varios sensores en el mismo gráfico"),
        rx.cond(
            ~HistoricoState.cargado,
            rx.center(rx.spinner(size="3"), padding="3em", width="100%"),
            rx.cond(
                HistoricoState.parcelas.length() == 0,
                _vacio("Todavía no hay parcelas. Crea una en Parcelas o arranca el simulador."),
                rx.vstack(
                    _filtros(),
                    rx.cond(
                        HistoricoState.error != "",
                        _vacio(HistoricoState.error),
                        rx.cond(
                            HistoricoState.puntos.length() > 0,
                            rx.vstack(
                                _grafico(),
                                rx.grid(rx.foreach(HistoricoState.resumen, _ficha_resumen),
                                        columns=rx.breakpoints(initial="2", lg="4"), spacing="3", width="100%"),
                                rx.hstack(
                                    etiqueta_sql("exportar"), rx.spacer(),
                                    rx.button(rx.icon("download", size=16), "Descargar CSV", variant="soft",
                                              on_click=HistoricoState.descargar_csv),
                                    width="100%", align="center",
                                ),
                                spacing="3", width="100%",
                            ),
                            _vacio("No hay lecturas en ese rango. Prueba con otro o arranca el simulador: "
                                   "python scripts/simulador.py --historico 3"),
                        ),
                    ),
                    spacing="4", width="100%",
                ),
            ),
        ),
    )
