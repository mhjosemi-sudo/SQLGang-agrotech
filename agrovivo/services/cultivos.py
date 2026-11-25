"""Umbrales de alerta recomendados por cultivo (parte D). Valores orientativos; se pueden cambiar en Parcelas."""
import unicodedata

# cultivo -> tipo de sensor -> (mínimo, máximo)
UMBRALES = {
    "aguacate": {"temperature": (8, 36), "air_humidity": (40, 85), "soil_moisture": (30, 70)},
    "chirimoya": {"temperature": (10, 35), "air_humidity": (45, 85), "soil_moisture": (35, 75)},
    "tomate": {"temperature": (10, 32), "air_humidity": (50, 85), "soil_moisture": (40, 80)},
}


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().strip()) if unicodedata.category(c) != "Mn")


def umbral(cultivo: str, tipo: str, por_defecto: tuple[float | None, float | None]) -> tuple[float | None, float | None]:
    """Mínimo y máximo del cultivo para ese sensor; si no lo conocemos, los de por defecto (acepta plurales: «tomates»)."""
    c = _norm(cultivo)
    datos = UMBRALES.get(c) or UMBRALES.get(c.rstrip("s")) or {}
    return datos.get(tipo, por_defecto)
