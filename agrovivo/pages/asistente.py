"""Asistente: preguntas en lenguaje natural sobre las parcelas y sus datos (parte D)."""
from typing import TypedDict

import reflex as rx

from ..components.estilo import tarjeta, titulo_seccion
from ..components.layout import pagina
from ..services.asistente import AYUDA, responder
from ..state.datos import alertas_abiertas, resumen_parcelas


class Mensaje(TypedDict):
    quien: str  # tu | asistente
    texto: str


class AsistenteState(rx.State):
    pregunta: str = ""
    chat: list[Mensaje] = [{"quien": "asistente", "texto": "Hola, soy el asistente de Agrovivo. " + AYUDA}]

    @rx.event
    def set_pregunta(self, v: str):
        self.pregunta = v

    @rx.event
    def preguntar(self):
        if not self.pregunta.strip():
            return
        respuesta = responder(self.pregunta, resumen_parcelas(), alertas_abiertas())
        self.chat = self.chat + [{"quien": "tu", "texto": self.pregunta.strip()}, {"quien": "asistente", "texto": respuesta}]
        self.pregunta = ""


def burbuja(m) -> rx.Component:
    return rx.cond(
        m["quien"] == "tu",
        rx.hstack(rx.spacer(), tarjeta(rx.text(m["texto"], size="2"), oscura=True, max_width="85%", padding="0.7em 1em"), width="100%"),
        rx.hstack(tarjeta(rx.text(m["texto"], size="2"), max_width="85%", padding="0.7em 1em"), rx.spacer(), width="100%"),
    )


@rx.page(route="/asistente", title="Agrovivo | Asistente")
def asistente() -> rx.Component:
    return pagina(
        titulo_seccion("Asistente", "pregunta · con los datos reales de tus parcelas"),
        rx.vstack(rx.foreach(AsistenteState.chat, burbuja), width="100%", spacing="3"),
        rx.form(
            rx.hstack(
                rx.input(placeholder="¿Cómo va el aguacate?", value=AsistenteState.pregunta, on_change=AsistenteState.set_pregunta, flex="1", size="3"),
                rx.button("Preguntar", type="submit", size="3"),
                width="100%"),
            on_submit=lambda _: AsistenteState.preguntar(), width="100%", margin_top="1em"),
    )
