# ESTÜ İŞYS Widget

[İŞYS](https://isys.eskisehir.edu.tr/Home/Index)'deki beş talep formunu (Bilgi Talebi, İstek, Memnuniyet, Öneri, Şikayet) ESTÜ sitelerinin köşesinde tek bir form olarak açan widget. Tek dosya, bağımlılık yok.

## Kurulum

```html
<script defer src="/widget.js" data-endpoint="/api/talep" data-site="Mühendislik Fakültesi"></script>
```

| Nitelik | Gerekli | Açıklama |
| --- | --- | --- |
| `data-endpoint` | Evet | Talebin gönderileceği adres. Yoksa widget yüklenmez ve konsola hata yazar. |
| `data-site` | Hayır | Talebin geldiği birimin adı. Yoksa alan adı kullanılır. |
| `data-bottom` | Hayır | Düğmenin alttan uzaklığı, piksel. Varsayılan 24. UserWay düğmesi olan [ana sitede](https://www.eskisehir.edu.tr/) 88 gibi bir değer gerekir. |
| `data-options` | Hayır | Birim, Konu ve Kullanıcı tipi listelerini bir JSON adresinden okur. Biçim, `widget.js` içindeki `choices` nesnesiyle aynı. Okunamazsa yerleşik listeler kullanılır. |
| `data-kvkk` | Hayır | KVKK aydınlatma metni. Varsayılan [ESTÜ KVKK sayfası](https://www.eskisehir.edu.tr/tr/Icerik/Detay/kvkk). |
| `data-track` | Hayır | Talep sorgulama sayfası. Varsayılan [İŞYS Talep Sorgula](https://isys.eskisehir.edu.tr/Home/TalepSorgu/). |

## Akış

1. **Talebiniz:** talep türü (beş kategori, düğme olarak), Birim, Konu, Açıklama, isteğe bağlı dosya.
2. **İletişim bilgileri:** ilk adımın özeti, Kullanıcı tipi, Ad, Soyad, E-posta, Telefon ve KVKK bağlantısı.
3. **Sonuç:** talep numarası, kopyala düğmesi ve Talep Sorgula bağlantısı.

Hatalı alana odaklanılır ve Türkçe bir mesaj gösterilir. Telefon yazılırken `0 532 123 45 67` biçimine getirilir, gönderilirken yalnızca rakamlar (`05321234567`) iletilir. Panel kapatılıp açıldığında taslak, süren gönderim ve sonuç korunur.

## Gönderilen veri

Widget `data-endpoint` adresine `multipart/form-data` POST yapar ve `{"id": "..."}` biçiminde JSON yanıt bekler. Alan adları İŞYS formlarıyla aynıdır: `type`, `BirimID`, `KonuID`, `Aciklama`, `dosyaurl`, `KullaniciTipiID`, `TalepKisiAdi`, `TalepKisiSoyadi`, `TalepKisiEposta`, `TalepKisiTelefon`.

Bunlara ek olarak şu alanlar gönderilir:

* `site`, `pageTitle`, `pageUrl`: talebin hangi sayfadan geldiği. Adresin yalnızca alan adı ve yolu alınır. Sayfada `<link rel="canonical">` varsa o kullanılır.
* `browser`, `operatingSystem`, `deviceType`: yalnızca aile adı (ör. Chrome, Android, Telefon). Ham user-agent metni gönderilmez.

Gerçek kullanım için kurumun bu sözleşmeyi karşılayan bir API sağlaması gerekir. İŞYS'nin kendi formuna farklı alan adlarından doğrudan POST yapmak büyük olasılıkla anti-forgery doğrulamasına takılır. Sunucuda doğrulama, dosya denetimi ve erişim kuralları belirlenmelidir.

## Tasarım kararı

Vanilla JavaScript, Shadow DOM ve yerleşik `<dialog>`. Sitenin stilleri widget'ı, widget'ın stilleri siteyi etkilemez. React/Vue bu boyutta bir form için gereksiz bağımlılık getirir. iframe ise sayfa bilgisini aktarmak ve boyutlandırmak için ek iletişim kodu ister.

## Yerel deneme

Python 3.10+ ile depo kökünde çalıştırın.

```sh
python -m pip install -r requirements.txt
python snapshot.py
python serve.py
```

Ardından [örnek sayfaları açın](http://127.0.0.1:8190/). `serve.py`, `/api/talep` adresinde İŞYS API'sinin yerini tutar: talebe rastgele bir numara verir, gelen alanları terminale yazar, hiçbir şeyi saklamaz veya üniversiteye iletmez.

`demo/` altında 13 Aralık 2026'da alınan beş birim sitesinin ana sayfası ve üçer duyurusu bulunur: [Bilgisayar Mühendisliği](https://ceng.eskisehir.edu.tr/), [Mühendislik Fakültesi](https://mf.eskisehir.edu.tr/), [Uluslararası İlişkiler Birimi](https://uib.eskisehir.edu.tr/), [Öğrenci İşleri Daire Başkanlığı](https://oidb.eskisehir.edu.tr/), [Yabancı Diller Yüksekokulu](https://ydyo.eskisehir.edu.tr/). İçerik ve markalar ilgili hak sahiplerine aittir. İlk `snapshot.py` çalıştırması görsel, stil ve betikleri `assets/` altına indirir. Analitik betikleri ve iframe'ler çıkarılır. `python snapshot.py --refresh oidb ydyo` seçilen birimleri güncel içerikle yeniler.

Bu beş birim sitesinde UserWay erişilebilirlik betiği bulunmuyor; yalnızca ana sitede var. Kopyalar da bu yüzden UserWay içermez.

## Kontrol

Sunucu açıkken ikinci terminalde:

```sh
python -m pip install playwright
python -m playwright install chromium
python check.py
```

Tüm örnek sayfalarda açma, Escape ile kapatma, odağın düğmeye dönmesi ve yatay taşma; mobilde zorunlu alanlar, e-posta, telefon ve dosya boyutu doğrulaması, geri gitme, taslağın korunması, yerel API'ye gönderim ve gönderilen alanlar; başarısız gönderimden sonra yeniden deneme sınanır. Ekran görüntüleri `output/playwright/` altına yazılır.
