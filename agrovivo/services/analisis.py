"""Análisis extra sobre las lecturas: valores anómalos y estimación de agua ahorrada (parte D)."""
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, col, select

from ..db import engine
from .riego_accion import litros
from ..models import Irrigation, Parcel, Reading, Sensor

LITROS_M2_RIEGO_FIJO = 4.0  # lo que gastaría un riego programado fijo por día
SUELO_OK = 40.0  # con el suelo así de húmedo no hace falta regar


def anomalias(valores: list[float], umbral: float = 6.0) -> list[int]:
    """Posiciones de picos: cada valor se compara con la mediana de sus vecinos (así el ciclo día/noche no cuenta como raro)."""
    if len(valores) < 8:
        return []
    res = []
    for i, v in enumerate(valores):
        vecinos = valores[max(0, i - 3):i] + valores[i + 1:i + 4]
        res.append(v - statistics.median(vecinos))
    mad = statistics.median(abs(r) for r in res)
    if mad == 0:
        return [i for i, r in enumerate(res) if r != 0]  # serie plana: cualquier cambio es raro
    return [i for i, r in enumerate(res) if abs(0.6745 * r / mad) > umbral]


def agua_ahorrada(medias_diarias_suelo: list[float], area_m2: float) -> float:
    """Litros que un riego fijo diario habría gastado en los días en que el suelo ya estaba húmedo (estimación)."""
    return round(sum(1 for m in medias_diarias_suelo if m >= SUELO_OK) * area_m2 * LITROS_M2_RIEGO_FIJO)


def resumen_analisis(dias: int = 7) -> list[dict]:
    """Por parcela: lecturas anómalas de la última semana y litros ahorrados (estimados)."""
    desde = datetime.now(timezone.utc) - timedelta(days=dias)
    filas = []
    with Session(engine) as s:
        for p in s.exec(select(Parcel)):
            raras, por_dia = 0, defaultdict(list)
            for x in s.exec(select(Sensor).where(Sensor.parcel_id == p.id)):
                rs = list(s.exec(select(Reading).where(Reading.sensor_id == x.id, Reading.timestamp >= desde).order_by(col(Reading.timestamp))))
                if x.type != "light":  # la luz cambia a saltos con las nubes: no es avería
                    raras += len(anomalias([r.value for r in rs]))
                if x.type == "soil_moisture":
                    for r in rs:
                        por_dia[r.timestamp.date()].append(r.value)
            medias = [sum(v) / len(v) for v in por_dia.values()]
            filas.append({"name": p.name, "anomalias": raras, "dias": len(medias), "litros": agua_ahorrada(medias, p.area_m2),
                          "gastados": sum(litros(i.minutes, p.area_m2) for i in s.exec(select(Irrigation).where(Irrigation.parcel_id == p.id, Irrigation.timestamp >= desde)))})
    return filas
