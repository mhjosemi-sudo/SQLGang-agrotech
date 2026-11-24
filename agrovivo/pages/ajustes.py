"""Personalización: color, modo oscuro y parcela activa (parte C)."""
import reflex as rx

from ..components.layout import ACENTOS, AjustesState, pagina


@rx.page(route="/ajustes", title="Agrovivo | Ajustes")
def ajustes() -> rx.Component:
    return pagina(
        rx.heading("Ajustes", size="6"),
        rx.card(rx.vstack(
            rx.text("Color de la aplicación", weight="bold"),
            rx.hstack(*[rx.box(width="36px", height="36px", border_radius="50%", cursor="pointer", background=f"var(--{c}-9)",
                               border=rx.cond(AjustesState.acento == c, "3px solid var(--gray-12)", "3px solid transparent"),
                               on_click=AjustesState.set_acento(c), title=c) for c in ACENTOS], spacing="3", wrap="wrap"),
            rx.text("Apariencia", weight="bold", margin_top="1em"),
            rx.button(rx.cond(AjustesState.modo == "dark", "Cambiar a modo claro", "Cambiar a modo oscuro"), variant="soft", on_click=AjustesState.alternar_modo),
            rx.text("Parcela activa", weight="bold", margin_top="1em"),
            rx.select(AjustesState.opciones, value=AjustesState.parcela_visible, on_change=AjustesState.elegir_parcela),
            rx.text("Tus preferencias se guardan en este navegador.", size="1", color="var(--gray-10)"),
            align="start"), width="100%", max_width="520px"),
    )
