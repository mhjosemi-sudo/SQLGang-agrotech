# Guía de estilo de Agrovivo: «Campo + código»

**Obligatoria para toda la interfaz** (personas e IAs). Decisión de los líderes del equipo.
El código está en `agrovivo/components/estilo.py`: usa sus piezas en vez de inventar las tuyas.

## La idea
Un **cuaderno de campo** con alma de base de datos:
- Fondo claro color trigo y fichas de papel con borde de tinta: se lee bien al sol con el móvil.
- Los colores del logo del equipo (marino y oro) van en los detalles.
- Cada dato lleva encima su consulta en letra de código (`SELECT humedad_suelo`).

La web es clara siempre: no hay modo oscuro.

**Marca:** la web usa el **nombre del equipo, «SQL Gang»**: «SQL» en una etiqueta marino con letra de código en oro, más «Gang» (`marca()`). La imagen del logo del equipo **no va en la web**. La app se sigue llamando Agrovivo en textos, README y título de pestaña.

## Colores (`COLORES`)
| Nombre | Hex | Para qué |
|---|---|---|
| Crema | `#f3ead7` | Fondo de la web |
| Papel | `#fffaf0` | Fondo de tarjetas |
| Tinta | `#14202f` | Texto y bordes (1,5 px) |
| Tierra | `#6b5c3a` | Consultas SQL y textos secundarios |
| Paja | `#eadfc6` | Fondo de barras de progreso |
| Marino | `#0b1626` | Botón principal, etiqueta «SQL», tarjeta destacada |
| Oro | `#f0b13e` | **Solo detalles**: «SQL», foco de los campos, valor destacado |
| Azul | `#1f6fae` | Enlaces y gráficos |

- En Reflex, los botones normales (`rx.button("Guardar")`) ya salen en marino y los campos con borde de tinta: no les pongas colores.
- Fuera del tema (gráficos) usa `COLORES`, `COLORES_SENSOR` y, en el mapa, `COLORES_MAPA` (verde/naranja/rojo según la humedad del suelo). **Nada de `#hex` sueltos en las páginas.**
- Cada sensor tiene siempre el mismo color: temperatura rojo, humedad del suelo azul, humedad ambiental azul claro, luminosidad oro.
- El oro no es un color de aviso. Los avisos usan `estado()` o `alerta()`.

## Letras
- Texto, títulos y cifras: **Bricolage Grotesque**, con títulos y números en 800 y algo apretados.
- Consultas, antetítulos y «SQL» de la marca: **JetBrains Mono**.
- Las dos tienen licencia libre OFL. No se usan otras.

## Piezas (en `estilo.py`)
| Pieza | Uso |
|---|---|
| `marca()` | «SQL Gang» (menú y login) |
| `etiqueta_sql("agrovivo")` | Antetítulo `-- agrovivo` |
| `titulo_seccion("Parcelas", "parcelas")` | Título de cada bloque, con su antetítulo |
| `consulta("humedad_suelo")` | `SELECT humedad_suelo` encima de un dato |
| `numero(valor, "%")` | Cifra grande de un sensor, que no baila al cambiar |
| `barra(valor, "red")` | Barra 0–100 bajo el dato, del color de su estado |
| `estado("ok" \| "aviso" \| "critica")` | Insignia con icono + texto. **Nunca solo color** |
| `alerta(nivel, texto)` | Franja ancha con `CRÍTICA`/`AVISO` + qué pasa y qué hacer |
| `tarjeta(...)` / `tarjeta(..., oscura=True)` | Ficha estándar / ficha marino para el dato más importante (una por pantalla) |

Ejemplo de dato:
```python
tarjeta(consulta("humedad_suelo"), numero(18, "%"), barra(18, "red"), estado("critica"))
```

## Movimiento
- Animaciones cortas (150–400 ms) que expliquen algo: aparece una ficha, se pulsa, cambia un estado.
- Las fichas aparecen deslizándose y se levantan al pasar el ratón (`agro-aparecer`, `agro-pulsable`, ya incluidas en `tarjeta()`).
- Con «reducir movimiento» activado en el sistema, se apagan solas.

## Así sí / así no
| Así sí | Así no |
|---|---|
| `rx.button("Guardar")` | `rx.button("Guardar", background="#33aa55")` |
| `estado("critica")` o `alerta("critica", "...")` | Un texto rojo sin icono |
| `consulta("temperatura")` + `numero(23.4, "ºC")` | `rx.text("23.4ºC")` suelto |
| Una consulta o antetítulo por dato o sección | Bloques de código decorativos por todas partes |
| `tarjeta()` | `rx.card()` con sombras y bordes propios |
| `marca()` con «SQL Gang» | La imagen del logo del equipo, fotos de personas o letras góticas |

## Comprobar antes de cada PR de interfaz
- [ ] Sin colores ni letras sueltas: todo sale del tema o de `estilo.py`.
- [ ] Se ve bien a 375 px de ancho (móvil), en tablet y en PC.
- [ ] Ningún dato se indica solo con color.
- [ ] La página va dentro de `rx.theme(estilo_global(), ..., **TEMA)`. Cuando esté `pagina()` de `components/layout.py`, eso lo hace ella.
