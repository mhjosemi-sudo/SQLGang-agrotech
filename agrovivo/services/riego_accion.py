"""Acciones de riego: riego a mano (botón) y riego automático cuando el suelo está en estado crítico."""
import os
from datetime import timedelta

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Irrigation, Parcel, Sensor, ahora
from .riego import lluvia_guardada

CRITICO = 15.0  # % de humedad del suelo por debajo del cual la parcela se riega sola
MINUTOS_AUTO = 30
LLUVIA_SIN_RIEGO_MM = 5.0  # con tanta lluvia prevista en 24 h, el riego automático espera
LITROS_MIN_M2 = 0.02  # caudal del goteo: 1.000 m² gastan ~20 L por minuto de riego (ajustable)
PUNTOS_POR_MINUTO = 1.2  # cuánto sube la humedad del suelo por minuto de riego (lo usa el simulador)
# Entre dos riegos automáticos de la misma parcela. 2 min vale para la demo con tiempo acelerado; en el campo, 6 h (21600).
ENFRIAMIENTO = timedelta(seconds=int(os.getenv("AGROVIVO_RIEGO_ENFRIAMIENTO_S", "120")))


def regar(parcel_id: int, minutos: int, origen: str = "manual") -> Irrigation:
    """Registra la orden de riego. Minutos entre 1 y 60."""
    if not 1 <= minutos <= 60:
        raise ValueError("El riego dura entre 1 y 60 minutos")
    with Session(engine) as s:
        if origen == "manual":  # doble clic o evento repetido: la misma orden a mano en 30 s no se duplica
            previa = s.exec(select(Irrigation).where(Irrigation.parcel_id == parcel_id, Irrigation.source == "manual",
                                                      col(Irrigation.timestamp) > ahora() - timedelta(seconds=30))).first()
            if previa:
                return previa
        r = Irrigation(parcel_id=parcel_id, minutes=minutos, source=origen)
        s.add(r)
        s.commit()
        s.refresh(r)
        return r


def riego_auto(s: Session, sensor: Sensor, valor: float) -> Irrigation | None:
    """Si el suelo está crítico y no se regó hace poco, deja puesta una orden de riego automático (la guarda quien llama)."""
    if sensor.type != "soil_moisture" or valor >= CRITICO:
        return None
    p = s.get(Parcel, sensor.parcel_id)
    lluvia = lluvia_guardada(p.lat, p.lon) if p else None
    if lluvia is not None and lluvia >= LLUVIA_SIN_RIEGO_MM:
        return None  # va a llover: mejor esperar que regar
    reciente = s.exec(select(Irrigation).where(Irrigation.parcel_id == sensor.parcel_id, col(Irrigation.timestamp) > ahora() - ENFRIAMIENTO)).first()
    if reciente:
        return None
    r = Irrigation(parcel_id=sensor.parcel_id, minutes=MINUTOS_AUTO, source="auto")
    s.add(r)
    return r


def litros(minutos: int, area_m2: float) -> int:
    """Agua que gasta un riego (estimación a caudal fijo por m²)."""
    return round(minutos * area_m2 * LITROS_MIN_M2)


def historial(limite: int = 30) -> list[dict]:
    """Últimos riegos de todas las parcelas, el más reciente primero."""
    from ..models import Parcel
    with Session(engine) as s:
        parcelas = {p.id: p for p in s.exec(select(Parcel))}
        q = select(Irrigation).order_by(col(Irrigation.timestamp).desc()).limit(limite)
        return [{"parcela": parcelas[r.parcel_id].name if r.parcel_id in parcelas else "?", "fecha": r.timestamp.astimezone().strftime("%d/%m %H:%M"),
                 "minutos": r.minutes, "litros": litros(r.minutes, parcelas[r.parcel_id].area_m2) if r.parcel_id in parcelas else 0,
                 "origen": "Automático" if r.source == "auto" else "A mano"} for r in s.exec(q)]
