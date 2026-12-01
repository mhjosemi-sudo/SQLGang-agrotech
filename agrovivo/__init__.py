"""Agrovivo. Al importar el paquete se lee `.env` (Telegram, clave de sesión, BBDD) sin depender de librerías extra."""
import os
import sys
from pathlib import Path


def cargar_env(ruta: Path = Path(__file__).resolve().parent.parent / ".env") -> None:
    """Pasa las líneas CLAVE=valor de .env al entorno. No pisa lo que ya venga del sistema; los tests no lo leen."""
    if "pytest" in sys.modules or not ruta.exists():  # en los tests no se envían mensajes reales a Telegram
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        clave, igual, valor = linea.strip().partition("=")
        if igual and clave and not clave.startswith("#") and valor.strip():
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


cargar_env()
