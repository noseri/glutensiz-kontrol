#!/usr/bin/env python3
"""Gezinti (markette tek elle kullanım): arama kutusundaki ←, iPhone'da kenardan kaydırma (geçmiş adımları),
başlık, sağ alttaki "Yeni arama", uygulamaya uzun aradan sonra dönünce ana sayfa, açık pencereler,
ana ekrandan yeniden açılış."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import U, A, SITE, DLG, check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

GORUNUR = """s => { const e = document.querySelector(s); if (!e) return false;
  const r = e.getBoundingClientRect(); return getComputedStyle(e).display !== 'none' && r.width > 0 && r.bottom > 0 && r.top < innerHeight; }"""

# sayfanın en altında "Yeni arama"nın altında kalan yazı, düğme ya da simge (imza dahil)
USTUNE = """() => {
  const y = document.querySelector('#yeni'), f = y.getBoundingClientRect();
  if (getComputedStyle(y).display === 'none') return ['"Yeni arama" görünmüyor'];
  const bulunan = [];
  for (const el of document.querySelectorAll('body *')){
    if (el.closest('#yeni, #toast, dialog')) continue;
    if (el.checkVisibility && !el.checkVisibility({visibilityProperty: true})) continue;  // kapalı bölümün içi, gizli öğe
    const ad = el.tagName.toUpperCase();
    const dolu = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || ['IMG', 'SVG', 'BUTTON', 'INPUT', 'A', 'SUMMARY'].includes(ad);
    if (!dolu) continue;
    const r = el.getBoundingClientRect();
    if (r.width && r.height && r.left < f.right && r.right > f.left && r.top < f.bottom && r.bottom > f.top)
      bulunan.push(ad.toLowerCase() + (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : '') + ' «' + el.textContent.trim().slice(0, 24) + '»');
  }
  return bulunan;
}"""
IMZA = "(() => { const a = document.querySelector('.sig').getBoundingClientRect(), b = document.querySelector('#yeni').getBoundingClientRect(); return [a.top, a.bottom, b.top]; })()"

# her karede adim px, sure ms boyunca kaydır (parmakla kaydırma gibi); arada daraldı mı, sonunda ne durumda?
KAYDIR = """async ([adim, sure]) => {
  const b = document.querySelector('#yeni'), t0 = performance.now(); let oldu = false;
  await new Promise(r => { const f = () => { scrollBy(0, adim); if (b.classList.contains('dar')) oldu = true;
    performance.now() - t0 < sure ? requestAnimationFrame(f) : r(); }; requestAnimationFrame(f); });
  const k = b.getBoundingClientRect();
  return {dar: b.classList.contains('dar'), oldu, w: Math.round(k.width), h: Math.round(k.height)};
}"""
# bütün ekranları gez: her birinin en altında "Yeni arama"nın altında bir şey kalıyor mu?
TARA = """async (sorgular) => {
  const ustune = """ + USTUNE + """;
  const bekle = ms => new Promise(r => setTimeout(r, ms)), kusur = []; let n = 0;
  const dene = async ad => { n++; window.scrollTo(0, document.documentElement.scrollHeight); await bekle(150);
    const u = ustune(); if (u.length) kusur.push(ad + ': ' + u.join(' | ')); };
  document.activeElement && document.activeElement.blur();
  const sekmeler = [...document.querySelectorAll('#tabs [data-dom]')].map(b => b.dataset.dom);
  for (const d of sekmeler){ pickDom(d); await bekle(80); await dene('ana sayfa · ' + d); }
  pickDom(sekmeler[0]); await bekle(80);
  for (const k of [...document.querySelectorAll('[data-tpt]')].map(b => b.dataset.tpt)){
    const b = document.querySelector('[data-tpt="' + k + '"]'); if (b){ b.click(); await bekle(80); await dene('tepkiler · ' + k); } }
  document.querySelectorAll('main details').forEach(x => x.open = true); await bekle(80); await dene('ana sayfa · bütün bölümler açık');
  for (const id of Object.keys(CAT)){ history.replaceState(null, '', '#k-' + id); route(); await dene('kategori · ' + id); }
  history.replaceState(null, '', location.pathname + location.search); route();
  for (const q of sorgular){ qi.value = q; qi.dispatchEvent(new Event('input')); await bekle(260); await dene('arama · ' + q); }
  qi.value = ''; qi.dispatchEvent(new Event('input')); await bekle(260);
  return {n, kusur};
}"""
SORGULAR = ['pinar', 'ülker', 'un', 'şampuan', 'krem', 'eti', 'zzqxw']
# eklenen satır nerede: üstteki çubuğun ve alttaki düğme/bildirimin arasında mı?
OLC = """(() => {
  const r = document.querySelector('.new[id^="us-"]'); if (!r) return null;
  const a = r.getBoundingClientRect(), bar = document.querySelector('#bar').getBoundingClientRect();
  const y = document.querySelector('#yeni'), t = document.querySelector('#toast');
  const alt = Math.min(getComputedStyle(y).display === 'none' ? innerHeight : y.getBoundingClientRect().top,
                       t.classList.contains('on') ? t.getBoundingClientRect().top : innerHeight);
  return [Math.round(a.top), Math.round(a.bottom), Math.round(bar.bottom), Math.round(alt)];
})()"""

async def gorunur(pg, s): return await pg.evaluate(GORUNUR, s)
async def genislik(pg): return await pg.evaluate("Math.round(document.querySelector('#yeni').getBoundingClientRect().width)")
async def sonda_ustune(pg):  # sayfanın en altına in, "Yeni arama"nın altında kalanları say
    await pg.evaluate('scrollTo(0, document.documentElement.scrollHeight)'); await pg.wait_for_timeout(350)
    return await pg.evaluate(USTUNE)
async def durum(pg): return (await pg.evaluate('history.state')) or {}
async def adim(pg): return await pg.evaluate('history.length')
async def ana_mi(pg):  # ana sayfa: arama boş, kategori ızgarası var, ← gizli
    return await pg.evaluate("!location.hash && !document.querySelector('#q').value && !!document.querySelector('main .grid') && !document.body.classList.contains('icerde') && !document.querySelector('main .back')")
async def uzakta(pg, sn):  # uygulama sn saniye arka planda kalmış gibi
    await pg.evaluate("""sn => {
      const ayar = v => Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => v});
      ayar('hidden'); document.dispatchEvent(new Event('visibilitychange'));
      gizlendi = Date.now() - sn * 1000;
      ayar('visible'); document.dispatchEvent(new Event('visibilitychange'));
    }""", sn)
    await pg.wait_for_timeout(400)
async def geri(pg):   # iPhone'da sol kenardan kaydırma / Android geri tuşu
    await pg.evaluate('history.back()'); await pg.wait_for_timeout(400)
async def ileri(pg):
    await pg.evaluate('history.forward()'); await pg.wait_for_timeout(400)
async def bitti(pg):  # klavyede "Ara": kutu odaktan çıkar
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(300)
async def odak(pg): return await pg.evaluate('document.activeElement && document.activeElement.id')

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        # ---- A) arama, ←, geri hareketi, başlık
        pg = await telefon(b)
        L0 = await adim(pg)
        check('ana sayfada ← ve "Yeni arama" gizli', not await gorunur(pg, '#geri') and not await gorunur(pg, '#yeni'))
        await ara(pg, 'pinar')
        check('aramada kutunun solunda ← (büyüteç yerine)', await gorunur(pg, '#geri') and
              await pg.evaluate("getComputedStyle(document.querySelector('.search > svg')).visibility") == 'hidden')
        check('arama geçmişe tek adım olarak yazıldı', await durum(pg) == {'gk': 'ara', 'q': 'pinar', 'd': 1} and await adim(pg) == L0 + 1, await durum(pg))
        check('yazarken "Yeni arama" gizli', not await gorunur(pg, '#yeni'))
        await bitti(pg)
        check('yazma bitince sağ altta "Yeni arama"', await gorunur(pg, '#yeni'))
        r = await pg.evaluate("(() => { const r = document.querySelector('#yeni').getBoundingClientRect(); return [innerWidth - r.right, innerHeight - r.bottom, r.height]; })()")
        check('"Yeni arama" başparmak bölgesinde, en az 44 px', r[0] <= 24 and r[1] <= 24 and r[2] >= 44, r)
        await geri(pg)
        check('geri hareketi: arama kapanır, ana sayfa', await ana_mi(pg))
        await ileri(pg)
        check('ileri: arama ve sonuçlar geri gelir', await pg.input_value('#q') == 'pinar' and await pg.locator('article.card').count() > 0)
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        check('← ana sayfaya götürür, sayfanın başına', await ana_mi(pg) and await pg.evaluate('scrollY') == 0)
        check('← sonrası ana sayfa adımındayız (geride boş adım yok)', not (await durum(pg)).get('d'), await durum(pg))
        await ara(pg, 'eti')
        check('sonraki arama yine tek adım', await adim(pg) == L0 + 1, await adim(pg))
        await pg.click('#clear'); await pg.wait_for_timeout(400)
        check('× : ana sayfa, kutu odakta kalır', await ana_mi(pg) and await odak(pg) == 'q')
        await ara(pg, 'nivea')
        check('× sonrası arama da tek adım (boş adım birikmiyor)', await adim(pg) == L0 + 1 and (await durum(pg)).get('d') == 1, (await adim(pg), await durum(pg)))
        await bitti(pg)
        await pg.click('#ana'); await pg.wait_for_timeout(400)
        check('başlığa dokununca ana sayfa', await ana_mi(pg))

        # ---- B) kategori sayfası
        tile = pg.locator('main .grid .cat').nth(6)
        await tile.scroll_into_view_if_needed(); await pg.wait_for_timeout(200)
        y0 = await pg.evaluate('scrollY')
        await tile.click(); await pg.wait_for_timeout(400)
        check('kategori açılır, sayfanın başından', await pg.evaluate("location.hash.startsWith('#k-')") and await pg.evaluate('scrollY') == 0)
        check('ana sayfadan açılınca düğme "Tüm kategoriler"', (await pg.locator('main .back').inner_text()).strip() == 'Tüm kategoriler')
        await pg.evaluate('scrollTo(0, 2500)'); await pg.wait_for_timeout(250)
        check('aşağı inince de ← ve "Yeni arama" görünür', await pg.evaluate('scrollY') > 200 and await gorunur(pg, '#geri') and await gorunur(pg, '#yeni'))
        await geri(pg)
        y1 = await pg.evaluate('scrollY')
        check('geri: ana sayfada ızgaradaki yere dönülür', await ana_mi(pg) and y0 > 100 and abs(y1 - y0) <= 2, (y0, y1))
        await ara(pg, 'ekmek'); await bitti(pg)
        await pg.locator('main .grid .cat').first.click(); await pg.wait_for_timeout(400)
        check('aramadan açılan kategoride düğme "Aramaya dön"', (await pg.locator('main .back').inner_text()).strip() == 'Aramaya dön')
        await pg.click('main .back'); await pg.wait_for_timeout(400)
        check('"Aramaya dön" aramaya döndürür', await pg.input_value('#q') == 'ekmek' and not await pg.evaluate('location.hash') and await pg.locator('main .grid .cat').count() > 0)
        await ileri(pg)
        check('ileri: kategori yeniden', await pg.evaluate("location.hash.startsWith('#k-')"))
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        check('kategoriden ← doğrudan ana sayfa (aramayı da kapatır)', await ana_mi(pg))
        await ara(pg, 'pinar')
        check('← iki adımı birden kapattı: yeni arama yine tek adım', await adim(pg) == L0 + 1, await adim(pg))

        # ---- C) "Yeni arama"
        await bitti(pg)
        await pg.evaluate("toast('Deneme bildirimi')"); await pg.wait_for_timeout(300)
        t = await pg.evaluate("(() => [document.querySelector('#toast').getBoundingClientRect().bottom, document.querySelector('#yeni').getBoundingClientRect().top])()")
        check('bildirim "Yeni arama"nın üstünde çıkar', t[0] <= t[1], t)
        await pg.click('#yeni'); await pg.wait_for_timeout(400)
        check('"Yeni arama": ana sayfa ve kutu odakta (klavye açılır)', await ana_mi(pg) and await odak(pg) == 'q')
        await pg.evaluate('document.activeElement.blur()'); await pg.wait_for_timeout(300)
        await pg.evaluate('scrollTo(0, 900)'); await pg.wait_for_timeout(300)
        check('ana sayfa aşağı kaydırılınca "Yeni arama" görünür', await gorunur(pg, '#yeni'))
        await pg.evaluate('scrollTo(0, 0)'); await pg.wait_for_timeout(300)
        check('ana sayfanın başında gizli', not await gorunur(pg, '#yeni'))
        u = await sonda_ustune(pg)
        check('ana sayfanın en altında "Yeni arama" hiçbir yazının üstüne binmez', u == [], u)
        i = await pg.evaluate(IMZA)
        check('imza ("Sevdiğime, değerle.") tamamen görünür, düğmenin üstünde', i[0] >= 0 and i[1] <= i[2] - 8, i)
        await ara(pg, 'pinar'); await bitti(pg)
        u = await sonda_ustune(pg)
        check('arama sonuçlarının en altında da binmez', u == [], u)
        await ekran(pg, 'gezinti_sayfa_sonu')
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.locator('main .grid .cat').nth(2).click(); await pg.wait_for_timeout(400)
        u = await sonda_ustune(pg)
        check('kategori sayfasının en altında da binmez', u == [], u)
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        for w, h in ((375, 667), (430, 932)):
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(250)
            u1 = await sonda_ustune(pg)
            await ara(pg, 'pinar'); await bitti(pg)
            u2 = await sonda_ustune(pg)
            await pg.click('#geri'); await pg.wait_for_timeout(400)
            check(f'{w}×{h} ekranda da sayfa sonunda binmez (ana sayfa, arama)', u1 == [] and u2 == [], (u1, u2))
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.wait_for_timeout(250)

        # ---- C2) esneyen "Yeni arama": kaydırırken yalnızca simge, durunca / yavaşlayınca yazı
        await pg.evaluate('document.activeElement.blur()')
        await pg.evaluate('scrollTo(0, 500)'); await pg.wait_for_timeout(500)
        w0 = await genislik(pg)
        check('dururken simge ve yazı birlikte', w0 >= 130, w0)
        k = await pg.evaluate(KAYDIR, [28, 700])
        check('hızla aşağı kaydırırken yalnızca simge (50 px yuvarlak)', k['dar'] and abs(k['w'] - k['h']) <= 1 and k['h'] >= 44, k)
        check('daralmışken de adı "Yeni arama" (ekran okuyucu)', await pg.get_by_role('button', name='Yeni arama').count() == 1)
        await pg.wait_for_timeout(500)
        check('durunca yazı geri gelir', not await pg.evaluate("document.querySelector('#yeni').classList.contains('dar')") and await genislik(pg) >= 130, await genislik(pg))
        k = await pg.evaluate(KAYDIR, [1, 800])
        check('yavaşça aşağı kaydırırken açık kalır', not k['oldu'], k)
        k = await pg.evaluate(KAYDIR, [-6, 800])
        check('yavaşça yukarı çıkarken açık kalır', not k['oldu'], k)
        k = await pg.evaluate(KAYDIR, [-30, 400])
        check('hızla yukarı kaydırırken daralır', k['dar'], k)
        await pg.wait_for_timeout(450)
        k = await pg.evaluate(KAYDIR, [28, 400]); k2 = await pg.evaluate(KAYDIR, [2, 700])
        check('hızlı kaydırma yavaşlayınca (durmadan) yazı geri gelir', k['dar'] and not k2['dar'] and k2['w'] >= 130, (k, k2))
        await pg.evaluate('scrollTo(0, 3000)'); await pg.wait_for_timeout(400)
        j = await pg.evaluate("""async () => { const kare = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          scrollTo(0, 0); await kare(); scrollTo(0, 2600); await kare(); return document.querySelector('#yeni').classList.contains('dar'); }""")
        check('sayfanın kendi sıçraması (başa dönüş) daraltmaz', not j)
        j = await pg.evaluate("[[true, false], [false, true], [true, false]].map(h => { ustKenar(h.map(x => ({isIntersecting: x}))); return document.body.classList.contains('asagi'); })")
        check('sıçramada birlikte gelen haberlerin sonuncusu geçerlidir ("Yeni arama" kaybolmaz)', j == [True, False, True], j)
        await pg.wait_for_timeout(300)
        await pg.emulate_media(reduced_motion='reduce')
        k = await pg.evaluate(KAYDIR, [28, 600])
        check('"Hareketi azalt" açık telefonda hep açık durur', not k['oldu'] and k['w'] >= 130, k)
        await pg.emulate_media(reduced_motion='no-preference')
        await pg.evaluate('scrollTo(0, 0)'); await pg.wait_for_timeout(300)
        # ---- C3) bütün ekranların en altı (şifresiz telefon, iki ekran boyu)
        t = await pg.evaluate(TARA, SORGULAR)
        check(f'{t["n"]} ekranın hiçbirinde sayfa sonunda "Yeni arama"nın altında bir şey kalmıyor', t['n'] > 30 and t['kusur'] == [], t['kusur'])
        await pg.set_viewport_size({'width': 375, 'height': 667}); await pg.wait_for_timeout(250)
        t = await pg.evaluate(TARA, SORGULAR)
        check(f'küçük ekranda (375×667) da {t["n"]} ekranda sorun yok', t['kusur'] == [], t['kusur'])
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.wait_for_timeout(250)
        await pg.evaluate('scrollTo(0, 0)'); await pg.wait_for_timeout(200)

        # ---- D) uygulamaya dönüş
        await pg.evaluate('scrollTo(0, 0)')
        await ara(pg, 'pinar'); await bitti(pg)
        await uzakta(pg, 30)
        check('kısa aradan sonra (30 sn) arama yerinde', await pg.input_value('#q') == 'pinar' and await pg.locator('article.card').count() > 0)
        await uzakta(pg, 180)
        check('uzun aradan sonra (3 dk) ana sayfa, en başta', await ana_mi(pg) and await pg.evaluate('scrollY') == 0)
        await pg.locator('main .grid .cat').nth(3).click(); await pg.wait_for_timeout(400)
        await uzakta(pg, 180)
        check('kategori sayfasındayken de uzun aradan sonra ana sayfa', await ana_mi(pg))
        await pg.evaluate('scrollTo(0, 1200)'); await pg.wait_for_timeout(250)
        await uzakta(pg, 180)
        check('ana sayfada aşağıdayken uzun aradan sonra en başa', await pg.evaluate('scrollY') == 0)
        await ara(pg, 'pinar'); await bitti(pg)
        v = await axe_ihlal(pg)
        check('erişilebilirlik: ← ve "Yeni arama" görünürken', not v, v)
        await ekran(pg, 'gezinti_arama')
        check('sayfa hatası yok', not pg.errs, pg.errs)
        await pg.context.close()
        pd = await telefon(b, scheme='dark')
        await ara(pd, 'pinar'); await bitti(pd)
        v = await axe_ihlal(pd, '#bar'); v2 = await axe_ihlal(pd, '#yeni')
        check('koyu temada ← ve "Yeni arama" okunur', not v and not v2, (v, v2))
        await ekran(pd, 'gezinti_koyu')
        await pd.click('#geri'); await pd.wait_for_timeout(400)
        u = await sonda_ustune(pd)
        check('koyu temada sayfa sonunda imzanın üstüne binmez', u == [], u)
        await ekran(pd, 'gezinti_koyu_son')
        await pd.context.close()

        # ---- E) ana ekrandan açılan uygulama yeniden başlatılırsa (iPhone arka planda kapatabilir)
        async def ac(pg, kat, gecen):  # son gizlenmeden bu yana gecen saniye; sayfa sıfırdan yüklenir
            await pg.goto(SITE + '/manifest.webmanifest')  # aynı köken, uygulama çalışmıyor: kaydı bozmaz
            await pg.evaluate("s => localStorage.setItem('gk-gizli', String(Date.now() - s * 1000))", gecen)
            await pg.goto(U + '#k-' + kat); await pg.wait_for_selector('main h2, main .grid'); await pg.wait_for_timeout(500)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
        await ctx.add_init_script("Object.defineProperty(navigator, 'standalone', {configurable: true, get: () => true})")
        ps = await ctx.new_page(); ps.errs = []; ps.on('pageerror', lambda e: ps.errs.append(str(e)))
        await ps.goto(U); await ps.wait_for_selector('.grid')
        kat = await ps.get_attribute('main .grid .cat', 'data-cat')
        await ac(ps, kat, 600)
        check('uygulama 10 dk sonra yeniden açılınca son ekran değil ana sayfa', await ana_mi(ps))
        await ac(ps, kat, 30)
        check('kısa sürede yeniden açılırsa kaldığı yerde', await ps.evaluate('location.hash') == '#k-' + kat and await ps.locator('main .back').count() == 1)
        check('sayfa hatası yok (ana ekran uygulaması)', not ps.errs, ps.errs)
        await ctx.close()
        pt = await telefon(b)
        await ac(pt, kat, 600)
        check('tarayıcıda açılan kategori bağlantısı korunur', await pt.evaluate('location.hash') == '#k-' + kat and await pt.locator('main .back').count() == 1)
        await pt.context.close()

        # ---- F) açık pencere (şifreli telefon: ürüne dokununca tepki penceresi)
        a = await telefon(b, A, 'mayildiz')
        await ara(a, 'pinar'); await bitti(a)
        satir = a.locator('.li[data-ln] .tx').first
        await satir.click(); await a.wait_for_selector(DLG + '[open]')
        await a.keyboard.press('Escape'); await a.wait_for_timeout(300)
        f = await a.evaluate("(() => { const e = document.activeElement; return [e.className, !!e.closest('.li[data-ln]')]; })()")
        check('pencere kapanınca odak dokunulan ürün satırına döner (ekran okuyucu)', f == ['tpk', True], f)
        await satir.click(); await a.wait_for_selector(DLG + '[open]')
        await geri(a)
        check('pencere açıkken geri: yalnızca pencere kapanır, arama yerinde', not await a.locator(DLG + '[open]').count() and
              await a.input_value('#q') == 'pinar' and (await durum(a)).get('gk') == 'ara')
        await geri(a)
        check('ikinci geri: ana sayfa', await ana_mi(a))
        await ileri(a)
        await satir.click(); await a.wait_for_selector(DLG + '[open]')
        await a.click(DLG + ' .tpb[data-v=yeni]'); await a.fill(DLG + ' [name=dnotu]', 'deneme')
        await geri(a)
        check('pencerede yazılan varken geri hareketi pencereyi kapatmaz', await a.locator(DLG + '[open]').count() == 1 and await a.input_value('#q') == 'pinar')
        await uzakta(a, 180)
        check('kaydedilmemiş yazı uzun aradan sonra da korunur', await a.locator(DLG + '[open]').count() == 1 and await a.input_value(DLG + ' [name=dnotu]') == 'deneme')
        await a.click(DLG + ' [data-kapat]'); await a.wait_for_timeout(300)
        await satir.click(); await a.wait_for_selector(DLG + '[open]')
        await uzakta(a, 180)
        check('boş açık duran pencere uzun aradan sonra kapanır, ana sayfa', not await a.locator(DLG + '[open]').count() and await ana_mi(a))
        await ara(a, 'pinar'); await bitti(a)
        await satir.click(); await a.wait_for_selector(DLG + '[open]')
        await a.click(DLG + ' .tpb[data-v=yeni]')
        await uzakta(a, 180)
        check('"Bize dokundu" formu açıldıysa uzun aradan sonra korunur', await a.locator(DLG + '[open]').count() == 1)
        await a.click(DLG + ' [data-kapat]'); await a.wait_for_timeout(300)
        # ---- G) şifreli telefonun bütün ekranları (Bizim listemiz, tepki sekmeleri) ve eklenen satır
        await a.click('#geri'); await a.wait_for_timeout(400)
        t = await a.evaluate(TARA, SORGULAR)
        check(f'şifreli telefonda {t["n"]} ekranın hiçbirinde sayfa sonunda altta kalan yok', t['n'] > 30 and t['kusur'] == [], t['kusur'])
        await a.evaluate('scrollTo(0, 0)'); await a.wait_for_timeout(300)
        async def ekle_olc(marka, urun, nereye):
            await a.click('article.v-us .addb'); await a.wait_for_selector('dialog.sheet[open]')
            await a.fill('dialog[open] [name=marka]', marka); await a.fill('dialog[open] [name=urun]', urun)
            await a.check('dialog[open] input[name=dayanak][value=paket]')
            await a.evaluate(nereye)  # pencere açıkken sayfa bir yerde dursun
            await a.click('dialog[open] .btn'); await a.wait_for_timeout(1500)
            return await a.evaluate(OLC)
        await a.locator('[data-duzelt]').first.click(); await a.wait_for_selector('dialog.sheet[open]'); await a.wait_for_timeout(300)
        f = await a.evaluate("(() => { const e = document.activeElement; return [e.id, getComputedStyle(e).outlineStyle]; })()")
        check('düzeltme penceresi açılınca odak başlıkta (koca halka yok, klavye açılmaz)', f == ['addH', 'none'], f)
        await a.click('dialog.sheet[open] [data-kapat]'); await a.wait_for_timeout(300)
        o = await ekle_olc('Gezinti Deneme', 'Aşağıdan', "(() => { const k = document.querySelector('article.v-us'); scrollTo(0, Math.max(0, k.getBoundingClientRect().top + scrollY - innerHeight + 30)); })()")
        check('aşağıda kalan yeni satır gösterilir, "Yeni arama" ve bildirimin üstünde', o and o[0] >= o[2] - 1 and o[1] <= o[3] + 1, o)
        await a.wait_for_timeout(2500)
        o = await ekle_olc('Gezinti Deneme', 'Yukarıdan', 'scrollTo(0, document.documentElement.scrollHeight)')
        check('yukarıda kalan yeni satır gösterilir, arama çubuğunun altında', o and o[0] >= o[2] - 1 and o[1] <= o[3] + 1, o)
        check('sayfa hatası yok (şifreli telefon)', not a.errs, a.errs)
        await a.context.close()
        await b.close()
    bitir()

asyncio.run(main())
