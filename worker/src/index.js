/**
 * Glutensiz Kontrol — "Bizim listemiz" sunucusu (Cloudflare Worker + D1)
 *
 * GET /durum dışında hepsi şifre ister (Authorization: Bearer <şifre>); kişisel bilgi olduğu için okuma da dahil.
 *   GET  /durum  → {kontrol, liste}: dernek sayfaları en son ne zaman kontrol edilebildi, hangi liste doğrulandı (herkese açık)
 *   GET  /ben    → bu şifre kimin?
 *   GET  /veri   → Bizim listemiz (listede ve çıkarılmış), tepkiler ve dokunma kayıtları, bildirim anahtarı: tek istekte
 *   POST /ekle   → ürün ekle   {alan, marka, urun, kategori?, dayanak, notu?}
 *   POST /cikar  → listeden çıkar {id}
 *   POST /kontrol → Bizim listemiz ürününü yeniden kontrol ettim {id} (paket yeniden okundu; kimin, ne zaman)
 *   POST /duzelt → düzelt {id, alan, marka, urun, kategori?, dayanak, notu?}: eski kayıt "düzeltildi" olarak
 *                  geçmişe alınır, düzeltilmiş hali yeni kayıt olarak eklenir (onceki = eski kaydın id'si)
 *   POST /tepki  → kendi tepkini kaydet ya da kaldır {anahtar, tepki, favori, neden?, alan, marka, urun}
 *   POST /dokunma     → "bize dokundu" kaydı ekle {anahtar, tarih, neden?, notu?, parti?, alan, marka, urun}
 *   POST /dokunma-sil → kendi dokunma kaydını sil {id}
 *   POST /mekan-notu     → mekân notu ekle {anahtar, tur: 'guvenli'|'dokundu', tarih?, neden?, notu?, mekan, yer?}
 *   POST /mekan-notu-sil → kendi mekân notunu sil {id}
 *   POST /durum  → günlük kontrol tamamlandı {liste}: saati sunucu yazar
 *   POST /duyur  → değişikliği telefonlara bildir {anahtar, baslik, metin}: aynı anahtar aynı telefona bir kez gider;
 *                  yeniden çağrılınca yalnız alamayanlara denenir → {yeni, gonderildi, kalan, silinen}
 *   POST /abone  → bu telefona bildirim gelsin {adres, p256dh, auth, cihaz?}
 *   POST /abone-sil     → bu telefona bildirim gelmesin {adres}
 *   POST /bildirim-dene → bu telefona deneme bildirimi {adres}; kayıt yoksa 404, sona ermişse silinir ve 410, gönderilemezse 502
 *   Ürün anahtarı: 'u|<numara>' dernek satırı (haftalık derlemenin verdiği kalıcı numara) ya da
 *   'b|<ilk kaydın id'si>' Bizim listemiz ürünü (düzeltmelerde değişmez).
 *   Mekân anahtarı: 'm|<numara>' (haftalık derlemenin verdiği kalıcı mekân numarası).
 *
 * Kimin eklediğini ya da çıkardığını şifre belirler (KISILER: gizli değerin adı → görünen ad),
 * zamanı sunucunun saati belirler. Uygulamadan gelen bir ad ya da tarih hiç kullanılmaz.
 * Kayıtlar silinmez; veritabanındaki tetikleyiciler eklenme ve çıkarma kaydının sonradan
 * değiştirilmesini de engeller (bkz. schema.sql).
 *
 * Bildirimin şifrelenmesi ve gönderilmesi bildirim.js'tedir. Günde bir (cron) listelerin kontrol edilip edilemediğine bakılır.
 */

import { acikAnahtar, aboneKaldir, adresUygun, anahtarUygun, duyur, gecikme, gonder } from './bildirim.js';

const ALANLAR = new Set(['gida', 'ilac', 'kozmetik', 'takviye']);
const DAYANAKLAR = new Set(['paket', 'uretici', 'analiz', 'deneyim', 'diger']);
const SINIR = { marka: 60, urun: 120, kategori: 60, notu: 280, tmarka: 80, turun: 300, neden: 140, dnotu: 200, parti: 80, mekan: 120, yer: 80, cihaz: 40, baslik: 80, metin: 600 };
const ETIKET = { marka: 'Marka', urun: 'Ürün adı', kategori: 'Kategori', notu: 'Not', tmarka: 'Marka', turun: 'Ürün adı', neden: 'Neden', dnotu: 'Not', parti: 'Paket bilgisi', mekan: 'Mekân adı', yer: 'Yer', cihaz: 'Cihaz adı', baslik: 'Başlık', metin: 'Metin' };
const DNEDEN = new Set(['bulasma', 'agir', 'baska', 'bilinmiyor']);  // dokunmanın olası nedeni
const TSUTUN = 'anahtar, kisi, tepki, favori, neden, alan, marka, urun, zaman';
const DSUTUN = 'id, anahtar, kisi, tarih, neden, notu, parti, alan, marka, urun, zaman';
const KSUTUN = 'id, urun, kisi, zaman';
const MSUTUN = 'id, anahtar, kisi, tur, tarih, neden, notu, mekan, yer, zaman';
const SUTUNLAR = 'id, alan, marka, urun, kategori, dayanak, notu, ekleyen, eklendi, cikaran, cikarildi, onceki';
const enc = new TextEncoder();

class Hata extends Error {
  constructor(durum, mesaj, ek) {
    super(mesaj);
    this.durum = durum;
    this.ek = ek || null;
  }
}

const bekle = ms => new Promise(r => setTimeout(r, ms));

function yanit(veri, durum, cors) {
  return new Response(JSON.stringify(veri), {
    status: durum,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      ...cors,
    },
  });
}

function corsBasliklari(req, env) {
  const origin = req.headers.get('Origin');
  const izinli = String(env.IZINLI_KOKENLER || '').split(',').map(s => s.trim()).filter(Boolean);
  const h = { Vary: 'Origin' };
  if (origin && izinli.includes(origin)) h['Access-Control-Allow-Origin'] = origin;
  return h;
}

// Görünmez ve yön değiştiren karakterleri at, boşlukları sadeleştir, uzunluğu denetle.
function temizle(deger, alan, zorunlu) {
  const s = deger == null ? '' : String(deger)
    .normalize('NFC')
    .replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  if (zorunlu && !s) throw new Hata(400, ETIKET[alan] + ' boş olamaz.');
  if (s.length > SINIR[alan]) throw new Hata(400, ETIKET[alan] + ' en fazla ' + SINIR[alan] + ' karakter olabilir.');
  return s || null;
}

// Aynı ürünü iki kez eklememek için karşılaştırma anahtarı (Türkçe harf ve büyük/küçük harf farkı yok sayılır).
function esasla(s) {
  return String(s || '')
    .normalize('NFC')
    .replace(/I/g, 'ı').replace(/İ/g, 'i')
    .toLowerCase()
    .replace(/[çğıöşüâîû]/g, c => ({ 'ç': 'c', 'ğ': 'g', 'ı': 'i', 'ö': 'o', 'ş': 's', 'ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u' })[c])
    .normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9%&+]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

// ---- kimlik
async function ozet(s) {
  return new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(s)));
}

function ayni(a, b) {
  if (a.byteLength !== b.byteLength) return false;
  if (crypto.subtle.timingSafeEqual) return crypto.subtle.timingSafeEqual(a, b);
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i];
  return d === 0;
}

function kisiler(env) {
  try {
    return Object.entries(JSON.parse(env.KISILER || '{}'))
      .filter(([ad, gorunen]) => /^ANAHTAR_[A-Z0-9_]+$/.test(ad) && typeof gorunen === 'string' && gorunen.trim());
  } catch {
    return [];
  }
}

// Uygulama şifreyi encodeURIComponent ile gönderir: başlıklar yalnızca Latin-1 taşıyabildiği için
// ı, ş, ğ, İ gibi harfler kodlanmadan gönderilemez. Kodlanmamış (eski) biçim de kabul edilir.
function sifreAdaylari(ham) {
  let cozulmus = ham;
  try { cozulmus = decodeURIComponent(ham); } catch { /* kodlanmamış */ }
  return [...new Set([cozulmus, ham].map(s => s.normalize('NFC').trim()))].filter(s => s.length >= 8 && s.length <= 256);
}

async function kim(req, env) {
  const m = (req.headers.get('Authorization') || '').match(/^Bearer\s+([\s\S]+)$/);
  if (!m) return null;
  const adaylar = sifreAdaylari(m[1].trim());
  if (!adaylar.length) return null;
  const ozetler = await Promise.all(adaylar.map(ozet));
  let bulunan = null;
  for (const [degisken, gorunen] of kisiler(env)) {
    const gizli = typeof env[degisken] === 'string' ? env[degisken].normalize('NFC').trim() : '';
    if (gizli.length < 8) continue;
    const go = await ozet(gizli);
    // erken çıkmadan hepsini karşılaştır: yanıt süresi hangi şifrenin denendiğini ele vermesin
    for (const vo of ozetler) if (ayni(vo, go) && !bulunan) bulunan = gorunen.trim();
  }
  return bulunan;
}

// ---- istek gövdesi
async function govde(req) {
  if (!(req.headers.get('Content-Type') || '').includes('application/json')) throw new Hata(415, 'İstek JSON olmalı.');
  const metin = await req.text();
  if (metin.length > 4096) throw new Hata(413, 'İstek çok büyük.');
  let v = null;
  try { v = JSON.parse(metin); } catch { /* aşağıda */ }
  if (!v || typeof v !== 'object' || Array.isArray(v)) throw new Hata(400, 'İstek okunamadı.');
  return v;
}

// ---- işlemler
async function veri(env) {
  const anahtar = acikAnahtar(env);
  const [u, t, d, k, m] = await env.DB.batch([
    env.DB.prepare(`SELECT ${SUTUNLAR} FROM urunler ORDER BY id DESC`),
    env.DB.prepare(`SELECT ${TSUTUN} FROM tepkiler ORDER BY zaman DESC`),
    env.DB.prepare(`SELECT ${DSUTUN} FROM dokunmalar ORDER BY tarih DESC, id DESC`),
    env.DB.prepare(`SELECT ${KSUTUN} FROM kontroller ORDER BY id DESC`),
    env.DB.prepare(`SELECT ${MSUTUN} FROM mekan_notlari ORDER BY tarih DESC, id DESC`),
  ]);
  const urunler = [], cikarilanlar = [];
  for (const r of u.results) (r.cikarildi ? cikarilanlar : urunler).push(r);
  return { zaman: new Date().toISOString(), urunler, cikarilanlar, tepkiler: t.results, dokunmalar: d.results, kontroller: k.results,
    mekan_notlari: m.results, bildirim: anahtar ? { anahtar } : null };
}

// ürün alanlarını denetle ve sadeleştir (ekleme ve düzeltmede ortak)
function alanlar(g) {
  const alan = String(g.alan || '');
  if (!ALANLAR.has(alan)) throw new Hata(400, 'Hangi listeye (Gıda, İlaç…) ekleneceğini seçin.');
  const dayanak = String(g.dayanak || '');
  if (!DAYANAKLAR.has(dayanak)) throw new Hata(400, 'Neye dayanarak eklediğinizi seçin.');
  const marka = temizle(g.marka, 'marka', true);
  const urun = temizle(g.urun, 'urun', true);
  const kategori = temizle(g.kategori, 'kategori', false);
  const notu = temizle(g.notu, 'notu', false);
  const em = esasla(marka), eu = esasla(urun);
  if (!em || !eu) throw new Hata(400, 'Marka ve ürün adında harf ya da rakam olmalı.');
  return { alan, marka, urun, kategori, dayanak, notu, esas: alan + '|' + em + '|' + eu };
}

async function zatenVar(env, esas, mesaj) {
  const mevcut = await env.DB.prepare(`SELECT ${SUTUNLAR} FROM urunler WHERE esas = ? AND cikarildi IS NULL`).bind(esas).first();
  return new Hata(409, mesaj, { urun: mevcut });
}

async function ekle(req, env, ad) {
  const v = alanlar(await govde(req));
  try {
    return await env.DB.prepare(
      `INSERT INTO urunler (alan, marka, urun, kategori, dayanak, notu, ekleyen, eklendi, esas)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING ${SUTUNLAR}`
    ).bind(v.alan, v.marka, v.urun, v.kategori, v.dayanak, v.notu, ad, new Date().toISOString(), v.esas).first();
  } catch (e) {
    if (/UNIQUE/i.test(String(e && e.message))) throw await zatenVar(env, v.esas, 'Bu ürün zaten listede.');
    throw e;
  }
}

// Düzeltme: iki adım tek işlemde (D1 batch). Eski kayıt düzeltenin adı ve saatiyle geçmişe alınır,
// düzeltilmiş hali "onceki" ile ona bağlı yeni kayıt olur. Adımlardan biri olmazsa hiçbiri olmaz.
async function duzelt(req, env, ad) {
  const g = await govde(req);
  const id = Number(g.id);
  if (!Number.isSafeInteger(id) || id < 1) throw new Hata(400, 'Hangi ürünün düzeltileceği belirtilmemiş.');
  const v = alanlar(g);
  const yok = () => new Hata(404, 'Bu ürün listede değil; az önce çıkarılmış ya da düzeltilmiş olabilir.');
  const eski = await env.DB.prepare(`SELECT ${SUTUNLAR} FROM urunler WHERE id = ?`).bind(id).first();
  if (!eski || eski.cikarildi) throw yok();
  if (['alan', 'marka', 'urun', 'kategori', 'dayanak', 'notu'].every(k => (eski[k] || null) === (v[k] || null))) {
    throw new Hata(400, 'Değişiklik yapmadınız.');
  }
  const zaman = new Date().toISOString();
  let sonuc;
  try {
    sonuc = await env.DB.batch([
      env.DB.prepare('UPDATE urunler SET cikaran = ?, cikarildi = ? WHERE id = ? AND cikarildi IS NULL').bind(ad, zaman, id),
      env.DB.prepare(
        `INSERT INTO urunler (alan, marka, urun, kategori, dayanak, notu, ekleyen, eklendi, esas, onceki)
         SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
         WHERE EXISTS (SELECT 1 FROM urunler WHERE id = ? AND cikarildi = ? AND cikaran = ?)
         RETURNING ${SUTUNLAR}`
      ).bind(v.alan, v.marka, v.urun, v.kategori, v.dayanak, v.notu, ad, zaman, v.esas, id, id, zaman, ad),
    ]);
  } catch (e) {
    if (/UNIQUE/i.test(String(e && e.message))) throw await zatenVar(env, v.esas, 'Bu adla başka bir ürün zaten listede.');
    throw e;
  }
  const yeni = sonuc[1] && sonuc[1].results && sonuc[1].results[0];
  if (!yeni) throw yok();  // bu arada başkası çıkardı ya da düzeltti
  const eskiSon = await env.DB.prepare(`SELECT ${SUTUNLAR} FROM urunler WHERE id = ?`).bind(id).first();
  return { eski: eskiSon, yeni };
}

async function cikar(req, env, ad) {
  const g = await govde(req);
  const id = Number(g.id);
  if (!Number.isSafeInteger(id) || id < 1) throw new Hata(400, 'Hangi ürünün çıkarılacağı belirtilmemiş.');
  const r = await env.DB.prepare(
    `UPDATE urunler SET cikaran = ?, cikarildi = ? WHERE id = ? AND cikarildi IS NULL RETURNING ${SUTUNLAR}`
  ).bind(ad, new Date().toISOString(), id).first();
  if (!r) throw new Hata(404, 'Bu ürün listede değil; az önce çıkarılmış olabilir.');
  return r;
}

// "kontrol ettim": paketi yeniden okudum (yalnızca listedeki ürün için; kayıt değiştirilemez)
async function kontrol(req, env, ad) {
  const g = await govde(req);
  const id = Number(g.id);
  if (!Number.isSafeInteger(id) || id < 1) throw new Hata(400, 'Hangi ürünün kontrol edildiği belirtilmemiş.');
  const r = await env.DB.prepare(
    `INSERT INTO kontroller (urun, kisi, zaman) SELECT id, ?, ? FROM urunler WHERE id = ? AND cikarildi IS NULL RETURNING ${KSUTUN}`
  ).bind(ad, new Date().toISOString(), id).first();
  if (!r) throw new Hata(404, 'Bu ürün listede değil; çıkarılmış ya da düzeltilmiş olabilir.');
  return { kontrol: r };
}

// ---- tepkiler ve dokunma kayıtları (kişisel: okuması da şifre ister)
// hangi ürün: anahtar + o anki ad (liste değişse de ne olduğu bilinsin)
function urunBilgisi(g) {
  const anahtar = String(g.anahtar || '').trim();
  if (!/^[ub]\|[1-9][0-9]{0,8}$/.test(anahtar)) throw new Hata(400, 'Hangi ürün olduğu belirtilmemiş.');
  const alan = String(g.alan || '');
  if (!ALANLAR.has(alan)) throw new Hata(400, 'Ürünün listesi belirtilmemiş.');
  return { anahtar, alan, marka: temizle(g.marka, 'tmarka', true), urun: temizle(g.urun, 'turun', true) };
}

async function tepkiVer(req, env, ad) {
  const g = await govde(req);
  const u = urunBilgisi(g);
  let tepki = g.tepki == null || g.tepki === '' ? null : String(g.tepki);
  if (tepki !== null && tepki !== 'begen' && tepki !== 'begenme') throw new Hata(400, 'Geçersiz tepki.');
  const favori = g.favori ? 1 : 0;
  if (favori) tepki = 'begen';  // favori, beğeni sayılır
  const neden = tepki === 'begenme' ? temizle(g.neden, 'neden', false) : null;
  if (!tepki) {  // tepki kaldırıldı
    await env.DB.prepare('DELETE FROM tepkiler WHERE anahtar = ? AND kisi = ?').bind(u.anahtar, ad).run();
    return { anahtar: u.anahtar, kisi: ad, tepki: null };
  }
  const zaman = new Date().toISOString();
  const r = await env.DB.prepare(
    `INSERT INTO tepkiler (anahtar, kisi, tepki, favori, neden, alan, marka, urun, zaman)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
     ON CONFLICT (anahtar, kisi) DO UPDATE SET
       tepki = excluded.tepki, favori = excluded.favori, neden = excluded.neden,
       alan = excluded.alan, marka = excluded.marka, urun = excluded.urun, zaman = excluded.zaman
     RETURNING ${TSUTUN}`
  ).bind(u.anahtar, ad, tepki, favori, neden, u.alan, u.marka, u.urun, zaman).first();
  return { anahtar: u.anahtar, kisi: ad, tepki: r };
}

// Türkiye saatiyle bugünün tarihi (YYYY-AA-GG)
const bugun = () => new Date(Date.now() + 3 * 3600e3).toISOString().slice(0, 10);

// olayın günü: verilmezse bugün; ileri ya da okunamayan tarih kabul edilmez
function tarihOku(deger) {
  const tarih = String(deger || bugun());
  if (!/^\d{4}-\d{2}-\d{2}$/.test(tarih) || isNaN(Date.parse(tarih + 'T00:00:00Z')) || new Date(tarih + 'T00:00:00Z').toISOString().slice(0, 10) !== tarih)
    throw new Hata(400, 'Tarih okunamadı.');
  if (tarih > bugun()) throw new Hata(400, 'İleri bir tarih seçilemez.');
  if (tarih < '2000-01-01') throw new Hata(400, 'Tarih çok eski.');
  return tarih;
}

async function dokunmaEkle(req, env, ad) {
  const g = await govde(req);
  const u = urunBilgisi(g);
  const tarih = tarihOku(g.tarih);
  const notu = temizle(g.notu, 'dnotu', false), parti = temizle(g.parti, 'parti', false);
  const neden = g.neden == null || g.neden === '' ? null : String(g.neden);
  if (neden !== null && !DNEDEN.has(neden)) throw new Hata(400, 'Geçersiz neden.');
  const r = await env.DB.prepare(
    `INSERT INTO dokunmalar (anahtar, kisi, tarih, neden, notu, parti, alan, marka, urun, zaman)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING ${DSUTUN}`
  ).bind(u.anahtar, ad, tarih, neden, notu, parti, u.alan, u.marka, u.urun, new Date().toISOString()).first();
  return { dokunma: r };
}

async function dokunmaSil(req, env, ad) {
  const g = await govde(req);
  const id = Number(g.id);
  if (!Number.isInteger(id) || id < 1) throw new Hata(400, 'Hangi kayıt olduğu belirtilmemiş.');
  const r = await env.DB.prepare('DELETE FROM dokunmalar WHERE id = ? AND kisi = ? RETURNING id').bind(id, ad).first();
  if (!r) {
    const var_ = await env.DB.prepare('SELECT kisi FROM dokunmalar WHERE id = ?').bind(id).first();
    throw var_ ? new Hata(403, 'Yalnızca kendi kaydınızı silebilirsiniz.') : new Hata(404, 'Bu kayıt bulunamadı.');
  }
  return { silindi: id };
}

// ---- mekân notları: "gittik, güvenliydi" ve "bize dokundu" (her ziyaret ayrı kayıt; kişi yalnız kendi kaydını siler)
async function mekanNotu(req, env, ad) {
  const g = await govde(req);
  const anahtar = String(g.anahtar || '').trim();
  if (!/^m\|[1-9][0-9]{0,8}$/.test(anahtar)) throw new Hata(400, 'Hangi mekân olduğu belirtilmemiş.');
  const tur = String(g.tur || '');
  if (tur !== 'guvenli' && tur !== 'dokundu') throw new Hata(400, 'Gittiniz mi, dokundu mu: seçin.');
  const tarih = tarihOku(g.tarih);
  const mekan = temizle(g.mekan, 'mekan', true), yer = temizle(g.yer, 'yer', false), notu = temizle(g.notu, 'dnotu', false);
  let neden = tur === 'dokundu' && g.neden != null && g.neden !== '' ? String(g.neden) : null;   // güvenli ziyarette neden olmaz
  if (neden !== null && !DNEDEN.has(neden)) throw new Hata(400, 'Geçersiz neden.');
  const r = await env.DB.prepare(
    `INSERT INTO mekan_notlari (anahtar, kisi, tur, tarih, neden, notu, mekan, yer, zaman)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING ${MSUTUN}`
  ).bind(anahtar, ad, tur, tarih, neden, notu, mekan, yer, new Date().toISOString()).first();
  return { not: r };
}

async function mekanNotuSil(req, env, ad) {
  const g = await govde(req);
  const id = Number(g.id);
  if (!Number.isInteger(id) || id < 1) throw new Hata(400, 'Hangi kayıt olduğu belirtilmemiş.');
  const r = await env.DB.prepare('DELETE FROM mekan_notlari WHERE id = ? AND kisi = ? RETURNING id').bind(id, ad).first();
  if (!r) {
    const var_ = await env.DB.prepare('SELECT kisi FROM mekan_notlari WHERE id = ?').bind(id).first();
    throw var_ ? new Hata(403, 'Yalnızca kendi kaydınızı silebilirsiniz.') : new Hata(404, 'Bu kayıt bulunamadı.');
  }
  return { silindi: id };
}

// ---- son kontrol: iki derneğin bütün sayfaları en son ne zaman kontrol edilebildi (okuması herkese açık)
async function durumOku(env) {
  return await env.DB.prepare('SELECT kontrol, liste FROM durum WHERE id = 1').first() || { kontrol: null, liste: null };
}

async function durumYaz(req, env) {
  const g = await govde(req);
  const liste = String(g.liste || '');   // data.json'ın "generated" değeri: 2026-12-22T11:53+03:00
  if (!/^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2}))?$/.test(liste) || isNaN(Date.parse(liste))) throw new Hata(400, 'Listenin tarihi okunamadı.');
  const kontrol = new Date(Date.now() + 3 * 3600e3).toISOString().slice(0, 16) + '+03:00';   // Türkiye saati
  return await env.DB.prepare(
    `INSERT INTO durum (id, kontrol, liste) VALUES (1, ?, ?)
     ON CONFLICT (id) DO UPDATE SET kontrol = excluded.kontrol, liste = excluded.liste RETURNING kontrol, liste`
  ).bind(kontrol, liste).first();
}

// ---- telefon bildirimi (gönderim bildirim.js'te)
async function duyuru(req, env) {
  const g = await govde(req);
  const anahtar = String(g.anahtar || '');
  if (!/^[a-z0-9|:.-]{1,80}$/.test(anahtar)) throw new Hata(400, 'Duyurunun anahtarı geçersiz.');
  const baslik = temizle(g.baslik, 'baslik', true);
  const metin = String(g.metin || '').split('\n').map(s => temizle(s, 'metin', false)).filter(Boolean).join('\n');   // satır sonları kalır
  if (!metin) throw new Hata(400, 'Metin boş olamaz.');
  if (metin.length > SINIR.metin) throw new Hata(400, 'Metin en fazla ' + SINIR.metin + ' karakter olabilir.');
  return await duyur(env, { anahtar, baslik, metin });
}

function telefonAdresi(g) {
  try { return new URL(String(g.adres || '')).href; } catch { return ''; }
}

async function aboneOl(req, env, ad) {
  const g = await govde(req);
  if (!acikAnahtar(env)) throw new Hata(503, 'Bildirimler sunucuda henüz açılmamış.');
  const adres = telefonAdresi(g), p256dh = String(g.p256dh || ''), auth = String(g.auth || '');
  if (!adresUygun(adres, env)) throw new Hata(400, 'Bu telefonun bildirim adresi tanınmadı.');
  if (!await anahtarUygun(p256dh, auth)) throw new Hata(400, 'Bu telefonun bildirim anahtarı okunamadı.');
  const cihaz = temizle(g.cihaz, 'cihaz', false), zaman = new Date().toISOString();
  await env.DB.batch([
    env.DB.prepare(
      `INSERT INTO aboneler (adres, p256dh, auth, kisi, cihaz, eklendi, guncellendi) VALUES (?, ?, ?, ?, ?, ?, ?)
       ON CONFLICT (adres) DO UPDATE SET p256dh = excluded.p256dh, auth = excluded.auth, kisi = excluded.kisi,
         cihaz = COALESCE(excluded.cihaz, aboneler.cihaz), guncellendi = excluded.guncellendi`
    ).bind(adres, p256dh, auth, ad, cihaz, zaman, zaman),
    // kişi başına en çok 10 telefon: en uzun süredir yenilenmeyen silinir
    env.DB.prepare('DELETE FROM aboneler WHERE kisi = ?1 AND id NOT IN (SELECT id FROM aboneler WHERE kisi = ?1 ORDER BY guncellendi DESC, id DESC LIMIT 10)').bind(ad),
  ]);
  return { tamam: true };
}

async function aboneSil(req, env, ad) {
  const g = await govde(req);
  const r = await env.DB.prepare('DELETE FROM aboneler WHERE adres = ? AND kisi = ? RETURNING id').bind(telefonAdresi(g), ad).first();
  return { silindi: !!r };
}

async function bildirimDene(req, env, ad) {
  const g = await govde(req);
  const a = await env.DB.prepare('SELECT id, adres, p256dh, auth FROM aboneler WHERE adres = ? AND kisi = ?').bind(telefonAdresi(g), ad).first();
  if (!a) throw new Hata(404, 'Bu telefon bildirimlere kayıtlı değil.');
  const r = await gonder(env, a, { anahtar: 'deneme|' + crypto.randomUUID(), baslik: 'Deneme bildirimi',   // her deneme ayrı görünsün
    metin: 'Bildirimler bu telefonda çalışıyor. Listelerde bir ürün değişince haberiniz olur.' });
  if (r.sonuc === 'gitti') return { gonderildi: true };
  const ek = { neden: r.neden || 'HTTP ' + r.durum };   // tanı için; uygulama göstermez
  if (r.sonuc === 'bitti') {
    await aboneKaldir(env, a.id);
    throw new Hata(410, 'Bu telefonun bildirim kaydı sona ermiş; bildirimleri yeniden açın.', ek);
  }
  throw new Hata(502, 'Bildirim gönderilemedi; biraz sonra yeniden deneyin.', ek);
}

export default {
  // Günde bir (wrangler.toml): listeler 72 saattir kontrol edilemediyse telefonlara haber verir.
  async scheduled(olay, env) {
    const d = gecikme((await durumOku(env)).kontrol, olay.scheduledTime);
    if (d) await duyur(env, d, olay.scheduledTime);
  },

  async fetch(req, env, ctx) {
    const cors = corsBasliklari(req, env);
    const yol = new URL(req.url).pathname.replace(/\/+$/, '') || '/';
    if (req.method === 'OPTIONS') {
      return new Response(null, {
        status: 204,
        headers: {
          ...cors,
          'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
          'Access-Control-Allow-Headers': 'Authorization, Content-Type',
          'Access-Control-Max-Age': '86400',
        },
      });
    }
    try {
      if (req.method === 'GET' && yol === '/') return yanit({ ad: 'Glutensiz Kontrol · Bizim listemiz', durum: 'çalışıyor' }, 200, cors);
      const islem = req.method + ' ' + yol;
      if (!['GET /ben', 'GET /veri', 'POST /ekle', 'POST /cikar', 'POST /duzelt', 'POST /kontrol', 'POST /tepki', 'POST /dokunma', 'POST /dokunma-sil',
        'POST /mekan-notu', 'POST /mekan-notu-sil', 'GET /durum', 'POST /durum', 'POST /duyur', 'POST /abone', 'POST /abone-sil', 'POST /bildirim-dene'].includes(islem))
        throw new Hata(404, 'Böyle bir adres yok.');
      if (islem === 'GET /durum') return yanit(await durumOku(env), 200, cors);   // herkese açık: şifre de yavaşlatma da yok
      const ad = await kim(req, env);
      if (!ad) {
        await bekle(700); // tahmin denemelerini yavaşlat
        throw new Hata(401, 'Şifre tanınmadı.');
      }
      if (islem === 'GET /ben') return yanit({ ad }, 200, cors);
      if (islem === 'POST /ekle') return yanit({ urun: await ekle(req, env, ad) }, 201, cors);
      if (islem === 'POST /duzelt') return yanit(await duzelt(req, env, ad), 200, cors);
      if (islem === 'GET /veri') return yanit(await veri(env), 200, cors);
      if (islem === 'POST /kontrol') return yanit(await kontrol(req, env, ad), 201, cors);
      if (islem === 'POST /tepki') return yanit(await tepkiVer(req, env, ad), 200, cors);
      if (islem === 'POST /dokunma') return yanit(await dokunmaEkle(req, env, ad), 201, cors);
      if (islem === 'POST /dokunma-sil') return yanit(await dokunmaSil(req, env, ad), 200, cors);
      if (islem === 'POST /mekan-notu') return yanit(await mekanNotu(req, env, ad), 201, cors);
      if (islem === 'POST /mekan-notu-sil') return yanit(await mekanNotuSil(req, env, ad), 200, cors);
      if (islem === 'POST /durum') return yanit(await durumYaz(req, env), 200, cors);
      if (islem === 'POST /duyur') {
        const is = duyuru(req, env);
        ctx.waitUntil(is.catch(() => {}));   // çağıran beklemeyi bırakırsa da başlayan gönderim ve kaydı tamamlansın
        return yanit(await is, 200, cors);
      }
      if (islem === 'POST /abone') return yanit(await aboneOl(req, env, ad), 200, cors);
      if (islem === 'POST /abone-sil') return yanit(await aboneSil(req, env, ad), 200, cors);
      if (islem === 'POST /bildirim-dene') return yanit(await bildirimDene(req, env, ad), 200, cors);
      return yanit({ urun: await cikar(req, env, ad) }, 200, cors);
    } catch (e) {
      if (e instanceof Hata) return yanit({ hata: e.message, ...(e.ek || {}) }, e.durum, cors);
      console.error(e);
      return yanit({ hata: 'Sunucuda bir sorun oldu; biraz sonra yeniden deneyin.' }, 500, cors);
    }
  },
};
