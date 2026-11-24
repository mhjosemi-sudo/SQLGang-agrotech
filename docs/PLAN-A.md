# Parte A · Núcleo: base de datos, API y seguridad

**Archivos:** `agrovivo/models.py`, `db.py`, `api.py`, `state/datos.py`, `tests/test_api.py`.
**Ya funciona:** modelo de 5 tablas, datos de demo, API de lectura/ingesta con clave por sensor, login con hash.
**Entrega a los demás:** API estable y `state/datos.py`.

## Tareas (en orden)
1. **Token de sesión:** `/api/auth/login` devuelve un token firmado con caducidad; middleware que exige token y rol (`tecnico` solo lectura, `agricultor` puede crear/editar). Tests de 401/403.
2. **CRUD por API:** `POST/PUT/DELETE /api/parcels` y `/api/sensors` (cambiar umbrales). Validación de rangos (no aceptar 9999 ºC).
3. **Paginación y rango** en histórico; índice en `reading(sensor_id, timestamp)`.
4. **Tiempo real:** `WS /ws/parcels/{id}` que empuje cada lectura nueva.
5. **Migraciones** con Alembic o script `db upgrade` sin perder datos.
6. **Exótico:** API pública de solo lectura con clave, límites de peticiones (rate-limit), copia de seguridad automática de la BBDD, soporte PostgreSQL por variable `AGROVIVO_DB`.
7. Sección "Arquitectura" en `docs/arquitectura.md` (1 página) y endpoints en README.

## Prompt de arranque
> Soy la parte **A** del proyecto SQLGang. Lee `AGENTS.md`, `docs/contrato.md` y `docs/PLAN-A.md`, haz `git pull` y empieza por la primera tarea sin terminar. Hazla tú, con tests, y ábreme un PR.
