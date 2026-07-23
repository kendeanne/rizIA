"""
Génère un historique simulé de mesures capteurs (60 jours, pas de 15 min)
pour 3 parcelles, avec un besoin d'irrigation calculé (label) servant à
entraîner le modèle de prédiction.

Le calcul du besoin d'irrigation est une formule simplifiée basée sur le
déficit hydrique (écart entre humidité mesurée et humidité cible du stade
cultural) -- une approche pédagogique standard pour un MVP académique.
"""

import math
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

PARCELLES = [
    {"id": "P001", "stade": "tallage", "humidite_cible": 55, "surface_ha": 1.2},
    {"id": "P002", "stade": "montaison", "humidite_cible": 60, "surface_ha": 0.8},
    {"id": "P003", "stade": "floraison", "humidite_cible": 70, "surface_ha": 1.5},
    {"id": "P004", "stade": "maturation", "humidite_cible": 40, "surface_ha": 1.0},
]

STADE_CODE = {"tallage": 0, "montaison": 1, "floraison": 2, "maturation": 3}


def cycle_diurne(heure_decimale, minimum, maximum):
    phase = (heure_decimale - 14) / 24 * 2 * math.pi
    amplitude = (maximum - minimum) / 2
    milieu = (maximum + minimum) / 2
    return milieu + amplitude * math.cos(phase)


def generer_historique(jours=60, pas_minutes=15):
    lignes = []
    debut = datetime(2026, 1, 1)
    nb_pas = int(jours * 24 * 60 / pas_minutes)

    for parcelle in PARCELLES:
        for i in range(nb_pas):
            t = debut + timedelta(minutes=i * pas_minutes)
            h = t.hour + t.minute / 60

            temperature = cycle_diurne(h, 22, 34) + random.gauss(0, 0.6)
            hygrometrie = cycle_diurne(h, 55, 85) + random.gauss(0, 2)
            pluviometrie = round(random.random(), 2) if random.random() < 0.05 else 0.0
            ph = 6.2 + random.gauss(0, 0.15)

            base_humidite = parcelle["humidite_cible"] - (cycle_diurne(h, 22, 34) - 22) * 0.8
            humidite_sol = max(10, min(95, base_humidite + random.gauss(0, 8)))
            # la pluie remonte l'humidité du sol
            humidite_sol = min(95, humidite_sol + pluviometrie * 15)

            # --- Label : volume d'eau nécessaire (formule simplifiée + bruit) ---
            deficit = max(0, parcelle["humidite_cible"] - humidite_sol)
            volume_m3 = deficit * parcelle["surface_ha"] * 0.18 + random.gauss(0, 0.3)
            volume_m3 = max(0, round(volume_m3, 2))

            lignes.append({
                "parcelle_id": parcelle["id"],
                "stade_code": STADE_CODE[parcelle["stade"]],
                "surface_ha": parcelle["surface_ha"],
                "heure": h,
                "temperature": round(temperature, 2),
                "humidite_sol": round(humidite_sol, 2),
                "ph": round(ph, 2),
                "hygrometrie": round(hygrometrie, 2),
                "pluviometrie": pluviometrie,
                "volume_irrigation_m3": volume_m3,
            })

    return pd.DataFrame(lignes)


if __name__ == "__main__":
    df = generer_historique()
    df.to_csv("historique_simule.csv", index=False)
    print(f"{len(df)} lignes générées -> historique_simule.csv")
    print(df.head())
