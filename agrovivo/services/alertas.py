"""Alertas por umbral (parte C). Se llama desde la API al recibir cada lectura."""
from sqlmodel import Session, col, select

from ..models import Alert, Parcel, Sensor

MARGEN_CRITICA = 0.2  # más de un 20 % fuera del umbral (sobre su valor) = crítica
MARGEN_PREVIO = 0.1  # dentro del umbral pero a menos del 10 % del rango: aviso previo (lo mismo que pinta el panel)


def severidad(mensaje: str) -> str:
    return "critica" if mensaje.startswith("CRÍTICA") else "aviso"


def _mensaje(sensor: Sensor, value: float) -> str | None:
    if sensor.min_value is not None and value < sensor.min_value:
        limite, lado, nombre = sensor.min_value, "bajo", "mínimo"
        exceso = (limite - value) / (abs(limite) or 1)
    elif sensor.max_value is not None and value > sensor.max_value:
        limite, lado, nombre = sensor.max_value, "alto", "máximo"
        exceso = (value - limite) / (abs(limite) or 1)
    elif sensor.min_value is not None and sensor.max_value is not None:
        margen = (sensor.max_value - sensor.min_value) * MARGEN_PREVIO
        if value < sensor.min_value + margen:
            return f"Aviso: {sensor.type} bajo: {value}{sensor.unit} (cerca del mínimo {sensor.min_value})"
        if value > sensor.max_value - margen:
            return f"Aviso: {sensor.type} alto: {value}{sensor.unit} (cerca del máximo {sensor.max_value})"
        return None
    else:
        return None
    nivel = "CRÍTICA" if exceso > MARGEN_CRITICA else "Aviso"
    return f"{nivel}: {sensor.type} {lado}: {value}{sensor.unit} ({nombre} {limite})"


def evaluar(s: Session, sensor: Sensor, value: float) -> Alert | None:
    """Crea y devuelve una Alert si value sale de [min_value, max_value].

    None si está bien o si ya hay una abierta del mismo sentido (bajo/alto) hasta que se resuelva;
    solo se vuelve a avisar si pasa de aviso a crítica.
    """
    msg = _mensaje(sensor, value)
    if msg is None:
        return None
    lado = " bajo:" if " bajo:" in msg else " alto:"
    previa = s.exec(select(Alert).where(Alert.sensor_id == sensor.id, Alert.resolved == False,  # noqa: E712
                                        col(Alert.message).contains(lado))).all()
    if previa and not (severidad(msg) == "critica" and all(severidad(a.message) != "critica" for a in previa)):
        return None
    a = Alert(sensor_id=sensor.id, value=value, message=msg)
    s.add(a)
    from .telegram import avisar
    parcela = s.get(Parcel, sensor.parcel_id)
    avisar(f"{parcela.name if parcela else 'Parcela ' + str(sensor.parcel_id)}: {msg}")  # en el móvil hay que saber de qué parcela es
    return a
