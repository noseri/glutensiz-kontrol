-- Bizim listemiz: kendi eklediğimiz ürünler (Cloudflare D1 / SQLite).
-- Kayıtlar silinmez. "Listeden çıkar" yalnızca cikaran ve cikarildi alanlarını doldurur;
-- kimin, ne zaman eklediği sonradan değiştirilemez.
-- "Düzelt": eski kayıt çıkarılmış gibi kapanır, düzeltilmiş hali yeni kayıt olur (onceki = eski kaydın id'si).
-- Yeni kurulum için bu dosya yeterli; var olan veritabanı için migrations/ altındaki dosyalar sırayla uygulanır.

CREATE TABLE IF NOT EXISTS urunler (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  alan      TEXT NOT NULL CHECK (alan IN ('gida', 'ilac', 'kozmetik', 'takviye')),
  marka     TEXT NOT NULL,
  urun      TEXT NOT NULL,
  kategori  TEXT,
  dayanak   TEXT NOT NULL CHECK (dayanak IN ('paket', 'uretici', 'analiz', 'deneyim', 'diger')),
  notu      TEXT,
  ekleyen   TEXT NOT NULL,
  eklendi   TEXT NOT NULL,
  cikaran   TEXT,
  cikarildi TEXT,
  esas      TEXT NOT NULL,
  onceki    INTEGER REFERENCES urunler(id)
);

-- Aynı ürün listede iki kez durmasın (çıkarılanlar hariç).
CREATE UNIQUE INDEX IF NOT EXISTS urunler_esas_aktif ON urunler (esas) WHERE cikarildi IS NULL;

-- Eklenme kaydı değişmez.
CREATE TRIGGER IF NOT EXISTS urunler_ekleme_degismez
BEFORE UPDATE OF alan, marka, urun, kategori, dayanak, notu, ekleyen, eklendi, esas, onceki ON urunler
BEGIN
  SELECT RAISE(ABORT, 'Eklenme kaydı değiştirilemez.');
END;

-- Çıkarma kaydı da bir kez yazılır.
CREATE TRIGGER IF NOT EXISTS urunler_cikarma_degismez
BEFORE UPDATE OF cikaran, cikarildi ON urunler
WHEN OLD.cikarildi IS NOT NULL
BEGIN
  SELECT RAISE(ABORT, 'Çıkarma kaydı değiştirilemez.');
END;

-- Satır silinmez; ürün listeden çıkarılır.
CREATE TRIGGER IF NOT EXISTS urunler_silinmez
BEFORE DELETE ON urunler
BEGIN
  SELECT RAISE(ABORT, 'Kayıtlar silinmez; ürünü listeden çıkarın.');
END;

-- Tepkiler: her kişinin bir ürüne tepkisi (beğendi / beğenmedi, favori) ve isteğe bağlı beğenmeme nedeni.
-- Değişebilen tercihlerdir (denetim kaydı değil): kişi tepkisini değiştirebilir ya da kaldırabilir.
-- Ürün anahtarı: 'u|<numara>' dernek satırı (haftalık derlemenin kalıcı numarası) ya da 'b|<ilk kaydın id'si>'.
-- Kişisel bilgi: yalnızca şifreyle okunur; herkese açık hiçbir yere yazılmaz.
CREATE TABLE IF NOT EXISTS tepkiler (
  anahtar TEXT NOT NULL,
  kisi    TEXT NOT NULL,              -- görünen ad (şifreden)
  tepki   TEXT NOT NULL CHECK (tepki IN ('begen', 'begenme')),
  favori  INTEGER NOT NULL DEFAULT 0 CHECK (favori IN (0, 1)),
  neden   TEXT,                       -- beğenmeme nedeni
  alan    TEXT NOT NULL CHECK (alan IN ('gida', 'ilac', 'kozmetik', 'takviye')),
  marka   TEXT NOT NULL,              -- tepki anındaki ad: liste değişse de ne olduğu bilinsin
  urun    TEXT NOT NULL,
  zaman   TEXT NOT NULL,              -- son değişiklik (sunucu saati)
  PRIMARY KEY (anahtar, kisi),
  CHECK (favori = 0 OR tepki = 'begen')
);

-- "Bize dokundu" günlüğü: her olay ayrı kayıt (ne zaman, kim, ne oldu, parti no).
-- Kişi yalnızca kendi kaydını silebilir.
CREATE TABLE IF NOT EXISTS dokunmalar (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  anahtar TEXT NOT NULL,
  kisi    TEXT NOT NULL,
  tarih   TEXT NOT NULL,              -- olayın günü (YYYY-AA-GG, Türkiye saati)
  neden   TEXT CHECK (neden IN ('bulasma', 'agir', 'baska', 'bilinmiyor')),  -- olası neden
  notu    TEXT,
  parti   TEXT,                       -- paket bilgisi: parti no, son kullanma tarihi, üretici
  alan    TEXT NOT NULL CHECK (alan IN ('gida', 'ilac', 'kozmetik', 'takviye')),
  marka   TEXT NOT NULL,
  urun    TEXT NOT NULL,
  zaman   TEXT NOT NULL               -- kaydedildiği an (sunucu saati)
);
CREATE INDEX IF NOT EXISTS dokunmalar_anahtar ON dokunmalar (anahtar);

-- "Kontrol ettim": Bizim listemiz ürününün paketi yeniden okundu (kim, ne zaman). Kayıt değiştirilemez ve silinmez.
-- urun: o anki kaydın id'si; düzeltmeden sonra da eski kayda bağlı kontroller sayılır (uygulama zinciri izler).
CREATE TABLE IF NOT EXISTS kontroller (
  id    INTEGER PRIMARY KEY AUTOINCREMENT,
  urun  INTEGER NOT NULL,
  kisi  TEXT NOT NULL,
  zaman TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS kontroller_urun ON kontroller (urun);
CREATE TRIGGER IF NOT EXISTS kontroller_degismez
BEFORE UPDATE ON kontroller
BEGIN
  SELECT RAISE(ABORT, 'Kontrol kaydı değiştirilemez.');
END;
CREATE TRIGGER IF NOT EXISTS kontroller_silinmez
BEFORE DELETE ON kontroller
BEGIN
  SELECT RAISE(ABORT, 'Kontrol kaydı silinemez.');
END;

-- Mekân notları: "gittik, güvenliydi" ve "bize dokundu"; her ziyaret ayrı kayıt. Kişi yalnızca kendi kaydını silebilir.
CREATE TABLE IF NOT EXISTS mekan_notlari (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  anahtar TEXT NOT NULL,              -- 'm|<numara>': haftalık derlemenin verdiği kalıcı mekân numarası
  kisi    TEXT NOT NULL,
  tur     TEXT NOT NULL CHECK (tur IN ('guvenli', 'dokundu')),
  tarih   TEXT NOT NULL,              -- gidilen gün (YYYY-AA-GG, Türkiye saati)
  neden   TEXT CHECK (neden IN ('bulasma', 'agir', 'baska', 'bilinmiyor')),  -- yalnız "bize dokundu"
  notu    TEXT,                       -- ne yendi, ne oldu
  mekan   TEXT NOT NULL,              -- kayıt anındaki ad: liste değişse de neresi olduğu bilinsin
  yer     TEXT,                       -- ilçe, il
  zaman   TEXT NOT NULL,              -- kaydedildiği an (sunucu saati)
  CHECK (tur = 'dokundu' OR neden IS NULL)
);
CREATE INDEX IF NOT EXISTS mekan_notlari_anahtar ON mekan_notlari (anahtar);

-- Son kontrol: iki derneğin bütün sayfalarının en son ne zaman kontrol edilebildiği. Tek satır; herkese açık okunur.
CREATE TABLE IF NOT EXISTS durum (
  id      INTEGER PRIMARY KEY CHECK (id = 1),
  kontrol TEXT NOT NULL,              -- sunucu saati, Türkiye saatiyle: 2026-12-23T10:33+03:00
  liste   TEXT NOT NULL               -- o kontrolde doğrulanan data.json'ın "generated" değeri
);

-- Bildirimi açan telefonlar. Çıkış yapan, izni kaldıran ya da bildirim servisinin "bitti" dediği telefonun satırı silinir.
CREATE TABLE IF NOT EXISTS aboneler (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  adres       TEXT NOT NULL UNIQUE,   -- Apple'ın ya da Google'ın bu telefona verdiği adres; hiçbir yanıtta ve günlükte görünmez
  p256dh      TEXT NOT NULL,          -- telefonun açık anahtarı ve parolası: bildirimi yalnız o telefon açabilsin
  auth        TEXT NOT NULL,
  kisi        TEXT NOT NULL,          -- görünen ad (şifreden)
  cihaz       TEXT,
  eklendi     TEXT NOT NULL,          -- ilk kayıt: bundan önceki duyurular bu telefona gitmez
  guncellendi TEXT NOT NULL           -- son yenilenme: kişi başına 10 telefon sınırında en eskisi silinir
);

-- Duyurular: aynı anahtar bir kez kaydedilir; yeniden denemede de ilk metin gider.
CREATE TABLE IF NOT EXISTS duyurular (
  anahtar TEXT NOT NULL PRIMARY KEY,  -- 'liste|…' ya da 'gecikme|<son kontrol günü>'
  baslik  TEXT NOT NULL,
  metin   TEXT NOT NULL,
  zaman   TEXT NOT NULL
);

-- Hangi duyuru hangi telefona gitti: aynı duyuru aynı telefona iki kez gitmesin.
CREATE TABLE IF NOT EXISTS gonderimler (
  duyuru TEXT NOT NULL REFERENCES duyurular(anahtar),
  abone  INTEGER NOT NULL REFERENCES aboneler(id) ON DELETE CASCADE,
  gitti  INTEGER NOT NULL DEFAULT 0 CHECK (gitti IN (0, 1)),   -- 0: şu an gönderiliyor (aynı anda gelen ikinci çağrı atlar)
  zaman  TEXT NOT NULL,
  PRIMARY KEY (duyuru, abone)
);
