"""Vasi / yetkili yakın hesap ayarları ve belge indirme."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import UPLOAD_DIR
from ..database import get_db
from ..deps import audit, get_current_user, require_roles
from ..schemas import GuardianSettingsIn
from .. import services as s

router = APIRouter(prefix="/api", tags=["Vasi ve ortak"])

guardian_only = require_roles(m.ROLE_GUARDIAN)


@router.get("/guardian/relationships")
def my_relationships(user: m.User = Depends(guardian_only), db: Session = Depends(get_db)):
    rels = db.scalars(select(m.GuardianRelationship).where(m.GuardianRelationship.guardian_user_id == user.id)).all()
    return [s.guardian_rel_out(r, user.role) for r in rels]


@router.put("/guardian/relationships/{rel_id}")
def update_relationship(
    rel_id: int,
    body: GuardianSettingsIn,
    request: Request,
    user: m.User = Depends(guardian_only),
    db: Session = Depends(get_db),
):
    """Hesap ayarları: yakınlık durumu ve telefon numarası güncelleme."""
    rel = db.get(m.GuardianRelationship, rel_id)
    if rel is None or rel.guardian_user_id != user.id:
        raise HTTPException(404, "Kayıt bulunamadı.")
    changes = {}
    if body.relation_type and body.relation_type != rel.relation_type:
        changes["yakinlik"] = [rel.relation_type, body.relation_type]
        rel.relation_type = body.relation_type.strip()
    if body.phone and body.phone != user.phone:
        changes["telefon"] = True
        user.phone = body.phone.strip()
    if changes:
        audit(db, user, "vasi_ayar_guncelleme", "guardian_relationship", rel.id, changes, request)
        db.commit()
    return s.guardian_rel_out(rel, user.role)


@router.put("/account/phone")
def update_phone(body: GuardianSettingsIn, request: Request, user: m.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not body.phone:
        raise HTTPException(400, "Telefon numarası giriniz.")
    user.phone = body.phone.strip()
    audit(db, user, "telefon_guncelleme", "user", user.id, None, request)
    db.commit()
    return {"message": "Telefon numaranız güncellendi.", "phone": user.phone}


@router.get("/documents/{doc_id}")
def download_document(doc_id: int, request: Request, user: m.User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.get(m.ApplicationDocument, doc_id)
    if doc is None:
        raise HTTPException(404, "Belge bulunamadı.")
    citizen_id = doc.application.citizen_user_id
    allowed = user.role in (m.ROLE_STAFF, m.ROLE_ADMIN) or user.id == citizen_id
    if not allowed and user.role == m.ROLE_GUARDIAN:
        allowed = db.scalar(
            select(m.GuardianRelationship.id).where(
                m.GuardianRelationship.guardian_user_id == user.id,
                m.GuardianRelationship.citizen_user_id == citizen_id,
                m.GuardianRelationship.status == m.GUARDIAN_ACTIVE,
            )
        ) is not None
    if not allowed:
        raise HTTPException(403, "Bu belgeye erişim yetkiniz yok.")
    path = UPLOAD_DIR / doc.stored_name
    if not path.exists():
        raise HTTPException(404, "Belge dosyası bulunamadı.")
    if user.role in (m.ROLE_STAFF, m.ROLE_ADMIN):
        audit(db, user, "belge_goruntuleme", "application_document", doc.id, None, request)
        db.commit()
    return FileResponse(path, media_type=doc.content_type, filename=doc.original_name)


@router.get("/meta")
def meta():
    """Arayüzün kullandığı sabit etiketler."""
    return {
        "application_statuses": m.APPLICATION_STATUSES,
        "delivery_statuses": m.DELIVERY_STATUSES,
        "guardian_statuses": m.GUARDIAN_STATUSES,
        "support_categories": m.SUPPORT_CATEGORIES,
        "support_providers": m.SUPPORT_PROVIDERS,
        "roles": m.ROLES,
    }
