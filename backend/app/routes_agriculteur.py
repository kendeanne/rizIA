from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .auth import utilisateur_courant
from .culture import annoter_parcelle
from .database import get_db
from .influx_client import lire_dernieres_valeurs
from .models import Notification, Parcelle, StatutNotification, User
from .schemas import ActionNotification, NotificationReponse, ParcelleReponse, UtilisateurReponse

router = APIRouter(prefix="/me", tags=["agriculteur"])


@router.get("", response_model=UtilisateurReponse)
def mon_profil(user: User = Depends(utilisateur_courant)):
    return user


@router.get("/parcelles", response_model=List[ParcelleReponse])
def mes_parcelles(user: User = Depends(utilisateur_courant), db: Session = Depends(get_db)):
    if user.role.value == "admin":
        parcelles = db.query(Parcelle).all()  # un admin voit tout
    else:
        parcelles = db.query(Parcelle).filter(Parcelle.proprietaire_id == user.id).all()
    return [annoter_parcelle(p) for p in parcelles]


def _mes_parcelle_ids(user: User, db: Session):
    if user.role.value == "admin":
        return [p.id for p in db.query(Parcelle).all()]
    return [p.id for p in db.query(Parcelle).filter(Parcelle.proprietaire_id == user.id).all()]


@router.get("/notifications", response_model=List[NotificationReponse])
def mes_notifications(user: User = Depends(utilisateur_courant), db: Session = Depends(get_db)):
    """Notifications en attente pour les parcelles de l'agriculteur connecté."""
    ids = _mes_parcelle_ids(user, db)
    return (
        db.query(Notification)
        .filter(Notification.parcelle_id.in_(ids))
        .filter(Notification.statut == StatutNotification.en_attente)
        .order_by(Notification.cree_le.desc())
        .all()
    )


@router.post("/notifications/{notification_id}/reponse", response_model=NotificationReponse)
def repondre_notification(
    notification_id: int,
    donnees: ActionNotification,
    user: User = Depends(utilisateur_courant),
    db: Session = Depends(get_db),
):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification introuvable")

    if notification.parcelle_id not in _mes_parcelle_ids(user, db):
        raise HTTPException(status_code=403, detail="Cette notification ne concerne pas vos parcelles")

    if donnees.action not in ("accepter", "refuser"):
        raise HTTPException(status_code=400, detail="action doit être 'accepter' ou 'refuser'")

    notification.statut = StatutNotification.acceptee if donnees.action == "accepter" else StatutNotification.refusee
    notification.repondu_le = datetime.utcnow()

    if donnees.action == "accepter":
        notification.irrigation_demarree_le = datetime.utcnow()
        valeurs_actuelles = lire_dernieres_valeurs(notification.parcelle_id)
        notification.humidite_avant = valeurs_actuelles.get("humidite_sol")

    db.commit()
    db.refresh(notification)
    return notification


@router.get("/irrigations/historique", response_model=List[NotificationReponse])
def historique_irrigations(user: User = Depends(utilisateur_courant), db: Session = Depends(get_db)):
    """Notifications déjà traitées (acceptées ou refusées), avec humidité avant/après si disponible."""
    ids = _mes_parcelle_ids(user, db)
    return (
        db.query(Notification)
        .filter(Notification.parcelle_id.in_(ids))
        .filter(Notification.statut != StatutNotification.en_attente)
        .order_by(Notification.cree_le.desc())
        .limit(20)
        .all()
    )
