# ESTÜ İŞYS Widget

Research dersi için yerel prototip. ESTÜ’nün resmî başvuru kanalı [İŞYS](https://isys.eskisehir.edu.tr/Home/Index). Bu demo kayıt açmaz. Örnek bilgiler kullanın.

## Çalıştırma

Python 3.10+ ile depo kökünde çalıştırın.

```sh
python -m pip install -r requirements.txt
python snapshot.py
python serve.py
```

[Demo seçiciyi açın](http://127.0.0.1:8190/). İlk kurulumda görsel, stil, font ve betikler kaynak sitelerden assets/ dizinine indirilir. Sonraki açılışlarda yalnızca son komut yeterlidir. Google Fonts ağ üzerinden yüklenir. Kaynak sunucuda bulunmayan eski GoodLayers desenine ait 404 uyarıları görülebilir.

## Demo kapsamı

13 Aralık 2026 tarihinde [Bilgisayar Mühendisliği](https://ceng.eskisehir.edu.tr/), [Mühendislik Fakültesi](https://mf.eskisehir.edu.tr/) ve [Uluslararası İlişkiler Birimi](https://uib.eskisehir.edu.tr/) ana sayfaları ve her birinden üç duyuru alındı. Sayfa içeriği ve markalar ilgili hak sahiplerine aittir. demo/ altındaki HTML kopyaları ve assets.json kaynak listesi sürümlenir. Diğer bağlantılar, arama ve ekler canlı sitelere gidebilir. Analitik betikleri ve iframe içerikleri çıkarıldı. `python snapshot.py --refresh` kopyaları güncel içerikle değiştirir.

Ana ESTÜ sitesindeki UserWay hizmeti bu üç birimin kaynak HTML’inde görünmedi. demo/access.js, yerleşimi sınamak için kontrast ve bağlantı vurgulama seçenekleri sunan ayrı bir yerel örnektir. Widget bu betiğe bağlı değildir.

## Tek betikle kurulum

```html
<script defer src="/widget.js" data-site="Mühendislik Fakültesi"
        data-bottom="88" data-demo="true"></script>
```

* data-site kaynak birim adıdır. Eksikse alan adı kullanılır. data-bottom alttan uzaklığı piksel cinsinden belirler.
* Panel açılırken site, pageTitle ve pageUrl alınır. Demo kopyalarında data-source özgün bağlantıyı belirtir. Canlı kullanımda bu niteliği kaldırın. Sorgu dizisi, URL parçası ve GPS bilgisi gönderilmez.
* İŞYS’de Bilgi Talebi, İstek, Memnuniyet, Öneri ve Şikayet formları aynı alan adlarını kullanıyor. İlk adımda tür, birim, konu, açıklama ve isteğe bağlı dosya seçilir. İkinci adımda kullanıcı tipi ve iletişim bilgileri alınır. 5 MB dosya ve 4000 karakter sınırı prototip tercihidir. Yönetici girişi ve talep sorgulama kapsam dışıdır.
* Demo, tarayıcıda isys-demo olayını üretir. event.detail.id örnek numara, event.detail.data FormData nesnesidir. Kalıcı kayıt veya sunucu gönderimi yapılmaz.
* Gerçek bağlantı için kurumun onayladığı bir API gerekir. data-demo niteliğini kaldırıp data-endpoint tanımladığınızda widget multipart/form-data POST yapar ve JSON biçiminde id bekler. Bu, prototipin önerdiği sözleşmedir. İŞYS ile uyumluluğu doğrulanmadı. Sunucuda doğrulama, dosya denetimi, kişisel veri işleme koşulları ve erişim kuralları belirlenmelidir.

## Tasarım kararı

Vanilla JavaScript, Shadow DOM ve yerleşik dialog ile tek dosya yeterli. Ek çalışma zamanı veya derleme yok. React/Vue bu boyutta bir form için dağıtım bağımlılığı getiriyor. iframe daha güçlü izolasyon sağlarken kaynak sayfa bilgisini aktarmak ve paneli boyutlandırmak için ek iletişim gerektiriyor. Sayfalardaki MVC benzeri yollar ve jQuery Unobtrusive betikleri ASP.NET MVC ile uyumlu. Sunucu teknolojisi kesin olarak doğrulanamadı. Widget sunucu teknolojisinden bağımsızdır.

## Kontrol

Sunucu açıkken ikinci terminalde aşağıdaki komutları çalıştırın.

```sh
python -m pip install playwright
python -m playwright install chromium
python check.py
```

Kontrol 12 sayfada açma, Escape ile kapatma, yatay taşma ve ana sayfalardaki duyuru bağlantılarını sınar. Ardından mobil genişlikte örnek gönderimin kaynak bilgilerini doğrular. Ekran görüntüleri output/playwright/ altına yazılır.
