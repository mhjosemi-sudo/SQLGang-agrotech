# Contrato (lo que las 4 partes se prometen entre sí)

Se cambia solo con PR aprobado por los 4.

## Tablas (SQLite, `agrovivo/models.py`)
`user(id, username, password_hash, role)` · `parcel(id, name, crop, lat, lon, area_m2)` · `sensor(id, parcel_id, type, unit, api_key, min_value, max_value)` · `reading(id, sensor_id, timestamp, value)` · `alert(id, sensor_id, timestamp, value, message, resolved)`

Tipos de sensor: `temperature` (°C) · `air_humidity` (%) · `soil_moisture` (%) · `light` (lx). Fechas en UTC con zona.

## API REST (`agrovivo/api.py`, docs en `/docs`)
| Método y ruta | Qué hace |
|---|---|
| `POST /api/auth/login` `{username,password}` | Devuelve `{username, role}` (roles `agricultor`, `tecnico`) |
| `GET /api/parcels` | Lista de parcelas |
| `GET /api/parcels/{id}/sensors` | Sensores de una parcela (sin `api_key`) |
| `POST /api/sensors/{id}/data` + cabecera `X-API-Key` | Recibe `{"value": 41.5, "timestamp": "2026-11-02T10:15:00+00:00"}` (timestamp opcional). Responde 201 `{id, alerta}` |
| `GET /api/sensors/{id}/data?desde=&hasta=&limit=` | Histórico (más reciente primero) |
| `GET /api/dashboard` | Última lectura por sensor + alertas abiertas |

## Funciones compartidas
- `state/datos.py`: `resumen_parcelas()`, `alertas_abiertas()`, `serie(sensor_id)` (A las mantiene; B, C y D las usan).
- `services/alertas.evaluar(session, sensor, valor)` (C) lo llama la API (A) en cada lectura.
- `services/riego.recomendar(humedad_suelo, temperatura)` (D) lo usa `state/datos.py`.
