"""Marco común de todas las páginas: menú y ancho adaptable a móvil (parte C)."""
import reflex as rx

ENLACES = [("Panel", "/"), ("Histórico", "/historico"), ("Parcelas", "/parcelas"), ("Alertas", "/alertas"), ("Riego IA", "/inteligencia")]


def pagina(*contenido: rx.Component) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.heading("🌱 Agrovivo", size="5"),
            rx.spacer(),
            rx.hstack(*[rx.link(n, href=h, size="2") for n, h in ENLACES], spacing="4", wrap="wrap"),
            width="100%", align="center", padding="1em", wrap="wrap",
            border_bottom="1px solid var(--gray-6)",
        ),
        rx.container(rx.vstack(*contenido, spacing="4", width="100%"), size="4", padding_y="1.5em"),
    )
