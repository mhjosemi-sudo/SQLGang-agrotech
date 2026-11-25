from agrovivo.services.ayuda_alertas import explicar


def test_suelo_seco_se_puede_regar_desde_la_web():
    e = explicar("soil_moisture", 14.0, 25.0, 80.0, "%")
    assert e["titulo"] == "El suelo está seco" and e["puede_regar"]
    assert "por encima de 25 %" in e["resumen"]


def test_humedad_alta_exige_trabajo_a_mano():
    e = explicar("air_humidity", 95.0, 30.0, 90.0, "%")
    assert e["tiene_manual"] and not e["puede_regar"]
    assert "plagas" in e["que_pasa"] and "por debajo de 90 %" in e["resumen"]


def test_helada_y_calor():
    assert explicar("temperature", 2.0, 5.0, 38.0, "°C")["titulo"] == "Riesgo de helada"
    assert explicar("temperature", 41.0, 5.0, 38.0, "°C")["titulo"] == "Hace demasiado calor"


def test_tipo_desconocido_no_falla():
    assert explicar("viento", 9.0, None, 5.0)["titulo"] == "Valor fuera de lo normal"
