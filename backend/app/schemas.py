from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class UtilisateurCreation(BaseModel):
    nom: str
    email: EmailStr
    mot_de_passe: str
    role: str = "agriculteur"  # "admin" ou "agriculteur"


class UtilisateurReponse(BaseModel):
    id: int
    nom: str
    email: str
    role: str

    class Config:
        from_attributes = True


class Connexion(BaseModel):
    email: EmailStr
    mot_de_passe: str


class Jeton(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ParcelleCreation(BaseModel):
    id: str
    nom: str
    stade: str = "tallage"
    surface_ha: float
    humidite_cible: float = 55.0
    proprietaire_id: Optional[int] = None
    date_plantation: Optional[date] = None


class ParcelleReponse(BaseModel):
    id: str
    nom: str
    stade: str
    surface_ha: float
    humidite_cible: float
    proprietaire_id: Optional[int]
    date_plantation: Optional[date]
    cree_le: datetime
    stade_suggere: Optional[str] = None
    jours_depuis_plantation: Optional[int] = None

    class Config:
        from_attributes = True


class ChangementStade(BaseModel):
    nouveau_stade: str


class HistoriqueStadeReponse(BaseModel):
    id: int
    parcelle_id: str
    ancien_stade: Optional[str]
    nouveau_stade: str
    change_le: datetime

    class Config:
        from_attributes = True


class StatistiquesTableauBord(BaseModel):
    total_utilisateurs: int
    total_agriculteurs: int
    total_parcelles: int
    notifications_en_attente: int
    notifications_acceptees: int
    notifications_refusees: int
    repartition_stades: dict


class NotificationReponse(BaseModel):
    id: int
    parcelle_id: str
    volume_m3: float
    duree_min: float
    statut: str
    cree_le: datetime
    irrigation_demarree_le: Optional[datetime] = None
    humidite_avant: Optional[float] = None
    humidite_apres: Optional[float] = None

    class Config:
        from_attributes = True


class ActionNotification(BaseModel):
    action: str  # "accepter" ou "refuser"
