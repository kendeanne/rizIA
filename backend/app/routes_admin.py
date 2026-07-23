import csv
import io
from datetime import date
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .auth import exiger_admin, hacher_mot_de_passe
from .culture import HUMIDITE_CIBLE_PAR_STADE, ORDRE_STADES, annoter_parcelle
from .database import get_db
from .models import HistoriqueStade, Notification, Parcelle, Role, StatutNotification, User
from .schemas import (
    ChangementStade,
    HistoriqueStadeReponse,
    ParcelleCreation,
    ParcelleReponse,
    StatistiquesTableauBord,
    UtilisateurCreation,
    UtilisateurReponse,
)

router = APIRouter(prefix="/admin", tags=["administration"], dependencies=[Depends(exiger_admin)])


@router.get("/stades")
def lister_stades():
    """Référentiel des stades culturaux et de leur humidité cible par défaut, pour préremplir le formulaire."""
    return {"ordre": ORDRE_STADES, "humidite_cible_par_defaut": HUMIDITE_CIBLE_PAR_STADE}


# --- Utilisateurs ---

@router.get("/utilisateurs", response_model=List[UtilisateurReponse])
def lister_utilisateurs(db: Session = Depends(get_db)):
    return db.query(User).all()


@router.post("/utilisateurs", response_model=UtilisateurReponse, status_code=status.HTTP_201_CREATED)
def creer_utilisateur(donnees: UtilisateurCreation, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == donnees.email).first():
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")

    if donnees.role not in ("admin", "agriculteur"):
        raise HTTPException(status_code=400, detail="role doit être 'admin' ou 'agriculteur'")

    user = User(
        nom=donnees.nom,
        email=donnees.email,
        mot_de_passe_hash=hacher_mot_de_passe(donnees.mot_de_passe),
        role=Role(donnees.role),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/utilisateurs/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_utilisateur(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    db.delete(user)
    db.commit()


# --- Parcelles ---

@router.get("/parcelles", response_model=List[ParcelleReponse])
def lister_parcelles(db: Session = Depends(get_db)):
    return [annoter_parcelle(p) for p in db.query(Parcelle).all()]


@router.post("/parcelles", response_model=ParcelleReponse, status_code=status.HTTP_201_CREATED)
def creer_parcelle(donnees: ParcelleCreation, db: Session = Depends(get_db)):
    if db.query(Parcelle).filter(Parcelle.id == donnees.id).first():
        raise HTTPException(status_code=400, detail="Cet identifiant de parcelle existe déjà")

    valeurs = donnees.model_dump()
    if valeurs.get("date_plantation") is None:
        valeurs["date_plantation"] = date.today()

    parcelle = Parcelle(**valeurs)
    db.add(parcelle)
    db.commit()
    db.refresh(parcelle)

    # premier historique, pour que la timeline commence dès la création
    db.add(HistoriqueStade(parcelle_id=parcelle.id, ancien_stade=None, nouveau_stade=parcelle.stade))
    db.commit()

    return annoter_parcelle(parcelle)


@router.patch("/parcelles/{parcelle_id}/stade", response_model=ParcelleReponse)
def changer_stade(parcelle_id: str, donnees: ChangementStade, db: Session = Depends(get_db)):
    """
    Changement de stade -- toujours une confirmation humaine (jamais automatique),
    voir /parcelles/{id} pour la suggestion indicative basée sur la date de plantation.
    """
    parcelle = db.query(Parcelle).filter(Parcelle.id == parcelle_id).first()
    if parcelle is None:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")

    if donnees.nouveau_stade not in ORDRE_STADES:
        raise HTTPException(status_code=400, detail=f"stade doit être l'un de {ORDRE_STADES}")

    ancien = parcelle.stade
    parcelle.stade = donnees.nouveau_stade
    db.add(HistoriqueStade(parcelle_id=parcelle_id, ancien_stade=ancien, nouveau_stade=donnees.nouveau_stade))
    db.commit()
    db.refresh(parcelle)
    return annoter_parcelle(parcelle)


@router.get("/parcelles/{parcelle_id}/historique-stades", response_model=List[HistoriqueStadeReponse])
def historique_stades(parcelle_id: str, db: Session = Depends(get_db)):
    return (
        db.query(HistoriqueStade)
        .filter(HistoriqueStade.parcelle_id == parcelle_id)
        .order_by(HistoriqueStade.change_le.desc())
        .all()
    )


@router.delete("/parcelles/{parcelle_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_parcelle(parcelle_id: str, db: Session = Depends(get_db)):
    parcelle = db.query(Parcelle).filter(Parcelle.id == parcelle_id).first()
    if parcelle is None:
        raise HTTPException(status_code=404, detail="Parcelle introuvable")

    # On supprime d'abord l'historique lié (notifications, changements de stade),
    # sinon PostgreSQL refuse la suppression à cause des clés étrangères.
    db.query(Notification).filter(Notification.parcelle_id == parcelle_id).delete()
    db.query(HistoriqueStade).filter(HistoriqueStade.parcelle_id == parcelle_id).delete()
    db.delete(parcelle)
    db.commit()


# --- Notifications (utile pour tester sans attendre le créneau horaire du scheduler) ---

@router.post("/notifications/verifier-maintenant")
def declencher_verification_manuelle():
    from .scheduler import verifier_predictions
    verifier_predictions()
    return {"detail": "Vérification effectuée -- consultez /me/notifications côté agriculteur"}


# --- Tableau de bord ---

@router.get("/tableau-de-bord", response_model=StatistiquesTableauBord)
def tableau_de_bord(db: Session = Depends(get_db)):
    parcelles = db.query(Parcelle).all()
    repartition = {"tallage": 0, "montaison": 0, "floraison": 0}
    for p in parcelles:
        repartition[p.stade] = repartition.get(p.stade, 0) + 1

    return StatistiquesTableauBord(
        total_utilisateurs=db.query(User).count(),
        total_agriculteurs=db.query(User).filter(User.role == Role.agriculteur).count(),
        total_parcelles=len(parcelles),
        notifications_en_attente=db.query(Notification).filter(Notification.statut == StatutNotification.en_attente).count(),
        notifications_acceptees=db.query(Notification).filter(Notification.statut == StatutNotification.acceptee).count(),
        notifications_refusees=db.query(Notification).filter(Notification.statut == StatutNotification.refusee).count(),
        repartition_stades=repartition,
    )


@router.get("/rapport.csv")
def generer_rapport_csv(db: Session = Depends(get_db)):
    """Export CSV du système : parcelles, propriétaires, stades, historique récent d'irrigation."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    writer.writerow(["-- Parcelles --"])
    writer.writerow(["id", "nom", "stade", "surface_ha", "date_plantation", "proprietaire", "cree_le"])
    for p in db.query(Parcelle).all():
        proprietaire = p.proprietaire.nom if p.proprietaire else ""
        writer.writerow([p.id, p.nom, p.stade, p.surface_ha, p.date_plantation, proprietaire, p.cree_le])

    writer.writerow([])
    writer.writerow(["-- Notifications d'irrigation --"])
    writer.writerow([
        "parcelle_id", "volume_m3", "duree_min", "debit_m3_h", "statut", "cree_le", "repondu_le",
        "irrigation_demarree_le", "humidite_avant", "humidite_apres",
    ])
    for n in db.query(Notification).order_by(Notification.cree_le.desc()).all():
        debit = round(n.volume_m3 / (n.duree_min / 60), 2) if n.duree_min else ""
        writer.writerow([
            n.parcelle_id, n.volume_m3, n.duree_min, debit, n.statut.value, n.cree_le, n.repondu_le,
            n.irrigation_demarree_le, n.humidite_avant, n.humidite_apres,
        ])

    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rapport_rizia.csv"},
    )
