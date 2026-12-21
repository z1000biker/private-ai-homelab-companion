#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include "Adafruit_SHT31.h"
#include "secrets.h"  // WIFI_SSID, WIFI_PASS, MQTT_USER, MQTT_PASS

const char* MQTT_HOST = "192.168.1.10";
const char* CLIENT_ID = "esp32-classroom-01";  // unique per device
WiFiClient net; PubSubClient mqtt(net); Adafruit_SHT31 sht;
unsigned long lastTry = 0;

void ensureConnected() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    while (WiFi.status() != WL_CONNECTED) delay(500);
  }
  if (!mqtt.connected() && millis() - lastTry > 5000) {
    lastTry = millis();
    mqtt.connect(CLIENT_ID, MQTT_USER, MQTT_PASS);
  }
}
void setup() {
  Serial.begin(115200); Wire.begin(21, 22);
  sht.begin(0x44); mqtt.setServer(MQTT_HOST, 1883);
}
void loop() {
  ensureConnected(); mqtt.loop();
  float t = sht.readTemperature();
  float h = sht.readHumidity();
  if (!isnan(t) && !isnan(h) && mqtt.connected()) {
    mqtt.publish("home/classroom/temperature", String(t, 1).c_str());
    mqtt.publish("home/classroom/humidity", String(h, 0).c_str());
  }
  delay(30000);
}
