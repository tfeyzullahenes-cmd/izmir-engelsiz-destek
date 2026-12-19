from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import LOCKOUT_MINUTES, MAX_LOGIN_ATTEMPTS
from ..database import get_db
from ..deps import audit, get_current_user
from ..schemas import ChangePasswordIn, LoginIn, RegisterIn
from ..security import create_access_token, hash_password, password_problem, verify_password

router = APIRouter(prefix="/api/auth", tags=["Kimlik doğrulama"])

# Basit bellek içi kaba kuvvet koruması (tek süreçli kurulum için)
_failed: dict[str, list[datetime]] = {}


def _is_locked(tc: str) -> bool:
    cutoff = datetime.now() - timedelta(minutes=LOCKOUT_MINUTES)
    attempts = [t for t in _failed.get(tc, []) if t > cutoff]
    _failed[tc] = attempts
    return len(attempts) >= MAX_LOGIN_ATTEMPTS


def _me_payload(user: m.User, db: Session) -> dict:
    out = {
        "id": user.id,
        "tc_no": user.tc_no,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role,
        "role_label": m.ROLES[user.role],
    }
    if user.role == m.ROLE_GUARDIAN:
        rels = db.scalars(
            select(m.GuardianRelationship).where(m.GuardianRelationship.guardian_user_id == user.id)
        ).all()
        out["wards"] = [
            {
                "relationship_id": r.id,
                "citizen_id": r.citizen_user_id,
                "full_name": r.citizen.full_name,
                "relation_type": r.relation_type,
                "status": r.status,
                "status_label": m.GUARDIAN_STATUSES[r.status],
            }
            for r in rels
        ]
    if user.staff_profile:
        out["title"] = user.staff_profile.title
        out["department"] = user.staff_profile.department
    return out


@router.post("/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    tc = body.tc_no.strip()
    if _is_locked(tc):
        raise HTTPException(429, f"Çok fazla hatalı deneme. Lütfen {LOCKOUT_MINUTES} dakika sonra tekrar deneyin.")
    user = db.scalar(select(m.User).where(m.User.tc_no == tc))
    if user is None or not verify_password(body.password, user.password_hash):
        _failed.setdefault(tc, []).append(datetime.now())
        audit(db, user, "giris_basarisiz", "user", user.id if user else None, {"tc": tc[:3] + "***"}, request)
        db.commit()
        raise HTTPException(401, "T.C. kimlik numarası veya şifre hatalı.")
    if not user.is_active:
        raise HTTPException(403, "Hesabınız pasif durumdadır. Lütfen kurumla iletişime geçin.")
    _failed.pop(tc, None)
    user.last_login_at = datetime.now()
    audit(db, user, "giris", "user", user.id, None, request)
    db.commit()
    return {"access_token": create_access_token(user.id, user.role), "token_type": "bearer", "user": _me_payload(user, db)}


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if problem := password_problem(body.password):
        raise HTTPException(400, problem)
    if db.scalar(select(m.User.id).where(m.User.tc_no == body.tc_no)):
        raise HTTPException(409, "Bu T.C. kimlik numarası ile kayıtlı bir hesap zaten var.")
    if body.report_end_date and body.report_end_date < body.report_start_date:
        raise HTTPException(400, "Rapor bitiş tarihi başlangıç tarihinden önce olamaz.")
    user = m.User(
        tc_no=body.tc_no,
        password_hash=hash_password(body.password),
        role=m.ROLE_CITIZEN,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        phone=body.phone.strip(),
    )
    db.add(user)
    db.flush()
    db.add(
        m.CitizenProfile(
            user_id=user.id,
            birth_date=body.birth_date,
            disability_type=body.disability_type,
            disability_rate=body.disability_rate,
            province=body.province,
            district=body.district,
            household_income=body.household_income,
            has_health_insurance=body.has_health_insurance,
        )
    )
    db.add(
        m.DisabilityReport(
            citizen_user_id=user.id,
            disability_rate=body.disability_rate,
            start_date=body.report_start_date,
            end_date=body.report_end_date,
            description="Kayıt sırasında vatandaş tarafından beyan edildi.",
        )
    )
    audit(db, user, "kayit", "user", user.id, None, request)
    db.commit()
    return {"access_token": create_access_token(user.id, user.role), "token_type": "bearer", "user": _me_payload(user, db)}


@router.get("/me")
def me(user: m.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _me_payload(user, db)


@router.post("/change-password")
def change_password(
    body: ChangePasswordIn,
    request: Request,
    user: m.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Mevcut şifre hatalı.")
    if problem := password_problem(body.new_password):
        raise HTTPException(400, problem)
    user.password_hash = hash_password(body.new_password)
    audit(db, user, "sifre_degistirme", "user", user.id, None, request)
    db.commit()
    return {"message": "Şifreniz güncellendi."}


@router.post("/logout")
def logout(request: Request, user: m.User = Depends(get_current_user), db: Session = Depends(get_db)):
    audit(db, user, "cikis", "user", user.id, None, request)
    db.commit()
    return {"message": "Çıkış yapıldı."}
