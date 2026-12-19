# Tarayıcı içi demo (sunucusuz)

Bu klasör, sitenin **sunucu gerektirmeyen** bir demo sürümünü üretir. Sitenin gerçek Python kodu
(FastAPI, SQLAlchemy, İzmir kuralları) [Pyodide](https://pyodide.org) ile doğrudan tarayıcıda çalışır.
Render gibi bir sunucuya ihtiyaç duymadan, örneğin bir Claude sayfası olarak açılabilir.

```powershell
python demo\build.py
python -m http.server 8765 --directory demo\site
```

Ardından http://localhost:8765 adresini açın. İlk açılış 10–20 saniye sürer.

## Nasıl çalışır?

- `boot.html`: Pyodide'yi başlatır, uygulama kodunu tarayıcının sanal dosya sistemine yazar ve `/api/` ile
  başlayan `fetch` isteklerini doğrudan FastAPI uygulamasına yönlendirir. Arayüz dosyalarına dokunulmaz.
- `demo_bridge.py`: Uygulamayı Pyodide'ye uyarlar. Tarayıcıda iş parçacığı olmadığı için FastAPI'nin
  threadpool çağrılarını doğrudan çalıştırır, bellekte SQLite ile demo verisini yükler. Pyodide'de OpenSSL
  olmadığından PBKDF2 için saf Python yedeği kullanır (demo için düşük iterasyon sayısıyla).
- `build.py`: Pyodide sürümünü ve gereken paketleri indirir, `demo/site/` klasörünü üretir.

## Sınırlamalar

- Veriler sayfa yenilenince sıfırlanır (demo verisiyle yeniden başlar).
- Claude sayfalarında belge indirme çalışmaz (sayfa dosya indirmeye izin vermez); belge yükleme çalışır.
- Üretim kullanımı için değildir; gerçek kurulum için ana README'deki adımları izleyin.
