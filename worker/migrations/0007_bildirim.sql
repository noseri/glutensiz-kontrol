-- 0007: günlük kontrolün kaydı ve telefona bildirim (Web Push) (22 Aralık 2026)
-- Yalnızca yeni tablo ekler; var olan tablolara ve kayıtlara dokunmaz.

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
