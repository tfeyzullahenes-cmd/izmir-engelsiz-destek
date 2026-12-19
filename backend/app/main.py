"""Engelsiz Destek - FastAPI uygulaması."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from sqlalchemy import func, select

from .config import AUTO_SEED, FRONTEND_DIR, UPLOAD_DIR
from .database import Base, SessionLocal, engine
from .routers import admin, auth, citizen, guardian, public, reports, staff

Base.metadata.create_all(bind=engine)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _auto_seed_if_empty() -> None:
    """AUTO_SEED=1 ise ve hiç kullanıcı yoksa demo verisini yükler (mevcut veriye dokunmaz)."""
    from . import models

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(models.User)):
            return
    import seed  # backend/seed.py

    seed.main()


def _enable_rls() -> None:
    """Supabase public şemayı kendi REST API'sinde (anon anahtarla) açar. Tüm tablolarda RLS'yi
    açarak bu yolu kapatırız; uygulama tablo sahibi rolüyle bağlandığı için etkilenmez."""
    from sqlalchemy import text

    with engine.begin() as conn:
        conn.execute(text(
            "DO $$ DECLARE t record; BEGIN "
            "FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP "
            "EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t.tablename); "
            "END LOOP; END $$;"
        ))


if AUTO_SEED:
    _auto_seed_if_empty()
if "supabase.com" in str(engine.url.host or ""):
    _enable_rls()

app = FastAPI(
    title="İzmir Engelsiz Destek API",
    description="İzmir Büyükşehir Belediyesi engelli hizmetleri için başvuru ve takip portalı (prototip).",
    version="1.0.0",
)

for r in (public.router, auth.router, citizen.router, guardian.router, staff.router, reports.router, admin.router):
    app.include_router(r)


_FIELD_NAMES = {
    "tc_no": "T.C. kimlik no", "password": "Şifre", "first_name": "Ad", "last_name": "Soyad",
    "phone": "Telefon", "birth_date": "Doğum tarihi", "disability_type": "Engel durumu",
    "disability_rate": "Engel oranı", "report_start_date": "Rapor başlangıç tarihi",
    "report_end_date": "Rapor bitiş tarihi", "province": "İl", "district": "İlçe",
    "household_income": "Hane geliri", "has_health_insurance": "Sağlık güvencesi", "kvkk_consent": "KVKK onayı", "name": "Ad",
    "description": "Açıklama", "note": "Açıklama", "start_date": "Başlangıç tarihi",
    "clinic": "Klinik", "check_date": "Kontrol tarihi", "relation_type": "Yakınlık",
}


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    msgs = []
    for err in exc.errors():
        field = str(err["loc"][-1]) if err.get("loc") else ""
        label = _FIELD_NAMES.get(field, field)
        msg = err.get("msg", "Geçersiz değer").replace("Value error, ", "")
        if err.get("type") == "missing":
            msg = "zorunlu alan"
        elif err.get("type", "").startswith("string_too_short"):
            msg = "çok kısa"
        elif err.get("type", "").startswith("string_too_long"):
            msg = "çok uzun"
        elif "date" in err.get("type", ""):
            msg = "geçerli bir tarih giriniz"
        msgs.append(f"{label}: {msg}" if label else msg)
    return JSONResponse(status_code=422, content={"detail": " • ".join(msgs)})


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---- Arayüz (tek sayfa uygulama) -----------------------------------------
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND_DIR / "index.html")
