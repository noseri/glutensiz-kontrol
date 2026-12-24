#!/usr/bin/env python3
"""Görünüm: yüzen kontroller buzlu cam (Liquid Glass gibi), içerik her zaman opak; karar büyük ve kalın
(Material 3 Expressive'in ana öğeyi öne çıkarma fikri); "Kontrastı Artır" açıkken cam opak;
pencere telefonda kenarlardan ayrık yüzer, çerçevesi cam, içi opak."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

CAM = """s => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e);
  return (c.backdropFilter || c.webkitBackdropFilter || '').includes('blur'); }"""
# zeminin saydamlığı (1 = opak)
OPAK = """s => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e).backgroundColor;
  const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(',').map(parseFloat); return p.length > 3 ? p[3] : 1; }"""
BOY = "s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }"
KENAR = "() => getComputedStyle(document.querySelector('#bar'), '::before').opacity"
# dokunulabilir her öğenin etkin alanı (görünmez dokunma uzantıları dahil) en az 44 px mi? (.tpk: klavye için gizli düğme)
HEDEF = """async () => {
  const kok = document.querySelector('dialog[open]') || document, out = [];
  const ic = (e, x, y) => { const h = document.elementFromPoint(x, y); return !!h && (h === e || e.contains(h) || (h.tagName === 'LABEL' && h.contains(e))); };
  for (const e of kok.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, summary')){
    if (!e.checkVisibility({visibilityProperty: true, opacityProperty: true}) || e.classList.contains('tpk') || (e.tagName === 'A' && e.closest('p'))) continue;
    e.scrollIntoView({block: 'center'}); await new Promise(r => requestAnimationFrame(r));
    const r = e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    if (!ic(e, cx, cy)) continue;
    let a = 0, b = 0, c = 0, d = 0;
    while (a < 30 && ic(e, cx - a - 1, cy)) a++; while (b < 30 && ic(e, cx + b + 1, cy)) b++;
    while (c < 30 && ic(e, cx, cy - c - 1)) c++; while (d < 30 && ic(e, cx, cy + d + 1)) d++;
    if (a + b + 1 < 44 || c + d + 1 < 44) out.push((e.id || e.className || e.tagName) + ' ' + (a + b + 1) + '×' + (c + d + 1));
  }
  scrollTo(0, 0); return [...new Set(out)];
}"""

async def bitti(pg):
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(300)

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        for sema in ('light', 'dark'):
            ad = 'açık tema' if sema == 'light' else 'koyu tema'
            pg = await telefon(b, scheme=sema)
            # ---- yüzen kontroller cam
            check(f'{ad}: arama kutusu buzlu cam', await pg.evaluate(CAM, '.search') and await pg.evaluate(OPAK, '.search') < 1)
            check(f'{ad}: beş sekme (Mekânlar dahil) tek cam kapsülde', await pg.evaluate(CAM, '#tabs') and await pg.locator('#tabs .tab').count() == 5 and
                  float((await pg.evaluate("getComputedStyle(document.querySelector('#tabs')).borderTopLeftRadius")).replace('px', '')) >= 20)
            check(f'{ad}: sayfa başındayken çubukta kaydırma kenarı yok', await pg.evaluate(KENAR) == '0')
            await ekran(pg, f'gorunum_ana_{sema}')
            await ara(pg, 'pinar'); await bitti(pg)
            await pg.evaluate('scrollTo(0, 300)'); await pg.wait_for_timeout(500)
            check(f'{ad}: kaydırınca içerik çubuğun altında yumuşakça silinir', await pg.evaluate(KENAR) == '1')
            check(f'{ad}: "Yeni arama" renkli cam', await pg.evaluate(CAM, '#yeni') and await pg.evaluate(OPAK, '#yeni') < 1)
            await pg.evaluate("toast('Deneme')"); await pg.wait_for_timeout(300)
            check(f'{ad}: bildirim renkli cam', await pg.evaluate(CAM, '#toast'))
            # ---- içerik opak, karar öne çıkar
            check(f'{ad}: karar kartı opak ve bulanıksız (okunurluk)', await pg.evaluate(OPAK, 'article.card') == 1 and not await pg.evaluate(CAM, 'article.card'))
            sr = await pg.evaluate("getComputedStyle(document.querySelector('article.card[class*=v-]')).boxShadow")
            check(f'{ad}: kartın solunda kararın renginde şerit', 'inset' in sr and '4px' in sr, sr)
            d, c, m = await pg.evaluate(BOY, 'article.card .verdict .dot'), await pg.evaluate(BOY, 'article.card .chip'), await pg.evaluate(BOY, 'article.card .mk')
            check(f'{ad}: karar simgesi, etiketi ve satır işareti büyük', d == [46, 46] and c[1] == 30 and m == [28, 28], (d, c, m))
            await ekran(pg, f'gorunum_arama_{sema}')
            # ---- pencere: cam çerçeve, içi opak, kenarlardan ayrık
            await pg.click('#geri'); await pg.wait_for_timeout(400)
            await pg.click('[data-giris]'); await pg.wait_for_selector('dialog.sheet[open]'); await pg.wait_for_timeout(500)
            r = await pg.evaluate("(() => { const r = document.querySelector('dialog.sheet[open]').getBoundingClientRect(); return [r.left, innerWidth - r.right, innerHeight - r.bottom]; })()")
            check(f'{ad}: pencere telefonda kenarlardan ayrık yüzer', all(7 <= x <= 12 for x in r), r)
            check(f'{ad}: pencerenin çerçevesi cam, içi opak', await pg.evaluate(CAM, 'dialog.sheet[open]') and await pg.evaluate(OPAK, 'dialog.sheet[open] form') == 1)
            v = await axe_ihlal(pg, 'dialog.sheet[open]')
            check(f'{ad}: pencere erişilebilir', not v, v)
            await ekran(pg, f'gorunum_pencere_{sema}')
            await pg.click('dialog.sheet[open] [data-kapat]'); await pg.wait_for_timeout(300)
            # ---- "Kontrastı Artır": cam yerine opak zemin
            await pg.emulate_media(contrast='more'); await pg.wait_for_timeout(200)
            await ara(pg, 'pinar'); await bitti(pg)
            check(f'{ad}: "Kontrastı Artır" açıkken arama, sekmeler ve "Yeni arama" opak', not await pg.evaluate(CAM, '.search') and
                  await pg.evaluate(OPAK, '.search') == 1 and await pg.evaluate(OPAK, '#tabs') == 1 and await pg.evaluate(OPAK, '#yeni') == 1)
            v = await axe_ihlal(pg)
            check(f'{ad}: "Kontrastı Artır" açıkken erişilebilirlik', not v, v)
            await ekran(pg, f'gorunum_kontrast_{sema}')
            check(f'{ad}: sayfa hatası yok', not pg.errs, pg.errs)
            await pg.context.close()
        # ---- dokunma alanları, başlıklar, dar ekran, yatay telefon (açık tema yeter)
        pg = await telefon(b)
        check('ana sayfada dokunulan her şey en az 44 px', await pg.evaluate(HEDEF) == [], await pg.evaluate(HEDEF))
        check('bölüm başlıkları ekran okuyucuya başlık olarak bildirilir', await pg.locator('main [role=heading][aria-level="2"]').count() >= 2)
        await pg.click('[data-giris]'); await pg.wait_for_selector('dialog.sheet[open]'); await pg.wait_for_timeout(400)
        check('giriş penceresinde dokunulan her şey en az 44 px', await pg.evaluate(HEDEF) == [], await pg.evaluate(HEDEF))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        await ara(pg, 'pinar'); await bitti(pg)
        check('aramada dokunulan her şey en az 44 px', await pg.evaluate(HEDEF) == [], await pg.evaluate(HEDEF))
        check('sonuç kartlarının adı başlık olarak bildirilir', await pg.locator('article.card [role=heading]').count() >= 1)
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.locator('main .grid .cat').nth(1).click(); await pg.wait_for_timeout(400)
        check('kategori sayfasında dokunulan her şey en az 44 px', await pg.evaluate(HEDEF) == [], await pg.evaluate(HEDEF))
        for w in (390, 320):
            await pg.set_viewport_size({'width': w, 'height': 700}); await pg.wait_for_timeout(250)
            t = await pg.evaluate("""(() => [document.documentElement.scrollWidth - innerWidth,
              [...document.querySelectorAll('.brow')].filter(r => [...r.children].some(c => c.getBoundingClientRect().right > r.getBoundingClientRect().right + 1 || c.scrollWidth > c.clientWidth + 1 && getComputedStyle(c).overflowX === 'visible')).length])()""")
            check(f'{w}px: kategori sayfasında marka adı etikete binmiyor, yana kayma yok', t == [0, 0], t)
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.set_viewport_size({'width': 320, 'height': 640}); await pg.wait_for_timeout(250)
        t = await pg.evaluate("""(() => { document.querySelectorAll('main details').forEach(d => d.open = true);
          return [document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll('.src-l a, .kc')].filter(e => e.scrollWidth > e.clientWidth + 1).length]; })()""")
        check('320px: açık bölümlerde taşan kutu yok, yana kayma yok', t == [0, 0], t)
        await ara(pg, 'pinar'); await bitti(pg)
        y = await pg.evaluate("(() => { const b = document.querySelector('#yeni'), r = b.getBoundingClientRect(); return [Math.round(Math.abs(innerWidth - r.left - r.right)), Math.round(r.height), b.scrollWidth - b.clientWidth, Math.round(r.width) < innerWidth]; })()")
        check('çok dar ekranda "Yeni arama" ortada, yazısı sığıyor', y[0] <= 2 and y[1] >= 44 and y[2] <= 0 and y[3] and await pg.get_by_role('button', name='Yeni arama').count() == 1, y)
        await pg.set_viewport_size({'width': 844, 'height': 390}); await pg.wait_for_timeout(250)
        await pg.evaluate('scrollTo(0, 400)'); await pg.wait_for_timeout(400)
        h = await pg.evaluate("Math.round(document.querySelector('#bar').getBoundingClientRect().height / innerHeight * 100)")
        check('telefon yatayken arama ve sekmeler tek satır (ekranın en çok dörtte biri)', h <= 25, h)
        await ekran(pg, 'gorunum_yatay')
        check('sayfa hatası yok (dokunma, dar ekran, yatay)', not pg.errs, pg.errs)
        await pg.context.close()
        await b.close()
    bitir()

asyncio.run(main())
