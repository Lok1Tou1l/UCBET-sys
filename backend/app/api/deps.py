from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.roles import normalize_role
from app.db.db import get_db
from app.models.user import User
from app.repositories import user_repository

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    payload = decode_access_token(creds.credentials)
    if not payload or not str(payload.get("sub", "")).isdigit():
        raise unauthorized
    user = user_repository.get_by_id(db, int(payload["sub"]))
    if user is None or not user.is_active:
        raise unauthorized
    return user


def require_roles(*allowed: str):
    allowed_roles = {normalize_role(role) for role in allowed}

    def checker(user: User = Depends(get_current_user)) -> User:
        if normalize_role(user.role) not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Forbidden")
        return user

    return checker