"""Página de inicio de sesión con el estilo del equipo. La lógica de la sesión está en state/sesion.py."""
import reflex as rx

from ..components.estilo import TEMA, estilo_global, etiqueta_sql, marca, tarjeta
from ..state.sesion import SesionState


def campo(etiqueta: str, nombre: str, *hijos, **props) -> rx.Component:
    return rx.vstack(
        rx.text(etiqueta, as_="label", html_for=nombre, size="2", weight="bold"),
        rx.input(*hijos, id=nombre, name=nombre, required=True, size="3", width="100%", **props),  # el id sirve también de ref para rx.set_value
        spacing="1",
        width="100%",
    )


def boton_ver_clave() -> rx.Component:
    """Ojo dentro del campo de contraseña para mostrarla u ocultarla."""
    texto = rx.cond(SesionState.mostrar_clave, "Ocultar contraseña", "Mostrar contraseña")
    return rx.input.slot(
        rx.icon_button(
            rx.cond(SesionState.mostrar_clave, rx.icon("eye-off", size=18), rx.icon("eye", size=18)),
            type="button",  # dentro del formulario: que no lo envíe
            variant="ghost",
            color_scheme="gray",
            on_click=SesionState.alternar_clave,
            aria_label=texto,
            aria_pressed=SesionState.mostrar_clave,
            title=texto,
        ),
        side="right",
    )


@rx.page(route="/login", title="Agrovivo | Entrar", on_load=SesionState.si_ya_entro)
def login() -> rx.Component:
    return rx.theme(
        estilo_global(),
        rx.center(
            tarjeta(
                rx.form(
                    rx.vstack(
                        rx.vstack(marca("8"), etiqueta_sql("agrovivo · cuaderno de campo"), spacing="2"),
                        rx.text("Entra para ver tus parcelas", class_name="agro-unidad"),
                        campo("Usuario", "usuario", placeholder="agricultor", auto_complete="username", auto_focus=True),
                        campo(
                            "Contraseña",
                            "clave",
                            boton_ver_clave(),
                            type=rx.cond(SesionState.mostrar_clave, "text", "password"),
                            auto_complete="current-password",
                        ),
                        rx.cond(
                            SesionState.error != "",
                            rx.callout(SesionState.error, icon="triangle_alert", color_scheme="red", role="alert", width="100%"),
                        ),
                        rx.button("Entrar", rx.icon("arrow-right", color="var(--agro-oro)"), type="submit", size="3",
                                  width="100%", class_name="agro-pulsable"),
                        rx.text("Demo: agricultor / agro1234 · tecnico / tec1234", size="1", class_name="agro-consulta"),
                        spacing="4",
                        width="100%",
                    ),
                    on_submit=SesionState.entrar,
                    reset_on_submit=False,
                ),
                width="100%",
                max_width="400px",
                padding="1.5em",
            ),
            min_height="100vh",
            padding="1em",
        ),
        **TEMA,
    )
