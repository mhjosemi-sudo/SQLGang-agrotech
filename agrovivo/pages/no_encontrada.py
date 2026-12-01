"""Página 404 con el estilo del equipo: la «consulta» de la ruta no devuelve filas. Es pública (no pide sesión)."""
import reflex as rx

from ..components.estilo import TEMA, estilo_global, etiqueta_sql, marca, tarjeta


@rx.page(route="404", title="Agrovivo | Página no encontrada")
def no_encontrada() -> rx.Component:
    return rx.theme(
        estilo_global(),
        rx.center(
            tarjeta(
                rx.vstack(
                    marca("6"),
                    rx.heading("404", size="9", class_name="agro-numero"),
                    tarjeta(
                        rx.text("SELECT * FROM paginas", class_name="agro-consulta"),
                        rx.text("WHERE ruta = '", rx.State.router.page.raw_path, "';", class_name="agro-consulta"),
                        rx.text("-- 0 filas", class_name="agro-unidad", margin_top="0.4em"),
                        oscura=True, padding="0.9em 1em", width="100%",
                    ),
                    rx.text("Esta página no existe o se ha movido. Vuelve al panel para seguir con tus parcelas.",
                            class_name="agro-unidad"),
                    rx.link(
                        rx.button("Volver al panel", rx.icon("arrow-right", color="var(--agro-oro)"), size="3",
                                  width="100%", class_name="agro-pulsable"),
                        href="/", width="100%",
                    ),
                    etiqueta_sql("agrovivo · error 404"),
                    spacing="4",
                    width="100%",
                ),
                width="100%",
                max_width="420px",
                padding="1.5em",
            ),
            min_height="100vh",
            padding="1em",
        ),
        **TEMA,
    )
