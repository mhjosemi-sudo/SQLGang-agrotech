# Avisos por Telegram

Cada alerta nueva (aviso o crítica) se manda a un canal de Telegram con el nombre de la parcela delante.
Sin configurar no pasa nada: la web funciona igual.

## Crear el bot y el canal (una vez, 5 minutos)
1. En Telegram abre **@BotFather** → `/newbot` → nombre `Agrovivo SQLGang` y usuario acabado en `bot`
   (p. ej. `agrovivo_sqlgang_bot`). Te da el **token** (`123456:ABC...`). Es una contraseña: no lo pegues en GitHub ni en grupos.
2. Crea un **canal** nuevo (p. ej. «Alertas Agrovivo»), privado.
3. Canal → Administradores → Añadir administrador → busca el bot → permiso **Publicar mensajes**.
4. Escribe cualquier mensaje en el canal y abre en el navegador
   `https://api.telegram.org/bot<TOKEN>/getUpdates`. Busca `"chat":{"id":-100...`: ese número es el **chat id**.
   (Si el canal es público vale también `@nombre_del_canal`.)
5. Invita al canal al resto del equipo y a quien vea la demo.

## Ponerlo en la app
Copia `.env.example` a `.env` (está en `.gitignore`, no se sube) y rellena:
```
TELEGRAM_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=-100...
```
Reinicia `python -m reflex run`. Para probar: `python scripts/simulador.py --evento sequia` → llegan avisos al canal.
El token y el chat id se pasan por privado a quien arranque la web el día de la demo.
