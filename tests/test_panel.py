"""Reglas del panel: estado de cada sensor, tendencia, «hace X» y barra."""
from agrovivo.state.datos import estado_sensor, hace_texto, porcentaje, tendencia


def test_estado_sensor():
    assert estado_sensor(None, 20, 60, None) == "sin_datos"
    assert estado_sensor(40, 20, 60, 30) == "sin_datos"  # última lectura muy vieja
    assert estado_sensor(15, 20, 60, 1) == "critica"
    assert estado_sensor(65, 20, 60, 1) == "critica"
    assert estado_sensor(22, 20, 60, 1) == "aviso"  # a menos del 10 % del umbral
    assert estado_sensor(40, 20, 60, 1) == "ok"
    assert estado_sensor(40, None, None, 1) == "ok"


def test_tendencia():
    assert tendencia([1, 2]) == "→"
    assert tendencia([10, 10, 10, 10, 12, 13, 14, 15]) == "↑"
    assert tendencia([20, 20, 19, 18, 16, 15, 14, 13]) == "↓"
    assert tendencia([20, 20.1, 20, 20.1, 20, 20.1, 20, 20.1]) == "→"


def test_hace_texto_y_porcentaje():
    assert hace_texto(None) == "sin lecturas"
    assert hace_texto(0.5) == "ahora mismo"
    assert hace_texto(7.9) == "hace 7 min"
    assert hace_texto(130) == "hace 2 h"
    assert porcentaje("soil_moisture", 18) == 18
    assert porcentaje("temperature", 100) == 100
    assert porcentaje("light", None) == 0
