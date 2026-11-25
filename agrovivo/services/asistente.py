"""Asistente sin IA externa: entiende varias preguntas en un mensaje, recuerda de qué parcela hablabas y puede ordenar un riego (parte D)."""
import re
import unicodedata

AYUDA = ("Puedo contestar varias cosas a la vez. Prueba: «¿qué es lo más urgente?», «¿qué parcela necesita agua?», «cómo va el aguacate y los tomates», "
         "«¿y la temperatura?», «¿qué hago con las alertas?», «¿cuánta agua he ahorrado?» o dame una orden: «riega los tomates».")
SENSORES = {"temperatura": "temperature", "calor": "temperature", "humedad del aire": "air_humidity", "humedad aire": "air_humidity", "aire": "air_humidity",
            "humedad del suelo": "soil_moisture", "suelo": "soil_moisture", "humedad": "soil_moisture", "luz": "light", "sol": "light"}
ORDEN_RIEGO = {"riega", "riegame", "riegalo", "riegalos", "riegala", "riegalas", "activa"}
PREGUNTA_RIEGO = {"regar", "riego", "regarlo", "regarlos", "agua"}
AHORA_PALABRAS = {"urgente", "urgentes", "prioridad", "importante", "primero", "hoy", "ahora"}
CORTES = r"[?¿.;!]+|\b y (?=cuanto|cual|que|como|hay|tengo|riega|dime|donde)"


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _palabras(q: str) -> set[str]:
    return set(re.findall(r"[a-zñ0-9]+", q))


def _parcelas_citadas(q: str, parcelas: list[dict]) -> list[dict]:
    """Parcelas cuyo cultivo o nombre aparece en el texto (tolera el plural: «tomates» ~ «tomate»)."""
    palabras = {w.rstrip("s") for w in _palabras(q) if len(w) > 3}
    return [p for p in parcelas if any(w.rstrip("s") in palabras for w in _norm(f"{p['crop']} {p['name']}").split() if len(w) > 3)]


def _sensor(p: dict, tipo: str) -> dict | None:
    return next((x for x in p["sensores"] if x["tipo"] == tipo and x["valor"] != "—"), None)


def _suelo(p: dict) -> float:
    x = _sensor(p, "soil_moisture")
    return float(x["cifra"]) if x else 999.0  # sin dato: al final de la lista


def _estado(p: dict) -> str:
    datos = ", ".join(f"{x['nombre'].lower()} {x['valor']}" for x in p["sensores"] if x["valor"] != "—" and x["tipo"] != "light") or "sin lecturas todavía"
    return f"{p['name']} ({p['crop'] or 'sin cultivo'}): {datos}. Riego: {p['riego'].lower()} ({p['motivo'].lower()})."


def _urgente(parcelas: list[dict], alertas: list[dict]) -> str:
    lineas = []
    criticas = [a for a in alertas if a["critica"]]
    if criticas:
        lineas.append("Urgente: " + "; ".join(f"{a['titulo'].lower()} en {a['parcela']}" for a in criticas[:3]) + ".")
    secas = [p for p in parcelas if p["minutos"] > 0]
    if secas:
        lineas.append("Necesitan riego: " + ", ".join(f"{p['name']} ({p['minutos']} min)" for p in secas) + ". Dime «riega» y la parcela, o usa el botón del Panel.")
    manuales = [a for a in alertas if a["tiene_manual"]]
    if manuales:
        lineas.append(f"Hay {len(manuales)} aviso(s) que piden ir al campo, por ejemplo: {manuales[0]['titulo'].lower()} en {manuales[0]['parcela']}.")
    return " ".join(lineas) or "Todo tranquilo: no hay alertas ni parcelas que necesiten riego ahora."


def _alertas(citadas: list[dict], alertas: list[dict]) -> str:
    if citadas:
        nombres = {p["name"] for p in citadas}
        alertas = [a for a in alertas if a["parcela"] in nombres]
    if not alertas:
        return "No hay alertas abiertas. Todo en orden."
    a = alertas[0]
    extra = f" (y {len(alertas) - 1} más)" if len(alertas) > 1 else ""
    paso = a["pasos"][0] if a["pasos"] else ""
    return f"{len(alertas)} alerta(s) abierta(s){extra}. La principal: {a['titulo']} en {a['parcela']} ({a['resumen']}). Qué hacer: {paso}" + (" (a mano)" if a["tiene_manual"] else "")


def _responder_una(q: str, parcelas: list[dict], alertas: list[dict], analisis: list[dict], recordadas: list[dict], regar) -> tuple[str, list[dict]]:
    """Responde un trozo de la pregunta. Devuelve (texto, parcelas de las que se habló)."""
    w = _palabras(q)
    if not w:
        return "", recordadas
    if w & {"hola", "buenas", "ayuda", "ayudame"} or "que puedes" in q or "que sabes" in q:
        return AYUDA, recordadas
    citadas = _parcelas_citadas(q, parcelas)
    pidio_todas = bool(w & {"todas", "todo", "todos", "general", "resumen", "van"})
    if w & AHORA_PALABRAS and not citadas and not ORDEN_RIEGO & w:
        return _urgente(parcelas, alertas), recordadas
    if (w & {"peor", "mejor", "seca", "secas", "seco"} or "necesita" in w or "que parcela" in q) and not citadas:
        orden = sorted(parcelas, key=_suelo)
        if not orden:
            return "No tengo parcelas todavía.", recordadas
        if "mejor" in w:
            orden = orden[::-1]
        top = [f"{p['name']} (suelo {_sensor(p, 'soil_moisture')['valor'] if _sensor(p, 'soil_moisture') else 'sin dato'})" for p in orden[:3]]
        necesitan = [p["name"] for p in parcelas if p["minutos"] > 0]
        return "De más seca a más húmeda: " + ", ".join(top) + "." + (f" Necesitan riego: {', '.join(necesitan)}." if necesitan else " Ninguna necesita riego ahora."), orden[:1]
    if "alerta" in q or "problema" in q or "avis" in q or "que hago" in q or "pasa" in w:
        return _alertas(citadas, alertas), citadas or recordadas
    if "gastad" in q or "consum" in q or "gasto" in w:
        total = sum(a.get("gastados", 0) for a in analisis)
        return f"Esta semana el riego ha gastado unos {total:,} L (estimado a caudal fijo por m²).".replace(",", "."), recordadas
    if "ahorr" in q:
        total = sum(a["litros"] for a in analisis)
        return f"Estimo unos {total:,} L de agua ahorrados esta semana frente a un riego fijo diario (más detalle en Riego inteligente).".replace(",", "."), recordadas
    if not citadas and not pidio_todas and recordadas and (w & set(SENSORES) or w & PREGUNTA_RIEGO or w & ORDEN_RIEGO or w & {"tendencia", "sube", "baja", "ultimo"}):
        citadas = recordadas  # seguimiento: «¿y la temperatura?» habla de la parcela anterior
    if not citadas and pidio_todas:
        citadas = parcelas
    if w & ORDEN_RIEGO:
        if not citadas:
            return "¿Qué parcela quieres regar? Por ejemplo: «riega los tomates».", recordadas
        hechas, no = [], []
        for p in citadas:
            if p["minutos"] > 0:
                regar(p["id"], p["minutos"])
                hechas.append(f"{p['name']} ({p['minutos']} min)")
            else:
                no.append(p["name"])
        partes = [f"Hecho, riego en marcha: {', '.join(hechas)}." if hechas else "", f"No hace falta regar {', '.join(no)}: el suelo está bien." if no else ""]
        return " ".join(x for x in partes if x), citadas
    if not citadas:
        return "No sé de qué parcela hablas. Las que tengo: " + ", ".join(p["name"] for p in parcelas) + ". Prueba con «ayuda».", recordadas
    if "ultimo" in w:
        return " ".join(f"{p['name']}: {p['ultimo_riego'].lower()}." for p in citadas), citadas
    if w & PREGUNTA_RIEGO:
        return " ".join(f"{p['name']}: {p['riego'].lower()}. {p['motivo']}." for p in citadas), citadas
    if w & {"tendencia", "sube", "baja", "evolucion"}:
        return " ".join(f"{p['name']}: " + ", ".join(f"{x['nombre'].lower()} {x['tendencia']}" for x in p["sensores"] if x["valor"] != "—") + "." for p in citadas), citadas
    for palabra, tipo in sorted(SENSORES.items(), key=lambda kv: -len(kv[0])):
        if palabra in q:
            partes = []
            for p in citadas:
                x = _sensor(p, tipo)
                partes.append(f"{p['name']}: {x['nombre'].lower()} {x['valor']} ({x['hace']}, tendencia {x['tendencia']})" if x else f"{p['name']}: sin lecturas de {palabra}")
            return ". ".join(partes) + ".", citadas
    return " ".join(_estado(p) for p in citadas), citadas


def responder(pregunta: str, parcelas: list[dict], alertas: list[dict], analisis: list[dict] | None = None,
              recordadas: list[str] | None = None, regar=lambda parcela_id, minutos: None) -> tuple[str, list[str]]:
    """Contesta uno o varios trozos de la pregunta. Devuelve (texto, nombres de parcelas de las que se habló, para el seguimiento)."""
    q = _norm(pregunta)
    if not q.strip():
        return AYUDA, recordadas or []
    actuales = [p for p in parcelas if p["name"] in (recordadas or [])]
    respuestas = []
    for trozo in filter(str.strip, re.split(CORTES, q)):
        texto, actuales = _responder_una(trozo, parcelas, alertas, analisis or [], actuales, regar)
        if texto:
            respuestas.append(texto)
    return "\n".join(respuestas) or AYUDA, [p["name"] for p in actuales]
