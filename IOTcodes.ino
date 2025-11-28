// --- AirSense IoT - Versão Híbrida (Online/Offline) ---

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "DHT.h"

// =========== Configurações de Wi-Fi =============
const char* ssid = "sua-rede (nome)";      // << PREENCHA AQUI
const char* password = "sua-senha"; // << PREENCHA AQUI

// =========== Configurações do MQTT =============
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;
const char* mqtt_topic = "br/com/meuprojeto/esp32c3/mq2";
const char* client_id = "airsense-node-final";

// =========== Objetos de Rede =============
WiFiClient espClient;
PubSubClient client(espClient);

// =========== Definições de Hardware =============
// 1. Sensor de Gás MQ-2
#define PIN_MQ2_ANALOGICO 3
#define PIN_MQ2_DIGITAL   4

// 2. Sensor de Temperatura/Umidade DHT11
#define DHTPIN 1
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// 3. LEDs Indicadores (RGB)
#define PIN_LED_VERMELHO 5
#define PIN_LED_AZUL     0

// =========== Controle de Tempo =============
const unsigned long INTERVALO_LEITURA = 2000; // Lê sensores a cada 2 segundos
unsigned long tempoUltimaLeitura = 0;

// Variável para controlar tentativas de reconexão do MQTT sem travar o código
unsigned long lastMqttReconnectAttempt = 0;

// Função para suavizar leitura analógica
int leituraMediaAnalogica(int pino, int amostras = 10) {
  long soma = 0;
  for (int i = 0; i < amostras; i++) {
    soma += analogRead(pino);
    delay(10);
  }
  return soma / amostras;
}

// Função de Setup do Wi-Fi (Modificada para não travar para sempre)
void setup_wifi() {
  delay(10);
  Serial.println();
  Serial.print("[WiFi] Tentando conectar a ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  // Tenta por alguns segundos, mas se não der, segue a vida
  int tentativas = 0;
  while (WiFi.status() != WL_CONNECTED && tentativas < 10) {
    delay(500);
    Serial.print(".");
    tentativas++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[WiFi] Conectado!");
    Serial.print("[WiFi] IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n[WiFi] Falha ao conectar. Iniciando em MODO OFFLINE.");
  }
}

// Função para tentar reconectar MQTT (NÃO BLOQUEANTE)
boolean reconnect_mqtt_non_blocking() {
  if (client.connect(client_id)) {
    Serial.println("[MQTT] Reconectado!");
  }
  return client.connected();
}

// ==========================================================
//                     SETUP
// ==========================================================
void setup() {
  Serial.begin(115200);

  // Configuração dos Pinos
  pinMode(PIN_MQ2_DIGITAL, INPUT);
  pinMode(PIN_LED_VERMELHO, OUTPUT);
  pinMode(PIN_LED_AZUL, OUTPUT);

  // Inicializa LEDs
  digitalWrite(PIN_LED_VERMELHO, LOW);
  digitalWrite(PIN_LED_AZUL, LOW);

  // Inicializa Sensor DHT
  dht.begin();

  delay(1000);
  Serial.println("\n=== AirSense IoT: Inicializando... ===");

  // Tenta conectar Wi-Fi, mas se falhar, o código continua
  setup_wifi();
  
  client.setServer(mqtt_server, mqtt_port);
}

// ==========================================================
//                     LOOP
// ==========================================================
void loop() {
  // Lógica de Rede (MQTT) - Só processa se estiver conectado
  if (WiFi.status() == WL_CONNECTED) {
    if (!client.connected()) {
      // Se caiu o MQTT, tenta reconectar a cada 5 segundos (sem travar o sensor)
      unsigned long now = millis();
      if (now - lastMqttReconnectAttempt > 5000) {
        lastMqttReconnectAttempt = now;
        // Tenta conectar uma vez e retorna (não fica preso em loop)
        if (reconnect_mqtt_non_blocking()) {
          lastMqttReconnectAttempt = 0;
        }
      }
    } else {
      // Se está conectado, mantém a comunicação viva
      client.loop();
    }
  }

  // Lógica Principal (Sensores e LEDs) - Roda SEMPRE, com ou sem internet
  unsigned long agora = millis();
  if (agora - tempoUltimaLeitura >= INTERVALO_LEITURA) {
    tempoUltimaLeitura = agora;

    // --- 1. Leitura dos Sensores ---
    int valorAnalogico = leituraMediaAnalogica(PIN_MQ2_ANALOGICO);
    int statusGas = digitalRead(PIN_MQ2_DIGITAL); 
    
    float umidade = dht.readHumidity();
    float temperatura = dht.readTemperature();

    if (isnan(umidade) || isnan(temperatura)) {
      Serial.println("[Sensor] Falha no DHT11!");
      umidade = 0.0;
      temperatura = 0.0;
    }

    // --- 2. Controle dos LEDs (Lógica Visual) ---
    if (statusGas == HIGH) {
      digitalWrite(PIN_LED_VERMELHO, HIGH);
      digitalWrite(PIN_LED_AZUL, LOW);
    } else {
      digitalWrite(PIN_LED_VERMELHO, LOW);
      digitalWrite(PIN_LED_AZUL, HIGH);
    }

    // --- 3. Exibição Serial (Dados Locais) ---
    Serial.println("--------------------------------");
    Serial.print("Gás (A): "); Serial.print(valorAnalogico);
    Serial.print(" | Status: "); Serial.println(statusGas == LOW ? "PERIGO!" : "Normal");
    Serial.print("Temp: "); Serial.print(temperatura); Serial.print(" C");
    Serial.print(" | Umid: "); Serial.print(umidade); Serial.println(" %");

    // --- 4. Envio MQTT (Se houver conexão) ---
    if (WiFi.status() == WL_CONNECTED && client.connected()) {
      JsonDocument doc;
      doc["valorAnalogico"] = valorAnalogico;
      doc["status"] = (statusGas == LOW) ? "GAS_DETECTADO" : "NORMAL";
      doc["temperatura"] = temperatura;
      doc["umidade"] = umidade;

      char json_output[256];
      serializeJson(doc, json_output);

      Serial.print("[MQTT] Enviando: ");
      Serial.println(json_output);
      client.publish(mqtt_topic, json_output);
    } else {
      Serial.println("[Rede] Sem conexão (Wi-Fi ou MQTT). Dados mostrados apenas localmente.");
    }
  }
}