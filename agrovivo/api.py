"""API REST (parte A). Docs interactivas en http://localhost:8000/docs"""
from datetime import datetime, timezone

from fastapi import APIRouter, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from .db import check_password, engine
from .models import Alert, Parcel, Reading, Sensor, User, ahora
from .services.alertas import evaluar

router = APIRouter(prefix="/api")


def utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)  # sin zona = UTC


class LecturaIn(BaseModel):
    value: float = Field(allow_inf_nan=False)
    timestamp: datetime | None = None


class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(datos: LoginIn):
    # TODO(A): devolver un token firmado y proteger los endpoints por rol
    with Session(engine) as s:
        u = s.exec(select(User).where(User.username == datos.username)).first()
        if not u or not check_password(datos.password, u.password_hash):
            raise HTTPException(401, "Usuario o contraseña incorrectos")
        return {"username": u.username, "role": u.role}


@router.get("/parcels")
def parcelas():
    with Session(engine) as s:
        return s.exec(select(Parcel)).all()


@router.get("/parcels/{parcel_id}/sensors")
def sensores(parcel_id: int):
    with Session(engine) as s:
        q = select(Sensor).where(Sensor.parcel_id == parcel_id)
        return [x.model_dump(exclude={"api_key"}) for x in s.exec(q)]


@router.post("/sensors/{sensor_id}/data", status_code=201)
def recibir(sensor_id: int, datos: LecturaIn, x_api_key: str = Header(...)):
    with Session(engine) as s:
        sensor = s.get(Sensor, sensor_id)
        if not sensor or sensor.api_key != x_api_key:
            raise HTTPException(401, "Sensor o clave no válidos")
        ts = utc(datos.timestamp) if datos.timestamp else ahora()
        r = Reading(sensor_id=sensor_id, value=datos.value, timestamp=ts)
        s.add(r)
        alerta = evaluar(s, sensor, datos.value)
        s.commit()
        return {"id": r.id, "alerta": alerta.message if alerta else None}


@router.get("/sensors/{sensor_id}/data")
def historico(sensor_id: int, desde: datetime | None = None, hasta: datetime | None = None, limit: int = 500):
    with Session(engine) as s:
        q = select(Reading).where(Reading.sensor_id == sensor_id)
        if desde:
            q = q.where(Reading.timestamp >= utc(desde))
        if hasta:
            q = q.where(Reading.timestamp <= utc(hasta))
        return s.exec(q.order_by(col(Reading.timestamp).desc()).limit(min(limit, 5000))).all()


@router.get("/dashboard")
def dashboard():
    """Última lectura de cada sensor + alertas sin resolver."""
    with Session(engine) as s:
        out = []
        for p in s.exec(select(Parcel)):
            lista = []
            for x in s.exec(select(Sensor).where(Sensor.parcel_id == p.id)):
                ult = s.exec(select(Reading).where(Reading.sensor_id == x.id).order_by(col(Reading.timestamp).desc())).first()
                lista.append({"id": x.id, "type": x.type, "unit": x.unit, "value": ult.value if ult else None, "timestamp": ult.timestamp if ult else None})
            out.append({"parcel": p, "sensors": lista})
        alertas = s.exec(select(Alert).where(Alert.resolved == False).order_by(col(Alert.timestamp).desc()).limit(50)).all()  # noqa: E712
        return {"parcels": out, "alerts": alertas}


api = FastAPI(title="Agrovivo API", description="II Reto Agrotech Startup 2026")
api.include_router(router)
