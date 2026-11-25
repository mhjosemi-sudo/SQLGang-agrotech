"""Estilo común de Agrovivo: «Campo + código» (parte C). Guía completa en docs/estilo.md.

Toda página usa estos colores, letras y piezas. No se ponen colores sueltos (#hex) en otras páginas:
si falta algo, se añade aquí. Idea: un cuaderno de campo claro (se lee al sol en el móvil) con
bordes de tinta, y los colores del logo SQL Gang (marino y oro) en los detalles y en la etiqueta «SQL».
"""
import reflex as rx

COLORES = {
    "marino": "#0b1626",        # botones principales, fondo de la etiqueta «SQL» y tarjetas oscuras
    "marino_claro": "#12223a",  # marino al pasar el ratón
    "azul": "#1f6fae",          # enlaces y gráficos
    "azul_claro": "#5aa9e6",    # líneas secundarias de gráficos
    "oro": "#f0b13e",           # solo detalles: «SQL», foco, flecha del botón, valor destacado
    "naranja": "#d8891c",       # borde o sombra de lo dorado
    "crema": "#f3ead7",         # fondo de la web
    "papel": "#fffaf0",         # fondo de tarjetas
    "tinta": "#14202f",         # texto y bordes
    "tierra": "#6b5c3a",        # consultas SQL y textos secundarios
    "paja": "#eadfc6",          # fondo de barras de progreso
}

# Colores del mapa según el estado de la humedad del suelo de cada parcela.
COLORES_MAPA = {"ok": "#2e9e5b", "aviso": "#d8891c", "critica": "#e5484d", "sin_datos": "#6b5c3a"}

# Colores de gráficos por sensor (el mismo sensor tiene el mismo color en toda la web).
COLORES_SENSOR = {
    "temperatura": "#e5484d",
    "humedad_suelo": "#1f6fae",
    "humedad_ambiente": "#5aa9e6",
    "luminosidad": "#f0b13e",
}

# Se pasa tal cual a rx.theme(...). La web es clara siempre (se usa en el campo, a pleno sol):
# la clase "light" la fuerza aunque el sistema esté en modo oscuro (Reflex ignora appearance aquí).
TEMA = {"class_name": "light", "accent_color": "blue", "gray_color": "sand", "radius": "large"}

LETRA = "'Bricolage Grotesque', system-ui, sans-serif"
LETRA_CODIGO = "'JetBrains Mono', ui-monospace, monospace"

# Estados de alertas y sensores. Siempre icono + texto + color: nunca solo color.
# (color de Radix, icono, texto, fondo de la franja de alerta)
NIVELES = {
    "ok": ("green", "circle-check", "Correcto", "#e3f1dc"),
    "aviso": ("amber", "triangle-alert", "Aviso", "#fff1cc"),
    "critica": ("red", "octagon-alert", "Crítica", "#ffe3d6"),
}

_C = COLORES
CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,800&family=JetBrains+Mono:wght@400;600&display=swap');
:root {{
  --agro-marino: {_C["marino"]}; --agro-marino-claro: {_C["marino_claro"]}; --agro-oro: {_C["oro"]};
  --agro-naranja: {_C["naranja"]}; --agro-crema: {_C["crema"]}; --agro-papel: {_C["papel"]};
  --agro-tinta: {_C["tinta"]}; --agro-tierra: {_C["tierra"]}; --agro-paja: {_C["paja"]};
  --agro-borde: 1.5px solid var(--agro-tinta);
  --agro-curva: cubic-bezier(.2, .7, .2, 1);
}}
.radix-themes.radix-themes {{
  --default-font-family: {LETRA}; --heading-font-family: {LETRA}; --code-font-family: {LETRA_CODIGO};
  --color-background: var(--agro-crema); --color-panel-solid: var(--agro-papel);
  --focus-8: var(--agro-oro); --gray-12: var(--agro-tinta);
  color: var(--agro-tinta);
}}
/* Botón principal en marino (el azul queda para enlaces y gráficos). */
.radix-themes[data-accent-color='blue'] {{
  --accent-9: var(--agro-marino); --accent-10: var(--agro-marino-claro); --accent-contrast: #fff;
}}
.radix-themes .rt-Heading {{ font-weight: 800; letter-spacing: -.02em; }}
.radix-themes .rt-TextFieldRoot.rt-variant-surface {{
  --text-field-border-width: 1.5px; background-color: #fff;
  box-shadow: inset 0 0 0 1.5px var(--agro-tinta);
}}
.agro-ficha {{
  background: var(--agro-papel); border: var(--agro-borde); border-radius: 20px;
  box-shadow: 0 2px 0 var(--agro-tinta); padding: 1.25rem;
}}
.agro-ficha.agro-oscura {{ background: var(--agro-marino); border-color: var(--agro-marino); color: #fff; }}
.agro-oscura .agro-consulta {{ color: var(--agro-oro); }}
.agro-oscura .agro-unidad {{ color: #9fb6d3; }}
.agro-sql {{
  background: var(--agro-marino); color: var(--agro-oro); font-family: {LETRA_CODIGO};
  border-radius: 8px; padding: 0 .3em; margin-right: .2em; font-size: .85em;
}}
.agro-consulta {{ font-family: {LETRA_CODIGO}; font-size: 11px; font-weight: 600; color: var(--agro-tierra); }}
.agro-unidad {{ color: #55606e; }}
.agro-numero {{ font-weight: 800; letter-spacing: -.04em; line-height: 1; font-variant-numeric: tabular-nums; }}
.agro-barra {{ background: var(--agro-paja); }}
@keyframes agro-aparecer {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
.agro-aparecer {{ animation: agro-aparecer .4s var(--agro-curva) both; }}
.agro-pulsable {{ transition: transform .15s var(--agro-curva), box-shadow .2s var(--agro-curva); }}
.agro-pulsable:hover {{ transform: translateY(-2px); box-shadow: 0 4px 0 var(--agro-tinta); }}
.agro-pulsable:active {{ transform: translateY(0); box-shadow: 0 1px 0 var(--agro-tinta); }}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation-duration: .01ms !important; transition-duration: .01ms !important; }}
}}
"""


def estilo_global() -> rx.Component:
    """Letras, colores y animaciones. Va una vez por página, dentro de rx.theme(**TEMA)."""
    return rx.el.style(CSS)


def marca(tamano: str = "7") -> rx.Component:
    """Marca de la web: «SQL» en etiqueta marino y oro + «Gang». La imagen del logo del equipo no va en la web."""
    return rx.heading(rx.el.span("SQL", class_name="agro-sql"), "Gang", size=tamano, as_="div")


def etiqueta_sql(texto: str) -> rx.Component:
    """Antetítulo con comentario SQL: «-- agrovivo · cuaderno de campo»."""
    return rx.text(f"-- {texto}", class_name="agro-consulta")


def consulta(campo: str) -> rx.Component:
    """Encabezado de un dato: «SELECT humedad_suelo»."""
    return rx.text(f"SELECT {campo}", class_name="agro-consulta")


def titulo_seccion(texto: str, sql: str) -> rx.Component:
    return rx.vstack(etiqueta_sql(sql), rx.heading(texto, size="6"), spacing="1")


def numero(valor, unidad: str = "", tamano: str = "8") -> rx.Component:
    """Lectura de un sensor: cifra grande que no baila al cambiar."""
    return rx.hstack(
        rx.text(valor, size=tamano, class_name="agro-numero"),
        rx.text(unidad, size="4", weight="medium", class_name="agro-unidad"),
        align="baseline",
        spacing="1",
    )


def barra(valor, color: str = "blue") -> rx.Component:
    """Barra de 0 a 100 bajo un dato (`color` de Radix: el del estado del sensor)."""
    return rx.progress(value=valor, max=100, color_scheme=color, size="2", class_name="agro-barra")


def _insignia(nivel: str) -> rx.Component:
    color, icono, texto, _ = NIVELES[nivel]
    return rx.badge(rx.icon(icono, size=14), texto, color_scheme=color, variant="soft", size="2")


def estado(nivel) -> rx.Component:
    """Insignia de estado con icono y texto. `nivel` es "ok", "aviso" o "critica" (texto o Var)."""
    return rx.match(nivel, *[(n, _insignia(n)) for n in NIVELES], _insignia("ok"))


def _franja(nivel: str, texto) -> rx.Component:
    color, icono, nombre, fondo = NIVELES[nivel]
    return rx.hstack(
        rx.badge(rx.icon(icono, size=14), nombre.upper(), color_scheme=color, variant="solid",
                 font_family=LETRA_CODIGO),
        rx.text(texto, size="2"),
        align="center",
        spacing="3",
        background=fondo,
        border="var(--agro-borde)",
        border_radius="16px",
        padding="0.75rem 0.9rem",
        width="100%",
    )


def alerta(nivel, texto) -> rx.Component:
    """Franja de alerta a lo ancho: etiqueta del nivel + qué pasa y qué hacer."""
    return rx.match(nivel, *[(n, _franja(n, texto)) for n in NIVELES], _franja("ok", texto))


def tarjeta(*hijos, oscura: bool = False, **props) -> rx.Component:
    """Ficha estándar: papel con borde de tinta. `oscura=True` para el dato destacado (fondo marino)."""
    clases = "agro-ficha agro-aparecer agro-pulsable" + (" agro-oscura" if oscura else "")
    return rx.box(*hijos, class_name=clases, **props)
