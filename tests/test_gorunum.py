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
            check(f'{ad}: dört sekme tek cam kapsülde', await pg.evaluate(CAM, '#tabs') and await pg.locator('#tabs .tab').count() == 4 and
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
            sr = await pg.evaluate("getComputedStyle(document.querySelector('article.card.v-ok')).boxShadow")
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
        await b.close()
    bitir()

asyncio.run(main())
