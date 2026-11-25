from agrovivo.services.cultivos import umbral


def test_umbral_del_cultivo():
    assert umbral("Tomate", "soil_moisture", (25, 80)) == (40, 80)
    assert umbral("Tomates", "temperature", (5, 38)) == (10, 32)  # plural


def test_cultivo_desconocido_usa_lo_de_por_defecto():
    assert umbral("Maíz", "soil_moisture", (25, 80)) == (25, 80)
    assert umbral("", "light", (None, None)) == (None, None)
