#!/usr/bin/env python3
"""Bildirim, uçtan uca: günlük kontrolün betiği (duyur.py) → sunucu → bildirim servisi → telefondaki service worker → Değişenler ekranı.

Parçaların kendi testleri birbirini taklit eder (test_gunluk, test_bildirim_api, test_bildirim); burada hepsi gerçektir. Taklit edilen
yalnız Apple'ın işi: telefona adres ve anahtar vermek, şifreli iletiyi taşıyıp telefonda açmak.
"""
import asyncio, base64, datetime, http.server, json, os, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from playwright.async_api import async_playwright
from ortak import A, API, H, KOK, api, bitir, check, ekran, tarayici

SITE = 'http://localhost:8766'
CANLI = 'https://noseri.github.io/glutensiz-kontrol/'   # sunucunun bildirime yazdığı adres; burada yerel kopyaya çevrilir
SERVIS = os.environ.get('GK_BILDIRIM', 'http://127.0.0.1:8798')
KOPYA = os.environ['GK_SW_KOPYA']
TR = datetime.timezone(datetime.timedelta(hours=3))
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip('=')
GELEN = []   # servise gelen iletiler: (adresin sonu, şifreli gövde)


class Servis(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        GELEN.append((self.path.split('/')[-1], self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(201); self.send_header('Content-Length', '0'); self.end_headers()


srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(SERVIS.rsplit(':', 1)[1])), Servis)
threading.Thread(target=srv.serve_forever, daemon=True).start()


class Telefon:
    """Bildirim servisinin telefona verdiği adres ve telefonun kendi anahtarı."""
    def __init__(self, ad):
        self.ad, self.ozel, self.auth = ad, ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        self.acik = self.ozel.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.adres = SERVIS + '/p/' + ad

    def coz(self, g):   # RFC 8291: iletiyi yalnız bu telefon açabilir
        tuz, gecici, sifreli = g[:16], g[21:86], g[86:]
        t = lambda tuz_, ana, bilgi, n: HKDF(hashes.SHA256(), n, tuz_, bilgi).derive(ana)
        ikm = t(self.auth, self.ozel.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), gecici)), b'WebPush: info\0' + self.acik + gecici, 32)
        return AESGCM(t(tuz, ikm, b'Content-Encoding: aes128gcm\0', 16)).decrypt(t(tuz, ikm, b'Content-Encoding: nonce\0', 12), sifreli, None)[:-1].decode()

    def gelenler(self):
        ls = [self.coz(g) for ad, g in GELEN if ad == self.ad]; GELEN[:] = [x for x in GELEN if x[0] != self.ad]; return ls


# telefonun abonelik altyapısı (Apple'ın verdikleri dışarıdan gelir); service worker ve bildirimler gerçektir
TAKLIT = """(t => { let ab = null; const bayt = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const sar = k => ({endpoint: t.adres, options: {userVisibleOnly: true, applicationServerKey: k}, toJSON: () => ({endpoint: t.adres, keys: {p256dh: t.p256dh, auth: t.auth}}),
    unsubscribe: async () => { ab = null; sessionStorage.removeItem('ab'); return true; }});
  const k = sessionStorage.getItem('ab'); if (k) ab = sar(bayt(k).buffer);
  PushManager.prototype.getSubscription = async () => ab;
  PushManager.prototype.subscribe = async o => { const u = new Uint8Array(o.applicationServerKey.buffer || o.applicationServerKey); window.__anahtar = btoa(String.fromCharCode(...u)).replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '');
    sessionStorage.setItem('ab', window.__anahtar); ab = sar(u.buffer); return ab; };
})(%s)"""


async def telefon(b, t, sifre, ad):
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow', is_mobile=True, has_touch=True)
    await ctx.grant_permissions(['notifications'], origin=SITE)
    pg = await ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    await pg.add_init_script(TAKLIT % json.dumps({'adres': t.adres, 'p256dh': b64(t.acik), 'auth': b64(t.auth)}))
    await pg.goto(SITE + '/index.html?api=' + API); await pg.wait_for_selector('.grid'); await pg.evaluate('navigator.serviceWorker.ready.then(() => true)')
    await pg.evaluate("([k, a]) => { localStorage.setItem('gk-sifre', k); localStorage.setItem('gk-ad', a); }", [sifre, ad])
    await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_selector('[data-bld="ac"]', timeout=8000)
    pg.cdp = await ctx.new_cdp_session(pg); pg.kayit = []
    pg.cdp.on('ServiceWorker.workerRegistrationUpdated', lambda e: pg.kayit.extend(r['registrationId'] for r in e['registrations'] if not r['isDeleted'])); await pg.cdp.send('ServiceWorker.enable'); await pg.wait_for_timeout(300)
    return pg


async def ulastir(pg, icerik):
    """İleti telefona ulaştı: service worker'da gerçek push olayı; ekrandaki bildirimleri döndürür."""
    await pg.cdp.send('ServiceWorker.deliverPushMessage', {'origin': SITE, 'registrationId': pg.kayit[-1], 'data': icerik.replace(CANLI, SITE + '/')}); await pg.wait_for_timeout(500)
    return await pg.evaluate("navigator.serviceWorker.ready.then(r => r.getNotifications()).then(ns => ns.map(n => ({baslik: n.title, metin: n.body, etiket: n.tag, adres: n.data && n.data.adres})))")


async def dokun(pg, etiket):
    """Bildirime dokunuldu (service worker'da notificationclick)."""
    sw = next(w for w in pg.context.service_workers if w.url.startswith(SITE))
    await sw.evaluate("async e => { const n = (await self.registration.getNotifications({tag: e}))[0]; self.dispatchEvent(new NotificationEvent('notificationclick', {notification: n})); }", etiket)
    await pg.wait_for_timeout(700)


async def bekle_kadar(pg, kosul, sure=8):
    for _ in range(int(sure * 5)):
        if await pg.evaluate(kosul): return True
        await pg.wait_for_timeout(200)
    return False


def duyur(veri, is_='liste'):
    """Günlük kontrolün betiği, GitHub'daki gibi."""
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f: json.dump(veri, f, ensure_ascii=False)
    p = subprocess.run([sys.executable, '-I', os.path.join(KOK, 'scripts', 'duyur.py'), is_, f.name], env=dict(os.environ, BIZIM_API=API, BIZIM_SIFRE=A, DUYUR_BEKLE='0'), capture_output=True, text=True); os.unlink(f.name)
    return p.stdout + p.stderr


async def main():
    shutil.rmtree(KOPYA); shutil.copytree(os.environ['GK_SW_HAM'], KOPYA)
    subprocess.run(['bash', os.path.join(KOK, 'scripts', 'surum.sh'), KOPYA, 'uctan1'], check=True, capture_output=True)
    bugun = datetime.datetime.now(TR).date().isoformat()
    veri = json.load(open(os.path.join(KOPYA, 'data.json'), encoding='utf-8'))
    veri['changes'] = [{'date': bugun, 'removed': [{'s': 'ist', 't': 'Pınar Labne', 'c': 'peynir', 'b': 'pinar'}], 'added': [],
                        'changed': [{'s': 'ank', 'e': 'Sütaş', 't': 'Sütaş (krem peynir hariç)', 'c': 'peynir', 'b': 'sutas'}]}] + veri.get('changes', [])
    veri['generated'] = veri['checked'] = (datetime.datetime.now(TR) - datetime.timedelta(days=2)).isoformat(timespec='minutes')
    json.dump(veri, open(os.path.join(KOPYA, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    t1, t2 = Telefon('adem'), Telefon('busra')
    async with async_playwright() as p:
        b = await tarayici(p)
        x, y = await telefon(b, t1, A, 'mayildiz'), await telefon(b, t2, H, 'heyybenbus')
        for pg in (x, y):
            await pg.click('[data-bld="ac"] >> nth=0'); ok = await bekle_kadar(pg, "!!localStorage.getItem('gk-bildirim')")
            check('Bildirimleri aç: telefon sunucuya kaydoldu', ok, await pg.inner_text('#bldB') if await pg.locator('#bldB').count() else '')
        s, j, _, _ = api('GET', '/veri', key=A)
        check('uygulama, sunucunun gerçek açık anahtarıyla abone oldu', await x.evaluate('window.__anahtar') == j['bildirim']['anahtar'] == os.environ['GK_VAPID'].split('.')[0], j['bildirim'])

        # deneme bildirimi
        await x.evaluate("document.querySelector('#bldB').closest('details').open = true"); await x.click('#bldB [data-bld="dene"]')
        ok = await bekle_kadar(x, "document.querySelector('#toast').textContent.includes('Deneme')"); ls = t1.gelenler()
        check('Deneme gönder: ileti yalnız o telefona gitti ve telefon açabildi', ok and len(ls) == 1 and not t2.gelenler() and json.loads(ls[0])['notification']['title'] == 'Deneme bildirimi', ls)
        ns = await ulastir(x, ls[0]); check('telefonda "Deneme bildirimi" görünür', len(ns) == 1 and ns[0]['baslik'] == 'Deneme bildirimi', ns)

        # günlük kontrol: değişiklik iki telefona da bir kez gider
        c = duyur(veri); l1, l2 = t1.gelenler(), t2.gelenler()
        check('duyur.py: değişiklik iki telefona da gitti', len(l1) == len(l2) == 1 and 'gönderildi 2' in c, (c, len(l1), len(l2)))
        n = json.loads(l2[0])['notification']
        check('başlık, metin (önce çıkarılan, sonra değişen) ve açılacak adres', n['title'] == 'İstanbul ve Ankara listeleri değişti' and n['body'] == 'Çıkarılan (1): Pınar Labne (Peynir, İST)\nDeğişen (1): Sütaş (krem peynir hariç) (ANK)' and n['navigate'] == CANLI + '#degisenler', n)
        c = duyur(veri); check('aynı değişiklik ikinci kez gitmez', not GELEN and 'daha önce bildirildi' in c, c)

        # telefonda görünür; dokununca Değişenler açılır
        ns = await ulastir(y, l2[0]); check('telefonda bildirim görünür, adresi Değişenler', any(z['baslik'] == n['title'] and z['metin'] == n['body'] and z['etiket'] == n['tag'] and z['adres'].endswith('#degisenler') for z in ns), ns)
        await dokun(y, n['tag'])
        ok = await bekle_kadar(y, "location.hash === '#degisenler' && document.querySelector('#out h2')?.textContent === 'Değişenler'"); m = await y.inner_text('#out')
        check('bildirime dokununca Değişenler: çıkarılan ve değişen satır orada', ok and 'Pınar Labne' in m and 'Sütaş (krem peynir hariç)' in m and 'Değişti' in m, m[:300]); await ekran(y, 'uctan_degisenler')
        await y.go_back(); await y.wait_for_timeout(500); check('geri: ana sayfa', await y.locator('.grid').count() == 1)

        # son kontrol: liste değişmediği gün yalnız tarih ilerler
        once = await x.inner_text('#upd'); c = duyur(veri, 'kontrol'); await x.reload(); await x.wait_for_selector('.grid'); await x.wait_for_timeout(900); sonra = await x.inner_text('#upd')
        gun = datetime.datetime.now(TR).date(); check('değişmeyen günde "Son kontrol" bugüne ilerler (sayfa yeniden yayınlanmadan)', once != sonra and f'{gun.day} ' in sonra and str(gun.year) in sonra, (once, sonra, c))

        # çıkış: telefon artık bildirim almaz
        await y.evaluate("document.querySelector('[data-unut]').click()"); await y.wait_for_timeout(900)
        veri['changes'][0]['removed'].append({'s': 'chd', 't': 'Başka Ürün', 'c': 'peynir'}); c = duyur(veri)
        check('çıkış yapan telefona gitmez, öbürüne gider', len(t1.gelenler()) == 1 and not t2.gelenler() and 'gönderildi 1' in c, c)
        check('sayfada hata yok', not x.errs and not y.errs, (x.errs, y.errs))
        await b.close()
    bitir()


asyncio.run(main())
