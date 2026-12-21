# ESTÜ İŞYS Widget

[İŞYS](https://isys.eskisehir.edu.tr/Home/Index)'deki beş talep formunu (Bilgi Talebi, İstek, Memnuniyet, Öneri, Şikayet) tek forma toplayan ve talep sorgulamayı da içeren, ESTÜ sitelerinin köşesinde açılan widget. Yönetici girişi dışındaki İŞYS işlevlerini kapsar. Tek dosya, bağımlılık yok.

## Kurulum

```html
<script defer src="https://…/widget.js" data-endpoint="https://…/api/talep"
        data-site="Mühendislik Fakültesi" data-birim="5"></script>
```

Her birim kendi kodunu [kurulum sayfasından](http://127.0.0.1:8190/kurulum.html) alır: hazır ayarı seçer ya da bilgileri girer, kodu kopyalar, sitesinin şablonuna `</body>` öncesine ekler. Sayfa aynı ayarlarla çalışan bir önizleme de gösterir.

| Nitelik | Gerekli | Açıklama |
| --- | --- | --- |
| `data-endpoint` | Evet | Talebin gönderileceği adres. Yoksa widget yüklenmez ve konsola hata yazar. |
| `data-site` | Hayır | Talebin geldiği birimin adı. Yoksa alan adı kullanılır. |
| `data-birim` | Hayır | Formda önceden seçili gelecek İŞYS birimi (`BirimID`). Kullanıcı değiştirebilir. |
| `data-bottom` | Hayır | Düğmenin alttan uzaklığı, piksel. Varsayılan 24. Sayfada UserWay düğmesi varsa bu değer yerine UserWay'e göre yerleşilir (aşağıya bakın); 88, UserWay yüklenemezse kullanılan yedektir. |
| `data-options` | Hayır | Seçim listelerinin okunacağı adres. Varsayılan `data-endpoint/secenekler` (aşağıya bakın). |
| `data-gorunum` | Hayır | `sohbet` yazılırsa aynı form sohbet görünümünde açılır (aşağıya bakın). Yoksa klasik form. |
| `data-kvkk` | Hayır | KVKK aydınlatma metni. Varsayılan [ESTÜ KVKK sayfası](https://www.eskisehir.edu.tr/tr/Icerik/Detay/kvkk). |

## Akış

Panelde iki sekme var: **Yeni talep** ve **Talep sorgula**.

1. **Talebiniz:** talep türü (beş kategori, düğme olarak), Birim (sitenin birimi seçili gelir), Konu, Açıklama, isteğe bağlı dosya.
2. **İletişim bilgileri:** ilk adımın özeti, Kullanıcı tipi, Ad, Soyad, E-posta, Telefon ve KVKK bağlantısı.
3. **Sonuç:** talep numarası, Kopyala ve Durumu sorgula düğmeleri, numarayla istenildiği zaman sorgulama yapılabileceği notu.

**Talep sorgula** sekmesi İŞYS'deki gibi yalnızca talep numarası ister. Durumu ve açıklamasını, türü, birimi, konuyu ve tarihi gösterir. Varsa işleme alınma ve sonuçlanma tarihini, yanıtı ve yanıt ekini de gösterir. Son gönderilen numara tarayıcıda (`localStorage`) saklanır ve sekme açıldığında hazır gelir.

**Sohbet görünümü** (`data-gorunum="sohbet"`) aynı alanları, aynı doğrulamayı ve aynı gönderimi kullanır. Tek fark sunuştur: ilk adım dört kısa soruya bölünür (talep türü, birim ve konu, açıklama, iletişim bilgileri). Verilen cevaplar üstte sohbet baloncukları olarak kalır. Gerçek bir sohbet ya da bot yoktur.

**UserWay ile uyum:** Sayfada UserWay'in yuvarlak düğmesi varsa (ESTÜ ana sitesi), widget düğmesi onun boyutunu ve rengini alır, aynı iç beyaz halkayla tam üstüne ortalanır ve 12 piksel yukarıda durur. UserWay sayfadan sonra yüklendiği için widget onu bir süre arar ve pencere boyutu değişince yeniden hizalanır. UserWay yoksa bordo düğme `data-bottom` ile durur.

Hatalı alana odaklanılır ve Türkçe bir mesaj gösterilir. Telefon yazılırken `0 532 123 45 67` biçimine getirilir, gönderilirken yalnızca rakamlar (`05321234567`) iletilir. `+90`, `0090` veya `90` ile yazılan numaralar alandan çıkınca aynı biçime çevrilir. 11'den fazla rakam silinmez, ekranda kalır ve hata gösterilir. Panel kapatılıp açıldığında taslak, süren gönderim ve sonuç korunur.

## API

Alan adları İŞYS veritabanının tablolarıyla aynıdır (`Taleps`, `TalepTipis`, `Birimlers`, `Konus`, `KullaniciTipis`, `Durums`). Widget üç istek yapar:

**1. Seçim listeleri:** `GET data-endpoint/secenekler`. Panel ilk kez açıldığında bir kez okunur; widget'ı açmayan ziyaretçi istek yapmaz. Yanıt, tabloların satırlarıdır:

```json
{
  "TalepTipis":     [{"TalepTipiID": 1, "TalepTipiAdi": "Bilgi Talebi"}],
  "Birimlers":      [{"BirimID": 5, "BirimAdi": "Mühendislik Fakültesi"}],
  "Konus":          [{"KonuID": 15, "KonuAdi": "Ulaşım", "KonuSiraNo": 15}],
  "KullaniciTipis": [{"KullaniciTipiID": 6, "KullaniciTipiAdi": "Öğrenci"}]
}
```

Konular `KonuSiraNo`'ya, diğerleri ada göre sıralanır. Widget'ta sabit liste yoktur. Liste okunamazsa form ilerlemez, hata gösterilir ve **Devam et** ile yeniden denenir.

**2. Gönderim:** `POST data-endpoint`, `multipart/form-data`. Yanıt `{"TalepNo": "..."}`. Gönderilen alanlar `Taleps` sütunlarıdır: `TalepTipiID`, `BirimID`, `KonuID`, `Aciklama`, `dosyaurl` (dosyanın kendisi), `KullaniciTipiID`, `TalepKisiAdi`, `TalepKisiSoyadi`, `TalepKisiEposta`, `TalepKisiTelefon`. `TalepNo`, `TalepTarihi`, `DurumID` ve `KayitDurumID` sunucuda verilir.

Bunlara ek olarak `Taleps`'te karşılığı olmayan şu alanlar gönderilir. Sunucu bunları yok sayabilir, açıklamanın sonuna ekleyebilir ya da yeni sütunlara yazabilir:

* `site`, `pageTitle`, `pageUrl`: talebin hangi sayfadan geldiği. Adresin yalnızca alan adı ve yolu alınır. Sayfada `<link rel="canonical">` varsa o kullanılır.
* `browser`, `operatingSystem`, `deviceType`: yalnızca aile adı (ör. Chrome, Android, Telefon). Ham user-agent metni gönderilmez.

**3. Sorgulama:** `GET data-endpoint/<TalepNo>`. Bulunamazsa 404. Bulunursa adları tablolardan birleştirilmiş (JOIN) tek nesne:

```json
{
  "TalepNo": "...", "DurumAdi": "...", "DurumAciklama": "...",
  "TalepTipiAdi": "...", "BirimAdi": "...", "KonuAdi": "...",
  "TalepTarihi": "...", "TalepIslemeAlinmaTarihi": null, "TalepSonlanmaTarihi": null,
  "CevapAciklama": null, "cevapdosyaurl": null, "Aciklama": "...", "dosyaurl": null
}
```

Tarihler ISO 8601'dir. Boş alanlar gösterilmez. `cevapdosyaurl` yalnızca http(s) adresiyse bağlantı olur. `Aciklama` ve `dosyaurl`'deki dosya adı, sonuçtaki kapalı **Talep içeriğini göster** bölümünde görünür. Numarayı bilen herkes sorgulayabildiği için `TalepKisi…` sütunları ve yönetici alanları (`IslemeAlan`, `IslemiSonlandiran`) bu yanıta konmaz.

Gerçek kullanım için kurumun bu sözleşmeyi karşılayan bir API sağlaması gerekir. İŞYS'nin kendi formuna doğrudan POST yapmak büyük olasılıkla anti-forgery doğrulamasına takılır. Sunucuda doğrulama, dosya denetimi ve erişim kuralları belirlenmelidir.

## Tasarım kararı

Vanilla JavaScript, Shadow DOM ve yerleşik `<dialog>`. Sitenin stilleri widget'ı, widget'ın stilleri siteyi etkilemez. React/Vue bu boyutta bir form için gereksiz bağımlılık getirir. iframe ise sayfa bilgisini aktarmak ve boyutlandırmak için ek iletişim kodu ister.

## Yerel deneme

Python 3.10+ ile depo kökünde çalıştırın.

```sh
python -m pip install -r requirements.txt
python snapshot.py
python serve.py
```

Ardından [örnek sayfaları açın](http://127.0.0.1:8190/). `serve.py`, `/api/talep` adresinde yukarıdaki API'nin yerini tutar: seçim listelerini İŞYS formlarındaki ad ve numaralarla verir (`TalepTipiID` ve durumlar uydurmadır), talebe rastgele bir numara verir, gelen alanları terminale yazar ve iletişim sütunları olmadan bir `Taleps` satırını bellekte tutar. Sunucu kapanınca kayıtlar silinir; hiçbir şey üniversiteye iletilmez. Bir demo sayfası `?gorunum=sohbet` ile açılırsa sunucu widget etiketine `data-gorunum="sohbet"` ekler ve sayfanın kendi demo bağlantılarına aynı parametreyi taşır. Örnek sayfalar listesindeki **Alternatif görünüm (sohbet tipi)** anahtarı bağlantıları buna göre değiştirir. Sunucu her demo sayfasına ayrıca `demo/nav.js` ekler: sol altta listeye dönen **← Örnekler** düğmesi. Bu düğmeler yalnızca yerel örneklerde vardır, widget'ın parçası değildir.

`demo/` altında [ESTÜ ana sitesinin](https://www.eskisehir.edu.tr/) (14 Aralık 2026) ve 13 Aralık 2026'da alınan beş birim sitesinin ana sayfası ve üçer duyurusu bulunur: [Bilgisayar Mühendisliği](https://ceng.eskisehir.edu.tr/), [Mühendislik Fakültesi](https://mf.eskisehir.edu.tr/), [Uluslararası İlişkiler Birimi](https://uib.eskisehir.edu.tr/), [Öğrenci İşleri Daire Başkanlığı](https://oidb.eskisehir.edu.tr/), [Yabancı Diller Yüksekokulu](https://ydyo.eskisehir.edu.tr/). İçerik ve markalar ilgili hak sahiplerine aittir. İlk `snapshot.py` çalıştırması görsel, stil ve betikleri `assets/` altına indirir. Analitik betikleri ve iframe'ler çıkarılır. `python snapshot.py --refresh oidb ydyo` seçilen birimleri güncel içerikle yeniler.

UserWay erişilebilirlik betiği yalnızca ana sitede var; beş birim sitesinde yok. Ana site kopyası gerçek UserWay betiğini olduğu gibi yükler ve widget `data-bottom="88"` ile UserWay düğmesinin üstünde durur. Birim kopyalarında UserWay yoktur.

Örnek sayfalardaki ön seçili birimler: Bilgisayar Mühendisliği ve Mühendislik Fakültesi için Mühendislik Fakültesi (5), ÖİDB için Genel Sekreterlik / Daire Başkanlığı (17), UİB ve YDYO için Birimler / Bölümler / Koordinatörlükler / Ofisler (18). İŞYS listesinde bu birimlerin kendi adı olmadığından son üçü tahmindir ve kurumla doğrulanmalıdır. ÖİDB ve YDYO kendi KVKK sayfalarını kullanır.

## Kontrol

Sunucu açıkken ikinci terminalde:

```sh
python -m pip install playwright
python -m playwright install chromium
python check.py
```

Tüm örnek sayfalarda açma, Escape ile kapatma, odağın düğmeye dönmesi ve yatay taşma; mobilde zorunlu alanlar, e-posta, telefon ve dosya boyutu doğrulaması, geri gitme, taslağın korunması, yerel API'ye gönderim ve gönderilen alanlar; ön seçili birim; talep sorgulama (bulunan, bulunamayan, yanıtlı); başarısız gönderimden sonra yeniden deneme; kurulum sayfasındaki hazır ayarlar, kod ve önizleme sınanır. Ekran görüntüleri `output/playwright/` altına yazılır.
