"""Kimlik doğrulama / yetkilendirme bağımlılıkları ve denetim kaydı yardımcısı."""
import json

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models as m
from .database import get_db
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> m.User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Oturum açmanız gerekiyor.")
    payload = decode_access_token(creds.credentials)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Oturumunuz geçersiz veya süresi dolmuş.")
    user = db.get(m.User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Hesap bulunamadı veya pasif durumda.")
    if user.role != payload.get("role"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Yetkiniz değişti, lütfen yeniden giriş yapın.")
    return user


def require_roles(*roles: str):
    def checker(user: m.User = Depends(get_current_user)) -> m.User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu işlem için yetkiniz yok.")
        return user

    return checker


require_staff = require_roles(m.ROLE_STAFF, m.ROLE_ADMIN)
require_admin = require_roles(m.ROLE_ADMIN)


def resolve_citizen(
    user: m.User, db: Session, citizen_id: int | None
) -> m.User:
    """Vatandaş kendisi için; vasi ise yalnızca 'aktif' yetkisi olan vatandaş için işlem yapabilir."""
    if user.role == m.ROLE_CITIZEN:
        if citizen_id not in (None, user.id):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Yalnızca kendi kayıtlarınıza erişebilirsiniz.")
        return user
    if user.role == m.ROLE_GUARDIAN:
        if citizen_id is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Hangi vatandaş adına işlem yapıldığı belirtilmeli.")
        rel = db.scalar(
            select(m.GuardianRelationship).where(
                m.GuardianRelationship.guardian_user_id == user.id,
                m.GuardianRelationship.citizen_user_id == citizen_id,
                m.GuardianRelationship.status == m.GUARDIAN_ACTIVE,
            )
        )
        if rel is None:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu vatandaşın hesabına erişim yetkiniz yok.")
        citizen = db.get(m.User, citizen_id)
        if citizen is None or not citizen.is_active:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Vatandaş bulunamadı.")
        return citizen
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu ekran vatandaş ve vasiler içindir.")


def client_ip(request: Request | None) -> str | None:
    if request is None or request.client is None:
        return None
    return request.client.host


def audit(
    db: Session,
    user: m.User | None,
    action: str,
    entity: str | None = None,
    entity_id: int | None = None,
    details: dict | str | None = None,
    request: Request | None = None,
) -> None:
    """Denetim kaydı ekler (commit çağıran tarafından yapılır)."""
    if isinstance(details, dict):
        details = json.dumps(details, ensure_ascii=False, default=str)
    db.add(
        m.AuditLog(
            user_id=user.id if user else None,
            role=user.role if user else None,
            action=action,
            entity=entity,
            entity_id=entity_id,
            details=details,
            ip_address=client_ip(request),
        )
    )
