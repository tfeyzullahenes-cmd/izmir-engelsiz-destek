"""Vatandaş paneli uç noktaları. Vasiler aynı uç noktaları ?citizen_id= ile kullanır."""
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..config import ALLOWED_UPLOAD_TYPES, MAX_UPLOAD_BYTES, UPLOAD_DIR
from ..database import get_db
from ..deps import audit, require_roles, resolve_citizen
from ..schemas import ApplicationCreateIn, CitizenSelfUpdateIn, GuardianRequestIn
from .. import services as s

router = APIRouter(prefix="/api/citizen", tags=["Vatandaş"])

citizen_or_guardian = require_roles(m.ROLE_CITIZEN, m.ROLE_GUARDIAN)
citizen_only = require_roles(m.ROLE_CITIZEN)

_MAGIC = {
    "application/pdf": [b"%PDF"],
    "image/png": [b"\x89PNG"],
    "image/jpeg": [b"\xff\xd8\xff"],
}


def _ctx(user, db, citizen_id):
    return resolve_citizen(user, db, citizen_id)


@router.get("/dashboard")
def dashboard(
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    apps = db.scalars(
        select(m.Application)
        .where(m.Application.citizen_user_id == citizen.id)
        .order_by(m.Application.created_at.desc())
    ).all()
    counts = {k: 0 for k in m.APPLICATION_STATUSES}
    for a in apps:
        counts[a.status] += 1
    profile = s.citizen_profile_out(citizen, db)
    alerts = []
    rs = profile["report_state"]
    if rs["code"] in ("yaklasiyor", "suresi_doldu", "yok"):
        alerts.append({
            "level": "warning" if rs["code"] == "yaklasiyor" else "error",
            "text": rs["label"] + ". Rapor yenileme için sağlık kuruluşunuza başvurunuz.",
            "action": {"href": "#/raporlar", "label": "Rapor bilgileri →"},
        })
    for a in apps:
        if a.status == m.STATUS_MISSING:
            alerts.append({
                "level": "warning",
                "text": f"#{a.id} numaralı '{a.support.name}' başvurunuz için eksik belge bekleniyor: {a.last_staff_note}",
                "action": {"href": f"#/basvuru/{a.id}", "label": "Belge yükle →"},
            })
        if a.delivery and a.delivery.status == m.DELIVERY_SHIPPED:
            alerts.append({
                "level": "info",
                "text": f"'{a.delivery.device.name}' cihazınız kargoya verildi. Takip no: {a.delivery.tracking_no}",
                "action": {"href": f"#/basvuru/{a.id}", "label": "Kargoyu takip et →"},
            })
    return {
        "profile": profile,
        "counts": counts,
        "status_labels": m.APPLICATION_STATUSES,
        "recent_applications": [s.application_out(a, True) for a in apps[:5]],
        "alerts": alerts,
        "acting_as_guardian": user.role == m.ROLE_GUARDIAN,
    }


@router.get("/profile")
def get_profile(
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    return s.citizen_profile_out(citizen, db)


@router.put("/profile")
def update_profile(
    body: CitizenSelfUpdateIn,
    request: Request,
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    p = citizen.citizen_profile
    changed = {}
    if body.phone is not None and body.phone != citizen.phone:
        citizen.phone = body.phone.strip()
        changed["phone"] = True
    for field in ("province", "district", "household_income", "has_health_insurance"):
        val = getattr(body, field)
        if val is not None and val != getattr(p, field):
            setattr(p, field, val)
            changed[field] = True
    if changed:
        audit(db, user, "profil_guncelleme", "citizen", citizen.id, {"alanlar": list(changed)}, request)
        db.commit()
    return s.citizen_profile_out(citizen, db)


@router.get("/reports")
def reports(
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    reps = db.scalars(
        select(m.DisabilityReport)
        .where(m.DisabilityReport.citizen_user_id == citizen.id)
        .order_by(m.DisabilityReport.start_date.desc())
    ).all()
    checks = db.scalars(
        select(m.ClinicCheck).where(m.ClinicCheck.citizen_user_id == citizen.id).order_by(m.ClinicCheck.check_date.desc())
    ).all()
    return {"reports": [s.report_out(r) for r in reps], "clinic_checks": [s.clinic_out(c) for c in checks]}


@router.get("/supports")
def supports(
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    open_apps = {
        a.support_id
        for a in db.scalars(
            select(m.Application).where(
                m.Application.citizen_user_id == citizen.id,
                m.Application.status.notin_(m.FINAL_STATUSES),
            )
        )
    }
    out = []
    for sup in db.scalars(select(m.RightSupport).where(m.RightSupport.is_active.is_(True)).order_by(m.RightSupport.name)):
        item = s.support_out(sup)
        item.update(s.eligibility(sup, citizen, db))
        item["has_open_application"] = sup.id in open_apps
        out.append(item)
    return s.sort_supports(out)


@router.get("/applications")
def list_applications(
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    apps = db.scalars(
        select(m.Application).where(m.Application.citizen_user_id == citizen.id).order_by(m.Application.created_at.desc())
    ).all()
    return [s.application_out(a, True) for a in apps]


def _own_app(db: Session, citizen: m.User, app_id: int) -> m.Application:
    app = db.get(m.Application, app_id)
    if app is None or app.citizen_user_id != citizen.id:
        raise HTTPException(404, "Başvuru bulunamadı.")
    return app


@router.get("/applications/{app_id}")
def get_application(
    app_id: int,
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    return s.application_out(_own_app(db, citizen, app_id), True, detail=True)


@router.post("/applications", status_code=201)
def create_application(
    body: ApplicationCreateIn,
    request: Request,
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    sup = db.get(m.RightSupport, body.support_id)
    if sup is None or not sup.is_active:
        raise HTTPException(404, "Hak veya destek bulunamadı.")
    elig = s.eligibility(sup, citizen, db)
    if elig.get("info_only"):
        raise HTTPException(400, "Bu hizmet için sistem üzerinden başvuru alınmaz.")
    if not elig["eligible"]:
        raise HTTPException(400, "Bu desteğe başvuru koşullarını sağlamıyorsunuz: " + " ".join(elig["reasons"]))
    existing = db.scalar(
        select(m.Application.id).where(
            m.Application.citizen_user_id == citizen.id,
            m.Application.support_id == sup.id,
            m.Application.status.notin_(m.FINAL_STATUSES),
        )
    )
    if existing:
        raise HTTPException(409, f"Bu destek için sonuçlanmamış bir başvurunuz (#{existing}) zaten var.")
    app = m.Application(
        citizen_user_id=citizen.id,
        support_id=sup.id,
        citizen_note=(body.citizen_note or "").strip() or None,
        submitted_by=user.id,
    )
    db.add(app)
    db.flush()
    note = "Başvuru vasi/yetkili yakın tarafından yapıldı." if user.role == m.ROLE_GUARDIAN else None
    db.add(m.ApplicationStatusHistory(application_id=app.id, status=m.STATUS_RECEIVED, note=note, changed_by=user.id))
    audit(db, user, "basvuru_olusturma", "application", app.id, {"destek": sup.name, "vatandas_id": citizen.id}, request)
    db.commit()
    db.refresh(app)
    return s.application_out(app, True, detail=True)


@router.post("/applications/{app_id}/documents", status_code=201)
async def upload_document(
    app_id: int,
    request: Request,
    doc_type: str = Form(..., min_length=2, max_length=80),
    file: UploadFile = File(...),
    citizen_id: int | None = Query(None),
    user: m.User = Depends(citizen_or_guardian),
    db: Session = Depends(get_db),
):
    citizen = _ctx(user, db, citizen_id)
    app = _own_app(db, citizen, app_id)
    if app.status in m.FINAL_STATUSES:
        raise HTTPException(400, "Sonuçlanmış başvuruya belge eklenemez.")
    if file.content_type not in ALLOWED_UPLOAD_TYPES:
        raise HTTPException(400, "Yalnızca PDF, JPG veya PNG dosyası yükleyebilirsiniz.")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(400, f"Dosya boyutu en fazla {MAX_UPLOAD_BYTES // (1024 * 1024)} MB olabilir.")
    if not data or not any(data.startswith(sig) for sig in _MAGIC[file.content_type]):
        raise HTTPException(400, "Dosya içeriği belirtilen türle uyuşmuyor.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid.uuid4().hex}{ALLOWED_UPLOAD_TYPES[file.content_type]}"
    (UPLOAD_DIR / stored).write_bytes(data)
    doc = m.ApplicationDocument(
        application_id=app.id,
        doc_type=doc_type.strip(),
        original_name=(file.filename or "belge")[:255],
        stored_name=stored,
        content_type=file.content_type,
        size_bytes=len(data),
        uploaded_by=user.id,
    )
    db.add(doc)
    # Eksik belge durumundaki başvuru, belge yüklenince yeniden incelemeye döner.
    if app.status == m.STATUS_MISSING:
        app.status = m.STATUS_REVIEW
        db.add(
            m.ApplicationStatusHistory(
                application_id=app.id, status=m.STATUS_REVIEW, note="Eksik belge yüklendi, başvuru yeniden incelemede.", changed_by=user.id
            )
        )
    audit(db, user, "belge_yukleme", "application", app.id, {"belge": doc.doc_type}, request)
    db.commit()
    db.refresh(app)
    return s.application_out(app, True, detail=True)


# ---- Vasi yönetimi (yalnızca vatandaşın kendisi) --------------------------

@router.get("/guardians")
def my_guardians(user: m.User = Depends(citizen_only), db: Session = Depends(get_db)):
    rels = db.scalars(
        select(m.GuardianRelationship).where(m.GuardianRelationship.citizen_user_id == user.id)
    ).all()
    return [s.guardian_rel_out(r, user.role) for r in rels]


@router.post("/guardians", status_code=201)
def request_guardian(
    body: GuardianRequestIn, request: Request, user: m.User = Depends(citizen_only), db: Session = Depends(get_db)
):
    g = db.scalar(select(m.User).where(m.User.tc_no == body.tc_no))
    if g is None or g.role != m.ROLE_GUARDIAN:
        raise HTTPException(
            404,
            "Bu T.C. kimlik numarasına ait vasi/yetkili yakın hesabı bulunamadı. "
            "Vasi hesabı, belgelerle birlikte kuruma başvurularak personel tarafından açılır.",
        )
    rel = db.scalar(
        select(m.GuardianRelationship).where(
            m.GuardianRelationship.guardian_user_id == g.id, m.GuardianRelationship.citizen_user_id == user.id
        )
    )
    if rel and rel.status in (m.GUARDIAN_ACTIVE, m.GUARDIAN_PENDING):
        raise HTTPException(409, "Bu kişi için zaten aktif veya bekleyen bir yetkilendirme var.")
    if rel is None:
        rel = m.GuardianRelationship(guardian_user_id=g.id, citizen_user_id=user.id, created_by=user.id, relation_type=body.relation_type)
        db.add(rel)
    rel.relation_type = body.relation_type
    rel.legal_document_ref = body.legal_document_ref
    rel.status = m.GUARDIAN_PENDING
    rel.verified_at = rel.verified_by = rel.ended_at = None
    db.flush()
    audit(db, user, "vasi_talebi", "guardian_relationship", rel.id, {"yakinlik": body.relation_type}, request)
    db.commit()
    db.refresh(rel)
    return s.guardian_rel_out(rel, user.role)


@router.post("/guardians/{rel_id}/revoke")
def revoke_guardian(rel_id: int, request: Request, user: m.User = Depends(citizen_only), db: Session = Depends(get_db)):
    rel = db.get(m.GuardianRelationship, rel_id)
    if rel is None or rel.citizen_user_id != user.id:
        raise HTTPException(404, "Kayıt bulunamadı.")
    if rel.status not in (m.GUARDIAN_ACTIVE, m.GUARDIAN_PENDING):
        raise HTTPException(400, "Bu yetkilendirme zaten sona ermiş.")
    from datetime import datetime

    rel.status = m.GUARDIAN_REVOKED
    rel.ended_at = datetime.now()
    rel.note = "Vatandaş tarafından sona erdirildi."
    audit(db, user, "vasi_yetki_iptali", "guardian_relationship", rel.id, None, request)
    db.commit()
    return s.guardian_rel_out(rel, user.role)
