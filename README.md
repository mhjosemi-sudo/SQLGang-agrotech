# Agrovivo · SQLGang

**II Reto Agrotech Startup 2026.** Web app responsiva (Python + Reflex) para monitorizar en tiempo real los sensores de una parcela: temperatura, humedad del suelo, humedad del aire y luminosidad. Incluye alertas por umbral (con aviso previo cuando un valor se acerca al límite) y recomendación de riego. Entrar como `tecnico` es modo consulta: ve todo pero no riega ni edita.

Licencia: GPL v3 o posterior (ver `LICENSE`).

## Instalar y ejecutar

```bash
git clone <URL-del-repo>
cd SQLGang-agrotech
pip install -r requirements.txt
python -m reflex run          # web en http://localhost:3000 · API en http://localhost:8000/docs
```

**Datos de ejemplo fijos:** al arrancar, las 3 parcelas de demo se rellenan con una lectura cada 30 min desde el 10-nov-2026 (`agrovivo/services/datos_ejemplo.py`, semilla fija: los mismos números en todos los ordenadores). Cada día nuevo se suma solo. Para desactivarlo: `AGROVIVO_EJEMPLO=0`.

En otra terminal, para ver datos moviéndose:

```bash
python scripts/simulador.py                 # lecturas en vivo cada 5 s
python scripts/simulador.py --evento sequia # fuerza alertas (también helada, calor, averia)
python scripts/simulador.py --riego-auto    # el agricultor simulado riega si el suelo baja del 25 %
python scripts/parcela_real.py              # parcela de aguacate en Motril con datos reales de Open-Meteo
```
El simulador acelera el tiempo (1 h simulada cada 5 s) con clima al azar: el sol y el calor secan el suelo y la lluvia lo moja. Las parcelas cuyo nombre acaba en «(real)» no las toca; se alimentan de datos reales.

Cada parcela nueva usa los umbrales de su cultivo (`services/cultivos.py`: aguacate, chirimoya, tomate). El riego automático espera si Open-Meteo prevé ≥5 mm de lluvia, y la página Riego inteligente cuenta litros gastados y ahorrados.

Extras: `/mapa` dibuja parcelas sobre el mapa (puntos o rectángulo), `/asistente` contesta preguntas sobre los datos, `/inteligencia` suma anomalías y agua ahorrada, la web es instalable (PWA), `Dockerfile` para desplegar y `firmware/esp32/` + `docs/hardware.md` para un sensor real.

Usuarios de demostración: `agricultor` / `agro1234` y `tecnico` / `tec1234` (solo datos de prueba).

Tests: `python -m pytest`

## Estructura

| Carpeta | Contenido | Parte |
|---|---|---|
| `agrovivo/models.py`, `db.py`, `api.py` | Base de datos y API REST | A |
| `agrovivo/pages/dashboard.py`, `historico.py` | Panel en tiempo real y gráficos | B |
| `agrovivo/pages/parcelas.py`, `alertas.py`, `services/alertas.py`, `components/layout.py` | Gestión, alertas, login y diseño | C |
| `scripts/`, `firmware/`, `agrovivo/pages/inteligencia.py`, `services/riego.py` | Sensores, simulador, riego y extras | D |

Cómo se reparte el trabajo y quién hace qué: `AGENTS.md` y `docs/PLAN-*.md`.
Contrato de datos y API: `docs/contrato.md`.

Arquitectura y endpoints: `docs/arquitectura.md`, `docs/contrato.md`.
