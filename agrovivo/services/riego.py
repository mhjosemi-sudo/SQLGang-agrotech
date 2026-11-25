"""Recomendación de riego (parte D): humedad del suelo, calor del cultivo y previsión de lluvia de Open-Meteo."""
import time

import requests

_cache: dict[tuple, tuple[float, float | None]] = {}  # (lat, lon) -> (cuándo, mm de lluvia en 24 h)


def lluvia_24h(lat: float, lon: float) -> float | None:
    """mm de lluvia previstos en las próximas 24 h (Open-Meteo, gratis y sin clave). None si no hay conexión."""
    clave = (round(lat, 2), round(lon, 2))
    if clave in _cache and time.time() - _cache[clave][0] < 3600:
        return _cache[clave][1]
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=4,
                         params={"latitude": lat, "longitude": lon, "hourly": "precipitation", "forecast_days": 2})
        mm = round(sum(r.json()["hourly"]["precipitation"][:24]), 1)
    except (requests.RequestException, KeyError, ValueError):
        mm = None
    _cache[clave] = (time.time(), mm)
    return mm


def lluvia_guardada(lat: float, lon: float) -> float | None:
    """La última previsión que ya tenemos (sin llamar a internet): sirve para decidir rápido al recibir una lectura."""
    hallada = _cache.get((round(lat, 2), round(lon, 2)))
    return hallada[1] if hallada else None


def recomendar(soil_moisture: float | None, temperature: float | None, lluvia_mm: float | None = None) -> dict:
    """Devuelve {"regar": bool, "minutos": int, "motivo": str} a partir de la última lectura."""
    if soil_moisture is None:
        return {"regar": False, "minutos": 0, "motivo": "Sin datos del suelo todavía"}
    if soil_moisture < 40 and lluvia_mm is not None and lluvia_mm >= 5:
        return {"regar": False, "minutos": 0, "motivo": f"Suelo seco ({soil_moisture:.0f}%) pero mañana llueve ~{lluvia_mm:.0f} mm: espera"}
    if soil_moisture < 30:
        calor = 10 if (temperature or 0) > 30 else 0
        return {"regar": True, "minutos": 20 + calor, "motivo": f"Suelo muy seco ({soil_moisture:.0f}%)"}
    if soil_moisture < 40:
        return {"regar": True, "minutos": 10, "motivo": f"Suelo algo seco ({soil_moisture:.0f}%)"}
    return {"regar": False, "minutos": 0, "motivo": f"Humedad correcta ({soil_moisture:.0f}%)"}
