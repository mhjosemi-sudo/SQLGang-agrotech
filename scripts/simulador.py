"""Simulador de sensores (parte D). Envía lecturas realistas a la API.

Uso:  python scripts/simulador.py --historico 3     (rellena 3 días de historia)
      python scripts/simulador.py --intervalo 5      (lecturas en vivo cada 5 s)
      python scripts/simulador.py --evento sequia    (fuerza alertas en directo)
      python scripts/simulador.py --rapido           (un día simulado cada 2 min, para la demo)
Eventos: sequia, helada, calor, averia (el sensor de humedad de suelo deja de enviar).
"""
import argparse
import math
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmodel import Session, select  # noqa: E402

from agrovivo.db import engine  # noqa: E402
from agrovivo.models import Sensor  # noqa: E402


def valor(tipo: str, t: datetime, evento: str | None, ruido_k: float = 1.0) -> float | None:
    h = t.hour + t.minute / 60
    sol = max(0.0, math.sin((h - 6) / 12 * math.pi))
    ruido = random.gauss(0, 1) * ruido_k
    if tipo == "temperature":
        return round(12 + 20 * sol + ruido + {"helada": -16, "calor": 12}.get(evento, 0), 1)
    if tipo == "air_humidity":
        return round(min(98, max(15, 85 - 45 * sol + 2 * ruido)), 1)
    if tipo == "soil_moisture":
        if evento == "averia":
            return None
        return round((15 if evento == "sequia" else 55 - 10 * sol) + ruido, 1)
    return round(max(0.0, 80000 * sol * random.uniform(0.7, 1.0)), 0)  # light


def enviar(base: str, sensor: Sensor, v: float | None, t: datetime) -> None:
    if v is None:  # sensor averiado: no envía nada
        return
    r = requests.post(f"{base}/api/sensors/{sensor.id}/data", json={"value": v, "timestamp": t.isoformat()},
                      headers={"X-API-Key": sensor.api_key}, timeout=10)
    r.raise_for_status()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--intervalo", type=float, default=5)
    ap.add_argument("--historico", type=int, default=0, help="días de historia a generar (1 lectura/30 min)")
    ap.add_argument("--evento", choices=["sequia", "helada", "calor", "averia"])
    ap.add_argument("--ruido", type=float, default=1.0, help="multiplicador del ruido (0 = curvas limpias)")
    ap.add_argument("--rapido", action="store_true", help="un día simulado cada 2 minutos")
    a = ap.parse_args()
    with Session(engine) as s:
        sensores = list(s.exec(select(Sensor)))
    ahora = datetime.now(timezone.utc)
    for i in range(a.historico * 48, 0, -1):
        t = ahora - timedelta(minutes=30 * i)
        for x in sensores:
            enviar(a.url, x, valor(x.type, t, None, a.ruido), t)
    if a.historico:
        print(f"Historial de {a.historico} días enviado.")
        return
    inicio = datetime.now(timezone.utc)
    while True:
        t = datetime.now(timezone.utc)
        if a.rapido:  # 24 h simuladas en 120 s => x720
            t = inicio + (t - inicio) * 720
        for x in sensores:
            enviar(a.url, x, valor(x.type, t, a.evento, a.ruido), t)
        print(t.strftime("%H:%M:%S"), "lecturas enviadas")
        time.sleep(a.intervalo)


if __name__ == "__main__":
    main()
