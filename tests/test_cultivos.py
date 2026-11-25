from agrovivo.services.cultivos import umbral


def test_umbral_del_cultivo():
    assert umbral("Tomate", "soil_moisture", (25, 80)) == (40, 80)
    assert umbral("Tomates", "temperature", (5, 38)) == (10, 32)  # plural


def test_cultivo_desconocido_usa_lo_de_por_defecto():
    assert umbral("Maíz", "soil_moisture", (25, 80)) == (25, 80)
    assert umbral("", "light", (None, None)) == (None, None)


def test_sensores_nuevos_con_umbrales_del_cultivo():
    from agrovivo.db import sensores_nuevos
    xs = {x.type: x for x in sensores_nuevos(1, "Tomates")}
    assert set(xs) == {"temperature", "air_humidity", "soil_moisture", "light"}
    assert (xs["soil_moisture"].min_value, xs["soil_moisture"].max_value) == (40, 80)
    assert len({x.api_key for x in xs.values()}) == 4  # una clave distinta por sensor
