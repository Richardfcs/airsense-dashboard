import paho.mqtt.client as mqtt
import json
import pymongo
from datetime import datetime
import time
import os

# =========== Configurações do MongoDB Atlas =============
# SUBSTITUA PELA SUA STRING DE CONEXÃO DO ATLAS
MONGO_URI = os.getenv("MONGO_URI")

DB_NAME = "airsense_iot_db"

try:
    client = pymongo.MongoClient(MONGO_URI)
    db = client[DB_NAME]
    col_sensor = db["sensor_data"]
    print("✅ Coletor conectado ao MongoDB Atlas!")
except Exception as e:
    print(f"❌ Erro de conexão com Banco: {e}")
    exit()

# =========== Configurações do MQTT =============
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC = "br/com/meuprojeto/esp32c3/mq2"

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        
        # Prepara o documento
        doc = {
            "timestamp": datetime.now(),
            "valor_analogico": data.get("valorAnalogico"),
            "status": data.get("status"),
            "temperatura": data.get("temperatura", 0),
            "umidade": data.get("umidade", 0)
        }
        
        # Salva no Atlas
        col_sensor.insert_one(doc)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 💾 Dados salvos no Atlas: Temp {doc['temperatura']}°C")
        
    except Exception as e:
        print(f"Erro ao processar: {e}")

# Inicia o Loop
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_message = on_message
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.subscribe(MQTT_TOPIC)

print("📡 Coletor MQTT iniciado. Enviando dados para a nuvem...")
client.loop_forever()