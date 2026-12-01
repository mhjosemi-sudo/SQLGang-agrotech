import os

os.environ.setdefault("AGROVIVO_DB", "sqlite:///test_servicios.db")

from sqlmodel import Session, SQLModel  # noqa: E402

from agrovivo.db import engine  # noqa: E402
from agrovivo.models import Sensor  # noqa: E402
from agrovivo.services.alertas import evaluar, severidad  # noqa: E402
from agrovivo.services.riego import recomendar  # noqa: E402


def test_riego_por_humedad_y_lluvia():
    assert recomendar(None, 20)["regar"] is False
    assert recomendar(20, 35) == {"regar": True, "minutos": 30, "motivo": "Suelo muy seco (20%)"}
    assert recomendar(35, 20)["minutos"] == 10
    assert recomendar(60, 20)["regar"] is False
    assert recomendar(20, 20, lluvia_mm=8)["regar"] is False  # va a llover
    assert recomendar(20, 20, lluvia_mm=1)["regar"] is True


def test_alertas_severidad_y_sin_repetir():
    SQLModel.metadata.create_all(engine)  # sin borrar: la BBDD de prueba es compartida
    with Session(engine) as s:
        x = Sensor(parcel_id=1, type="soil_moisture", unit="%", api_key="k", min_value=25, max_value=80)
        s.add(x)
        s.commit()
        assert evaluar(s, x, 50) is None
        a = evaluar(s, x, 24)
        assert a and severidad(a.message) == "aviso"
        s.commit()
        assert evaluar(s, x, 23) is None  # misma alerta abierta: no se repite
        b = evaluar(s, x, 90)  # otro sentido (alto): sí
        assert b and "alto" in b.message
        s.commit()
        x2 = Sensor(parcel_id=1, type="temperature", unit="°C", api_key="k2", min_value=5, max_value=38)
        s.add(x2)
        s.commit()
        assert severidad(evaluar(s, x2, 2).message) == "critica"


def test_export_csv_tiene_cabecera():
    from agrovivo.services.export import csv_historico
    assert csv_historico().splitlines()[0] == "parcela,sensor,unidad,fecha_utc,valor"


def test_alerta_abierta_no_se_repite_pero_si_empeora():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        x = Sensor(parcel_id=1, type="air_humidity", unit="%", api_key="kh", min_value=40, max_value=85)
        s.add(x)
        s.commit()
        assert evaluar(s, x, 38) is not None  # aviso
        s.commit()
        assert evaluar(s, x, 37) is None  # sigue abierta: no se duplica
        c = evaluar(s, x, 20)  # empeora a crítica: avisa otra vez
        assert c and severidad(c.message) == "critica"
        s.commit()
        assert evaluar(s, x, 19) is None


def test_aviso_previo_cerca_del_umbral_como_en_el_panel():
    """Si el panel pinta «aviso» (a menos del 10 % del rango de un umbral), también se crea la alerta."""
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        x = Sensor(parcel_id=1, type="temperature", unit="°C", api_key="kp", min_value=5, max_value=38)
        s.add(x)
        s.commit()
        assert evaluar(s, x, 30) is None  # lejos de los dos umbrales
        a = evaluar(s, x, 36)  # 38 - 3,3 = 34,7: ya está cerca del máximo
        assert a and severidad(a.message) == "aviso" and "alto" in a.message and "cerca" in a.message
        s.commit()
        assert evaluar(s, x, 37) is None  # sigue abierta: no se duplica
        b = evaluar(s, x, 6)  # cerca del mínimo: otro sentido
        assert b and "bajo" in b.message


def test_explicacion_del_aviso_previo():
    from agrovivo.services.ayuda_alertas import explicar
    e = explicar("temperature", 6, 5, 38, "°C")
    assert e["titulo"].startswith("Cuidado") and "helada" in e["titulo"]


def test_aviso_de_telegram_dice_la_parcela(monkeypatch):
    from agrovivo.models import Parcel
    from agrovivo.services import telegram
    enviados = []
    monkeypatch.setattr(telegram, "avisar", enviados.append)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        p = Parcel(name="Higueras Test", crop="Higuera", lat=36.7, lon=-3.5)
        s.add(p)
        s.commit()
        x = Sensor(parcel_id=p.id, type="soil_moisture", unit="%", api_key="kt", min_value=25, max_value=80)
        s.add(x)
        s.commit()
        assert evaluar(s, x, 10)
        assert enviados and enviados[-1].startswith("Higueras Test: ")


def test_telegram_no_bloquea_ni_falla_sin_configurar(monkeypatch):
    from agrovivo.services import telegram
    monkeypatch.delenv("TELEGRAM_TOKEN", raising=False)
    assert telegram.avisar("x") is False
    monkeypatch.setenv("TELEGRAM_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "c")
    enviados = []
    monkeypatch.setattr(telegram, "_enviar", lambda *a: enviados.append(a))
    assert telegram.avisar("hola") is True  # vuelve enseguida; el envío va en un hilo


def test_cargar_env_lee_claves_sin_pisar_el_sistema(tmp_path, monkeypatch):
    import agrovivo
    env = tmp_path / ".env"
    env.write_text("# comentario\nPRUEBA_A=uno\nPRUEBA_B=\"dos\"\nPRUEBA_C=\nPRUEBA_D=sistema_no\n", encoding="utf-8")
    monkeypatch.setenv("PRUEBA_D", "sistema")
    for k in ("PRUEBA_A", "PRUEBA_B", "PRUEBA_C"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.delitem(__import__("sys").modules, "pytest")  # simula arrancar la web, no los tests
    agrovivo.cargar_env(env)
    import os
    assert os.environ["PRUEBA_A"] == "uno" and os.environ["PRUEBA_B"] == "dos"
    assert "PRUEBA_C" not in os.environ and os.environ["PRUEBA_D"] == "sistema"
