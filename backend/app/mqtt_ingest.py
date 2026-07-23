"""
S'abonne aux topics MQTT rizia/+/capteur/+ et écrit chaque mesure reçue
dans InfluxDB. Tourne en arrière-plan au démarrage de l'API (voir main.py).
Ce module ne sait pas si la donnée vient d'un vrai capteur ou du simulateur.
"""

import json
import os
import threading

import paho.mqtt.client as mqtt

from .influx_client import ecrire_mesure

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC = "rizia/+/capteur/+"


def _on_connect(client, userdata, flags, rc):
    print(f"[ingestion] connecté au broker MQTT (rc={rc})")
    client.subscribe(TOPIC, qos=1)


def _on_message(client, userdata, msg):
    try:
        # topic : rizia/{parcelle_id}/capteur/{type_capteur}
        parties = msg.topic.split("/")
        parcelle_id, type_capteur = parties[1], parties[3]
        payload = json.loads(msg.payload.decode())

        ecrire_mesure(
            parcelle_id=parcelle_id,
            type_capteur=type_capteur,
            valeur=payload["valeur"],
            unite=payload.get("unite", ""),
            qualite=payload.get("qualite", "ok"),
            horodatage=payload.get("horodatage"),
        )
    except Exception as e:
        print(f"[ingestion] erreur traitement message {msg.topic}: {e}")


def demarrer_ingestion_en_arriere_plan():
    client = mqtt.Client(client_id="rizia-backend-ingest")
    client.on_connect = _on_connect
    client.on_message = _on_message
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)

    thread = threading.Thread(target=client.loop_forever, daemon=True)
    thread.start()
    return client
