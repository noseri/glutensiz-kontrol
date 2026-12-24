#!/usr/bin/env python3
"""Bildirimler (telefona haber), "Değişenler" ekranı ve her gün ilerleyen "Son kontrol" tarihi.

Sunucu gerekmez: uçların yanıtları burada taklit edilir (GK_API adresine giden istekler yakalanır). Telefonun bildirim altyapısı
(izin, PushManager) sayfada taklit edilir; son bölümde ise gerçek service worker'a gerçek bir push olayı gönderilir."""
import asyncio, json, os, sys
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import API, DLG, KOK, SITE, U, axe_ihlal, bitir, check, ekran, tarayici

TR = timezone(timedelta(hours=3))
AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
BUGUN = datetime.now(TR).date()
gun = lambda n: (BUGUN - timedelta(days=n)).isoformat()                       # n gün önce, "2026-12-22"
an = lambda n, saat='10:33': f'{gun(n)}T{saat}+03:00'
def yazi(n):                                                                  # n gün önce, "22 Aralık 2026"
    d = BUGUN - timedelta(days=n); return f'{d.day} {AYLAR[d.month - 1]} {d.year}'
K1, K2 = 'B' + 'A' * 86, 'B' + 'C' * 85 + 'A'                                 # iki farklı açık anahtar (65 bayt, base64url)
SIFRE = 'Mor kedi sabah çayı ğüşİı'
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'
ANDROID = 'Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36'

# telefonun bildirim altyapısı: izin, abonelik (sayfa yenilense de sürer) ve olanların günlüğü (__B.gunluk)
TAKLIT = """(a => {
  let k = null; try { k = JSON.parse(sessionStorage.getItem('t-b') || 'null'); if (!k) for (const x in a.kayit) localStorage.setItem(x, a.kayit[x]); } catch (e) { return; }
  const B = window.__B = Object.assign({izin: a.izin, sor: a.sor, ab: a.ab, n: 100, subHata: a.subHata || ''}, k || {}, {gunluk: []});
  const yaz = () => sessionStorage.setItem('t-b', JSON.stringify({izin: B.izin, sor: B.sor, ab: B.ab, n: B.n, subHata: B.subHata})); yaz();
  B.yaz = yaz;
  const bayt = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const b64 = u => btoa(String.fromCharCode(...u)).replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '');
  const sar = ab => ab && {endpoint: ab.adres, options: {userVisibleOnly: true, applicationServerKey: bayt(ab.anahtar).buffer},
    toJSON: () => ({endpoint: ab.adres, expirationTime: null, keys: {p256dh: 'p-' + ab.adres.split('/').pop(), auth: 'a-' + ab.adres.split('/').pop()}}),
    unsubscribe: async () => { B.gunluk.push('birak ' + ab.adres.split('/').pop()); B.ab = null; yaz(); return true; }};
  const pm = {getSubscription: async () => sar(B.ab), subscribe: async o => {
    B.gunluk.push('abone'); if (B.subHata) throw new DOMException(B.subHata, 'AbortError');
    if (!o.userVisibleOnly) throw new Error('userVisibleOnly yok');
    B.n++; B.ab = {adres: 'https://web.push.apple.com/' + B.n, anahtar: b64(o.applicationServerKey)}; yaz(); return sar(B.ab); }};
  document.addEventListener('click', () => { B.dokunusta = true; setTimeout(() => { B.dokunusta = false; }, 0); }, true);
  const f = window.fetch; window.fetch = (...x) => { B.gunluk.push('istek ' + new URL(x[0], location.href).pathname); return f(...x); };
  if (a.destek === false){ delete window.PushManager; delete window.Notification; }
  else window.Notification = class { static get permission(){ return B.izin; } static requestPermission(){
    B.gunluk.push('izin'); B.izinDokunusta = !!B.dokunusta; B.izin = B.sor; yaz(); return Promise.resolve(B.sor); } };
  Object.defineProperty(navigator.serviceWorker, 'ready', {configurable: true, get: () => a.hazir === false ? new Promise(() => {}) : Promise.resolve({pushManager: pm})});
  navigator.serviceWorker.getRegistration = async () => ({pushManager: pm});
  Object.defineProperty(navigator, 'standalone', {configurable: true, get: () => a.ekli !== false});
})(%s)"""

with open(os.path.join(KOK, 'tests', 'veri', 'data.json'), encoding='utf-8') as _f:
    VERI = json.load(_f)
# Değişen satırda e eski, t yeni metin; u ve b eski kayıtlarda yok (son gün öyle)
DEGISIM = [
    {'date': gun(1), 'added': [{'s': 'chd', 't': 'BOLÇİ Şemsiye Çikolata(Üzerinde glutensiz yazar)', 'c': 'cikolata', 'b': 'bolci'}, {'s': 'ank', 't': 'Terra Organik Kakao', 'c': 'kakao', 'b': 'terra'}],
     'removed': [{'s': 'chd', 't': 'Dağ Esintisi sucukları', 'c': 'sucuk', 'b': 'dagesintisi'}, {'s': 'ist', 't': 'Pınar Labne', 'c': 'peynir', 'b': 'pinar'}],
     'changed': [{'s': 'ank', 'e': 'Sakıpağa Labne', 't': 'Sakıpağa Labne (light hariç)', 'c': 'peynir', 'u': 7001, 'b': 'sakipaga'}]},
    {'date': gun(4), 'added': [], 'removed': [], 'changed': [{'s': 'ist', 'e': 'Parol Tablet', 't': 'Parol 500 mg Tablet', 'c': 'ilac', 'b': 'parol'}]},
    {'date': gun(30), 'added': [{'s': 'ank', 't': 'Eski Kayıt Kakao', 'c': 'kakao'}, {'s': 'chd', 't': 'Kinder Bueno gluten içerir', 'c': 'cikolata', 'b': 'kinder'}], 'removed': []},
]

def liste(degisim=(), uretim=None, kontrol=None):
    d = dict(VERI); d['changes'] = list(degisim); d['generated'] = uretim or an(0, '09:00'); d['checked'] = kontrol or d['generated']
    return d

class Sunucu:
    """Uçların taklidi. yanit: yol → (durum, gövde), 'kes' (ağ yok), 'as' (hiç yanıt gelmez) ya da sırayla verilecek yanıtların listesi."""
    def __init__(s, anahtar=K1, durum=None, **yanit):
        s.anahtar, s.durum, s.istek, s.liste_istek = anahtar, durum or {'kontrol': None, 'liste': None}, [], 0
        s.yanit = {'/' + k.replace('_', '-'): v for k, v in yanit.items()}
    async def __call__(s, r):
        q, yol = r.request, urlparse(r.request.url).path
        s.istek.append({'yol': yol, 'g': json.loads(q.post_data) if q.post_data else None, 'sifre': unquote((await q.all_headers()).get('authorization', ''))})
        y = s.yanit.get(yol)
        if isinstance(y, list): y = y.pop(0) if y else None
        if y == 'kes': return await r.abort()
        if y == 'as': s.asili = r; return
        if y is None:
            v = {'zaman': an(0), 'urunler': [], 'cikarilanlar': [], 'tepkiler': [], 'dokunmalar': [], 'kontroller': [], 'mekan_notlari': []}
            if s.anahtar is not False: v['bildirim'] = {'anahtar': s.anahtar} if s.anahtar else None
            y = {'/veri': (200, v), '/durum': (200, s.durum), '/ben': (200, {'ad': 'heyybenbus'}), '/abone': (200, {'tamam': True}),
                 '/abone-sil': (200, {'silindi': True}), '/bildirim-dene': (200, {'gonderildi': True})}.get(yol, (404, {'hata': 'Böyle bir adres yok.'}))
        await r.fulfill(status=y[0], body=json.dumps(y[1]), content_type='application/json')
    def say(s, yol): return sum(i['yol'] == yol for i in s.istek)
    def son(s, yol): return next((i for i in reversed(s.istek) if i['yol'] == yol), None)

def ab(n, anahtar=K1): return {'adres': f'https://web.push.apple.com/{n}', 'anahtar': anahtar}
def kayit(n, anahtar=K1, gunu=None, **ek): return {'gk-bildirim': json.dumps({'adres': f'https://web.push.apple.com/{n}', 'anahtar': anahtar, 'gun': gunu or gun(0), **ek})}

async def tel(b, s=None, veri=None, sifre=True, iphone=True, sema='light', en=390, boy=844, hash='', kayitlar=None, bekle=True, saat=False, adres=None, **a):
    """Taklit sunuculu yeni bir telefon. a: izin, sor (izin penceresinin yanıtı), ab, ekli, destek, hazir, subHata."""
    ctx = await b.new_context(viewport={'width': en, 'height': boy}, color_scheme=sema, service_workers='block', is_mobile=True, has_touch=True, user_agent=IPHONE if iphone else ANDROID)
    s = s or Sunucu(); k = {'gk-dom': 'gida', **(kayitlar or {})}
    if sifre: k.update({'gk-sifre': SIFRE, 'gk-ad': 'heyybenbus'})
    await ctx.add_init_script(TAKLIT % json.dumps({'izin': 'default', 'sor': 'granted', 'ab': None, 'kayit': k, **a}))
    pg = await ctx.new_page(); pg.errs = []; pg.s = s; pg.veri = veri or liste(DEGISIM)
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    async def verildi(r):
        s.liste_istek += 1
        if pg.veri == 'kes': return await r.abort()
        await r.fulfill(body=json.dumps(pg.veri, ensure_ascii=False), content_type='application/json')
    await ctx.route('**/data.json*', verildi)
    await ctx.route(API + '/**', s)
    if saat: await pg.clock.install()
    await pg.goto((adres or U) + hash); await pg.wait_for_selector('main .grid, main h2')
    if bekle and sifre: await pg.wait_for_function("US.kaynak === 'canli' || US.hata"); await dinlen(pg)
    return pg

async def dinlen(pg, ms=150):   # sıradaki abonelik işleri bitsin
    await pg.evaluate("ms => bldSira.catch(() => 0).then(() => new Promise(r => setTimeout(r, ms)))", ms)
async def gunluk(pg): return await pg.evaluate('__B.gunluk')
async def ls(pg, k): return await pg.evaluate('k => localStorage.getItem(k)', k)
async def kaydi(pg): return json.loads(await ls(pg, 'gk-bildirim') or 'null')
async def kart(pg): return await pg.locator('#bldK article').count()
async def tost(pg): return await pg.inner_text('#toast')
async def bolum(pg):            # "Bildirimler" bölümünü aç, metnini ver
    d = pg.locator('details.fold', has=pg.locator('summary', has_text='Bildirimler'))
    if not await d.count(): return None
    await d.evaluate('d => { d.open = true; }'); return await pg.inner_text('#bldB')
async def bas(pg, is_, yer='#bldB', ms=250):
    await pg.locator(f'{yer} [data-bld={is_}]').click(); await dinlen(pg, ms)
async def yenile(pg):
    await pg.reload(); await pg.wait_for_selector('main .grid, main h2'); await pg.wait_for_function("US.kaynak === 'canli' || US.hata || !KIS()"); await dinlen(pg)
async def kapat(pg, ad): check(f'sayfa hatası yok ({ad})', not pg.errs, pg.errs); await pg.context.close()

# ---- gezinti yardımcıları (test_gezinti ile aynı ölçüler)
async def dgs_mi(pg): return await pg.evaluate("location.hash === '#degisenler' && !!document.querySelector('main h2') && document.querySelector('main h2').textContent === 'Değişenler' && document.body.classList.contains('icerde')")
async def ana_mi(pg): return await pg.evaluate("!location.hash && !qi.value && !!document.querySelector('main .grid') && !document.body.classList.contains('icerde')")
async def adim(pg): return await pg.evaluate("[history.length, (history.state || {}).gk || null, (history.state || {}).d || 0]")
async def geri(pg): await pg.evaluate('history.back()'); await pg.wait_for_timeout(300)
async def yokla(pg, kosul, sn=4):   # koşul gerçekleşene kadar (en çok sn saniye) bekle; yavaş makinede erken bakılmasın
    for _ in range(int(sn * 20)):
        if await kosul(pg): return
        await pg.wait_for_timeout(50)
# uygulama sn saniye arkada kalmış gibi; iPhone adresi görünürlük olayından önce de sonra da değiştirebilir
DON = """async ([sn, sira, ara]) => {
  const ayar = v => Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => v});
  const bekle = () => ara ? new Promise(r => setTimeout(r, ara)) : null;
  ayar('hidden'); document.dispatchEvent(new Event('visibilitychange')); gizlendi = Date.now() - sn * 1000;
  const gorun = () => { ayar('visible'); document.dispatchEvent(new Event('visibilitychange')); };
  const adres = () => { location.hash = '#degisenler'; };
  const ileti = () => navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {type: 'ac', hash: '#degisenler'}}));
  for (const x of sira){ ({gorun, adres, ileti})[x](); await bekle(); }
}"""
async def don(pg, sn, *sira, ara=0): await pg.evaluate(DON, [sn, list(sira), ara]); await pg.wait_for_timeout(500)

async def gorunurluk(b):
    print('\n-- kim görür, kart ve bölüm')
    x = await tel(b, sifre=False)
    check('şifresiz telefonda bildirimle ilgili hiçbir şey yok', await kart(x) == 0 and await bolum(x) is None and 'ildirim' not in await x.inner_text('main'))
    await kapat(x, 'şifresiz')
    for ad, k in (('alanı hiç göndermiyor (eski sunucu)', False), ('anahtarı yok (bildirim: null)', None)):
        x = await tel(b, Sunucu(anahtar=k))
        check(f'sunucu {ad}: kart ve bölüm görünmez', await kart(x) == 0 and await bolum(x) is None and await x.evaluate("US.bildirim") is None)
        await kapat(x, ad)
    x = await tel(b)
    t = await x.inner_text('#bldK')
    check('kart: başlık, kısa açıklama, iki düğme', 'Liste değişince haber verelim mi?' in t and 'bu telefona bildirim gelir' in t and 'Bildirimleri aç' in t and 'Şimdi değil' in t, t)
    check('kart "Bu hafta değişenler"in hemen altında', await x.evaluate("document.querySelector('#bldK').previousElementSibling.querySelector('[data-dgs]') !== null"))
    check('bölüm "Kaynaklar ve diğer bölümler" içinde: "Bu telefonda kapalı"', 'Bu telefonda kapalı' in await bolum(x) and await x.evaluate("[...document.querySelectorAll('.sec')].find(e => e.textContent.includes('Kaynaklar')).compareDocumentPosition(document.querySelector('#bldB')) & 4") == 4)
    check('sayfa kendiliğinden izin istemiyor, abone olmuyor', await gunluk(x) == [g for g in await gunluk(x) if g.startswith('istek')] and x.s.say('/abone') == 0, await gunluk(x))
    await ekran(x, 'bildirim_kart'); await bas(x, 'sonra', '#bldK')
    check('"Şimdi değil": kart kalkar, nerede açılacağı söylenir', await kart(x) == 0 and await ls(x, 'gk-bildirim-sor') == 'hayir' and 'Bildirimler' in await tost(x), await tost(x))
    await yenile(x)
    check('"Şimdi değil" kalıcı: yeniden açılınca kart yok, bölüm duruyor', await kart(x) == 0 and 'Bu telefonda kapalı' in await bolum(x))
    x.s.anahtar = False; await yenile(x)
    check('sunucu sonradan alanı göndermezse bölüm de kalkar', await bolum(x) is None)
    await kapat(x, 'kart')

    for ad, kw, metin in (
        ('iPhone, izin verilmemiş', dict(izin='denied'), ['izni verilmemiş', 'Ayarlar → Bildirimler → Glutensiz', 'Bildirimlere İzin Ver']),
        ('iPhone, ana ekrana eklenmemiş', dict(ekli=False), ['ana ekrana eklenmiş', 'Ana Ekrana Ekle']),
        ('iPhone, eski iOS', dict(destek=False), ['iOS 16.4']),
        ('Android, izin verilmemiş', dict(izin='denied', iphone=False), ['izni verilmemiş', 'site ayarlarından']),
        ('desteklemeyen tarayıcı', dict(destek=False, iphone=False), ['desteklemiyor'])):
        x = await tel(b, **kw)
        t = await bolum(x)
        check(f'{ad}: ne yapılacağı yazıyor, düğme ve kart yok', all(m in t for m in metin) and await kart(x) == 0 and await x.locator('#bldB button').count() == 0, t)
        await kapat(x, ad)
    # telefonun ayarlarından izin verip dönünce bölüm kendiliğinden güncellenir (açık bölüm kapanmadan)
    x = await tel(b, izin='denied'); await bolum(x)
    await x.evaluate("__B.izin = 'default'; __B.yaz(); document.dispatchEvent(new Event('visibilitychange'))")
    check('ayarlardan izin verilip dönülünce: "Bildirimleri aç" çıkar, bölüm açık kalır', await x.locator('#bldB [data-bld=ac]').is_visible())
    await kapat(x, 'ayarlardan dönüş')

async def acma(b):
    print('\n-- açma')
    x = await tel(b); once = len(await gunluk(x))
    await bas(x, 'ac', '#bldK')
    g = (await gunluk(x))[once:]
    check('izin isteği dokunuşun içinde ve ilk iş; sonra abonelik, sonra sunucu', g[:3] == ['izin', 'abone', 'istek /abone'] and await x.evaluate('__B.izinDokunusta'), g)
    i = x.s.son('/abone')
    check('/abone: adres, p256dh, auth, cihaz; şifre başlıkta', i['g'] == {'adres': 'https://web.push.apple.com/101', 'p256dh': 'p-101', 'auth': 'a-101', 'cihaz': 'iPhone'} and i['sifre'] == 'Bearer ' + SIFRE, i)
    check('sunucunun anahtarıyla abone olundu, kayıt telefonda', await x.evaluate('__B.ab.anahtar') == K1 and await kaydi(x) == {'adres': 'https://web.push.apple.com/101', 'anahtar': K1, 'gun': gun(0)}, await kaydi(x))
    t = await bolum(x)
    check('"Bildirimler açıldı", kart kalkar, bölüm "Bu telefonda açık" + Deneme gönder + Kapat', await tost(x) == 'Bildirimler açıldı' and await kart(x) == 0 and all(m in t for m in ('Bu telefonda açık', 'Deneme gönder', 'Kapat')), t)
    await ekran(x, 'bildirim_acik')
    await yenile(x)
    check('yeniden açılınca açık; aynı gün sunucuya yeniden yazılmaz', 'Bu telefonda açık' in await bolum(x) and x.s.say('/abone') == 1 and await kart(x) == 0, x.s.say('/abone'))
    # deneme
    await bas(x, 'dene')
    check('"Deneme gönder": sunucuya bu telefonun adresi gider, sonuç kısa bildirimle', x.s.son('/bildirim-dene')['g'] == {'adres': 'https://web.push.apple.com/101'} and (await tost(x)).startswith('Deneme gönderildi'), await tost(x))
    # kapatma
    await bas(x, 'kapat')
    check('"Kapat": abonelik telefondan ve sunucudan bırakılır', await x.evaluate('__B.ab') is None and x.s.son('/abone-sil')['g'] == {'adres': 'https://web.push.apple.com/101'} and await kaydi(x) is None)
    check('kapatınca bölüm "kapalı" der, kart yeniden sormaz', 'Bu telefonda kapalı' in await bolum(x) and await tost(x) == 'Bildirimler kapatıldı' and await kart(x) == 0)
    await yenile(x)
    check('yeniden açılınca da kapalı, kart yok', 'Bu telefonda kapalı' in await bolum(x) and await kart(x) == 0)
    await kapat(x, 'aç / dene / kapat')

    x = await tel(b, sor='denied'); await bas(x, 'ac', '#bldK')
    check('izin verilmezse: sunucuya gidilmez, kart kalkar, yol tarifi verilir', x.s.say('/abone') == 0 and await kart(x) == 0 and 'Ayarlar → Bildirimler → Glutensiz' in await tost(x) and 'izni verilmemiş' in await bolum(x), await tost(x))
    await kapat(x, 'izin reddi')
    x = await tel(b, sor='default'); await bas(x, 'ac', '#bldK')
    check('izin penceresi yanıtsız kapatılırsa kart ve düğme kalır, not düşülür', 'yeniden deneyebilirsiniz' in await x.inner_text('#bldK .err') and await x.locator('#bldK [data-bld=ac]').inner_text() == 'Bildirimleri aç')
    await kapat(x, 'izin yanıtsız')
    # yarım kalan durum olmaz
    x = await tel(b, Sunucu(abone='kes')); await bas(x, 'ac', '#bldK')
    check('sunucuya ulaşılamazsa anlaşılır hata, düğme geri gelir', 'Sunucuya ulaşılamadı' in await x.inner_text('#bldK .err') and await x.locator('#bldK [data-bld=ac]').inner_text() == 'Bildirimleri aç')
    check('... ve yarım kalmaz: abonelik geri bırakılır, kayıt yok', await x.evaluate('__B.ab') is None and await kaydi(x) is None)
    x.s.yanit['/abone'] = (500, {'hata': 'Sunucuda bir sorun oldu; biraz sonra yeniden deneyin.'}); await bas(x, 'ac', '#bldK')
    check('sunucu hata verirse onun sözü gösterilir, yarım kalmaz', 'Sunucuda bir sorun oldu' in await x.inner_text('#bldK .err') and await x.evaluate('__B.ab') is None)
    del x.s.yanit['/abone']; await bas(x, 'ac', '#bldK')
    check('yeniden denenince açılır', (await kaydi(x) or {}).get('adres', '').endswith('/103') and await kart(x) == 0, await kaydi(x))
    await kapat(x, 'sunucu yok')
    x = await tel(b, subHata='push servisi yok'); await bas(x, 'ac', '#bldK')
    check('bildirim servisine ulaşılamazsa anlaşılır hata', 'Bildirim servisine ulaşılamadı' in await x.inner_text('#bldK .err') and x.s.say('/abone') == 0)
    await kapat(x, 'push servisi yok')
    x = await tel(b); await x.context.set_offline(True); n = len(await gunluk(x)); await bas(x, 'ac', '#bldK')
    check('internet yokken izin boşuna sorulmaz: "İnternet bağlantısı yok"', 'İnternet bağlantısı yok' in await x.inner_text('#bldK .err') and (await gunluk(x))[n:] == [])
    await x.context.set_offline(False); await x.wait_for_timeout(300)
    check('internet gelince hata yazısı kalkar', await x.locator('#bldK .err').inner_text() == '')
    await kapat(x, 'internet yok')
    x = await tel(b, hazir=False, saat=True, bekle=False); await x.wait_for_selector('#bldK [data-bld=ac]')
    await x.locator('#bldK [data-bld=ac]').click(); await x.wait_for_timeout(200)
    check('beklerken düğme "Açılıyor…"', await x.locator('#bldK [data-bld=ac]').inner_text() == 'Açılıyor…')
    await x.clock.run_for(10500); await x.wait_for_timeout(300)
    check('service worker 10 sn\'de hazır olmazsa anlaşılır hata, düğme geri gelir', 'Uygulamayı kapatıp açın' in await x.inner_text('#bldK .err') and await x.locator('#bldK [data-bld=ac]').inner_text() == 'Bildirimleri aç', await x.inner_text('#bldK'))
    await kapat(x, 'service worker hazır değil')

    x = await tel(b, Sunucu(abone='as')); await x.locator('#bldK [data-bld=ac]').click(); await x.wait_for_function("__B.gunluk.includes('istek /abone')")
    await x.locator('[data-unut]').click(); await x.wait_for_timeout(300); s = x.s; await s.asili.fulfill(status=200, body='{"tamam": true}', content_type='application/json'); await dinlen(x, 300)
    check('açma sürerken çıkış yapılırsa abonelik ve kayıt kalmaz', await x.evaluate('__B.ab') is None and await kaydi(x) is None and await x.evaluate('bldHata') == '' and await ls(x, 'gk-sifre') is None, (await x.evaluate('[__B.ab, bldHata]'), await kaydi(x)))
    await kapat(x, 'açarken çıkış')

    print('\n-- deneme: biten abonelik')
    x = await tel(b, Sunucu(bildirim_dene=[(410, {'hata': 'Abonelik bitmiş.'})]), izin='granted', ab=ab(5), kayitlar=kayit(5)); await bolum(x); await bas(x, 'dene')
    check('410: bir kez yeniden abone olunur ve yeniden denenir', x.s.say('/bildirim-dene') == 2 and x.s.son('/abone')['g']['adres'].endswith('/101') and x.s.son('/bildirim-dene')['g']['adres'].endswith('/101') and (await tost(x)).startswith('Deneme gönderildi'), x.s.istek)
    check('eski abonelik telefondan ve sunucudan silinir', 'birak 5' in await gunluk(x) and x.s.son('/abone-sil')['g']['adres'].endswith('/5') and (await kaydi(x))['adres'].endswith('/101'))
    x.s.yanit['/bildirim-dene'] = [(410, {'hata': 'Bildirim servisi aboneliği tanımadı.'})] * 5; n = x.s.say('/bildirim-dene'); await bas(x, 'dene')
    check('yine 410 gelirse döngüye girmez, sonucu söyler', x.s.say('/bildirim-dene') == n + 2 and 'tanımadı' in await tost(x), (x.s.say('/bildirim-dene') - n, await tost(x)))
    check('... ve artık "açık" demez, "Bildirimleri aç" çıkar', 'Bu telefonda kapalı' in await bolum(x) and await x.locator('#bldB [data-bld=ac]').count() == 1, await bolum(x))
    x.s.yanit['/bildirim-dene'] = None; await bas(x, 'ac')
    check('yeniden açılabilir', 'Bu telefonda açık' in await bolum(x) and 'dustu' not in await kaydi(x))
    x.s.yanit['/bildirim-dene'] = [(502, {'hata': 'Bildirim servisi yanıt vermedi.'})]; n = x.s.say('/abone'); await bas(x, 'dene')
    check('başka hatada (502) yeniden abone olunmaz, sunucunun sözü gösterilir', x.s.say('/abone') == n and await tost(x) == 'Bildirim servisi yanıt vermedi.', await tost(x))
    x.s.yanit['/bildirim-dene'] = [(404, {'hata': 'Abonelik yok.'})]; await bas(x, 'dene')
    check('sunucuda kayıt yoksa (404) aynı abonelik yeniden yazılıp denenir', x.s.say('/abone') == n + 1 and (await tost(x)).startswith('Deneme gönderildi'), await tost(x))
    x.s.yanit['/bildirim-dene'] = 'kes'; await bas(x, 'dene')
    check('ağ yoksa deneme sonucu da söylenir', 'Sunucuya ulaşılamadı' in await tost(x), await tost(x))
    x.s.yanit['/abone-sil'] = 'kes'; await bas(x, 'kapat')
    check('ağ yokken de kapatılabilir: telefondaki abonelik bırakılır', await kaydi(x) is None and await x.evaluate('__B.ab') is None and await tost(x) == 'Bildirimler kapatıldı')
    await kapat(x, 'deneme')

async def bakim(b):
    print('\n-- sessiz bakım')
    x = await tel(b, izin='granted', ab=ab(5), kayitlar=kayit(5, gunu=gun(1)))
    check('gün değişince abonelik sunucuya bir kez tazelenir (aynı adres)', x.s.say('/abone') == 1 and x.s.son('/abone')['g']['adres'].endswith('/5') and (await kaydi(x))['gun'] == gun(0) and 'abone' not in await gunluk(x))
    await x.evaluate('loadUs(true)'); await dinlen(x); await yenile(x)
    check('aynı gün yeniden yazılmaz', x.s.say('/abone') == 1, x.s.say('/abone'))
    await kapat(x, 'günlük tazeleme')
    x = await tel(b, izin='granted', ab=None, kayitlar=kayit(5))
    check('düşen abonelik (iPhone kendiliğinden düşürebiliyor) hemen onarılır, aynı gün olsa da', x.s.son('/abone')['g']['adres'].endswith('/101') and (await kaydi(x))['adres'].endswith('/101') and 'izin' not in await gunluk(x) and 'Bu telefonda açık' in await bolum(x))
    check('eski adres sunucudan silinir', x.s.son('/abone-sil')['g']['adres'].endswith('/5'))
    await kapat(x, 'düşen abonelik')
    x = await tel(b, Sunucu(anahtar=K2), izin='granted', ab=ab(5, K1), kayitlar=kayit(5, K1))
    check('sunucunun anahtarı değişince eskisi bırakılıp yeni anahtarla abone olunur', 'birak 5' in await gunluk(x) and await x.evaluate('__B.ab.anahtar') == K2 and (await kaydi(x))['anahtar'] == K2 and x.s.son('/abone')['g']['adres'].endswith('/101'))
    await kapat(x, 'anahtar değişti')
    x = await tel(b, izin='denied', ab=ab(5), kayitlar=kayit(5))
    check('izin ayarlardan kaldırılmışsa kayıt silinir, sunucudan da silinir', await kaydi(x) is None and x.s.son('/abone-sil')['g']['adres'].endswith('/5') and 'izni verilmemiş' in await bolum(x))
    await kapat(x, 'izin kaldırıldı')
    x = await tel(b, izin='default', ab=None, kayitlar=kayit(5))
    check('izin sıfırlanmış ve abonelik gitmişse kayıt silinir, kart yeniden sorar', await kaydi(x) is None and x.s.say('/abone-sil') == 1 and await kart(x) == 1)
    await kapat(x, 'izin sıfırlandı')
    x = await tel(b, izin='default', ab=ab(5), kayitlar=kayit(5))
    check('izin "sorulmamış" görünüyor ama abonelik duruyorsa silinmez', (await kaydi(x))['adres'].endswith('/5') and x.s.say('/abone-sil') == 0)
    await kapat(x, 'izin belirsiz')
    x = await tel(b, izin='granted', ab=None, subHata='olmadı', kayitlar=kayit(5))
    check('onarılamayan abonelik "açık" görünmez: kart yeniden sorar', 'Bu telefonda kapalı' in await bolum(x) and await kart(x) == 1, await bolum(x))
    await x.evaluate("__B.subHata = ''; __B.yaz()"); await yenile(x)
    check('sonraki açılışta kendiliğinden onarılır', 'Bu telefonda açık' in await bolum(x) and await kart(x) == 0 and 'dustu' not in await kaydi(x))
    await kapat(x, 'onarılamadı')
    x = await tel(b, Sunucu(veri='kes'), izin='granted', ab=ab(5), kayitlar=kayit(5, gunu=gun(1)), bekle=False); await x.wait_for_function('US.hata'); await dinlen(x)
    check('internetsiz açılışta bakım yapılmaz, kayıt olduğu gibi kalır', x.s.say('/abone') == 0 and (await kaydi(x))['gun'] == gun(1))
    await kapat(x, 'internetsiz bakım')
    x = await tel(b, izin='granted', ab=ab(9))
    check('kaydı olmayan artık abonelik bırakılır ("kapalı" yazıyorsa bildirim gelmez)', await x.evaluate('__B.ab') is None and 'birak 9' in await gunluk(x) and x.s.say('/abone') == 0)
    await kapat(x, 'artık abonelik')

    print('\n-- çıkış ve geçersiz şifre')
    x = await tel(b, izin='granted', ab=ab(5), kayitlar=kayit(5))
    await x.locator('[data-unut]').click(); await dinlen(x)
    i = x.s.son('/abone-sil')
    check('çıkış: şifre silinmeden sunucudan silinir, telefondaki abonelik bırakılır', i and i['g']['adres'].endswith('/5') and i['sifre'] == 'Bearer ' + SIFRE and await x.evaluate('__B.ab') is None and await kaydi(x) is None and await ls(x, 'gk-sifre') is None, i)
    check('çıkıştan sonra bildirimle ilgili bir şey kalmaz', await bolum(x) is None and await kart(x) == 0 and 'Çıkış yapıldı' in await tost(x))
    await kapat(x, 'çıkış')
    x = await tel(b, Sunucu(abone_sil='kes'), izin='granted', ab=ab(5), kayitlar=kayit(5))
    await x.locator('[data-unut]').click(); await dinlen(x)
    check('internetsiz çıkış engellenmez: şifre ve abonelik yine gider', await ls(x, 'gk-sifre') is None and await x.evaluate('__B.ab') is None and await kaydi(x) is None and 'Çıkış yapıldı' in await tost(x))
    await kapat(x, 'internetsiz çıkış')
    x = await tel(b, Sunucu(veri=(401, {'hata': 'Şifre tanınmadı.'}), abone_sil=(401, {'hata': 'Şifre tanınmadı.'})), izin='granted', ab=ab(5), kayitlar=kayit(5), bekle=False)
    await x.wait_for_function('!KIS()'); await dinlen(x, 900)
    check('401: telefon kilitlenir, abonelik bırakılır, istek döngüsü olmaz', await x.evaluate('__B.ab') is None and x.s.say('/abone-sil') <= 1 and x.s.say('/veri') == 1 and 'Şifre tanınmadı' in await tost(x), [i['yol'] for i in x.s.istek])
    await kapat(x, '401 açılışta')
    x = await tel(b, Sunucu(abone=(401, {'hata': 'Şifre tanınmadı.'}))); await bas(x, 'ac', '#bldK', 600)
    check('açarken 401: kilitlenir, yarım abonelik kalmaz, döngü yok', await x.evaluate('!KIS() && __B.ab === null') and x.s.say('/abone') == 1 and x.s.say('/abone-sil') == 0, [i['yol'] for i in x.s.istek])
    await kapat(x, '401 açarken')

async def degisenler(b):
    print('\n-- Değişenler ekranı')
    x = await tel(b, hash='#degisenler'); L0 = (await adim(x))[0]
    check('doğrudan #degisenler ile açılış (bildirimden soğuk açılış)', await dgs_mi(x))
    t = await x.inner_text('main')
    sira = ['Değişenler', yazi(1), 'İstanbul ve Ankara', 'Pınar Labne', 'Sakıpağa Labne → Sakıpağa Labne (light hariç)', 'Terra Organik Kakao', 'Çölyak Hastaları (bilgi)', 'Dağ Esintisi sucukları', 'BOLÇİ Şemsiye',
            yazi(4), 'Parol Tablet → Parol 500 mg Tablet', yazi(30), 'Eski Kayıt Kakao', 'Kinder Bueno gluten içerir']
    yer = [t.find(s) for s in sira]
    check('gün gün; önce İstanbul ve Ankara, sonra bilgi; çıkarılan, değişen (eski → yeni), eklenen', -1 not in yer and yer == sorted(yer), list(zip(sira, yer)))
    check('sayım satırı, sıfır olan yazılmaz', '2 eklendi · 2 çıkarıldı · 1 değişti' in t and '\n1 değişti' in t and '\n2 eklendi' in t and ' 0 ' not in t)
    check('değişen satırda eski metin çizili, yeni sözcükler kalın', await x.evaluate("(() => { const s = [...document.querySelectorAll('.dg .tx')].find(e => e.textContent.includes('Sakıpağa')); return [s.querySelector('s').textContent, [...s.querySelectorAll('b')].map(b => b.textContent).join('|')]; })()") == ['Sakıpağa Labne', '(light|hariç|)'])
    check('metnin kendi işaretleri kartlardaki gibi: şart altı çizili, gluten uyarısı kırmızı', await x.evaluate("['.cond', '.neg'].map(s => [...document.querySelectorAll('.dg ' + s)].map(e => e.textContent))") == [['hariç'], ['gluten içerir']], await x.evaluate("['.cond', '.neg'].map(s => [...document.querySelectorAll('.dg ' + s)].map(e => e.textContent))"))
    check('satırda ne olduğu ve kategorisi yazıyor', 'Çıkarıldı · ' in t and 'Değişti · ' in t and 'Eklendi · ' in t)
    check('markası bilinmeyen eski kayıt dokunulmaz, ötekiler düğme', await x.locator('div.dg').count() == 1 and await x.locator('button.dg').count() == 7)
    await ekran(x, 'degisenler')
    await geri(x)
    check('soğuk açılıştan geri hareketi ana sayfaya döner', await ana_mi(x), await adim(x))
    await x.evaluate('history.forward()'); await x.wait_for_timeout(300)
    check('ileri: yeniden Değişenler', await dgs_mi(x))
    await x.click('#geri'); await x.wait_for_timeout(300)
    check('← ana sayfaya, geride boş adım kalmaz', await ana_mi(x) and (await adim(x))[1:] == [None, 0], await adim(x))
    # ana sayfadan
    await x.evaluate("document.querySelector('[data-dgs]').scrollIntoView({block: 'center'})"); await x.wait_for_timeout(200)
    y0 = await x.evaluate('scrollY'); await x.locator('button.more[data-dgs]').click(); await x.wait_for_timeout(300)
    check('"Tamamını gör" ekranı tek adım olarak açar, en baştan', await dgs_mi(x) and (await adim(x))[1:] == ['dgs', 1] and (await adim(x))[0] == L0 and await x.evaluate('scrollY') == 0, await adim(x))
    check('düğmede "Ana sayfa" yazar', (await x.locator('main .back').inner_text()).strip() == 'Ana sayfa')
    await x.locator('main .back').click(); await x.wait_for_timeout(300)
    check('"Ana sayfa" düğmesi kaldığı yere döndürür', await ana_mi(x) and abs(await x.evaluate('scrollY') - y0) <= 2, (y0, await x.evaluate('scrollY')))
    # satıra dokununca marka aranır; geri hareketi listeye döner
    await x.locator('button.more[data-dgs]').click(); await x.wait_for_timeout(300)
    await x.locator('button.dg', has_text='Pınar Labne').evaluate("e => e.scrollIntoView({block: 'center'})"); await x.wait_for_timeout(200); y0 = await x.evaluate('scrollY')
    await x.locator('button.dg', has_text='Pınar Labne').click(); await x.wait_for_timeout(300)
    check('satıra dokununca markası aranır', await x.input_value('#q') == 'Pınar' and await x.locator('article.card').count() > 0 and not await x.evaluate('location.hash'))
    await geri(x)
    check('geri: Değişenler, aynı yerde', await dgs_mi(x) and await x.input_value('#q') == '' and y0 > 0 and abs(await x.evaluate('scrollY') - y0) <= 2, (y0, await x.evaluate('scrollY')))
    await x.locator('button.dg', has_text='Dağ Esintisi').click(); await x.wait_for_timeout(300)
    check('listelerde hiç ürünü kalmayan marka, satırdaki adıyla aranır', await x.input_value('#q') == 'Dağ Esintisi', await x.input_value('#q'))
    await geri(x); await x.locator('button.dg', has_text='Parol').click(); await x.wait_for_timeout(300)
    check('ilaç satırı İlaç sekmesinde aranır', await x.locator('.tab[aria-pressed=true]').inner_text() == 'İlaç' and 'PAROL' in (await x.inner_text('main')).upper())
    await x.click('#geri'); await x.wait_for_timeout(400)
    check('← iki adımı birden kapatır', await ana_mi(x) and (await adim(x))[2] == 0)
    await x.click('.tab[data-dom=gida]'); await x.locator('button.more[data-dgs]').click(); await x.wait_for_timeout(300)
    await x.fill('#q', 'pinar'); await x.wait_for_timeout(300)
    check('bu ekranda arama yazılabilir', await x.locator('article.card').count() > 0 and not await x.evaluate('location.hash'))
    await x.click('#clear'); await x.wait_for_timeout(400)
    check('arama silinince ana sayfa', await ana_mi(x))
    await kapat(x, 'Değişenler')

    # yalnız kategorisi ya da bölümü değişen satır; not, uyarı ve "okumadan almayınız" satırı onay gibi okunmamalı
    x = await tel(b, veri=liste([{'date': gun(0), 'added': [{'s': 'ank', 't': '71109 kodlu Gofret', 'c': 'cikolata', 'k': 'read'}, {'s': 'ist', 't': 'Kinder Bueno gluten içerir', 'c': 'cikolata', 'k': 'warn', 'b': 'kinder'}],
        'removed': [{'s': 'ank', 't': '(Tüm markalar serbesttir)', 'c': 'tereyagi', 'k': 'note'}], 'changed': [
        {'s': 'ank', 'e': 'Danem', 't': 'Danem', 'c': 'yogurt', 'ec': 'peynir', 'b': 'danem'}, {'s': 'ank', 'e': 'Toybox', 't': 'Toybox', 'c': 'etiket-oku', 'ec': 'cikolata', 'k': 'read', 'ek': 'ok', 'b': 'toybox'},
        {'s': 'ist', 'e': 'Biskrem', 't': 'Biskrem', 'c': 'cikolata', 'ek': 'read', 'b': 'biskrem'}]}]), hash='#degisenler')
    t = [' | '.join(s.split('\n')) for s in await x.evaluate("[...document.querySelectorAll('main .dg')].map(e => e.innerText.replace(/\\n+/g, '\\n').trim())")]
    bek = ['(Tüm markalar serbesttir) | ANK | Çıkarıldı · Tereyağı · not', 'Danem | ANK | Değişti · Peynir → Yoğurt', 'Toybox | ANK | Değişti · Çikolata · artık onaylı değil, etiketi okunacak', 'Biskrem | İST | Değişti · Çikolata · “etiketi okunacak” bölümünden çıktı',
           '71109 kodlu Gofret | ANK | Eklendi · Çikolata · etiketi okunacak', 'Kinder Bueno gluten içerir | İST | Eklendi · Çikolata · uyarı']
    check('kategorisi ya da bölümü değişen satır, not, uyarı ve "etiketi okunacak" ayrıca yazılır; aynı metin iki kez yazılmaz', t == bek, t); await ekran(x, 'degisenler_turler')
    await x.locator('main .back').click(); await x.wait_for_timeout(250); t = await x.inner_text('.wk')
    check('... ana sayfadaki özette de', all(s in t for s in ('Danem · Peynir → Yoğurt', 'Toybox · Çikolata · artık onaylı değil, etiketi okunacak', '(Tüm markalar serbesttir) · Tereyağı · not')), t)
    await kapat(x, 'satır türleri')
    # çok uzun satır: özet en çok 4 satır ve yalnız yeni metin; tamamı Değişenler'de
    uzun = 'Pernigotti ' + ' '.join(f'çeşit {i} fındık ezmeli,' for i in range(40)); x = await tel(b, veri=liste([{'date': gun(0), 'added': [], 'removed': [], 'changed': [{'s': 'ank', 'e': uzun, 't': uzun + ' (light hariç)', 'c': 'cikolata', 'b': 'pernigotti'}]}]))
    k = await x.evaluate("(() => { const li = document.querySelector('.wk .chg li'), s = getComputedStyle(li); return [li.getBoundingClientRect().height, parseFloat(s.lineHeight), li.querySelectorAll('s').length]; })()")
    check('çok uzun satır özette en çok 4 satır; çizili eski metin yazılmaz', 0 < k[0] <= 4 * k[1] + 2 and k[2] == 0, k)
    await x.evaluate('dgsAc()'); await x.wait_for_timeout(150); t = await x.inner_text('.dg .tx')
    check('... Değişenler\'de eskisi ve yenisi tam yazılı', t.count('çeşit 39') == 2 and '(light hariç)' in t, t[-120:])
    await kapat(x, 'uzun satır')
    # yayındaki listenin kendi değişiklikleri de çizilir
    with open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8') as f: gercek = json.load(f)
    n = sum(1 for e in gercek.get('changes') or [] for k in ('added', 'removed', 'changed') for r in e.get(k) or [] if r.get('s') and r.get('t'))
    x = await tel(b, veri=gercek, hash='#degisenler')
    check(f'yayındaki listenin değişiklikleri de çizilir ({n} satır)', await dgs_mi(x) and await x.locator('.dg').count() == n and 'undefined' not in await x.inner_text('main'), await x.locator('.dg').count())
    await kapat(x, 'gerçek liste')

    x = await tel(b, veri=liste([]), hash='#degisenler')
    check('hiç değişiklik yoksa kısa boş durum metni', await dgs_mi(x) and 'Henüz değişiklik yok' in await x.inner_text('main') and await x.locator('.dg').count() == 0)
    await geri(x)
    check('... ana sayfada "Bu hafta değişenler" kartı da yok', await x.locator('.sec', has_text='Bu hafta değişenler').count() == 0 and 'Henüz değişiklik yok' in await x.evaluate("[...document.querySelectorAll('details.fold')].find(d => d.textContent.startsWith('Son değişiklikler')).textContent"))
    await kapat(x, 'boş')

    print('\n-- ana sayfadaki özet')
    x = await tel(b)
    t = await x.evaluate("document.querySelector('.wk').innerText")
    check('"Bu hafta değişenler": son günlerin toplamı, tarih aralığı', '2 eklendi · 2 çıkarıldı · 2 değişti' in t and yazi(1) in await x.locator('.sec', has_text='Bu hafta değişenler').inner_text() and ' – ' in await x.locator('.sec', has_text='Bu hafta değişenler').inner_text(), t)
    check('özette değişen satır "eski → yeni"; 30 günlük kayıt yok', 'Sakıpağa Labne → Sakıpağa Labne (light hariç)' in t and 'Eski Kayıt' not in t)
    f = await x.evaluate("(() => { const d = [...document.querySelectorAll('details.fold')].find(d => d.textContent.startsWith('Son değişiklikler')); d.open = true; return d.innerText; })()")
    check('"Son değişiklikler" bölümü de "eski → yeni" gösterir, "Tamamını gör" var', 'Parol Tablet → Parol 500 mg Tablet' in f and 'Tamamını gör' in f, f[:200])
    await x.locator('details.fold [data-dgs]').click(); await x.wait_for_timeout(300)
    check('oradaki "Tamamını gör" de ekranı açar', await dgs_mi(x))
    m = await x.evaluate("(async () => { eveDon(); await new Promise(r => setTimeout(r, 300)); document.querySelectorAll('main details').forEach(d => { d.open = true; }); return document.querySelector('main').innerText; })()")
    check('"her hafta / her pazartesi" yazısı kalmadı, "her gün" yazıyor', 'her hafta' not in m and 'pazartesi' not in m and 'her gün' in m)
    await kapat(x, 'özet')
    x = await tel(b, veri=liste([DEGISIM[1]]))
    check('yalnız değişen satır olan gün de özet kartı çıkarır', '1 değişti' == (await x.inner_text('.wk-h')).strip(), await x.locator('.wk-h').count())
    await kapat(x, 'yalnız değişen')
    x = await tel(b, veri=liste([DEGISIM[2]]))
    check('8 günden eski değişiklik ana sayfaya çıkmaz', await x.locator('.wk').count() == 0)
    await kapat(x, 'eski değişiklik')

async def bildirimden(b):
    print('\n-- bildirimden gelince (iPhone adresi kendisi değiştirir; eski iOS ve Android\'de service worker iletisi)')
    # soğuk açılış: ana ekran uygulaması, son kapanıştan çok sonra
    x = await tel(b, hash='#degisenler', kayitlar={'gk-gizli': '1000'})
    check('soğuk açılış: "uzun aradan sonra ana sayfa" kuralı #degisenler\'i silmez', await dgs_mi(x) and await x.evaluate('STANDALONE') is True)
    await kapat(x, 'soğuk açılış')
    x = await tel(b); await x.evaluate('dgsAc()'); await x.wait_for_timeout(200); acik = await dgs_mi(x)
    await x.add_init_script("localStorage.setItem('gk-gizli', String(Date.now() - 5 * 36e5))"); await yenile(x)   # iPhone uygulamayı saatler önce kapatmış
    check('uygulamanın içinden açılmış Değişenler, saatler sonra yeniden açılışta ana sayfaya bırakır', acik and await ana_mi(x), (acik, await adim(x)))
    await x.evaluate('dgsAc()'); await x.wait_for_timeout(200); await x.add_init_script("localStorage.setItem('gk-gizli', String(Date.now() - 3e4))"); await yenile(x)
    check('... kısa aradan sonra olduğu gibi kalır', await dgs_mi(x), await adim(x))
    await kapat(x, 'yeniden açılış')
    async def ana(pg): pass
    async def arama(pg): await pg.fill('#q', 'pinar'); await pg.wait_for_timeout(250); await pg.press('#q', 'Enter')
    async def kategori(pg): await arama(pg); await pg.fill('#q', 'ekmek'); await pg.wait_for_timeout(250); await pg.locator('main .grid .cat').first.click(); await pg.wait_for_timeout(250)
    # iki dönüş süresi × üç ekran × adresin (ya da iletinin) uygulamanın öne gelmesinden önce / sonra gelmesi
    async def senaryo(sn, sure, yer, hazirla, ad, sira, ara):
        x = await tel(b); await hazirla(x); await don(x, sn, *sira, ara=ara); await yokla(x, dgs_mi)
        a, ilk = await adim(x), await dgs_mi(x) and await x.input_value('#q') == ''
        await x.wait_for_timeout(1600); kaldi = await dgs_mi(x)   # geciken bir geri adımı da silmesin
        if kaldi: await x.click('#geri'); await yokla(x, ana_mi)
        son = kaldi and await ana_mi(x) and (await adim(x))[2] == 0
        r = (f'{sure} sonra {yer}, {ad}: Değişenler açılır, kalır; ← ana sayfa', ilk and kaldi and son and not x.errs, (a, ilk, kaldi, son, await adim(x), x.errs))
        await x.context.close(); return r
    hepsi = [(sn, sure, yer, hazirla, ad, sira, ara) for sn, sure in ((30, 'kısa aradan'), (3 * 3600, 'saatler'))
             for yer, hazirla in (('ana sayfadayken', ana), ('aramadayken', arama), ('kategorideyken', kategori))
             for ad, sira, ara in (('adres önce', ('adres', 'gorun'), 0), ('adres sonra', ('gorun', 'adres'), 0), ('adres 40 ms sonra', ('gorun', 'adres'), 40), ('ileti önce', ('ileti', 'gorun'), 0), ('ileti sonra', ('gorun', 'ileti'), 0))]
    for i in range(0, len(hepsi), 5):   # beşerli: beklemeler üst üste gelsin
        for r in await asyncio.gather(*(senaryo(*h) for h in hepsi[i:i + 5])): check(*r)
    # yeniden aynı ekran: ikinci adım eklenmez, liste tazelenir
    x = await tel(b, Sunucu(durum={'kontrol': an(0), 'liste': an(0, '09:00')})); await don(x, 30, 'gorun', 'adres'); a0 = await adim(x); n, m = x.s.say('/durum'), x.s.liste_istek
    check('bildirimden gelince liste ve son kontrol hemen sorulur (30 dakika beklenmez)', n == 2 and m == 2, (n, m))
    await x.evaluate("location.replace(location.href)"); await x.wait_for_timeout(300); a1 = await adim(x)
    await x.evaluate("history.replaceState(null, '', '#degisenler'); dispatchEvent(new PopStateEvent('popstate', {state: null}))"); await x.wait_for_timeout(300); a2 = await adim(x)
    await don(x, 3 * 3600, 'ileti', 'gorun'); a3 = await adim(x)
    check('zaten bu ekrandayken yeniden gelirse geçmişe ikinci adım eklenmez', a0 == a1 == a2 == a3 and a0[1:] == ['dgs', 1] and await dgs_mi(x), (a0, a1, a2, a3))
    check('... ama ekran tazelenir', x.s.say('/durum') > n, x.s.say('/durum'))
    await geri(x)
    check('... geri hareketi yine doğrudan ana sayfaya döner', await ana_mi(x))
    await kapat(x, 'aynı ekran')
    # kısa ara: önceki ekran (arama) altta durur
    x = await tel(b); await arama(x); await don(x, 30, 'adres', 'gorun')
    check('aramanın üstüne açıldıysa düğmede "Geri" yazar', (await x.locator('main .back').inner_text()).strip() == 'Geri')
    await geri(x)
    check('geri hareketi aramaya döner', await x.input_value('#q') == 'pinar' and await x.locator('article.card').count() > 0)
    await kapat(x, 'aramaya dönüş')
    # açık pencere
    for ad, sira in (('adres değişince', ('adres', 'gorun')), ('görünürlük önce gelince', ('gorun', 'adres')), ('service worker iletisiyle', ('ileti', 'gorun'))):
        x = await tel(b); await arama(x)
        await x.locator('.li[data-ln] .tx').first.click(); await x.wait_for_selector(DLG + '[open]')
        await don(x, 3 * 3600, *sira)
        check(f'boş pencere açıkken {ad}: pencere kapanır, Değişenler açılır', await x.locator('dialog[open]').count() == 0 and await dgs_mi(x))
        await x.context.close()
        x = await tel(b); await arama(x)
        await x.locator('.li[data-ln] .tx').first.click(); await x.wait_for_selector(DLG + '[open]')
        await x.click(DLG + ' .tpb[data-v=yeni]'); await x.fill(DLG + ' [name=dnotu]', 'akşam karın ağrısı')
        await don(x, 3 * 3600, *sira)
        v = await x.input_value(DLG + ' [name=dnotu]') if await x.locator(DLG + '[open]').count() else None
        check(f'yazılmış bir şey varken {ad}: pencere ve yazılan kalır', v == 'akşam karın ağrısı', v)
        await geri(x)
        check('... geri hareketi de yazılanı silmez', await x.locator(DLG + '[open]').count() == 1 and await x.input_value(DLG + ' [name=dnotu]') == 'akşam karın ağrısı')
        await x.click(DLG + ' [data-kapat]'); await x.wait_for_timeout(300)
        check('... pencere kapanınca Değişenler görünür (bildirim kaybolmaz)', await dgs_mi(x), await adim(x))
        await kapat(x, 'açık pencere, ' + ad)
    # sayfa açılırken gelen ileti: betikler daha yüklenmemiş olabilir
    x = await tel(b); await x.evaluate("navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {type: 'ac', hash: ''}}))")
    check('başka adresli bildirim ana sayfada bırakır', await ana_mi(x))
    k = await x.evaluate("(() => { const f = ekranAc; ekranAc = null; navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {type: 'ac', hash: '#degisenler'}})); ekranAc = f; return EKRAN; })()")
    check('betikler hazır değilken gelen istek bekletilir', k == {'hash': '#degisenler'}, k)
    await kapat(x, 'ileti')

async def son_kontrol(b):
    print('\n-- "Son kontrol" tarihi')
    upd = lambda pg: pg.inner_text('#upd')
    eski = liste(DEGISIM, uretim=an(9), kontrol=an(9))
    x = await tel(b, Sunucu(durum={'kontrol': an(0), 'liste': an(9)}), veri=eski, sifre=False); await x.wait_for_timeout(200)
    check('liste 9 gün önceki ama her gün kontrol ediliyor: bugünün tarihi yazar (şifresiz telefonda da)', await upd(x) == f'Son kontrol: {yazi(0)}' and 'eski' not in (await x.get_attribute('#upd', 'class')), await upd(x))
    check('yanıt telefonda saklanır; liste yeniden istenmez', json.loads(await ls(x, 'gk-durum')) == {'kontrol': an(0), 'liste': an(9)} and x.s.liste_istek == 1, (await ls(x, 'gk-durum'), x.s.liste_istek))
    check('şifresiz istek: Authorization gönderilmez', x.s.son('/durum')['sifre'] == '' and x.s.say('/veri') == 0)
    x.s.yanit['/durum'] = 'kes'; await x.reload(); await x.wait_for_selector('.grid'); await x.wait_for_timeout(300)
    check('internetsiz açılışta son yanıt kullanılır', yazi(0) in await upd(x), await upd(x))
    await kapat(x, 'durum aynı')
    # telefondaki liste eski: "bugün kontrol edildi" denmez, yenisi istenir
    s = Sunucu(durum={'kontrol': an(0), 'liste': an(0)}); x = await tel(b, s, veri=eski, sifre=False); await x.wait_for_timeout(300)
    check('telefondaki liste eskiyse o tarih gösterilmez, liste yeniden istenir', yazi(0) not in await upd(x) and '9 gün önce' in await upd(x) and 'eski' in (await x.get_attribute('#upd', 'class')) and s.liste_istek == 2, (await upd(x), s.liste_istek))
    await x.locator('button.more[data-dgs]').count() or await x.evaluate('dgsAc()'); await x.evaluate('dgsAc()'); await x.wait_for_timeout(100)
    check('Değişenler ekranında daha yeni liste olduğu söylenir', 'Daha yeni bir liste var' in await x.inner_text('main'))
    x.veri = liste([{'date': gun(0), 'added': [], 'removed': [{'s': 'ist', 't': 'Yeni Çıkan Ürün', 'c': 'kakao'}]}] + DEGISIM, uretim=an(0))
    await x.evaluate("listeSon = 0; durumAl()"); await x.wait_for_timeout(500)
    t = await x.inner_text('main')
    check('yeni liste gelince ekran kendiliğinden yenilenir (service worker olmadan)', 'Yeni Çıkan Ürün' in t and 'Daha yeni bir liste var' not in t and await upd(x) == f'Son kontrol: {yazi(0)}' and (await tost(x)).startswith('Listeler güncellendi · ' + yazi(0)), (await tost(x), await upd(x)))
    await kapat(x, 'durum farklı')
    # ana sayfadayken yenilenirse bildirimden tek dokunuşla değişenlere (iPhone bildirimin adresini kaybederse de görülsün)
    s = Sunucu(durum={'kontrol': an(0), 'liste': an(0)}); x = await tel(b, s, veri=eski, sifre=False, bekle=False); x.veri = liste([{'date': gun(0), 'added': [], 'removed': [{'s': 'ist', 't': 'Yeni Çıkan Ürün', 'c': 'kakao'}]}] + DEGISIM, uretim=an(0))
    await x.evaluate("listeSon = 0; durumAl()"); await x.wait_for_timeout(500)
    check('ana sayfadayken yeni değişiklik gelince: "Listeler güncellendi … Gör"', await x.locator('#toast .tst-e').count() == 1 and await x.inner_text('#toast .tst-e') == 'Gör', await tost(x))
    await x.click('#toast .tst-e'); await x.wait_for_timeout(300)
    check('"Gör" Değişenler ekranını açar', await dgs_mi(x) and 'Yeni Çıkan Ürün' in await x.inner_text('main'))
    await kapat(x, 'yenilenince Gör')
    for ad, d in (('kayıt yok (null)', {'kontrol': None, 'liste': None}), ('bozuk yanıt', {'kontrol': 'dün', 'liste': 5})):
        x = await tel(b, Sunucu(durum=d), veri=eski, sifre=False); await x.wait_for_timeout(200)
        check(f'/durum {ad}: listenin kendi tarihi kalır', '9 gün önce' in await upd(x) and x.s.liste_istek == 1 and await ls(x, 'gk-durum') is None, await upd(x))
        await kapat(x, ad)
    s = Sunucu(); s.yanit['/durum'] = 'as'; x = await tel(b, s, veri=eski, sifre=False, saat=True); await x.wait_for_function('durumSoruluyor')
    await x.clock.run_for(5000); bekliyor = await x.evaluate('durumSoruluyor'); await x.clock.run_for(1500); await x.wait_for_timeout(200)
    check('/durum yanıt vermezse 6 saniyede sessizce vazgeçilir', bekliyor and not await x.evaluate('durumSoruluyor') and '9 gün önce' in await upd(x) and not await x.locator('#toast.on').count(), await upd(x))
    await kapat(x, 'yanıtsız /durum')
    x = await tel(b, Sunucu(durum={'kontrol': an(12), 'liste': an(0, '09:00')}), sifre=False); await x.wait_for_timeout(200)
    check('daha eski bir kontrol tarihi geri götürmez', await upd(x) == f'Son kontrol: {yazi(0)}', await upd(x))
    # ne sıklıkta sorulur
    n = x.s.say('/durum'); await don(x, 60, 'gorun'); n1 = x.s.say('/durum'); await don(x, 31 * 60, 'gorun'); n2 = x.s.say('/durum')
    check('kısa aradan sonra sorulmaz, 30 dakikadan uzun aradan sonra yeniden sorulur', (n, n1 - n, n2 - n1) == (1, 0, 1), (n, n1, n2))
    await kapat(x, 'sıklık')
    for gunu, eskimi in ((7, False), (8, True)):
        x = await tel(b, veri=liste([], uretim=an(gunu, '00:01'), kontrol=an(gunu, '00:01')), sifre=False)
        check(f'{gunu} gün: {"sarı uyarı" if eskimi else "normal"}', ('eski' in (await x.get_attribute('#upd', 'class'))) == eskimi, await upd(x))
        await kapat(x, f'{gunu} gün')
    x = await tel(b, sifre=False); t = await x.evaluate("""([k, simdiler]) => { const D0 = Date.now; D.checked = k; DURUM = null; try { return simdiler.map(s => { Date.now = () => Date.parse(s); return kontrolYasi().gun; }); } finally { Date.now = D0; } }""",
        ['2026-12-15T11:53+03:00', ['2026-12-15T23:59+03:00', '2026-12-16T00:01+03:00', '2026-12-24T07:33+03:00', '2026-12-24T20:30+03:00', '2026-12-25T02:00+03:00']])
    check('kaç gün önce olduğu günün saatine göre değişmez (Türkiye takvimi)', t == [0, 1, 9, 9, 10], t)
    await kapat(x, 'takvim günü')
    # sunucu bu listeyi doğruluyorsa yaşı kesindir: 3 gün dolunca uyarı ("Listeler kontrol edilemiyor" bildirimiyle aynı sınır)
    ust = lambda pg: pg.inner_text('#dgU')
    for gunu, eskimi in ((2, False), (3, True)):
        x = await tel(b, Sunucu(durum={'kontrol': an(gunu, '00:01'), 'liste': an(9)}), veri=eski, sifre=False, hash='#degisenler'); await x.wait_for_timeout(300)
        check(f'kontrol {gunu} gündür yapılamıyor: tarih {"sarı, kaç gün olduğu yazılı" if eskimi else "normal"}', ('eski' in (await x.get_attribute('#upd', 'class'))) == eskimi and ('3 gün önce' in await upd(x)) == eskimi, await upd(x))
        t = await ust(x)
        check('... Değişenler de aynı şeyi söyler', ('Bu listeler 3 gündür kontrol edilemedi; paketi okuyarak alın.' in t) == eskimi and ('her gün kontrol edilir' in t) != eskimi and 'Bir satıra dokununca o marka aranır.' in t, t)
        await kapat(x, f'{gunu} gündür kontrol yok')
    x = await tel(b, sifre=False, hash='#degisenler'); await x.wait_for_timeout(200); t0 = await ust(x)
    await x.context.set_offline(True); await x.wait_for_timeout(200); t1 = await ust(x)
    await x.context.set_offline(False); await x.wait_for_timeout(300); t2 = await ust(x)
    check('internetsizken Değişenler\'de neyin eksik olabileceği yazar, bağlanınca kalkar', 'İnternet yok; yeni değişiklikler bağlanınca görünür.' in t1 and 'İnternet yok' not in t0 + t2, (t0, t1, t2))
    await kapat(x, 'internetsiz Değişenler')
    s = Sunucu(); x = await tel(b, s, sifre=False); s.yanit['/durum'] = 'kes'; once = await upd(x)
    await x.evaluate("(g => { const D0 = Date, f = () => D0.now() + g * 864e5; Date = class extends D0 { constructor(...a){ a.length ? super(...a) : super(f()); } static now(){ return f(); } }; })(9)")
    await don(x, 9 * 86400, 'gorun')
    check('günlerce arkada kalıp internetsiz dönülünce tarihin yaşı yeniden hesaplanır', 'gün önce' not in once and '9 gün önce' in await upd(x) and 'eski' in (await x.get_attribute('#upd', 'class')), (once, await upd(x)))
    await kapat(x, 'günlerce arkada')
    # yerelde ?api= verilmediyse canlı sunucuya hiç gidilmez
    disari = []
    ctx = await b.new_context(service_workers='block'); pg = await ctx.new_page()
    pg.on('request', lambda r: disari.append(r.url) if urlparse(r.url).hostname not in ('localhost', '127.0.0.1') else None)
    await pg.goto(SITE + '/index.html'); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(500); await pg.evaluate('durumAl()'); await pg.wait_for_timeout(300)
    check('yerelde ?api= verilmediyse /durum hiç istenmez', disari == [], disari); await ctx.close()

async def gorunum(b):
    print('\n-- erişilebilirlik, dar ekran, dokunma alanı')
    for sema in ('light', 'dark'):
        ad = 'açık tema' if sema == 'light' else 'koyu tema'
        x = await tel(b, sema=sema); await bolum(x)
        v = await axe_ihlal(x); check(f'{ad}: kart ve "Bildirimler" bölümü (kapalı)', not v, v)
        await x.evaluate("document.querySelector('#bldK').scrollIntoView({block: 'center'})"); await x.wait_for_timeout(200); await ekran(x, f'bildirim_kart_{sema}')
        x.s.yanit['/abone'] = 'kes'; await bas(x, 'ac', '#bldK'); v = await axe_ihlal(x); check(f'{ad}: hata yazısıyla', not v, v)
        del x.s.yanit['/abone']; await bas(x, 'ac', '#bldB'); await x.wait_for_timeout(3600)
        v = await axe_ihlal(x); check(f'{ad}: bölüm açıkken', not v, v)
        await x.evaluate("document.querySelector('#bldB').scrollIntoView({block: 'center'})"); await x.wait_for_timeout(200); await ekran(x, f'bildirim_bolum_{sema}')
        await x.evaluate('dgsAc()'); await x.wait_for_timeout(300)
        v = await axe_ihlal(x); check(f'{ad}: Değişenler', not v, v)
        await ekran(x, f'degisenler_{sema}'); await kapat(x, ad)
    uzun = [{'date': gun(0), 'added': [{'s': 'ist', 't': 'Doğadan ' + 'Glutensizyulafezmesi' * 4 + ' (üzerinde glutensiz ibaresi bulunanlar)', 'c': 'kakao', 'b': 'dogadan'}], 'removed': [],
             'changed': [{'s': 'ank', 'e': 'Pınar Süt, Pınar Kakaolu Süt, Pınar Çilekli Süt', 't': 'Pınar Süt, Pınar Kakaolu Süt, Pınar Muzlu Süt (Üzerinde glutensiz ibaresi bulunanlar)', 'c': 'sut', 'b': 'pinar'}]}]
    for en in (390, 320):
        x = await tel(b, veri=liste(uzun), en=en, boy=700); await x.evaluate("document.querySelectorAll('main details').forEach(d => { d.open = true; })")
        # görünmez dokunma uzantısı olanlar (.lnk::after gibi) taşma sayılmaz
        TASMA = "(() => [document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('main .card *, main .fbody *')].filter(e => e.checkVisibility() && !e.closest('svg') && e.clientWidth && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX === 'visible' && getComputedStyle(e, '::after').position !== 'absolute').map(e => e.className || e.tagName)])()"
        t1 = await x.evaluate(TASMA); await ekran(x, f'bildirim_{en}')
        await x.evaluate('dgsAc()'); await x.wait_for_timeout(300); t2 = await x.evaluate(TASMA); await ekran(x, f'degisenler_{en}')
        check(f'{en} px: kart, bölümler ve Değişenler yana taşmaz', t1 == [0, []] and t2 == [0, []], (t1, t2))
        h = await x.evaluate("[...document.querySelectorAll('button.dg, .back')].map(e => Math.round(e.getBoundingClientRect().height))")
        check(f'{en} px: satırlar ve geri düğmesi en az 44 px', h and min(h) >= 44, h)
        await x.evaluate('scrollTo(0, document.documentElement.scrollHeight)'); await x.wait_for_timeout(350)
        i = await x.evaluate("(() => { const a = document.querySelector('.sig').getBoundingClientRect(), y = document.querySelector('#yeni').getBoundingClientRect(); return [a.bottom, y.top]; })()")
        check(f'{en} px: sayfa sonunda "Yeni arama" hiçbir şeyin üstüne binmez', i[0] <= i[1] - 8, i)
        await kapat(x, f'{en} px')
    x = await tel(b); h = await x.evaluate("[...document.querySelectorAll('#bldK button, button.more[data-dgs]')].map(e => Math.round(e.getBoundingClientRect().height))")
    check('karttaki düğmeler en az 44 px', len(h) == 3 and min(h) >= 44, h)
    # klavye ve ekran okuyucu: bölümde açınca odak kaybolmaz
    await bolum(x); await x.locator('#bldB [data-bld=ac]').focus(); await x.keyboard.press('Enter'); await dinlen(x, 300)
    check('açınca odak bölümde kalır (Deneme gönder)', await x.evaluate("document.activeElement.dataset.bld") == 'dene', await x.evaluate('document.activeElement.outerHTML.slice(0, 80)'))
    await kapat(x, 'odak')

async def service_worker(b):
    print('\n-- gerçek service worker: push olayı ve bildirime dokunma')
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow', is_mobile=True, has_touch=True)
    await ctx.grant_permissions(['notifications'], origin=SITE)
    s0 = Sunucu(); await ctx.route(API + '/**', s0)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(U); await pg.wait_for_selector('.grid'); await pg.evaluate('navigator.serviceWorker.ready.then(() => true)')
    kayitlar = {}
    cdp = await ctx.new_cdp_session(pg)
    cdp.on('ServiceWorker.workerRegistrationUpdated', lambda e: [kayitlar.update({r['scopeURL']: r['registrationId']}) for r in e['registrations'] if not r['isDeleted']])
    await cdp.send('ServiceWorker.enable')
    for _ in range(50):
        if SITE + '/' in kayitlar: break
        await pg.wait_for_timeout(100)
    async def itele(veri):   # gerçek push olayı; yeni bildirim görünene kadar yoklanır
        await pg.evaluate("navigator.serviceWorker.ready.then(async r => { (await r.getNotifications()).forEach(n => n.close()); })")
        await cdp.send('ServiceWorker.deliverPushMessage', {'origin': SITE, 'registrationId': kayitlar[SITE + '/'], 'data': veri if isinstance(veri, str) else json.dumps(veri, ensure_ascii=False)})
        for _ in range(40):
            ns = await pg.evaluate("navigator.serviceWorker.ready.then(r => r.getNotifications()).then(ns => ns.map(n => ({b: n.title, m: n.body, t: n.tag, d: n.lang, s: n.icon, a: n.data && n.data.adres})))")
            if ns: return ns
            await pg.wait_for_timeout(100)
        return []
    ic = lambda **n: {'web_push': 8030, 'notification': {'title': 'Listeden çıkarıldı: Pınar Labne', 'lang': 'tr', 'body': 'İstanbul listesinde artık yok.', 'tag': 'gk-1a2b3c4d5e6f7081', 'navigate': SITE + '/#degisenler', **n}}
    ns = await itele(ic())
    check('push: sunucunun başlığı, metni, etiketi ve simgesiyle bildirim', ns == [{'b': 'Listeden çıkarıldı: Pınar Labne', 'm': 'İstanbul listesinde artık yok.', 't': 'gk-1a2b3c4d5e6f7081', 'd': 'tr', 's': SITE + '/icons/icon-192.png', 'a': SITE + '/#degisenler'}], ns)
    n = ic(); del n['notification']['tag']; ns = await itele(n)
    check('etiket yoksa "liste"', [x['t'] for x in ns] == ['liste'], ns)
    for ad, v in (('boş içerik', ''), ('bozuk JSON', '{"web_push": 8030, "notif'), ('başlıksız', {'web_push': 8030, 'notification': {}}), ('başka biçim', [1, 2])):
        ns = await itele(v)
        check(f'{ad}: yine de bir bildirim gösterilir', len(ns) == 1 and ns[0]['b'] == 'Glutensiz Kontrol' and ns[0]['m'] and ns[0]['a'] == SITE + '/#degisenler', ns)
    ns = await itele(ic(navigate='https://ornek.com/tuzak#degisenler'))
    check('uygulamanın dışındaki adres kabul edilmez: ana sayfa', ns and ns[0]['a'] == SITE + '/', ns)
    # bildirime dokunma: olay service worker'da kurulur (tarayıcı, gerçek dokunma dışında pencere açtırmaz: o iki çağrı kaydedilir)
    sw = ctx.service_workers[0]
    DOKUN = """async () => {
      const cagri = []; self.clients.openWindow = async u => { cagri.push('ac ' + u); return null; };
      WindowClient.prototype.focus = async function(){ cagri.push('one ' + new URL(this.url).pathname); if (self.odakHata) throw new Error('olmadı'); return this; };
      const n = (await self.registration.getNotifications())[0], e = new NotificationEvent('notificationclick', {notification: n}); let is = null;
      Object.defineProperty(e, 'waitUntil', {value: p => { is = p; }}); self.dispatchEvent(e); await is;
      return [cagri, (await self.registration.getNotifications()).length];
    }"""
    await itele(ic()); s = await sw.evaluate(DOKUN); await pg.wait_for_timeout(400)
    check('dokununca açık uygulama öne gelir, Değişenler açılır, bildirim kapanır', s == [['one /index.html'], 0] and await dgs_mi(pg), (s, pg.url))
    await geri(pg)
    check('geri hareketi ana sayfaya döner', await ana_mi(pg))
    await itele(ic()); await sw.evaluate('() => { self.odakHata = true; }'); s = await sw.evaluate(DOKUN); await sw.evaluate('() => { self.odakHata = false; }')
    check('öne getirilemezse o adresle yeniden açılır', s[0] == ['one /index.html', 'ac ' + SITE + '/#degisenler'], s)
    await itele(ic(navigate='https://ornek.com/')); await pg.wait_for_timeout(300); await pg.evaluate("dgsAc()"); s = await sw.evaluate(DOKUN); await pg.wait_for_timeout(500)
    check('dış adresli bildirime dokununca ana sayfa', s[0] == ['one /index.html'] and await ana_mi(pg), (s, pg.url))
    await itele(ic()); await pg.goto('about:blank'); s = await sw.evaluate(DOKUN)
    check('uygulama açık değilse Değişenler adresiyle açılır', s[0] == ['ac ' + SITE + '/#degisenler'], s)
    await pg.goto(SITE + '/#degisenler'); await pg.wait_for_selector('main h2')
    check('o adresle açılış service worker varken de çalışır', await dgs_mi(pg))
    # yayında yeni liste: telefondaki kopya hemen açılır, yenisi arka planda alınır, ekran kendiliğinden yenilenir
    yeni = liste([{'date': gun(0), 'added': [], 'removed': [{'s': 'ist', 't': 'Yeni Çıkan Ürün', 'c': 'kakao'}]}], uretim=an(0)); ver = {'yeni': False}
    async def yayin(r): await (r.fulfill(body=json.dumps(yeni, ensure_ascii=False), content_type='application/json', headers={'ETag': '"yeni"'}) if ver['yeni'] else r.continue_())
    await ctx.route('**/data.json*', yayin)
    await pg.goto(U); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(500)
    ver['yeni'] = True; s0.durum = {'kontrol': an(0), 'liste': an(0)}; await pg.evaluate("listeSon = 0; durumAl()")
    for _ in range(60):
        if await pg.evaluate("D.generated === '%s'" % an(0)): break
        await pg.wait_for_timeout(100)
    await pg.wait_for_timeout(200)
    check('/durum yeni liste derse service worker onu alır: tarih, "Listeler güncellendi" ve "Gör"', await pg.inner_text('#upd') == f'Son kontrol: {yazi(0)}' and (await tost(pg)).startswith('Listeler güncellendi') and await pg.locator('#toast .tst-e').count() == 1, (await pg.inner_text('#upd'), await tost(pg)))
    await pg.click('#toast .tst-e'); await pg.wait_for_timeout(300)
    check('"Gör" ile yeni değişiklik görünür', await dgs_mi(pg) and 'Yeni Çıkan Ürün' in await pg.inner_text('main'))
    check('sayfa hatası yok (service worker)', not errs, errs)
    await ctx.close()

async def main():
    bolumler = [gorunurluk, acma, bakim, degisenler, bildirimden, son_kontrol, gorunum, service_worker]
    secilen = sys.argv[1:]   # yalnız adı verilen bölümler (geliştirirken)
    async with async_playwright() as p:
        b = await tarayici(p)
        for f in bolumler:
            if not secilen or f.__name__ in secilen: await f(b)
        await b.close()
    bitir()

asyncio.run(main())
