from agrovivo.services.analisis import agua_ahorrada, anomalias


def test_detecta_pico():
    serie = [20, 21, 20, 22, 21, 20, 21, 22, 20, 90]
    assert anomalias(serie) == [9]


def test_serie_normal_sin_anomalias():
    assert anomalias([20, 21, 22, 21, 20, 22, 21, 20, 21]) == []


def test_pocas_lecturas_no_juzga():
    assert anomalias([1, 100, 1]) == []


def test_serie_plana_con_salto():
    assert anomalias([5.0] * 9 + [9.0]) == [9]


def test_agua_ahorrada_solo_dias_humedos():
    assert agua_ahorrada([55, 30, 41, 10], area_m2=1000) == 2 * 1000 * 4
    assert agua_ahorrada([], 1000) == 0
