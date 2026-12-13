# ESTÜ İŞYS Widget

Research dersi için yerel prototip. ESTÜ’nün resmî başvuru kanalı [İŞYS](https://isys.eskisehir.edu.tr/Home/Index). Bu demo kayıt açmaz. Örnek bilgiler kullanın.

## Çalıştırma

Python 3.10+ ile depo kökünde çalıştırın.

```sh
python -m pip install -r requirements.txt
python snapshot.py
python serve.py
```

[Demo seçiciyi açın](http://127.0.0.1:8190/). İlk kurulumda görsel, stil, font ve betikler kaynak sitelerden assets/ dizinine indirilir. Sonraki açılışlarda yalnızca son komut yeterlidir. Google Fonts ağ üzerinden yüklenir.

## Demo kapsamı

13 Aralık 2026 tarihinde [Bilgisayar Mühendisliği](https://ceng.eskisehir.edu.tr/), [Mühendislik Fakültesi](https://mf.eskisehir.edu.tr/) [Uluslararası İlişkiler Birimi](https://uib.eskisehir.edu.tr/), [Öğrenci İşleri Daire Başkanlığı](https://oidb.eskisehir.edu.tr/) ve [Yabancı Diller Yüksekokulu](https://ydyo.eskisehir.edu.tr/) ana sayfaları ve her birinden üç duyuru alındı. Sayfa içeriği ve markalar ilgili hak sahiplerine aittir. demo/ altındaki HTML kopyaları ve assets.json kaynak listesi sürümlenir. Diğer bağlantılar, arama ve ekler canlı sitelere gidebilir. Analitik betikleri ve iframe içerikleri çıkarıldı. `python snapshot.py --refresh` kopyaları güncel içerikle değiştirir. Yalnızca belirli birimleri almak için örneğin `python snapshot.py --refresh oidb ydyo` kullanın.

## Erişilebilirlik

[ESTÜ ana sayfası](https://www.eskisehir.edu.tr/), UserWay Accessibility Widget’ı kendi hesap kimliğiyle CDN’den yüklüyor. İncelenen beş birimin ana sayfa kaynaklarında aynı betik yok. Varsayılan demoda kontrast ve bağlantı vurgulama özellikleri olan yerel düğme görünür.

Aynı ürünü demoda denemek için kendi UserWay hesabınızdan siteniz için verilen kimliği PowerShell’de ayarlayıp sunucuyu o oturumdan başlatın.

```powershell
$env:ESTU_DEMO_USERWAY_ACCOUNT = "hesabinizdan-aldiginiz-kimlik"
python serve.py
```

UserWay’in alt sağ, büyük, bordo ve kişi simgeli görünüm ayarları ESTÜ ana sitesinden doğrulandı. Hesap kimliği depoda saklanmaz. [UserWay betik ayarları](https://help.userway.org/en/articles/15073139-userway-widget-advanced-script-attributes-guide).

## Tek betikle kurulum

Varsayılan görünüm iki adımlı klasik formdur. Her birimin kartında önce klasik form, ardından alternatif sürüm için birer ana sayfa ve duyuru bağlantısı yer alır. Yerel demo sayfaları için adresin sonuna `?widget=chat` eklemek de aynı görünümü açar.

```html
<script defer src="/widget.js" data-site="Mühendislik Fakültesi"
        data-bottom="88" data-demo="true" data-flow="chat"></script>
```

Sohbet görünümü için `data-flow="chat"` kullanın. Klasik form için bu niteliği kaldırın. Alternatif versiyon dört adımda türü, birim ve konuyu, açıklama ve eki, ardından iletişim bilgilerini alır. Seçenekler önceden tanımlıdır. Zorunlu alanlar yıldızla işaretlenir. Geçersiz bir değer varsa odak ilgili alana gider ve Türkçe bir düzeltme mesajı gösterilir. Paneli kapatıp aynı sayfada açmak taslağı, gönderim durumunu ve talep numarasını korur. Başarılı sonuç `Tamam` ile kapatılınca yeni bir form açılabilir.

* data-site kaynak birim adıdır. Eksikse alan adı kullanılır. data-bottom alttan uzaklığı piksel cinsinden belirler.
* Panel açıldığı anda site, pageTitle ve pageUrl alınır ve form gönderilirken diğer alanlarla aynı FormData nesnesine eklenir. Demo kopyalarında data-source özgün adresi sağlar. Canlı kullanımda güncel tarayıcı adresi kullanılır. Adresin yalnızca alan adı ve sayfa yolu alınır. GPS kullanılmaz. Kaynak site ile başvurunun yönlendirileceği Birim alanı birbirinden bağımsızdır.
* Gönderim sırasında tarayıcı ailesi (`browser`), işletim sistemi ailesi (`operatingSystem`) ve yaklaşık cihaz türü (`deviceType`) eklenir. Ham user-agent metni ve cihaz modeli forma eklenmez. Eşleşmeyen bilgiler `Bilinmiyor` olarak iletilir.
* İŞYS’de Bilgi Talebi, İstek, Memnuniyet, Öneri ve Şikayet formları aynı alan adlarını kullanıyor. İki görünüm de aynı alanları ve gönderim kodunu kullanır. 5 MB dosya ve 4000 karakter sınırı prototip tercihidir. Yönetici girişi ve talep sorgulama kapsam dışıdır.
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

UserWay hesap ortam değişkeni boşken kontrol 20 sayfada açma, Escape ile kapatma, klavye odağının geri dönmesi, yatay taşma ve ana sayfalardaki duyuru bağlantılarını sınar. Mobil klasik form ve sohbet gönderimlerinde kaynak bilgilerini doğrular. Sohbet kontrolünde zorunlu alanlar, ek boyutu, geri gitme, taslağın korunması ve yerel bir API taklidiyle başarısız gönderimden sonra yeniden deneme de kapsanır. Ekran görüntüleri output/playwright/ altına yazılır.
