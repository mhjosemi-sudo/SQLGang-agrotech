"""Avisos por Telegram (parte D). Sin TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en .env no hace nada."""
import os

import requests


def avisar(texto: str) -> bool:
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat, "text": f"🌱 Agrovivo\n{texto}"}, timeout=5)
        return r.ok
    except requests.RequestException:
        return False  # un fallo de red nunca debe impedir guardar la lectura
