"""İstek gövdeleri için Pydantic şemaları."""
from datetime import date

from pydantic import BaseModel, Field, field_validator

from .security import is_valid_tc


class _TcMixin(BaseModel):
    @field_validator("tc_no", check_fields=False)
    @classmethod
    def _check_tc(cls, v: str) -> str:
        v = (v or "").strip()
        if not is_valid_tc(v):
            raise ValueError("Geçerli bir T.C. kimlik numarası giriniz.")
        return v


class LoginIn(BaseModel):
    tc_no: str = Field(min_length=11, max_length=11)
    password: str = Field(min_length=1, max_length=128)


class RegisterIn(_TcMixin):
    tc_no: str
    password: str = Field(max_length=128)
    first_name: str = Field(min_length=2, max_length=80)
    last_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=10, max_length=20)
    birth_date: date
    disability_type: str = Field(min_length=2, max_length=120)
    disability_rate: int = Field(ge=0, le=100)
    report_start_date: date
    report_end_date: date | None = None
    province: str = Field(min_length=2, max_length=60)
    district: str = Field(min_length=2, max_length=60)
    household_income: float = Field(ge=0)
    has_health_insurance: bool | None = None
    kvkk_consent: bool

    @field_validator("kvkk_consent")
    @classmethod
    def _consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("KVKK aydınlatma metnini onaylamanız gerekir.")
        return v


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(max_length=128)


class CitizenSelfUpdateIn(BaseModel):
    """Vatandaşın kendisinin güncelleyebileceği alanlar."""
    phone: str | None = Field(default=None, max_length=20)
    province: str | None = Field(default=None, max_length=60)
    district: str | None = Field(default=None, max_length=60)
    household_income: float | None = Field(default=None, ge=0)
    has_health_insurance: bool | None = None


class ApplicationCreateIn(BaseModel):
    support_id: int
    citizen_note: str | None = Field(default=None, max_length=2000)


class StatusUpdateIn(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=2000)


class GuardianSettingsIn(BaseModel):
    phone: str | None = Field(default=None, max_length=20)
    relation_type: str | None = Field(default=None, max_length=60)


class GuardianRequestIn(_TcMixin):
    """Vatandaş tarafından vasi/yetkili yakın ekleme talebi."""
    tc_no: str
    relation_type: str = Field(min_length=2, max_length=60)
    legal_document_ref: str | None = Field(default=None, max_length=120)


class GuardianCreateIn(_TcMixin):
    """Personel/Admin tarafından vasi hesabı + ilişki oluşturma."""
    tc_no: str
    first_name: str = Field(min_length=2, max_length=80)
    last_name: str = Field(min_length=2, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    password: str | None = Field(default=None, max_length=128)
    citizen_user_id: int
    relation_type: str = Field(min_length=2, max_length=60)
    legal_document_ref: str | None = Field(default=None, max_length=120)


class GuardianDecisionIn(BaseModel):
    action: str  # approve | reject | revoke
    note: str | None = Field(default=None, max_length=1000)


class ReportIn(BaseModel):
    report_no: str | None = Field(default=None, max_length=60)
    hospital: str | None = Field(default=None, max_length=160)
    disability_rate: int | None = Field(default=None, ge=0, le=100)
    start_date: date
    end_date: date | None = None
    description: str | None = Field(default=None, max_length=1000)
    remarks: list[str] | None = None


class ClinicCheckIn(BaseModel):
    check_date: date
    clinic: str = Field(min_length=2, max_length=160)
    notes: str | None = Field(default=None, max_length=1000)


class CitizenAdminUpdateIn(BaseModel):
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    birth_date: date | None = None
    disability_type: str | None = Field(default=None, max_length=120)
    disability_rate: int | None = Field(default=None, ge=0, le=100)
    province: str | None = Field(default=None, max_length=60)
    district: str | None = Field(default=None, max_length=60)
    household_income: float | None = Field(default=None, ge=0)
    has_health_insurance: bool | None = None


class DeliveryStartIn(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class DeliveryUpdateIn(BaseModel):
    status: str
    cargo_company: str | None = Field(default=None, max_length=80)
    tracking_no: str | None = Field(default=None, max_length=80)


class DeviceIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    device_type: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool = True


class StockAdjustIn(BaseModel):
    change: int
    reason: str = Field(min_length=2, max_length=255)


class SupportIn(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    provider: str = "izmir"
    category: str
    description: str = Field(min_length=5, max_length=3000)
    min_disability_rate: int = Field(default=0, ge=0, le=100)
    required_documents: str | None = Field(default=None, max_length=3000)
    unit: str | None = Field(default=None, max_length=160)
    frequency_text: str | None = Field(default=None, max_length=120)
    renewal_months: int | None = Field(default=None, ge=1, le=240)
    once_only: bool = False
    requires_report: bool = True
    required_remark: str | None = None
    requires_no_health_insurance: bool = False
    online_application: bool = True
    application_info: str | None = Field(default=None, max_length=2000)
    contact_info: str | None = Field(default=None, max_length=1000)
    source_url: str | None = Field(default=None, max_length=255)
    device_id: int | None = None
    is_active: bool = True


class UserCreateIn(_TcMixin):
    tc_no: str
    role: str
    first_name: str = Field(min_length=2, max_length=80)
    last_name: str = Field(min_length=2, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(max_length=128)
    title: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=120)
    province: str | None = Field(default=None, max_length=60)
    district: str | None = Field(default=None, max_length=60)


class UserUpdateIn(BaseModel):
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None
    title: str | None = Field(default=None, max_length=80)
    department: str | None = Field(default=None, max_length=120)


class ResetPasswordIn(BaseModel):
    new_password: str = Field(max_length=128)
