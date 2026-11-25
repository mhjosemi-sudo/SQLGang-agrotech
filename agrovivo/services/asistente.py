"""Asistente en lenguaje natural sin IA externa: entiende parcela/cultivo y qué se pregunta, y contesta con los datos reales (parte D)."""
import unicodedata

AYUDA = "Prueba con: «¿cómo va el aguacate?», «¿tengo que regar los tomates?», «¿qué temperatura hace en Motril?» o «¿hay alertas?»."
SENSORES = {"temperatura": "temperature", "calor": "temperature", "humedad del aire": "air_humidity", "humedad aire": "air_humidity",
            "humedad del suelo": "soil_moisture", "suelo": "soil_moisture", "humedad": "soil_moisture", "luz": "light", "sol": "light"}


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _parcelas_citadas(q: str, parcelas: list[dict]) -> list[dict]:
    """Parcelas cuyo cultivo o nombre aparece en la pregunta (con tolerancia al plural: «tomates» ~ «tomate»)."""
    palabras = {w.rstrip("s") for w in q.replace("?", " ").replace(",", " ").split() if len(w) > 3}
    return [p for p in parcelas if any(
        w.rstrip("s") in palabras for w in _norm(f"{p['crop']} {p['name']}").split() if len(w) > 3)]


def _estado(p: dict) -> str:
    sensores = ", ".join(f"{x['nombre'].lower()} {x['valor']}" for x in p["sensores"] if x["valor"] != "—") or "sin lecturas todavía"
    return f"{p['name']} ({p['crop'] or 'sin cultivo'}): {sensores}. Riego: {p['riego'].lower()} ({p['motivo'].lower()})."


def responder(pregunta: str, parcelas: list[dict], alertas: list[dict]) -> str:
    q = _norm(pregunta)
    palabras = set(q.replace("?", " ").replace(",", " ").split())
    if not q.strip():
        return AYUDA
    if "alerta" in q or "problema" in q or "avis" in q:
        if not alertas:
            return "No hay alertas abiertas. Todo en orden."
        return f"Hay {len(alertas)} alertas abiertas. La más reciente: {alertas[0]['message']} ({alertas[0]['fecha']})."
    citadas = _parcelas_citadas(q, parcelas)
    if not citadas and palabras & {"todas", "todo", "general", "resumen", "van"}:
        citadas = parcelas
    if not citadas:
        return "No sé de qué parcela hablas. Las que tengo: " + ", ".join(p["name"] for p in parcelas) + ". " + AYUDA
    if palabras & {"regar", "riego", "regarlo", "regarlos", "agua"}:
        return " ".join(f"{p['name']}: {p['riego'].lower()}. {p['motivo']}." for p in citadas)
    for palabra, tipo in SENSORES.items():
        if palabra in q:
            partes = []
            for p in citadas:
                x = next((x for x in p["sensores"] if x["tipo"] == tipo), None)
                partes.append(f"{p['name']}: {x['nombre'].lower()} {x['valor']} ({x['hace']}, tendencia {x['tendencia']})" if x and x["valor"] != "—" else f"{p['name']}: sin lecturas de {palabra}")
            return ". ".join(partes) + "."
    return " ".join(_estado(p) for p in citadas)
