"""Alertas abiertas con su explicación sencilla, para que el asistente (u otra pantalla) las cuente."""
from datetime import datetime, timezone

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Alert, Parcel, Sensor
from ..state.datos import _utc, hace_texto
from .alertas import severidad
from .ayuda_alertas import explicar


def alertas_con_ayuda(limite: int = 30) -> list[dict]:
    """Por alerta abierta: parcela, título, resumen, qué hacer, si hay que ir al campo, si es urgente y hace cuánto."""
    out = []
    with Session(engine) as s:
        parcelas = {p.id: p.name for p in s.exec(select(Parcel))}
        for a in s.exec(select(Alert).where(Alert.resolved == False).order_by(col(Alert.timestamp).desc()).limit(limite)):  # noqa: E712
            x = s.get(Sensor, a.sensor_id)
            if not x:
                continue
            minutos = (datetime.now(timezone.utc) - _utc(a.timestamp)).total_seconds() / 60
            out.append({**explicar(x.type, a.value, x.min_value, x.max_value, x.unit), "parcela": parcelas.get(x.parcel_id, "?"),
                        "critica": severidad(a.message) == "critica", "hace": hace_texto(minutos)})
    return out
