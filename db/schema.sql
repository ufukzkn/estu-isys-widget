-- İŞYS veritabanının widget için gereken kısmı ve widget tabloları (MSSQL).
--
-- 1. kısım İŞYS'nin var olan tablolarıdır. Bilgi İşlem'in paylaştığı diyagramdan yeniden
--    yazıldı: tablo ve sütun adları diyagramla aynıdır, sütun tipleri ve uzunlukları
--    deneme ortamı için seçildi. Gerçek sistemde bu tablolar zaten vardır, bu kısım çalıştırılmaz.
-- 2. kısım widget için eklenen yeni tablolardır. İŞYS'nin var olan tablolarına dokunmaz.
--
-- Her tablo yalnızca yoksa oluşturulur, betik tekrar çalıştırılabilir.

-- ===== 1. İŞYS tabloları (diyagramdan) =====

IF OBJECT_ID('KayitDurums') IS NULL
CREATE TABLE KayitDurums (
    KayitDurumID int IDENTITY PRIMARY KEY,
    KayitDurumAdi nvarchar(100) NOT NULL,
    KayitDurumAciklama nvarchar(500) NULL
);
GO
IF OBJECT_ID('Durums') IS NULL
CREATE TABLE Durums (
    DurumID int IDENTITY PRIMARY KEY,
    [DurumAdı] nvarchar(100) NOT NULL,  -- diyagramda noktasız ı ile yazılmış
    DurumAciklama nvarchar(500) NULL
);
GO
IF OBJECT_ID('KullaniciTipis') IS NULL
CREATE TABLE KullaniciTipis (
    KullaniciTipiID int IDENTITY PRIMARY KEY,
    KullaniciTipiAdi nvarchar(100) NOT NULL
);
GO
IF OBJECT_ID('Birimlers') IS NULL
CREATE TABLE Birimlers (
    BirimID int IDENTITY PRIMARY KEY,
    BirimAdi nvarchar(300) NOT NULL
);
GO
IF OBJECT_ID('TalepTipis') IS NULL
CREATE TABLE TalepTipis (
    TalepTipiID int IDENTITY PRIMARY KEY,
    TalepTipiAdi nvarchar(100) NOT NULL
);
GO
IF OBJECT_ID('Konus') IS NULL
CREATE TABLE Konus (
    KonuID int IDENTITY PRIMARY KEY,
    KonuAdi nvarchar(200) NOT NULL,
    KonuSiraNo int NOT NULL
);
GO
IF OBJECT_ID('AdminTipis') IS NULL
CREATE TABLE AdminTipis (
    AdminTipiID int IDENTITY PRIMARY KEY,
    AdminTipiAdi nvarchar(100) NOT NULL
);
GO
IF OBJECT_ID('Admins') IS NULL
CREATE TABLE Admins (
    AdminID int IDENTITY PRIMARY KEY,
    AdSoyad nvarchar(200) NOT NULL,
    Kullanici nvarchar(100) NOT NULL,
    Sifre nvarchar(500) NOT NULL,
    Eposta nvarchar(200) NULL,
    CalistigiBirim nvarchar(300) NULL,
    KayitDurumID int NOT NULL REFERENCES KayitDurums (KayitDurumID),
    AdminTipiID int NOT NULL REFERENCES AdminTipis (AdminTipiID),
    TcNo nvarchar(11) NULL
);
GO
IF OBJECT_ID('Taleps') IS NULL
CREATE TABLE Taleps (
    TalepID int IDENTITY PRIMARY KEY,
    TalepNo nvarchar(50) NOT NULL UNIQUE,
    TalepKisiAdi nvarchar(100) NOT NULL,
    TalepKisiSoyadi nvarchar(100) NOT NULL,
    TalepKisiEposta nvarchar(200) NOT NULL,
    TalepKisiTelefon nvarchar(20) NOT NULL,
    dosyaurl nvarchar(500) NULL,
    Aciklama nvarchar(4000) NOT NULL,
    TalepTarihi datetime NOT NULL,
    TalepIslemeAlinmaTarihi datetime NULL,
    TalepSonlanmaTarihi datetime NULL,
    KullaniciTipiID int NOT NULL REFERENCES KullaniciTipis (KullaniciTipiID),
    BirimID int NOT NULL REFERENCES Birimlers (BirimID),
    KonuID int NOT NULL REFERENCES Konus (KonuID),
    DurumID int NOT NULL REFERENCES Durums (DurumID),
    TalepTipiID int NOT NULL REFERENCES TalepTipis (TalepTipiID),
    KayitDurumID int NOT NULL REFERENCES KayitDurums (KayitDurumID),
    CevapAciklama nvarchar(4000) NULL,
    cevapdosyaurl nvarchar(500) NULL,
    IslemeAlan int NULL,         -- işlemi yapan yönetici (diyagramda ilişki çizilmemiş)
    IslemiSonlandiran int NULL
);
GO

-- ===== 2. Widget tabloları (yeni) =====

-- Hangi birime ya da siteye hangi kodla widget verildiği ve o widget'ın ayarları.
-- Site, sayfasına yalnızca data-widget="WidgetKodu" yazar; kalan ayarlar buradan okunur.
IF OBJECT_ID('Widgets') IS NULL
CREATE TABLE Widgets (
    WidgetID int IDENTITY PRIMARY KEY,
    WidgetKodu nvarchar(50) NOT NULL UNIQUE,
    BirimID int NULL REFERENCES Birimlers (BirimID),  -- formda önceden seçili birim
    SiteAdi nvarchar(200) NOT NULL,                    -- panelin üstünde yazan ad
    AlanAdi nvarchar(200) NOT NULL,                    -- widget'ın çalışacağı site
    Konum nvarchar(10) NOT NULL DEFAULT 'sag-alt'
        CHECK (Konum IN ('sag-alt', 'sag-orta', 'sol-alt', 'sol-orta')),
    Gorunum nvarchar(10) NOT NULL DEFAULT 'form' CHECK (Gorunum IN ('form', 'sohbet')),
    AltBosluk int NULL CHECK (AltBosluk BETWEEN 0 AND 400),  -- düğmenin alttan uzaklığı, piksel
    KvkkUrl nvarchar(500) NULL,                              -- boşsa ESTÜ'nün genel KVKK sayfası
    KayitDurumID int NOT NULL DEFAULT 1 REFERENCES KayitDurums (KayitDurumID),  -- pasifse widget açılmaz
    OlusturmaTarihi datetime NOT NULL DEFAULT GETDATE()
);
GO

-- Bir talebin hangi widget'tan ve sayfadan geldiği. Taleps'e sütun eklemek yerine ayrı tablo.
IF OBJECT_ID('TalepKaynaklari') IS NULL
CREATE TABLE TalepKaynaklari (
    TalepID int PRIMARY KEY REFERENCES Taleps (TalepID),
    WidgetID int NULL REFERENCES Widgets (WidgetID),
    SayfaUrl nvarchar(1000) NULL,
    SayfaBasligi nvarchar(300) NULL,
    Tarayici nvarchar(50) NULL,
    IsletimSistemi nvarchar(50) NULL,
    CihazTipi nvarchar(50) NULL
);
GO
