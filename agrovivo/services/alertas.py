"""Alertas por umbral (parte C). Se llama desde la API al recibir cada lectura."""
from datetime import timedelta

from sqlmodel import Session, col, select

from ..models import Alert, Sensor, ahora

MARGEN_CRITICA = 0.2  # más de un 20 % fuera del umbral (sobre su valor) = crítica
REPETICION = timedelta(minutes=30)  # no se repite la misma alerta abierta antes de este tiempo


def severidad(mensaje: str) -> str:
    return "critica" if mensaje.startswith("CRÍTICA") else "aviso"


def _mensaje(sensor: Sensor, value: float) -> str | None:
    if sensor.min_value is not None and value < sensor.min_value:
        limite, lado, nombre = sensor.min_value, "bajo", "mínimo"
        exceso = (limite - value) / (abs(limite) or 1)
    elif sensor.max_value is not None and value > sensor.max_value:
        limite, lado, nombre = sensor.max_value, "alto", "máximo"
        exceso = (value - limite) / (abs(limite) or 1)
    else:
        return None
    nivel = "CRÍTICA" if exceso > MARGEN_CRITICA else "Aviso"
    return f"{nivel}: {sensor.type} {lado}: {value}{sensor.unit} ({nombre} {limite})"


def evaluar(s: Session, sensor: Sensor, value: float) -> Alert | None:
    """Crea y devuelve una Alert si value sale de [min_value, max_value]; None si está bien o ya hay una igual abierta."""
    msg = _mensaje(sensor, value)
    if msg is None:
        return None
    desde = ahora() - REPETICION
    previa = s.exec(select(Alert).where(Alert.sensor_id == sensor.id, Alert.resolved == False,  # noqa: E712
                                        col(Alert.timestamp) > desde, col(Alert.message).contains(" bajo:" if " bajo:" in msg else " alto:"))).first()
    if previa:
        return None
    a = Alert(sensor_id=sensor.id, value=value, message=msg)
    s.add(a)
    from .telegram import avisar
    avisar(msg)
    return a
