"""Modelo de datos (parte A). Cambiar tablas = cambiar docs/contrato.md con OK de los 4."""
from datetime import datetime, timezone

from sqlalchemy import Index
from sqlmodel import Field, SQLModel


def ahora() -> datetime:
    return datetime.now(timezone.utc)  # siempre con zona (UTC)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    role: str = "agricultor"  # agricultor | tecnico


class Parcel(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    crop: str = ""
    lat: float = 36.7447  # Motril por defecto
    lon: float = -3.5203
    area_m2: float = 1000


class Sensor(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    parcel_id: int = Field(foreign_key="parcel.id", index=True)
    type: str  # temperature | air_humidity | soil_moisture | light
    unit: str
    api_key: str  # la usa el sensor (ESP32/simulador) en la cabecera X-API-Key
    min_value: float | None = None  # umbral inferior -> alerta
    max_value: float | None = None  # umbral superior -> alerta


class Reading(SQLModel, table=True):
    __table_args__ = (Index("ix_reading_sensor_ts", "sensor_id", "timestamp"),)  # histórico por rango

    id: int | None = Field(default=None, primary_key=True)
    sensor_id: int = Field(foreign_key="sensor.id", index=True)
    timestamp: datetime = Field(default_factory=ahora, index=True)
    value: float


class Alert(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sensor_id: int = Field(foreign_key="sensor.id", index=True)
    timestamp: datetime = Field(default_factory=ahora)
    value: float
    message: str
    resolved: bool = False


class ParcelShape(SQLModel, table=True):
    """Contorno dibujado de una parcela: lista JSON [[lat, lon], ...] (tabla aparte para no tocar Parcel)."""
    parcel_id: int = Field(foreign_key="parcel.id", primary_key=True)
    points: str


class Irrigation(SQLModel, table=True):
    """Orden de riego de una parcela. La ejecuta la electroválvula (o el simulador): applied=True cuando ya se hizo."""
    id: int | None = Field(default=None, primary_key=True)
    parcel_id: int = Field(foreign_key="parcel.id", index=True)
    timestamp: datetime = Field(default_factory=ahora)
    minutes: int
    source: str = "manual"  # manual | auto
    applied: bool = False
