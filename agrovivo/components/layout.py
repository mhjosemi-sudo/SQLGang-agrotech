"""Marco común de todas las páginas: menú, usuario y ancho adaptable a móvil (parte C).

Las páginas que usan pagina() solo se muestran con la sesión iniciada; si no, llevan a /login.
Importar SesionState aquí registra además la ruta /login.
"""
import reflex as rx

from ..pages.login import SesionState

ENLACES = [("Panel", "/"), ("Histórico", "/historico"), ("Parcelas", "/parcelas"), ("Alertas", "/alertas"), ("Riego IA", "/inteligencia")]


def usuario_actual() -> rx.Component:
    return rx.hstack(
        rx.badge(SesionState.rol, color_scheme=rx.cond(SesionState.es_agricultor, "green", "blue")),
        rx.text(SesionState.usuario, size="2"),
        rx.button("Salir", on_click=SesionState.salir, size="1", variant="soft"),
        align="center",
        spacing="2",
    )


def pagina(*contenido: rx.Component) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.heading("🌱 Agrovivo", size="5"),
            rx.spacer(),
            rx.hstack(*[rx.link(n, href=h, size="2") for n, h in ENLACES], spacing="4", wrap="wrap"),
            rx.cond(SesionState.logueado, usuario_actual()),
            width="100%", align="center", padding="1em", wrap="wrap", spacing="4",
            border_bottom="1px solid var(--gray-6)",
        ),
        rx.container(
            # Hasta que el navegador recupera el estado no se sabe si hay sesión: esperar evita echar al usuario al recargar.
            rx.cond(
                rx.State.is_hydrated,
                rx.cond(
                    SesionState.logueado,
                    rx.vstack(*contenido, spacing="4", width="100%"),
                    rx.text("Necesitas iniciar sesión…", on_mount=rx.redirect("/login")),
                ),
                rx.center(rx.spinner(size="3"), padding="3em"),
            ),
            size="4", padding_y="1.5em",
        ),
    )
