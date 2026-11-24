# Agrovivo · SQLGang

**II Reto Agrotech Startup 2026.** Web app responsiva (Python + Reflex) para monitorizar en tiempo real los sensores de una parcela: temperatura, humedad del suelo, humedad del aire y luminosidad. Incluye alertas por umbral y recomendación de riego.

Licencia: GPL v3 o posterior (ver `LICENSE`).

## Instalar y ejecutar

```bash
git clone <URL-del-repo>
cd SQLGang-agrotech
pip install -r requirements.txt
python -m reflex run          # web en http://localhost:3000 · API en http://localhost:8000/docs
```

En otra terminal, para ver datos moviéndose:

```bash
python scripts/simulador.py --historico 3   # 3 días de historia (una vez)
python scripts/simulador.py                 # lecturas en vivo cada 5 s
python scripts/simulador.py --evento sequia # fuerza alertas
```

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
