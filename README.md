# ESTÜ İŞYS Widget

[İŞYS](https://isys.eskisehir.edu.tr/Home/Index)'deki beş talep formunu (Bilgi Talebi, İstek, Memnuniyet, Öneri, Şikayet) tek forma toplayan ve talep sorgulamayı da içeren, ESTÜ sitelerinin köşesinde açılan widget. Yönetici girişi dışındaki İŞYS işlevlerini kapsar. Tek dosya, bağımlılık yok.

## Kurulum

Her siteye bir **widget kodu** verilir ve sitenin ayarları veritabanındaki `Widgets` tablosunda tutulur. Site, sayfa şablonuna `</body>` öncesine yalnızca şu satırı ekler:

```html
<script defer src="https://…/widget.js" data-endpoint="https://…/api/talep" data-widget="mf"></script>
```

Widget açılırken `data-endpoint/widget/mf` adresinden bu sitenin kaydını okur. Ayar değiştirmek için sitenin koduna dokunulmaz, tablodaki satır güncellenir. Kayıt pasife alınırsa (`KayitDurumID = 2`) ya da kod bulunamazsa widget o sitede hiç görünmez.

[Kurulum sayfası](http://127.0.0.1:8190/kurulum.html) yeni bir site için iki çıktı üretir: Bilgi İşlem'in çalıştıracağı `INSERT INTO Widgets …` satırı ve sitenin ekleyeceği kısa kod. Sayfa aynı ayarlarla çalışan bir önizleme de gösterir.

### Widgets tablosu

| Sütun | Açıklama |
| --- | --- |
| `WidgetID` | Birincil anahtar. |
| `WidgetKodu` | Siteye verilen kod (benzersiz), `data-widget` ile yazılır. |
| `BirimID` | Formda önceden seçili gelecek birim (`Birimlers`). Kullanıcı değiştirebilir. Boşsa seçili gelmez. |
| `SiteAdi` | Panelin üstünde yazan ad. |
| `AlanAdi` | Widget'ın çalışacağı site. API, isteğin geldiği sayfanın alan adı bununla uyuşmazsa kaydı vermez (yerel denemede `localhost` ve `127.0.0.1` serbesttir). |
| `Konum` | Düğmenin yeri: `sag-alt` (varsayılan), `sag-orta`, `sol-alt`, `sol-orta`. Panel de aynı taraftan açılır. Telefonda panel her zaman alttan açılır. |
| `Gorunum` | `form` ya da `sohbet`. |
| `AltBosluk` | Alt köşelerde düğmenin alttan uzaklığı, piksel. Boşsa 24. |
| `KvkkUrl` | Sitenin KVKK aydınlatma metni. Boşsa [ESTÜ KVKK sayfası](https://www.eskisehir.edu.tr/tr/Icerik/Detay/kvkk). |
| `KayitDurumID` | Aktif (1) ya da pasif (2), İŞYS'nin `KayitDurums` tablosundan. |
| `OlusturmaTarihi` | Kaydın eklendiği tarih. |

Gelen her talebin hangi widget'tan ve sayfadan geldiği ayrı bir `TalepKaynaklari` tablosuna yazılır (`TalepID`, `WidgetID`, sayfa adresi ve başlığı, tarayıcı, işletim sistemi, cihaz tipi). İŞYS'nin kendi `Taleps` tablosuna sütun eklenmez.

### Nitelikler

`data-endpoint` zorunludur; yoksa widget yüklenmez ve konsola hata yazar. Diğer ayarlar tablo yerine doğrudan sayfada da verilebilir. Sayfada yazılan nitelik, tablodaki değerin önüne geçer. `data-widget` olmadan yalnızca nitelikler kullanılır ve talep bir widget'a bağlanmaz.

| Nitelik | Tablodaki karşılığı |
| --- | --- |
| `data-widget` | `WidgetKodu` |
| `data-site` | `SiteAdi` (yoksa alan adı) |
| `data-birim` | `BirimID` |
| `data-konum` | `Konum` |
| `data-gorunum` | `Gorunum` |
| `data-bottom` | `AltBosluk` |
| `data-kvkk` | `KvkkUrl` |
| `data-options` | Yok. Seçim listelerinin adresi, varsayılan `data-endpoint/secenekler`. |

## Akış

Panelde iki sekme var: **Yeni talep** ve **Talep sorgula**.

1. **Talebiniz:** talep türü (beş kategori, düğme olarak), Birim (sitenin birimi seçili gelir), Konu, Açıklama, isteğe bağlı dosya.
2. **İletişim bilgileri:** ilk adımın özeti, Kullanıcı tipi, Ad, Soyad, E-posta, Telefon ve KVKK bağlantısı.
3. **Sonuç:** talep numarası, Kopyala ve Durumu sorgula düğmeleri, numarayla istenildiği zaman sorgulama yapılabileceği notu.

**Talep sorgula** sekmesi İŞYS'deki gibi yalnızca talep numarası ister. Durumu ve açıklamasını, türü, birimi, konuyu ve tarihi gösterir. Varsa işleme alınma ve sonuçlanma tarihini, yanıtı ve yanıt ekini de gösterir. Son gönderilen numara tarayıcıda (`localStorage`) saklanır ve sekme açıldığında hazır gelir.

**Sohbet görünümü** (`data-gorunum="sohbet"`) aynı alanları, aynı doğrulamayı ve aynı gönderimi kullanır. Tek fark sunuştur: ilk adım dört kısa soruya bölünür (talep türü, birim ve konu, açıklama, iletişim bilgileri). Verilen cevaplar üstte sohbet baloncukları olarak kalır. Gerçek bir sohbet ya da bot yoktur.

**UserWay ile uyum:** Düğme sağ altta duruyorsa ve sayfada UserWay'in yuvarlak düğmesi varsa (ESTÜ ana sitesi), widget düğmesi onun boyutunu ve rengini alır, aynı iç beyaz halkayla tam üstüne ortalanır ve 12 piksel yukarıda durur. UserWay sayfadan sonra yüklendiği için widget onu bir süre arar ve pencere boyutu değişince yeniden hizalanır. UserWay yoksa bordo düğme `data-bottom` ile durur.

Hatalı alana odaklanılır ve Türkçe bir mesaj gösterilir. Telefon yazılırken `0 532 123 45 67` biçimine getirilir, gönderilirken yalnızca rakamlar (`05321234567`) iletilir. `+90`, `0090` veya `90` ile yazılan numaralar alandan çıkınca aynı biçime çevrilir. 11'den fazla rakam silinmez, ekranda kalır ve hata gösterilir. Panel kapatılıp açıldığında taslak, süren gönderim ve sonuç korunur.

## API

Alan adları İŞYS veritabanının tablolarıyla aynıdır (`Taleps`, `TalepTipis`, `Birimlers`, `Konus`, `KullaniciTipis`, `Durums`). Widget dört istek yapar. Sayfa açılırken widget kodu varsa önce o widget'ın kaydını okur:

**0. Widget kaydı:** `GET data-endpoint/widget/<WidgetKodu>`. Yalnızca aktif kayıt ve doğru alan adı için `{"WidgetKodu", "SiteAdi", "BirimID", "Konum", "Gorunum", "AltBosluk", "KvkkUrl"}` döner, aksi halde 404.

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

**2. Gönderim:** `POST data-endpoint`, `multipart/form-data`. Yanıt `{"TalepNo": "..."}`. Talep kabul edilmezse sunucu `{"Mesaj": "..."}` dönebilir; widget bu metni formda gösterir. Gönderilen alanlar `Taleps` sütunlarıdır: `TalepTipiID`, `BirimID`, `KonuID`, `Aciklama`, `dosyaurl` (dosyanın kendisi), `KullaniciTipiID`, `TalepKisiAdi`, `TalepKisiSoyadi`, `TalepKisiEposta`, `TalepKisiTelefon`. `TalepNo`, `TalepTarihi`, `DurumID` ve `KayitDurumID` sunucuda verilir.

Bunlara ek olarak `Taleps`'te karşılığı olmayan şu alanlar gönderilir. Yerel sunucu bunları `TalepKaynaklari` tablosuna yazar:

* `WidgetKodu`: sayfada `data-widget` varsa.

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

İŞYS'nin kendi formuna doğrudan POST yapmak büyük olasılıkla anti-forgery doğrulamasına takılır; bu yüzden widget kendi küçük API'siyle konuşur.

## Gerçek sisteme geçiş

`widget.js` olduğu gibi kullanılır. `serve.py` ve `store.py` ise yalnızca yerel deneme içindir. Üretimdeki API için [`api/`](api/Program.cs) altında ASP.NET Core ile yazılmış, çalışan bir prototip vardır (aşağıda). Yapılacaklar:

1. **Tablolar:** [`db/schema.sql`](db/schema.sql)'in ikinci kısmı (`Widgets`, `TalepKaynaklari`) İŞYS veritabanında çalıştırılır. Birinci kısım zaten var olan tablolardır, çalıştırılmaz. `KayitDurums` numaraları (1 aktif, 2 pasif) gerçek değerlerle karşılaştırılır.
2. **API:** [`api/Program.cs`](api/Program.cs) İŞYS'nin altyapısına alınır ya da aynı dört uç nokta oradaki yapıyla yazılır. Prototip `sa` yerine yalnızca gereken tablolara yetkili bir veritabanı kullanıcısıyla çalıştırılmalıdır.
3. **Talep numarası:** İŞYS `TalepNo`'yu nasıl üretiyorsa öyle üretilir. Sıralı bir sayıysa, sorgulamada açıklamanın gösterilmesi yeniden düşünülmelidir (başkasının numarası tahmin edilebilir).
4. **Dosya eki:** dosya İŞYS'nin dosyaları sakladığı yere kaydedilir ve `dosyaurl`'ye o adres yazılır. Tür ve boyut sunucuda da denetlenir (widget 5 MB ile sınırlar).
5. **Güvenlik:** prototip CORS iznini `Widgets` tablosundaki alan adlarına verir, hızı sınırlar, alanları ve dosyaları sunucuda da doğrular. Captcha ve virüs taraması yoktur. API bir ters vekilin (reverse proxy) arkasındaysa hız sınırının gerçek adresi görmesi için `ForwardedHeaders` ayarlanmalıdır.
6. **Siteler:** her birim için kurulum sayfasından `INSERT` satırı ve kısa kod alınır, kod sitenin şablonuna eklenir. `widget.js` ve API adresleri ESTÜ'nün kendi sunucularındaki adreslerle değiştirilir.

### API prototipi (ASP.NET Core)

`docker compose up --build` prototipi de açar: `http://127.0.0.1:8191/api/talep`. Docker olmadan, .NET 10 SDK ile `api/` klasöründe `dotnet run`. Demo sayfalarını prototiple denemek için `serve.py` `ISYS_API_URL=http://127.0.0.1:8191` ile başlatılır; API isteklerini oraya iletir.

| Ortam değişkeni | Anlamı |
| --- | --- |
| `ISYS_DB_HOST`, `ISYS_DB_PORT`, `ISYS_DB_NAME`, `ISYS_DB_USER`, `ISYS_DB_PASSWORD` | Veritabanı bağlantısı. Parola zorunludur. |
| `ISYS_UPLOADS` | Dosya eklerinin klasörü. Web kökünün dışında olmalıdır; verilmezse geçici klasör kullanılır. |
| `ISYS_LIMIT_POST`, `ISYS_LIMIT_QUERY` | Bir adresten dakikada en fazla gönderim (10) ve sorgu (30). |
| `ASPNETCORE_ENVIRONMENT` | `Development` localhost sayfalarını ve yerel sertifikayı kabul eder. Üretimde verilmez. |

Kabul edilen dosya türleri (`pdf, png, jpg, jpeg, docx, txt`) örnektir, `FileCheck` içinde değiştirilir.

## Tasarım kararı

Vanilla JavaScript, Shadow DOM ve yerleşik `<dialog>`. Sitenin stilleri widget'ı, widget'ın stilleri siteyi etkilemez. React/Vue bu boyutta bir form için gereksiz bağımlılık getirir. iframe ise sayfa bilgisini aktarmak ve boyutlandırmak için ek iletişim kodu ister.

## Yerel deneme

İki yol var. İkisi de aynı demo sayfalarını ve aynı API'yi sunar; widget farkı anlamaz.

### Docker ile, MSSQL veritabanıyla

[Docker Desktop](https://www.docker.com/products/docker-desktop/) kurulu olmalı. Demo sayfaların görselleri için önce bir kez `python snapshot.py` çalıştırılır (aşağıya bakın). Sonra depo kökünde:

```sh
docker compose up --build
```

Üç konteyner açılır:

* `db`: SQL Server 2022 (Developer). Veriler `isys-db` adlı Docker biriminde kalır, konteyner silinse de kaybolmaz.
* `web`: `serve.py`. İlk açılışta `ISYS` veritabanını oluşturur, [`db/schema.sql`](db/schema.sql)'i çalıştırır ve tablolar boşsa [`db/seed.json`](db/seed.json)'daki örnek verileri ekler.
* `api`: aynı veritabanını kullanan ASP.NET Core prototipi.

Ardından [örnek sayfaları açın](http://127.0.0.1:8190/). Gönderilen talepler `Taleps` ve `TalepKaynaklari` tablolarına yazılır. Tablolara SQL Server Management Studio ya da Azure Data Studio ile `127.0.0.1,1433` adresinden, `sa` kullanıcısı ve `compose.yaml`'daki yerel deneme parolasıyla bağlanılabilir. Parola bir `.env` dosyasında `MSSQL_SA_PASSWORD=` ile değiştirilebilir. `docker compose down` kapatır; `docker compose down -v` veritabanını da siler.

Şemayı Docker olmadan kendi SQL Server'ınıza kurmak için `python store.py > isys.sql` tüm şemayı ve örnek verileri tek bir betik olarak yazar; SSMS'te açıp çalıştırmak yeterlidir.

[`db/schema.sql`](db/schema.sql)'in ilk kısmı İŞYS'nin var olan tablolarıdır. Bilgi İşlem'in paylaştığı diyagramdan yazıldı: tablo ve sütun adları diyagramla aynıdır (`Durums.DurumAdı` dahil), diyagramda yer almayan tipler ve uzunluklar deneme ortamı için seçildi. Gerçek sistemde bu tablolar zaten vardır, bu kısım orada çalıştırılmaz. İkinci kısım widget için eklenen `Widgets` ve `TalepKaynaklari` tablolarıdır.

### Docker olmadan, bellekte

Python 3.10+ ile depo kökünde:

```sh
python -m pip install -r requirements.txt
python snapshot.py
python serve.py
```

Veriler yalnızca bellekte tutulur, sunucu kapanınca silinir. Seçim listeleri ve widget kayıtları yine [`db/seed.json`](db/seed.json)'dan okunur. İletişim bilgileri saklanmaz, yalnızca terminale yazılır. `ISYS_DB_HOST` ve `ISYS_DB_PASSWORD` ortam değişkenleri verilirse aynı sunucu bir SQL Server'a bağlanır (bunun için `python -m pip install pymssql tzdata`).

### Her iki yolda

[`db/seed.json`](db/seed.json)'daki seçim listeleri İŞYS formlarındaki ad ve numaralardır; `TalepTipiID` değerleri ve `Durums` satırları uydurmadır. Hiçbir şey üniversiteye iletilmez.

Bir demo sayfası `?gorunum=sohbet` ile açılırsa sunucu widget etiketine `data-gorunum="sohbet"` ekler ve sayfanın kendi demo bağlantılarına aynı parametreyi taşır. Örnek sayfalar listesindeki **Alternatif görünüm (sohbet tipi)** anahtarı bağlantıları buna göre değiştirir. Sunucu her demo sayfasına ayrıca `demo/nav.js` ekler: sol altta listeye dönen **← Örnekler** düğmesi. Bu düğmeler yalnızca yerel örneklerde vardır, widget'ın parçası değildir.

`demo/` altında [ESTÜ ana sitesinin](https://www.eskisehir.edu.tr/) (14 Aralık 2026) ve 13 Aralık 2026'da alınan beş birim sitesinin ana sayfası ve üçer duyurusu bulunur: [Bilgisayar Mühendisliği](https://ceng.eskisehir.edu.tr/), [Mühendislik Fakültesi](https://mf.eskisehir.edu.tr/), [Uluslararası İlişkiler Birimi](https://uib.eskisehir.edu.tr/), [Öğrenci İşleri Daire Başkanlığı](https://oidb.eskisehir.edu.tr/), [Yabancı Diller Yüksekokulu](https://ydyo.eskisehir.edu.tr/). İçerik ve markalar ilgili hak sahiplerine aittir. Her kopya widget'ı kendi koduyla (`data-widget="ceng"` gibi) yükler. İlk `snapshot.py` çalıştırması görsel, stil ve betikleri `assets/` altına indirir. Analitik betikleri ve iframe'ler çıkarılır. `python snapshot.py --refresh oidb ydyo` seçilen birimleri güncel içerikle yeniler.

UserWay erişilebilirlik betiği yalnızca ana sitede var; beş birim sitesinde yok. Ana site kopyası gerçek UserWay betiğini olduğu gibi yükler ve widget UserWay düğmesinin üstünde durur (UserWay yüklenemezse kaydındaki `AltBosluk = 88` ile). Birim kopyalarında UserWay yoktur.

Örnek sayfalardaki ön seçili birimler: Bilgisayar Mühendisliği ve Mühendislik Fakültesi için Mühendislik Fakültesi (5), ÖİDB için Genel Sekreterlik / Daire Başkanlığı (17), UİB ve YDYO için Birimler / Bölümler / Koordinatörlükler / Ofisler (18). İŞYS listesinde bu birimlerin kendi adı olmadığından son üçü tahmindir ve kurumla doğrulanmalıdır. ÖİDB ve YDYO kendi KVKK sayfalarını kullanır. Konum seçeneğini göstermek için UİB'nin düğmesi sağ ortada, YDYO'nunki sol ortadadır.

## Kontrol

Sunucu açıkken (bellekte ya da Docker'da) ikinci terminalde:

```sh
python -m pip install playwright
python -m playwright install chromium
python check.py
```

Tüm örnek sayfalarda açma, Escape ile kapatma, odağın düğmeye dönmesi ve yatay taşma; mobilde zorunlu alanlar, e-posta, telefon ve dosya boyutu doğrulaması, geri gitme, taslağın korunması, yerel API'ye gönderim ve gönderilen alanlar; ön seçili birim; talep sorgulama (bulunan, bulunamayan, yanıtlı); widget kayıtları (konum, pasif kayıt, bilinmeyen kod, başka alan adı); seçim listelerinin okunamaması ve yeniden denenmesi; başarısız gönderimden sonra yeniden deneme; kurulum sayfasındaki hazır ayarlar, `INSERT` satırı, kod ve önizleme sınanır. Ekran görüntüleri `output/playwright/` altına yazılır.

API prototipinin sözleşme ve güvenlik denetimleri: `python api/check.py`. Gereken iki kopyanın ayarları dosyanın başında yazar.
