"""
Vérifie périodiquement (en journée seulement) si une parcelle a besoin
d'irrigation, et crée une notification pour l'agriculteur si le volume
prédit dépasse un seuil. Évite le spam en n'autorisant pas une nouvelle
notification tant qu'une précédente irrigation n'est pas terminée
(ou tant qu'une notification récente est encore en attente de réponse).

Capture aussi l'humidité mesurée juste après la fin d'une irrigation
acceptée, pour permettre la comparaison avant/après.
"""

import os
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from .database import SessionLocal
from .influx_client import lire_dernieres_valeurs
from .models import Notification, Parcelle, StatutNotification
from .prediction import predire_irrigation

SEUIL_VOLUME_M3 = float(os.getenv("SEUIL_NOTIFICATION_M3", "0.5"))
DELAI_MIN_SANS_IRRIGATION_MINUTES = 30  # marge de sécurité après la fin d'une irrigation, même sans notification acceptée

HEURE_DEBUT = os.getenv("SCHEDULER_HEURE_DEBUT", "6")   # 6h -- l'agriculteur est réveillé
HEURE_FIN = os.getenv("SCHEDULER_HEURE_FIN", "19")       # 19h -- avant la nuit
INTERVALLE_MIN = os.getenv("SCHEDULER_INTERVALLE_MIN", "15")


def verifier_predictions():
    """Job exécuté périodiquement : calcule la prédiction de chaque parcelle et notifie si besoin."""
    db = SessionLocal()
    try:
        parcelles = db.query(Parcelle).all()
        for parcelle in parcelles:
            valeurs = lire_dernieres_valeurs(parcelle.id)
            resultat = predire_irrigation(parcelle.id, valeurs)

            if resultat is None or resultat["volume_m3"] < SEUIL_VOLUME_M3:
                continue

            derniere_notif = (
                db.query(Notification)
                .filter(Notification.parcelle_id == parcelle.id)
                .order_by(Notification.cree_le.desc())
                .first()
            )

            if derniere_notif:
                # Une notification en attente n'a pas encore été traitée -- on n'en recrée pas.
                if derniere_notif.statut == StatutNotification.en_attente:
                    continue

                # Une irrigation vient d'être acceptée : on attend sa fin + marge de sécurité
                # avant de proposer une nouvelle irrigation pour la même parcelle.
                if derniere_notif.irrigation_demarree_le:
                    fin_irrigation = derniere_notif.irrigation_demarree_le + timedelta(minutes=derniere_notif.duree_min)
                    if datetime.utcnow() < fin_irrigation + timedelta(minutes=DELAI_MIN_SANS_IRRIGATION_MINUTES):
                        continue

            notification = Notification(
                parcelle_id=parcelle.id,
                volume_m3=resultat["volume_m3"],
                duree_min=resultat["duree_min"],
            )
            db.add(notification)
            db.commit()
            print(f"[scheduler] notification créée pour {parcelle.id} : {resultat['volume_m3']} m3")
    finally:
        db.close()


def capturer_humidite_apres_irrigation():
    """Job fréquent : dès qu'une irrigation acceptée se termine, enregistre l'humidité mesurée juste après."""
    db = SessionLocal()
    try:
        maintenant = datetime.utcnow()
        candidats = (
            db.query(Notification)
            .filter(Notification.statut == StatutNotification.acceptee)
            .filter(Notification.irrigation_demarree_le.isnot(None))
            .filter(Notification.humidite_apres.is_(None))
            .all()
        )
        for notification in candidats:
            fin = notification.irrigation_demarree_le + timedelta(minutes=notification.duree_min)
            if maintenant >= fin:
                valeurs = lire_dernieres_valeurs(notification.parcelle_id)
                humidite = valeurs.get("humidite_sol")
                if humidite is not None:
                    notification.humidite_apres = humidite
                    db.commit()
                    print(f"[scheduler] humidité après irrigation capturée pour {notification.parcelle_id} : {humidite}%")
    finally:
        db.close()


def demarrer_scheduler():
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        verifier_predictions,
        CronTrigger(hour=f"{HEURE_DEBUT}-{HEURE_FIN}", minute=f"*/{INTERVALLE_MIN}"),
        id="verification_predictions",
    )
    scheduler.add_job(
        capturer_humidite_apres_irrigation,
        IntervalTrigger(minutes=2),
        id="capture_humidite_apres_irrigation",
    )
    scheduler.start()
    print(f"[scheduler] démarré -- vérifications toutes les {INTERVALLE_MIN}min entre {HEURE_DEBUT}h et {HEURE_FIN}h (UTC)")
    return scheduler
