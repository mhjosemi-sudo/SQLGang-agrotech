from agrovivo.services.asistente import responder

S = lambda tipo, nombre, valor: {"tipo": tipo, "nombre": nombre, "valor": valor, "hace": "hace 1 min", "tendencia": "↑"}
PARCELAS = [
    {"name": "Aguacates Norte", "crop": "Aguacate", "riego": "Regar 20 min", "motivo": "Suelo muy seco (17%)",
     "sensores": [S("temperature", "Temperatura", "28.0 °C"), S("soil_moisture", "Humedad suelo", "17.0 %")]},
    {"name": "Tomates Invernadero", "crop": "Tomate", "riego": "No regar", "motivo": "Humedad correcta (60%)", "sensores": [S("temperature", "Temperatura", "—")]},
]


def test_como_va_el_aguacate():
    r = responder("¿Cómo va el aguacate?", PARCELAS, [])
    assert "Aguacates Norte" in r and "28.0 °C" in r and "Tomates" not in r


def test_regar_con_plural():
    assert "no regar" in responder("¿Tengo que regar los tomates?", PARCELAS, []).lower()


def test_sensor_concreto_y_sin_lecturas():
    assert "28.0 °C" in responder("temperatura del aguacate", PARCELAS, [])
    assert "sin lecturas" in responder("temperatura de los tomates", PARCELAS, [])


def test_alertas():
    assert "No hay alertas" in responder("¿hay alertas?", PARCELAS, [])
    assert "1 alertas" in responder("alertas", PARCELAS, [{"message": "suelo bajo", "fecha": "24/11"}])


def test_parcela_desconocida_y_vacia():
    assert "Las que tengo" in responder("¿cómo va el maíz?", PARCELAS, [])
    assert "Prueba con" in responder("  ", PARCELAS, [])
