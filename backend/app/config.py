"""Uygulama yapılandırması. Değerler ortam değişkenlerinden veya .env dosyasından okunur."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # proje kök dizini


def _load_dotenv() -> None:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

# PostgreSQL örneği: postgresql+psycopg://engelsiz:parola@localhost:5432/engelsiz_destek
# Tanımlı değilse geliştirme kolaylığı için yerel SQLite dosyası kullanılır.
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'engelsiz_destek.db').as_posix()}").strip()
# Supabase/Render gibi servisler "postgresql://" veya "postgres://" verir; psycopg 3 sürücüsünü kullan.
for _prefix in ("postgresql://", "postgres://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]
        break

# Boş veritabanında ilk açılışta demo verisini otomatik yükle (bulut kurulumu için).
AUTO_SEED = os.getenv("AUTO_SEED", "0") == "1"

# Üretimde mutlaka .env ile sabit ve gizli bir değer verilmelidir.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "480"))

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "10")) * 1024 * 1024
ALLOWED_UPLOAD_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

# Aylık bütçe tavanı (TL) - raporlarda kullanım oranı hesaplamak için.

# Rapor bitişine kaç gün kala uyarı gösterileceği
REPORT_WARNING_DAYS = int(os.getenv("REPORT_WARNING_DAYS", "90"))

# Başarısız giriş kilidi
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 5

FRONTEND_DIR = BASE_DIR / "frontend"
