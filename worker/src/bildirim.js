/**
 * Telefona bildirim (Web Push). Yalnızca WebCrypto; dış paket yok.
 *
 * Telefon, Apple'dan (Android'de Google'dan) aldığı adresi ve kendi açık anahtarını verir. Bildirim o anahtarla
 * şifrelenip (RFC 8291) adrese gönderilir; aradaki servis içeriği okuyamaz. Sunucu kendini VAPID ile tanıtır (RFC 8292).
 * Günlüğe telefonun adresi, anahtarlar ve şifreler yazılmaz: yalnız durum kodu, servisin alan adı ve bildirdiği neden.
 */

const UYGULAMA = 'https://noseri.github.io/glutensiz-kontrol/';
const ILETISIM = UYGULAMA;   // VAPID "sub": bildirim servisinin sorun olursa bakacağı yer ("https:" ya da "mailto:" adresi)
const SERVISLER = ['.push.apple.com', '.push.services.mozilla.com', '.notify.windows.com'];   // ve fcm.googleapis.com
const SAAT = 3600e3, GUN = 24 * SAAT;
const PARALEL = 6;           // Cloudflare en çok 6 isteği birlikte bekletir; 7.'nin 10 saniyesi sırada beklerken dolardı
const AYDA = ["Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da", "Temmuz'da", "Ağustos'ta", "Eylül'de", "Ekim'de", "Kasım'da", "Aralık'ta"];
const P256 = { name: 'ECDH', namedCurve: 'P-256' };
const enc = new TextEncoder();
const bekle = ms => new Promise(r => setTimeout(r, ms));
const iso = ms => new Date(ms).toISOString();

const yaz64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const oku64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));

function birlestir(...parcalar) {
  const p = parcalar.map(x => new Uint8Array(x)), b = new Uint8Array(p.reduce((t, x) => t + x.length, 0));
  let i = 0;
  for (const x of p) { b.set(x, i); i += x.length; }
  return b;
}

// ---- sunucunun anahtarı (VAPID)
// VAPID_ANAHTARI: "<açık>.<özel>" (scripts/vapid.mjs). Yoksa ya da bozuksa null: bildirim kapalıdır, gerisi çalışır.
function vapid(env) {
  const m = /^(B[\w-]{86})\.([\w-]{43})$/.exec(String(env.VAPID_ANAHTARI || '').trim());
  return m && { acik: m[1], ozel: m[2] };
}

/** Uygulamanın bildirime abone olurken kullandığı açık anahtar; sunucuda anahtar yoksa null. */
export function acikAnahtar(env) {
  const v = vapid(env);
  return v && v.acik;
}

// Bildirim servisine (koken) gösterilen, sunucunun imzaladığı 12 saatlik jeton. Apple saatte birden sık yenilenmesini istemiyor:
// aynı sunucu kopyası çalıştıkça 6 saat boyunca aynısı kullanılır (kopya kapanırsa yenisi imzalanır).
const JETONLAR = new Map();   // sunucunun açık anahtarı + servis → {jeton, sure}
async function yetki(env, koken) {
  const v = vapid(env), nokta = oku64(v.acik), kayit = JETONLAR.get(v.acik + koken);
  if (kayit && kayit.sure > Date.now()) return kayit.jeton;
  const anahtar = await crypto.subtle.importKey('jwk',
    { kty: 'EC', crv: 'P-256', x: yaz64(nokta.slice(1, 33)), y: yaz64(nokta.slice(33)), d: v.ozel },
    { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const parca = o => yaz64(enc.encode(JSON.stringify(o)));
  const govde = parca({ typ: 'JWT', alg: 'ES256' }) + '.' + parca({ aud: koken, exp: Math.floor((Date.now() + 12 * SAAT) / 1000), sub: ILETISIM });
  const imza = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, anahtar, enc.encode(govde));
  const jeton = `vapid t=${govde}.${yaz64(imza)}, k=${v.acik}`;
  JETONLAR.set(v.acik + koken, { jeton, sure: Date.now() + 6 * SAAT });
  return jeton;
}

// ---- telefonun aboneliği
/** Yalnız bilinen bildirim servislerine istek gider; sunucu başka bir adrese istek atmak için kullanılamaz. */
export function adresUygun(adres, env) {
  if (!adres || adres.length > 1000) return false;
  const u = new URL(adres);
  if (env.BILDIRIM_TEST_KOKENI && u.origin === env.BILDIRIM_TEST_KOKENI) return true;   // yalnız yerel testte tanımlı
  return u.protocol === 'https:' && !u.port && !u.username && !u.password
    && (u.hostname === 'fcm.googleapis.com' || SERVISLER.some(s => u.hostname.endsWith(s)));
}

/** p256dh: P-256 açık anahtarı (65 bayt, 0x04 ile başlar, eğrinin üzerinde); auth: 16 bayt. */
export async function anahtarUygun(p256dh, auth) {
  try {
    const p = oku64(p256dh);
    if (p.length !== 65 || p[0] !== 4 || oku64(auth).length !== 16) return false;
    await crypto.subtle.importKey('raw', p, P256, false, []);
    return true;
  } catch {
    return false;
  }
}

// ---- şifreleme
async function hkdf(tuz, anahtar, bilgi, bayt) {
  const k = await crypto.subtle.importKey('raw', anahtar, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: tuz, info: bilgi }, k, bayt * 8));
}

/**
 * RFC 8291 (aes128gcm): metni yalnız o telefonun açabileceği biçimde şifreler.
 * tuz ve gecici (tek kullanımlık anahtar çifti) her bildirimde yeniden üretilir; dışarıdan yalnız RFC'nin sınama örneği verir.
 */
export async function sifrele(metin, p256dh, auth, tuz = crypto.getRandomValues(new Uint8Array(16)), gecici = null) {
  gecici = gecici || await crypto.subtle.generateKey(P256, false, ['deriveBits']);
  const telefon = oku64(p256dh), acik = await crypto.subtle.exportKey('raw', gecici.publicKey);
  const ortak = await crypto.subtle.deriveBits({ name: 'ECDH', public: await crypto.subtle.importKey('raw', telefon, P256, false, []) }, gecici.privateKey, 256);
  const esas = await hkdf(oku64(auth), ortak, birlestir(enc.encode('WebPush: info\0'), telefon, acik), 32);
  const anahtar = await hkdf(tuz, esas, enc.encode('Content-Encoding: aes128gcm\0'), 16);
  const iv = await hkdf(tuz, esas, enc.encode('Content-Encoding: nonce\0'), 12);
  const sifreli = await crypto.subtle.encrypt({ name: 'AES-GCM', iv },
    await crypto.subtle.importKey('raw', anahtar, 'AES-GCM', false, ['encrypt']),
    birlestir(enc.encode(metin), [2]));   // 2: tek ve son kayıt
  return birlestir(tuz, [0, 0, 16, 0], [65], acik, sifreli);   // başlık: tuz, kayıt boyu (4096), anahtar boyu, geçici açık anahtar
}

// ---- gönderim
// Bildirimin etiketi (serviste Topic, telefonda tag): aynı duyuru yinelenirse eskisinin yerine geçer, başka duyuruyu ezmez.
// Uzunluğu 19'dur; değiştirirken dikkat: Apple, uzunluğu 4'ün katından 1 fazla olan Topic'i (5, 9, 13, 17…) 400 BadWebPushTopic ile reddediyor.
async function etiket(anahtar) {
  const ozet = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(anahtar)));
  return 'gk-' + Array.from(ozet.slice(0, 8), b => b.toString(16).padStart(2, '0')).join('');
}

// Servisin bildirdiği neden (Apple: {"reason": "BadJwtToken"}); günlüğe yazılacağı için yalnız harf, rakam, "_", "-" ve boşluk kalır.
async function servisNedeni(y) {
  try {
    return String(JSON.parse(await y.text()).reason || '').replace(/[^A-Za-z0-9_ -]/g, '').slice(0, 60);
  } catch {
    return '';
  }
}

/**
 * Tek telefona gönderir; geçici hatada bir kez daha dener. Dönen: {sonuc, durum, neden}. sonuc: 'gitti' ·
 * 'bitti' (servis bu aboneliğin sona erdiğini söyledi) · 'kaldi' (sonra yeniden denenebilir). durum 0: servisten yanıt yok.
 * jetonlar: servis → jeton. Aynı istekte birden çok telefona aynı anda gönderilirken de tek jeton imzalansın diye ortaktır.
 */
export async function gonder(env, abone, { anahtar, baslik, metin }, jetonlar = new Map()) {
  const { origin, hostname } = new URL(abone.adres);
  let durum = 0, neden = 'anahtar bozuk';   // hazırlarken hata olursa istek hiç çıkmaz
  try {
    const tag = await etiket(anahtar);
    if (!jetonlar.has(origin)) jetonlar.set(origin, yetki(env, origin));
    const istek = {
      method: 'POST',
      redirect: 'manual',              // yönlendirme izlenmez: istek izinli servislerin dışına çıkmasın
      headers: {
        Authorization: await jetonlar.get(origin),
        'Content-Encoding': 'aes128gcm',
        'Content-Type': 'application/octet-stream',
        TTL: String(7 * GUN / 1000),   // telefon kapalıysa servis 7 gün saklar
        Urgency: 'high',               // telefon uyurken de bekletilmeden
        Topic: tag,
      },
      // WebKit "Declarative Web Push" biçimi; eski iOS'ta ve Android'de uygulamanın service worker'ı aynı JSON'u okur
      body: await sifrele(JSON.stringify({
        web_push: 8030,
        notification: { title: baslik, lang: 'tr', body: metin, tag, navigate: UYGULAMA + '#degisenler' },
      }), abone.p256dh, abone.auth),
    };
    for (let deneme = 0; deneme < 2; deneme++) {
      if (deneme) await bekle(1000);
      const y = await fetch(abone.adres, { ...istek, signal: AbortSignal.timeout(10e3) }).catch(() => null);
      if (y && y.ok) {
        y.body?.cancel().catch(() => {});
        return { sonuc: 'gitti', durum: y.status, neden: '' };
      }
      durum = y ? y.status : 0;
      neden = y ? await servisNedeni(y) : 'yanit yok';   // ağ hatası ya da zaman aşımı
      if (durum === 400 && /topic/i.test(neden)) { delete istek.headers.Topic; continue; }   // etiketi beğenmezse etiketsiz bir kez daha
      if (y && durum !== 429 && durum < 500) break;
    }
  } catch { /* neden: anahtar bozuk */ }
  console.warn(JSON.stringify({ olay: 'bildirim gitmedi', durum, alan: hostname, neden }));
  return { sonuc: durum === 404 || durum === 410 ? 'bitti' : 'kaldi', durum, neden };
}

export async function aboneKaldir(env, id) {
  await env.DB.prepare('DELETE FROM aboneler WHERE id = ?').bind(id).run();
}

/**
 * Bir duyuruyu, duyurudan önce kaydolmuş bütün telefonlara bir kez gönderir. Aynı anahtarla yeniden çağrılınca yalnız
 * alamamış telefonlara yeniden dener (metin ilk çağrıdakidir); 7 günden eski duyuru artık denenmez.
 * Göndermeden önce telefon "gönderiliyor" diye ayrılır: aynı anda gelen ikinci çağrı onu atlar, çift bildirim gitmez.
 * Dönen: yeni (bu anahtar ilk kez mi geldi), gonderildi ve silinen (bu çağrıda), kalan (alması gereken ama henüz almamış telefon).
 */
export async function duyur(env, { anahtar, baslik, metin }, simdi = Date.now()) {
  const [ekleme, kayit] = await env.DB.batch([
    env.DB.prepare('INSERT INTO duyurular (anahtar, baslik, metin, zaman) VALUES (?, ?, ?, ?) ON CONFLICT (anahtar) DO NOTHING RETURNING anahtar')
      .bind(anahtar, baslik, metin, iso(simdi)),
    env.DB.prepare('SELECT anahtar, baslik, metin, zaman FROM duyurular WHERE anahtar = ?').bind(anahtar),
  ]);
  const d = kayit.results[0];
  const sonuc = { yeni: ekleme.results.length > 0, gonderildi: 0, kalan: 0, silinen: 0 };
  if (Date.parse(d.zaman) < simdi - 7 * GUN) return sonuc;

  if (vapid(env)) {
    const [ayrilan, aboneler] = await env.DB.batch([
      // yarıda kesilmiş bir çağrının ayırdığı telefon (10 dakikadan eski) yeniden denenir
      env.DB.prepare(
        `INSERT INTO gonderimler (duyuru, abone, zaman) SELECT ?, id, ? FROM aboneler WHERE eklendi <= ?
         ON CONFLICT (duyuru, abone) DO UPDATE SET zaman = excluded.zaman WHERE gonderimler.gitti = 0 AND gonderimler.zaman < ?
         RETURNING abone`
      ).bind(anahtar, iso(simdi), d.zaman, iso(simdi - 600e3)),
      env.DB.prepare('SELECT id, adres, p256dh, auth FROM aboneler'),
    ]);
    const benim = new Set(ayrilan.results.map(r => r.abone)), sira = aboneler.results.filter(a => benim.has(a.id));
    const jetonlar = new Map();
    const teslim = async a => {
      const { sonuc: s } = await gonder(env, a, d, jetonlar);
      if (s === 'gitti') {
        sonuc.gonderildi++;
        await env.DB.prepare('UPDATE gonderimler SET gitti = 1 WHERE duyuru = ? AND abone = ?').bind(anahtar, a.id).run();
      } else if (s === 'bitti') {
        sonuc.silinen++;
        await aboneKaldir(env, a.id);
      } else {   // geri al: sonraki çağrı yeniden denesin
        await env.DB.prepare('DELETE FROM gonderimler WHERE duyuru = ? AND abone = ?').bind(anahtar, a.id).run();
      }
    };
    await Promise.all(Array.from({ length: PARALEL }, async () => {
      for (let a; (a = sira.shift());) await teslim(a).catch(e => console.error(e));   // birinin hatası ötekileri durdurmaz
    }));
  } else console.warn(JSON.stringify({ olay: 'bildirim anahtarı yok ya da bozuk' }));

  sonuc.kalan = await env.DB.prepare(
    'SELECT COUNT(*) AS n FROM aboneler WHERE eklendi <= ? AND id NOT IN (SELECT abone FROM gonderimler WHERE duyuru = ? AND gitti = 1)'
  ).bind(d.zaman, anahtar).first('n');
  return sonuc;
}

// ---- gecikme (günlük cron)
/** Son başarılı kontrol 72 saatten eskiyse telefonlara gidecek duyuru; değilse ya da hiç kontrol kaydı yoksa null. */
export function gecikme(kontrol, simdi) {
  if (!kontrol || simdi - Date.parse(kontrol) <= 72 * SAAT) return null;
  const gun = kontrol.slice(0, 10), [, ay, g] = gun.split('-').map(Number);
  return {
    anahtar: 'gecikme|' + gun,   // kontrol yapılamadıkça aynı anahtar: bir kez gider
    baslik: 'Listeler kontrol edilemiyor',
    metin: `Son kontrol ${g} ${AYDA[ay - 1]} yapılabildi. Uygulamadaki liste o günkü hâlidir; paketi okuyarak alın.`,
  };
}
