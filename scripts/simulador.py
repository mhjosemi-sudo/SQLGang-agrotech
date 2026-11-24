"""Simulador de sensores (parte D). Envía lecturas realistas a la API.

Uso:  python scripts/simulador.py --historico 3     (rellena 3 días de historia)
      python scripts/simulador.py --intervalo 5      (lecturas en vivo cada 5 s)
      python scripts/simulador.py --evento sequia    (fuerza alertas en directo)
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


def valor(tipo: str, t: datetime, sequia: bool) -> float:
    h = t.hour + t.minute / 60
    sol = max(0.0, math.sin((h - 6) / 12 * math.pi))
    ruido = random.gauss(0, 1)
    if tipo == "temperature":
        return round(12 + 20 * sol + ruido, 1)
    if tipo == "air_humidity":
        return round(min(98, max(15, 85 - 45 * sol + 2 * ruido)), 1)
    if tipo == "soil_moisture":
        return round((15 if sequia else 55 - 10 * sol) + ruido, 1)
    return round(max(0.0, 80000 * sol * random.uniform(0.7, 1.0)), 0)  # light


def enviar(base: str, sensor: Sensor, v: float, t: datetime) -> None:
    r = requests.post(f"{base}/api/sensors/{sensor.id}/data", json={"value": v, "timestamp": t.isoformat()},
                      headers={"X-API-Key": sensor.api_key}, timeout=10)
    r.raise_for_status()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--intervalo", type=float, default=5)
    ap.add_argument("--historico", type=int, default=0, help="días de historia a generar (1 lectura/30 min)")
    ap.add_argument("--evento", choices=["sequia"])
    a = ap.parse_args()
    with Session(engine) as s:
        sensores = list(s.exec(select(Sensor)))
    ahora = datetime.now(timezone.utc)
    for i in range(a.historico * 48, 0, -1):
        t = ahora - timedelta(minutes=30 * i)
        for x in sensores:
            enviar(a.url, x, valor(x.type, t, False), t)
    if a.historico:
        print(f"Historial de {a.historico} días enviado.")
        return
    while True:
        t = datetime.now(timezone.utc)
        for x in sensores:
            enviar(a.url, x, valor(x.type, t, a.evento == "sequia"), t)
        print(t.strftime("%H:%M:%S"), "lecturas enviadas")
        time.sleep(a.intervalo)


if __name__ == "__main__":
    main()
