-- 0006: mekân notları — "gittik, güvenliydi" ve "bize dokundu" (15 Aralık 2026)
-- Yalnızca yeni tablo ekler; var olan kayıtlara dokunmaz.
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
