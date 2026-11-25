# Contrato (lo que las 4 partes se prometen entre sí)

Se cambia solo con PR aprobado por los 4.

## Tablas (SQLite o PostgreSQL con `AGROVIVO_DB`, `agrovivo/models.py`)
`user(id, username, password_hash, role)` · `parcel(id, name, crop, lat, lon, area_m2)` · `sensor(id, parcel_id, type, unit, api_key, min_value, max_value)` · `reading(id, sensor_id, timestamp, value)` · `alert(id, sensor_id, timestamp, value, message, resolved)` · `irrigation(id, parcel_id, timestamp, minutes, source, applied)` (orden de riego: la ejecuta la electroválvula o el simulador; `source` manual|auto; se crea sola si el suelo baja del 15 %) · `parcelshape(parcel_id, points)` (contorno dibujado en `/mapa`: JSON `[[lat, lon], ...]`; la interfaz lo lee de la BBDD, no hay endpoint)

Tipos de sensor y rango aceptado: `temperature` °C (-50 a 80) · `air_humidity` % (0 a 100) · `soil_moisture` % (0 a 100) · `light` lx (0 a 200000). Fechas en UTC con zona.

## Seguridad
- **Personas:** `POST /api/auth/login` devuelve un token (12 h). Se envía como `Authorization: Bearer <token>`.
- **Roles:** `agricultor` lee y gestiona; `tecnico` solo lee y no ve las `api_key`.
- **Sensores/simulador:** envían lecturas con `X-API-Key` (sin token).
- `AGROVIVO_SECRET` firma los tokens; en producción debe estar definido.

## API REST (`agrovivo/api.py`, docs en `/docs`)
| Método y ruta | Quién | Qué hace |
|---|---|---|
| `POST /api/auth/login` `{username,password}` | todos | `{token, username, role}` |
| `GET /api/parcels` | sesión | Lista de parcelas |
| `POST /api/parcels` · `PUT/DELETE /api/parcels/{id}` | agricultor | Crear, editar, borrar (borra en cascada sensores, lecturas y alertas). Body: `{name, crop, lat, lon, area_m2}` |
| `GET /api/parcels/{id}/sensors` | sesión | Sensores (con `api_key` solo para agricultor) |
| `POST /api/sensors` `{parcel_id, type, min_value, max_value}` | agricultor | Crea sensor; esta es la única respuesta con su `api_key` |
| `PUT /api/sensors/{id}/thresholds` `{min_value, max_value}` | agricultor | Cambia umbrales (min < max) |
| `DELETE /api/sensors/{id}` | agricultor | Borra sensor, lecturas y alertas |
| `POST /api/sensors/{id}/data` + `X-API-Key` | sensor | `{"value": 41.5, "timestamp": "…"}` (timestamp opcional) → 201 `{id, alerta}`; 422 si el valor es imposible |
| `GET /api/sensors/{id}/data?desde=&hasta=&limit=&offset=` | sesión | Histórico, más reciente primero (máx. 5000) |
| `GET /api/dashboard` | sesión | Última lectura por sensor + alertas abiertas |
| `WS /ws/parcels/{id}?token=<token>` | sesión | Empuja cada lectura nueva `{id, sensor_id, type, value, timestamp}` |

Errores: `401` sin sesión o clave mala · `403` rol sin permiso · `404` no existe · `422` datos no válidos.

## Funciones compartidas
- `state/datos.py`: `resumen_parcelas()`, `alertas_abiertas()`, `serie(sensor_id)` (A las mantiene; B, C y D las usan). La interfaz de Reflex lee de la BBDD con ellas, no pasa por la API.
- `services/alertas.evaluar(session, sensor, valor)` (C) lo llama la API (A) en cada lectura.
- `services/riego.recomendar(humedad_suelo, temperatura)` (D) lo usa `state/datos.py`.
