from datetime import datetime, timedelta, timezone

from agrovivo.state.historico import a_csv, agrupar, intervalo, paso_minutos, resumir

AHORA = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)


def test_intervalo_rangos_fijos():
    assert intervalo("24 h", "", "", AHORA) == (AHORA - timedelta(days=1), AHORA)
    assert intervalo("7 días", "", "", AHORA)[0] == AHORA - timedelta(days=7)


def test_intervalo_personalizado_y_errores():
    desde, hasta = intervalo("Personalizado", "2026-11-20", "2026-11-21", AHORA)
    assert desde < hasta and hasta - desde == timedelta(days=2)
    assert intervalo("Personalizado", "2026-11-22", "2026-11-20", AHORA) == "La fecha «desde» va después de «hasta»."
    assert intervalo("Personalizado", "", "2026-11-20", AHORA) == "Elige las dos fechas."
    assert intervalo("Personalizado", "2026-11-24", "2026-11-30", AHORA)[1] == AHORA  # no pasa de ahora


def test_paso_minutos_limita_los_puntos():
    assert paso_minutos(AHORA - timedelta(hours=1), AHORA) == 5
    assert paso_minutos(AHORA - timedelta(days=1), AHORA) == 15
    assert paso_minutos(AHORA - timedelta(days=7), AHORA) == 60
    assert paso_minutos(AHORA - timedelta(days=365), AHORA) == 1440


def test_agrupar_hace_la_media_por_tramo_y_tipo():
    d = AHORA
    lecturas = [(d, "temperature", 10.0), (d + timedelta(minutes=5), "temperature", 20.0),
                (d + timedelta(minutes=5), "light", 100.0), (d.replace(tzinfo=None) + timedelta(minutes=20), "temperature", 30.0)]
    puntos = agrupar(lecturas, d, 15)
    assert puntos == [{"t": d, "temperature": 15.0, "light": 100.0}, {"t": d + timedelta(minutes=15), "temperature": 30.0}]


def test_resumir_y_csv():
    lecturas = [(AHORA, "temperature", 10.0), (AHORA, "temperature", 20.0), (AHORA, "light", 1234.6)]
    r = resumir(lecturas)
    assert [x["tipo"] for x in r] == ["temperature", "light"]
    assert (r[0]["minimo"], r[0]["maximo"], r[0]["media"], r[0]["lecturas"]) == ("10.0", "20.0", "15.0", 2)
    assert r[1]["media"] == "1235"
    csv = a_csv([{"hora": "24/11 12:00", "temperature": 15.5}], ["temperature", "light"])
    assert csv == "Fecha;Temperatura;Luz\n24/11 12:00;15,5;\n"
