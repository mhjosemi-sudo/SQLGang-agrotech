"""Marco común de todas las páginas: menú lateral/hamburguesa y selector de parcela."""
import reflex as rx
from sqlmodel import Session, func, select

from ..db import datos_ejemplo_al_dia, engine
from .vivo import tic
from .estilo import TEMA, estilo_global, etiqueta_sql, marca
from ..models import Alert, Parcel
from ..state.sesion import SesionState

ENLACES = [("Panel", "/", "layout-dashboard"), ("Histórico", "/historico", "chart-line"), ("Parcelas", "/parcelas", "sprout"), ("Dibujar parcela", "/mapa", "map-pin"),
           ("Alertas", "/alertas", "bell"), ("Riego inteligente", "/inteligencia", "droplets"), ("Asistente", "/asistente", "message-circle"), ("Ajustes", "/ajustes", "settings")]
TODAS = "Todas las parcelas"


class AjustesState(rx.State):
    """Preferencias de la persona, guardadas en su navegador (sobreviven a recargas)."""
    parcela: str = rx.LocalStorage("", name="agro_parcela")  # nombre de la parcela elegida; "" = todas
    opciones: list[str] = []
    n_alertas: int = 0

    @rx.event
    def cargar(self):
        datos_ejemplo_al_dia()  # cada media hora suma las lecturas de ejemplo nuevas (si no toca, no hace nada)
        with Session(engine) as s:
            self.opciones = [TODAS] + [p.name for p in s.exec(select(Parcel))]
            self.n_alertas = s.exec(select(func.count()).select_from(Alert).where(Alert.resolved == False)).one()  # noqa: E712

    @rx.event
    def elegir_parcela(self, nombre: str):
        self.parcela = "" if nombre == TODAS else nombre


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
        rx.vstack(marca("6"), etiqueta_sql("agrovivo"), spacing="1", padding_bottom="1em"),
        *[_enlace(*e) for e in ENLACES],
        rx.spacer(),
        rx.text("Parcela activa", size="1", color="var(--gray-10)"),
        rx.select(AjustesState.opciones, value=AjustesState.parcela_visible, on_change=AjustesState.elegir_parcela, width="100%"),
        rx.hstack(
            rx.icon("circle-user-round", size=18),
            rx.vstack(rx.text(SesionState.usuario, size="2", weight="bold"),
                      rx.text(rx.cond(SesionState.es_agricultor, "puede editar", "solo consulta"), size="1", class_name="agro-consulta"),
                      spacing="0"),
            rx.spacer(),
            rx.button(rx.icon("log-out", size=16), "Salir", variant="soft", size="2", on_click=SesionState.salir),
            width="100%", align="center", padding_top="0.6em", border_top="var(--agro-borde)", margin_top="0.4em",
        ),
        height="100%", width="100%", spacing="1", align="start",
    )


def pagina(*contenido: rx.Component) -> rx.Component:
    return rx.theme(
        estilo_global(),
        # Sin sesión no se pinta la página: solo un spinner mientras comprueba el token o manda a /login
        rx.cond(
            SesionState.logueado,
            rx.box(
                tic(AjustesState.cargar, 30000, "menu"),  # parcelas nuevas y contador de alertas en vivo
                # Escritorio: barra lateral fija
                rx.box(_menu(), display=["none", "none", "block"], position="fixed", top="0", left="0", bottom="0", width="250px",
                       padding="1.2em", background="var(--agro-papel)", border_right="var(--agro-borde)"),
                # Móvil: barra superior con menú hamburguesa
                rx.hstack(
                    rx.drawer.root(
                        rx.drawer.trigger(rx.icon_button(rx.icon("menu"), variant="soft", aria_label="Abrir menú")),
                        rx.drawer.overlay(),
                        rx.drawer.portal(rx.drawer.content(rx.box(_menu(), padding="1.2em", height="100%"), width="280px", height="100%")),
                        direction="left",
                    ),
                    marca("5"),
                    display=["flex", "flex", "none"], align="center", padding="0.8em", border_bottom="1px solid var(--gray-5)",
                    position="sticky", top="0", z_index="5", background="var(--color-background)",
                ),
                rx.box(rx.vstack(*contenido, spacing="4", width="100%", max_width="1100px"), padding=["1em", "1.5em", "2em"],
                       margin_left=["0", "0", "250px"]),
                on_mount=AjustesState.cargar, min_height="100vh",
            ),
            rx.center(rx.spinner(size="3"), min_height="100vh", on_mount=SesionState.comprobar),
        ),
        has_background=True, **TEMA,  # estilo fijo del equipo (docs/estilo.md)
    )


def estado_vacio(icono: str, titulo: str, ayuda: str) -> rx.Component:
    return rx.center(rx.vstack(rx.icon(icono, size=36, color="var(--gray-8)"), rx.text(titulo, weight="bold"),
                               rx.text(ayuda, size="2", color="var(--gray-10)"), align="center"), padding="2em", width="100%")
