"""Consultas de lectura que usan los estados de la interfaz (compartido; lo mantiene A)."""
from typing import TypedDict

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Alert, Parcel, Reading, Sensor
from ..services.riego import lluvia_24h, recomendar

ETIQUETAS = {"temperature": "Temperatura", "air_humidity": "Humedad aire", "soil_moisture": "Humedad suelo", "light": "Luz"}


class SensorFila(TypedDict):
    id: int
    nombre: str
    valor: str


class ParcelaFila(TypedDict):
    id: int
    name: str
    crop: str
    sensores: list[SensorFila]
    riego: str
    motivo: str


def resumen_parcelas() -> list[ParcelaFila]:
    """Una fila por parcela con la última lectura de cada sensor y su recomendación de riego."""
    out = []
    with Session(engine) as s:
        for p in s.exec(select(Parcel)):
            valores, sensores = {}, []
            for x in s.exec(select(Sensor).where(Sensor.parcel_id == p.id)):
                r = s.exec(select(Reading).where(Reading.sensor_id == x.id).order_by(col(Reading.timestamp).desc())).first()
                valores[x.type] = r.value if r else None
                texto = f"{r.value:.1f} {x.unit}" if r else "—"
                sensores.append({"id": x.id, "nombre": ETIQUETAS.get(x.type, x.type), "valor": texto})
            rec = recomendar(valores.get("soil_moisture"), valores.get("temperature"), lluvia_24h(p.lat, p.lon))
            out.append({"id": p.id, "name": p.name, "crop": p.crop, "sensores": sensores,
                        "riego": ("Regar " + str(rec["minutos"]) + " min" if rec["regar"] else "No regar"), "motivo": rec["motivo"]})
    return out


def alertas_abiertas() -> list[dict]:
    with Session(engine) as s:
        q = select(Alert).where(Alert.resolved == False).order_by(col(Alert.timestamp).desc()).limit(50)  # noqa: E712
        return [{"id": a.id, "fecha": a.timestamp.strftime("%d/%m %H:%M"), "message": a.message} for a in s.exec(q)]


def serie(sensor_id: int, limite: int = 200) -> list[dict]:
    """Últimas lecturas de un sensor en orden cronológico, listas para un gráfico."""
    with Session(engine) as s:
        q = select(Reading).where(Reading.sensor_id == sensor_id).order_by(col(Reading.timestamp).desc()).limit(limite)
        filas = list(s.exec(q))[::-1]
        return [{"hora": r.timestamp.strftime("%d/%m %H:%M"), "valor": round(r.value, 2)} for r in filas]
