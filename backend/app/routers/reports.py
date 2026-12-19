"""Raporlama ve istatistikler (personel ve yönetici)."""
from collections import defaultdict
from datetime import date, datetime, time

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..database import get_db
from ..deps import require_staff

router = APIRouter(prefix="/api/reports", tags=["Raporlar"])


@router.get("/summary")
def summary(
    start: date | None = None,
    end: date | None = None,
    province: str | None = None,
    district: str | None = None,
    support_id: int | None = None,
    category: str | None = None,
    user: m.User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    # --- Başvurular
    a_stmt = (
        select(m.Application, m.CitizenProfile, m.RightSupport)
        .join(m.CitizenProfile, m.CitizenProfile.user_id == m.Application.citizen_user_id, isouter=True)
        .join(m.RightSupport, m.RightSupport.id == m.Application.support_id)
    )
    if start:
        a_stmt = a_stmt.where(m.Application.created_at >= datetime.combine(start, time.min))
    if end:
        a_stmt = a_stmt.where(m.Application.created_at <= datetime.combine(end, time.max))
    if province:
        a_stmt = a_stmt.where(m.CitizenProfile.province == province)
    if district:
        a_stmt = a_stmt.where(m.CitizenProfile.district == district)
    if support_id:
        a_stmt = a_stmt.where(m.Application.support_id == support_id)
    if category:
        a_stmt = a_stmt.where(m.RightSupport.category == category)

    status_counts = {k: 0 for k in m.APPLICATION_STATUSES}
    by_district: dict[str, dict] = defaultdict(lambda: {"applications": 0, "approved": 0, "rejected": 0})
    resolution_days: list[float] = []
    res_by_support: dict[str, list[float]] = defaultdict(list)
    apps_by_month: dict[str, int] = defaultdict(int)

    for app, prof, sup in db.execute(a_stmt).all():
        status_counts[app.status] += 1
        key = f"{prof.district} ({prof.province})" if prof and prof.district else "Belirtilmemiş"
        by_district[key]["applications"] += 1
        if app.status == m.STATUS_APPROVED:
            by_district[key]["approved"] += 1
        if app.status == m.STATUS_REJECTED:
            by_district[key]["rejected"] += 1
        if app.decided_at:
            d = (app.decided_at - app.created_at).total_seconds() / 86400
            resolution_days.append(d)
            res_by_support[sup.name].append(d)
        apps_by_month[app.created_at.strftime("%Y-%m")] += 1

    # --- Destek türüne göre başvuru sayıları (İzmir sayfalarında tutar/fiyat bilgisi olmadığından gider raporu yoktur)
    by_support: dict[str, dict] = defaultdict(lambda: {"applications": 0, "approved": 0, "category": None})
    for app, prof, sup in db.execute(a_stmt).all():
        by_support[sup.name]["applications"] += 1
        by_support[sup.name]["category"] = m.SUPPORT_CATEGORIES.get(sup.category)
        if app.status == m.STATUS_APPROVED:
            by_support[sup.name]["approved"] += 1

    # --- Teslim edilen medikal malzemeler
    d_stmt = select(m.DeviceDelivery, m.Device).join(m.Device, m.Device.id == m.DeviceDelivery.device_id)
    if start:
        d_stmt = d_stmt.where(m.DeviceDelivery.created_at >= datetime.combine(start, time.min))
    if end:
        d_stmt = d_stmt.where(m.DeviceDelivery.created_at <= datetime.combine(end, time.max))
    by_device: dict[str, dict] = defaultdict(lambda: {"count": 0, "delivered": 0})
    for dl, dev in db.execute(d_stmt).all():
        by_device[dev.name]["count"] += 1
        if dl.status == m.DELIVERY_DELIVERED:
            by_device[dev.name]["delivered"] += 1

    months = sorted(apps_by_month)
    avg = round(sum(resolution_days) / len(resolution_days), 1) if resolution_days else None
    total_apps = sum(status_counts.values())

    return {
        "totals": {
            "applications": total_apps,
            "approved": status_counts[m.STATUS_APPROVED],
            "rejected": status_counts[m.STATUS_REJECTED],
            "pending": total_apps - status_counts[m.STATUS_APPROVED] - status_counts[m.STATUS_REJECTED],
            "avg_resolution_days": avg,
        },
        "status_counts": [{"status": k, "label": m.APPLICATION_STATUSES[k], "count": v} for k, v in status_counts.items()],
        "by_district": sorted(
            [{"district": k, **v} for k, v in by_district.items()],
            key=lambda x: -x["applications"],
        ),
        "monthly": [{"month": mo, "applications": apps_by_month.get(mo, 0)} for mo in months],
        "by_support": sorted([{"support": k, **v} for k, v in by_support.items()], key=lambda x: -x["applications"]),
        "by_device": sorted([{"device": k, **v} for k, v in by_device.items()], key=lambda x: -x["count"]),
        "resolution_by_support": sorted(
            [{"support": k, "avg_days": round(sum(v) / len(v), 1), "count": len(v)} for k, v in res_by_support.items()],
            key=lambda x: -x["avg_days"],
        ),
    }
