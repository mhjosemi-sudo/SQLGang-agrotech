// Sensor real Agrovivo: ESP32 + DHT22 + humedad de suelo capacitiva + BH1750 -> POST /api/sensors/<id>/data
// Rellena config.h (copia de config.example.h) con tu WiFi, la URL del servidor y el id/clave de cada sensor.
#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <BH1750.h>
#include <DHT.h>
#include "config.h"

#define PIN_DHT 4
#define PIN_SUELO 34          // ADC1, entrada analógica
#define SUELO_SECO 3200       // lectura en aire (0 %); calibra con tu sensor
#define SUELO_MOJADO 1400     // lectura en agua (100 %)
DHT dht(PIN_DHT, DHT22);
BH1750 luz;

void enviar(int id, const char* clave, float valor) {
  HTTPClient http;
  http.begin(String(SERVIDOR) + "/api/sensors/" + id + "/data");
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-API-Key", clave);
  int codigo = http.POST("{\"value\":" + String(valor, 1) + "}");
  Serial.printf("sensor %d = %.1f -> HTTP %d\n", id, valor, codigo);
  http.end();
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  Wire.begin();
  luz.begin();
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(500);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) WiFi.reconnect();
  float t = dht.readTemperature(), h = dht.readHumidity();
  float suelo = constrain(map(analogRead(PIN_SUELO), SUELO_SECO, SUELO_MOJADO, 0, 100), 0, 100);
  if (!isnan(t)) enviar(ID_TEMPERATURA, CLAVE_TEMPERATURA, t);   // si el DHT falla no se envía nada
  if (!isnan(h)) enviar(ID_HUMEDAD_AIRE, CLAVE_HUMEDAD_AIRE, h);
  enviar(ID_SUELO, CLAVE_SUELO, suelo);
  enviar(ID_LUZ, CLAVE_LUZ, luz.readLightLevel());
  delay(INTERVALO_SEGUNDOS * 1000UL);
}
