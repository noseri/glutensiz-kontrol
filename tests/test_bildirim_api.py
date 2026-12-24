#!/usr/bin/env python3
"""Telefona bildirim ve son kontrol kaydı (worker/src/bildirim.js): boş veritabanıyla başlar.

Apple'ın/Google'ın bildirim servisi yerine küçük bir sahte servis çalışır: her isteğin VAPID imzasını doğrular, içeriği
telefonun özel anahtarıyla açar (sunucunun kodundan bağımsız, cryptography paketiyle) ve istenen yanıtı verir.
Ortam (calistir.sh verir): GK_BILDIRIM sahte servisin adresi (sunucudaki BILDIRIM_TEST_KOKENI ile aynı), GK_VAPID sunucuya
verilen anahtar, GK_GUNLUK sunucunun günlüğü, GK_D1 yerel veritabanının klasörü.
"""
import base64, glob, hashlib, http.server, json, os, re, sqlite3, stat, subprocess, sys, tempfile, textwrap, threading, time, urllib.parse
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from ortak import api, check, bitir, A, H, KOK

SERVIS = os.environ.get('GK_BILDIRIM', 'http://127.0.0.1:8798')
VAPID = os.environ.get('GK_VAPID', '')
SAYFA = 'https://noseri.github.io/glutensiz-kontrol/'
EGRI = ec.SECP256R1()
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('=')
coz = lambda s: base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
nokta = lambda ozel: ozel.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
etiket = lambda anahtar: 'gk-' + hashlib.sha256(anahtar.encode()).hexdigest()[:16]   # duyuruya özgü: başka duyuruyu ezmez

# ------------------------------------------------------- telefonlar ve sahte bildirim servisi ----
TEL = {}


class Telefon:
    """Bildirimi açmış bir telefon. yanitlar: servisin sırayla vereceği yanıtlar (sonuncusu tekrarlanır):
    durum kodu, 'kapat' (yanıtsız kapanan bağlantı) ya da (saniye, durum) (geç yanıt). neden: hata yanıtının Apple'daki gibi nedeni."""
    def __init__(self, *yanitlar, neden=''):
        self.yanitlar, self.gelen, self.kisi, self.neden = list(yanitlar) or [201], [], A, neden
        self.yol = '/p/' + b64(os.urandom(24)); self.adres = SERVIS + self.yol; TEL[self.yol] = self
        self.anahtarla()

    def anahtarla(self):
        self.ozel, self.auth = ec.generate_private_key(EGRI), os.urandom(16); self.acik = nokta(self.ozel)

    def abonelik(self): return {'adres': self.adres, 'p256dh': b64(self.acik), 'auth': b64(self.auth)}

    def al(self):
        """Son bakıştan beri gelen istekler."""
        g, self.gelen = self.gelen, []; return g


def ac(t, h, govde):
    """Gelen isteği denetler (RFC 8292 imza, RFC 8291 içerik) ve bildirimi açar; uymayan bir şey varsa hata verir."""
    bas, gvd, imza, k = re.fullmatch(r'vapid t=([\w-]+)\.([\w-]+)\.([\w-]+), k=([\w-]+)', h['Authorization']).groups()
    r, s = coz(imza)[:32], coz(imza)[32:]
    ec.EllipticCurvePublicKey.from_encoded_point(EGRI, coz(k)).verify(encode_dss_signature(int.from_bytes(r, 'big'), int.from_bytes(s, 'big')), (bas + '.' + gvd).encode(), ec.ECDSA(hashes.SHA256()))
    j = json.loads(coz(gvd))
    assert json.loads(coz(bas)) == {'typ': 'JWT', 'alg': 'ES256'} and len(coz(imza)) == 64, bas
    assert set(j) == {'aud', 'exp', 'sub'} and j['aud'] == SERVIS and j['sub'] == SAYFA and 0 < j['exp'] - time.time() <= 12 * 3600, j
    assert not VAPID or k == VAPID.split('.')[0], 'başka anahtar'
    assert (h['TTL'], h['Urgency'], h['Content-Encoding']) == ('604800', 'high', 'aes128gcm'), dict(h)
    etiketsiz = h['Topic'] is None and t.neden == 'BadWebPushTopic' and bool(t.gelen)   # yalnız servis etiketi geri çevirdikten sonra
    assert etiketsiz or (re.fullmatch(r'[\w-]{1,32}', h['Topic']) and len(h['Topic']) % 4 != 1), 'Apple bu Topic değerini reddeder: ' + str(h['Topic'])
    tuz, boy, n = govde[:16], int.from_bytes(govde[16:20], 'big'), govde[20]
    gecici, sifreli = govde[21:21 + n], govde[21 + n:]
    assert n == 65 and boy == 4096 and len(govde) <= 4096, (n, boy, len(govde))
    turet = lambda tuz, ana, bilgi, uz: HKDF(hashes.SHA256(), uz, tuz, bilgi).derive(ana)
    ikm = turet(t.auth, t.ozel.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(EGRI, gecici)), b'WebPush: info\0' + t.acik + gecici, 32)
    duz = AESGCM(turet(tuz, ikm, b'Content-Encoding: aes128gcm\0', 16)).decrypt(turet(tuz, ikm, b'Content-Encoding: nonce\0', 12), sifreli, None)
    assert duz[-1:] == b'\x02', duz[-1:]
    veri = json.loads(duz[:-1]); assert etiketsiz or veri['notification']['tag'] == h['Topic'], (veri, h['Topic'])
    return {'topic': h['Topic'], 'jeton': bas + '.' + gvd + '.' + imza, 'tuz': tuz, 'gecici': gecici, 'veri': veri}


class Servis(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        govde, t = self.rfile.read(int(self.headers['Content-Length'])), TEL[self.path]
        y = t.yanitlar.pop(0) if len(t.yanitlar) > 1 else t.yanitlar[0]
        try: g = ac(t, self.headers, govde)
        except Exception as e: g = {'hata': repr(e)}
        t.gelen.append(g)
        if isinstance(y, tuple): time.sleep(y[0]); y = y[1]
        if y == 'kapat': return
        g = json.dumps({'reason': t.neden}).encode() if t.neden else b''
        try:
            self.send_response(y); self.send_header('Location', YON.adres); self.send_header('Content-Length', str(len(g))); self.end_headers(); self.wfile.write(g)
        except OSError: pass   # sunucu beklemeyi bırakmış


YON = Telefon()   # yönlendirme (3xx) buraya gösterir; hiç istek almamalı
srv = http.server.ThreadingHTTPServer((urllib.parse.urlsplit(SERVIS).hostname, urllib.parse.urlsplit(SERVIS).port), Servis)
threading.Thread(target=srv.serve_forever, daemon=True).start()


# --------------------------------------------------------------------------- kısa yollar ----
def kaydet(t, kisi=A, **ek):
    t.kisi = kisi; s, j, _, _ = api('POST', '/abone', dict(t.abonelik(), **ek), kisi); return s, j

def birak(*ts): return [api('POST', '/abone-sil', {'adres': t.adres}, t.kisi)[1] for t in ts]
def duyur(anahtar, metin='Çıkarılan (1): Örnek', baslik='Ankara listesi değişti'): return api('POST', '/duyur', {'anahtar': anahtar, 'baslik': baslik, 'metin': metin}, A)[1]
def dene(t, kisi=None): return api('POST', '/bildirim-dene', {'adres': t.adres}, kisi or t.kisi)[:2]
def ozet(yeni, gonderildi, kalan=0, silinen=0): return {'yeni': yeni, 'gonderildi': gonderildi, 'kalan': kalan, 'silinen': silinen}
def adet(*ts): return [len(t.al()) for t in ts]
def cron(saat=0): return api('GET', '/cdn-cgi/local/scheduled?cron=17+12+*+*+*&format=json&time=%d' % ((time.time() + saat * 3600) * 1000))[1]   # şu andan <saat> sonra çalışmış gibi
def icerik(anahtar, baslik, metin): return {'web_push': 8030, 'notification': {'title': baslik, 'lang': 'tr', 'body': metin, 'tag': etiket(anahtar), 'navigate': SAYFA + '#degisenler'}}


# ------------------------------------------- şifreleme ve gecikme metni (sunucusuz, Node ile) ----
RFC = {'metin': 'When I grow up, I want to be a watermelon', 'tuz': 'DGv6ra1nlYgDCS1FRnbzlw', 'auth': 'BTBZMqHH6r4Tts7J_aSIgg',   # RFC 8291, Ek A
       'telefon': 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4',
       'gecici': 'BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8', 'geciciOzel': 'yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw'}
GOVDE = ('DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A'
         '_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN')
JS = """
const { sifrele, gecikme, acikAnahtar } = await import(process.argv[1]), v = JSON.parse(process.argv[2]), b = s => Buffer.from(s, 'base64url');
const P = { name: 'ECDH', namedCurve: 'P-256' }, n = b(v.gecici), jwk = { kty: 'EC', crv: 'P-256', x: n.subarray(1, 33).toString('base64url'), y: n.subarray(33).toString('base64url') };
const cift = { publicKey: await crypto.subtle.importKey('jwk', jwk, P, true, []), privateKey: await crypto.subtle.importKey('jwk', { ...jwk, d: v.geciciOzel }, P, false, ['deriveBits']) };
const k = '2026-12-19T10:33+03:00', t = Date.parse(k), saat = 3600e3;
console.log(JSON.stringify({
  govde: Buffer.from(await sifrele(v.metin, v.telefon, v.auth, b(v.tuz), cift)).toString('base64url'),
  gecikme: gecikme(k, t + 73 * saat), sinir: [gecikme(k, t + 72 * saat), gecikme(k, t + 72 * saat + 60e3) !== null, gecikme(null, t), gecikme(undefined, t)],
  aylar: Array.from({ length: 12 }, (_, i) => gecikme(`2026-${String(i + 1).padStart(2, '0')}-05T23:50+03:00`, t + 9000 * saat).metin.split(' yapılabildi')[0]),
  acik: [acikAnahtar({}), acikAnahtar({ VAPID_ANAHTARI: '' }), acikAnahtar({ VAPID_ANAHTARI: 'bozuk.anahtar' }), acikAnahtar({ VAPID_ANAHTARI: v.vapid }) === v.vapid.split('.')[0]],
}));
"""
uret = [subprocess.run(['node', os.path.join(KOK, 'scripts', 'vapid.mjs')], capture_output=True, text=True) for _ in range(2)]
yeni = uret[0].stdout
check('anahtar üretici: yalnız "<açık>.<özel>" yazar, her seferinde başka', all(re.fullmatch(r'B[\w-]{86}\.[\w-]{43}', u.stdout) and not u.stderr for u in uret) and yeni != uret[1].stdout, [len(u.stdout) for u in uret])
check('açık anahtar özel anahtarın eşi', nokta(ec.derive_private_key(int.from_bytes(coz(yeni.split('.')[1]), 'big'), EGRI)) == coz(yeni.split('.')[0]))
p = subprocess.run(['node', '--input-type=module', '-e', JS, os.path.join(KOK, 'worker', 'src', 'bildirim.js'), json.dumps(dict(RFC, vapid=yeni))], capture_output=True, text=True)
n = json.loads(p.stdout) if p.returncode == 0 else {}
check('şifreleme RFC 8291 Ek A örneğiyle birebir aynı', n.get('govde') == GOVDE, p.stderr or n.get('govde'))
check('gecikme duyurusu: başlık, metin ve anahtar', n.get('gecikme') == {'anahtar': 'gecikme|2026-12-19', 'baslik': 'Listeler kontrol edilemiyor',
      'metin': "Son kontrol 19 Aralık'ta yapılabildi. Uygulamadaki liste o günkü hâlidir; paketi okuyarak alın."}, n.get('gecikme'))
check('72 saat dolmadan ya da hiç kontrol yokken duyuru yok', n.get('sinir') == [None, True, None, None], n.get('sinir'))
check('ay eki doğru (12 ay)', n.get('aylar') == ['Son kontrol 5 ' + a for a in ("Ocak'ta", "Şubat'ta", "Mart'ta", "Nisan'da", "Mayıs'ta", "Haziran'da", "Temmuz'da", "Ağustos'ta", "Eylül'de", "Ekim'de", "Kasım'da", "Aralık'ta")], n.get('aylar'))
check('sunucuda anahtar yoksa ya da bozuksa açık anahtar null', n.get('acik') == [None, None, None, True], n.get('acik'))

# ------------------------------------------------------------------------ son kontrol ----
a, h_ = Telefon(), Telefon()
s, j, _, _ = api('GET', '/durum'); dt = min(api('GET', '/durum')[3] for _ in range(3))
check('/durum şifresiz okunur; kayıt yokken ikisi de null, yavaşlatma yok', s == 200 and j == {'kontrol': None, 'liste': None} and dt < 0.6, (s, j, dt))
kaydet(a); r = cron(24 * 365); check('hiç kontrol kaydı yokken cron sessiz', r['outcome'] == 'ok' and adet(a) == [0], r); birak(a)
s, j, _, dt = api('POST', '/durum', {'liste': '2026-12-22T11:53+03:00'}); check('/durum şifresiz yazılamaz → 401', s == 401 and dt >= 0.6, (s, j))
for x in (None, '', 'dün', 20261222, '2026-13-40T10:00+03:00', '22.12.2026', '2026-12-22T11:53+03:00<b>'):
    s, j, _, _ = api('POST', '/durum', {'liste': x}, A); check(f'/durum: liste {x!r} → 400', s == 400 and 'hata' in j, (s, j))
check('hatalı istekler bir şey yazmaz', api('GET', '/durum')[1] == {'kontrol': None, 'liste': None})
s, j, _, _ = api('POST', '/durum', {'liste': '2026-12-21T09:00+03:00', 'kontrol': '2020-01-01T00:00+03:00'}, A)
s, j, _, _ = api('POST', '/durum', {'liste': '2026-12-22T11:53+03:00'}, A)
check('/durum yazılır: liste aynen, saat sunucudan ve Türkiye saatiyle', s == 200 and set(j) == {'kontrol', 'liste'} and j['liste'] == '2026-12-22T11:53+03:00' and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d\+03:00', j['kontrol'])
      and abs((datetime.now(timezone.utc) - datetime.fromisoformat(j['kontrol'])).total_seconds()) < 120, (s, j))
s, k, b, _ = api('GET', '/durum', origin='http://localhost:8765'); check('şifresiz okuyan aynısını, yalnız iki alan görür (CORS, önbelleksiz)', k == j and b.get('Access-Control-Allow-Origin') == 'http://localhost:8765' and b.get('Cache-Control') == 'no-store', (k, b))

# -------------------------------------------------------------------------- abonelik ----
s, j, _, _ = api('GET', '/veri', key=H); anahtar = (j.get('bildirim') or {}).get('anahtar', '')
check('/veri: bildirim yalnız açık anahtarı verir', list(j['bildirim']) == ['anahtar'] and len(coz(anahtar)) == 65 and (not VAPID or anahtar == VAPID.split('.')[0]), j.get('bildirim'))
for yol in ('/duyur', '/abone', '/abone-sil', '/bildirim-dene'):
    s, j, _, _ = api('POST', yol, a.abonelik()); check(f'şifresiz {yol} → 401', s == 401, (s, j))
for ad, adres in [('http', 'http://web.push.apple.com/x'), ('başka site', 'https://kotu.example/x'), ('sonuna eklenmiş', 'https://web.push.apple.com.kotu.example/x'), ('öne eklenmiş', 'https://kotupush.apple.com/x'),
                  ('kök alan', 'https://push.apple.com/x'), ('fcm alt alanı', 'https://x.fcm.googleapis.com/x'), ('kapı', 'https://web.push.apple.com:8443/x'), ('kullanıcı adı', 'https://web.push.apple.com@kotu.example/x'),
                  ('kullanıcılı', 'https://a:b@web.push.apple.com/x'), ('iç ağ', 'https://127.0.0.1/x'), ('metadata', 'http://169.254.169.254/latest'), ('başka yerel kapı', 'http://127.0.0.1:8797/veri'),
                  ('dosya', 'file:///etc/passwd'), ('boş', ''), ('yok', None), ('adres değil', 'merhaba'), ('uzun', 'https://web.push.apple.com/' + 'x' * 980)]:
    s, j, _, _ = api('POST', '/abone', dict(a.abonelik(), adres=adres), A); check(f'/abone: {ad} adres → 400', s == 400 and 'adresi' in j['hata'], (s, j))
    if s == 200: api('POST', '/abone-sil', {'adres': adres}, A)   # yanlışlıkla kabul edildiyse sonraki duyuru oraya gitmesin
for ad, ek in [('kısa p256dh', {'p256dh': b64(a.acik[:64])}), ('sıkıştırılmış nokta', {'p256dh': b64(b'\x02' + a.acik[1:33])}), ('0x04 ile başlamayan', {'p256dh': b64(b'\x05' + a.acik[1:])}),
               ('eğri dışı nokta', {'p256dh': b64(b'\x04' + b'\x07' * 64)}), ('okunamayan p256dh', {'p256dh': '!!!'}), ('p256dh yok', {'p256dh': None}), ('kısa auth', {'auth': b64(a.auth[:15])}), ('uzun auth', {'auth': b64(a.auth + b'x')}), ('auth yok', {'auth': None})]:
    s, j = kaydet(a, **ek); check(f'/abone: {ad} → 400', s == 400 and 'anahtarı' in j['hata'], (s, j))
s, j = kaydet(a, cihaz='x' * 41); check('/abone: uzun cihaz adı → 400', s == 400, (s, j))
for adres in ('https://web.push.apple.com/QDeneme', 'https://fcm.googleapis.com/fcm/send/deneme', 'https://updates.push.services.mozilla.com/wpush/v2/deneme', 'https://wns2-par02p.notify.windows.com/w/?token=deneme'):
    s, j, _, _ = api('POST', '/abone', dict(a.abonelik(), adres=adres), A); r = api('POST', '/abone-sil', {'adres': adres}, A)[1]   # hemen silinir: gerçek servise istek gitmesin
    check('/abone: tanınan servis → ' + adres.split('/')[2], s == 200 and j == {'tamam': True} and r == {'silindi': True}, (s, j, r))

# --------------------------------------------------------------------- duyuru: bir kez ----
for ad, g in [('anahtar yok', {'anahtar': ''}), ('anahtar biçimi', {'anahtar': 'Liste 1'}), ('anahtar uzun', {'anahtar': 'x' * 81}), ('başlık yok', {'baslik': ' '}), ('başlık uzun', {'baslik': 'x' * 81}), ('metin yok', {'metin': '\n \n'}), ('metin uzun', {'metin': 'x' * 601})]:
    s, j, _, _ = api('POST', '/duyur', dict({'anahtar': 'liste|x', 'baslik': 'B', 'metin': 'M'}, **g), A); check(f'/duyur: {ad} → 400', s == 400 and 'hata' in j, (s, j))
check('abone yokken duyuru hata vermez', duyur('liste|bos') == ozet(True, 0) and duyur('liste|bos') == ozet(False, 0))
r = kaydet(a, A, cihaz='iPhone'), kaydet(h_, H); check('iki telefon bildirimi açar', r == ((200, {'tamam': True}),) * 2, r)
metin = "Çıkarılan (2): Y (ANK), X “light” (ÇHD)\nDeğişen (1): Sütaş → Sütaş (krem peynir hariç)"
r = duyur('liste|2026-12-22|0123456789ab', ' ' + metin.replace('\n', ' \r\n\n') + ' ', 'Ankara ve Çölyak Hastaları listeleri değişti')
check('duyuru iki telefona da gider', r == ozet(True, 2), r)
ga, gh = a.al(), h_.al(); g = ga + gh
check('imza, başlıklar ve şifre doğru; içerik sözleşmedeki biçimde (satır sonu korunur)', len(ga) == len(gh) == 1 and all(x.get('veri') == icerik('liste|2026-12-22|0123456789ab', 'Ankara ve Çölyak Hastaları listeleri değişti', metin) for x in g), g)
check('her telefona ayrı tuz ve geçici anahtar; aynı servise tek jeton', g[0].get('tuz') != g[1].get('tuz') and g[0].get('gecici') != g[1].get('gecici') and g[0].get('jeton') == g[1].get('jeton'))
gec = Telefon(); kaydet(gec)
r = duyur('liste|2026-12-22|0123456789ab', 'başka metin'); check('aynı duyuru ikinci kez gitmez; sonradan kaydolan telefona da gitmez', r == ozet(False, 0) and adet(a, h_, gec) == [0, 0, 0], r)
r = duyur('liste|2026-12-23|0123456789ab', 'x' * 600); check('yeni duyuru üç telefona gider (en uzun metin sığar)', r == ozet(True, 3) and [x[0].get('veri', x[0])['notification']['body'] for x in (a.al(), h_.al(), gec.al())] == ['x' * 600] * 3, r)
birak(gec)

# ----------------------------------------------------------- başarısız gönderim ve yeniden deneme ----
kotu = {'500': Telefon(500, 500, 201), '403': Telefon(403, 201), '307': Telefon(307, 201), 'kapalı': Telefon('kapat', 'kapat', 201)}   # sonraki çağrıda düzelir
biter = {'410': Telefon(410), '404': Telefon(404)}
toparlar = {'429': Telefon(429, 201), 'kopan bağlantı': Telefon('kapat', 201), '10 sn yanıt vermeyen': Telefon((11.5, 201), 201)}   # aynı çağrıdaki ikinci denemede gider
for i, t in enumerate([*kotu.values(), *biter.values(), *toparlar.values()]): kaydet(t, (A, H)[i % 2])
t0 = time.time(); r = duyur('liste|hatalar', 'ilk metin'); dt = time.time() - t0
check('gidenler, kalanlar ve silinenler doğru sayılır', r == ozet(True, 5, 4, 2), r)
check('10 saniyede yanıt gelmezse bırakılır; ötekiler onu beklemeden gider', 10.5 < dt < 20, dt)
check('geçici hatada bir kez daha denenir: 500 ve bağlantı hatası iki, 403 ve yönlendirme bir istek', adet(*kotu.values()) == [2, 1, 1, 2] and adet(*toparlar.values()) == [2, 2, 2] and adet(*biter.values()) == [1, 1])
check('yönlendirme izlenmez (istek izin listesinin dışına çıkmaz)', not YON.gelen, YON.gelen); adet(a, h_)
r = duyur('liste|hatalar', 'ikinci metin'); g = [t.al() for t in kotu.values()]
check('sonraki çağrıda yalnız alamayanlara gider; metin ve etiket ilk duyurudaki', r == ozet(False, 4) and all(len(x) == 1 and x[0].get('veri') == icerik('liste|hatalar', 'Ankara listesi değişti', 'ilk metin') for x in g) and adet(a, h_, *toparlar.values()) == [0] * 5, (r, g))
r = duyur('liste|sonra'); check('"bitti" diyen (404/410) telefonun kaydı silinmiştir', r == ozet(True, 9) and adet(*biter.values()) == [0, 0], r)
birak(*kotu.values(), *toparlar.values()); adet(a, h_)

y = Telefon(500, 500, 201); kaydet(y); r = duyur('liste|yenilenen'); y.al(); y.anahtarla(); s, j = kaydet(y)
r2 = duyur('liste|yenilenen'); g = y.al()
check('aboneliği yenilenen telefon (yeni anahtar) ilk kayıt zamanını korur: bekleyen duyuruyu alır', r == ozet(True, 2, 1) and s == 200 and r2 == ozet(False, 1) and len(g) == 1 and 'veri' in g[0], (r, r2, g))
adet(a, h_)

# --------------------------------------------------------------------- aynı anda iki çağrı ----
for t in (a, h_, y): t.yanitlar = [(1.5, 201), 201]
cikti = []; ip = [threading.Thread(target=lambda: cikti.append(duyur('liste|esanli'))) for _ in range(3)]
for x in ip: x.start()
for x in ip: x.join()
check('aynı anda gelen üç çağrıda her telefona tek bildirim gider', adet(a, h_, y) == [1, 1, 1] and sum(c['gonderildi'] for c in cikti) == 3 and sum(c['yeni'] for c in cikti) == 1, cikti)
check('sonrasında kalan yok', duyur('liste|esanli') == ozet(False, 0) and adet(a, h_, y) == [0, 0, 0])

if os.environ.get('GK_D1'):   # yarıda kesilen çağrı: "gönderiliyor" kaydı kalmış, ama telefon almamış
    db = sqlite3.connect(next(f for f in glob.glob(os.environ['GK_D1'] + '/v3/d1/**/*.sqlite', recursive=True) if 'metadata' not in f), timeout=10)
    y.yanitlar = [500, 500, 201]; r = duyur('liste|kesik'); adet(a, h_, y); simdi = lambda dk: (datetime.now(timezone.utc) - timedelta(minutes=dk)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    with db: db.execute("INSERT INTO gonderimler (duyuru, abone, gitti, zaman) SELECT 'liste|kesik', id, 0, ? FROM aboneler WHERE adres = ?", (simdi(8), y.adres))
    r1 = duyur('liste|kesik'); g1 = adet(y)
    with db: db.execute("UPDATE gonderimler SET zaman = ? WHERE duyuru = 'liste|kesik' AND gitti = 0", (simdi(11),))
    r2 = duyur('liste|kesik'); g2 = adet(y)
    check('yarıda kesilen gönderim 10 dakika sonra yeniden denenir', r == ozet(True, 2, 1) and (r1, g1) == (ozet(False, 0, 1), [0]) and (r2, g2) == (ozet(False, 1), [1]), (r, r1, g1, r2, g2))
    check('silinen telefonun gönderim kayıtları da silinir', db.execute('SELECT COUNT(*) FROM gonderimler WHERE abone NOT IN (SELECT id FROM aboneler)').fetchone() == (0,))
    check('kayıttaki kişi şifreden, cihaz adı telefondan gelir', db.execute('SELECT kisi, cihaz FROM aboneler WHERE adres = ?', (a.adres,)).fetchone() == ('mayildiz', 'iPhone'))
    db.close()

# ---------------------------------------------------------------------- deneme ve silme ----
s, j = dene(a); g = a.al()
check('deneme bildirimi gider', s == 200 and j == {'gonderildi': True} and len(g) == 1 and g[0].get('veri', {}).get('notification', {}).get('title') == 'Deneme bildirimi' and set(g[0]['veri']) == {'web_push', 'notification'}, (s, j, g))
s, j = dene(a, H); check('başkasının telefonuna deneme → 404', s == 404 and adet(a) == [0], (s, j))
s, j = dene(Telefon(), A); check('kayıtsız telefona deneme → 404', s == 404, (s, j))
dene(a); dene(a); g = a.al(); check('art arda denemeler ayrı görünür (etiketleri başka)', len({x['veri']['notification']['tag'] for x in g}) == 2, g)
x = Telefon(410, neden='Unregistered'); kaydet(x); s, j = dene(x); s2, j2 = dene(x); check('servis "bitti" derse → 410 ve kayıt silinir', (s, s2) == (410, 404) and 'yeniden açın' in j['hata'] and j['neden'] == 'Unregistered', (s, j, s2, j2))
x = Telefon(500); kaydet(x); s, j = dene(x); check('servis hatası → 502 (bir kez daha denenir), kayıt durur', s == 502 and j['neden'] == 'HTTP 500' and adet(x) == [2] and birak(x) == [{'silindi': True}], (s, j))
x = Telefon('kapat'); kaydet(x); s, j = dene(x); check('servis yanıt vermezse → 502', s == 502 and j['neden'] == 'yanit yok' and adet(x) == [2], (s, j)); birak(x)
x = Telefon(400, 201, neden='BadWebPushTopic'); kaydet(x); s, j = dene(x); g = x.al()
check('servis etiketi (Topic) geri çevirirse etiketsiz yeniden gönderilir', s == 200 and len(g) == 2 and g[0].get('topic') and 'hata' not in g[1] and g[1]['topic'] is None and g[1]['veri']['notification']['tag'], (s, j, g)); birak(x)
x = Telefon(400, 400, neden='BadWebPushTopic'); kaydet(x); s, j = dene(x); check('yine olmazsa durur (sonsuz denemez)', s == 502 and adet(x) == [2], (s, j)); birak(x)
x = Telefon(403, neden='BadJwtToken'); kaydet(x); s, j = dene(x); check('servis reddederse → 502, nedeni yanıtta', s == 502 and set(j) == {'hata', 'neden'} and j['neden'] == 'BadJwtToken' and adet(x) == [1], (s, j))
x.neden = 'Kötü <b>neden</b> "x"\n https://web.push.apple.com/gizli ' + 'y' * 80; s, j = dene(x); check('nedenin yalnız harf, rakam, _, - ve boşluğu alınır, en çok 60', j['neden'] == re.sub(r'[^A-Za-z0-9_ -]', '', x.neden)[:60], j); birak(x)
s, j, _, _ = api('POST', '/abone-sil', {'adres': a.adres}, H); check('başkasının aboneliği silinemez', s == 200 and j == {'silindi': False} and dene(a)[0] == 200, (s, j)); adet(a)
check('kendi aboneliği silinir, ikinci kez false', birak(a, a) == [{'silindi': True}, {'silindi': False}] and dene(a)[0] == 404)
check('boş adresle silme → false', api('POST', '/abone-sil', {}, A)[:2] == (200, {'silindi': False}))
r = duyur('liste|silindi'); check('bildirimi kapatan telefona gitmez', r == ozet(True, 2) and adet(a, h_, y) == [0, 1, 1], r)
kaydet(a, A); kaydet(a, H); r = api('POST', '/abone-sil', {'adres': a.adres}, A)[1]; check('telefonda hesap değişince abonelik yeni kişinindir', r == {'silindi': False} and birak(a) == [{'silindi': True}], r)

cok = [Telefon() for _ in range(10)]; birak(y)
for t in cok: kaydet(t)
kaydet(cok[0]); fazla = Telefon(); kaydet(fazla)   # ilk telefon yenilendi: en uzun süredir yenilenmeyen ikincisidir
r = duyur('liste|on'); check('kişi başına en çok 10 telefon: en eskisi silinir, öteki kişi etkilenmez', r == ozet(True, 11) and adet(*cok, fazla, h_) == [1, 0] + [1] * 10, r)
birak(*cok, fazla)

# ----------------------------------------------------------------- gecikme (günlük cron) ----
api('POST', '/durum', {'liste': '2026-12-22T11:53+03:00'}, A); gun = api('GET', '/durum')[1]['kontrol'][:10]
a, x = Telefon(), Telefon(500); h_.yanitlar = [500, 500, 201]; kaydet(a); kaydet(x)   # h_ ertesi gün düzelir, x hiç düzelmez
r = cron(71); check('son kontrol 71 saat önceyse cron sessiz', r['outcome'] == 'ok' and adet(a, h_, x) == [0, 0, 0], r)
r = cron(73); g = a.al()
b = (g[0].get('veri') or {}).get('notification', {}) if g else {}
check('73 saat olunca duyurur', r['outcome'] == 'ok' and len(g) == 1 and b.get('title') == 'Listeler kontrol edilemiyor' and b['body'].startswith('Son kontrol ' + str(int(gun[8:])) + ' ')
      and b['tag'] == etiket('gecikme|' + gun) and adet(h_, x) == [2, 2], g)
r = cron(97); g = adet(a, h_, x); check('ertesi gün yinelenmez; yalnız alamayanlara yeniden denenir', r['outcome'] == 'ok' and g == [0, 1, 2], g)
r = cron(73 + 7 * 24 + 1); g = adet(a, h_, x); check('7 günden eski duyuru artık denenmez', r['outcome'] == 'ok' and g == [0, 0, 0], g)

# -------------------------------------------------------------------------- gizlilik ----
s, j, _, _ = api('GET', '/veri', key=A); hepsi = json.dumps(j)
check('/veri hiçbir telefonun adresini ve anahtarını vermez', not any(x in hepsi for t in TEL.values() for x in (t.yol, b64(t.acik), b64(t.auth))) and list(j['bildirim']) == ['anahtar'])
if os.environ.get('GK_GUNLUK'):
    time.sleep(1); gunluk = open(os.environ['GK_GUNLUK'], encoding='utf-8', errors='replace').read()
    check('günlükte durum kodu, alan adı ve neden var', all('"durum":%s,"alan":"127.0.0.1","neden":"%s"' % x in gunluk for x in ((403, 'BadJwtToken'), (410, 'Unregistered'), (500, ''), (0, 'yanit yok'))), gunluk[-600:])
    sirlar = [x for t in TEL.values() for x in (t.yol[3:], b64(t.acik), b64(t.auth))] + [A, H, 'vapid t=', 'Bearer '] + ([VAPID.split('.')[1]] if VAPID else [])
    check('günlükte adres, anahtar ve şifre yok', not [x for x in sirlar if x in gunluk], [x[:6] + '…' for x in sirlar if x in gunluk])

# ----------------------------------------------- yayın iş akışı: anahtar bir kez üretilir ----
yml = open(os.path.join(KOK, '.github', 'workflows', 'worker.yml'), encoding='utf-8').read()
betik = textwrap.dedent(re.search(r'- name: Bildirim anahtarı\n(?: {8}\S.*\n)* {8}run: \|\n((?: {10}.*\n)+)', yml).group(1))
T = tempfile.mkdtemp(); sahte = os.path.join(T, 'wrangler')
open(sahte, 'w').write('#!/usr/bin/env bash\ncase "$1 $2" in\n  "secret list") printf "%s" "$LISTE"; exit "$LISTE_KOD" ;;\n  "secret put") cat > "$YUKLENEN.$3"; exit "$YUKLE_KOD" ;;\nesac\nexit 9\n'); os.chmod(sahte, 0o755)
ANAHTARLI = '[{"name": "ANAHTAR_1", "type": "secret_text"}, {"name": "VAPID_ANAHTARI", "type": "secret_text"}]'; ANAHTARSIZ = '[{"name": "ANAHTAR_1", "type": "secret_text"}]'
def yukle(liste, liste_kod=0, yukle_kod=0):
    y = os.path.join(T, b64(os.urandom(6)))
    p = subprocess.run(['bash', '-e', '-c', betik], cwd=os.path.join(KOK, 'worker'), capture_output=True, text=True, env=dict(os.environ, PATH=T + ':' + os.environ['PATH'], LISTE=liste, LISTE_KOD=str(liste_kod), YUKLENEN=y, YUKLE_KOD=str(yukle_kod)))
    v = open(y + '.VAPID_ANAHTARI').read() if os.path.exists(y + '.VAPID_ANAHTARI') else None
    return p.returncode, p.stdout + p.stderr, v
kod, c, v = yukle(ANAHTARSIZ); check('iş akışı: anahtar yoksa üretir ve yükler, ekrana yazmaz', kod == 0 and re.fullmatch(r'B[\w-]{86}\.[\w-]{43}', v or '') and v not in c and v.split('.')[1] not in c and '::' not in c, (kod, c))
kod, c, v = yukle(ANAHTARLI); check('iş akışı: anahtar varsa dokunmaz', kod == 0 and v is None and 'dokunulmadı' in c and '::' not in c, (kod, c))
for ad, l, lk in [('okunamazsa', '', 1), ('hata verip liste yazarsa', ANAHTARSIZ, 1), ('JSON değilse', 'Not logged in.', 0), ('boşsa', '[]', 0), ('çıktı yoksa', '', 0), ('beklenen biçimde değilse', '{"errors": []}', 0)]:
    kod, c, v = yukle(l, lk); check(f'iş akışı: liste {ad} hiçbir şey üretmez, uyarır', kod == 0 and v is None and '::warning::' in c, (kod, c))
kod, c, v = yukle(ANAHTARSIZ, 0, 1); check('iş akışı: yükleme başarısızsa uyarır, yayın sürer', kod == 0 and '::warning::' in c and v not in c, (kod, c))
bitir()
