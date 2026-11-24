# Arquitectura

```
ESP32 / simulador ──POST /api/ingest (clave por sensor)──▶ FastAPI (agrovivo/api.py) ──▶ SQLite (agrovivo.db)
                                                              ▲   │ WS /ws/parcels/{id} (cada 2 s)
Navegador ──▶ Reflex (frontend :3000) ──estado/datos.py───────┘   ▼
                                                           Panel, alertas y gestión
```

- **Datos:** 5 tablas (`user`, `parcel`, `sensor`, `reading`, `alert`) en `models.py`; conexión y demo en `db.py` (`AGROVIVO_DB` admite PostgreSQL).
- **Seguridad:** login con PBKDF2 → token HMAC con caducidad (`auth.py`); roles `agricultor` (lectura) y `tecnico` (CRUD). Los sensores ingieren con su propia clave.
- **Tiempo real:** el WebSocket consulta la BBDD cada 2 s; si crece, sustituir por un bus de eventos.
- **Migraciones:** `init_db()` crea tablas e índices que falten; cambios de columnas requieren Alembic.
- **Endpoints:** tabla completa en `docs/contrato.md` y en `/docs` (Swagger) con la API en marcha.
