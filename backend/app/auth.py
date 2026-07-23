import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

SECRET_KEY = os.getenv("JWT_SECRET", "rizia-dev-secret-a-changer-en-production")
ALGORITHM = "HS256"
EXPIRATION_MINUTES = 60 * 12  # 12h, confortable pour une session de travail

securite_bearer = HTTPBearer()


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt()).decode()


def verifier_mot_de_passe(mot_de_passe: str, hash_stocke: str) -> bool:
    return bcrypt.checkpw(mot_de_passe.encode(), hash_stocke.encode())


def creer_token(user: User) -> str:
    expiration = datetime.now(timezone.utc) + timedelta(minutes=EXPIRATION_MINUTES)
    payload = {"sub": str(user.id), "role": user.role.value, "exp": expiration}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def utilisateur_courant(
    identifiants: HTTPAuthorizationCredentials = Depends(securite_bearer),
    db: Session = Depends(get_db),
) -> User:
    erreur = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalide ou expiré")
    try:
        payload = jwt.decode(identifiants.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except (jwt.PyJWTError, TypeError, ValueError):
        raise erreur

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise erreur
    return user


def exiger_admin(user: User = Depends(utilisateur_courant)) -> User:
    if user.role.value != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Réservé aux administrateurs")
    return user
