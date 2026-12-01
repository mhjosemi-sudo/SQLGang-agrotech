"""Asistente: preguntas en lenguaje natural sobre las parcelas, con sugerencias, seguimiento y órdenes de riego (parte D)."""
from typing import TypedDict

import reflex as rx

from ..components.estilo import tarjeta, titulo_seccion
from ..components.layout import pagina
from ..services.alertas_asistente import alertas_con_ayuda
from ..services.analisis import resumen_analisis
from ..services.asistente import AYUDA, responder
from ..services.riego_accion import regar
from ..state.sesion import SesionState, puede_editar
from ..state.datos import resumen_parcelas

SUGERENCIAS = ["¿Qué es lo más urgente?", "¿Qué parcela necesita agua?", "¿Qué hago con las alertas?", "¿Cuánta agua he ahorrado?", "Ayuda"]
SALUDO = "Hola, soy el asistente de Agrovivo. " + AYUDA


def _sin_riego(parcela_id: int, minutos: int):
    raise PermissionError("modo consulta")


class Mensaje(TypedDict):
    quien: str  # tu | asistente
    texto: str


class AsistenteState(rx.State):
    pregunta: str = ""
    chat: list[Mensaje] = [{"quien": "asistente", "texto": SALUDO}]
    recordadas: list[str] = []  # parcelas de las que se habló, para «¿y la temperatura?»

    @rx.event
    def set_pregunta(self, v: str):
        self.pregunta = v

    def _contestar(self, texto: str, puede_regar: bool):
        try:
            respuesta, self.recordadas = responder(texto, resumen_parcelas(), alertas_con_ayuda(), resumen_analisis(), self.recordadas,
                                                   regar if puede_regar else _sin_riego)
        except PermissionError:
            respuesta = "Estás en modo consulta: el riego solo lo puede poner el agricultor."
        self.chat = self.chat + [{"quien": "tu", "texto": texto.strip()}, {"quien": "asistente", "texto": respuesta}]

    async def _puede_regar(self) -> bool:
        sesion = await self.get_state(SesionState)
        return sesion._leer() and puede_editar(sesion.rol)

    @rx.event
    async def preguntar(self):
        if self.pregunta.strip():
            self._contestar(self.pregunta, await self._puede_regar())
            self.pregunta = ""

    @rx.event
    async def sugerencia(self, texto: str):
        self._contestar(texto, await self._puede_regar())

    @rx.event
    def limpiar(self):
        self.chat = [{"quien": "asistente", "texto": SALUDO}]
        self.recordadas = []


def burbuja(m) -> rx.Component:
    texto = rx.text(m["texto"], size="2", white_space="pre-wrap")
    return rx.cond(
        m["quien"] == "tu",
        rx.hstack(rx.spacer(), tarjeta(texto, oscura=True, max_width="85%", padding="0.7em 1em"), width="100%"),
        rx.hstack(tarjeta(texto, max_width="85%", padding="0.7em 1em"), rx.spacer(), width="100%"),
    )


@rx.page(route="/asistente", title="Agrovivo | Asistente")
def asistente() -> rx.Component:
    return pagina(
        titulo_seccion("Asistente", "pregunta · con los datos reales de tus parcelas"),
        rx.vstack(rx.foreach(AsistenteState.chat, burbuja), width="100%", spacing="3"),
        rx.hstack(*[rx.button(s, variant="soft", size="1", on_click=AsistenteState.sugerencia(s)) for s in SUGERENCIAS],
                  rx.button(rx.icon("trash-2", size=14), "Borrar chat", variant="outline", size="1", on_click=AsistenteState.limpiar),
                  wrap="wrap", spacing="2", margin_top="1em"),
        rx.form(
            rx.hstack(
                rx.input(placeholder="Pregunta lo que quieras o da una orden: «riega los tomates»", value=AsistenteState.pregunta,
                         on_change=AsistenteState.set_pregunta, flex="1", size="3"),
                rx.button("Preguntar", type="submit", size="3"),
                width="100%"),
            on_submit=lambda _: AsistenteState.preguntar(), width="100%", margin_top="0.6em"),
    )
