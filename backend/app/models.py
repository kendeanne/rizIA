import enum
from datetime import datetime

from sqlalchemy import Column, Date, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


class Role(str, enum.Enum):
    admin = "admin"
    agriculteur = "agriculteur"


class StatutNotification(str, enum.Enum):
    en_attente = "en_attente"
    acceptee = "acceptee"
    refusee = "refusee"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    nom = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    mot_de_passe_hash = Column(String, nullable=False)
    role = Column(Enum(Role), nullable=False, default=Role.agriculteur)

    parcelles = relationship("Parcelle", back_populates="proprietaire")


class Parcelle(Base):
    __tablename__ = "parcelles"

    id = Column(String, primary_key=True)  # ex: "P001", cohérent avec les topics MQTT
    nom = Column(String, nullable=False)
    stade = Column(String, nullable=False, default="tallage")
    surface_ha = Column(Float, nullable=False)
    humidite_cible = Column(Float, nullable=False, default=55.0)
    proprietaire_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    date_plantation = Column(Date, nullable=True)
    cree_le = Column(DateTime, default=datetime.utcnow)

    proprietaire = relationship("User", back_populates="parcelles")


class HistoriqueStade(Base):
    __tablename__ = "historique_stades"

    id = Column(Integer, primary_key=True)
    parcelle_id = Column(String, ForeignKey("parcelles.id"), nullable=False)
    ancien_stade = Column(String, nullable=True)
    nouveau_stade = Column(String, nullable=False)
    change_le = Column(DateTime, default=datetime.utcnow)

    parcelle = relationship("Parcelle")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    parcelle_id = Column(String, ForeignKey("parcelles.id"), nullable=False)
    volume_m3 = Column(Float, nullable=False)
    duree_min = Column(Float, nullable=False)
    statut = Column(Enum(StatutNotification), nullable=False, default=StatutNotification.en_attente)
    cree_le = Column(DateTime, default=datetime.utcnow)
    repondu_le = Column(DateTime, nullable=True)

    # Suivi de l'effet simulé de l'irrigation, rempli si la notification est acceptée
    irrigation_demarree_le = Column(DateTime, nullable=True)
    humidite_avant = Column(Float, nullable=True)
    humidite_apres = Column(Float, nullable=True)

    parcelle = relationship("Parcelle")
