"""Recomendación de riego (parte D). Reglas simples; D la mejora con previsión del tiempo (Open-Meteo)."""


def recomendar(soil_moisture: float | None, temperature: float | None) -> dict:
    """Devuelve {"regar": bool, "minutos": int, "motivo": str} a partir de la última lectura."""
    if soil_moisture is None:
        return {"regar": False, "minutos": 0, "motivo": "Sin datos del suelo todavía"}
    if soil_moisture < 30:
        calor = 10 if (temperature or 0) > 30 else 0
        return {"regar": True, "minutos": 20 + calor, "motivo": f"Suelo muy seco ({soil_moisture:.0f}%)"}
    if soil_moisture < 40:
        return {"regar": True, "minutos": 10, "motivo": f"Suelo algo seco ({soil_moisture:.0f}%)"}
    return {"regar": False, "minutos": 0, "motivo": f"Humedad correcta ({soil_moisture:.0f}%)"}
