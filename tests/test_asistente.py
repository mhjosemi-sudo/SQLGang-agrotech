from agrovivo.services.asistente import responder


def S(tipo, nombre, valor, cifra="0"):
    return {"tipo": tipo, "nombre": nombre, "valor": valor, "cifra": cifra, "hace": "hace 1 min", "tendencia": "↑"}


def P(id, name, crop, riego, motivo, minutos, suelo, temp="21.0 °C"):
    return {"id": id, "name": name, "crop": crop, "riego": riego, "motivo": motivo, "minutos": minutos, "ultimo_riego": "Aún sin riegos",
            "sensores": [S("temperature", "Temperatura", temp, "21"), S("soil_moisture", "Humedad suelo", f"{suelo} %", str(suelo))]}


PARCELAS = [
    P(1, "Aguacates Norte", "Aguacate", "Regar 20 min", "Suelo muy seco (17%)", 20, 17.0, "28.0 °C"),
    P(2, "Tomates Invernadero", "Tomate", "No regar", "Humedad correcta (60%)", 0, 60.0, "—"),
]
ALERTA = {"parcela": "Aguacates Norte", "titulo": "El suelo está seco", "resumen": "Humedad del suelo: 17 %", "pasos": ["Riega ahora."],
          "tiene_manual": False, "critica": True, "hace": "hace 3 min"}


def test_como_va_el_aguacate():
    r, quedan = responder("¿Cómo va el aguacate?", PARCELAS, [])
    assert "Aguacates Norte" in r and "28.0 °C" in r and "Tomates" not in r and quedan == ["Aguacates Norte"]


def test_varias_preguntas_en_un_mensaje():
    r, _ = responder("¿Cómo va el aguacate? ¿Y tengo que regar los tomates?", PARCELAS, [])
    assert "Aguacates Norte" in r and "no regar" in r.lower() and r.count("\n") == 1


def test_seguimiento_recuerda_la_parcela():
    _, quedan = responder("cómo va el aguacate", PARCELAS, [])
    r, _ = responder("¿y la temperatura?", PARCELAS, [], recordadas=quedan)
    assert "Aguacates Norte" in r and "28.0 °C" in r


def test_sensor_sin_lecturas():
    assert "sin lecturas" in responder("temperatura de los tomates", PARCELAS, [])[0]


def test_lo_mas_urgente():
    r, _ = responder("¿Qué es lo más urgente?", PARCELAS, [ALERTA])
    assert "el suelo está seco" in r.lower() and "Aguacates Norte (20 min)" in r


def test_todo_tranquilo():
    assert "Todo tranquilo" in responder("lo más urgente", [PARCELAS[1]], [])[0]


def test_ranking_de_parcelas():
    r, _ = responder("¿qué parcela necesita agua?", PARCELAS, [])
    assert r.index("Aguacates") < r.index("Tomates") and "Necesitan riego: Aguacates Norte" in r


def test_orden_de_riego_solo_si_hace_falta():
    regadas = []
    r, _ = responder("riega el aguacate y los tomates", PARCELAS, [], regar=lambda i, m: regadas.append((i, m)))
    assert regadas == [(1, 20)] and "Hecho" in r and "No hace falta regar Tomates" in r


def test_alertas_con_solucion():
    r, _ = responder("¿qué hago con las alertas?", PARCELAS, [ALERTA])
    assert "Riega ahora" in r
    assert "No hay alertas" in responder("¿hay alertas?", PARCELAS, [])[0]


def test_agua_ahorrada():
    assert "12.000 L" in responder("¿cuánta agua he ahorrado?", PARCELAS, [], [{"litros": 8000}, {"litros": 4000}])[0]


def test_parcela_desconocida_y_vacia():
    assert "Las que tengo" in responder("¿cómo va el maíz?", PARCELAS, [])[0]
    assert "Puedo contestar" in responder("  ", PARCELAS, [])[0]


def test_agua_gastada():
    assert "600 L" in responder("¿cuánta agua he gastado?", PARCELAS, [], [{"gastados": 400}, {"gastados": 200}])[0]
