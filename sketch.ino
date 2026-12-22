#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include "Adafruit_SHT31.h"
#include "secrets.h"  // WIFI_SSID, WIFI_PASS, MQTT_USER, MQTT_PASS

const char* MQTT_HOST = "192.168.1.10";  // broker LAN address
const char* CLIENT_ID = "esp32-classroom-01";  // unique per device
const unsigned long PUBLISH_MS = 30000;
WiFiClient net; PubSubClient mqtt(net); Adafruit_SHT31 sht;
unsigned long lastPublish = 0;
unsigned long nextMqttTry = 0;
unsigned long mqttBackoffMs = 1000;
bool wifiStarted = false;

void ensureConnected() {
  if (WiFi.status() != WL_CONNECTED) {
    if (!wifiStarted) {
      WiFi.mode(WIFI_STA);
      WiFi.begin(WIFI_SSID, WIFI_PASS);
      wifiStarted = true;
    }
    return;  // do not block loop() while Wi-Fi reconnects
  }
  wifiStarted = false;
  if (mqtt.connected()) return;
  unsigned long now = millis();
  if ((long)(now - nextMqttTry) < 0) return;
  bool ok = mqtt.connect(CLIENT_ID, MQTT_USER, MQTT_PASS,
                         "home/classroom/status", 1, true, "offline");
  if (ok) {
    mqttBackoffMs = 1000;
    mqtt.publish("home/classroom/status", "online", true);
  } else {
    nextMqttTry = now + mqttBackoffMs;
    mqttBackoffMs = min(mqttBackoffMs * 2, 60000UL);
  }
}

void setup() {
  Serial.begin(115200); Wire.begin(21, 22);
  sht.begin(0x44);
  mqtt.setServer(MQTT_HOST, 1883);
  mqtt.setKeepAlive(60);       // PubSubClient default is only 15 s
  mqtt.setSocketTimeout(10);
}

void loop() {
  ensureConnected();
  mqtt.loop();  // every pass: keepalive pings are sent from here
  unsigned long now = millis();
  if (mqtt.connected() && now - lastPublish >= PUBLISH_MS) {
    lastPublish = now;
    float t = sht.readTemperature();
    float h = sht.readHumidity();
    if (!isnan(t) && !isnan(h)) {
      mqtt.publish("home/classroom/temperature",
                   String(t, 1).c_str());
      mqtt.publish("home/classroom/humidity",
                   String(h, 0).c_str());
    }
  }
  delay(10);  // yield only; never sleep through the keepalive window
}
