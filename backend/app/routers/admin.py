"""Yönetici modülü: kullanıcı, hak/destek, cihaz yönetimi, müdahale ve denetim kayıtları."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import models as m
from ..database import get_db
from ..deps import audit, require_admin
from ..schemas import DeviceIn, ResetPasswordIn, StatusUpdateIn, SupportIn, UserCreateIn, UserUpdateIn
from ..security import hash_password, mask_tc, password_problem
from .. import services as s

router = APIRouter(prefix="/api/admin", tags=["Yönetici"])


# ---- Genel bakış ----------------------------------------------------------

@router.get("/overview")
def overview(user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    role_counts = dict(db.execute(select(m.User.role, func.count()).group_by(m.User.role)).all())
    status_counts = dict(db.execute(select(m.Application.status, func.count()).group_by(m.Application.status)).all())
    pending_guardians = db.scalar(
        select(func.count()).select_from(m.GuardianRelationship).where(m.GuardianRelationship.status == m.GUARDIAN_PENDING)
    )
    low_stock = [
        {"device": d.name, "quantity": d.inventory.quantity if d.inventory else 0}
        for d in db.scalars(select(m.Device).where(m.Device.is_active.is_(True)))
        if (d.inventory.quantity if d.inventory else 0) < 3
    ]
    recent = db.scalars(select(m.AuditLog).order_by(m.AuditLog.created_at.desc()).limit(10)).all()
    return {
        "users": {m.ROLES[k]: role_counts.get(k, 0) for k in m.ROLES},
        "applications": {m.APPLICATION_STATUSES[k]: status_counts.get(k, 0) for k in m.APPLICATION_STATUSES},
        "pending_guardians": pending_guardians,
        "low_stock": low_stock,
        "recent_audit": [_audit_out(a) for a in recent],
    }


# ---- Kullanıcılar ---------------------------------------------------------

def _user_out(u: m.User) -> dict:
    out = {
        "id": u.id,
        "tc_no": u.tc_no,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "full_name": u.full_name,
        "phone": u.phone,
        "role": u.role,
        "role_label": m.ROLES[u.role],
        "is_active": u.is_active,
        "created_at": u.created_at,
        "last_login_at": u.last_login_at,
    }
    if u.staff_profile:
        out["title"] = u.staff_profile.title
        out["department"] = u.staff_profile.department
    if u.citizen_profile:
        out["district"] = u.citizen_profile.district
        out["province"] = u.citizen_profile.province
    return out


@router.get("/users")
def list_users(
    role: str | None = None,
    q: str | None = Query(None, max_length=80),
    active: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: m.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(m.User)
    if role:
        stmt = stmt.where(m.User.role == role)
    if active is not None:
        stmt = stmt.where(m.User.is_active.is_(active))
    if q:
        q = q.strip()
        stmt = stmt.where(
            or_(m.User.tc_no == q, func.lower(m.User.first_name + " " + m.User.last_name).contains(q.lower()))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(m.User.role, m.User.first_name).offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [_user_out(u) for u in rows]}


@router.post("/users", status_code=201)
def create_user(body: UserCreateIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    if body.role not in m.ROLES:
        raise HTTPException(400, "Geçersiz rol.")
    if problem := password_problem(body.password):
        raise HTTPException(400, problem)
    if db.scalar(select(m.User.id).where(m.User.tc_no == body.tc_no)):
        raise HTTPException(409, "Bu T.C. kimlik numarası ile kayıtlı kullanıcı var.")
    u = m.User(
        tc_no=body.tc_no, password_hash=hash_password(body.password), role=body.role,
        first_name=body.first_name.strip(), last_name=body.last_name.strip(), phone=body.phone,
    )
    db.add(u)
    db.flush()
    if body.role in (m.ROLE_STAFF, m.ROLE_ADMIN):
        db.add(m.StaffProfile(user_id=u.id, title=body.title, department=body.department, province=body.province))
    if body.role == m.ROLE_CITIZEN:
        db.add(m.CitizenProfile(user_id=u.id, province=body.province, district=body.district))
    audit(db, user, "kullanici_olusturma", "user", u.id, {"rol": body.role, "tc": mask_tc(body.tc_no)}, request)
    db.commit()
    db.refresh(u)
    return _user_out(u)


@router.put("/users/{uid}")
def update_user(uid: int, body: UserUpdateIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(m.User, uid)
    if u is None:
        raise HTTPException(404, "Kullanıcı bulunamadı.")
    if u.id == user.id and body.is_active is False:
        raise HTTPException(400, "Kendi hesabınızı pasifleştiremezsiniz.")
    changed = {}
    for f in ("first_name", "last_name", "phone", "is_active"):
        v = getattr(body, f)
        if v is not None and v != getattr(u, f):
            changed[f] = v if f == "is_active" else True
            setattr(u, f, v)
    if u.role in (m.ROLE_STAFF, m.ROLE_ADMIN):
        sp = u.staff_profile or m.StaffProfile(user_id=u.id)
        if u.staff_profile is None:
            db.add(sp)
        for f in ("title", "department"):
            v = getattr(body, f)
            if v is not None:
                setattr(sp, f, v)
                changed[f] = True
    # Hesap pasifleştirilirse vasi yetkileri de askıya alınır
    if body.is_active is False and u.role == m.ROLE_GUARDIAN:
        for r in db.scalars(select(m.GuardianRelationship).where(m.GuardianRelationship.guardian_user_id == u.id, m.GuardianRelationship.status == m.GUARDIAN_ACTIVE)):
            r.status = m.GUARDIAN_REVOKED
            r.note = "Vasi hesabı yönetici tarafından pasifleştirildi."
    audit(db, user, "kullanici_guncelleme", "user", u.id, changed, request)
    db.commit()
    return _user_out(u)


@router.post("/users/{uid}/reset-password")
def reset_password(uid: int, body: ResetPasswordIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(m.User, uid)
    if u is None:
        raise HTTPException(404, "Kullanıcı bulunamadı.")
    if problem := password_problem(body.new_password):
        raise HTTPException(400, problem)
    u.password_hash = hash_password(body.new_password)
    audit(db, user, "sifre_sifirlama", "user", u.id, None, request)
    db.commit()
    return {"message": f"{u.full_name} için şifre sıfırlandı."}


# ---- Hak ve destekler -----------------------------------------------------

@router.get("/supports")
def list_supports(user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    out = []
    for x in db.scalars(select(m.RightSupport).order_by(m.RightSupport.name)):
        item = s.support_out(x)
        item["application_count"] = db.scalar(select(func.count()).select_from(m.Application).where(m.Application.support_id == x.id))
        out.append(item)
    return s.sort_supports(out)


def _validate_support(body: SupportIn, db: Session):
    if body.category not in m.SUPPORT_CATEGORIES:
        raise HTTPException(400, "Geçersiz kategori.")
    if body.provider not in m.SUPPORT_PROVIDERS:
        raise HTTPException(400, "Geçersiz kurum.")
    if body.category == "medikal" and body.provider == "izmir" and not body.device_id:
        raise HTTPException(400, "Medikal malzeme desteği için bir malzeme seçilmelidir.")
    if body.device_id and db.get(m.Device, body.device_id) is None:
        raise HTTPException(400, "Seçilen cihaz bulunamadı.")
    if body.required_remark and body.required_remark not in m.REPORT_REMARKS:
        raise HTTPException(400, "Geçersiz rapor ibaresi.")


@router.post("/supports", status_code=201)
def create_support(body: SupportIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    _validate_support(body, db)
    data = body.model_dump()
    if body.category != "medikal":
        data["device_id"] = None
    x = m.RightSupport(**data)
    db.add(x)
    db.flush()
    audit(db, user, "destek_ekleme", "right_support", x.id, {"ad": x.name}, request)
    db.commit()
    db.refresh(x)
    return s.support_out(x)


@router.put("/supports/{sid}")
def update_support(sid: int, body: SupportIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    x = db.get(m.RightSupport, sid)
    if x is None:
        raise HTTPException(404, "Destek bulunamadı.")
    _validate_support(body, db)
    data = body.model_dump()
    if body.category != "medikal":
        data["device_id"] = None
    for k, v in data.items():
        setattr(x, k, v)
    audit(db, user, "destek_guncelleme", "right_support", x.id, {"ad": x.name}, request)
    db.commit()
    db.refresh(x)
    return s.support_out(x)


@router.delete("/supports/{sid}")
def delete_support(sid: int, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    """Başvurusu olan destekler silinmez, pasife alınır (geçmiş kayıtlar korunur)."""
    x = db.get(m.RightSupport, sid)
    if x is None:
        raise HTTPException(404, "Destek bulunamadı.")
    used = db.scalar(select(func.count()).select_from(m.Application).where(m.Application.support_id == x.id))
    if used:
        x.is_active = False
        msg = "Bu desteğe ait başvurular olduğu için kayıt silinmedi, pasife alındı."
        audit(db, user, "destek_pasiflestirme", "right_support", x.id, {"ad": x.name}, request)
    else:
        db.delete(x)
        msg = "Destek kaldırıldı."
        audit(db, user, "destek_silme", "right_support", sid, {"ad": x.name}, request)
    db.commit()
    return {"message": msg}


# ---- Cihazlar -------------------------------------------------------------

@router.post("/devices", status_code=201)
def create_device(body: DeviceIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    d = m.Device(**body.model_dump())
    db.add(d)
    db.flush()
    db.add(m.Inventory(device_id=d.id, quantity=0))
    audit(db, user, "cihaz_ekleme", "device", d.id, {"ad": d.name}, request)
    db.commit()
    return {"id": d.id, "name": d.name}


@router.put("/devices/{did}")
def update_device(did: int, body: DeviceIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    d = db.get(m.Device, did)
    if d is None:
        raise HTTPException(404, "Cihaz bulunamadı.")
    for k, v in body.model_dump().items():
        setattr(d, k, v)
    audit(db, user, "cihaz_guncelleme", "device", d.id, {"ad": d.name}, request)
    db.commit()
    return {"id": d.id, "name": d.name}


# ---- Başvuru müdahalesi ---------------------------------------------------

@router.post("/applications/{app_id}/override")
def override_status(app_id: int, body: StatusUpdateIn, request: Request, user: m.User = Depends(require_admin), db: Session = Depends(get_db)):
    """Yönetici, durum geçiş kurallarının dışında da müdahale edebilir. Açıklama zorunludur."""
    app = db.get(m.Application, app_id)
    if app is None:
        raise HTTPException(404, "Başvuru bulunamadı.")
    if not (body.note or "").strip():
        raise HTTPException(400, "Yönetici müdahalelerinde açıklama zorunludur.")
    old = app.status
    s.change_status(db, app, body.status, "[Yönetici müdahalesi] " + body.note.strip(), user, admin_override=True)
    audit(db, user, "yonetici_mudahalesi", "application", app.id, {"eski": old, "yeni": body.status, "aciklama": body.note}, request)
    db.commit()
    db.refresh(app)
    out = s.application_out(app, False, detail=True, db=db)
    out["allowed_next"] = sorted(s.ALLOWED_TRANSITIONS.get(app.status, set()))
    return out


# ---- Denetim kayıtları ----------------------------------------------------

def _audit_out(a: m.AuditLog) -> dict:
    return {
        "id": a.id,
        "created_at": a.created_at,
        "user": a.user.full_name if a.user else None,
        "role": m.ROLES.get(a.role or "", a.role),
        "action": a.action,
        "entity": a.entity,
        "entity_id": a.entity_id,
        "details": a.details,
        "ip_address": a.ip_address,
    }


@router.get("/audit-logs")
def audit_logs(
    action: str | None = None,
    role: str | None = None,
    user_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user: m.User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(m.AuditLog)
    if action:
        stmt = stmt.where(m.AuditLog.action == action)
    if role:
        stmt = stmt.where(m.AuditLog.role == role)
    if user_id:
        stmt = stmt.where(m.AuditLog.user_id == user_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(m.AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    actions = [r for (r,) in db.execute(select(m.AuditLog.action).distinct().order_by(m.AuditLog.action)).all()]
    return {"total": total, "page": page, "page_size": page_size, "actions": actions, "items": [_audit_out(a) for a in rows]}
