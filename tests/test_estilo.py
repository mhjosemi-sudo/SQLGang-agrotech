"""Las piezas de la guía de estilo se generan sin errores y cada estado lleva icono y texto."""
from agrovivo.components import estilo


def test_piezas_se_generan():
    for pieza in (estilo.marca(), estilo.titulo_seccion("Parcelas", "parcelas"), estilo.numero(23.4, "ºC"),
                  estilo.estado("aviso"), estilo.tarjeta(estilo.etiqueta_sql("x")), estilo.estilo_global()):
        assert pieza.render()


def test_estados_con_icono_y_texto():
    assert set(estilo.NIVELES) == {"ok", "aviso", "critica"}
    for color, icono, texto in estilo.NIVELES.values():
        assert color and icono and texto


def test_sin_colores_repetidos_entre_sensores():
    assert len(set(estilo.COLORES_SENSOR.values())) == len(estilo.COLORES_SENSOR)
