# İZED – İzmir Engelsiz Destek: Claude için proje notları

Bu dosya, projede çalışacak Claude oturumlarına bağlam verir. Kullanıcıyla Türkçe konuş.

## Proje nedir?

İzmir Büyükşehir Belediyesi'ne sunulmak üzere geliştirilen, engelli vatandaşlara yönelik **başvuru, takip ve
bilgilendirme portalı (prototip)**. Bir üniversite projesi olarak başladı ("Engelsiz Destek", ayrı depo:
`tfeyzullahenes-cmd/engelsiz-destek`, Render'da yayında). Hocanın isteğiyle İzmir'e uyarlanmış bu sürüm **ayrı bir
depo ve ayrı bir site** olarak geliştiriliyor. Eski depoya ve eski canlı siteye dokunma.

Roller: vatandaş, vasi/yetkili yakın, personel, yönetici. Ayrıntılı özellik listesi ve demo hesaplar: `README.md`.

## Teknoloji

- Backend: Python, FastAPI, SQLAlchemy (`backend/app/`). Veritabanı: yerelde SQLite, üretimde PostgreSQL.
- Frontend: derleme adımı olmayan düz HTML/CSS/JS tek sayfa uygulama (`frontend/`), FastAPI sunar. React vb. ekleme.
- Tasarım: eski projeyle aynı görsel dil (Google Stitch tasarımı, Wix Madefor Display + Instrument Sans,
  Material Symbols). Açık/gece modu, yazı büyütme, ekran okuyucu etiketleri, klavye ile kullanım korunmalı.
- Logo: `frontend/img/` (İZED kalp işareti). "İZED" yazısı görsel değil HTML metni (gece modunda okunur kalsın diye).

## İçerik kuralları (önemli)

- **İzmir destekleri** (`backend/izmir_data.py`) yalnızca şu dört izmir.bel.tr sayfasından alınmıştır; kullanıcı
  "ekleme veya çıkarma yapmadan" istedi. Sayfada olmayan tutar, gelir eşiği veya şart **uydurma**.
  - Medikal Malzeme Desteği: https://www.izmir.bel.tr/tr/medikal-malzeme-destegi/903/4126 (çelişkide bu esas)
  - Engelli Vatandaşlarımıza Yönelik Yardımlar: https://www.izmir.bel.tr/tr/Projeler/engelli-vatandaslarimiza-yonelik-yardimlar/2766/4
  - Maddi Destekler: https://www.izmir.bel.tr/tr/maddi-destekler/483/1083
  - Engelli Hizmet Merkezlerimiz: https://www.izmir.bel.tr/tr/engelli-hizmet-merkezlerimiz/31/307
- **Devlet destekleri** (`backend/devlet_data.py`) aile.gov.tr "Sıkça Sorulan Sorular" sayfalarından alınmıştır. Hepsi
  bilgilendirme amaçlıdır (`online_application=False`); başvuru ilgili kamu kurumuna yapılır.
- Her desteğin `source_url` alanı vardır ve ekranda "Kaynak" bağlantısı olarak gösterilir. Yeni destek eklerken
  resmi bir kaynak bul, metni ona sadık yaz ve kaynağı ekle.
- Fiyat/bütçe/gider raporları bilerek kaldırıldı (kaynaklarda fiyat yok). Çölyak/fenilketonüri Şehir Kart desteği
  kullanıcının kararıyla bu sürümde yok.

## Sınıflandırma

Destekler iki düzeyde gruplanır (`backend/app/models.py`):
- `provider`: `devlet` | `izmir` → ekranlarda ayrı başlıklar ("Devlet destekleri" kırmızı, "İzmir Büyükşehir
  Belediyesi destekleri" mavi).
- `category`: `maddi`, `ulasim`, `medikal`, `bakim`, `vergi`, `indirim`, `sosyal`, `diger`, `belge`.
  Sıralama `SUPPORT_CATEGORIES` sözlüğünün sırasıdır.

## İş kuralları (`backend/app/services.py` → `eligibility`)

Ön uygunluk: İzmir'de ikamet, geçerli rapor (gerekiyorsa), rapor ibaresi (`agir_surekli`, `akulu_sandalye`,
`bez_kullanir`), sağlık güvencesi olmaması (hasta bezi), yenileme süresi (`renewal_months`) ve "bir kez" kuralı
(`once_only`). Nihai karar personelin "Sosyal değerlendirme" adımıdır (`inceleniyor` durumunun etiketi).

## Çalıştırma ve test

```bash
pip install -r backend/requirements.txt
python backend/seed.py                      # demo verisi (tüm tabloları siler)
python -m uvicorn app.main:app --app-dir backend --port 8000
python -m pytest backend/tests -q           # her değişiklikten sonra çalıştır
```

Arayüz değişikliklerini tarayıcıda (gündüz + gece modu, dar ekran) ekran görüntüsüyle kontrol et.

## Sunucusuz demo (Claude sayfası)

`demo/` klasörü sitenin gerçek Python kodunu Pyodide ile tarayıcıda çalıştıran bir sürüm üretir (`python demo/build.py`
→ `demo/site/`, git'e girmez). Bu sürüm Claude'da bir sayfa (artifact) olarak açılıyor:
https://claude.ai/artifact/8fEnrmD8da7i6twuHKKCvL. Sitede değişiklik yaptıktan sonra `demo/build.py` ile yeniden üret
ve değişen dosyaları aynı sayfaya yükle. Not: Claude sayfaları `.whl`/`.zip` sunmadığı için Pyodide paketleri
`pyodide/packages.json` içinde base64 olarak taşınır; dış sunuculardan fetch engellidir.

## Çalışma şekli

- Kullanıcı yeni depoyu kendisi oluşturdu ve `main` dalına doğrudan gönderilmesini kabul etti. Büyük veya geri
  alınması zor değişikliklerden önce yine de kullanıcıya sor.
- Yayın (Render) henüz yapılmadı; `render.yaml` hazır. Eski siteyle karışmaması için ayrı veritabanı kullanılmalı.
