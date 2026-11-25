# Sensor real con ESP32

Mismo endpoint que el simulador: `POST /api/sensors/<id>/data` con `X-API-Key`. Un ESP32 por parcela.

| Pieza | Medida | Conexión al ESP32 |
|---|---|---|
| DHT22 | temperatura y humedad del aire | datos → GPIO4, VCC 3,3 V, GND (resistencia 10 kΩ entre datos y VCC) |
| Sensor capacitivo de humedad de suelo | humedad del suelo | señal → GPIO34 (ADC1), VCC 3,3 V, GND |
| BH1750 | luz (lux) | SDA → GPIO21, SCL → GPIO22, VCC 3,3 V, GND |

## Pasos
1. Arduino IDE: instala la placa «ESP32» y las librerías `DHT sensor library` y `BH1750`.
2. Copia `firmware/esp32/config.example.h` a `config.h` y rellena WiFi, IP del servidor, ids y claves de los 4 sensores (se ven en `/docs` → `GET /api/parcels/{id}/sensors`).
3. Calibra el suelo: anota la lectura con el sensor al aire (`SUELO_SECO`) y en un vaso de agua (`SUELO_MOJADO`).
4. Sube `agrovivo_esp32.ino`. En el monitor serie debe salir `HTTP 201` por cada lectura.

Si no hay material, el simulador (`scripts/simulador.py`) hace el mismo papel.
