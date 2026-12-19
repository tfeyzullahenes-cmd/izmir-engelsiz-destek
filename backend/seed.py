"""Demo veritabanını sıfırlar ve örnek (tamamen kurgusal) verilerle doldurur.

Kullanım:  python backend/seed.py
UYARI: Mevcut tüm tabloları siler! Yalnızca geliştirme/demo ortamında kullanın.
"""
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import models as m  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.security import hash_password  # noqa: E402
import devlet_data as dvd  # noqa: E402
import izmir_data as izd  # noqa: E402

random.seed(42)
TODAY = date.today()
NOW = datetime.now()

PW_ADMIN = "Admin123"
PW_STAFF = "Personel123"
PW_CITIZEN = "Vatandas123"
PW_GUARDIAN = "Vasi1234"


def make_tc(base9: str) -> str:
    d = [int(c) for c in base9]
    d10 = ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10
    d11 = (sum(d) + d10) % 10
    return f"{base9}{d10}{d11}"


DISTRICTS = izd.IZMIR_DISTRICTS
FIRST = ["Hasan", "Elif", "Murat", "Emine", "Mustafa", "Hatice", "Ahmet", "Fadime", "Hüseyin", "Merve",
         "İbrahim", "Selin", "Osman", "Büşra", "Yusuf", "Esra", "Kemal", "Derya", "Serkan", "Gül",
         "Oğuz", "Sevgi", "Burak", "Nermin"]
LAST = ["Aydın", "Öztürk", "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç", "Kurt",
        "Özdemir", "Şimşek", "Polat", "Erdoğan", "Yıldız", "Yıldırım", "Güneş", "Bulut", "Aksoy", "Tekin"]
DISABILITIES = ["Ortopedik engel", "İşitme engeli", "Görme engeli", "Zihinsel engel", "Kronik hastalık",
                "Dil ve konuşma engeli", "Ruhsal ve duygusal engel", "Çoklu engel"]
HOSPITALS = ["İzmir Şehir Hastanesi", "Tepecik Eğitim ve Araştırma Hastanesi", "Dokuz Eylül Üniversitesi Hastanesi",
             "Ege Üniversitesi Hastanesi", "Atatürk Eğitim ve Araştırma Hastanesi"]
CLINICS = ["Fizik Tedavi ve Rehabilitasyon", "Kulak Burun Boğaz", "Göz Hastalıkları", "Nöroloji",
           "Çocuk Psikiyatrisi", "Ortopedi ve Travmatoloji"]


def reset():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def main():
    reset()
    db = SessionLocal()
    pw_cache = {p: hash_password(p) for p in (PW_ADMIN, PW_STAFF, PW_CITIZEN, PW_GUARDIAN)}

    def user(tc, role, fn, ln, phone, pw):
        u = m.User(tc_no=tc, password_hash=pw_cache[pw], role=role, first_name=fn, last_name=ln, phone=phone,
                   created_at=NOW - timedelta(days=300))
        db.add(u)
        db.flush()
        return u

    # ---- Yönetici ve personel
    admin = user("10000000078", m.ROLE_ADMIN, "Sistem", "Yöneticisi", "0232 000 00 01", PW_ADMIN)
    db.add(m.StaffProfile(user_id=admin.id, title="Sistem Yöneticisi", department="Bilgi İşlem", province="İzmir"))
    staff1 = user("20000000114", m.ROLE_STAFF, "Deniz", "Acar", "0232 000 00 11", PW_STAFF)
    db.add(m.StaffProfile(user_id=staff1.id, title="Sosyal Çalışmacı", department="Engelli Çalışmaları Şube Müdürlüğü", province="İzmir"))
    staff2 = user("20000000282", m.ROLE_STAFF, "Can", "Yurt", "0232 000 00 12", PW_STAFF)
    db.add(m.StaffProfile(user_id=staff2.id, title="Medikal Malzeme Sorumlusu", department="Engelli Çalışmaları Şube Müdürlüğü", province="İzmir"))
    staff = [staff1, staff2]

    # ---- Medikal malzemeler ve stok (stok miktarları demo amaçlıdır)
    devices = {}
    for name, typ, qty in izd.DEVICES:
        d = m.Device(name=name, device_type=typ, description="Kaynak: izmir.bel.tr Medikal Malzeme Desteği")
        db.add(d)
        db.flush()
        db.add(m.Inventory(device_id=d.id, quantity=qty, warehouse="Engelli Çalışmaları Şube Müdürlüğü Deposu"))
        devices[name] = d

    # ---- Hak ve destekler (yalnızca izmir.bel.tr sayfalarındaki bilgiler)
    supports = {}
    for spec in [*dvd.SUPPORTS, *izd.SUPPORTS]:
        spec = dict(spec)
        spec.setdefault("provider", "izmir")
        dev = spec.pop("device", None)
        sp = m.RightSupport(device_id=devices[dev].id if dev else None, **spec)
        db.add(sp)
        db.flush()
        supports[sp.name] = sp

    # ---- Hizmet merkezleri ve birimler
    for i, (grp, name, desc, addr, dist, phone, email, how) in enumerate(izd.CENTERS):
        db.add(m.ServiceUnit(group=grp, name=name, description=desc, address=addr, district=dist, phone=phone,
                             email=email, how_to=how, sort_order=i))

    # ---- Vatandaşlar
    def citizen(tc, fn, ln, phone, prov, dist, dis, rate, income, birth, rep_start, rep_end, created_days_ago=300,
                remarks=None, insured=True):
        u = user(tc, m.ROLE_CITIZEN, fn, ln, phone, PW_CITIZEN)
        u.created_at = NOW - timedelta(days=created_days_ago)
        db.add(m.CitizenProfile(user_id=u.id, birth_date=birth, disability_type=dis, disability_rate=rate,
                                province=prov, district=dist, household_income=income, has_health_insurance=insured))
        db.add(m.DisabilityReport(citizen_user_id=u.id, report_no=f"SKR-{random.randint(100000, 999999)}",
                                  hospital=random.choice(HOSPITALS), disability_rate=rate,
                                  start_date=rep_start, end_date=rep_end, remarks=remarks))
        for i in range(random.randint(1, 3)):
            db.add(m.ClinicCheck(citizen_user_id=u.id, check_date=TODAY - timedelta(days=random.randint(20, 700)),
                                 clinic=f"{random.choice(HOSPITALS)} - {random.choice(CLINICS)}",
                                 notes=random.choice(["Rutin kontrol.", "Tedaviye devam önerildi.", "Cihaz uyumu değerlendirildi.", None])))
        db.flush()
        db.refresh(u)
        return u

    ayse = citizen("30000000182", "Ayşe", "Yılmaz", "0532 111 22 33", "İzmir", "Konak", "Ortopedik engel", 72, 18000,
                   date(1979, 4, 12), TODAY - timedelta(days=700), TODAY + timedelta(days=45), remarks="akulu_sandalye")
    # Ayşe'nin eski raporu da görünsün
    db.add(m.DisabilityReport(citizen_user_id=ayse.id, report_no="SKR-104455", hospital="Ege Üniversitesi Hastanesi",
                              disability_rate=60, start_date=TODAY - timedelta(days=1800), end_date=TODAY - timedelta(days=701)))
    mehmet = citizen("30000000250", "Mehmet", "Demir", "0533 444 55 66", "İzmir", "Karşıyaka", "Görme engeli", 48, 26000,
                     date(1965, 9, 3), TODAY - timedelta(days=400), TODAY + timedelta(days=700), remarks="bez_kullanir")
    zeynep = citizen("30000000328", "Zeynep", "Kaya", "0534 777 88 99", "İzmir", "Bornova", "Zihinsel engel", 85, 14000,
                     date(2008, 1, 25), TODAY - timedelta(days=900), None, remarks="agir_surekli", insured=False)

    others = []
    for i in range(24):
        prov = "İzmir"
        dist = random.choice(DISTRICTS)
        rate = random.choice([22, 35, 42, 48, 55, 60, 64, 70, 76, 82, 90, 96])
        rep_start = TODAY - timedelta(days=random.randint(100, 1400))
        rep_end = None if rate >= 80 and random.random() < 0.5 else rep_start + timedelta(days=random.choice([730, 1095, 1825]))
        u = citizen(make_tc(f"5000000{i + 10:02d}"), FIRST[i], random.choice(LAST), f"05{random.randint(30, 55)} {random.randint(100, 999)} {random.randint(10, 99)} {random.randint(10, 99)}",
                    prov, dist, random.choice(DISABILITIES), rate, random.choice([9000, 14000, 19000, 24000, 32000, 45000]),
                    date(random.randint(1950, 2012), random.randint(1, 12), random.randint(1, 28)), rep_start, rep_end,
                    created_days_ago=random.randint(240, 330),
                    remarks=",".join(k for k in m.REPORT_REMARKS if random.random() < 0.3) or None,
                    insured=random.random() < 0.7)
        others.append(u)

    # ---- Vasiler
    ali = user("40000000150", m.ROLE_GUARDIAN, "Ali", "Kaya", "0535 222 33 44", PW_GUARDIAN)
    db.add(m.GuardianRelationship(guardian_user_id=ali.id, citizen_user_id=zeynep.id, relation_type="Baba (yasal vasi)",
                                  legal_document_ref="İzmir 5. Sulh Hukuk Mah. 2024/312 E.", status=m.GUARDIAN_ACTIVE,
                                  created_by=staff1.id, verified_by=staff1.id, verified_at=NOW - timedelta(days=200),
                                  created_at=NOW - timedelta(days=201), note="Vesayet kararı aslı görülerek doğrulandı."))
    fatma = user(make_tc("400000002"), m.ROLE_GUARDIAN, "Fatma", "Şahin", "0536 555 66 77", PW_GUARDIAN)
    db.add(m.GuardianRelationship(guardian_user_id=fatma.id, citizen_user_id=others[0].id, relation_type="Kızı",
                                  status=m.GUARDIAN_PENDING, created_by=others[0].id, created_at=NOW - timedelta(days=2)))
    # Ali aynı zamanda Ayşe Yılmaz'ın yakını olarak bekleyen bir talepte
    db.add(m.GuardianRelationship(guardian_user_id=ali.id, citizen_user_id=ayse.id, relation_type="Kardeşi",
                                  status=m.GUARDIAN_PENDING, created_by=ayse.id, created_at=NOW - timedelta(days=1)))

    # ---- Başvurular
    def application(cit, sup_name, created, path, actor=None, note_citizen=None, delivery=None):
        """path: [(status, note, days_after_created)]"""
        sup = supports[sup_name]
        a = m.Application(citizen_user_id=cit.id, support_id=sup.id, status=m.STATUS_RECEIVED, created_at=created,
                          updated_at=created, citizen_note=note_citizen, submitted_by=cit.id)
        db.add(a)
        db.flush()
        db.add(m.ApplicationStatusHistory(application_id=a.id, status=m.STATUS_RECEIVED, changed_by=cit.id, changed_at=created))
        actor = actor or random.choice(staff)
        t = created
        for st, note, days in path:
            t = created + timedelta(days=days, hours=random.randint(1, 7))
            if t > NOW:
                t = NOW - timedelta(hours=1)
            db.add(m.ApplicationStatusHistory(application_id=a.id, status=st, note=note, changed_by=actor.id, changed_at=t))
            a.status = st
            a.updated_at = t
            a.assigned_staff_id = actor.id
            if note:
                a.last_staff_note = note
            if st in m.FINAL_STATUSES:
                a.decided_at = t
        if a.status == m.STATUS_APPROVED and sup.device_id and delivery:
            dev = db.get(m.Device, sup.device_id)
            d = m.DeviceDelivery(application_id=a.id, device_id=dev.id, status=delivery, created_at=t, updated_by=actor.id)
            if delivery in (m.DELIVERY_SHIPPED, m.DELIVERY_DELIVERED):
                d.cargo_company = random.choice(["PTT Kargo", "Yurtiçi Kargo", "Aras Kargo"])
                d.tracking_no = f"TR{random.randint(1000000000, 9999999999)}"
                d.shipped_at = min(t + timedelta(days=3), NOW)
            if delivery == m.DELIVERY_DELIVERED:
                d.delivered_at = min(t + timedelta(days=6), NOW)
            db.add(d)
        return a

    def ago(days):
        return NOW - timedelta(days=days, hours=random.randint(0, 10))

    # Ayşe: teslim edilmiş manuel sandalye (3 yılda bir kuralı), eksik belge bekleyen akülü sandalye
    application(ayse, "Manuel Tekerlekli Sandalye", ago(210),
                [(m.STATUS_REVIEW, None, 2), (m.STATUS_APPROVED, "Sosyal değerlendirme olumlu bulundu.", 6)], staff2,
                delivery=m.DELIVERY_DELIVERED)
    application(ayse, "Akülü Tekerlekli Sandalye", ago(14),
                [(m.STATUS_REVIEW, None, 2), (m.STATUS_MISSING, "Sosyal Güvenlik Müdürlüğünden hanede yaşayanların sosyal "
                  "güvencesini gösterir belge yüklenmelidir.", 4)], staff1,
                note_citizen="Manuel sandalyeyi kollarımla kullanmakta zorlanıyorum.")
    application(ayse, "Evde Sağlık ve Bakım Hizmeti", ago(3), [(m.STATUS_REVIEW, None, 1)], staff1)
    # Mehmet: kargodaki baston, sağlık güvencesi nedeniyle reddedilen hasta bezi, yeni bayram yardımı başvurusu
    application(mehmet, "Görme Engelli Bastonu", ago(25),
                [(m.STATUS_REVIEW, None, 2), (m.STATUS_APPROVED, "Sosyal değerlendirme olumlu bulundu.", 8)], staff2,
                delivery=m.DELIVERY_SHIPPED)
    application(mehmet, "Yetişkin Hasta Bezi", ago(160),
                [(m.STATUS_REVIEW, None, 3), (m.STATUS_REJECTED, "Yetişkin hasta bezi desteği sağlık güvencesi bulunmayan "
                  "vatandaşlarla sınırlıdır; sağlık güvenceniz bulunduğu için başvurunuz uygun bulunmamıştır.", 12)], staff1)
    application(mehmet, "Bayram Nakdi ve Ayni Yardımı", ago(1), [])
    # Zeynep (vasi Ali Kaya): teslim edilmiş havalı yatak, incelemedeki hasta yatağı
    application(zeynep, "Havalı Yatak", ago(95),
                [(m.STATUS_REVIEW, None, 1), (m.STATUS_APPROVED, None, 5)], staff2, delivery=m.DELIVERY_DELIVERED)
    application(zeynep, "Hasta Yatağı ve Hasta Önü Yemek Masası", ago(9), [(m.STATUS_REVIEW, None, 2)], staff1,
                note_citizen="Başvuru vasisi tarafından yapılmıştır.")

    # Diğer vatandaşlar - geçmiş 8 aya yayılmış başvurular
    support_names = [n for n, sp in supports.items() if sp.online_application]
    for cit in others:
        prof_rate = db.get(m.User, cit.id).citizen_profile.disability_rate
        for _ in range(random.randint(1, 4)):
            choices = [n for n in support_names if supports[n].min_disability_rate <= prof_rate]
            if not choices:
                continue
            sup_name = random.choice(choices)
            days_ago = random.randint(1, 240)
            created = ago(days_ago)
            r = random.random()
            review = random.randint(1, 4)
            final = review + random.randint(3, 25)
            if days_ago < 3:
                path = []
            elif days_ago < 10 and r < 0.6:
                path = [(m.STATUS_REVIEW, None, review)]
            elif r < 0.12:
                path = [(m.STATUS_REVIEW, None, review), (m.STATUS_MISSING, "Talep dilekçesi ve kimlik fotokopisi yüklenmelidir.", review + 2)]
            elif r < 0.32:
                path = [(m.STATUS_REVIEW, None, review), (m.STATUS_REJECTED, random.choice([
                    "Sosyal değerlendirme sonucunda başvurunuz olumlu bulunmamıştır.",
                    "Raporda bu malzeme için gereken ibare bulunmamaktadır.",
                    "Aynı malzeme için yenileme süresi dolmamıştır."]), final)]
            else:
                path = [(m.STATUS_REVIEW, None, review), (m.STATUS_APPROVED, None, final)]
            delivery = None
            if supports[sup_name].device_id:
                delivery = random.choice([m.DELIVERY_DELIVERED, m.DELIVERY_DELIVERED, m.DELIVERY_SHIPPED, m.DELIVERY_PREPARING, None])
            application(cit, sup_name, created, path, delivery=delivery)

    # ---- Birkaç denetim kaydı
    for u, act in [(admin, "giris"), (staff1, "giris"), (staff2, "giris"), (staff1, "vasi_yetkilendirme")]:
        db.add(m.AuditLog(user_id=u.id, role=u.role, action=act, entity="user", entity_id=u.id,
                          details="Demo verisi", ip_address="127.0.0.1", created_at=NOW - timedelta(days=random.randint(1, 30))))

    db.commit()
    db.close()

    print("Demo veritabanı hazır.\n")
    rows = [
        ("Yönetici (Admin)", "Sistem Yöneticisi", "10000000078", PW_ADMIN),
        ("Personel", "Deniz Acar", "20000000114", PW_STAFF),
        ("Personel", "Can Yurt", "20000000282", PW_STAFF),
        ("Vatandaş", "Ayşe Yılmaz", "30000000182", PW_CITIZEN),
        ("Vatandaş", "Mehmet Demir", "30000000250", PW_CITIZEN),
        ("Vatandaş", "Zeynep Kaya", "30000000328", PW_CITIZEN),
        ("Vasi", "Ali Kaya", "40000000150", PW_GUARDIAN),
        ("Vasi", "Fatma Şahin", make_tc("400000002"), PW_GUARDIAN),
    ]
    for r in rows:
        print(f"  {r[0]:<18} {r[1]:<18} T.C.: {r[2]}   Şifre: {r[3]}")
    print(f"\n  + {len(others)} rastgele vatandaş (şifre: {PW_CITIZEN}), örn. T.C.: {others[1].tc_no}")


if __name__ == "__main__":
    main()
