"""Datos de ejemplo fijos para las 3 parcelas de demo: una lectura cada 30 min desde el 10-nov-2026 hasta ahora.

Se calculan con semilla fija, así que en cualquier ordenador salen exactamente los mismos números sin subir la BBDD.
Al arrancar (y cada 30 min con la web abierta) se añade lo que falte: cada día nuevo se suma solo, lo anterior no cambia.
"""
import math
import random
import threading
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, col, select

from ..models import Irrigation, Parcel, Reading, Sensor
from .riego_accion import PUNTOS_POR_MINUTO

INICIO = datetime(2026, 11, 10, tzinfo=timezone.utc)
PASO = timedelta(minutes=30)
SEMILLA = "agrovivo-sqlgang"
PARCELAS = {  # nombre -> (ritmo de secado, humedad del suelo inicial %, le cae la lluvia)
    "Aguacates Norte": (1.0, 58.0, True),
    "Tomates Invernadero": (1.35, 55.0, False),  # invernadero: se seca antes y no le llueve
    "Chirimoyos Sur": (0.85, 61.0, True),
}
CLIMAS = {"soleado": (1.0, 0.0, 0.5), "nublado": (0.45, -3.0, 0.3), "lluvia": (0.2, -5.0, 0.2)}  # luz, ºC, probabilidad
RIEGA_POR_DEBAJO = 30  # el agricultor de ejemplo riega cuando el suelo baja de aquí
MINUTOS_RIEGO = 20


def _redondear(t: datetime) -> datetime:
    """Último múltiplo de 30 min (las lecturas de ejemplo caen siempre en :00 y :30)."""
    t = t.astimezone(timezone.utc).replace(second=0, microsecond=0)
    return t - timedelta(minutes=t.minute % 30)


def clima(dia) -> str:
    rng = random.Random(f"{SEMILLA}|clima|{dia.isoformat()}")
    return rng.choices(list(CLIMAS), [p for _, _, p in CLIMAS.values()])[0]


def serie(nombre: str, hasta: datetime):
    """(hora, {tipo: valor}, minutos de riego o 0) de una parcela de demo, de INICIO a `hasta`. Siempre igual."""
    ritmo, suelo, le_llueve = PARCELAS[nombre]
    t, hasta = INICIO, _redondear(hasta)
    while t <= hasta:
        rng = random.Random(f"{SEMILLA}|{nombre}|{t.isoformat()}")
        hora = (t.hour + 1 + t.minute / 60) % 24  # hora de España en invierno (UTC+1)
        sol = max(0.0, math.sin((hora - 7.5) / 10 * math.pi))  # en noviembre el día es más corto
        tiempo = clima(t.date())
        luz_k, frio, _ = CLIMAS[tiempo]
        luz = sol * luz_k
        temp = 10 + 10 * sol * (0.5 + 0.5 * luz_k) + frio * (0.5 if sol == 0 else 1) + rng.gauss(0, 0.6)
        llueve = le_llueve and tiempo == "lluvia" and 14 <= hora < 18
        suelo = suelo - (0.08 + 0.9 * luz * max(temp, 0) / 20) * ritmo * 0.5 + (2.2 if llueve else 0)
        riego = 0
        if suelo < RIEGA_POR_DEBAJO:
            riego = MINUTOS_RIEGO
            suelo += PUNTOS_POR_MINUTO * MINUTOS_RIEGO
        suelo = min(85.0, max(5.0, suelo))
        valores = {
            "temperature": round(temp, 1),
            "air_humidity": round(min(98, max(20, 86 - 38 * luz + (8 if tiempo == "lluvia" else 0) + rng.gauss(0, 1.5))), 1),
            "soil_moisture": round(suelo + rng.gauss(0, 0.4), 1),
            "light": round(55000 * luz * rng.uniform(0.9, 1.0)),
        }
        yield t, valores, riego
        t += PASO


def suelo_ahora(nombre: str, ahora: datetime | None = None) -> float | None:
    """Humedad del suelo de ejemplo en este momento (el simulador en vivo arranca desde aquí)."""
    if nombre not in PARCELAS:
        return None
    ultimo = None
    for _, valores, _ in serie(nombre, ahora or datetime.now(timezone.utc)):
        ultimo = valores["soil_moisture"]
    return ultimo


def _sin_zona(t: datetime) -> datetime:
    return t.replace(tzinfo=None) if t.tzinfo is None else t.astimezone(timezone.utc).replace(tzinfo=None)


def rellenar(engine, hasta: datetime | None = None) -> int:
    """Añade las lecturas y riegos de ejemplo que falten. Devuelve cuántas lecturas ha añadido."""
    hasta = hasta or datetime.now(timezone.utc)
    nuevas = 0
    with Session(engine) as s:
        for p in s.exec(select(Parcel).where(col(Parcel.name).in_(list(PARCELAS)))):
            sensores = {x.type: x for x in s.exec(select(Sensor).where(Sensor.parcel_id == p.id))}
            if not sensores:
                continue
            ids = [x.id for x in sensores.values()]
            hechas = {(r[0], _sin_zona(r[1])) for r in s.exec(
                select(Reading.sensor_id, Reading.timestamp).where(col(Reading.sensor_id).in_(ids), Reading.timestamp >= INICIO))}
            regadas = {_sin_zona(t) for t in s.exec(select(Irrigation.timestamp).where(Irrigation.parcel_id == p.id))}
            for t, valores, riego in serie(p.name, hasta):
                clave = _sin_zona(t)
                for tipo, valor in valores.items():
                    x = sensores.get(tipo)
                    if x and (x.id, clave) not in hechas:
                        s.add(Reading(sensor_id=x.id, timestamp=t, value=valor))
                        nuevas += 1
                if riego and clave not in regadas:
                    s.add(Irrigation(parcel_id=p.id, timestamp=t, minutes=riego, source="auto", applied=True))
        s.commit()
    return nuevas


_cerrojo = threading.Lock()
_hecho_hasta: datetime | None = None


def al_dia(engine) -> int:
    """Rellena hasta el tramo de 30 min actual; si ya se hizo en este tramo no consulta nada (se llama a menudo)."""
    global _hecho_hasta
    tramo = _redondear(datetime.now(timezone.utc))
    if _hecho_hasta == tramo:
        return 0
    with _cerrojo:
        if _hecho_hasta == tramo:
            return 0
        n = rellenar(engine, tramo)
        _hecho_hasta = tramo
        return n
