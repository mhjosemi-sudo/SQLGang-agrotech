"""Estilo común de Agrovivo (parte C). Guía completa en docs/estilo.md.

Toda página usa estos colores, letras y piezas. No se ponen colores sueltos (#hex) en otras páginas:
si falta algo, se añade aquí. Los colores salen del logo del equipo SQL Gang (azul marino, azul y dorado).
"""
import reflex as rx

# Colores de la marca. En componentes de Reflex usa los del tema (var(--accent-9), var(--gray-11)...);
# estos son para lo que el tema no cubre: gráficos, la marca y los detalles en dorado.
COLORES = {
    "marino": "#0f1b2d",       # fondo del modo oscuro y fondo de la marca
    "marino_claro": "#17283f",  # paneles del modo oscuro
    "azul": "#1f6fae",          # color principal (botones, enlaces, gráficos)
    "azul_claro": "#5aa9e6",    # texto «de código» y líneas secundarias de gráficos
    "dorado": "#e9a43a",        # solo detalles: marca, elemento activo del menú, valor destacado
    "naranja": "#d8891c",       # borde y sombra de lo dorado
}

# Colores de gráficos por sensor (el mismo sensor tiene el mismo color en toda la web).
COLORES_SENSOR = {
    "temperatura": "#e5484d",
    "humedad_suelo": "#1f6fae",
    "humedad_ambiente": "#5aa9e6",
    "luminosidad": "#e9a43a",
}

# Se pasa tal cual a rx.theme(...) en components/layout.py.
TEMA = {"accent_color": "blue", "gray_color": "slate", "radius": "large"}

LETRA = "'Figtree', system-ui, sans-serif"
LETRA_CODIGO = "'JetBrains Mono', ui-monospace, monospace"
LETRA_GOTICA = "'UnifrakturMaguntia', serif"  # solo para «SQL» en la marca, como en el logo

# Estados de alertas y sensores. Siempre icono + texto + color: nunca solo color.
NIVELES = {
    "ok": ("green", "circle-check", "Correcto"),
    "aviso": ("amber", "triangle-alert", "Aviso"),
    "critica": ("red", "octagon-alert", "Crítica"),
}

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&family=UnifrakturMaguntia&display=swap');
:root {{
  --marca-marino: {COLORES["marino"]}; --marca-marino-claro: {COLORES["marino_claro"]};
  --marca-azul: {COLORES["azul"]}; --marca-azul-claro: {COLORES["azul_claro"]};
  --marca-dorado: {COLORES["dorado"]}; --marca-naranja: {COLORES["naranja"]};
  --agro-curva: cubic-bezier(.2, .7, .2, 1);
}}
.radix-themes {{
  --default-font-family: {LETRA}; --heading-font-family: {LETRA}; --code-font-family: {LETRA_CODIGO};
}}
.radix-themes.dark, .dark .radix-themes {{
  --color-background: var(--marca-marino); --color-panel-solid: var(--marca-marino-claro);
}}
@keyframes agro-aparecer {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
.agro-aparecer {{ animation: agro-aparecer .4s var(--agro-curva) both; }}
.agro-pulsable {{ transition: transform .15s var(--agro-curva), box-shadow .2s var(--agro-curva); }}
.agro-pulsable:hover {{ transform: translateY(-2px); box-shadow: var(--shadow-4); }}
.agro-pulsable:active {{ transform: translateY(0) scale(.99); }}
.agro-numero {{ font-family: var(--code-font-family); font-variant-numeric: tabular-nums; }}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation-duration: .01ms !important; transition-duration: .01ms !important; }}
}}
"""


def estilo_global() -> rx.Component:
    """Letras, colores de marca y animaciones. Lo mete components/layout.py una vez por página."""
    return rx.el.style(CSS)


def marca(tamano: str = "5") -> rx.Component:
    """Marca de la web: espiga dorada sobre azul marino + «SQL Gang» (SQL en gótica dorada, como el logo).
    La imagen del logo del equipo no va en la web."""
    return rx.hstack(
        rx.center(
            rx.icon("wheat", size=20, color="var(--marca-dorado)"),
            background="var(--marca-marino)",
            border="1px solid var(--marca-naranja)",
            border_radius="var(--radius-3)",
            padding="0.4em",
        ),
        rx.heading(
            rx.el.span("SQL", font_family=LETRA_GOTICA, font_weight="400", color="var(--marca-dorado)",
                       text_shadow="0 1px 0 var(--marca-naranja)"),
            " Gang",
            size=tamano,
            weight="bold",
        ),
        align="center",
        spacing="2",
    )


def etiqueta_sql(texto: str) -> rx.Component:
    """Antetítulo de sección con aire de código SQL, como el logo: «-- humedad_suelo»."""
    return rx.text(f"-- {texto}", size="1", weight="medium", color="var(--accent-11)", font_family=LETRA_CODIGO)


def titulo_seccion(texto: str, sql: str) -> rx.Component:
    return rx.vstack(etiqueta_sql(sql), rx.heading(texto, size="6"), spacing="1")


def numero(valor, unidad: str = "", tamano: str = "7") -> rx.Component:
    """Lectura de un sensor: cifra grande en letra de código (los números no bailan al cambiar)."""
    return rx.hstack(
        rx.text(valor, size=tamano, weight="bold", class_name="agro-numero"),
        rx.text(unidad, size="3", color="var(--gray-11)"),
        align="baseline",
        spacing="1",
    )


def _insignia(nivel: str) -> rx.Component:
    color, icono, texto = NIVELES[nivel]
    return rx.badge(rx.icon(icono, size=14), texto, color_scheme=color, variant="soft", size="2")


def estado(nivel) -> rx.Component:
    """Insignia de estado con icono y texto. `nivel` es "ok", "aviso" o "critica" (texto o Var)."""
    return rx.match(nivel, *[(n, _insignia(n)) for n in NIVELES], _insignia("ok"))


def tarjeta(*hijos, **props) -> rx.Component:
    """Tarjeta estándar: aparece con un leve deslizamiento y se eleva al pasar el ratón."""
    return rx.card(*hijos, class_name="agro-aparecer agro-pulsable", size="2", **props)
