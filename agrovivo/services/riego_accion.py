"""Acciones de riego: riego a mano (botón) y riego automático cuando el suelo está en estado crítico."""
import os
from datetime import timedelta

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Irrigation, Sensor, ahora

CRITICO = 15.0  # % de humedad del suelo por debajo del cual la parcela se riega sola
MINUTOS_AUTO = 30
PUNTOS_POR_MINUTO = 1.2  # cuánto sube la humedad del suelo por minuto de riego (lo usa el simulador)
# Entre dos riegos automáticos de la misma parcela. 2 min vale para la demo con tiempo acelerado; en el campo, 6 h (21600).
ENFRIAMIENTO = timedelta(seconds=int(os.getenv("AGROVIVO_RIEGO_ENFRIAMIENTO_S", "120")))


def regar(parcel_id: int, minutos: int, origen: str = "manual") -> Irrigation:
    """Registra la orden de riego. Minutos entre 1 y 60."""
    if not 1 <= minutos <= 60:
        raise ValueError("El riego dura entre 1 y 60 minutos")
    with Session(engine) as s:
        r = Irrigation(parcel_id=parcel_id, minutes=minutos, source=origen)
        s.add(r)
        s.commit()
        s.refresh(r)
        return r


def riego_auto(s: Session, sensor: Sensor, valor: float) -> Irrigation | None:
    """Si el suelo está crítico y no se regó hace poco, deja puesta una orden de riego automático (la guarda quien llama)."""
    if sensor.type != "soil_moisture" or valor >= CRITICO:
        return None
    reciente = s.exec(select(Irrigation).where(Irrigation.parcel_id == sensor.parcel_id, col(Irrigation.timestamp) > ahora() - ENFRIAMIENTO)).first()
    if reciente:
        return None
    r = Irrigation(parcel_id=sensor.parcel_id, minutes=MINUTOS_AUTO, source="auto")
    s.add(r)
    return r


def historial(limite: int = 30) -> list[dict]:
    """Últimos riegos de todas las parcelas, el más reciente primero."""
    from ..models import Parcel
    with Session(engine) as s:
        nombres = {p.id: p.name for p in s.exec(select(Parcel))}
        q = select(Irrigation).order_by(col(Irrigation.timestamp).desc()).limit(limite)
        return [{"parcela": nombres.get(r.parcel_id, "?"), "fecha": r.timestamp.astimezone().strftime("%d/%m %H:%M"), "minutos": r.minutes,
                 "origen": "Automático" if r.source == "auto" else "A mano"} for r in s.exec(q)]
