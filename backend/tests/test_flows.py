"""Uçtan uca API testleri: rol izinleri, başvuru akışı, vasi erişimi, cihaz teslimatı.

Çalıştırma:  python -m pytest backend/tests -q
Testler ayrı bir geçici SQLite veritabanı kullanır.
"""
import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(Path(_tmp, "uploads"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import seed  # noqa: E402
from app.main import app  # noqa: E402

ADMIN = ("10000000078", "Admin123")
STAFF = ("20000000114", "Personel123")
AYSE = ("30000000182", "Vatandas123")
MEHMET = ("30000000250", "Vatandas123")
ZEYNEP = ("30000000328", "Vatandas123")
ALI = ("40000000150", "Vasi1234")


@pytest.fixture(scope="module")
def client():
    seed.main()
    return TestClient(app)


def login(client, creds):
    r = client.post("/api/auth/login", json={"tc_no": creds[0], "password": creds[1]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()["user"]


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"tc_no": AYSE[0], "password": "yanlis123"})
    assert r.status_code == 401


def test_role_isolation(client):
    h, _ = login(client, AYSE)
    assert client.get("/api/staff/applications", headers=h).status_code == 403
    assert client.get("/api/admin/users", headers=h).status_code == 403
    assert client.get("/api/reports/summary", headers=h).status_code == 403
    hs, _ = login(client, STAFF)
    assert client.get("/api/admin/users", headers=hs).status_code == 403
    assert client.get("/api/staff/applications", headers=hs).status_code == 200
    assert client.get("/api/citizen/dashboard", headers=hs).status_code == 403
    assert client.get("/api/citizen/dashboard").status_code == 401


def test_citizen_cannot_see_other_citizen(client):
    h, _ = login(client, AYSE)
    _, mehmet = login(client, MEHMET)
    assert client.get("/api/citizen/profile", params={"citizen_id": mehmet["id"]}, headers=h).status_code == 403
    hm, _ = login(client, MEHMET)
    apps = client.get("/api/citizen/applications", headers=hm).json()
    assert client.get(f"/api/citizen/applications/{apps[0]['id']}", headers=h).status_code == 404


def test_register_validates_tc_and_password(client):
    base = {
        "tc_no": "12345678901", "password": "Sifre1234", "first_name": "Test", "last_name": "Kişi", "phone": "05320000000",
        "birth_date": "1990-01-01", "disability_type": "Ortopedik engel", "disability_rate": 55,
        "report_start_date": "2025-01-01", "report_end_date": "2030-01-01", "province": "İzmir", "district": "Buca",
        "household_income": 15000, "kvkk_consent": True,
    }
    assert client.post("/api/auth/register", json=base).status_code == 422  # geçersiz TC
    base["tc_no"] = seed.make_tc("600000001")
    assert client.post("/api/auth/register", json={**base, "password": "kisa"}).status_code == 400
    r = client.post("/api/auth/register", json=base)
    assert r.status_code == 201, r.text
    assert client.post("/api/auth/register", json=base).status_code == 409


def test_full_application_flow(client):
    hc, _ = login(client, MEHMET)
    sups = client.get("/api/citizen/supports", headers=hc).json()
    target = next(s for s in sups if s["eligible"] and not s["has_open_application"] and s["category"] != "medikal")
    r = client.post("/api/citizen/applications", json={"support_id": target["id"], "citizen_note": "Test"}, headers=hc)
    assert r.status_code == 201, r.text
    app_id = r.json()["id"]
    # aynı desteğe ikinci açık başvuru engellenir
    assert client.post("/api/citizen/applications", json={"support_id": target["id"]}, headers=hc).status_code == 409

    hs, _ = login(client, STAFF)
    assert client.post(f"/api/staff/applications/{app_id}/status", json={"status": "eksik_belge"}, headers=hs).status_code == 400
    r = client.post(f"/api/staff/applications/{app_id}/status", json={"status": "eksik_belge", "note": "Reçete eksik"}, headers=hs)
    assert r.status_code == 200
    # vatandaş açıklamayı görür ve belge yükler -> yeniden incelemeye döner
    d = client.get(f"/api/citizen/applications/{app_id}", headers=hc).json()
    assert d["status"] == "eksik_belge" and d["last_staff_note"] == "Reçete eksik"
    bad = client.post(f"/api/citizen/applications/{app_id}/documents", headers=hc,
                      data={"doc_type": "Reçete"}, files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert bad.status_code == 400
    ok = client.post(f"/api/citizen/applications/{app_id}/documents", headers=hc,
                     data={"doc_type": "Reçete"}, files={"file": ("recete.pdf", b"%PDF-1.4 test", "application/pdf")})
    assert ok.status_code == 201, ok.text
    assert ok.json()["status"] == "inceleniyor"
    doc_id = ok.json()["documents"][0]["id"]
    assert client.get(f"/api/documents/{doc_id}", headers=hs).status_code == 200
    ha, _ = login(client, AYSE)
    assert client.get(f"/api/documents/{doc_id}", headers=ha).status_code == 403

    r = client.post(f"/api/staff/applications/{app_id}/status", json={"status": "onaylandi"}, headers=hs)
    assert r.status_code == 200
    hist = client.get(f"/api/citizen/applications/{app_id}", headers=hc).json()["history"]
    assert [h["status"] for h in hist] == ["alindi", "eksik_belge", "inceleniyor", "onaylandi"]
    # sonuçlanmış başvuru personel tarafından değiştirilemez, yönetici müdahale edebilir
    assert client.post(f"/api/staff/applications/{app_id}/status", json={"status": "reddedildi", "note": "x"}, headers=hs).status_code == 400
    hadm, _ = login(client, ADMIN)
    assert client.post(f"/api/admin/applications/{app_id}/override", json={"status": "inceleniyor"}, headers=hadm).status_code == 400
    r = client.post(f"/api/admin/applications/{app_id}/override", json={"status": "inceleniyor", "note": "Yeniden değerlendirme"}, headers=hadm)
    assert r.status_code == 200
    logs = client.get("/api/admin/audit-logs", params={"action": "yonetici_mudahalesi"}, headers=hadm).json()
    assert logs["total"] >= 1


def test_guardian_access(client):
    hg, me = login(client, ALI)
    wards = {w["full_name"]: w for w in me["wards"]}
    zeynep = wards["Zeynep Kaya"]
    ayse = wards["Ayşe Yılmaz"]
    assert zeynep["status"] == "aktif" and ayse["status"] == "beklemede"
    assert client.get("/api/citizen/dashboard", params={"citizen_id": zeynep["citizen_id"]}, headers=hg).status_code == 200
    # doğrulanmamış yetki ile erişim yok
    assert client.get("/api/citizen/dashboard", params={"citizen_id": ayse["citizen_id"]}, headers=hg).status_code == 403
    # personel doğrular -> erişim açılır
    hs, _ = login(client, STAFF)
    r = client.post(f"/api/staff/guardians/{ayse['relationship_id']}/decision", json={"action": "approve"}, headers=hs)
    assert r.status_code == 200
    assert client.get("/api/citizen/dashboard", params={"citizen_id": ayse["citizen_id"]}, headers=hg).status_code == 200
    # vatandaş yetkiyi sona erdirir -> erişim kapanır
    hayse, _ = login(client, AYSE)
    assert client.post(f"/api/citizen/guardians/{ayse['relationship_id']}/revoke", headers=hayse).status_code == 200
    assert client.get("/api/citizen/dashboard", params={"citizen_id": ayse["citizen_id"]}, headers=hg).status_code == 403


def test_device_delivery_flow(client):
    hc, _ = login(client, ZEYNEP)
    sups = client.get("/api/citizen/supports", headers=hc).json()
    dev = next(s for s in sups if s["category"] == "medikal" and s["eligible"] and not s["has_open_application"])
    app_id = client.post("/api/citizen/applications", json={"support_id": dev["id"]}, headers=hc).json()["id"]
    hs, _ = login(client, STAFF)
    assert client.post(f"/api/staff/applications/{app_id}/delivery", json={}, headers=hs).status_code == 400  # onaysız
    client.post(f"/api/staff/applications/{app_id}/status", json={"status": "onaylandi"}, headers=hs)
    devices = {d["id"]: d for d in client.get("/api/staff/devices", headers=hs).json()}
    before = devices[dev["device_id"]]["quantity"]
    r = client.post(f"/api/staff/applications/{app_id}/delivery", json={}, headers=hs)
    if before == 0:
        assert r.status_code == 409
        return
    assert r.status_code == 201, r.text
    devices = {d["id"]: d for d in client.get("/api/staff/devices", headers=hs).json()}
    assert devices[dev["device_id"]]["quantity"] == before - 1
    did = r.json()["delivery"]["id"]
    assert client.put(f"/api/staff/deliveries/{did}", json={"status": "kargoda"}, headers=hs).status_code == 400
    assert client.put(f"/api/staff/deliveries/{did}", json={"status": "kargoda", "cargo_company": "PTT Kargo", "tracking_no": "TR1"}, headers=hs).status_code == 200
    d = client.get(f"/api/citizen/applications/{app_id}", headers=hc).json()
    assert d["delivery"]["tracking_no"] == "TR1"
    assert client.put(f"/api/staff/deliveries/{did}", json={"status": "teslim_edildi"}, headers=hs).status_code == 200


def test_reports(client):
    hs, _ = login(client, STAFF)
    r = client.get("/api/reports/summary", headers=hs)
    assert r.status_code == 200
    data = r.json()
    assert data["totals"]["applications"] > 0 and data["monthly"] and data["by_district"]
    # İzmir sayfalarında fiyat/tutar olmadığından gider ve bütçe alanları yoktur
    assert "expense" not in data["totals"] and "monthly_budget" not in data["totals"]
    assert all("amount" not in x for x in data["by_support"])
    r = client.get("/api/reports/summary", params={"district": "Konak", "category": "medikal"}, headers=hs)
    assert r.status_code == 200


# ---- İzmir Büyükşehir Belediyesi kuralları ---------------------------------

def _sup(sups, name):
    return next(s for s in sups if s["name"] == name)


def test_public_catalog_and_centers(client):
    sups = client.get("/api/public/supports").json()  # giriş gerektirmez
    names = {s["name"] for s in sups}
    assert len(sups) == 14 + 20
    assert {"Akülü Tekerlekli Sandalye", "Yetişkin Hasta Bezi", "Su Tüketiminde İndirim", "Evde Sağlık ve Bakım Hizmeti"} <= names
    for s in sups:
        if s["provider"] == "izmir":
            assert s["source_url"].startswith("https://www.izmir.bel.tr/")
        else:
            assert s["provider"] == "devlet" and s["source_url"].startswith("https://aile.gov.tr/")
    centers = client.get("/api/public/centers").json()
    assert len(centers) == 13
    assert any(c["name"] == "Tekerlekli Sandalye Bakım Onarım İstasyonu" and c["phone"] == "0232 293 9841" for c in centers)


def test_info_only_services_cannot_be_applied(client):
    hc, _ = login(client, MEHMET)
    sups = client.get("/api/citizen/supports", headers=hc).json()
    ulasim = _sup(sups, "Ücretsiz Erişilebilir Toplu Ulaşım Hizmeti")
    assert ulasim["online_application"] is False and ulasim["info_only"] is True and not ulasim["eligible"]
    r = client.post("/api/citizen/applications", json={"support_id": ulasim["id"]}, headers=hc)
    assert r.status_code == 400


def test_renewal_once_only_and_remark_rules(client):
    # Ayşe'ye 210 gün önce manuel sandalye teslim edildi: 3 yılda bir kuralı
    ha, _ = login(client, AYSE)
    sups = client.get("/api/citizen/supports", headers=ha).json()
    manuel = _sup(sups, "Manuel Tekerlekli Sandalye")
    assert not manuel["eligible"] and any("yeniden başvuru tarihi" in r for r in manuel["reasons"])
    # Ayşe'nin raporunda "ağır ve sürekli" ibaresi yok
    yatak = _sup(sups, "Havalı Yatak")
    assert not yatak["eligible"] and any("ağır ve sürekli" in r.lower() for r in yatak["reasons"])
    # Zeynep'e havalı yatak daha önce verildi: bir kez verilir
    hz, _ = login(client, ZEYNEP)
    zs = client.get("/api/citizen/supports", headers=hz).json()
    hv = _sup(zs, "Havalı Yatak")
    assert not hv["eligible"] and any("bir kez verilir" in r for r in hv["reasons"])


def test_diaper_requires_no_health_insurance(client):
    hm, _ = login(client, MEHMET)  # raporunda "bez kullanır" var ama sağlık güvencesi var
    bez = _sup(client.get("/api/citizen/supports", headers=hm).json(), "Yetişkin Hasta Bezi")
    assert not bez["eligible"] and any("sağlık güvencesi" in r for r in bez["reasons"])
    client.put("/api/citizen/profile", json={"has_health_insurance": False}, headers=hm)
    bez = _sup(client.get("/api/citizen/supports", headers=hm).json(), "Yetişkin Hasta Bezi")
    assert bez["eligible"], bez["reasons"]
    client.put("/api/citizen/profile", json={"has_health_insurance": True}, headers=hm)


def test_residence_must_be_izmir(client):
    base = {
        "tc_no": seed.make_tc("600000002"), "password": "Sifre1234", "first_name": "Dış", "last_name": "İlli", "phone": "05320000001",
        "birth_date": "1990-01-01", "disability_type": "Ortopedik engel", "disability_rate": 55,
        "report_start_date": "2025-01-01", "report_end_date": "2030-01-01", "province": "Manisa", "district": "Yunusemre",
        "household_income": 15000, "kvkk_consent": True,
    }
    assert client.post("/api/auth/register", json=base).status_code == 201
    h, _ = login(client, (base["tc_no"], base["password"]))
    manuel = _sup(client.get("/api/citizen/supports", headers=h).json(), "Manuel Tekerlekli Sandalye")
    assert not manuel["eligible"] and any("İzmir" in r for r in manuel["reasons"])


def test_staff_adds_report_with_remark(client):
    hs, _ = login(client, STAFF)
    _, ayse = login(client, AYSE)
    r = client.post(f"/api/staff/citizens/{ayse['id']}/reports", headers=hs, json={
        "hospital": "Tepecik Eğitim ve Araştırma Hastanesi", "disability_rate": 72, "start_date": "2026-01-01",
        "remarks": ["agir_surekli", "gecersiz"]})
    assert r.status_code == 201, r.text
    ha, _ = login(client, AYSE)
    yatak = _sup(client.get("/api/citizen/supports", headers=ha).json(), "Havalı Yatak")
    assert yatak["eligible"], yatak["reasons"]


def test_state_and_municipal_supports_are_separated_and_classified(client):
    sups = client.get("/api/public/supports").json()
    tax = client.get("/api/public/taxonomy").json()
    cats = [c["key"] for c in tax["categories"]]
    assert [p["key"] for p in tax["providers"]] == ["devlet", "izmir"]
    # Liste önce devlet, sonra İzmir; her kurumun içinde tür sırasına göre gelir
    provs = [s["provider"] for s in sups]
    assert provs == sorted(provs, key=["devlet", "izmir"].index)
    for p in ("devlet", "izmir"):
        order = [cats.index(s["category"]) for s in sups if s["provider"] == p]
        assert order == sorted(order)
    assert all(s["category"] in cats for s in sups)
    by = {s["name"]: s for s in sups}
    assert by["Engelli Aylığı (2022 Sayılı Kanun)"]["provider"] == "devlet" and by["Engelli Aylığı (2022 Sayılı Kanun)"]["category"] == "maddi"
    assert by["Ücretsiz Erişilebilir Toplu Ulaşım Hizmeti"]["category"] == "ulasim"
    assert by["Manuel Tekerlekli Sandalye"]["category"] == "medikal"
    # Devlet desteklerine sistem üzerinden başvuru alınmaz
    assert all(not s["online_application"] for s in sups if s["provider"] == "devlet")
    hc, _ = login(client, MEHMET)
    aylik = _sup(client.get("/api/citizen/supports", headers=hc).json(), "Engelli Aylığı (2022 Sayılı Kanun)")
    assert aylik["info_only"] and client.post("/api/citizen/applications", json={"support_id": aylik["id"]}, headers=hc).status_code == 400
