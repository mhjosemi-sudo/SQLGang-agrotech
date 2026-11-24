"""Alertas por umbral (parte C). Se llama desde la API al recibir cada lectura."""
from sqlmodel import Session

from ..models import Alert, Sensor


def evaluar(s: Session, sensor: Sensor, value: float) -> Alert | None:
    """Crea y devuelve una Alert si value sale de [min_value, max_value]; si no, None."""
    if sensor.min_value is not None and value < sensor.min_value:
        msg = f"{sensor.type} bajo: {value}{sensor.unit} (mínimo {sensor.min_value})"
    elif sensor.max_value is not None and value > sensor.max_value:
        msg = f"{sensor.type} alto: {value}{sensor.unit} (máximo {sensor.max_value})"
    else:
        return None
    a = Alert(sensor_id=sensor.id, value=value, message=msg)
    s.add(a)
    # TODO(C): evitar alertas repetidas seguidas. TODO(D): llamar a telegram.avisar(msg)
    return a
