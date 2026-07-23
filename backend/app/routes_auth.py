from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .auth import creer_token, verifier_mot_de_passe
from .database import get_db
from .models import User
from .schemas import Connexion, Jeton

router = APIRouter(prefix="/auth", tags=["authentification"])


@router.post("/login", response_model=Jeton)
def login(donnees: Connexion, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == donnees.email).first()

    if user is None or not verifier_mot_de_passe(donnees.mot_de_passe, user.mot_de_passe_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email ou mot de passe incorrect")

    return Jeton(access_token=creer_token(user))
