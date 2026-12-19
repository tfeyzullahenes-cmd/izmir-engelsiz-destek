"""İzmir Büyükşehir Belediyesi engelli hizmetleri kataloğu.

Bu dosyadaki tüm hizmet, şart, belge, süre ve iletişim bilgileri yalnızca aşağıdaki dört sayfadan alınmıştır;
sayfalarda yer almayan tutar, gelir eşiği veya şart eklenmemiştir. İki sayfa arasında fark olduğunda
"Medikal Malzeme Desteği" sayfası esas alınmıştır (pediatrik tekerlekli sandalye yalnızca Projeler sayfasında geçer).
"""

SRC_MEDIKAL = "https://www.izmir.bel.tr/tr/medikal-malzeme-destegi/903/4126"
SRC_PROJELER = "https://www.izmir.bel.tr/tr/Projeler/engelli-vatandaslarimiza-yonelik-yardimlar/2766/4"
SRC_MADDI = "https://www.izmir.bel.tr/tr/maddi-destekler/483/1083"
SRC_MERKEZLER = "https://www.izmir.bel.tr/tr/engelli-hizmet-merkezlerimiz/31/307"

# Sayfaların altındaki genel iletişim bilgisi
GENEL_ILETISIM = (
    "Telefon: 153 · Santral: 0232 293 12 00 · Faks: (0232) 293 39 95\n"
    "E-posta: him@izmir.bel.tr\n"
    "Adres: Mimar Sinan Mahallesi 9 Eylül Meydanı No:9/1 Kültürpark içi 1 no'lu Hol Konak / İzmir"
)

ENGELLI_CALISMALARI = "Engelli Çalışmaları Şube Müdürlüğü"
MEDIKAL_ILETISIM = (
    "Engelli Çalışmaları Şube Müdürlüğü\n"
    "Tel: 153 / 444 40 35\n"
    "Konak Mahallesi Milli Kütüphane Cd. No:41, 35260 Konak/İzmir\n"
    "E-posta: him@izmir.bel.tr"
)
MEDIKAL_SUREC = (
    "Engelli Çalışmaları Şube Müdürlüğü; İzmir'de yaşayan engelli vatandaşlara, başvurularının ardından "
    "gerçekleştirilen sosyal değerlendirme işleminin olumlu bulunması halinde destek sağlar."
)
SOSYAL_GUVENCE_BELGESI = (
    "Sosyal Güvenlik Müdürlüğünden hanede yaşayanların sosyal güvencesini gösterir belge "
    "(emekli ise maaş, çalışıyor ise işyerinden alınan bordro, sosyal güvencenin bulunmaması halinde "
    "sağlık provizyon aktivasyon belgesi)"
)


def _docs(*items: str) -> str:
    return "\n".join(items)


# Medikal malzemeler (stok/teslimat takibi yapılan malzemeler). Stok miktarları demo amaçlıdır.
DEVICES = [
    # (ad, tür, demo stok)
    ("Akülü Tekerlekli Sandalye", "Medikal malzeme", 4),
    ("Akü (12 W 33 A)", "Medikal malzeme", 10),
    ("Manuel Tekerlekli Sandalye", "Medikal malzeme", 12),
    ("Pediatrik Tekerlekli Sandalye", "Medikal malzeme", 3),
    ("Hasta Yatağı ve Hasta Önü Yemek Masası", "Medikal malzeme", 6),
    ("Havalı Yatak", "Medikal malzeme", 15),
    ("Yetişkin Hasta Bezi", "Medikal malzeme", 80),
    ("Görme Engelli Bastonu", "Medikal malzeme", 2),
]

SUPPORTS = [
    # ---- Medikal Malzeme Desteği sayfası
    dict(
        name="Akülü Tekerlekli Sandalye", category="medikal", device="Akülü Tekerlekli Sandalye",
        description="İzmir'de yaşayan engelli vatandaşlara akülü tekerlekli sandalye desteği.",
        frequency_text="5 yılda bir kez", renewal_months=60,
        required_remark="akulu_sandalye",
        required_documents=_docs(
            "Engelli Sağlık Kurulu Raporu (raporda akülü tekerlekli sandalye kullanır ibaresi bulunmalı; "
            "herhangi bir devlet hastanesinde akülü tekerlekli sandalye kullanır raporu alınmalı)",
            "Kimlik fotokopisi", SOSYAL_GUVENCE_BELGESI, "Talep dilekçesi",
        ),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Akü Talebi (12 W 33 A)", category="medikal", device="Akü (12 W 33 A)",
        description="İzmir'de yaşayan engelli vatandaşlara akü desteği.",
        frequency_text="İki yılda bir kez", renewal_months=24,
        required_documents=_docs("Engelli Sağlık Kurulu Raporu", "Kimlik fotokopisi", SOSYAL_GUVENCE_BELGESI, "Talep dilekçesi"),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Manuel Tekerlekli Sandalye", category="medikal", device="Manuel Tekerlekli Sandalye",
        description="İzmir'de yaşayan engelli vatandaşlara manuel tekerlekli sandalye desteği.",
        frequency_text="3 yılda bir kez", renewal_months=36,
        required_documents=_docs("Engelli Sağlık Kurulu Raporu", "Kimlik fotokopisi", SOSYAL_GUVENCE_BELGESI, "Talep dilekçesi"),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Hasta Yatağı ve Hasta Önü Yemek Masası", category="medikal", device="Hasta Yatağı ve Hasta Önü Yemek Masası",
        description="İzmir'de yaşayan engelli vatandaşlara hasta yatağı ve hasta önü yemek masası desteği.",
        frequency_text="Bir kez", once_only=True, required_remark="agir_surekli",
        required_documents=_docs(
            "Engelli Sağlık Kurulu Raporu (ağır ve sürekli engelli ibareli)",
            "Kimlik fotokopisi", SOSYAL_GUVENCE_BELGESI, "Talep dilekçesi",
        ),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Havalı Yatak", category="medikal", device="Havalı Yatak",
        description="İzmir'de yaşayan engelli vatandaşlara havalı yatak desteği.",
        frequency_text="Bir kez", once_only=True, required_remark="agir_surekli",
        required_documents=_docs(
            "Engelli Sağlık Kurulu Raporu (ağır ve sürekli engelli ibareli)",
            "Kimlik fotokopisi", SOSYAL_GUVENCE_BELGESI, "Talep dilekçesi",
        ),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Yetişkin Hasta Bezi", category="medikal", device="Yetişkin Hasta Bezi",
        description="İzmir'de yaşayan engelli vatandaşlara yetişkin hasta bezi desteği. Hastanın sosyal güvencesi olmaması gerekmektedir.",
        frequency_text="Ayda 2 paket", requires_report=False, required_remark="bez_kullanir",
        requires_no_health_insurance=True,
        required_documents=_docs(
            "Devlet hastanesinden bez kullanır raporu", "Kimlik fotokopisi",
            "Sosyal Güvenlik Müdürlüğünden sağlık provizyon aktivasyon belgesi (hastanın sosyal güvencesi olmaması gerekmektedir)",
            "Talep dilekçesi",
        ),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    dict(
        name="Görme Engelli Bastonu", category="medikal", device="Görme Engelli Bastonu",
        description="İzmir'de yaşayan engelli vatandaşlara görme engelli bastonu desteği.",
        requires_report=False,
        required_documents=_docs("Kimlik fotokopisi", "Başbakanlık Engelli Kimlik Kartı fotokopisi"),
        unit=ENGELLI_CALISMALARI, application_info=MEDIKAL_SUREC, contact_info=MEDIKAL_ILETISIM, source_url=SRC_MEDIKAL,
    ),
    # ---- Engelli Vatandaşlarımıza Yönelik Yardımlar sayfası (yalnızca bu sayfada geçen malzeme)
    dict(
        name="Pediatrik Tekerlekli Sandalye", category="medikal", device="Pediatrik Tekerlekli Sandalye",
        description="İlimizde ikamet eden sosyo-ekonomik yoksunluk içerisinde bulunan engelli kişilere pediatrik tekerlekli sandalye teslimatı.",
        required_documents=_docs(
            "Dilekçe", "Kimlik fotokopisi", "Engelli sağlık kurulu raporu",
            "Hanede yaşayanlardan; çalışıyorsa maaş bordrosu, çalışmıyorsa Sağlık Provizyon Belgesi (SGK'dan), "
            "emekli ise maaş tutarını içeren belge (SGK'dan)",
        ),
        unit="Sosyal Hizmetler Şube Müdürlüğü", contact_info=GENEL_ILETISIM, source_url=SRC_PROJELER,
    ),
    # ---- Maddi Destekler sayfası
    dict(
        name="Bayram Nakdi ve Ayni Yardımı", category="maddi",
        description="İhtiyaç sahibi engellilere, gerekli koşulların yerine gelmiş olması halinde ramazan ve kurban "
                    "bayramlarında ayni ve nakdi yardım yapılır.",
        frequency_text="Ramazan ve kurban bayramlarında", requires_report=False,
        required_documents=_docs("Dilekçe", "Kurumun gerekli bulduğu evraklar"),
        unit="Sosyal Yardımlar Şube Müdürlüğü",
        application_info="İhtiyaç sahipleri kurumun gerekli bulduğu evraklarla birlikte dilekçelerini Buca Gürçeşme Huzurevi "
                         "ve Konak Katlı Otopark altındaki danışma bürolarına teslim ederek başvurabilir.",
        contact_info="Ayrıntılı bilgi: 444 40 35", source_url=SRC_MADDI,
    ),
    dict(
        name="Su Tüketiminde İndirim", category="indirim", min_disability_rate=40, online_application=False,
        requires_report=False,
        description="Engelli bireyler için 20 m³'e kadar olan su kullanımında %50 indirim uygulanır. 5393 sayılı Belediye "
                    "Kanunu'nun 14. maddesi uyarınca %40 ve üzeri engeli bulunan bireyler Engelli Su Tarifesinden yararlanır. "
                    "İkamet edilen konutun aboneliğinin başvuru sahibinin üzerine kayıtlı olması gerekir; kayıtlı değilse "
                    "öncelikle abonelik devir işlemi tamamlanmalıdır.",
        required_documents=_docs(
            "Konutun tapusu veya kiracı olunması halinde kira kontratı (ikamet edilen adresteki abonelik indirimden yararlanır)",
            "Sağlık raporu", "Vukuatlı nüfus örneği", "Adrese ait su faturası", "Deprem sigortası poliçesi",
            "Vasisi olanlar için işlemleri yürütebileceklerine ilişkin mahkeme kararı",
        ),
        unit="İzsu Genel Müdürlüğü",
        application_info="Aboneliğin bağlı bulunduğu İzsu Genel Müdürlüğü'nün abone işleri hizmet birimine başvurulur.",
        contact_info="Ayrıntılı bilgi: 293 22 06", source_url=SRC_MADDI,
    ),
    dict(
        name="Ücretsiz Erişilebilir Toplu Ulaşım Hizmeti", category="ulasim", online_application=False, requires_report=False,
        description="Engelli kimlik kartı olan tüm engelli bireyler için otobüs, vapur, metro ve tramvay ulaşımı ücretsizdir. "
                    "Ulaşım hizmet noktaları, duraklar ve iskeleler engelli erişimine uygun dizayn edilmektedir. ESHOT'un "
                    "filosundaki otobüsler 2015 yılından itibaren engelli erişimine uygun hale getirilmiştir.",
        required_documents="Engelli kimlik kartı",
        contact_info=GENEL_ILETISIM, source_url=SRC_MADDI,
    ),
    dict(
        name="Ücretsiz Yaz Spor Okulları", category="sosyal", online_application=False, requires_report=False,
        description="Engelli vatandaşlar, İzmir Büyükşehir Belediyesi Gençlik ve Spor Kulübü Yaz Spor Okulları'nın basketbol "
                    "ve masa tenisi branşlarından, yaz dönemlerinde ise cuma günleri Celal Atik Yüzme Havuzu'ndan yararlanır.",
        unit="İzmir Büyükşehir Belediyesi Gençlik ve Spor Kulübü", contact_info=GENEL_ILETISIM, source_url=SRC_MADDI,
    ),
    dict(
        name="Görme Engelliler İçin Kent Rehberi", category="ulasim", online_application=False, requires_report=False,
        description="Yetki alanındaki yaklaşık 15000 önemli yer bilgisi, otobüs durak bilgileri ile günlük nöbetçi eczane "
                    "bilgileri, mobil telefonlara kurulabilen açık kaynak kodlu ücretsiz \"Loadstone GPS Programı\"nda "
                    "kullanılmak üzere hazırlanmıştır.",
        unit="Coğrafi Bilgi Sistemleri Şube Müdürlüğü", contact_info=GENEL_ILETISIM, source_url=SRC_MADDI,
    ),
    dict(
        name="Evde Sağlık ve Bakım Hizmeti", category="bakim", requires_report=False,
        description="İzmir Büyükşehir Belediyesi sınırlarında yaşayan, hizmet almak için müracaat etmiş veya ihbar edilmiş olan, "
                    "sosyo-ekonomik yoksulluk ve yoksunluk içinde bulunan, günlük yaşam faaliyetlerini tek başına "
                    "sürdüremeyen hasta, yaşlı ve engelli ihtiyaç sahibi kişilere yara bakımı, psikolojik destek, kişisel "
                    "bakım, ev temizliği ve fizik tedavi hizmeti verilir.",
        unit="Toplum Sağlığı Daire Başkanlığı · Sağlıklı Yaşam ve Evde Bakım Şube Müdürlüğü",
        application_info="Bu hizmetlere ihtiyaç duyan kişilerin evine bir doktor ve bir sosyologdan oluşan ilk değerlendirme "
                         "ekibi yönlendirilir.",
        contact_info=GENEL_ILETISIM, source_url=SRC_MADDI,
    ),
]

_MERKEZ_EGITIMLERI = (
    "Engellilere yönelik Özel Eğitim, El Sanatları, Seramik, Masa Tenisi, Boccia, Resim, Hareket ve Spor, İzcilik, Müzik, "
    "Dans, Fotoğraf, Doğa Temelli Müdahale Programı vb. destekleyici eğitimler ile Psiko-Sosyal Danışmanlık Hizmeti "
    "verilmekte ve engelli ailelerine yönelik programlar uygulanmaktadır."
)
_MERKEZ_KAYIT = "Detaylı bilgi almak ve kayıt oluşturmak için merkezi ziyaret edebilir veya irtibat numarasından ulaşabilirsiniz."

CENTERS = [
    # (grup, ad, açıklama, adres, ilçe, telefon, e-posta, nasıl yararlanılır)
    ("Engelli Hizmet Merkezleri", "Konak Engelli Hizmet Merkezi", _MERKEZ_EGITIMLERI,
     "Konak, Milli Kütüphane Cd. No:41, 35250 Konak/İzmir", "Konak", "0232 293 3296", None, _MERKEZ_KAYIT),
    ("Engelli Hizmet Merkezleri", "Örnekköy Engelli Hizmet Merkezi", _MERKEZ_EGITIMLERI,
     "Zübeyde Hanım, Baş Pehlivan Karaali Cd. No: 377, 35730 Karşıyaka/İzmir", "Karşıyaka", "0232 293 9819", None, _MERKEZ_KAYIT),
    ("Engelli Hizmet Merkezleri", "İnciraltı Engelli Hizmet Merkezi", _MERKEZ_EGITIMLERI,
     "Kent Ormanı, Haydar Aliyev Blv, Bakü Caddesi, 35330 Balçova/İzmir", "Balçova", "0232 293 9842", None, _MERKEZ_KAYIT),
    ("Engelli Hizmet Merkezleri", "Yurdoğlu Engelli Hizmet Merkezi",
     "Merkez, erişilebilir ve çok yönlü altyapısı ile engellilerin toplumsal katılımını destekler; eğitim, sanat, psikososyal "
     "destek, spor, sağlık ve rehabilitasyon alanlarında destekleyici etkinlikler oluşturur.",
     "Yurdoğlu Mahallesi 3946/6 Sokak No:2 Karabağlar/İzmir", "Karabağlar", "0232 294 22 81 · 0232 293 98 33", None, None),
    ("Ebeveyn Bilgi ve Eğitim Merkezi", "Ebeveyn Bilgi ve Eğitim Merkezi",
     "Otizm tanı sürecinde olan ve tanı almış kişiler başta olmak üzere nöroçeşitlilere (otizm, zihinsel engel, down sendromu "
     "vb.) ve ailelerine yönelik programlar uygulanmakta ve psikososyal destek çalışmaları yürütülmektedir.",
     "Yurdoğlu Mahallesi 3946/6 Sokak No:2 Karabağlar/İzmir", "Karabağlar", "0232 293 9847", None,
     "Programlardan yararlanmak ve detaylı bilgi almak için merkezi ziyaret edebilir veya telefonla ulaşabilirsiniz."),
    ("Farkındalık Merkezleri", "Limontepe Farkındalık Merkezi",
     "Tekerlekli sandalye, otizm duyu labirenti, özel öğrenme güçlüğü, ruh sağlığı, işaret dili ve karanlık oda parkurlarıyla "
     "engellilerin günlük yaşam pratiklerine dair deneyimler sunulmaktadır. Öğrenciler, farklı meslek gruplarından "
     "yetişkinler, belediye personelleri, karar vericiler başta olmak üzere toplumun tüm kesimleri bu eğitimlerden yararlanmaktadır.",
     "Çetin Emeç, Üniversiade Cd, 35330 Tırazlı/Balçova/İzmir", "Balçova", "0232 293 9214", None,
     "Eğitimlere katılmak için telefonla randevu oluşturabilirsiniz."),
    ("Farkındalık Merkezleri", "Örnekköy Farkındalık Merkezi",
     "Tekerlekli sandalye, otizm duyu labirenti, özel öğrenme güçlüğü, ruh sağlığı, işaret dili ve karanlık oda parkurlarıyla "
     "engellilerin günlük yaşam pratiklerine dair deneyimler sunulmaktadır. Öğrenciler, farklı meslek gruplarından "
     "yetişkinler, belediye personelleri, karar vericiler başta olmak üzere toplumun tüm kesimleri bu eğitimlerden yararlanmaktadır.",
     "Zübeyde Hanım, Baş Pehlivan Karaali Cd. No: 377, 35730 Karşıyaka/İzmir", "Karşıyaka", "0232 293 9832", None,
     "Eğitimlere katılmak için telefonla randevu oluşturabilirsiniz."),
    ("Tekerlekli Sandalye Bakım Onarım İstasyonu", "Tekerlekli Sandalye Bakım Onarım İstasyonu",
     "Tekerlekli sandalye kullanıcılarının arızalanan sandalyelerinin bakım ve onarımı sağlanmaktadır.",
     "Konak, Milli Kütüphane Cd. No:41, 35250 Konak/İzmir", "Konak", "0232 293 9841", None,
     "Bakım onarım hizmetinden yararlanmak için telefonla ulaşabilirsiniz."),
    ("Destekli İstihdam Ofisi", "Destekli İstihdam Ofisi",
     "Engellilerin niteliğine uygun işlerle eşleşmeleri için danışmanlık ve iş koçluğu yapılmakta; alanda çalışanlara "
     "süpervizyon destekli iş koçluğu eğitimleri verilmektedir.",
     "Konak, Milli Kütüphane Cd. No:41, 35250 Konak/İzmir", "Konak", "0232 293 9834", None,
     "Detaylı bilgi almak ve kayıt oluşturmak için ofisi ziyaret edebilir veya telefonla ulaşabilirsiniz."),
    ("Kırmızı Bayrak Uygulaması", "Kırmızı Bayrak Uygulaması",
     "Engellilerin erişimine uygun hale getirilen, kamuya açık faaliyet gösteren özel veya kamu kurumlarına ait açık ve kapalı "
     "mekânlar ile ulaşım araçlarına 'Kırmızı Bayrak' verilmesi çalışmasıdır.",
     None, None, "0232 293 9845", "engellicalismalari@izmir.bel.tr",
     "Başvuru yapmak ve detaylı bilgi almak için e-posta gönderebilir veya telefonla ulaşabilirsiniz."),
    ("Engelsiz Ulaşım Hizmeti", "Engelsiz Ulaşım Hizmeti",
     "Farklı engelli grupların sağlık kuruluşlarına, sınavlara ve deniz, toplantı, piknik gibi mekânlara ulaşım taleplerine "
     "istinaden engelsiz ulaşım hizmeti sağlanmaktadır.",
     None, None, "0232 293 9824", "engelsizulasim@izmir.bel.tr",
     "Hizmetten yararlanmak için telefonla veya e-posta yoluyla ulaşabilirsiniz."),
    ("İzmir Dokunulabilir Engelsiz Modern Sanatlar Müzesi", "İzmir Dokunulabilir Engelsiz Modern Sanatlar Müzesi",
     "Seramik kabartma dokunulabilir tablolar, karekod uygulaması ile görme engelliler için sesli betimleme, işitme "
     "engelliler için işaret dili ile anlatımlar sağlanarak erişilebilir hale getirilmiştir.",
     "Zübeyde Hanım, Baş Pehlivan Karaali Cd. No: 377, 35730 Karşıyaka/İzmir", "Karşıyaka", "0232 293 9832", None,
     "Müzeyi ziyaret etmek ve detaylı bilgi almak için telefonla ulaşabilirsiniz."),
    ("Otizm Etkinlik Merkezi", "Otizm Etkinlik Merkezi",
     "Ebeveyn Bilgi ve Eğitim Merkezi sorumluluğunda ve merkezle koordinasyon içinde çalışır. Otizmli bireylere kısa süreli "
     "etkinlik/mola hizmeti sunarak ailelerin üstlendiği bakım zorluklarını paylaşmayı ve sosyal yaşamlarını desteklemeyi amaçlar.",
     "Nergiz Mah. Girne Bulvarı No:141/1 Karşıyaka/İzmir", "Karşıyaka", None, None, None),
]

# İzmir'in 30 ilçesi (demo vatandaş verisi ve kayıt formu için)
IZMIR_DISTRICTS = [
    "Aliağa", "Balçova", "Bayındır", "Bayraklı", "Bergama", "Beydağ", "Bornova", "Buca", "Çeşme", "Çiğli", "Dikili",
    "Foça", "Gaziemir", "Güzelbahçe", "Karabağlar", "Karaburun", "Karşıyaka", "Kemalpaşa", "Kınık", "Kiraz", "Konak",
    "Menderes", "Menemen", "Narlıdere", "Ödemiş", "Seferihisar", "Selçuk", "Tire", "Torbalı", "Urla",
]
