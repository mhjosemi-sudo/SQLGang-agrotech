"""Token de sesión firmado (HMAC-SHA256) y control de roles (parte A). Solo biblioteca estándar."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from fastapi import Depends, Header, HTTPException

# En producción define AGROVIVO_SECRET; si no, se genera uno al arrancar (los tokens caducan al reiniciar)
SECRETO = (os.getenv("AGROVIVO_SECRET") or secrets.token_hex(32)).encode()
DURACION = 12 * 3600  # segundos


def _firma(cuerpo: bytes) -> str:
    return base64.urlsafe_b64encode(hmac.new(SECRETO, cuerpo, hashlib.sha256).digest()).decode()


def crear_token(username: str, role: str) -> str:
    datos = {"u": username, "r": role, "exp": int(time.time()) + DURACION}
    cuerpo = base64.urlsafe_b64encode(json.dumps(datos).encode())
    return f"{cuerpo.decode()}.{_firma(cuerpo)}"


def leer_token(token: str) -> dict | None:
    """Devuelve {"u","r","exp"} si el token es auténtico y no ha caducado; si no, None."""
    try:
        cuerpo, firma = token.split(".")
        if not hmac.compare_digest(firma, _firma(cuerpo.encode())):
            return None
        datos = json.loads(base64.urlsafe_b64decode(cuerpo))
        return datos if datos["exp"] > time.time() else None
    except (ValueError, KeyError):
        return None


def usuario_actual(authorization: str = Header("")) -> dict:
    datos = leer_token(authorization[7:]) if authorization.startswith("Bearer ") else None
    if not datos:
        raise HTTPException(401, "Falta iniciar sesión o el token ha caducado")
    return datos


def solo_agricultor(usuario: dict = Depends(usuario_actual)) -> dict:
    if usuario["r"] != "agricultor":
        raise HTTPException(403, "Tu rol solo permite consultar")
    return usuario
