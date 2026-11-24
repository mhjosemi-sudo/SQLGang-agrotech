"""Exportar el histórico a CSV (parte D)."""
import csv
import io

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Parcel, Reading, Sensor


def csv_historico(parcela: str = "", limite: int = 20000) -> str:
    """CSV (parcela, sensor, unidad, fecha UTC, valor) de una parcela por nombre, o de todas si va vacío."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["parcela", "sensor", "unidad", "fecha_utc", "valor"])
    with Session(engine) as s:
        q = select(Parcel, Sensor, Reading).join(Sensor, Sensor.parcel_id == Parcel.id).join(Reading, Reading.sensor_id == Sensor.id)
        if parcela:
            q = q.where(Parcel.name == parcela)
        for p, x, r in s.exec(q.order_by(col(Reading.timestamp).desc()).limit(limite)):
            w.writerow([p.name, x.type, x.unit, r.timestamp.isoformat(), r.value])
    return out.getvalue()
