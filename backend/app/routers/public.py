"""Giriş gerektirmeyen bilgilendirme uç noktaları: hizmet kataloğu ve hizmet merkezleri."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..database import get_db
from .. import services as s

router = APIRouter(prefix="/api/public", tags=["Bilgilendirme"])


@router.get("/supports")
def public_supports(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(m.RightSupport).where(m.RightSupport.is_active.is_(True)).order_by(m.RightSupport.category, m.RightSupport.name)
    )
    return [s.support_out(x) for x in rows]


@router.get("/centers")
def centers(db: Session = Depends(get_db)):
    rows = db.scalars(select(m.ServiceUnit).order_by(m.ServiceUnit.sort_order, m.ServiceUnit.id))
    return [
        {
            "id": u.id, "group": u.group, "name": u.name, "description": u.description, "address": u.address,
            "district": u.district, "phone": u.phone, "email": u.email, "how_to": u.how_to,
        }
        for u in rows
    ]


@router.get("/report-remarks")
def report_remarks():
    return [{"key": k, "label": v} for k, v in m.REPORT_REMARKS.items()]
