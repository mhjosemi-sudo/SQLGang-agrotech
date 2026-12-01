"""Sesión de la web: usa el token firmado de auth.py, guardado en el navegador y comprobado siempre en el servidor."""
import reflex as rx
from sqlmodel import Session, select

from ..auth import crear_token, leer_token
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


async def sin_permiso(estado: rx.State):
    """None si quien usa la web puede editar; si no, el aviso de error. Se comprueba en el servidor, no solo ocultando botones."""
    sesion = await estado.get_state(SesionState)
    if sesion._leer() and puede_editar(sesion.rol):
        return None
    return rx.toast.error("Modo consulta: solo el agricultor puede hacer cambios")


class SesionState(rx.State):
    token: str = rx.LocalStorage("", name="agro_token")  # firmado: si el navegador lo toca, deja de valer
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

    def _leer(self) -> bool:
        datos = leer_token(self.token) if self.token else None
        self.usuario, self.rol = (datos["u"], datos["r"]) if datos else ("", "")
        return datos is not None

    @rx.event
    def comprobar(self):
        """Al abrir cualquier página: sin sesión válida, a /login."""
        if not self._leer():
            self.token = ""
            return rx.redirect("/login")

    @rx.event
    def si_ya_entro(self):
        if self._leer():
            return rx.redirect("/")

    @rx.event
    def entrar(self, datos: dict):
        sesion = autenticar(datos.get("usuario", ""), datos.get("clave", ""))
        if sesion is None:
            self.error = "Usuario o contraseña incorrectos"
            return rx.set_value("clave", "")
        self.token = crear_token(sesion["username"], sesion["role"])
        self.usuario, self.rol, self.error, self.mostrar_clave = sesion["username"], sesion["role"], "", False
        return rx.redirect("/")

    @rx.event
    def alternar_clave(self):
        self.mostrar_clave = not self.mostrar_clave

    @rx.event
    def salir(self):
        self.token, self.usuario, self.rol, self.error = "", "", "", ""
        return rx.redirect("/login")
