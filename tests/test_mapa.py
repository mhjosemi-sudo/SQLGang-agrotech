from agrovivo.pages.mapa import _area_centro


def test_area_de_un_cuadrado_de_100_m():
    d = 100 / 111_320  # ~100 m en grados de latitud
    area, lat, lon = _area_centro([[36.0, -3.0], [36.0 + d, -3.0], [36.0 + d, -3.0 + d / 0.809], [36.0, -3.0 + d / 0.809]])
    assert 9_500 < area < 10_500
    assert 36.0 < lat < 36.001
