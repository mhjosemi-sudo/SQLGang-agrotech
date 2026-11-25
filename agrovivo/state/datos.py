"""Consultas de lectura que usan los estados de la interfaz (compartido; lo mantiene A)."""
from datetime import datetime, timedelta, timezone
from typing import TypedDict

from sqlmodel import Session, col, select

from ..db import engine
from ..models import Alert, Irrigation, Parcel, Reading, Sensor
from ..services.riego import lluvia_24h, recomendar

ETIQUETAS = {"temperature": "Temperatura", "air_humidity": "Humedad aire", "soil_moisture": "Humedad suelo", "light": "Luz"}


# Escala de la barra de cada tipo de sensor (mínimo, máximo).
ESCALAS = {"temperature": (-5.0, 45.0), "air_humidity": (0.0, 100.0), "soil_moisture": (0.0, 100.0), "light": (0.0, 80000.0)}
SIN_DATOS_MIN = 10  # minutos sin lecturas para avisar «sin datos»


class SensorFila(TypedDict):
    id: int
    tipo: str
    nombre: str
    valor: str
    cifra: str
    unidad: str
    estado: str  # ok | aviso | critica | sin_datos
    hace: str
    pct: int
    resumen: str
    tendencia: str  # ↑ | ↓ | →


def estado_sensor(valor: float | None, minimo: float | None, maximo: float | None, minutos: float | None) -> str:
    """ok, aviso (a menos del 10 % del rango de un umbral), critica (fuera de umbral) o sin_datos."""
    if valor is None or minutos is None or minutos > SIN_DATOS_MIN:
        return "sin_datos"
    if (minimo is not None and valor < minimo) or (maximo is not None and valor > maximo):
        return "critica"
    if minimo is not None and maximo is not None:
        margen = (maximo - minimo) * 0.1
        if valor < minimo + margen or valor > maximo - margen:
            return "aviso"
    return "ok"


def tendencia(valores: list[float]) -> str:
    """Compara la media de la última cuarta parte con la anterior: ↑, ↓ o → si cambia menos de un 2 %."""
    if len(valores) < 4:
        return "→"
    n = max(1, len(valores) // 4)
    antes, ahora_ = sum(valores[-2 * n:-n]) / n, sum(valores[-n:]) / n
    base = max(abs(antes), 1.0)
    return "↑" if (ahora_ - antes) / base > 0.02 else "↓" if (antes - ahora_) / base > 0.02 else "→"


def hace_texto(minutos: float | None) -> str:
    if minutos is None:
        return "sin lecturas"
    if minutos < 1:
        return "ahora mismo"
    if minutos < 60:
        return f"hace {int(minutos)} min"
    if minutos < 60 * 24:
        return f"hace {int(minutos // 60)} h"
    return f"hace {int(minutos // 1440)} d"


def porcentaje(tipo: str, valor: float | None) -> int:
    lo, hi = ESCALAS.get(tipo, (0.0, 100.0))
    if valor is None:
        return 0
    return int(max(0.0, min(100.0, (valor - lo) / (hi - lo) * 100)))


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)  # SQLite devuelve fechas sin zona


class ParcelaFila(TypedDict):
    id: int
    name: str
    crop: str
    sensores: list[SensorFila]
    riego: str
    motivo: str
    minutos: int  # minutos de riego recomendados (0 = no hace falta)
    ultimo_riego: str


def resumen_parcelas() -> list[ParcelaFila]:
    """Una fila por parcela con la última lectura de cada sensor y su recomendación de riego."""
    out = []
    with Session(engine) as s:
        for p in s.exec(select(Parcel)):
            valores, sensores = {}, []
            for x in s.exec(select(Sensor).where(Sensor.parcel_id == p.id)):
                r = s.exec(select(Reading).where(Reading.sensor_id == x.id).order_by(col(Reading.timestamp).desc())).first()
                valores[x.type] = r.value if r else None
                minutos = (datetime.now(timezone.utc) - _utc(r.timestamp)).total_seconds() / 60 if r else None
                dia = [y.value for y in s.exec(
                    select(Reading).where(Reading.sensor_id == x.id, Reading.timestamp >= datetime.now(timezone.utc) - timedelta(hours=24))
                    .order_by(col(Reading.timestamp)))]
                d = 0 if x.type == "light" else 1  # los lux van sin decimales
                resumen = f"mín {min(dia):.{d}f} · máx {max(dia):.{d}f} · media {sum(dia) / len(dia):.{d}f}" if dia else "sin datos hoy"
                sensores.append({
                    "id": x.id, "tipo": x.type, "nombre": ETIQUETAS.get(x.type, x.type),
                    "valor": f"{r.value:.{d}f} {x.unit}" if r else "—", "cifra": f"{r.value:.{d}f}" if r else "—", "unidad": x.unit,
                    "estado": estado_sensor(r.value if r else None, x.min_value, x.max_value, minutos),
                    "hace": hace_texto(minutos), "pct": porcentaje(x.type, r.value if r else None),
                    "resumen": resumen, "tendencia": tendencia(dia),
                })
            rec = recomendar(valores.get("soil_moisture"), valores.get("temperature"), lluvia_24h(p.lat, p.lon))
            ult = s.exec(select(Irrigation).where(Irrigation.parcel_id == p.id).order_by(col(Irrigation.timestamp).desc())).first()
            ultimo = (f"Último riego {hace_texto((datetime.now(timezone.utc) - _utc(ult.timestamp)).total_seconds() / 60)}: {ult.minutes} min, "
                      f"{'automático' if ult.source == 'auto' else 'a mano'}") if ult else "Aún sin riegos"
            out.append({"id": p.id, "name": p.name, "crop": p.crop, "sensores": sensores,
                        "riego": ("Regar " + str(rec["minutos"]) + " min" if rec["regar"] else "No regar"), "motivo": rec["motivo"],
                        "minutos": rec["minutos"] if rec["regar"] else 0, "ultimo_riego": ultimo})
    return out


def alertas_abiertas() -> list[dict]:
    with Session(engine) as s:
        q = select(Alert).where(Alert.resolved == False).order_by(col(Alert.timestamp).desc()).limit(50)  # noqa: E712
        return [{"id": a.id, "fecha": a.timestamp.strftime("%d/%m %H:%M"), "message": a.message} for a in s.exec(q)]


def serie(sensor_id: int, limite: int = 200) -> list[dict]:
    """Últimas lecturas de un sensor en orden cronológico, listas para un gráfico."""
    with Session(engine) as s:
        q = select(Reading).where(Reading.sensor_id == sensor_id).order_by(col(Reading.timestamp).desc()).limit(limite)
        filas = list(s.exec(q))[::-1]
        return [{"hora": r.timestamp.strftime("%d/%m %H:%M"), "valor": round(r.value, 2)} for r in filas]
