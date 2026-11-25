"""Punto de entrada de Reflex: crea la BBDD, monta la API y registra las páginas."""
import reflex as rx

from .api import api
from .db import init_db
from .pages import ajustes, alertas, asistente, dashboard, historico, inteligencia, login, mapa, no_encontrada, parcelas  # noqa: F401  (registran sus rutas con @rx.page)

init_db()
app = rx.App(
    api_transformer=api,
    head_components=[
        rx.el.link(rel="manifest", href="/manifest.json"),
        rx.el.meta(name="theme-color", content="#2f7d32"),
        rx.script("if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js')"),
    ],
)
