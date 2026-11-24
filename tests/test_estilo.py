"""Las piezas de la guía de estilo se generan sin errores y cada estado lleva icono y texto."""
from agrovivo.components import estilo


def test_piezas_se_generan():
    for pieza in (estilo.marca(), estilo.titulo_seccion("Parcelas", "parcelas"), estilo.numero(23.4, "ºC"),
                  estilo.consulta("temperatura"), estilo.barra(58), estilo.estado("aviso"),
                  estilo.alerta("critica", "Humedad baja"), estilo.tarjeta(estilo.etiqueta_sql("x"), oscura=True),
                  estilo.estilo_global()):
        assert pieza.render()


def test_estados_con_icono_y_texto():
    assert set(estilo.NIVELES) == {"ok", "aviso", "critica"}
    for color, icono, texto, fondo in estilo.NIVELES.values():
        assert color and icono and texto and fondo


def test_sin_colores_repetidos_entre_sensores():
    assert len(set(estilo.COLORES_SENSOR.values())) == len(estilo.COLORES_SENSOR)


def test_sin_letra_gotica():
    # La gótica se leía «GDL» en vez de «SQL»: la marca va en letra de código.
    assert "Unifraktur" not in estilo.CSS and not hasattr(estilo, "LETRA_GOTICA")
