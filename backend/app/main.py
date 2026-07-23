"""
API REST du système RizIA (couche C3).
Expose les mesures, la prédiction IA, l'authentification et
l'administration (utilisateurs, parcelles).
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import hacher_mot_de_passe
from .database import Base, SessionLocal, engine
from .influx_client import lire_dernieres_mesures, lire_dernieres_valeurs
from .models import Role, User
from .mqtt_ingest import demarrer_ingestion_en_arriere_plan
from .prediction import predire_irrigation
from .routes_admin import router as routes_admin
from .routes_agriculteur import router as routes_agriculteur
from .routes_auth import router as routes_auth
from .scheduler import demarrer_scheduler

app = FastAPI(title="RizIA API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # à restreindre en production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth)
app.include_router(routes_admin)
app.include_router(routes_agriculteur)


def creer_admin_par_defaut():
    """Crée un compte admin au premier démarrage si aucun n'existe (pour pouvoir se connecter la première fois)."""
    db = SessionLocal()
    try:
        if db.query(User).filter(User.role == Role.admin).first() is None:
            admin_email = os.getenv("ADMIN_EMAIL", "admin@rizia.sn")
            admin_password = os.getenv("ADMIN_PASSWORD", "admin1234")
            admin = User(
                nom="Administrateur RizIA",
                email=admin_email,
                mot_de_passe_hash=hacher_mot_de_passe(admin_password),
                role=Role.admin,
            )
            db.add(admin)
            db.commit()
            print(f"[demarrage] compte admin créé -> {admin_email} / {admin_password} (à changer !)")
    finally:
        db.close()


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    creer_admin_par_defaut()
    demarrer_ingestion_en_arriere_plan()
    demarrer_scheduler()


@app.get("/")
def racine():
    return {"service": "RizIA API", "statut": "en ligne"}


@app.get("/parcelles")
def lister_parcelles_publique():
    """Endpoint public (pas d'auth) utilisé par le simulateur pour connaître les parcelles existantes."""
    from .database import SessionLocal
    from .models import Parcelle

    db = SessionLocal()
    try:
        parcelles = db.query(Parcelle).all()
        return [
            {"id": p.id, "stade": p.stade, "surface_ha": p.surface_ha, "humidite_cible": p.humidite_cible}
            for p in parcelles
        ]
    finally:
        db.close()


@app.get("/irrigations-actives")
def lister_irrigations_actives():
    """
    Endpoint public utilisé par le simulateur : pour chaque parcelle en cours
    d'irrigation (notification acceptée, durée pas encore écoulée), indique
    combien de minutes il reste -- permet au simulateur de faire remonter
    l'humidité pendant ce laps de temps, pour rendre l'effet visible.
    """
    from datetime import datetime, timedelta

    from .database import SessionLocal
    from .models import Notification, StatutNotification

    db = SessionLocal()
    try:
        maintenant = datetime.utcnow()
        candidates = (
            db.query(Notification)
            .filter(Notification.statut == StatutNotification.acceptee)
            .filter(Notification.irrigation_demarree_le.isnot(None))
            .all()
        )
        resultat = []
        for n in candidates:
            fin = n.irrigation_demarree_le + timedelta(minutes=n.duree_min)
            if fin > maintenant:
                resultat.append({
                    "parcelle_id": n.parcelle_id,
                    "minutes_restantes": round((fin - maintenant).total_seconds() / 60, 1),
                    "duree_min": n.duree_min,
                    "volume_m3": n.volume_m3,
                })
        return resultat
    finally:
        db.close()


@app.get("/parcelles/{parcelle_id}/mesures")
def mesures_parcelle(parcelle_id: str, heures: int = 24):
    """Retourne les mesures des dernières N heures pour une parcelle."""
    return lire_dernieres_mesures(parcelle_id, heures)


@app.get("/parcelles/{parcelle_id}/prediction")
def obtenir_prediction(parcelle_id: str):
    """Prédit le volume d'irrigation nécessaire via le modèle Random Forest entraîné."""
    dernieres_valeurs = lire_dernieres_valeurs(parcelle_id)
    resultat = predire_irrigation(parcelle_id, dernieres_valeurs)

    if resultat is None:
        return {
            "parcelle_id": parcelle_id,
            "erreur": "données capteurs insuffisantes pour cette parcelle -- "
                      "vérifiez que le simulateur tourne depuis quelques minutes",
        }

    return {"parcelle_id": parcelle_id, **resultat}
