import os

os.environ["AGROVIVO_DB"] = "sqlite:///test_agrovivo.db"

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from agrovivo.api import api  # noqa: E402
from agrovivo.db import engine, init_db  # noqa: E402
from agrovivo.models import Sensor  # noqa: E402
from agrovivo.services.riego import recomendar  # noqa: E402

init_db()
c = TestClient(api)


def sensor(tipo="soil_moisture"):
    with Session(engine) as s:
        return s.exec(select(Sensor).where(Sensor.type == tipo)).first()


def test_recibir_lectura_con_clave():
    x = sensor()
    r = c.post(f"/api/sensors/{x.id}/data", json={"value": 50}, headers={"X-API-Key": x.api_key})
    assert r.status_code == 201 and r.json()["alerta"] is None


def test_clave_incorrecta():
    x = sensor()
    assert c.post(f"/api/sensors/{x.id}/data", json={"value": 50}, headers={"X-API-Key": "mala"}).status_code == 401


def test_umbral_genera_alerta():
    x = sensor()
    r = c.post(f"/api/sensors/{x.id}/data", json={"value": 5}, headers={"X-API-Key": x.api_key})
    assert r.json()["alerta"]


def test_login():
    assert c.post("/api/auth/login", json={"username": "tecnico", "password": "tec1234"}).json()["role"] == "tecnico"
    assert c.post("/api/auth/login", json={"username": "tecnico", "password": "x"}).status_code == 401


def test_riego():
    assert recomendar(20, 35)["minutos"] == 30
    assert recomendar(60, 20)["regar"] is False
