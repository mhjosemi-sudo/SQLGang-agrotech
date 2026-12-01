"""Explica cada alerta en lenguaje sencillo: qué pasa, qué hacer y si se puede solucionar desde la web (regar) o hay que ir al campo."""

NOMBRES = {"temperature": "Temperatura", "air_humidity": "Humedad del aire", "soil_moisture": "Humedad del suelo", "light": "Luz"}

# (tipo, lado) -> (título, qué pasa, [(paso, hay que hacerlo a mano)], acción directa desde la web)
CATALOGO = {
    ("soil_moisture", "bajo"): ("El suelo está seco", "La tierra tiene poca agua y las plantas no pueden beber: se marchitan.",
                                [("Riega ahora con el botón «Regar ahora».", False),
                                 ("Si después de regar sigue seco, revisa a mano que el goteo no esté atascado o roto.", True)], "regar"),
    ("soil_moisture", "alto"): ("El suelo está encharcado", "Hay demasiada agua: las raíces se ahogan y se pueden pudrir.",
                                [("No riegues más hasta que baje la humedad.", False),
                                 ("Revisa a mano que el drenaje no esté tapado y que no haya fugas en el goteo.", True)], ""),
    ("air_humidity", "alto"): ("El aire está demasiado húmedo", "Con tanta humedad aparecen hongos y plagas (mildiu, botritis, pulgón).",
                               [("Ventila: abre ventanas o laterales del invernadero.", True),
                                ("Mira las hojas. Si ves manchas, polvo blanco o bichos, quita a mano las hojas o plantas afectadas y avisa al técnico.", True),
                                ("Evita regar por encima de las hojas.", True)], ""),
    ("air_humidity", "bajo"): ("El aire está muy seco", "Las plantas pierden agua por las hojas más rápido de lo que la absorben.",
                               [("Riega con algo más de frecuencia hoy.", False),
                                ("Si hay invernadero, humedece los pasillos o pon sombreo.", True)], ""),
    ("temperature", "alto"): ("Hace demasiado calor", "Con calor extremo la planta se estresa y el fruto se puede quemar.",
                              [("Pon malla de sombreo o ventila.", True), ("Riega a primera hora o al atardecer, no a mediodía.", False)], ""),
    ("temperature", "bajo"): ("Riesgo de helada", "El frío puede dañar flores y hojas, sobre todo en aguacate y chirimoya.",
                              [("Cubre las plantas con manta térmica o plástico antes de la noche.", True),
                               ("No riegues de noche si hay helada.", False)], ""),
    ("light", "bajo"): ("Llega poca luz", "Con poca luz las plantas crecen despacio.",
                        [("Comprueba que nada tape el sensor ni las plantas, y límpialo.", True)], ""),
    ("light", "alto"): ("Hay exceso de luz", "El sol directo puede quemar hojas y plantas jóvenes.",
                        [("Si son plantas jóvenes, pon malla de sombreo.", True)], ""),
}


def explicar(tipo: str, valor: float, minimo: float | None, maximo: float | None, unidad: str = "") -> dict:
    """Todo lo que la persona necesita ver de una alerta."""
    cerca_min = minimo is not None and maximo is not None and valor - minimo < maximo - valor  # aviso previo dentro del umbral
    lado = "bajo" if minimo is not None and (valor < minimo or cerca_min) else "alto"
    titulo, que_pasa, pasos, accion = CATALOGO.get((tipo, lado), ("Valor fuera de lo normal", "El sensor midió algo fuera de lo previsto.",
                                                                  [("Revisa el sensor y la parcela.", True)], ""))
    limite = minimo if lado == "bajo" else maximo
    nombre = NOMBRES.get(tipo, tipo)
    if limite is not None and minimo is not None and maximo is not None and minimo <= valor <= maximo:
        titulo = f"Cuidado: {titulo[0].lower()}{titulo[1:]} pronto"
        que_pasa = f"Todavía está dentro del límite, pero muy cerca. {que_pasa}"
    debe = f"debería estar {'por encima' if lado == 'bajo' else 'por debajo'} de {limite:g} {unidad}".strip() if limite is not None else ""
    return {
        "titulo": titulo,
        "resumen": f"{nombre}: {valor:g} {unidad}" + (f" ({debe})" if debe else ""),
        "que_pasa": que_pasa,
        "pasos": [p for p, _ in pasos],
        "manual": [m for _, m in pasos],
        "tiene_manual": any(m for _, m in pasos),
        "puede_regar": accion == "regar",
    }
