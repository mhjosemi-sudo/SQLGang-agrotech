"""Punto de entrada de Reflex: crea la BBDD, monta la API y registra las páginas."""
import reflex as rx

from .api import api
from .db import init_db
from .pages import ajustes, alertas, dashboard, historico, inteligencia, parcelas  # noqa: F401  (registran sus rutas con @rx.page)

init_db()
app = rx.App(api_transformer=api)
