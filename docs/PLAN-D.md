# Parte D · Sensores, inteligencia y extras

**Archivos:** `scripts/`, `firmware/`, `agrovivo/pages/inteligencia.py`, `services/riego.py`, `services/telegram.py`, `services/export.py`, `Dockerfile`, `assets/`.
**Ya funciona:** simulador con curvas realistas (`--historico`, `--evento sequia`) y recomendación de riego por reglas.
**Es la parte que nos diferencia de los demás equipos.**

## Tareas (en orden)
1. **Simulador pulido:** modo `--rapido` (un día en 2 min para la demo), ruido configurable, más eventos (helada, ola de calor, avería de sensor).
2. **Sensor real ESP32** (`firmware/esp32/`): ESP32 + DHT22/BME280 + humedad de suelo capacitiva + BH1750 enviando al mismo endpoint. Esquema de montaje en `docs/hardware.md`. Si no hay material, queda el simulador.
3. **Riego inteligente** (`services/riego.py`): usar la previsión de lluvia de Open-Meteo (gratis, sin clave) y el cultivo para recomendar "regar 20 min" o "no regar, mañana llueve". Test de las reglas.
4. **Avisos por Telegram** (`services/telegram.py`): bot que avisa de alertas; token en `.env`. Llamarlo desde `services/alertas.py` pidiéndoselo a C.
5. **Exportar** histórico a CSV y a PDF con botón en la web.
6. **App móvil:** convertir la web en **PWA instalable** (manifest, iconos en `assets/`, funcionamiento básico sin conexión). Es la "app para móvil" sin escribir otra app.
7. **Despliegue público:** `Dockerfile` + hosting gratuito, para la demo en directo.
8. **Exótico:** asistente en lenguaje natural ("¿cómo va el aguacate?") sobre los datos, detección de anomalías, estimación de agua ahorrada, panel solar simulado, cámara/foto de la parcela, vídeo demo.

## Prompt de arranque
> Soy la parte **D** del proyecto SQLGang. Lee `AGENTS.md`, `docs/contrato.md` y `docs/PLAN-D.md`, haz `git pull` y empieza por la primera tarea sin terminar. Hazla tú, con tests donde haya lógica, y ábreme un PR.
