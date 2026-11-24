import os

os.environ["AGROVIVO_DB"] = "sqlite:///test_agrovivo.db"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session, select  # noqa: E402
from starlette.websockets import WebSocketDisconnect  # noqa: E402

from agrovivo.api import api  # noqa: E402
from agrovivo.auth import crear_token, leer_token  # noqa: E402
from agrovivo.db import engine, init_db  # noqa: E402
from agrovivo.models import Alert, Sensor  # noqa: E402
from agrovivo.services.riego import recomendar  # noqa: E402

init_db()
c = TestClient(api)


def cabecera(usuario, clave):
    t = c.post("/api/auth/login", json={"username": usuario, "password": clave}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


AGR = cabecera("agricultor", "agro1234")
TEC = cabecera("tecnico", "tec1234")


def sensor(tipo="soil_moisture"):
    with Session(engine) as s:
        return s.exec(select(Sensor).where(Sensor.type == tipo)).first()


# ---- lecturas ----
def test_recibir_lectura_con_clave():
    x = sensor()
    r = c.post(f"/api/sensors/{x.id}/data", json={"value": 50}, headers={"X-API-Key": x.api_key})
    assert r.status_code == 201 and r.json()["alerta"] is None


def test_clave_incorrecta():
    x = sensor()
    assert c.post(f"/api/sensors/{x.id}/data", json={"value": 50}, headers={"X-API-Key": "mala"}).status_code == 401


def test_umbral_genera_alerta():
    x = sensor()
    with Session(engine) as s:  # alertas abiertas de otros tests no deben tapar la nueva (no se repiten)
        for a in s.exec(select(Alert)):
            a.resolved = True
        s.commit()
    r = c.post(f"/api/sensors/{x.id}/data", json={"value": 5}, headers={"X-API-Key": x.api_key})
    assert r.json()["alerta"]


def test_valor_imposible_se_rechaza():
    x = sensor()
    r = c.post(f"/api/sensors/{x.id}/data", json={"value": 500}, headers={"X-API-Key": x.api_key})
    assert r.status_code == 422


# ---- sesión y roles ----
def test_login_devuelve_token_valido():
    r = c.post("/api/auth/login", json={"username": "tecnico", "password": "tec1234"}).json()
    assert r["role"] == "tecnico" and leer_token(r["token"])["r"] == "tecnico"
    assert c.post("/api/auth/login", json={"username": "tecnico", "password": "x"}).status_code == 401


def test_token_falso_o_caducado():
    assert leer_token("basura") is None
    assert leer_token(crear_token("a", "agricultor") + "x") is None
    assert c.get("/api/parcels").status_code == 401
    assert c.get("/api/parcels", headers={"Authorization": "Bearer falso"}).status_code == 401


def test_tecnico_solo_lee():
    assert c.get("/api/parcels", headers=TEC).status_code == 200
    assert c.post("/api/parcels", json={"name": "X"}, headers=TEC).status_code == 403


def test_clave_api_oculta_al_tecnico():
    pid = c.get("/api/parcels", headers=AGR).json()[0]["id"]
    assert "api_key" in c.get(f"/api/parcels/{pid}/sensors", headers=AGR).json()[0]
    assert "api_key" not in c.get(f"/api/parcels/{pid}/sensors", headers=TEC).json()[0]


# ---- CRUD ----
def test_crud_parcela_y_sensor():
    p = c.post("/api/parcels", json={"name": "Prueba", "crop": "Mango"}, headers=AGR)
    assert p.status_code == 201
    pid = p.json()["id"]
    assert c.put(f"/api/parcels/{pid}", json={"name": "Renombrada", "area_m2": 500}, headers=AGR).json()["name"] == "Renombrada"
    x = c.post("/api/sensors", json={"parcel_id": pid, "type": "temperature", "min_value": 2, "max_value": 40}, headers=AGR)
    assert x.status_code == 201 and x.json()["unit"] == "°C"
    sid = x.json()["id"]
    assert c.put(f"/api/sensors/{sid}/thresholds", json={"min_value": 0, "max_value": 35}, headers=AGR).json()["max_value"] == 35
    c.post(f"/api/sensors/{sid}/data", json={"value": 20}, headers={"X-API-Key": x.json()["api_key"]})
    assert c.delete(f"/api/parcels/{pid}", headers=AGR).status_code == 204
    assert c.get(f"/api/sensors/{sid}/data", headers=AGR).status_code == 404  # se borró en cascada


def test_validaciones_de_entrada():
    assert c.post("/api/parcels", json={"name": ""}, headers=AGR).status_code == 422
    assert c.post("/api/parcels", json={"name": "a", "lat": 999}, headers=AGR).status_code == 422
    pid = c.get("/api/parcels", headers=AGR).json()[0]["id"]
    assert c.post("/api/sensors", json={"parcel_id": pid, "type": "radar"}, headers=AGR).status_code == 422
    assert c.post("/api/sensors", json={"parcel_id": pid, "type": "light", "min_value": 9, "max_value": 1}, headers=AGR).status_code == 422
    assert c.post("/api/sensors", json={"parcel_id": 9999, "type": "light"}, headers=AGR).status_code == 404


def test_paginacion_historico():
    x = sensor("light")
    for v in (1, 2, 3):
        c.post(f"/api/sensors/{x.id}/data", json={"value": v}, headers={"X-API-Key": x.api_key})
    todo = c.get(f"/api/sensors/{x.id}/data", headers=AGR).json()
    assert len(c.get(f"/api/sensors/{x.id}/data?limit=2", headers=AGR).json()) == 2
    assert c.get(f"/api/sensors/{x.id}/data?limit=2&offset=1", headers=AGR).json()[0]["id"] == todo[1]["id"]


# ---- WebSocket ----
def test_websocket_exige_token_y_envia_lecturas():
    pid = c.get("/api/parcels", headers=AGR).json()[0]["id"]
    with pytest.raises(WebSocketDisconnect):
        with c.websocket_connect(f"/ws/parcels/{pid}?token=mal"):
            pass
    x = sensor("temperature")
    token = AGR["Authorization"][7:]
    with c.websocket_connect(f"/ws/parcels/{x.parcel_id}?token={token}") as ws:
        c.post(f"/api/sensors/{x.id}/data", json={"value": 21.5}, headers={"X-API-Key": x.api_key})
        assert ws.receive_json()["value"] == 21.5


def test_riego():
    assert recomendar(20, 35)["minutos"] == 30
    assert recomendar(60, 20)["regar"] is False


def test_init_db_anade_indice_a_bbdd_antigua():
    from sqlalchemy import inspect, text
    from agrovivo.db import engine, init_db
    with engine.begin() as c:
        c.execute(text("DROP INDEX IF EXISTS ix_reading_sensor_ts"))
    init_db()
    assert "ix_reading_sensor_ts" in {i["name"] for i in inspect(engine).get_indexes("reading")}
