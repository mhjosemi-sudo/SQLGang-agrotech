# Parte A · Núcleo: base de datos, API y seguridad

**Archivos:** `agrovivo/models.py`, `db.py`, `api.py`, `state/datos.py`, `tests/test_api.py`.
**Ya funciona:** modelo de 5 tablas, datos de demo, API de lectura/ingesta con clave por sensor, login con hash.
**Entrega a los demás:** API estable y `state/datos.py`.

## Tareas (en orden)
1. [x] **Token de sesión** firmado con caducidad y roles (`agrovivo/auth.py`). Tests de 401/403.
2. [x] **CRUD por API** de parcelas y sensores, umbrales y validación de rangos.
3. [x] **Paginación** en histórico (`limit`/`offset`) e índice `reading(sensor_id, timestamp)`.
4. [x] **Tiempo real:** `WS /ws/parcels/{id}` (consulta cada 2 s; cambiar a un bus de eventos si crece).
5. [ ] **Migraciones** con Alembic o script `db upgrade` sin perder datos (el índice nuevo no se añade a una BBDD ya creada: borrar `agrovivo.db` en desarrollo).
6. **Exótico:** API pública de solo lectura con clave, límites de peticiones (rate-limit), copia de seguridad automática de la BBDD, soporte PostgreSQL por variable `AGROVIVO_DB`.
7. Sección "Arquitectura" en `docs/arquitectura.md` (1 página) y endpoints en README.

## Prompt de arranque
> Soy la parte **A** del proyecto SQLGang. Lee `AGENTS.md`, `docs/contrato.md` y `docs/PLAN-A.md`, haz `git pull` y empieza por la primera tarea sin terminar. Hazla tú, con tests, y ábreme un PR.
