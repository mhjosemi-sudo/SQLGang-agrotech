# Instrucciones para cualquier IA (Claude Code, opencode, Cursor...) en este repo

Equipo **SQLGang**, II Reto Agrotech Startup 2026. Web app Python + Reflex 0.10 que monitoriza sensores de parcela. Entrega **8-dic-2026**, final **16-dic-2026**. Objetivo: ganar.
Los humanos son estudiantes de FP y usan la IA para casi todo. Habla español, claro y corto.

## Al empezar cada sesión
1. `git pull`. Lee `docs/contrato.md` y, si tocas interfaz, `docs/estilo.md`. Los `docs/PLAN-*.md` son la lista de tareas pendientes de todo el equipo.
2. Antes de tocar un archivo, mira si alguien lo está cambiando ahora (`git fetch` y ramas o commits recientes sin fusionar). Si es así, coordínate con esa persona: no le pises.
3. Trabaja en una rama `feat/<tema>` sacada de `main` recién actualizado. **Nunca en `main`.**
4. Ejecuta `python -m pytest` antes de dar algo por terminado.

## Sin reparto: todo es de todos (lo deciden los líderes)
- Ya no hay partes A/B/C/D con archivos propios. Cualquiera puede tocar cualquier archivo y se hace **lo más urgente** primero.
- Los `docs/PLAN-*.md` siguen valiendo como lista de lo que falta, agrupado por tema (núcleo, panel, gestión, sensores y extras).
- El **contrato** (tablas, endpoints, JSON) no se rompe: si lo cambias, actualiza `docs/contrato.md` en el mismo PR y que no fallen los tests.

## Todo funciona por separado
Todo arranca con `python -m reflex run` y datos de `scripts/simulador.py`. Mejora lo que haya sin romper el resto; si algo depende de otra pieza sin terminar, usa el contrato y datos de ejemplo.

## Cómo trabajas con la persona
- Haz tú el trabajo. La persona solo prueba, revisa y dice sí/no. No le pases tareas que puedes hacer tú.
- Pregunta una sola vez y concreto si falta algo que solo ella sabe (hardware, claves).
- No inventes resultados ni APIs de Reflex. Reflex 0.10 cambia: no hay `set_<var>` automáticos (defínelos), usa `@rx.event`, `rx.foreach` necesita tipos (TypedDict) en datos anidados. Si dudas, ejecuta y mira el error real.
- Si algo falla, di el error real. No lo marques como terminado.

## Estilo (obligatorio, lo deciden los líderes)
- Toda interfaz sigue `docs/estilo.md` y usa las piezas y colores de `agrovivo/components/estilo.py` (`marca()`, `tarjeta()`, `consulta()`, `numero()`, `estado()`, `alerta()`, `COLORES`...).
- Nada de colores `#hex` sueltos ni letras propias en las páginas. Si falta algo, se añade a `estilo.py` (y a `docs/estilo.md`).
- La marca de la web es «SQL Gang» (`marca()`). La imagen del logo del equipo no va en la web.

## Calidad (baremo del reto: funcionalidad 40 · código 15 · interfaz 15 · docs 10 · git 10 · extras 10)
- Interfaz usable en móvil (375 px), tablet y PC. Estados vacío y de error. No indicar nada solo con color.
- Lógica con ramas (alertas, riego, validación) lleva test `pytest`.
- Código claro, comentario solo donde la lógica no sea obvia.
- Quien cambie algo importante actualiza `README.md` y `docs/arquitectura.md` (máx. 2 páginas en total).
- Git: commits pequeños y descriptivos en español, un tema por rama, PR con qué cambia y cómo probarlo.
- **Sin bloqueos** (lo deciden los líderes): no se espera a que nadie revise a mano. La revisión la hace la IA (tests en verde + `/code-review`) y el autor fusiona su PR a `main` en cuanto pasa. Si `main` cambió, actualiza tu rama con él antes de fusionar. PRs pequeños y frecuentes, para que choquen poco.

## Seguridad y límites (innegociables)
- **Nunca** subas secretos (tokens, contraseñas, claves). Van en `.env` (ignorado); en el repo solo `.env.example`. Los usuarios `agricultor`/`tecnico` son solo de demostración.
- **No pongas datos personales** (nombres reales, correos, rutas de tu PC) en código, commits ni docs.
- Contraseñas con hash. Valida todo lo que llegue a la API.
- Licencia GPL v3 o posterior. Solo software libre; no copies código ajeno sin comprobar su licencia.
- No hagas push a `main`, ni `--force`, ni borres ramas de otros. No envíes formularios ni mensajes externos sin permiso de la persona.

## Al terminar una tarea di
1. Qué archivos cambiaste. 2. Cómo probarlo. 3. Resultado real de los tests. 4. Qué falta o qué riesgo queda. 5. Quién debe revisar el PR.
