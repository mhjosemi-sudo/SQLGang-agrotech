"""Panel en tiempo real: una ficha por parcela y una por sensor, que se refrescan solas cada 5 s."""
import asyncio
import time

import reflex as rx

from ..components.estilo import barra, consulta, estado, etiqueta_sql, numero, tarjeta, titulo_seccion
from ..components.layout import pagina
from ..components.vivo import tic
from ..services.riego_accion import regar
from ..state.datos import ParcelaFila, resumen_parcelas
from ..state.sesion import SesionState, sin_permiso


class PanelState(rx.State):
    parcelas: list[ParcelaFila] = []
    cargado: bool = False
    _ultimo: float = 0.0  # cuándo empezó el último refresco en curso (0 = ninguno)

    # resumen_parcelas() consulta la BD y la previsión de lluvia: va en un hilo para no frenar al servidor.
    @rx.event(background=True)
    async def cargar(self):
        datos = await asyncio.to_thread(resumen_parcelas)
        async with self:
            self.parcelas = datos
            self.cargado = True

    @rx.event
    async def regar_ahora(self, parcela_id: int, minutos: int, nombre: str):
        if aviso := await sin_permiso(self):
            return aviso
        regar(parcela_id, minutos)
        return [rx.toast.success(f"Riego de {minutos} min en marcha en {nombre}"), PanelState.ver_riego]

    @rx.event(background=True)
    async def ver_riego(self):
        """Tras regar, vuelve a leer a los pocos segundos para que se vea subir la humedad sin esperar al refresco."""
        for espera in (1, 7):
            await asyncio.sleep(espera)
            datos = await asyncio.to_thread(resumen_parcelas)
            async with self:
                self.parcelas = datos

    @rx.event(background=True)
    async def refrescar(self):
        """Un refresco; lo llama el reloj de la página cada 15 s. Si hay otro empezado hace menos de 10 s, se salta (el candado caduca solo)."""
        async with self:
            if time.monotonic() - self._ultimo < 10:
                return
            self._ultimo = time.monotonic()
        datos = await asyncio.to_thread(resumen_parcelas)
        async with self:
            self.parcelas = datos
            self.cargado = True
            self._ultimo = 0.0


def _color_barra(e) -> rx.Var:
    return rx.match(e, ("critica", "red"), ("aviso", "amber"), ("sin_datos", "gray"), "green")


def _estado_sensor(x) -> rx.Component:
    return rx.cond(
        x["estado"] == "sin_datos",
        rx.badge(rx.icon("wifi-off", size=14), "Sin datos", color_scheme="gray", variant="soft", size="2"),
        estado(x["estado"]),
    )


def ficha_sensor(x) -> rx.Component:
    """Ficha sencilla: qué se mide, el número grande y una palabra de estado."""
    return tarjeta(
        rx.vstack(
            rx.text(rx.match(x["tipo"], ("temperature", "Temperatura"), ("air_humidity", "Humedad del aire"), "Humedad del suelo"),
                    weight="bold", size="2"),
            numero(x["cifra"], x["unidad"]),
            barra(x["pct"], _color_barra(x["estado"])),
            rx.hstack(_estado_sensor(x), rx.spacer(), rx.text(x["hace"], size="1", class_name="agro-unidad"), width="100%", align="center", wrap="wrap"),
            spacing="2",
            width="100%",
        ),
        padding="1rem",
    )


def ficha_riego(p) -> rx.Component:
    """Estado del riego de la parcela y botón para regar cuando el suelo lo necesita."""
    return tarjeta(
        rx.vstack(
            rx.hstack(rx.icon("droplets", color="var(--agro-oro)"), rx.text("Riego", weight="bold", size="2"), align="center"),
            rx.text(p["riego"], weight="bold", size="5"),
            rx.text(p["motivo"], size="1", class_name="agro-unidad"),
            rx.cond(
                p["minutos"] > 0,
                rx.cond(
                    SesionState.es_agricultor,
                    rx.button(rx.icon("droplets", size=16), "Regar ahora", on_click=PanelState.regar_ahora(p["id"], p["minutos"], p["name"]),
                              size="2", width="100%"),
                    rx.text("Modo consulta: el riego lo pone el agricultor", size="1", weight="bold"),
                ),
                rx.text("El suelo está bien: no hace falta regar", size="1", weight="bold"),
            ),
            rx.text(p["ultimo_riego"], size="1", class_name="agro-unidad"),
            spacing="2",
            width="100%",
        ),
        oscura=True,
        padding="1rem",
    )


def bloque_parcela(p) -> rx.Component:
    return rx.vstack(
        rx.vstack(etiqueta_sql(p["crop"]), rx.heading(p["name"], size="6"), spacing="0"),
        rx.cond(
            p["sensores"].length() > 0,
            rx.grid(
                rx.foreach(p["sensores"], lambda x: rx.cond(x["tipo"] != "light", ficha_sensor(x))),  # la luz no hace falta aquí: se ve en Histórico
                ficha_riego(p),
                columns=rx.breakpoints(initial="1", sm="2", lg="4"), spacing="3", width="100%"),
            tarjeta(rx.text("Esta parcela aún no tiene sensores. Añádelos en Parcelas.", class_name="agro-unidad")),
        ),
        spacing="3",
        width="100%",
        padding_bottom="1em",
    )


@rx.page(route="/", title="Agrovivo | Panel", on_load=PanelState.cargar)
def dashboard() -> rx.Component:
    return pagina(
        tic(PanelState.refrescar, 15000, "panel"),
        titulo_seccion("Panel en tiempo real", "panel · se actualiza cada 5 s"),
        rx.cond(
            PanelState.cargado,
            rx.cond(
                PanelState.parcelas.length() > 0,
                rx.vstack(rx.foreach(PanelState.parcelas, bloque_parcela), spacing="5", width="100%"),
                tarjeta(rx.text("Todavía no hay parcelas. Crea la primera en Parcelas o arranca el simulador.",
                                class_name="agro-unidad")),
            ),
            rx.center(rx.spinner(size="3"), padding="3em", width="100%"),
        ),
    )
