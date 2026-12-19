"""Veri modeli (dokümandaki 'Temel Veri Yapısı Taslağı' bölümüne göre)."""
from datetime import date, datetime

from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

# ---- Sabitler -------------------------------------------------------------

ROLE_CITIZEN = "citizen"
ROLE_STAFF = "staff"
ROLE_ADMIN = "admin"
ROLE_GUARDIAN = "guardian"
ROLES = {
    ROLE_CITIZEN: "Vatandaş",
    ROLE_STAFF: "Personel",
    ROLE_ADMIN: "Yönetici",
    ROLE_GUARDIAN: "Vasi / Yetkili Yakın",
}

STATUS_RECEIVED = "alindi"
STATUS_REVIEW = "inceleniyor"
STATUS_MISSING = "eksik_belge"
STATUS_REJECTED = "reddedildi"
STATUS_APPROVED = "onaylandi"
APPLICATION_STATUSES = {
    STATUS_RECEIVED: "Başvuru alındı",
    STATUS_REVIEW: "Sosyal değerlendirmede",
    STATUS_MISSING: "Eksik belge",
    STATUS_REJECTED: "Reddedildi",
    STATUS_APPROVED: "Onaylandı",
}
FINAL_STATUSES = {STATUS_REJECTED, STATUS_APPROVED}

GUARDIAN_PENDING = "beklemede"
GUARDIAN_ACTIVE = "aktif"
GUARDIAN_REVOKED = "sona_erdi"
GUARDIAN_REJECTED = "reddedildi"
GUARDIAN_STATUSES = {
    GUARDIAN_PENDING: "Doğrulama bekliyor",
    GUARDIAN_ACTIVE: "Yetkili",
    GUARDIAN_REVOKED: "Sona erdi",
    GUARDIAN_REJECTED: "Reddedildi",
}

DELIVERY_PREPARING = "hazirlaniyor"
DELIVERY_SHIPPED = "kargoda"
DELIVERY_DELIVERED = "teslim_edildi"
DELIVERY_STATUSES = {
    DELIVERY_PREPARING: "Temin / hazırlık",
    DELIVERY_SHIPPED: "Kargoya verildi",
    DELIVERY_DELIVERED: "Teslim edildi",
}

# Desteği sağlayan kurum
SUPPORT_PROVIDERS = {
    "devlet": "Devlet destekleri",
    "izmir": "İzmir Büyükşehir Belediyesi destekleri",
}

# Destek türleri (sıralama ekranlardaki başlık sırasıdır)
SUPPORT_CATEGORIES = {
    "maddi": "Maddi destekler",
    "ulasim": "Ulaşım destekleri",
    "medikal": "Medikal malzeme destekleri",
    "bakim": "Bakım ve sağlık hizmetleri",
    "vergi": "Vergi indirimleri ve muafiyetler",
    "indirim": "İndirimler ve ücretsiz hizmetler",
    "sosyal": "Sosyal, kültürel ve sportif destekler",
    "diger": "Konut, eğitim ve diğer haklar",
    "belge": "Belgeler ve kartlar",
}

# Sağlık kurulu raporunda (veya ayrı devlet hastanesi raporunda) aranan ibareler.
# Kaynak: izmir.bel.tr "Medikal Malzeme Desteği" ve "Engelli Vatandaşlarımıza Yönelik Yardımlar" sayfaları.
REPORT_REMARKS = {
    "agir_surekli": "Ağır ve sürekli engelli",
    "akulu_sandalye": "Akülü tekerlekli sandalye kullanır",
    "bez_kullanir": "Bez kullanır (devlet hastanesi raporu)",
}


def _now() -> datetime:
    return datetime.now()


# ---- Tablolar -------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tc_no: Mapped[str] = mapped_column(String(11), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), index=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)

    citizen_profile: Mapped["CitizenProfile | None"] = relationship(back_populates="user", uselist=False)
    staff_profile: Mapped["StaffProfile | None"] = relationship(back_populates="user", uselist=False)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class CitizenProfile(Base):
    __tablename__ = "citizen_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    birth_date: Mapped[date | None] = mapped_column(Date)
    disability_type: Mapped[str | None] = mapped_column(String(120))
    disability_rate: Mapped[int | None] = mapped_column(Integer)
    province: Mapped[str | None] = mapped_column(String(60))
    district: Mapped[str | None] = mapped_column(String(60), index=True)
    household_income: Mapped[float | None] = mapped_column(Numeric(12, 2))
    # Sağlık güvencesi (SGK vb.) var mı? Hasta bezi desteği yalnızca güvencesi olmayanlara verilir.
    has_health_insurance: Mapped[bool | None] = mapped_column(Boolean)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    user: Mapped[User] = relationship(back_populates="citizen_profile")


class StaffProfile(Base):
    __tablename__ = "staff_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    title: Mapped[str | None] = mapped_column(String(80))
    department: Mapped[str | None] = mapped_column(String(120))
    province: Mapped[str | None] = mapped_column(String(60))

    user: Mapped[User] = relationship(back_populates="staff_profile")


class GuardianRelationship(Base):
    __tablename__ = "guardian_relationships"
    __table_args__ = (UniqueConstraint("guardian_user_id", "citizen_user_id", name="uq_guardian_citizen"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    guardian_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    citizen_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    relation_type: Mapped[str] = mapped_column(String(60))  # Anne, Baba, Kardeş, Yasal vasi ...
    legal_document_ref: Mapped[str | None] = mapped_column(String(120))  # Vesayet kararı no vb.
    status: Mapped[str] = mapped_column(String(20), default=GUARDIAN_PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime)
    note: Mapped[str | None] = mapped_column(Text)

    guardian: Mapped[User] = relationship(foreign_keys=[guardian_user_id])
    citizen: Mapped[User] = relationship(foreign_keys=[citizen_user_id])


class DisabilityReport(Base):
    __tablename__ = "disability_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    citizen_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    report_no: Mapped[str | None] = mapped_column(String(60))
    hospital: Mapped[str | None] = mapped_column(String(160))
    disability_rate: Mapped[int | None] = mapped_column(Integer)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)  # None => süresiz
    description: Mapped[str | None] = mapped_column(Text)
    remarks: Mapped[str | None] = mapped_column(String(200))  # REPORT_REMARKS anahtarları, virgülle ayrılmış
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    @property
    def remark_keys(self) -> list[str]:
        return [r for r in (self.remarks or "").split(",") if r]


class ClinicCheck(Base):
    __tablename__ = "clinic_checks"

    id: Mapped[int] = mapped_column(primary_key=True)
    citizen_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    check_date: Mapped[date] = mapped_column(Date)
    clinic: Mapped[str] = mapped_column(String(160))
    notes: Mapped[str | None] = mapped_column(Text)


class RightSupport(Base):
    __tablename__ = "rights_and_supports"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    provider: Mapped[str] = mapped_column(String(20), default="izmir", index=True)  # SUPPORT_PROVIDERS anahtarı
    category: Mapped[str] = mapped_column(String(20))  # SUPPORT_CATEGORIES anahtarı
    description: Mapped[str] = mapped_column(Text)
    min_disability_rate: Mapped[int] = mapped_column(Integer, default=0)
    required_documents: Mapped[str | None] = mapped_column(Text)  # Her satır bir belge
    unit: Mapped[str | None] = mapped_column(String(160))  # Hizmeti veren birim
    frequency_text: Mapped[str | None] = mapped_column(String(120))  # Örn. "5 yılda bir kez", "Ayda 2 paket"
    renewal_months: Mapped[int | None] = mapped_column(Integer)  # Yeniden verilme aralığı (ay)
    once_only: Mapped[bool] = mapped_column(Boolean, default=False)  # Yalnızca bir kez verilir
    requires_report: Mapped[bool] = mapped_column(Boolean, default=True)  # Geçerli engelli sağlık kurulu raporu şart mı
    required_remark: Mapped[str | None] = mapped_column(String(40))  # REPORT_REMARKS anahtarı
    requires_no_health_insurance: Mapped[bool] = mapped_column(Boolean, default=False)
    online_application: Mapped[bool] = mapped_column(Boolean, default=True)  # False: yalnızca bilgilendirme
    application_info: Mapped[str | None] = mapped_column(Text)  # Belediyede bugünkü başvuru yeri/yöntemi
    contact_info: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(String(255))
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    device: Mapped["Device | None"] = relationship()


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    citizen_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    support_id: Mapped[int] = mapped_column(ForeignKey("rights_and_supports.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=STATUS_RECEIVED, index=True)
    citizen_note: Mapped[str | None] = mapped_column(Text)
    last_staff_note: Mapped[str | None] = mapped_column(Text)
    submitted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # vasi adına yapılmış olabilir
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)

    citizen: Mapped[User] = relationship(foreign_keys=[citizen_user_id])
    support: Mapped[RightSupport] = relationship()
    history: Mapped[list["ApplicationStatusHistory"]] = relationship(
        back_populates="application", order_by="ApplicationStatusHistory.changed_at"
    )
    documents: Mapped[list["ApplicationDocument"]] = relationship(back_populates="application")
    delivery: Mapped["DeviceDelivery | None"] = relationship(back_populates="application", uselist=False)


class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(Text)
    changed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    application: Mapped[Application] = relationship(back_populates="history")
    changer: Mapped[User | None] = relationship()


class ApplicationDocument(Base):
    __tablename__ = "application_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    doc_type: Mapped[str] = mapped_column(String(80))
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(80))
    size_bytes: Mapped[int] = mapped_column(Integer)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    application: Mapped[Application] = relationship(back_populates="documents")


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    device_type: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    inventory: Mapped["Inventory | None"] = relationship(back_populates="device", uselist=False)


class Inventory(Base):
    __tablename__ = "inventory"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), unique=True)
    warehouse: Mapped[str] = mapped_column(String(80), default="Merkez Depo")
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    device: Mapped[Device] = relationship(back_populates="inventory")


class DeviceDelivery(Base):
    __tablename__ = "device_deliveries"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), unique=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"))
    status: Mapped[str] = mapped_column(String(20), default=DELIVERY_PREPARING)
    cargo_company: Mapped[str | None] = mapped_column(String(80))
    tracking_no: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    application: Mapped[Application] = relationship(back_populates="delivery")
    device: Mapped[Device] = relationship()




class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    role: Mapped[str | None] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity: Mapped[str | None] = mapped_column(String(60))
    entity_id: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[str | None] = mapped_column(Text)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, index=True)

    user: Mapped[User | None] = relationship()


class ServiceUnit(Base):
    """Engelli hizmet merkezleri ve birimleri (kaynak: izmir.bel.tr 'Engelli Hizmet Merkezlerimiz')."""
    __tablename__ = "service_units"

    id: Mapped[int] = mapped_column(primary_key=True)
    group: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(String(255))
    district: Mapped[str | None] = mapped_column(String(60))
    phone: Mapped[str | None] = mapped_column(String(80))
    email: Mapped[str | None] = mapped_column(String(120))
    how_to: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
