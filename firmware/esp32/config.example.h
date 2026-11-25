// Copia este archivo como config.h y rellénalo. config.h NO se sube (contiene claves).
#define WIFI_SSID "mi-wifi"
#define WIFI_PASS "mi-clave"
#define SERVIDOR "http://192.168.1.50:8000"   // IP del PC donde corre Agrovivo
#define INTERVALO_SEGUNDOS 60
// id y clave de cada sensor: aparecen en http://<servidor>:8000/docs -> GET /api/parcels/<id>/sensors
#define ID_TEMPERATURA 1
#define CLAVE_TEMPERATURA "clave-temperatura"
#define ID_HUMEDAD_AIRE 2
#define CLAVE_HUMEDAD_AIRE "clave-humedad-aire"
#define ID_SUELO 3
#define CLAVE_SUELO "clave-suelo"
#define ID_LUZ 4
#define CLAVE_LUZ "clave-luz"
