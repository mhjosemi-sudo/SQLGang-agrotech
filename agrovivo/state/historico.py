"""Datos del histórico: lecturas de una parcela en un rango de fechas, agrupadas en tramos para el gráfico."""
from datetime import date, datetime, time, timedelta, timezone
from typing import TypedDict

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Irrigation, Reading, Sensor
from .datos import ETIQUETAS, _utc

TIPOS = ["temperature", "air_humidity", "soil_moisture", "light"]
RANGOS = {"24 h": 1, "7 días": 7, "30 días": 30}  # cualquier otro valor = fechas elegidas a mano
MAX_PUNTOS = 200  # puntos por línea: más no se ven y el gráfico va lento en el móvil
PASOS = (5, 15, 30, 60, 180, 360, 720, 1440)  # tramos posibles, en minutos


class ResumenTipo(TypedDict):
    tipo: str
    nombre: str
    minimo: str
    maximo: str
    media: str
    lecturas: int


def intervalo(rango: str, desde_txt: str, hasta_txt: str, ahora: datetime) -> tuple[datetime, datetime] | str:
    """Inicio y fin (UTC) del rango elegido, o un texto de error si las fechas personalizadas no valen."""
    if rango in RANGOS:
        return ahora - timedelta(days=RANGOS[rango]), ahora
    try:
        d, h = date.fromisoformat(desde_txt), date.fromisoformat(hasta_txt)
    except ValueError:
        return "Elige las dos fechas."
    if d > h:
        return "La fecha «desde» va después de «hasta»."
    zona = ahora.astimezone().tzinfo  # los días se cuentan en la hora local, no en UTC
    inicio = datetime.combine(d, time.min, zona).astimezone(timezone.utc)
    fin = datetime.combine(h + timedelta(days=1), time.min, zona).astimezone(timezone.utc)
    return inicio, min(fin, ahora)


def paso_minutos(desde: datetime, hasta: datetime) -> int:
    """El tramo más pequeño que deja el gráfico en MAX_PUNTOS puntos o menos."""
    total = (hasta - desde).total_seconds() / 60
    return next((p for p in PASOS if total / p <= MAX_PUNTOS), PASOS[-1])


def agrupar(lecturas: list[tuple[datetime, str, float]], desde: datetime, paso: int) -> list[dict]:
    """Media de cada tipo de sensor por tramo de `paso` minutos: [{"t": inicio, "temperature": 21.3, ...}]."""
    tramos: dict[int, dict[str, list[float]]] = {}
    for t, tipo, v in lecturas:
        i = int((_utc(t) - _utc(desde)).total_seconds() // (paso * 60))
        tramos.setdefault(i, {}).setdefault(tipo, []).append(v)
    return [{"t": _utc(desde) + timedelta(minutes=i * paso), **{k: round(sum(v) / len(v), 1) for k, v in d.items()}}
            for i, d in sorted(tramos.items())]


def resumir(lecturas: list[tuple[datetime, str, float]]) -> list[ResumenTipo]:
    """Mínimo, máximo y media de cada tipo en el rango (con las lecturas reales, no con las medias del gráfico)."""
    out: list[ResumenTipo] = []
    for tipo in TIPOS:
        v = [x for _, k, x in lecturas if k == tipo]
        if v:
            d = 0 if tipo == "light" else 1  # los lux van sin decimales
            out.append({"tipo": tipo, "nombre": ETIQUETAS[tipo], "minimo": f"{min(v):.{d}f}", "maximo": f"{max(v):.{d}f}",
                        "media": f"{sum(v) / len(v):.{d}f}", "lecturas": len(v)})
    return out


def a_csv(puntos: list[dict], tipos: list[str]) -> str:
    """CSV para Excel en español: separador «;» y coma decimal."""
    filas = [";".join(["Fecha"] + [ETIQUETAS[t] for t in tipos])]
    for p in puntos:
        filas.append(";".join([p["hora"]] + [str(p.get(t, "")).replace(".", ",") for t in tipos]))
    return "\n".join(filas) + "\n"


def lecturas_parcela(parcela_id: int, desde: datetime, hasta: datetime) -> list[tuple[datetime, str, float]]:
    with Session(engine) as s:
        q = (select(Reading.timestamp, Sensor.type, Reading.value).join(Sensor, Sensor.id == Reading.sensor_id)
             .where(Sensor.parcel_id == parcela_id, Reading.timestamp >= desde, Reading.timestamp <= hasta)
             .order_by(col(Reading.timestamp)))
        return [(t, k, v) for t, k, v in s.exec(q)]


def historico_parcela(parcela_id: int, desde: datetime, hasta: datetime) -> tuple[list[dict], list[ResumenTipo]]:
    """Puntos del gráfico (con la hora ya en texto local) y resumen por tipo."""
    lecturas = lecturas_parcela(parcela_id, desde, hasta)
    paso = paso_minutos(desde, hasta)
    formato = "%d/%m" if paso >= 1440 else "%d/%m %H:%M"
    puntos = [{**{k: v for k, v in p.items() if k != "t"}, "hora": p["t"].astimezone().strftime(formato)}
              for p in agrupar(lecturas, desde, paso)]
    return puntos, resumir(lecturas)


def etiquetas_riegos(parcela_id: int, desde: datetime, hasta: datetime) -> list[str]:
    """Etiqueta del eje X (la del tramo del gráfico) de cada riego del rango, para marcarlo con una línea vertical."""
    paso = paso_minutos(desde, hasta)
    formato = "%d/%m" if paso >= 1440 else "%d/%m %H:%M"
    with Session(engine) as s:
        q = select(Irrigation.timestamp).where(Irrigation.parcel_id == parcela_id, Irrigation.timestamp >= desde, Irrigation.timestamp <= hasta)
        tramos = {int((_utc(t) - _utc(desde)).total_seconds() // (paso * 60)) for t in s.exec(q)}
    return [(_utc(desde) + timedelta(minutes=i * paso)).astimezone().strftime(formato) for i in sorted(tramos)]
