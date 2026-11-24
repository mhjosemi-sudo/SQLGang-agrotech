# Guía de estilo de Agrovivo

**Obligatoria para toda la interfaz** (personas e IAs). Decisión de los líderes del equipo.
El código está en `agrovivo/components/estilo.py`: usa sus piezas en vez de inventar las tuyas.

## De dónde sale
Del logo del equipo **SQL Gang**: círculo azul marino, anillo dorado, frases en SQL con letra de código y espigas de trigo.
El logo del equipo **no va en la web**. La web usa como marca el **nombre del equipo, «SQL Gang»**: «SQL» en letra gótica dorada (como en el logo) + una espiga dorada sobre azul marino (`marca()`). La app se sigue llamando Agrovivo en textos, README y título de pestaña.

## Colores
| Nombre | Hex | Para qué |
|---|---|---|
| Marino | `#0f1b2d` | Fondo del modo oscuro y fondo de la marca |
| Marino claro | `#17283f` | Paneles en modo oscuro |
| Azul | `#1f6fae` | Color principal: botones, enlaces, gráficos |
| Azul claro | `#5aa9e6` | Texto «de código», líneas secundarias |
| Dorado | `#e9a43a` | **Solo detalles**: marca, elemento activo del menú, valor destacado |
| Naranja | `#d8891c` | Borde o sombra de lo dorado |

- En componentes de Reflex usa las variables del tema: `var(--accent-9)` (azul), `var(--gray-11)` (texto secundario), `var(--color-background)`. El tema es `TEMA` (acento `blue`, grises `slate`, bordes `large`).
- Fuera del tema (gráficos, marca) usa `COLORES` y `COLORES_SENSOR` de `estilo.py`. **Nada de `#hex` sueltos en las páginas.**
- Cada sensor tiene siempre el mismo color: temperatura rojo, humedad del suelo azul, humedad ambiental azul claro, luminosidad dorado.
- El dorado no es un color de aviso. Los avisos usan `estado()`.

## Letras
- Texto y títulos: **Figtree**. Números de sensores, fechas y antetítulos: **JetBrains Mono**. «SQL» de la marca: **UnifrakturMaguntia** (solo ahí). Las tres con licencia libre OFL.
- Un toque SQL por sección como mucho: el antetítulo `-- humedad_suelo` (`etiqueta_sql()` o `titulo_seccion()`). No llenes la pantalla de código.

## Piezas (en `estilo.py`)
| Pieza | Uso |
|---|---|
| `marca()` | Logo de la web, «SQL Gang» (menú y login) |
| `titulo_seccion("Humedad del suelo", "humedad_suelo")` | Título de cada bloque |
| `numero(valor, "%")` | Lectura de sensor: cifra grande que no baila al cambiar |
| `estado("ok" \| "aviso" \| "critica")` | Estado con icono + texto + color. **Nunca solo color** |
| `tarjeta(...)` | Tarjeta estándar con animación de entrada y al pasar el ratón |

## Movimiento
- Animaciones cortas (150–400 ms) y suaves, que expliquen algo: algo aparece, se pulsa, cambia de estado. Nada que dé vueltas sin motivo.
- Usa las clases `agro-aparecer` y `agro-pulsable`. Si alguien tiene activado «reducir movimiento» en su sistema, se apagan solas.

## Así sí / así no
| Así sí | Así no |
|---|---|
| `rx.button("Guardar")` (toma el azul del tema) | `rx.button("Guardar", background="#33aa55")` |
| `estado("critica")` | Un texto rojo sin icono |
| `numero(23.4, "ºC")` | `rx.text("23.4ºC")` suelto |
| Un antetítulo `-- parcelas` por sección | Bloques de código decorativos por todas partes |
| `marca()` con «SQL Gang» | La imagen del logo del equipo o fotos de personas |

## Comprobar antes de cada PR de interfaz
- [ ] Sin colores sueltos: todo sale del tema o de `estilo.py`.
- [ ] Se ve bien en modo claro y oscuro, y a 375 px de ancho.
- [ ] Ningún dato se indica solo con color.
- [ ] Las páginas usan `pagina()` de `components/layout.py` (ahí se cargan el tema, las letras y las animaciones).
