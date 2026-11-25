"""Parcela real (parte D): finca de aguacate en la Costa Tropical (Motril) con datos públicos reales de Open-Meteo.

Uso:  python scripts/parcela_real.py            (sincroniza cada 5 min, deja el proceso en marcha)
      python scripts/parcela_real.py --una-vez  (una sola lectura y sale)
Temperatura, humedad y radiación vienen de la estación/modelo más cercano; la humedad del suelo es la del modelo
(capa 3-9 cm, m³/m³) expresada como % de saturación (0,5 m³/m³ = 100 %). Las coordenadas son aproximadas.
"""
import argparse
import json
import secrets
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlmodel import Session, select  # noqa: E402

from agrovivo.db import TIPOS, engine, init_db  # noqa: E402
from agrovivo.models import Parcel, ParcelShape, Sensor  # noqa: E402
from agrovivo.services.cultivos import umbral  # noqa: E402

NOMBRE, CULTIVO, LAT, LON = "Finca real Motril (real)", "Aguacate", 36.7330, -3.5450
LUX_POR_WM2 = 120  # radiación solar -> luz, conversión habitual


def leer_openmeteo() -> dict[str, float]:
    r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
        "latitude": LAT, "longitude": LON, "timezone": "UTC", "forecast_days": 1,
        "current": "temperature_2m,relative_humidity_2m,shortwave_radiation",
        "hourly": "soil_moisture_3_to_9cm"})
    r.raise_for_status()
    j = r.json()
    hora = int(j["current"]["time"][11:13])
    return {"temperature": j["current"]["temperature_2m"], "air_humidity": j["current"]["relative_humidity_2m"],
            "light": round(j["current"]["shortwave_radiation"] * LUX_POR_WM2),
            "soil_moisture": round(min(100, j["hourly"]["soil_moisture_3_to_9cm"][hora] / 0.5 * 100), 1)}


def sensores_de_la_finca() -> list[Sensor]:
    init_db()
    with Session(engine) as s:
        p = s.exec(select(Parcel).where(Parcel.name == NOMBRE)).first()
        if not p:
            p = Parcel(name=NOMBRE, crop=CULTIVO, lat=LAT, lon=LON, area_m2=10000)
            s.add(p)
            s.flush()
            d = 0.0006  # ~65 m: contorno aproximado de 1 ha para dibujarla en /mapa
            s.add(ParcelShape(parcel_id=p.id, points=json.dumps([[LAT - d, LON - d], [LAT - d, LON + d], [LAT + d, LON + d], [LAT + d, LON - d]])))
            for tipo, (unidad, mn, mx) in TIPOS.items():
                mn, mx = umbral(CULTIVO, tipo, (mn, mx))
                s.add(Sensor(parcel_id=p.id, type=tipo, unit=unidad, min_value=mn, max_value=mx, api_key=secrets.token_urlsafe(12)))
            s.commit()
        return list(s.exec(select(Sensor).where(Sensor.parcel_id == p.id)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--una-vez", action="store_true")
    ap.add_argument("--cada", type=int, default=300, help="segundos entre lecturas")
    a = ap.parse_args()
    sensores = sensores_de_la_finca()
    while True:
        try:
            datos = leer_openmeteo()
            for x in sensores:
                requests.post(f"{a.url}/api/sensors/{x.id}/data", timeout=10, headers={"X-API-Key": x.api_key},
                              json={"value": datos[x.type], "timestamp": datetime.now(timezone.utc).isoformat()}).raise_for_status()
            print(datetime.now().strftime("%H:%M:%S"), NOMBRE, datos, flush=True)
        except requests.RequestException as e:  # sin red o API caída: reintenta en el siguiente ciclo
            print("Aviso:", e, flush=True)
        if a.una_vez:
            return
        time.sleep(a.cada)


if __name__ == "__main__":
    main()
