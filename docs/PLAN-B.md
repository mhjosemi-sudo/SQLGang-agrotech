# Parte B · Panel y gráficos

**Archivos:** `agrovivo/pages/dashboard.py`, `pages/historico.py`, `components/charts.py`.
**Ya funciona:** panel con una tarjeta por parcela que se refresca cada 5 s, y gráfico de línea por sensor.
**Datos:** usa `state/datos.py` (de A). Si falta algo, pídelo a A o crea la consulta en tu propio archivo.

## Tareas (en orden)
1. **Tarjetas de sensor con diseño real:** icono, valor grande, unidad, color según umbral (verde/ámbar/rojo **con texto**, no solo color), hora de la última lectura y aviso "sensor sin datos hace X min".
2. **Histórico con rango de fechas** (hoy, 7 días, personalizado) y varios sensores a la vez (temperatura + humedad suelo en el mismo gráfico).
3. **Gráficos extra:** medidor tipo velocímetro para humedad del suelo, barras de min/máx diarios, mapa de calor por horas.
4. **Resumen del día:** media, máximo, mínimo y tendencia (↑ ↓).
5. **Vista de parcela** `/parcela/[id]` con todos sus sensores y alertas.
6. **Exótico:** mapa con las parcelas (Leaflet/OpenStreetMap) coloreadas por estado, modo claro/oscuro, modo "pantalla de campo" a pantalla completa para tablet, animaciones suaves al cambiar un valor.
7. Probar en 375 px y 768 px. Capturas para el README.

## Prompt de arranque
> Soy la parte **B** del proyecto SQLGang. Lee `AGENTS.md`, `docs/contrato.md` y `docs/PLAN-B.md`, haz `git pull`, arranca la web con datos del simulador y empieza por la primera tarea sin terminar. Hazla tú y ábreme un PR.
