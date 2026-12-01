from datetime import datetime, timedelta, timezone

from sqlmodel import Session, SQLModel, create_engine, func, select

from agrovivo.models import Irrigation, Parcel, Reading
from agrovivo.db import sensores_nuevos
from agrovivo.services import datos_ejemplo as de

HASTA = datetime(2026, 11, 20, 12, 10, tzinfo=timezone.utc)


def test_siempre_los_mismos_valores_desde_el_10_de_noviembre():
    a = list(de.serie("Tomates Invernadero", HASTA))
    b = list(de.serie("Tomates Invernadero", HASTA))
    assert a == b  # misma semilla: idénticos en cualquier ordenador
    assert a[0][0] == datetime(2026, 11, 10, tzinfo=timezone.utc) and a[-1][0] == datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
    assert all(t2 - t1 == timedelta(minutes=30) for (t1, *_), (t2, *_) in zip(a, a[1:]))
    suelos = [v["soil_moisture"] for _, v, _ in a]
    assert 5 <= min(suelos) and max(suelos) <= 86 and any(r for *_, r in a)  # el agricultor de ejemplo riega alguna vez


def test_un_dia_mas_no_cambia_lo_anterior():
    corto = list(de.serie("Aguacates Norte", HASTA))
    largo = list(de.serie("Aguacates Norte", HASTA + timedelta(days=1)))
    assert largo[:len(corto)] == corto and len(largo) == len(corto) + 48


def test_rellenar_solo_anade_lo_que_falta():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        for nombre in de.PARCELAS:
            p = Parcel(name=nombre)
            s.add(p)
            s.flush()
            s.add_all(sensores_nuevos(p.id))
        s.add(Parcel(name="Parcela de un usuario"))  # las que no son de demo no se tocan
        s.commit()
    n = de.rellenar(engine, HASTA)
    assert n == 3 * 4 * len(list(de.serie("Aguacates Norte", HASTA)))
    assert de.rellenar(engine, HASTA) == 0  # segunda vez: nada nuevo
    assert de.rellenar(engine, HASTA + timedelta(days=1)) == 3 * 4 * 48  # el día siguiente se suma solo
    with Session(engine) as s:
        riegos = s.exec(select(func.count()).select_from(Irrigation)).one()
        assert riegos == sum(1 for nombre in de.PARCELAS for *_, r in de.serie(nombre, HASTA + timedelta(days=1)) if r)
        assert s.exec(select(func.count()).select_from(Reading)).one() == n + 3 * 4 * 48
