"""Conexión SQLite, creación de tablas y datos de ejemplo (parte A)."""
import hashlib
import os
import secrets
import sys

from sqlmodel import Session, SQLModel, create_engine, select

from .models import Parcel, Sensor, User
from .services.cultivos import umbral

DB_URL = os.getenv("AGROVIVO_DB", "sqlite:///agrovivo.db")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False} if DB_URL.startswith("sqlite") else {})  # AGROVIVO_DB admite PostgreSQL

TIPOS = {  # tipo -> (unidad, mínimo, máximo)
    "temperature": ("°C", 5, 38),
    "air_humidity": ("%", 30, 90),
    "soil_moisture": ("%", 25, 80),
    "light": ("lx", None, None),
}


def hash_password(password: str) -> str:
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


def check_password(password: str, stored: str) -> bool:
    salt, h = stored.split("$")
    return secrets.compare_digest(hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex(), h)


def sensores_nuevos(parcel_id: int, cultivo: str = "") -> list[Sensor]:
    """Los 4 sensores de una parcela nueva, con los umbrales de su cultivo (si lo conocemos) y su clave API."""
    out = []
    for tipo, (unidad, mn, mx) in TIPOS.items():
        mn, mx = umbral(cultivo, tipo, (mn, mx))
        out.append(Sensor(parcel_id=parcel_id, type=tipo, unit=unidad, min_value=mn, max_value=mx, api_key=secrets.token_urlsafe(12)))
    return out


def init_db() -> None:
    """Crea tablas y, si está vacía, parcelas/sensores/usuarios de demo."""
    SQLModel.metadata.create_all(engine)
    # shortcut: solo añade índices que falten en BBDD antiguas; columnas nuevas exigirían Alembic
    for t in SQLModel.metadata.tables.values():
        for ix in t.indexes:
            ix.create(engine, checkfirst=True)
    with Session(engine) as s:
        if s.exec(select(Parcel)).first():
            datos_ejemplo_al_dia()
            return
        s.add(User(username="agricultor", password_hash=hash_password("agro1234"), role="agricultor"))
        s.add(User(username="tecnico", password_hash=hash_password("tec1234"), role="tecnico"))
        for nombre, cultivo, lat, lon in [
            ("Aguacates Norte", "Aguacate", 36.752, -3.521),
            ("Tomates Invernadero", "Tomate", 36.744, -3.515),
            ("Chirimoyos Sur", "Chirimoya", 36.738, -3.53),
        ]:
            p = Parcel(name=nombre, crop=cultivo, lat=lat, lon=lon)
            s.add(p)
            s.flush()
            s.add_all(sensores_nuevos(p.id, cultivo))
        s.commit()
    datos_ejemplo_al_dia()


def datos_ejemplo_al_dia() -> None:
    """Lecturas fijas de ejemplo desde el 10-nov (services/datos_ejemplo.py). En los tests no, para no llenar su BBDD."""
    if "pytest" in sys.modules or os.getenv("AGROVIVO_EJEMPLO", "1") == "0":
        return
    from .services.datos_ejemplo import al_dia
    al_dia(engine)
