<p align="center"><img src="frontend/img/logo-full.png" alt="İZED – İzmir Engelsiz Destek logosu" width="220"></p>

# İZED – İzmir Engelsiz Destek

İzmir Büyükşehir Belediyesi'nin engelli vatandaşlara yönelik medikal malzeme, maddi destek ve hizmetleri için
**başvuru, takip ve bilgilendirme portalı (prototip)**. Vatandaş, vasi/yetkili yakın, personel ve yönetici rolleri vardır.

Bu proje, "Engelsiz Destek" projesinin aynı tasarım ve altyapı üzerine kurulmuş İzmir sürümüdür.
Hizmet kataloğundaki tüm bilgiler yalnızca aşağıdaki dört izmir.bel.tr sayfasından alınmıştır
(ayrıntılar `backend/izmir_data.py` dosyasında, her hizmetin yanında kaynak bağlantısıyla):

| Sayfa | Siteye aktarılan içerik |
|---|---|
| [Medikal Malzeme Desteği](https://www.izmir.bel.tr/tr/medikal-malzeme-destegi/903/4126) | 7 medikal malzeme, yenileme süreleri, rapor ibareleri, belgeler, iletişim |
| [Engelli Vatandaşlarımıza Yönelik Yardımlar](https://www.izmir.bel.tr/tr/Projeler/engelli-vatandaslarimiza-yonelik-yardimlar/2766/4) | Pediatrik tekerlekli sandalye |
| [Maddi Destekler](https://www.izmir.bel.tr/tr/maddi-destekler/483/1083) | Bayram yardımı, su indirimi, ücretsiz ulaşım, yaz spor okulları, görme engelliler kent rehberi, evde sağlık ve bakım |
| [Engelli Hizmet Merkezlerimiz](https://www.izmir.bel.tr/tr/engelli-hizmet-merkezlerimiz/31/307) | 13 merkez ve birim: adres, telefon, e-posta, hizmetler |

Site ayrıca **devletin sağladığı destekleri** ayrı bir başlık altında gösterir. Bunlar T.C. Aile ve Sosyal Hizmetler
Bakanlığı'nın [aile.gov.tr](https://aile.gov.tr/sss/engelli-ve-yasli-hizmetleri-genel-mudurlugu/) "Sıkça Sorulan Sorular"
sayfalarından alınmıştır (`backend/devlet_data.py`). Devlet destekleri için başvuru ilgili kamu kurumuna yapıldığından
sistem üzerinden başvuru alınmaz; şartlar, belgeler ve başvuru yeri gösterilir.

Destekler iki düzeyde gruplanır:

- **Kurum:** Devlet destekleri (20) · İzmir Büyükşehir Belediyesi destekleri (14)
- **Tür:** Maddi destekler · Ulaşım destekleri · Medikal malzeme destekleri · Bakım ve sağlık hizmetleri · Vergi indirimleri ve muafiyetler · İndirimler ve ücretsiz hizmetler · Sosyal, kültürel ve sportif destekler · Konut, eğitim ve diğer haklar · Belgeler ve kartlar

İki İzmir sayfası arasında fark olduğunda "Medikal Malzeme Desteği" sayfası esas alınmıştır. Sayfalarda tutar, fiyat veya gelir
eşiği bulunmadığı için sistemde de yoktur. Bu nedenle eski projedeki bütçe ve gider raporları kaldırılmıştır.
Çölyak ve fenilketonüri hastalarına İzmir Şehir Kart bakiye yüklemesi bu sürüme alınmamıştır.

- **Backend:** Python + FastAPI + SQLAlchemy
- **Veritabanı:** PostgreSQL (üretim); kurulum gerektirmeden denemek için varsayılan olarak SQLite
- **Frontend:** Derleme adımı gerektirmeyen, FastAPI tarafından sunulan duyarlı tek sayfa uygulama (HTML/CSS/JS)

## Hızlı başlangıç (Windows)

```powershell
.\baslat.ps1
```

Ardından tarayıcıda **http://localhost:8000** adresini açın. API dokümantasyonu: http://localhost:8000/docs

> PowerShell betik çalıştırmayı engellerse: `powershell -ExecutionPolicy Bypass -File .\baslat.ps1`

Elle kurulum:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
.\.venv\Scripts\python backend\seed.py
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

Demo verisini sıfırlamak için: `.\baslat.ps1 -Sifirla` (veya `python backend\seed.py`). **Seed betiği tüm tabloları siler.**

## Demo hesaplar

Kişi ve başvuru verileri kurgusaldır; stok miktarları demo amaçlıdır. Giriş ekranındaki **Demo hesaplar** bölümünden tek tıkla doldurulabilir.

| Rol | Ad Soyad | T.C. kimlik no | Şifre | Ne görmeli? |
|---|---|---|---|---|
| Yönetici | Sistem Yöneticisi | `10000000078` | `Admin123` | Genel bakış, kullanıcılar, hak/destek tanımları, denetim kayıtları + tüm personel ekranları |
| Personel | Deniz Acar | `20000000114` | `Personel123` | Başvuru değerlendirme, vatandaş kayıtları (rapor ibareleri, sağlık güvencesi), vasi doğrulama, malzeme/stok, teslimat, raporlar |
| Personel | Can Yurt | `20000000282` | `Personel123` | (Medikal malzeme sorumlusu) |
| Vatandaş | Ayşe Yılmaz | `30000000182` | `Vatandas123` | Raporu 45 gün içinde bitiyor; manuel sandalye 3 yıl dolmadan yeniden alınamıyor; akülü sandalye başvurusunda *eksik belge* |
| Vatandaş | Mehmet Demir | `30000000250` | `Vatandas123` | Kargodaki görme engelli bastonu; sağlık güvencesi olduğu için reddedilen hasta bezi başvurusu |
| Vatandaş | Zeynep Kaya | `30000000328` | `Vatandas123` | Süresiz, "ağır ve sürekli" ibareli rapor; havalı yatak bir kez verildiği için tekrar alınamıyor; vasisi tanımlı |
| Vasi | Ali Kaya | `40000000150` | `Vasi1234` | Zeynep Kaya için **aktif** yetki, Ayşe Yılmaz için **doğrulama bekleyen** talep |
| Vasi | Fatma Şahin | `40000000228` | `Vasi1234` | Doğrulama bekleyen talep (personel onaylayınca erişim açılır) |

Ayrıca İzmir'in ilçelerine dağılmış 24 rastgele vatandaş (şifre `Vatandas123`, T.C. örn. `50000001118`) ve son 8 aya yayılmış başvurular oluşturulur.

## İzmir'e özgü kurallar

Sistem, sayfalarda yazan şartları başvuru öncesinde **ön uygunluk** olarak kontrol eder. Nihai karar, sayfalarda belirtildiği
gibi başvurunun ardından yapılan **sosyal değerlendirme** ile personel tarafından verilir.

- **İkamet:** Destekler İzmir'de ikamet edenlere verilir.
- **Yenileme süreleri:** Akülü sandalye 5 yılda, akü 2 yılda, manuel sandalye 3 yılda bir. Hasta yatağı ve yemek masası ile havalı yatak bir kez verilir. Süre dolmadan yeni başvuru yapılamaz ve vatandaşa yeniden başvuru tarihi gösterilir.
- **Rapor ibareleri:** "Ağır ve sürekli engelli" (hasta yatağı, havalı yatak), "akülü tekerlekli sandalye kullanır" (akülü sandalye), "bez kullanır" (hasta bezi). Personel rapor eklerken ibareleri işaretler.
- **Sağlık güvencesi:** Yetişkin hasta bezi yalnızca sağlık güvencesi olmayanlara verilir.
- **Bilgilendirme hizmetleri:** Su indirimi (İzsu), ücretsiz toplu ulaşım, yaz spor okulları ve kent rehberi için sistem üzerinden başvuru alınmaz; şartlar, belgeler ve iletişim bilgisi gösterilir.

## Özellikler

**Herkese açık (giriş gerekmez)**
- **Hizmet rehberi:** Devlet ve İzmir Büyükşehir Belediyesi destekleri ayrı başlıklar altında, türlerine göre gruplanmış; şartlar, gerekli belgeler, başvuru yeri, iletişim ve kaynak bağlantısı; kuruma ve türe göre süzme, arama
- **Hizmet merkezleri:** Engelli hizmet merkezleri ve birimlerinin adres, telefon ve e-posta bilgileri

**Vatandaş**
- T.C. kimlik no (algoritma doğrulamalı) + şifre ile kayıt/giriş, KVKK onayı
- Kişisel/engellilik profili, sağlık güvencesi bilgisi, rapor bitiş uyarısı, rapor ibareleri ve klinik kontrol geçmişi
- Profile göre ön uygunluğu hesaplanmış destek listesi ve başvuru (aynı desteğe ikinci açık başvuru engellenir)
- Başvuru durum geçmişi, eksik belge/ret açıklamaları, belge yükleme (PDF/JPG/PNG, içerik doğrulamalı)
- Eksik belge yüklenince başvuru otomatik olarak yeniden sosyal değerlendirmeye döner
- Medikal malzeme teslimatı ve kargo takip bilgisi
- Vasi/yetkili yakın ekleme talebi ve yetkiyi sona erdirme

**Vasi / yetkili yakın**
- Kendi T.C. ve şifresiyle giriş; yalnızca **aktif (doğrulanmış)** yetkisi olan kişilerin hesabına erişim
- Seçilen kişi adına başvuru, belge yükleme ve takip

**Personel**
- Filtrelenebilir başvuru listesi, durum geçiş kuralları (ret/eksik belgede açıklama zorunlu)
- Vatandaş kaydı görüntüleme/düzenleme, ibareli rapor ve klinik kontrol ekleme
- Vasi taleplerini doğrulama/reddetme/sona erdirme, belgeli vasi tanımlama
- Medikal malzeme stok yönetimi; onaylı başvuruda stoktan düşme → temin → kargo → teslim
- Raporlar: aylık başvuru sayısı, ilçe bazlı dağılım, desteğe göre başvurular, teslim edilen malzemeler, ortalama sonuçlandırma süresi

**Yönetici**
- Kullanıcı oluşturma/düzenleme/pasifleştirme/şifre sıfırlama
- Hak ve destek ekleme/düzenleme/kaldırma: kurum (devlet / İzmir), tür, birim, yenileme süresi, rapor ibaresi, sağlık güvencesi şartı, çevrimiçi başvuru, başvuru yeri, iletişim, kaynak
- Sonuçlanmış başvurulara gerekçeli müdahale
- Denetim kayıtları (girişler, hassas kayıt görüntülemeleri, durum değişiklikleri, müdahaleler)

**Güvenlik ve erişilebilirlik**
- Rol tabanlı erişim; vatandaş yalnızca kendi kaydını, vasi yalnızca yetkili olduğu kaydı görür
- PBKDF2-SHA256 parola özetleme, JWT oturum, 5 hatalı denemede geçici kilit
- Listelerde T.C. ve telefon maskeleme, güvenlik başlıkları
- Klavye ile tam kullanım, "içeriğe geç" bağlantısı, ekran okuyucu etiketleri, durumlar renk + ikon + metin ile
- Yazı boyutu büyütme ve gece modu; mobilde tablolar kart görünümüne döner

## PostgreSQL ile çalıştırma

```powershell
Copy-Item .env.example .env   # DATABASE_URL satırının başındaki # işaretini kaldırıp kendi bağlantınızı yazın, SECRET_KEY verin
.\.venv\Scripts\python backend\seed.py
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --port 8000
```

## Render'da yayınlama

`render.yaml` bir Render Blueprint tanımıdır (servis adı `izmir-engelsiz-destek`). Render panelinde
**New → Blueprint** ile bu depoyu seçin ve `DATABASE_URL` değerini girin. `AUTO_SEED=1` olduğu için veritabanı boşsa
ilk açılışta demo verisi yüklenir.

## Sunucusuz tarayıcı demosu

`demo/` klasörü, sitenin gerçek Python kodunu Pyodide ile tarayıcıda çalıştıran ve sunucu gerektirmeyen bir
demo sürümü üretir (`python demo\build.py`). Ayrıntılar: [demo/README.md](demo/README.md).

## Testler

```powershell
.\.venv\Scripts\python -m pytest backend\tests -q
```

Rol izolasyonu, kayıt doğrulamaları, tam başvuru akışı, vasi erişimi ve teslimat akışının yanında İzmir kuralları da test edilir:
herkese açık katalog ve merkezler, bilgilendirme hizmetlerine başvurunun engellenmesi, yenileme süresi, "bir kez" kuralı,
rapor ibaresi, sağlık güvencesi şartı ve İzmir ikamet şartı.

## Proje yapısı

```
backend/
  app/
    main.py            FastAPI uygulaması, güvenlik başlıkları, statik arayüz
    config.py          Ortam değişkenleri (.env)
    models.py          Veri modeli (users, citizen_profiles, rights_and_supports, service_units, ...)
    security.py        Parola özetleme, JWT, T.C. doğrulama, maskeleme
    deps.py            Yetkilendirme bağımlılıkları, denetim kaydı
    services.py        İş kuralları (durum geçişleri, ön uygunluk, yenileme süreleri)
    routers/           public, auth, citizen, guardian, staff, reports, admin
  izmir_data.py        izmir.bel.tr sayfalarından alınan hizmet kataloğu ve hizmet merkezleri
  devlet_data.py       aile.gov.tr sayfalarından alınan devlet destekleri
  seed.py              Demo verisi
  tests/               API testleri
frontend/              index.html, css/, js/ (main, public, citizen, staff, admin, api, ui)
demo/                  Sunucusuz tarayıcı demosu (Pyodide): build.py, boot.html, demo_bridge.py
```

## Üretim öncesi notlar

Bu bir prototiptir. Belediyede gerçek kullanım öncesinde e-Devlet/NVİ ile kimlik doğrulama, rapor ibarelerinin
e-Rapor sisteminden alınması, sosyal değerlendirme sürecinin birimle birlikte tanımlanması ve bildirim kanalları
netleştirilmelidir. Ayrıca `SECRET_KEY` sabit ve gizli verilmeli, uygulama HTTPS arkasında çalıştırılmalı, giriş kilidi çok süreçli
kurulumda Redis gibi paylaşımlı bir depoya taşınmalı, yedekleme ve veri saklama politikaları tanımlanmalıdır.
Demo hesaplar ve `seed.py` üretim ortamında kullanılmamalıdır.
