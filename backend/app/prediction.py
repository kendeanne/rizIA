"""
Charge le modèle Random Forest entraîné et construit les prédictions
d'irrigation à partir des dernières mesures capteurs d'une parcelle.
"""

from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from .database import SessionLocal
from .models import Parcelle

MODELE_PATH = Path(__file__).parent / "ml_model" / "modele_irrigation.joblib"

STADE_CODE = {"tallage": 0, "montaison": 1, "floraison": 2, "maturation": 3}

_bundle = joblib.load(MODELE_PATH)
_modele = _bundle["modele"]
_features = _bundle["features"]


def _recuperer_meta_parcelle(parcelle_id: str):
    """Lit stade et surface directement en base -- reflète les parcelles créées via l'admin."""
    db = SessionLocal()
    try:
        parcelle = db.query(Parcelle).filter(Parcelle.id == parcelle_id).first()
        if parcelle is None:
            return None
        return {
            "stade_code": STADE_CODE.get(parcelle.stade, 0),
            "surface_ha": parcelle.surface_ha,
        }
    finally:
        db.close()


def predire_irrigation(parcelle_id: str, dernieres_valeurs: dict):
    """
    dernieres_valeurs : dict issu de influx_client.lire_dernieres_valeurs()
    Retourne un volume d'irrigation prédit (m3) ou None si données insuffisantes.
    """
    meta = _recuperer_meta_parcelle(parcelle_id)
    if meta is None:
        return None

    requis = ["temperature", "humidite_sol", "ph", "hygrometrie", "pluviometrie"]
    if not all(k in dernieres_valeurs for k in requis):
        return None  # pas assez de mesures encore reçues pour cette parcelle

    maintenant = datetime.now(timezone.utc)
    heure_decimale = maintenant.hour + maintenant.minute / 60

    ligne = {
        "stade_code": meta["stade_code"],
        "surface_ha": meta["surface_ha"],
        "heure": heure_decimale,
        "temperature": dernieres_valeurs["temperature"],
        "humidite_sol": dernieres_valeurs["humidite_sol"],
        "ph": dernieres_valeurs["ph"],
        "hygrometrie": dernieres_valeurs["hygrometrie"],
        "pluviometrie": dernieres_valeurs["pluviometrie"],
    }

    X = pd.DataFrame([ligne])[_features]
    volume_m3 = max(0.0, float(_modele.predict(X)[0]))

    # Durée minimale de 1 min dès qu'un volume est recommandé, pour éviter
    # d'afficher "0 min" / "0 m3/h" alors qu'il y a bien un volume à apporter.
    duree_min = max(1, round(volume_m3 * 3.6)) if volume_m3 > 0.01 else 0

    debit_m3_h = round(volume_m3 / (duree_min / 60), 2) if duree_min > 0 else 0.0

    return {
        "volume_m3": round(volume_m3, 2),
        "duree_min": duree_min,
        "debit_m3_h": debit_m3_h,
        "horizon_h": 24,
    }
