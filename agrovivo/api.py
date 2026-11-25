"""API REST (parte A). Docs interactivas en http://localhost:8000/docs

- Sensores/simulador envían lecturas con cabecera X-API-Key (sin token).
- Personas: POST /api/auth/login devuelve un token; se manda como `Authorization: Bearer <token>`.
- Rol `tecnico` = solo lectura. Rol `agricultor` = lectura y gestión.
"""
import asyncio
import secrets
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, model_validator
from sqlmodel import Session, col, delete, select

from .auth import crear_token, leer_token, solo_agricultor, usuario_actual
from .db import TIPOS, check_password, engine
from .models import Alert, Irrigation, Parcel, ParcelShape, Reading, Sensor, User, ahora
from .services.alertas import evaluar
from .services.riego_accion import riego_auto

router = APIRouter(prefix="/api")

# Valores físicamente posibles por tipo: fuera de rango se rechaza la lectura (sensor roto)
RANGOS = {"temperature": (-50, 80), "air_humidity": (0, 100), "soil_moisture": (0, 100), "light": (0, 200_000)}
TipoSensor = Literal["temperature", "air_humidity", "soil_moisture", "light"]


def utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)  # sin zona = UTC


def o404(objeto, que: str):
    if objeto is None:
        raise HTTPException(404, f"{que} no encontrada")
    return objeto


class LecturaIn(BaseModel):
    value: float = Field(allow_inf_nan=False)
    timestamp: datetime | None = None


class LoginIn(BaseModel):
    username: str
    password: str


class ParcelaIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    crop: str = Field("", max_length=40)
    lat: float = Field(36.7447, ge=-90, le=90)
    lon: float = Field(-3.5203, ge=-180, le=180)
    area_m2: float = Field(1000, gt=0)


class Umbrales(BaseModel):
    min_value: float | None = None
    max_value: float | None = None

    @model_validator(mode="after")
    def _orden(self):
        if self.min_value is not None and self.max_value is not None and self.min_value >= self.max_value:
            raise ValueError("min_value debe ser menor que max_value")
        return self


class SensorIn(Umbrales):
    parcel_id: int
    type: TipoSensor


# ---------- Sesión ----------
@router.post("/auth/login")
def login(datos: LoginIn):
    with Session(engine) as s:
        u = s.exec(select(User).where(User.username == datos.username)).first()
        if not u or not check_password(datos.password, u.password_hash):
            raise HTTPException(401, "Usuario o contraseña incorrectos")
        return {"token": crear_token(u.username, u.role), "username": u.username, "role": u.role}


# ---------- Parcelas ----------
@router.get("/parcels")
def parcelas(_: dict = Depends(usuario_actual)):
    with Session(engine) as s:
        return s.exec(select(Parcel)).all()


@router.post("/parcels", status_code=201)
def crear_parcela(datos: ParcelaIn, _: dict = Depends(solo_agricultor)):
    with Session(engine) as s:
        p = Parcel(**datos.model_dump())
        s.add(p)
        s.commit()
        s.refresh(p)
        return p


@router.put("/parcels/{parcel_id}")
def editar_parcela(parcel_id: int, datos: ParcelaIn, _: dict = Depends(solo_agricultor)):
    with Session(engine) as s:
        p = o404(s.get(Parcel, parcel_id), "Parcela")
        for k, v in datos.model_dump().items():
            setattr(p, k, v)
        s.commit()
        s.refresh(p)
        return p


@router.delete("/parcels/{parcel_id}", status_code=204)
def borrar_parcela(parcel_id: int, _: dict = Depends(solo_agricultor)):
    """Borra la parcela y, en cascada, sus sensores, lecturas y alertas."""
    with Session(engine) as s:
        o404(s.get(Parcel, parcel_id), "Parcela")
        ids = list(s.exec(select(Sensor.id).where(Sensor.parcel_id == parcel_id)))
        if ids:
            s.exec(delete(Reading).where(col(Reading.sensor_id).in_(ids)))
            s.exec(delete(Alert).where(col(Alert.sensor_id).in_(ids)))
            s.exec(delete(Sensor).where(col(Sensor.parcel_id) == parcel_id))
        s.exec(delete(Irrigation).where(col(Irrigation.parcel_id) == parcel_id))
        s.exec(delete(ParcelShape).where(col(ParcelShape.parcel_id) == parcel_id))
        s.exec(delete(Parcel).where(col(Parcel.id) == parcel_id))
        s.commit()


# ---------- Sensores ----------
@router.get("/parcels/{parcel_id}/sensors")
def sensores(parcel_id: int, usuario: dict = Depends(usuario_actual)):
    """La clave API solo la ve el agricultor."""
    oculto = set() if usuario["r"] == "agricultor" else {"api_key"}
    with Session(engine) as s:
        return [x.model_dump(exclude=oculto) for x in s.exec(select(Sensor).where(Sensor.parcel_id == parcel_id))]


@router.post("/sensors", status_code=201)
def crear_sensor(datos: SensorIn, _: dict = Depends(solo_agricultor)):
    with Session(engine) as s:
        o404(s.get(Parcel, datos.parcel_id), "Parcela")
        x = Sensor(parcel_id=datos.parcel_id, type=datos.type, unit=TIPOS[datos.type][0],
                   min_value=datos.min_value, max_value=datos.max_value, api_key=secrets.token_urlsafe(12))
        s.add(x)
        s.commit()
        s.refresh(x)
        return x  # única respuesta que lleva la api_key, para configurar el sensor


@router.put("/sensors/{sensor_id}/thresholds")
def cambiar_umbrales(sensor_id: int, datos: Umbrales, _: dict = Depends(solo_agricultor)):
    with Session(engine) as s:
        x = o404(s.get(Sensor, sensor_id), "Sensor")
        x.min_value, x.max_value = datos.min_value, datos.max_value
        s.commit()
        s.refresh(x)
        return x.model_dump(exclude={"api_key"})


@router.delete("/sensors/{sensor_id}", status_code=204)
def borrar_sensor(sensor_id: int, _: dict = Depends(solo_agricultor)):
    with Session(engine) as s:
        x = o404(s.get(Sensor, sensor_id), "Sensor")
        s.exec(delete(Reading).where(col(Reading.sensor_id) == sensor_id))
        s.exec(delete(Alert).where(col(Alert.sensor_id) == sensor_id))
        s.delete(x)
        s.commit()


# ---------- Lecturas ----------
@router.post("/sensors/{sensor_id}/data", status_code=201)
def recibir(sensor_id: int, datos: LecturaIn, x_api_key: str = Header(...)):
    with Session(engine) as s:
        sensor = s.get(Sensor, sensor_id)
        if not sensor or not secrets.compare_digest(sensor.api_key, x_api_key):
            raise HTTPException(401, "Sensor o clave no válidos")
        mn, mx = RANGOS[sensor.type]
        if not mn <= datos.value <= mx:
            raise HTTPException(422, f"Valor fuera del rango posible para {sensor.type} ({mn} a {mx})")
        ts = utc(datos.timestamp) if datos.timestamp else ahora()
        r = Reading(sensor_id=sensor_id, value=datos.value, timestamp=ts)
        s.add(r)
        alerta = evaluar(s, sensor, datos.value)
        riego_auto(s, sensor, datos.value)
        s.commit()
        return {"id": r.id, "alerta": alerta.message if alerta else None}


@router.get("/sensors/{sensor_id}/data")
def historico(sensor_id: int, desde: datetime | None = None, hasta: datetime | None = None,
              limit: int = 500, offset: int = 0, _: dict = Depends(usuario_actual)):
    """Más reciente primero. `limit` máx 5000; usa `offset` para paginar."""
    with Session(engine) as s:
        o404(s.get(Sensor, sensor_id), "Sensor")
        q = select(Reading).where(Reading.sensor_id == sensor_id)
        if desde:
            q = q.where(Reading.timestamp >= utc(desde))
        if hasta:
            q = q.where(Reading.timestamp <= utc(hasta))
        q = q.order_by(col(Reading.timestamp).desc()).offset(max(offset, 0)).limit(max(1, min(limit, 5000)))
        return s.exec(q).all()


@router.get("/dashboard")
def dashboard(_: dict = Depends(usuario_actual)):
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


@api.websocket("/ws/parcels/{parcel_id}")
async def ws_parcela(ws: WebSocket, parcel_id: int, token: str = ""):
    """Empuja cada lectura nueva de la parcela. Conectar con ?token=<token del login>."""
    if not leer_token(token):
        await ws.close(code=1008)
        return
    await ws.accept()

    def nuevas(desde_id: int) -> list[dict]:
        # shortcut: consulta cada 2 s en vez de un bus de eventos; cambiar si hay muchas parcelas
        with Session(engine) as s:
            q = (select(Reading, Sensor.type).join(Sensor, col(Sensor.id) == col(Reading.sensor_id))
                 .where(Sensor.parcel_id == parcel_id, Reading.id > desde_id).order_by(col(Reading.id)).limit(100))
            return [{"id": r.id, "sensor_id": r.sensor_id, "type": t, "value": r.value, "timestamp": r.timestamp.isoformat()} for r, t in s.exec(q)]

    with Session(engine) as s:
        ultimo = s.exec(select(Reading.id).order_by(col(Reading.id).desc())).first() or 0
    try:
        while True:
            for fila in await asyncio.to_thread(nuevas, ultimo):
                await ws.send_json(fila)
                ultimo = fila["id"]
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
