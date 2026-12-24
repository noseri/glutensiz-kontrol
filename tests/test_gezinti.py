#!/usr/bin/env python3
"""Gezinti (markette tek elle kullanım): arama kutusundaki ←, iPhone'da kenardan kaydırma (geçmiş adımları),
başlık, alttaki "Yeni arama", kategoriden ya da sonuçlardan açılan markadan geri dönüş, uygulamaya uzun aradan sonra
dönünce ana sayfa, açık pencereler, ana ekrandan yeniden açılış."""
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

# "Yeni arama"nın durduğu şerit: düğmenin üstünden aşağısı sayfa renginde ve dolu; satır düğmenin yanında yarım görünmez
SERIT = """() => { const f = document.querySelector('#yeni').getBoundingClientRect(), c = getComputedStyle(document.body, '::after'), g = getComputedStyle(document.body, '::before');
  return {yer: c.position, en: Math.round(parseFloat(c.width)), dolu: parseFloat(c.height), renk: c.backgroundColor === getComputedStyle(document.body).backgroundColor, dugme: Math.round(innerHeight - f.top), tik: c.pointerEvents,
    gecis: parseFloat(g.height), bitisik: parseFloat(g.bottom) <= parseFloat(c.height), gecisTik: g.pointerEvents, ekran: innerWidth}; }"""
# dolu bölüm: altındaki görünmeyen satıra yanlışlıkla dokunulmaz; üstündeki geçişte görünen satıra dokunulabilir
SERIT_TAMAM = lambda x: x['yer'] == 'fixed' and x['en'] >= x['ekran'] and x['renk'] and x['dolu'] >= x['dugme'] and x['tik'] != 'none' and x['gecis'] > 10 and x['bitisik'] and x['gecisTik'] == 'none'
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
        check('yazma bitince altta "Yeni arama"', await gorunur(pg, '#yeni'))
        r = await pg.evaluate("(() => { const r = document.querySelector('#yeni').getBoundingClientRect(); return [Math.abs(innerWidth - r.right - r.left), innerHeight - r.bottom, r.height]; })()")
        check('"Yeni arama" altta ortada, en az 44 px', r[0] <= 2 and r[1] <= 24 and r[2] >= 44, r)
        x = await pg.evaluate(SERIT)
        check('düğmenin arkası boydan boya sayfa renginde: hiçbir satırın kararını kapatmaz', SERIT_TAMAM(x), x)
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

        # ---- B2) açılan markadan geri: kategoriye ya da sonuçlara, dokunulan yere
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('[data-cat=ekmek]').click()"); await pg.wait_for_timeout(400)
        L1 = await adim(pg)
        satir = pg.locator('main .brow[data-ob]').nth(12)
        await satir.scroll_into_view_if_needed(); await pg.wait_for_timeout(200)
        y0 = await pg.evaluate('scrollY'); ad = await satir.get_attribute('data-ob')
        await satir.click(); await pg.wait_for_timeout(300)
        acik = lambda: pg.evaluate("[...document.querySelectorAll('.brow[aria-expanded=true]')].map(b => b.dataset.ob)")
        check('kategoride markaya dokununca satır yerinde açılır', await acik() == [ad] and abs(await pg.evaluate('scrollY') - y0) <= 2 and y0 > 100, (y0, await pg.evaluate('scrollY')))
        check('açılan satır geçmişe bir adım; odak satırda', await adim(pg) == L1 + 1 and await pg.evaluate("document.activeElement.dataset.ob") == ad, await adim(pg))
        satir2 = pg.locator('main .brow[data-ob]').nth(13); ad2 = await satir2.get_attribute('data-ob')
        ust = lambda k: pg.evaluate("k => Math.round(document.querySelector(`[data-ob=\"${k}\"]`).getBoundingClientRect().top)", k)
        await satir2.scroll_into_view_if_needed(); u2 = await ust(ad2)
        await satir2.click(); await pg.wait_for_timeout(300)
        check('ikinci satır aynı adıma yazılır', await adim(pg) == L1 + 1 and set(await acik()) == {ad, ad2})
        await geri(pg)
        check('geri: ana sayfa değil, aynı kategori, dokunulan satır yerinde; satırlar kapalı', await pg.evaluate("location.hash") == '#k-ekmek' and await acik() == [] and abs(await ust(ad2) - u2) <= 2, (await pg.evaluate('[location.hash, scrollY]'), await ust(ad2), u2))
        await ileri(pg)
        check('ileri: açık satırlar geri gelir, aynı yerde', set(await acik()) == {ad, ad2} and abs(await ust(ad2) - u2) <= 2, (await acik(), await ust(ad2), u2))
        await pg.locator(f'.brow[data-ob="{ad2}"]').click(); await pg.wait_for_timeout(250)
        await pg.locator(f'.brow[data-ob="{ad}"]').scroll_into_view_if_needed(); u1 = await ust(ad)
        await pg.locator(f'.brow[data-ob="{ad}"]').click(); await pg.wait_for_timeout(400)
        check('hepsi elle kapatılınca o adım da kalkar, satır yerinde', await acik() == [] and not (await durum(pg)).get('ac') and abs(await ust(ad) - u1) <= 2, (await durum(pg), await ust(ad), u1))
        # uzaktaki iki satır: geri gelince ilk açılanın değil, son dokunulanın yerinde
        await pg.evaluate('scrollTo(0, 0)'); await pg.locator('main .brow[data-ob]').nth(1).click(); await pg.wait_for_timeout(250)
        uzak = pg.locator('main .brow[data-ob]').nth(await pg.locator('main .brow[data-ob]').count() - 4); ad3 = await uzak.get_attribute('data-ob')
        await pg.evaluate("k => { const r = document.querySelector(`[data-ob=\"${k}\"]`).getBoundingClientRect(); scrollBy(0, r.top - 400); }", ad3); await pg.wait_for_timeout(200)
        u3 = await ust(ad3); await uzak.click(); await pg.wait_for_timeout(250); await geri(pg)
        check('iki marka açıldıysa geri, son dokunulan satıra döner', await acik() == [] and abs(await ust(ad3) - u3) <= 2 and await pg.evaluate('scrollY') > 500, (await ust(ad3), u3, await pg.evaluate('scrollY')))
        # sekme değişince açık satır unutulur: kapalı gelir, boşa giden geri adımı oluşmaz
        await pg.evaluate('scrollTo(0, 0)'); await pg.locator('main .brow[data-ob]').nth(1).click(); await pg.wait_for_timeout(250)
        await pg.click('[data-dom=ilac]'); await pg.wait_for_timeout(250); await pg.click('[data-dom=gida]'); await pg.wait_for_timeout(250)
        await pg.evaluate("document.querySelector('[data-cat=ekmek]').click()"); await pg.wait_for_timeout(400)
        check('sekme değiştirip dönünce satırlar kapalı', await acik() == [], await acik())
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.evaluate("document.querySelector('[data-cat=ekmek]').click()"); await pg.wait_for_timeout(400)
        await geri(pg)
        check('ikinci geri: ana sayfa', await ana_mi(pg))
        await pg.evaluate("document.querySelector('[data-cat=ekmek]').click()"); await pg.wait_for_timeout(400)
        await pg.locator('main .brow[data-ob]').nth(2).click(); await pg.wait_for_timeout(300)
        await pg.click('main .back'); await pg.wait_for_timeout(400)
        check('satır açıkken "Tüm kategoriler" tek dokunuşla kategorilere döner', await ana_mi(pg), await pg.evaluate('location.hash'))
        await pg.evaluate("document.querySelector('[data-cat=ekmek]').click()"); await pg.wait_for_timeout(400)
        await pg.locator('main .brow[data-ob]').nth(2).click(); await pg.wait_for_timeout(300)
        ad = (await acik())[0]
        await pg.reload(); await pg.wait_for_selector('main h2'); await pg.wait_for_timeout(500)
        check('sayfa yenilenince açık satır korunur', await acik() == [ad], await acik())
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        check('satır açıkken ← doğrudan ana sayfa', await ana_mi(pg))
        # sonuçlardan marka: "Ürün adında geçenler" ya da "Marka mı arıyordunuz?"
        await ara(pg, 'sade'); await bitti(pg)
        m = pg.locator('main [data-q]').last
        await m.scroll_into_view_if_needed(); await pg.wait_for_timeout(200)
        y0 = await pg.evaluate('scrollY'); q1 = await m.get_attribute('data-q'); L1 = await adim(pg)
        await m.click(); await pg.wait_for_timeout(400)
        check('sonuçlardan marka açılır: yeni adım, sayfanın başından', await pg.input_value('#q') == q1 and await adim(pg) == L1 + 1 and await pg.evaluate('scrollY') == 0, (q1, await pg.input_value('#q')))
        await geri(pg)
        check('geri: ana sayfa değil, önceki sonuçlar aynı yerde', await pg.input_value('#q') == 'sade' and await pg.locator('main [data-q]').count() > 0 and abs(await pg.evaluate('scrollY') - y0) <= 2, (await pg.input_value('#q'), await pg.evaluate('scrollY'), y0))
        await geri(pg)
        check('bir daha geri: ana sayfa', await ana_mi(pg))
        await ara(pg, 'sade'); await bitti(pg); await pg.locator('main [data-q]').last.click(); await pg.wait_for_timeout(400)
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        check('← iki aramayı birden kapatır', await ana_mi(pg) and not (await durum(pg)).get('d'), await durum(pg))
        await ara(pg, 'sade'); await bitti(pg); await pg.locator('main [data-q]').last.click(); await pg.wait_for_timeout(400)
        await pg.click('#clear'); await pg.wait_for_timeout(500)
        check('× da iki aramayı birden kapatır: ana sayfanın kendi adımında', await ana_mi(pg) and not (await durum(pg)).get('d'), await durum(pg))
        # önceki sonuçsuz arama unutulur: sonra açılan markadan geri yine sonuçlara döner
        await ara(pg, 'qqqxyz'); await bitti(pg); await ara(pg, 'bal'); await bitti(pg)
        await pg.locator('main [data-q]').first.click(); await pg.wait_for_timeout(400); await geri(pg)
        check('sonuçsuz bir aramanın ardından da geri, sonuçlara döner', await pg.input_value('#q') == 'bal', await pg.input_value('#q'))
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        # aşağıdayken yazılan aramanın cevabı baştan görünür; geri gelince ana sayfa kaldığı yerde
        await pg.evaluate('scrollTo(0, 700)'); await pg.wait_for_timeout(200); await ara(pg, 'sade')
        check('sayfa aşağıdayken yazılan arama sonucu baştan gösterir', await pg.evaluate('scrollY') == 0, await pg.evaluate('scrollY'))
        await pg.evaluate('scrollTo(0, 300)'); await pg.evaluate("document.querySelector('#q').dispatchEvent(new Event('input'))"); await pg.wait_for_timeout(300)
        check('yazı değişmeden gelen klavye haberi sayfayı oynatmaz', await pg.evaluate('scrollY') == 300, await pg.evaluate('scrollY'))
        await geri(pg)
        check('geri: ana sayfa, kaldığı yerde', await ana_mi(pg) and abs(await pg.evaluate('scrollY') - 700) <= 1, await pg.evaluate('scrollY'))
        await pg.evaluate('scrollTo(0, 0)'); await ara(pg, 'sade')
        await pg.reload(); await pg.wait_for_selector('main [data-q]'); await pg.wait_for_timeout(300)
        check('sayfa yenilenince arama yerinde kalır', await pg.input_value('#q') == 'sade')
        await geri(pg)
        check('yenilenen aramadan geri: ana sayfa', await ana_mi(pg), await pg.input_value('#q'))
        # ürün aramasından Mekânlar'a geçilip geri dönülünce ürün sonuçları
        await ara(pg, 'mantı'); await bitti(pg); n = await pg.locator('[data-mq]').count()
        if n:
            await pg.click('[data-mq]'); await pg.wait_for_timeout(400)
            m1 = await pg.locator('.vn').count(); await geri(pg)
            check('Mekânlar sekmesinden geri: Gıda sekmesindeki sonuçlar', m1 > 0 and await pg.input_value('#q') == 'mantı' and await pg.locator('#tabs [data-dom=gida][aria-pressed=true]').count() == 1, (m1, await pg.input_value('#q'), await pg.locator('#tabs').inner_html()))
            await pg.click('[data-mq]'); await pg.wait_for_timeout(400); await bitti(pg); await pg.click('#yeni'); await pg.wait_for_timeout(500)
            check('Mekânlar sekmesinden "Yeni arama": ürünlerin sekmesine döner', await pg.locator('#tabs [data-dom=gida][aria-pressed=true]').count() == 1 and not (await durum(pg)).get('d'), await durum(pg))
        check('mekân bağlantılı bir ürün araması denendi', n == 1, n)
        # sonuçlarda marka açıkken sekme değişirse o adım da kapanır: geri boşa gitmez
        await ara(pg, 'pinar'); await bitti(pg); await pg.locator('main [data-brand]').first.click(); await pg.wait_for_timeout(300)
        d1 = (await durum(pg)).get('d')
        await pg.click('[data-dom=ilac]'); await pg.wait_for_timeout(500)
        check('açık marka varken sekme: sekme değişir, marka adımı kapanır', await pg.locator('#tabs [data-dom=ilac][aria-pressed=true]').count() == 1 and (await durum(pg)).get('d') == d1 - 1 and await pg.input_value('#q') == 'pinar', (await durum(pg), d1))
        await pg.click('[data-dom=gida]'); await pg.wait_for_timeout(300); await geri(pg)
        check('ardından geri: ana sayfa', await ana_mi(pg), await pg.input_value('#q'))
        # sonucu olmayan arama (yazım hatası) geri dönülecek yer değildir
        await ara(pg, 'pinnarr'); await bitti(pg)
        if await pg.locator('main [data-q]').count():
            await pg.locator('main [data-q]').first.click(); await pg.wait_for_timeout(400)
            await geri(pg)
            check('yazım hatasından öneriye dokunulduysa geri doğrudan ana sayfa', await ana_mi(pg), await pg.input_value('#q'))
        await ara(pg, 'pinar')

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

        # ---- C2) kaydırırken düğme yerinde ve aynı boyda; şerit yalnız düğmeyle birlikte
        await pg.evaluate('document.activeElement.blur()')
        await pg.evaluate('scrollTo(0, 500)'); await pg.wait_for_timeout(300)
        k = await pg.evaluate("""async () => { const b = document.querySelector('#yeni'), olc = () => { const r = b.getBoundingClientRect(); return [r.left, r.top, r.width].map(Math.round).join(); }, ilk = olc(), t0 = performance.now(); let n = 0;
          await new Promise(r => { const f = () => { scrollBy(0, 28); if (olc() !== ilk) n++; performance.now() - t0 < 600 ? requestAnimationFrame(f) : r(); }; requestAnimationFrame(f); }); return n; }""")
        check('kaydırırken "Yeni arama" yerinden oynamıyor, boyu değişmiyor', k == 0, k)
        await pg.evaluate('scrollTo(0, 0)'); await pg.wait_for_timeout(300)
        check('ana sayfanın başında şerit de yok', (await pg.evaluate("getComputedStyle(document.body, '::after').content")) in ('none', 'normal'))
        j = await pg.evaluate("[[true, false], [false, true], [true, false]].map(h => { ustKenar(h.map(x => ({isIntersecting: x}))); return document.body.classList.contains('asagi'); })")
        check('sıçramada birlikte gelen haberlerin sonuncusu geçerlidir ("Yeni arama" kaybolmaz)', j == [True, False, True], j)
        await pg.evaluate('ustKenar([{isIntersecting: true}])'); await pg.wait_for_timeout(200)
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
        x = await pg.evaluate(SERIT)
        check('uygulamaya dönünce de şerit yerinde', SERIT_TAMAM(x), x)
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
