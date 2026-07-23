"""
Simulateur de capteurs IoT pour parcelles rizicoles.
Remplace la couche C1 (terrain) tant que le matériel n'est pas déployé.
Publie sur les MEMES topics MQTT qu'un vrai capteur ESP32 le ferait :
    rizia/{parcelle_id}/capteur/{type_capteur}

Payload JSON : {"valeur": float, "unite": str, "horodatage": iso8601, "qualite": "ok"|"douteuse"}
"""

import json
import math
import os
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import requests

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
INTERVAL_SECONDS = int(os.getenv("INTERVAL_SECONDS", "10"))
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

# Parcelles de secours si le backend n'est pas encore joignable (ex: tout premier démarrage)
PARCELLES_PAR_DEFAUT = [
    {"id": "P001", "stade": "tallage", "humidite_cible": 55},
    {"id": "P002", "stade": "montaison", "humidite_cible": 60},
    {"id": "P003", "stade": "floraison", "humidite_cible": 70},
]

CAPTEURS = ["humidite_sol", "temperature", "ph", "hygrometrie", "pluviometrie"]


def recuperer_parcelles():
    """Interroge le backend pour connaître les parcelles réellement créées (via l'admin)."""
    try:
        reponse = requests.get(f"{BACKEND_URL}/parcelles", timeout=3)
        reponse.raise_for_status()
        parcelles = reponse.json()
        if parcelles:
            return [
                {"id": p["id"], "stade": p["stade"], "humidite_cible": p["humidite_cible"]}
                for p in parcelles
            ]
    except requests.RequestException:
        pass
    return PARCELLES_PAR_DEFAUT


def recuperer_irrigations_actives():
    """Parcelles actuellement en irrigation simulée (notification acceptée, pas encore terminée)."""
    try:
        reponse = requests.get(f"{BACKEND_URL}/irrigations-actives", timeout=3)
        reponse.raise_for_status()
        return {item["parcelle_id"]: item for item in reponse.json()}
    except requests.RequestException:
        return {}


def cycle_diurne(heure_decimale, minimum, maximum):
    """Sinusoïde 24h : pic vers 14h, creux vers 4h du matin."""
    phase = (heure_decimale - 14) / 24 * 2 * math.pi
    amplitude = (maximum - minimum) / 2
    milieu = (maximum + minimum) / 2
    return milieu + amplitude * math.cos(phase)


def generer_mesure(type_capteur, parcelle, heure_decimale, irrigation_active=None):
    bruit = lambda ecart: random.gauss(0, ecart)

    if type_capteur == "temperature":
        valeur = cycle_diurne(heure_decimale, 22, 34) + bruit(0.6)
        unite = "°C"

    elif type_capteur == "humidite_sol":
        base = parcelle["humidite_cible"] - (cycle_diurne(heure_decimale, 22, 34) - 22) * 0.8
        valeur = max(10, min(95, base + bruit(2.5)))

        # Effet simulé de l'irrigation acceptée par l'agriculteur : l'humidité
        # remonte progressivement pendant la durée estimée de l'irrigation.
        if irrigation_active:
            boost = 25 * (1 - irrigation_active["minutes_restantes"] / max(irrigation_active["duree_min"], 1))
            valeur = min(95, valeur + max(0, boost))

        unite = "%"

    elif type_capteur == "ph":
        valeur = 6.2 + bruit(0.15)
        unite = "pH"

    elif type_capteur == "hygrometrie":
        valeur = cycle_diurne(heure_decimale, 55, 85) + bruit(2)
        unite = "%"

    elif type_capteur == "pluviometrie":
        # pluie rare et ponctuelle (saison des pluies simulée simplement)
        valeur = round(random.random(), 2) if random.random() < 0.05 else 0.0
        unite = "mm"

    else:
        valeur, unite = 0.0, ""

    # Génération de valeurs aberrantes désactivée pour cette V1 (démo/soutenance).
    # À réactiver pour un futur module de détection d'anomalies :
    #
    # qualite = "ok"
    # if random.random() < 0.02:
    #     valeur *= random.choice([0.1, 3.5])
    #     qualite = "douteuse"
    qualite = "ok"

    return round(valeur, 2), unite, qualite


def main():
    client = mqtt.Client(client_id="rizia-simulator")
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()
    print(f"[simulateur] connecté à {MQTT_HOST}:{MQTT_PORT}, publication toutes les {INTERVAL_SECONDS}s")

    parcelles = recuperer_parcelles()
    print(f"[simulateur] {len(parcelles)} parcelle(s) chargée(s) depuis le backend : {[p['id'] for p in parcelles]}")
    derniere_actualisation = time.time()

    try:
        while True:
            # on relit la liste des parcelles toutes les 60s, pour prendre en compte
            # les parcelles créées/supprimées depuis l'admin sans redémarrer le conteneur
            if time.time() - derniere_actualisation > 60:
                parcelles = recuperer_parcelles()
                derniere_actualisation = time.time()

            irrigations_actives = recuperer_irrigations_actives()

            maintenant = datetime.now(timezone.utc)
            heure_decimale = maintenant.hour + maintenant.minute / 60

            for parcelle in parcelles:
                irrigation = irrigations_actives.get(parcelle["id"])
                for type_capteur in CAPTEURS:
                    valeur, unite, qualite = generer_mesure(type_capteur, parcelle, heure_decimale, irrigation)
                    payload = {
                        "valeur": valeur,
                        "unite": unite,
                        "horodatage": maintenant.isoformat(),
                        "qualite": qualite,
                    }
                    topic = f"rizia/{parcelle['id']}/capteur/{type_capteur}"
                    client.publish(topic, json.dumps(payload), qos=1)

            note_irrigation = f", {len(irrigations_actives)} irrigation(s) active(s)" if irrigations_actives else ""
            print(f"[simulateur] {len(parcelles) * len(CAPTEURS)} mesures publiées à {maintenant.strftime('%H:%M:%S')}{note_irrigation}")
            time.sleep(INTERVAL_SECONDS)

    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
