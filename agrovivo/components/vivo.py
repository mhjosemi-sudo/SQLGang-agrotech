"""Refresco en vivo: el navegador pulsa un botón oculto cada 15-30 segundos, mientras la página está abierta.

Lo lleva el navegador (no un bucle del servidor): si se corta la conexión o se sale de la página, para solo y vuelve a empezar al regresar.
"""
import reflex as rx


def tic(evento, cada_ms: int = 15000, nombre: str = "tic") -> rx.Component:
    """`nombre` debe ser único en la página. El botón oculto lanza `evento` cada `cada_ms` milisegundos."""
    ident = f"tic-{nombre}"
    js = (f"(function(){{var id='{ident}',k='__{ident}';if(window[k])clearInterval(window[k]);"
          f"window[k]=setInterval(function(){{var b=document.getElementById(id);if(b)b.click();else clearInterval(window[k]);}},{cada_ms});}})();")
    return rx.fragment(
        rx.button(id=ident, on_click=evento, display="none", aria_hidden="true", tab_index=-1),
        rx.script(js),
    )
