import os

os.environ.setdefault("AGROVIVO_DB", "sqlite:///test_agrovivo.db")

from agrovivo.db import init_db  # noqa: E402
from agrovivo.state.sesion import autenticar, puede_editar  # noqa: E402

init_db()


def test_autenticar_correcto():
    assert autenticar("agricultor", "agro1234") == {"username": "agricultor", "role": "agricultor"}
    assert autenticar("  tecnico ", "tec1234")["role"] == "tecnico"  # ignora espacios en el usuario


def test_autenticar_falla():
    assert autenticar("tecnico", "mala") is None
    assert autenticar("nadie", "agro1234") is None
    assert autenticar("", "") is None
    assert autenticar("agricultor", "") is None


def test_solo_agricultor_edita():
    assert puede_editar("agricultor") is True
    assert puede_editar("tecnico") is False
    assert puede_editar("") is False


def test_tecnico_no_puede_ordenar_riego_por_el_asistente():
    """En modo consulta el asistente recibe una función de riego que se niega, y no se riega nada."""
    import pytest
    from agrovivo.pages.asistente import _sin_riego
    from agrovivo.services.asistente import responder
    from tests.test_asistente import PARCELAS  # el aguacate está muy seco: el asistente querría regarlo
    with pytest.raises(PermissionError):
        responder("riega el aguacate", PARCELAS, [], regar=_sin_riego)
