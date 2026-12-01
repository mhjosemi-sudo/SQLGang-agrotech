"""Simulador de sensores (parte D). Envía lecturas realistas a la API.

Uso:  python scripts/simulador.py --historico 3     (rellena 3 días de historia)
      python scripts/simulador.py --intervalo 5      (lecturas en vivo cada 5 s)
      python scripts/simulador.py --evento sequia    (fuerza alertas en directo)
      python scripts/simulador.py --rapido           (clima al azar; un día simulado cada 2 min)
      python scripts/simulador.py --riego-auto       (el agricultor simulado riega cuando hace falta)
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
from agrovivo.models import Irrigation, Parcel, Sensor  # noqa: E402
from agrovivo.services.datos_ejemplo import suelo_ahora  # noqa: E402
from agrovivo.services.riego_accion import PUNTOS_POR_MINUTO  # noqa: E402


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


class Mundo:
    """Tiempo simulado: el clima del día (soleado/nublado/lluvia) seca o moja el suelo de cada parcela."""
    CLIMAS = {"soleado": (1.0, 0, 0.5), "nublado": (0.45, -4, 0.3), "lluvia": (0.2, -7, 0.2)}  # sol, ºC, probabilidad

    def __init__(self, evento: str | None, ruido_k: float, riego_auto: bool):
        self.t = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)  # hora simulada
        self.evento, self.ruido_k, self.riego_auto = evento, ruido_k, riego_auto
        self.suelo: dict[int, float] = {}
        self.k: dict[int, float] = {}
        self.clima = "soleado"
        self.dia = None

    def avanzar(self, horas: float) -> None:
        self.t += timedelta(hours=horas)
        if self.dia != self.t.date():  # cada día simulado, clima nuevo al azar
            self.dia = self.t.date()
            nombres = list(self.CLIMAS)
            self.clima = "soleado" if self.evento in ("sequia", "calor") else random.choices(nombres, [self.CLIMAS[n][2] for n in nombres])[0]
        h = self.t.hour + self.t.minute / 60
        self.sol = max(0.0, math.sin((h - 6) / 12 * math.pi))
        f, dt, _ = self.CLIMAS[self.clima]
        self.luz = self.sol * f
        self.temp = 13 + 19 * self.sol * (0.5 + 0.5 * f) + dt * (0.4 if self.sol == 0 else 1) + {"helada": -16, "calor": 12}.get(self.evento, 0)
        llueve = self.clima == "lluvia" and 14 <= h < 18
        for pid in self.suelo:
            perdida = (0.15 + 1.6 * self.luz * max(self.temp, 0) / 28) * self.k[pid] * horas  # se seca más con sol y calor
            sube = 4.5 * horas if llueve else 0  # lluvia ~1.5 mm/h
            self.suelo[pid] = min(85, max(5, self.suelo[pid] - perdida + sube))
            if self.riego_auto and self.suelo[pid] < 25:
                self.suelo[pid] += 35
                print(f"  [riego] automático en parcela {pid}")

    def aplicar_riegos(self) -> None:
        """Hace de electroválvula: las órdenes de riego pendientes (botón o automático) suben la humedad del suelo."""
        with Session(engine) as s:
            for r in s.exec(select(Irrigation).where(Irrigation.applied == False)):  # noqa: E712
                if r.parcel_id in self.suelo:
                    self.suelo[r.parcel_id] = min(85, self.suelo[r.parcel_id] + PUNTOS_POR_MINUTO * r.minutes)
                    r.applied = True
                    print(f"  [riego] {r.source} de {r.minutes} min en parcela {r.parcel_id}")
            s.commit()

    def valor(self, sensor: Sensor) -> float | None:
        if sensor.parcel_id not in self.suelo:
            with Session(engine) as s:  # las parcelas de demo siguen desde sus datos de ejemplo, sin saltos en la gráfica
                p = s.get(Parcel, sensor.parcel_id)
            inicial = suelo_ahora(p.name) if p else None
            self.suelo[sensor.parcel_id] = inicial if inicial is not None else random.uniform(45, 62)
            self.k[sensor.parcel_id] = random.uniform(0.8, 1.25)  # cada cultivo/suelo pierde agua a su ritmo
        r = random.gauss(0, 1) * self.ruido_k
        if sensor.type == "temperature":
            return round(self.temp + r, 1)
        if sensor.type == "air_humidity":
            return round(min(98, max(15, 88 - 48 * self.luz + (8 if self.clima == "lluvia" else 0) + 2 * r)), 1)
        if sensor.type == "soil_moisture":
            return None if self.evento == "averia" else round(self.suelo[sensor.parcel_id] + 0.5 * r, 1)
        return round(max(0.0, 80000 * self.luz * random.uniform(0.9, 1.0)), 0)


def cargar_sensores() -> list[Sensor]:
    """Sensores a simular. Las parcelas "(real)" se alimentan de datos reales (parcela_real.py), no del simulador."""
    with Session(engine) as s:
        return list(s.exec(select(Sensor).join(Parcel, Parcel.id == Sensor.parcel_id).where(~Parcel.name.endswith("(real)"))))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--intervalo", type=float, default=5)
    ap.add_argument("--historico", type=int, default=0, help="días de historia a generar (1 lectura/30 min)")
    ap.add_argument("--evento", choices=["sequia", "helada", "calor", "averia"])
    ap.add_argument("--ruido", type=float, default=1.0, help="multiplicador del ruido (0 = curvas limpias)")
    ap.add_argument("--rapido", action="store_true", help="atajo de --aceleracion 720 (un día simulado cada 2 min)")
    ap.add_argument("--aceleracion", type=float, default=720, help="horas simuladas por hora real (por defecto 720)")
    ap.add_argument("--riego-auto", action="store_true", help="el agricultor simulado riega cuando el suelo baja del 25%")
    a = ap.parse_args()
    sensores = cargar_sensores()
    ahora = datetime.now(timezone.utc)
    for i in range(a.historico * 48, 0, -1):
        t = ahora - timedelta(minutes=30 * i)
        for x in sensores:
            enviar(a.url, x, valor(x.type, t, None, a.ruido), t)
    if a.historico:
        print(f"Historial de {a.historico} días enviado.")
        return
    mundo = Mundo(a.evento, a.ruido, a.riego_auto)
    while True:
        mundo.avanzar(a.intervalo * a.aceleracion / 3600)
        mundo.aplicar_riegos()
        t = datetime.now(timezone.utc)  # la lectura se guarda con la hora real; lo acelerado son los valores
        sensores = cargar_sensores()  # así las parcelas que se creen mientras corre también reciben datos
        try:
            for x in sensores:
                enviar(a.url, x, mundo.valor(x), t)
        except requests.RequestException as e:  # la API se está reiniciando: se reintenta en el siguiente ciclo
            print("Aviso:", e)
        print(f"{mundo.t:%d %H:%Mh} {mundo.clima:8} {mundo.temp:4.1f}ºC  suelo " + " ".join(f"{v:.0f}%" for v in mundo.suelo.values()))
        time.sleep(a.intervalo)


if __name__ == "__main__":
    main()
