import pytest
from sqlmodel import Session, select

from agrovivo.db import engine, init_db
from agrovivo.models import Irrigation, Sensor
from agrovivo.services import riego_accion as ra

init_db()


def _sensor_suelo(s):
    return s.exec(select(Sensor).where(Sensor.type == "soil_moisture")).first()


def test_regar_a_mano_se_registra():
    r = ra.regar(1, 20)
    assert (r.minutes, r.source, r.applied) == (20, "manual", False)


def test_doble_clic_no_duplica():
    a = ra.regar(2, 10)
    assert ra.regar(2, 10).id == a.id


def test_minutos_fuera_de_rango():
    with pytest.raises(ValueError):
        ra.regar(1, 0)
    with pytest.raises(ValueError):
        ra.regar(1, 61)


def test_riego_automatico_solo_si_critico_y_una_vez():
    with Session(engine) as s:
        x = _sensor_suelo(s)
        s.exec(Irrigation.__table__.delete().where(Irrigation.parcel_id == x.parcel_id))
        assert ra.riego_auto(s, x, 40.0) is None  # suelo bien: no riega
        r = ra.riego_auto(s, x, 10.0)  # crítico: riega
        assert r and r.source == "auto"
        s.commit()
        assert ra.riego_auto(s, x, 9.0) is None  # acaba de regar: espera


def test_historial_marca_origen():
    ra.regar(1, 5, "auto")
    assert ra.historial(3)[0]["origen"] == "Automático"


def test_litros_por_riego():
    assert ra.litros(20, 1000) == 400


def test_no_riega_solo_si_va_a_llover(monkeypatch):
    with Session(engine) as s:
        x = _sensor_suelo(s)
        s.exec(Irrigation.__table__.delete().where(Irrigation.parcel_id == x.parcel_id))
        monkeypatch.setattr(ra, "lluvia_guardada", lambda lat, lon: 12.0)
        assert ra.riego_auto(s, x, 5.0) is None  # crítico pero llueve 12 mm: espera
        monkeypatch.setattr(ra, "lluvia_guardada", lambda lat, lon: 0.0)
        assert ra.riego_auto(s, x, 5.0) is not None
