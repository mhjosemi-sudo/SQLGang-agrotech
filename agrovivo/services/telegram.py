"""Avisos por Telegram (parte D). Sin TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en .env no hace nada."""
import os
import threading

import requests


def _enviar(token: str, chat: str, texto: str) -> bool:
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat, "text": f"🌱 Agrovivo\n{texto}"}, timeout=5)
        return r.ok
    except requests.RequestException:
        return False  # un fallo de red nunca debe impedir guardar la lectura


def avisar(texto: str) -> bool:
    """Lanza el aviso en segundo plano (no frena la recepción de lecturas). True si está configurado y se lanzó."""
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False
    threading.Thread(target=_enviar, args=(token, chat, texto), daemon=True).start()
    return True
