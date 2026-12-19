"""İş kuralları ve çıktı dönüştürücüleri (serializer)."""
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models as m
from .config import REPORT_WARNING_DAYS
from .security import mask_phone, mask_tc


def _f(v):
    return float(v) if v is not None else None


# ---- Rapor durumu ---------------------------------------------------------

def report_state(report: m.DisabilityReport | None) -> dict:
    if report is None:
        return {"code": "yok", "label": "Rapor kaydı yok", "days_left": None}
    if report.end_date is None:
        return {"code": "suresiz", "label": "Süresiz rapor", "days_left": None}
    days = (report.end_date - date.today()).days
    if days < 0:
        return {"code": "suresi_doldu", "label": f"Raporun süresi {-days} gün önce doldu", "days_left": days}
    if days <= REPORT_WARNING_DAYS:
        return {"code": "yaklasiyor", "label": f"Raporun bitmesine {days} gün kaldı", "days_left": days}
    return {"code": "gecerli", "label": f"Geçerli ({days} gün kaldı)", "days_left": days}


def latest_report(db: Session, citizen_id: int) -> m.DisabilityReport | None:
    return db.scalar(
        select(m.DisabilityReport)
        .where(m.DisabilityReport.citizen_user_id == citizen_id)
        .order_by(m.DisabilityReport.start_date.desc())
        .limit(1)
    )


# ---- Serializer'lar -------------------------------------------------------

def user_brief(u: m.User | None, mask: bool = False) -> dict | None:
    if u is None:
        return None
    return {
        "id": u.id,
        "full_name": u.full_name,
        "tc_no": mask_tc(u.tc_no) if mask else u.tc_no,
        "role": u.role,
        "role_label": m.ROLES.get(u.role, u.role),
    }


def citizen_profile_out(u: m.User, db: Session, mask: bool = False) -> dict:
    p = u.citizen_profile
    rep = latest_report(db, u.id)
    return {
        "id": u.id,
        "tc_no": mask_tc(u.tc_no) if mask else u.tc_no,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "full_name": u.full_name,
        "phone": mask_phone(u.phone) if mask else u.phone,
        "is_active": u.is_active,
        "birth_date": p.birth_date if p else None,
        "disability_type": p.disability_type if p else None,
        "disability_rate": p.disability_rate if p else None,
        "province": p.province if p else None,
        "district": p.district if p else None,
        "household_income": None if mask else (_f(p.household_income) if p else None),
        "has_health_insurance": p.has_health_insurance if p else None,
        "report": report_out(rep) if rep else None,
        "report_state": report_state(rep),
    }


def report_out(r: m.DisabilityReport) -> dict:
    return {
        "id": r.id,
        "report_no": r.report_no,
        "hospital": r.hospital,
        "disability_rate": r.disability_rate,
        "start_date": r.start_date,
        "end_date": r.end_date,
        "description": r.description,
        "remarks": r.remark_keys,
        "remark_labels": [m.REPORT_REMARKS.get(k, k) for k in r.remark_keys],
        "state": report_state(r),
    }


def clinic_out(c: m.ClinicCheck) -> dict:
    return {"id": c.id, "check_date": c.check_date, "clinic": c.clinic, "notes": c.notes}


def support_out(s: m.RightSupport) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "provider": s.provider,
        "provider_label": m.SUPPORT_PROVIDERS.get(s.provider, s.provider),
        "category": s.category,
        "category_label": m.SUPPORT_CATEGORIES.get(s.category, s.category),
        "description": s.description,
        "min_disability_rate": s.min_disability_rate,
        "required_documents": s.required_documents,
        "unit": s.unit,
        "frequency_text": s.frequency_text,
        "renewal_months": s.renewal_months,
        "once_only": s.once_only,
        "requires_report": s.requires_report,
        "required_remark": s.required_remark,
        "required_remark_label": m.REPORT_REMARKS.get(s.required_remark) if s.required_remark else None,
        "requires_no_health_insurance": s.requires_no_health_insurance,
        "online_application": s.online_application,
        "application_info": s.application_info,
        "contact_info": s.contact_info,
        "source_url": s.source_url,
        "device_id": s.device_id,
        "device_name": s.device.name if s.device else None,
        "is_active": s.is_active,
    }


def sort_supports(items: list[dict]) -> list[dict]:
    """Kurum (devlet, İzmir) ve tür sırasına, sonra ada göre sıralar."""
    po = {k: i for i, k in enumerate(m.SUPPORT_PROVIDERS)}
    co = {k: i for i, k in enumerate(m.SUPPORT_CATEGORIES)}
    return sorted(items, key=lambda x: (po.get(x["provider"], 99), co.get(x["category"], 99), x["name"]))


SERVICE_PROVINCE = "İzmir"


def _add_months(d: date, months: int) -> date:
    y, mo = divmod(d.month - 1 + months, 12)
    y += d.year
    mo += 1
    import calendar

    return date(y, mo, min(d.day, calendar.monthrange(y, mo)[1]))


def _last_granted(support: m.RightSupport, citizen: m.User, db: Session) -> date | None:
    """Aynı destek için son onaylanan başvurunun teslim (yoksa karar) tarihi."""
    last = None
    for a in db.scalars(
        select(m.Application).where(
            m.Application.citizen_user_id == citizen.id,
            m.Application.support_id == support.id,
            m.Application.status == m.STATUS_APPROVED,
        )
    ):
        when = (a.delivery.delivered_at if a.delivery and a.delivery.delivered_at else a.decided_at) or a.created_at
        if last is None or when.date() > last:
            last = when.date()
    return last


def eligibility(support: m.RightSupport, citizen: m.User, db: Session) -> dict:
    """Ön uygunluk kontrolü. Nihai karar, sayfalarda belirtilen sosyal değerlendirme ile personel tarafından verilir."""
    if not support.online_application:
        return {"eligible": False, "info_only": True,
                "reasons": ["Bu hizmet için sistem üzerinden başvuru alınmaz. Ayrıntılar ve iletişim bilgileri kartta yer alır."]}
    reasons = []
    p = citizen.citizen_profile
    if not p or (p.province or "").strip() != SERVICE_PROVINCE:
        reasons.append("Bu destek İzmir'de ikamet eden vatandaşlara verilir.")
    rate = p.disability_rate if p else None
    if support.min_disability_rate and (rate is None or rate < support.min_disability_rate):
        reasons.append(f"En az %{support.min_disability_rate} engel oranı gerekir.")
    if support.requires_report:
        st = report_state(latest_report(db, citizen.id))
        if st["code"] in ("yok", "suresi_doldu"):
            reasons.append("Geçerli bir engelli sağlık kurulu raporu bulunmalıdır.")
    if support.required_remark:
        today = date.today()
        valid = db.scalars(
            select(m.DisabilityReport).where(m.DisabilityReport.citizen_user_id == citizen.id)
        ).all()
        if not any(
            support.required_remark in r.remark_keys and (r.end_date is None or r.end_date >= today) for r in valid
        ):
            reasons.append(f"Raporda \"{m.REPORT_REMARKS.get(support.required_remark, support.required_remark)}\" ibaresi bulunmalıdır.")
    if support.requires_no_health_insurance:
        if p is None or p.has_health_insurance is None:
            reasons.append("Sağlık güvencesi durumunuz profilde belirtilmemiş.")
        elif p.has_health_insurance:
            reasons.append("Bu destek sağlık güvencesi bulunmayan vatandaşlarla sınırlıdır.")
    if support.once_only or support.renewal_months:
        last = _last_granted(support, citizen, db)
        if last is not None:
            if support.once_only:
                reasons.append(f"Bu destek bir kez verilir; {last.strftime('%d.%m.%Y')} tarihinde verilmiştir.")
            else:
                nxt = _add_months(last, support.renewal_months)
                if nxt > date.today():
                    reasons.append(
                        f"Bu destek {support.frequency_text or str(support.renewal_months) + ' ayda bir'} verilir; "
                        f"yeniden başvuru tarihi: {nxt.strftime('%d.%m.%Y')}."
                    )
    return {"eligible": not reasons, "info_only": False, "reasons": reasons}


def history_out(h: m.ApplicationStatusHistory, for_citizen: bool) -> dict:
    changer = None
    if h.changer is not None:
        if for_citizen and h.changer.role in (m.ROLE_STAFF, m.ROLE_ADMIN):
            changer = f"{h.changer.first_name} {h.changer.last_name[:1]}. ({m.ROLES[h.changer.role]})"
        else:
            changer = f"{h.changer.full_name} ({m.ROLES.get(h.changer.role, '')})"
    return {
        "status": h.status,
        "status_label": m.APPLICATION_STATUSES.get(h.status, h.status),
        "note": h.note,
        "changed_by": changer,
        "changed_at": h.changed_at,
    }


def delivery_out(d: m.DeviceDelivery | None) -> dict | None:
    if d is None:
        return None
    return {
        "id": d.id,
        "device_id": d.device_id,
        "device_name": d.device.name if d.device else None,
        "status": d.status,
        "status_label": m.DELIVERY_STATUSES.get(d.status, d.status),
        "cargo_company": d.cargo_company,
        "tracking_no": d.tracking_no,
        "created_at": d.created_at,
        "shipped_at": d.shipped_at,
        "delivered_at": d.delivered_at,
    }


def document_out(d: m.ApplicationDocument) -> dict:
    return {
        "id": d.id,
        "doc_type": d.doc_type,
        "original_name": d.original_name,
        "content_type": d.content_type,
        "size_bytes": d.size_bytes,
        "uploaded_at": d.uploaded_at,
    }


def application_out(a: m.Application, for_citizen: bool, detail: bool = False, db: Session | None = None) -> dict:
    out = {
        "id": a.id,
        "support_id": a.support_id,
        "support_name": a.support.name,
        "support_provider": a.support.provider,
        "support_category": a.support.category,
        "support_category_label": m.SUPPORT_CATEGORIES.get(a.support.category, a.support.category),
        "status": a.status,
        "status_label": m.APPLICATION_STATUSES.get(a.status, a.status),
        "last_staff_note": a.last_staff_note,
        "citizen_note": a.citizen_note,
        "created_at": a.created_at,
        "updated_at": a.updated_at,
        "decided_at": a.decided_at,
        "delivery": delivery_out(a.delivery),
        "is_device": a.support.device_id is not None,
    }
    if not for_citizen:
        p = a.citizen.citizen_profile
        out["citizen"] = {
            "id": a.citizen.id,
            "full_name": a.citizen.full_name,
            "tc_no": mask_tc(a.citizen.tc_no),
            "district": p.district if p else None,
            "province": p.province if p else None,
        }
    if detail:
        out["history"] = [history_out(h, for_citizen) for h in a.history]
        out["documents"] = [document_out(d) for d in a.documents]
        out["required_documents"] = a.support.required_documents
        if not for_citizen and db is not None:
            out["citizen_profile"] = citizen_profile_out(a.citizen, db)
            out["support"] = support_out(a.support)
            if a.support.device and a.support.device.inventory:
                out["stock"] = a.support.device.inventory.quantity
    return out


def guardian_rel_out(r: m.GuardianRelationship, viewer_role: str) -> dict:
    mask = viewer_role in (m.ROLE_CITIZEN, m.ROLE_GUARDIAN)
    return {
        "id": r.id,
        "guardian": {
            "id": r.guardian.id,
            "full_name": r.guardian.full_name,
            "tc_no": mask_tc(r.guardian.tc_no) if mask else r.guardian.tc_no,
            "phone": r.guardian.phone,
        },
        "citizen": {
            "id": r.citizen.id,
            "full_name": r.citizen.full_name,
            "tc_no": mask_tc(r.citizen.tc_no) if mask else r.citizen.tc_no,
        },
        "relation_type": r.relation_type,
        "legal_document_ref": r.legal_document_ref,
        "status": r.status,
        "status_label": m.GUARDIAN_STATUSES.get(r.status, r.status),
        "created_at": r.created_at,
        "verified_at": r.verified_at,
        "ended_at": r.ended_at,
        "note": r.note,
    }


# ---- Başvuru durum makinesi ----------------------------------------------

ALLOWED_TRANSITIONS = {
    m.STATUS_RECEIVED: {m.STATUS_REVIEW, m.STATUS_MISSING, m.STATUS_REJECTED, m.STATUS_APPROVED},
    m.STATUS_REVIEW: {m.STATUS_MISSING, m.STATUS_REJECTED, m.STATUS_APPROVED},
    m.STATUS_MISSING: {m.STATUS_REVIEW, m.STATUS_REJECTED, m.STATUS_APPROVED},
    m.STATUS_REJECTED: set(),
    m.STATUS_APPROVED: set(),
}


def change_status(
    db: Session, app: m.Application, new_status: str, note: str | None, actor: m.User, admin_override: bool = False
) -> None:
    if new_status not in m.APPLICATION_STATUSES:
        raise HTTPException(400, "Geçersiz başvuru durumu.")
    if new_status == app.status:
        raise HTTPException(400, "Başvuru zaten bu durumda.")
    if not admin_override and new_status not in ALLOWED_TRANSITIONS.get(app.status, set()):
        raise HTTPException(
            400,
            f"'{m.APPLICATION_STATUSES[app.status]}' durumundaki başvuru "
            f"'{m.APPLICATION_STATUSES[new_status]}' durumuna alınamaz.",
        )
    note = (note or "").strip() or None
    if new_status in (m.STATUS_MISSING, m.STATUS_REJECTED) and not note:
        raise HTTPException(400, "Eksik belge ve ret durumlarında vatandaşa açıklama yazılması zorunludur.")
    if app.status == m.STATUS_APPROVED and app.delivery is not None:
        raise HTTPException(400, "Cihaz teslimat süreci başlamış başvurunun durumu değiştirilemez.")

    app.status = new_status
    app.assigned_staff_id = actor.id
    if note:
        app.last_staff_note = note
    app.decided_at = datetime.now() if new_status in m.FINAL_STATUSES else None
    db.add(m.ApplicationStatusHistory(application_id=app.id, status=new_status, note=note, changed_by=actor.id))
