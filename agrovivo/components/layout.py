"""Marco común de todas las páginas: menú lateral/hamburguesa, selector de parcela y personalización (parte C)."""
import reflex as rx
from sqlmodel import Session, func, select

from ..db import engine
from ..models import Alert, Parcel

ENLACES = [("Panel", "/", "layout-dashboard"), ("Histórico", "/historico", "chart-line"), ("Parcelas", "/parcelas", "sprout"), ("Dibujar parcela", "/mapa", "map-pin"),
           ("Alertas", "/alertas", "bell"), ("Riego inteligente", "/inteligencia", "droplets"), ("Ajustes", "/ajustes", "settings")]
ACENTOS = ["green", "teal", "blue", "violet", "orange", "crimson"]
TODAS = "Todas las parcelas"


class AjustesState(rx.State):
    """Preferencias de la persona, guardadas en su navegador (sobreviven a recargas)."""
    acento: str = rx.LocalStorage("green", name="agro_acento")
    modo: str = rx.LocalStorage("light", name="agro_modo")
    parcela: str = rx.LocalStorage("", name="agro_parcela")  # nombre de la parcela elegida; "" = todas
    opciones: list[str] = []
    n_alertas: int = 0

    @rx.event
    def cargar(self):
        with Session(engine) as s:
            self.opciones = [TODAS] + [p.name for p in s.exec(select(Parcel))]
            self.n_alertas = s.exec(select(func.count()).select_from(Alert).where(Alert.resolved == False)).one()  # noqa: E712

    @rx.event
    def elegir_parcela(self, nombre: str):
        self.parcela = "" if nombre == TODAS else nombre

    @rx.event
    def set_acento(self, v: str):
        self.acento = v

    @rx.event
    def alternar_modo(self):
        self.modo = "dark" if self.modo == "light" else "light"

    @rx.var
    def parcela_visible(self) -> str:
        return self.parcela or TODAS


def _enlace(nombre: str, ruta: str, icono: str) -> rx.Component:
    contador = (rx.cond(AjustesState.n_alertas > 0, rx.badge(AjustesState.n_alertas, color_scheme="red", variant="solid", radius="full"))
                if nombre == "Alertas" else rx.fragment())
    return rx.link(
        rx.hstack(rx.icon(icono, size=18), rx.text(nombre, size="3"), rx.spacer(), contador, align="center", width="100%",
                  padding="0.55em 0.8em", border_radius="var(--radius-3)", _hover={"background": "var(--accent-4)"}),
        href=ruta, underline="none", color="var(--gray-12)", width="100%",
    )


def _menu() -> rx.Component:
    return rx.vstack(
        rx.hstack(rx.box(rx.icon("leaf", size=20, color="white"), background="var(--accent-9)", padding="0.4em", border_radius="var(--radius-3)"),
                  rx.heading("Agrovivo", size="5"), align="center", padding_bottom="1em"),
        *[_enlace(*e) for e in ENLACES],
        rx.spacer(),
        rx.text("Parcela activa", size="1", color="var(--gray-10)"),
        rx.select(AjustesState.opciones, value=AjustesState.parcela_visible, on_change=AjustesState.elegir_parcela, width="100%"),
        rx.button(rx.cond(AjustesState.modo == "dark", rx.icon("sun", size=16), rx.icon("moon", size=16)),
                  rx.cond(AjustesState.modo == "dark", "Modo claro", "Modo oscuro"),
                  variant="soft", width="100%", on_click=AjustesState.alternar_modo),
        height="100%", width="100%", spacing="1", align="start",
    )


def pagina(*contenido: rx.Component) -> rx.Component:
    return rx.theme(
        rx.box(
            # Escritorio: barra lateral fija
            rx.box(_menu(), display=["none", "none", "block"], position="fixed", top="0", left="0", bottom="0", width="250px",
                   padding="1.2em", background="var(--gray-2)", border_right="1px solid var(--gray-5)"),
            # Móvil: barra superior con menú hamburguesa
            rx.hstack(
                rx.drawer.root(
                    rx.drawer.trigger(rx.icon_button(rx.icon("menu"), variant="soft", aria_label="Abrir menú")),
                    rx.drawer.overlay(),
                    rx.drawer.portal(rx.drawer.content(rx.box(_menu(), padding="1.2em", height="100%"), width="280px", height="100%")),
                    direction="left",
                ),
                rx.heading("🌱 Agrovivo", size="4"),
                display=["flex", "flex", "none"], align="center", padding="0.8em", border_bottom="1px solid var(--gray-5)",
                position="sticky", top="0", z_index="5", background="var(--color-background)",
            ),
            rx.box(rx.vstack(*contenido, spacing="4", width="100%", max_width="1100px"), padding=["1em", "1.5em", "2em"],
                   margin_left=["0", "0", "250px"]),
            on_mount=AjustesState.cargar, min_height="100vh",
        ),
        appearance=AjustesState.modo, accent_color=AjustesState.acento, radius="large", has_background=True,
    )


def estado_vacio(icono: str, titulo: str, ayuda: str) -> rx.Component:
    return rx.center(rx.vstack(rx.icon(icono, size=36, color="var(--gray-8)"), rx.text(titulo, weight="bold"),
                               rx.text(ayuda, size="2", color="var(--gray-10)"), align="center"), padding="2em", width="100%")
