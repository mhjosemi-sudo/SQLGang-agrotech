"""Inicio de sesión y roles (parte C).

La sesión vive en el estado de Reflex, en el servidor: el navegador no puede cambiarse el rol.
TODO(A): cuando la API devuelva un token firmado, guardarlo aquí.
"""
import reflex as rx
from sqlmodel import Session, select

from ..components.estilo import TEMA, estilo_global, etiqueta_sql, marca, tarjeta
from ..db import check_password, engine
from ..models import User

ROLES_QUE_EDITAN = {"agricultor"}  # el técnico solo consulta


def autenticar(username: str, password: str) -> dict | None:
    """Devuelve {username, role} si el usuario y la contraseña son correctos; si no, None."""
    username = username.strip()
    if not username or not password:
        return None
    with Session(engine) as s:
        u = s.exec(select(User).where(User.username == username)).first()
        if not u or not check_password(password, u.password_hash):
            return None
        return {"username": u.username, "role": u.role}


def puede_editar(role: str) -> bool:
    return role in ROLES_QUE_EDITAN


class SesionState(rx.State):
    usuario: str = ""
    rol: str = ""
    error: str = ""
    mostrar_clave: bool = False

    @rx.var
    def logueado(self) -> bool:
        return self.usuario != ""

    @rx.var
    def es_agricultor(self) -> bool:
        return puede_editar(self.rol)

    @rx.event
    def entrar(self, datos: dict):
        sesion = autenticar(datos.get("usuario", ""), datos.get("clave", ""))
        if sesion is None:
            self.error = "Usuario o contraseña incorrectos"
            return rx.set_value("clave", "")
        self.usuario, self.rol, self.error = sesion["username"], sesion["role"], ""
        self.mostrar_clave = False
        return rx.redirect("/")

    @rx.event
    def alternar_clave(self):
        self.mostrar_clave = not self.mostrar_clave

    @rx.event
    def salir(self):
        self.usuario, self.rol, self.error = "", "", ""
        return rx.redirect("/login")

    @rx.event
    def si_ya_entro(self):
        if self.usuario:
            return rx.redirect("/")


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
