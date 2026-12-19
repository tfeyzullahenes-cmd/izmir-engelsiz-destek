"""Devletin (merkezi idarenin) engelli vatandaşlara sağladığı destekler.

Tüm bilgiler T.C. Aile ve Sosyal Hizmetler Bakanlığı'nın aile.gov.tr adresindeki "Sıkça Sorulan Sorular"
sayfalarından alınmıştır (her desteğin source_url alanında). Bu destekler için başvuru ilgili kamu kurumuna
yapılır; sistem üzerinden başvuru alınmaz (online_application=False).
"""

_SSS = "https://aile.gov.tr/sss/engelli-ve-yasli-hizmetleri-genel-mudurlugu/"
SRC_INDIRIM = _SSS + "engellilere-saglanan-diger-indirim-ve-muafiyetler/q-0001/"
SRC_AYLIK = _SSS + "sosyal-yardimlar/q-0001/"
SRC_MUHTAC = _SSS + "sosyal-yardimlar/q-0002/"
SRC_EVDE_BAKIM = _SSS + "sosyal-yardimlar/q-0004/"
SRC_ELEKTRIK = _SSS + "sosyal-yardimlar/q-0005/"
SRC_KIMLIK = _SSS + "engelliler-icin-kimlik-karti/q-0001/"
SRC_KIMLIK_HAKLAR = _SSS + "engelliler-icin-kimlik-karti/q-0007/"
SRC_GELIR_VERGISI = _SSS + "gelir-vergisi-indirimi/q-0001/"
SRC_OTV = _SSS + "engelliler-icin-motorlu-tasit-aliminda-sunulan-hizmet-ve-muafiyetler/q-0001/"
SRC_MTV = _SSS + "engelliler-icin-motorlu-tasit-aliminda-sunulan-hizmet-ve-muafiyetler/q-0006/"
SRC_OTOPARK = _SSS + "engelliler-icin-motorlu-tasit-aliminda-sunulan-hizmet-ve-muafiyetler/q-0010/"

BAKANLIK = "T.C. Aile ve Sosyal Hizmetler Bakanlığı"

# Engelli sağlık kurulu raporu ölçütü (kaynak sayfalardaki ortak ifade)
_RAPOR_OLCUTU = (
    "Yetişkinler için engelli sağlık kurulu raporunda (ESKR) %40 ve üzeri engel oranı; 18 yaş altı için ÇÖZGER'de "
    "Hafif Düzeyde ÖGV (40-49), Orta Düzeyde ÖGV (50-59), İleri Düzeyde ÖGV (60-69), Çok İleri Düzeyde ÖGV (70-79), "
    "Belirgin Özel Gereksinimi Vardır (80-89) veya Özel Koşul Gereksinimi Vardır (90-99) tanımlamalarından biri."
)


def _d(**kw):
    kw.setdefault("provider", "devlet")
    kw.setdefault("online_application", False)
    kw.setdefault("requires_report", False)
    return kw


SUPPORTS = [
    # ---- Maddi destekler
    _d(
        name="Engelli Aylığı (2022 Sayılı Kanun)", category="maddi", min_disability_rate=40,
        description="Sosyal güvenlik kurumlarından (SSK, Bağ-Kur, Emekli Sandığı) hiçbirine tabi olmayan ve muhtaçlığı "
                    "Sosyal Yardımlaşma ve Dayanışma Vakfı tarafından belgelenen, 18 yaşından büyük engellilere ya da "
                    "18 yaşından küçük engelli yakını bulunanlara verilen aylıktır. Hanenin toplam gelirinin (menkul-"
                    "gayrimenkul) hanede ikamet eden kişi sayısına bölünmesiyle bulunan tutarın net asgari ücretin üçte "
                    "birini geçmemesi gerekir. " + _RAPOR_OLCUTU,
        unit="Sosyal Yardımlaşma ve Dayanışma (SYD) Vakıfları",
        application_info="Aylık başvuruları kişinin ikametgâhının bulunduğu yerdeki Sosyal Yardımlaşma ve Dayanışma (SYD) "
                         "Vakfına yapılır. Başvurular en geç bir ay içinde sonuçlandırılır.",
        source_url=SRC_AYLIK,
    ),
    _d(
        name="Muhtaç Aylığı", category="maddi", min_disability_rate=40,
        description="Vakıflar Yönetmeliği hükümleri gereğince bağlanır ve Vakıflar Genel Müdürlüğü tarafından ödenir. "
                    "Ailenin sosyal güvencesinin ve herhangi bir gelir veya aylığının bulunmaması, kişinin mahkeme kararı "
                    "veya kanunla bakım altına alınmamış olması, ailenin gelir getirici taşınır ve taşınmaz malı olmaması "
                    "veya bunlardan elde edilen aylık ortalama gelirin Muhtaçlık Yönetmeliği ile belirlenen muhtaç aylığı "
                    "miktarını geçmemesi gerekir. " + _RAPOR_OLCUTU,
        unit="Vakıflar Genel Müdürlüğü",
        source_url=SRC_MUHTAC,
    ),
    _d(
        name="Evde Bakım Yardımı", category="maddi",
        description="Engelli bireyin bakımını evde üstlenen kişilere Aile ve Sosyal Hizmetler İl Müdürlüğü tarafından "
                    "ödenen destektir. Destek engelli bireyin kendisine değil, bakımını üstlenen akrabası, vasisi gibi "
                    "üçüncü kişilere yapılır.",
        required_documents="\n".join([
            "Hanede kişi başına düşen ortalama aylık gelirin, bir aylık net asgari ücret tutarının 2/3'ünden az olduğunun "
            "gelir testi raporu ile tespit edilmesi",
            "Heyet raporu veren hastanelerden alınan engelli sağlık kurulu raporunun ağır engelli kısmında “Evet” yazan bir "
            "ibare bulunması",
            "Engelli bireyin başkasının yardımı olmadan hayatını devam ettiremeyecek şekilde bakıma muhtaç olduğunun bakım "
            "heyeti raporu ile tespit edilmesi",
        ]),
        unit=BAKANLIK,
        application_info="Engelli bireyin ikametgâhının bulunduğu yerdeki Aile ve Sosyal Hizmetler İl Müdürlüğüne veya varsa "
                         "Sosyal Hizmet Merkezi Müdürlüğüne başvurulur. Müdürlüğün bulunmadığı yerlerde Kaymakamlığa başvuru "
                         "yapılabilir.",
        source_url=SRC_EVDE_BAKIM,
    ),
    _d(
        name="Elektrik Fatura Bedeli ve Kesintisiz Güç Kaynağı Desteği", category="maddi",
        description="Kronik hastalığı nedeniyle cihaza bağımlı şekilde hayatını sürdüren ve 3294 sayılı Kanun kapsamında Evde "
                    "Bakım Yardımı almayan hastaların yaşadığı hanelere verilir. Elektrik tüketim desteği (kullanılan cihazın "
                    "tüketim düzeyine göre aylık 200 TL'ye kadar), kesintisiz güç kaynağı desteği ve tek sefere mahsus birikmiş "
                    "elektrik borcu desteğini kapsar.",
        unit="Sosyal Yardımlaşma ve Dayanışma (SYD) Vakıfları",
        application_info="Gerekli raporlarla Sosyal Yardımlaşma ve Dayanışma Vakfına başvurulur. Başvuru engellinin/hastanın "
                         "vekili, vasisi veya velisi tarafından yapılabilir; bu kişilerin bulunmaması durumunda hastanın hanesinde "
                         "Vakıf personeli tarafından da başvuru yapılabilir.",
        source_url=SRC_ELEKTRIK,
    ),
    # ---- Ulaşım destekleri
    _d(
        name="Şehir İçi Ücretsiz Toplu Ulaşım", category="ulasim",
        description="Engelli kimlik kartına sahip engelliler için belediye otobüsleri, metro seferleri, Marmaray, otobüs, tramvay "
                    "ve deniz yollarının şehir içi seferleri ücretsizdir. “Ağır engelli” ibareli raporu olanların bir refakatçisi, "
                    "engelli kişi ile beraber olmak şartıyla ücretsiz ulaşımdan yararlanır. Ücretsiz seyahat hakkından "
                    "yararlandırılmama durumunda olayın geçtiği yerin Mülki İdare Amirliğine şikâyette bulunulabilir.",
        required_documents="Engelli kimlik kartı", unit=BAKANLIK, source_url=SRC_KIMLIK_HAKLAR,
    ),
    _d(
        name="TCDD Trenlerinde Ücretsiz Seyahat", category="ulasim",
        description="T.C. Devlet Demiryolları (TCDD), yüksek hızlı trenler (YHT) dâhil tüm koltuklu seferlerde engelli kimlik "
                    "kartı sahipleri için ücretsizdir. Engelli kimlik kartında ağır engelli ibaresi yer alıyorsa refakatçi de "
                    "ulaşım indiriminden faydalanır.",
        required_documents="Engelli kimlik kartı", unit="T.C. Devlet Demiryolları (TCDD)", source_url=SRC_KIMLIK_HAKLAR,
    ),
    _d(
        name="Uçuşlarda İndirim (THY / AJet)", category="ulasim",
        description="Türk Hava Yolları / AJet iç hat uçuşlarında %20, dış hatlarda %25 indirim uygulanır. Engelli kimlik kartında "
                    "ağır engelli ibaresi yer alıyorsa refakatçi de ulaşım indiriminden faydalanır.",
        required_documents="Engelli kimlik kartı", unit="Türk Hava Yolları / AJet", source_url=SRC_KIMLIK_HAKLAR,
    ),
    _d(
        name="Şehirlerarası Otobüslerde %30 İndirim", category="ulasim",
        description="Şehirlerarası otobüslerde engelli kimlik kartı sahiplerine %30 indirim uygulanır. Refakatçi indirimi yoktur.",
        required_documents="Engelli kimlik kartı", source_url=SRC_KIMLIK_HAKLAR,
    ),
    _d(
        name="Engelli Park Kartı", category="ulasim",
        description="Engellilere ayrılmış otopark yerlerini kullanabilmek için engelli ve gazilere verilen park kartının edinilmesi "
                    "gerekir. Kartın verilmesi, kullanılması ve iptaline dair usul ve esaslar Emniyet Genel Müdürlüğü tarafından "
                    "belirlenir.",
        unit="Emniyet Genel Müdürlüğü",
        application_info="Bulunulan il veya ilçedeki Trafik Denetleme Amirliklerine veya Bürolarına başvurulur.",
        source_url=SRC_OTOPARK,
    ),
    # ---- Vergi indirimleri ve muafiyetler
    _d(
        name="Araç Alımında ÖTV İstisnası", category="vergi",
        description="Engellilik oranı %90 veya üzerinde olan yetişkin engelliler ile ÇÖZGER'de “Özel Koşul Gereksinimi Vardır "
                    "(ÖKGV)” ibaresi bulunan 18 yaş altı engelliler ÖTV istisnasından yararlanabilir. Bizzat kullanma amacıyla "
                    "engelliliğine uygun hareket ettirici özel tertibat yaptıran malul ve engelliler ile ortopedik engelliliği "
                    "%40 ve üzeri olup bu nedenle sürücü belgesi alamayanlar da yararlanabilir. İstisna, aracın on yılda bir "
                    "defaya mahsus ilk iktisabı için geçerlidir.",
        source_url=SRC_OTV,
    ),
    _d(
        name="Motorlu Taşıtlar Vergisi (MTV) Muafiyeti", category="vergi",
        description="Engellilik derecesi %90 ve üzeri olan kişilerin kendi adlarına kayıtlı taşıtları MTV'den muaftır; araçta özel "
                    "tertibat bulunması şart değildir. %90'ın altındaki kişiler MTV istisnasından yalnızca engel durumlarına "
                    "uygun özel tertibatlı veya sonradan tertibat takılmış taşıtlarda yararlanabilir.",
        required_documents="\n".join([
            "%90 ve üzeri için: tam teşekküllü bir devlet hastanesinden alınmış sağlık kurulu raporu",
            "%90'ın altı için: engelli sağlık kurulu raporu, özel tertibatı gösteren araç tescil belgesi, teknik belge, "
            "proje raporu ve MTV istisnası bildirim formu",
        ]),
        application_info="Vergi dairesine başvurulur.", source_url=SRC_MTV,
    ),
    _d(
        name="Gelir Vergisi İndirimi (Engellilik İndirimi)", category="vergi",
        description="Engelli hizmet erbabı ile bakmakla yükümlü olduğu engelli kişi bulunan hizmet erbabı ve engelli serbest meslek "
                    "erbabı ile bakmakla yükümlü olduğu engelli kişi bulunan serbest meslek erbabı, engelliliğe bağlı gelir vergisi "
                    "indiriminden yararlanabilir.",
        required_documents="\n".join(["Dilekçe", "Nüfus kâğıdı örneği", "Çalışılan işyerinden alınan, hizmet erbabı olunduğunu gösterir belge"]),
        unit="Gelir İdaresi Başkanlığı",
        application_info="İllerde Defterdarlık Genel Müdürlüğüne, bağımsız vergi dairesi bulunan ilçelerde Vergi Dairesi Müdürlüğüne, "
                         "diğer ilçelerde Mal Müdürlüğüne dilekçe ile başvurulur.",
        source_url=SRC_GELIR_VERGISI,
    ),
    _d(
        name="Emlak Vergisi Muafiyeti", category="vergi", min_disability_rate=40,
        description="200 metrekareden küçük tek konutu olan engelliler emlak vergisinden muaftır.",
        source_url=SRC_INDIRIM,
    ),
    _d(
        name="Özel Araç-Gereçlerde KDV İstisnası", category="vergi", min_disability_rate=40,
        description="Engellilerin eğitimleri, meslekleri ve günlük yaşamları için özel olarak üretilmiş her türlü araç-gereç ve "
                    "özel bilgisayar programlarının temini KDV'den müstesnadır.",
        source_url=SRC_INDIRIM,
    ),
    # ---- İndirimler ve ücretsiz hizmetler
    _d(
        name="GSM, İnternet ve TV Yayını İndirimleri", category="indirim",
        description="Cep telefonu operatörlerinde ve internet kullanımında indirimler uygulanır; GSM operatörleri engelli kişilere "
                    "özel tarifeler sunar. TV yayını hizmetlerinde (Digitürk, Türksat vb.) indirim sağlanabilir.",
        required_documents="Engelli kimlik kartı", source_url=SRC_KIMLIK_HAKLAR,
    ),
    # ---- Sosyal, kültürel ve sportif destekler
    _d(
        name="Müze, Ören Yeri ve Milli Parklara Ücretsiz Giriş", category="sosyal",
        description="Kültür ve Turizm Bakanlığına bağlı müze ve ören yerleri, milli parklar, tabiatı koruma alanları, tabiat parkları "
                    "ve piknik alanlarına giriş ücretsizdir; belediye şezlong ve şemsiyeleri ücretsizdir.",
        required_documents="Engelli kimlik kartı", source_url=SRC_KIMLIK_HAKLAR,
    ),
    _d(
        name="Devlet Tiyatrolarında Ücretsiz Bilet", category="sosyal",
        description="Devlet Tiyatroları gişelerinden ücretsiz bilet temin edilebilir.",
        required_documents="Engelli kimlik kartı", unit="Devlet Tiyatroları", source_url=SRC_KIMLIK_HAKLAR,
    ),
    # ---- Konut, eğitim ve diğer haklar
    _d(
        name="TOKİ Konut Kontenjanı", category="diger",
        description="TOKİ, hazırladığı projeler kapsamında planlanan konut sayısının %5'i kadarını engelli vatandaşlara ayırır. "
                    "Hak sahipleri kura ile belirlenir.",
        required_documents="\n".join(["Kimlik fotokopisi", "Engelli sağlık kurulu raporu"]),
        unit="Toplu Konut İdaresi (TOKİ)", source_url=SRC_INDIRIM,
    ),
    _d(
        name="KYK Burs ve Yurt Önceliği", category="diger", min_disability_rate=40,
        description="Kredi ve Yurtlar Kurumu tarafından %40 ve üzeri engeli bulunan engellilere burs ve yurt başvurularında öncelik "
                    "tanınır.",
        unit="Kredi ve Yurtlar Kurumu (KYK)", source_url=SRC_KIMLIK_HAKLAR,
    ),
    # ---- Belgeler ve kartlar
    _d(
        name="Engelli Kimlik Kartı", category="belge",
        description="Sağlık kurulu raporu ile %40 ve üzeri engelli olduğunu belgeleyen bireyler Engelli Kimlik Kartı alabilir. "
                    "18 yaşından küçükler için raporda ÇÖZGER tanımlamalarından birinin (Hafif Düzeyde ÖGV ve üzeri) yer alması "
                    "gerekir. Kart; ücretsiz şehir içi ulaşım, tren ve uçak indirimleri, ücretsiz müze girişi gibi pek çok hakkın "
                    "kullanılmasını sağlar.",
        required_documents="\n".join([
            "2 adet fotoğraf", "Nüfus cüzdanı fotokopisi", "Sağlık kurulu raporunun aslı veya onaylı örneği",
            "(e-Devlet başvurularında belge istenmez)",
        ]),
        unit=BAKANLIK,
        application_info="Aile ve Sosyal Hizmetler İl Müdürlükleri, Sosyal Hizmet Merkezleri veya e-Devlet üzerinden başvurulur.",
        source_url=SRC_KIMLIK,
    ),
]
