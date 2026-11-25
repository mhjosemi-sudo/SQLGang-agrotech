# Arquitectura

```
ESP32 / simulador ──POST /api/sensors/{id}/data (X-API-Key)──▶ FastAPI (agrovivo/api.py) ──▶ SQLite (agrovivo.db)
                                                              ▲   │ WS /ws/parcels/{id} (cada 2 s)
Navegador ──▶ Reflex (frontend :3000) ──estado/datos.py───────┘   ▼
                                                           Panel, alertas y gestión
```

- **Datos:** 7 tablas (`user`, `parcel`, `sensor`, `reading`, `alert`, `irrigation`, `parcelshape`) en `models.py`; conexión y demo en `db.py` (`AGROVIVO_DB` admite PostgreSQL).
- **Seguridad:** login con PBKDF2 → token HMAC con caducidad (`auth.py`); roles `agricultor` (lee y gestiona) y `tecnico` (solo lee, sin ver las `api_key`). Los sensores ingieren con su propia clave.
- **Tiempo real:** el WebSocket consulta la BBDD cada 2 s; si crece, sustituir por un bus de eventos.
- **Migraciones:** `init_db()` crea tablas e índices que falten; cambios de columnas requieren Alembic.
- **Endpoints:** tabla completa en `docs/contrato.md` y en `/docs` (Swagger) con la API en marcha.
- **Interfaz:** las páginas de Reflex leen la BBDD con `state/datos.py` (no pasan por la API). El riego lo decide `services/riego.py` con la previsión de Open-Meteo y se registra como orden en `irrigation`; la ejecuta la electroválvula o el simulador.
