"""Personel modülü: başvuru değerlendirme, vatandaş kayıtları, vasi doğrulama, cihaz/stok/teslimat.
Yönetici (admin) de tüm bu uç noktalara erişebilir."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import models as m
from ..database import get_db
from ..deps import audit, require_staff
from ..schemas import (
    CitizenAdminUpdateIn, ClinicCheckIn, DeliveryStartIn, DeliveryUpdateIn, GuardianCreateIn,
    GuardianDecisionIn, ReportIn, StatusUpdateIn, StockAdjustIn,
)
from ..security import hash_password, mask_tc, password_problem
from .. import services as s

router = APIRouter(prefix="/api/staff", tags=["Personel"])


# ---- Filtre seçenekleri ---------------------------------------------------

@router.get("/options")
def options(user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    locs = db.execute(
        select(m.CitizenProfile.province, m.CitizenProfile.district)
        .where(m.CitizenProfile.district.is_not(None))
        .distinct()
        .order_by(m.CitizenProfile.province, m.CitizenProfile.district)
    ).all()
    provinces: dict[str, list[str]] = {}
    for prov, dist in locs:
        provinces.setdefault(prov or "-", []).append(dist)
    supports = db.scalars(select(m.RightSupport).order_by(m.RightSupport.name)).all()
    return {
        "provinces": provinces,
        "supports": [{"id": x.id, "name": x.name, "category": x.category} for x in supports],
        "statuses": m.APPLICATION_STATUSES,
        "support_categories": m.SUPPORT_CATEGORIES,
        "support_providers": m.SUPPORT_PROVIDERS,
    }


# ---- Başvurular -----------------------------------------------------------

@router.get("/applications")
def list_applications(
    status: str | None = None,
    province: str | None = None,
    district: str | None = None,
    support_id: int | None = None,
    q: str | None = Query(None, max_length=80),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: m.User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    stmt = (
        select(m.Application)
        .join(m.User, m.User.id == m.Application.citizen_user_id)
        .join(m.CitizenProfile, m.CitizenProfile.user_id == m.User.id, isouter=True)
    )
    if status:
        stmt = stmt.where(m.Application.status == status)
    if province:
        stmt = stmt.where(m.CitizenProfile.province == province)
    if district:
        stmt = stmt.where(m.CitizenProfile.district == district)
    if support_id:
        stmt = stmt.where(m.Application.support_id == support_id)
    if q:
        q = q.strip()
        conds = [
            func.lower(m.User.first_name + " " + m.User.last_name).contains(q.lower()),
        ]
        if q.isdigit():
            conds.append(m.User.tc_no == q if len(q) == 11 else m.Application.id == int(q))
        stmt = stmt.where(or_(*conds))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.order_by(m.Application.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [s.application_out(a, False) for a in rows]}


def _get_app(db: Session, app_id: int) -> m.Application:
    app = db.get(m.Application, app_id)
    if app is None:
        raise HTTPException(404, "Başvuru bulunamadı.")
    return app


@router.get("/applications/{app_id}")
def get_application(app_id: int, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    app = _get_app(db, app_id)
    audit(db, user, "basvuru_goruntuleme", "application", app.id, None, request)
    db.commit()
    out = s.application_out(app, False, detail=True, db=db)
    out["allowed_next"] = sorted(s.ALLOWED_TRANSITIONS.get(app.status, set()))
    return out


@router.post("/applications/{app_id}/status")
def update_status(
    app_id: int, body: StatusUpdateIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    app = _get_app(db, app_id)
    old = app.status
    s.change_status(db, app, body.status, body.note, user)
    audit(db, user, "basvuru_durum_degisikligi", "application", app.id, {"eski": old, "yeni": body.status, "aciklama": body.note}, request)
    db.commit()
    db.refresh(app)
    out = s.application_out(app, False, detail=True, db=db)
    out["allowed_next"] = sorted(s.ALLOWED_TRANSITIONS.get(app.status, set()))
    return out


# ---- Cihaz teslimat -------------------------------------------------------

@router.post("/applications/{app_id}/delivery", status_code=201)
def start_delivery(
    app_id: int, body: DeliveryStartIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    app = _get_app(db, app_id)
    if app.support.device_id is None:
        raise HTTPException(400, "Bu başvuru bir cihaz desteği değildir.")
    if app.status != m.STATUS_APPROVED:
        raise HTTPException(400, "Teslimat süreci yalnızca onaylanmış başvurular için başlatılabilir.")
    if app.delivery is not None:
        raise HTTPException(409, "Bu başvuru için teslimat süreci zaten başlatılmış.")
    device = app.support.device
    inv = device.inventory
    if inv is None or inv.quantity < 1:
        raise HTTPException(409, f"'{device.name}' için stokta ürün yok. Temin edildikten sonra tekrar deneyin.")
    inv.quantity -= 1
    delivery = m.DeviceDelivery(application_id=app.id, device_id=device.id, updated_by=user.id)
    db.add(delivery)
    db.flush()
    audit(db, user, "teslimat_baslatma", "device_delivery", delivery.id, {"basvuru": app.id, "cihaz": device.name, "not": body.note}, request)
    db.commit()
    db.refresh(app)
    return s.application_out(app, False, detail=True, db=db)


@router.get("/deliveries")
def list_deliveries(status: str | None = None, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    stmt = select(m.DeviceDelivery).order_by(m.DeviceDelivery.created_at.desc())
    if status:
        stmt = stmt.where(m.DeviceDelivery.status == status)
    out = []
    for d in db.scalars(stmt):
        item = s.delivery_out(d)
        item["application_id"] = d.application_id
        item["citizen_name"] = d.application.citizen.full_name
        p = d.application.citizen.citizen_profile
        item["district"] = p.district if p else None
        out.append(item)
    return out


@router.put("/deliveries/{delivery_id}")
def update_delivery(
    delivery_id: int, body: DeliveryUpdateIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    d = db.get(m.DeviceDelivery, delivery_id)
    if d is None:
        raise HTTPException(404, "Teslimat kaydı bulunamadı.")
    if body.status not in m.DELIVERY_STATUSES:
        raise HTTPException(400, "Geçersiz teslimat durumu.")
    if d.status == m.DELIVERY_DELIVERED:
        raise HTTPException(400, "Teslim edilmiş kayıt değiştirilemez.")
    if body.cargo_company is not None:
        d.cargo_company = body.cargo_company.strip() or None
    if body.tracking_no is not None:
        d.tracking_no = body.tracking_no.strip() or None
    if body.status == m.DELIVERY_SHIPPED:
        if not d.cargo_company or not d.tracking_no:
            raise HTTPException(400, "Kargoya verildi durumu için kargo firması ve takip numarası zorunludur.")
        d.shipped_at = d.shipped_at or datetime.now()
    if body.status == m.DELIVERY_DELIVERED:
        d.shipped_at = d.shipped_at or datetime.now()
        d.delivered_at = datetime.now()
    d.status = body.status
    d.updated_by = user.id
    audit(db, user, "teslimat_guncelleme", "device_delivery", d.id, {"durum": body.status, "takip": d.tracking_no}, request)
    db.commit()
    item = s.delivery_out(d)
    item["application_id"] = d.application_id
    return item


@router.get("/devices")
def list_devices(user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    out = []
    for d in db.scalars(select(m.Device).order_by(m.Device.name)):
        out.append(
            {
                "id": d.id,
                "name": d.name,
                "device_type": d.device_type,
                "description": d.description,
                "is_active": d.is_active,
                "quantity": d.inventory.quantity if d.inventory else 0,
                "warehouse": d.inventory.warehouse if d.inventory else None,
                "pending_deliveries": db.scalar(
                    select(func.count(m.DeviceDelivery.id)).where(
                        m.DeviceDelivery.device_id == d.id, m.DeviceDelivery.status != m.DELIVERY_DELIVERED
                    )
                ),
            }
        )
    return out


@router.post("/devices/{device_id}/stock")
def adjust_stock(
    device_id: int, body: StockAdjustIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    d = db.get(m.Device, device_id)
    if d is None:
        raise HTTPException(404, "Cihaz bulunamadı.")
    inv = d.inventory
    if inv is None:
        inv = m.Inventory(device_id=d.id, quantity=0)
        db.add(inv)
    if inv.quantity + body.change < 0:
        raise HTTPException(400, "Stok miktarı negatif olamaz.")
    inv.quantity += body.change
    audit(db, user, "stok_guncelleme", "device", d.id, {"degisim": body.change, "neden": body.reason, "yeni": inv.quantity}, request)
    db.commit()
    return {"id": d.id, "quantity": inv.quantity}


# ---- Vatandaş kayıtları ---------------------------------------------------

@router.get("/citizens")
def search_citizens(
    q: str | None = Query(None, max_length=80),
    district: str | None = None,
    user: m.User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    stmt = select(m.User).where(m.User.role == m.ROLE_CITIZEN).join(m.CitizenProfile, isouter=True)
    if q:
        q = q.strip()
        if q.isdigit():
            stmt = stmt.where(m.User.tc_no == q)
        else:
            stmt = stmt.where(func.lower(m.User.first_name + " " + m.User.last_name).contains(q.lower()))
    if district:
        stmt = stmt.where(m.CitizenProfile.district == district)
    rows = db.scalars(stmt.order_by(m.User.first_name).limit(100)).all()
    return [s.citizen_profile_out(u, db, mask=True) for u in rows]


def _get_citizen(db: Session, cid: int) -> m.User:
    u = db.get(m.User, cid)
    if u is None or u.role != m.ROLE_CITIZEN:
        raise HTTPException(404, "Vatandaş bulunamadı.")
    return u


@router.get("/citizens/{cid}")
def citizen_detail(cid: int, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    u = _get_citizen(db, cid)
    audit(db, user, "vatandas_kaydi_goruntuleme", "citizen", u.id, None, request)
    db.commit()
    reps = db.scalars(select(m.DisabilityReport).where(m.DisabilityReport.citizen_user_id == u.id).order_by(m.DisabilityReport.start_date.desc())).all()
    checks = db.scalars(select(m.ClinicCheck).where(m.ClinicCheck.citizen_user_id == u.id).order_by(m.ClinicCheck.check_date.desc())).all()
    apps = db.scalars(select(m.Application).where(m.Application.citizen_user_id == u.id).order_by(m.Application.created_at.desc())).all()
    rels = db.scalars(select(m.GuardianRelationship).where(m.GuardianRelationship.citizen_user_id == u.id)).all()
    return {
        "profile": s.citizen_profile_out(u, db),
        "reports": [s.report_out(r) for r in reps],
        "clinic_checks": [s.clinic_out(c) for c in checks],
        "applications": [s.application_out(a, False) for a in apps],
        "guardians": [s.guardian_rel_out(r, user.role) for r in rels],
    }


@router.put("/citizens/{cid}")
def update_citizen(
    cid: int, body: CitizenAdminUpdateIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    u = _get_citizen(db, cid)
    p = u.citizen_profile or m.CitizenProfile(user_id=u.id)
    if u.citizen_profile is None:
        db.add(p)
    changed = []
    for f in ("first_name", "last_name", "phone"):
        v = getattr(body, f)
        if v is not None and v != getattr(u, f):
            setattr(u, f, v.strip())
            changed.append(f)
    for f in ("birth_date", "disability_type", "disability_rate", "province", "district", "household_income", "has_health_insurance"):
        v = getattr(body, f)
        if v is not None and v != getattr(p, f):
            setattr(p, f, v)
            changed.append(f)
    audit(db, user, "vatandas_profil_duzenleme", "citizen", u.id, {"alanlar": changed}, request)
    db.commit()
    return s.citizen_profile_out(u, db)


@router.post("/citizens/{cid}/reports", status_code=201)
def add_report(cid: int, body: ReportIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    u = _get_citizen(db, cid)
    if body.end_date and body.end_date < body.start_date:
        raise HTTPException(400, "Bitiş tarihi başlangıç tarihinden önce olamaz.")
    data = body.model_dump()
    data["remarks"] = ",".join(k for k in (data.pop("remarks") or []) if k in m.REPORT_REMARKS) or None
    r = m.DisabilityReport(citizen_user_id=u.id, **data)
    db.add(r)
    if body.disability_rate is not None and u.citizen_profile:
        u.citizen_profile.disability_rate = body.disability_rate
    db.flush()
    audit(db, user, "rapor_ekleme", "disability_report", r.id, {"vatandas": u.id}, request)
    db.commit()
    return s.report_out(r)


@router.post("/citizens/{cid}/clinic-checks", status_code=201)
def add_clinic_check(cid: int, body: ClinicCheckIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    u = _get_citizen(db, cid)
    c = m.ClinicCheck(citizen_user_id=u.id, **body.model_dump())
    db.add(c)
    db.flush()
    audit(db, user, "klinik_kontrol_ekleme", "clinic_check", c.id, {"vatandas": u.id}, request)
    db.commit()
    return s.clinic_out(c)


# ---- Vasi / yetkili yakın doğrulama ---------------------------------------

@router.get("/guardians")
def list_guardian_relationships(status: str | None = None, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    stmt = select(m.GuardianRelationship).order_by(m.GuardianRelationship.created_at.desc())
    if status:
        stmt = stmt.where(m.GuardianRelationship.status == status)
    return [s.guardian_rel_out(r, user.role) for r in db.scalars(stmt)]


@router.post("/guardians", status_code=201)
def create_guardian(body: GuardianCreateIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)):
    """Belgeleri kurumda incelenen vasi için hesap açar (gerekirse) ve ilişkiyi doğrulanmış olarak kaydeder."""
    citizen = _get_citizen(db, body.citizen_user_id)
    g = db.scalar(select(m.User).where(m.User.tc_no == body.tc_no))
    if g is None:
        if not body.password:
            raise HTTPException(400, "Yeni vasi hesabı için geçici şifre belirleyiniz.")
        if problem := password_problem(body.password):
            raise HTTPException(400, problem)
        g = m.User(
            tc_no=body.tc_no, password_hash=hash_password(body.password), role=m.ROLE_GUARDIAN,
            first_name=body.first_name.strip(), last_name=body.last_name.strip(), phone=body.phone,
        )
        db.add(g)
        db.flush()
        audit(db, user, "vasi_hesabi_olusturma", "user", g.id, None, request)
    elif g.role != m.ROLE_GUARDIAN:
        raise HTTPException(409, "Bu T.C. kimlik numarası başka bir rolde kayıtlı.")
    if g.id == citizen.id:
        raise HTTPException(400, "Kişi kendisinin vasisi olamaz.")
    rel = db.scalar(
        select(m.GuardianRelationship).where(
            m.GuardianRelationship.guardian_user_id == g.id, m.GuardianRelationship.citizen_user_id == citizen.id
        )
    )
    if rel is None:
        rel = m.GuardianRelationship(guardian_user_id=g.id, citizen_user_id=citizen.id, created_by=user.id, relation_type=body.relation_type)
        db.add(rel)
    rel.relation_type = body.relation_type
    rel.legal_document_ref = body.legal_document_ref
    rel.status = m.GUARDIAN_ACTIVE
    rel.verified_by = user.id
    rel.verified_at = datetime.now()
    rel.ended_at = None
    rel.note = "Personel tarafından belgeler incelenerek oluşturuldu."
    db.flush()
    audit(db, user, "vasi_yetkilendirme", "guardian_relationship", rel.id, {"vatandas": citizen.id, "vasi": mask_tc(g.tc_no)}, request)
    db.commit()
    db.refresh(rel)
    return s.guardian_rel_out(rel, user.role)


@router.post("/guardians/{rel_id}/decision")
def guardian_decision(
    rel_id: int, body: GuardianDecisionIn, request: Request, user: m.User = Depends(require_staff), db: Session = Depends(get_db)
):
    rel = db.get(m.GuardianRelationship, rel_id)
    if rel is None:
        raise HTTPException(404, "Kayıt bulunamadı.")
    now = datetime.now()
    if body.action == "approve":
        if rel.status != m.GUARDIAN_PENDING:
            raise HTTPException(400, "Yalnızca bekleyen talepler onaylanabilir.")
        rel.status, rel.verified_by, rel.verified_at = m.GUARDIAN_ACTIVE, user.id, now
    elif body.action == "reject":
        if rel.status != m.GUARDIAN_PENDING:
            raise HTTPException(400, "Yalnızca bekleyen talepler reddedilebilir.")
        rel.status, rel.ended_at = m.GUARDIAN_REJECTED, now
    elif body.action == "revoke":
        if rel.status != m.GUARDIAN_ACTIVE:
            raise HTTPException(400, "Yalnızca aktif yetkiler sona erdirilebilir.")
        rel.status, rel.ended_at = m.GUARDIAN_REVOKED, now
    else:
        raise HTTPException(400, "Geçersiz işlem.")
    if body.note:
        rel.note = body.note
    audit(db, user, f"vasi_{body.action}", "guardian_relationship", rel.id, {"not": body.note}, request)
    db.commit()
    return s.guardian_rel_out(rel, user.role)
