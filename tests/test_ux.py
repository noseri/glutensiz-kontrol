#!/usr/bin/env python3
"""Arayüz: açılış, sekmeler, son aramalar, renk anahtarı, dokunma alanları, erişilebilirlik (şifresiz telefon)."""
import asyncio, json, os, sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import U, A, KOK, check, bitir, tarayici, ara, axe_ihlal

async def secili(pg): return await pg.locator('.tab[aria-pressed=true]').inner_text()
async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        # A) liste gelmeden önce: sekmeler ve üst bölüm hazır, sonra kayma yok
        async def yavas(route):
            await asyncio.sleep(1.5); await route.continue_()
        await pg.route('**/data.json*', yavas)
        await pg.goto(U, wait_until='domcontentloaded'); await pg.wait_for_timeout(300)
        check('liste gelmeden sekmeler çizili (Mekânlar dahil)', await pg.locator('.tab').count() == 5)
        check('liste gelmeden renk anahtarı çizili (şifresiz: 4 renk)', await pg.locator('details.key .kc:visible').count() == 4)
        y0 = await pg.evaluate("document.querySelector('#q').getBoundingClientRect().top")
        await pg.wait_for_selector('.grid', timeout=10000)
        y1 = await pg.evaluate("document.querySelector('#q').getBoundingClientRect().top")
        check('liste gelince arama kutusu yerinden oynamıyor', abs(y1 - y0) < 1, (y0, y1))
        await pg.unroute('**/data.json*')
        await pg.evaluate("localStorage.removeItem('gk-son'); localStorage.setItem('gk-dom','gida')"); await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(400)
        # D) renk anahtarı
        check('anahtar kapalı başlar, 4 etiket (Bizim listemiz şifresiz görünmez)', not await pg.locator('details.key').get_attribute('open') and await pg.locator('.kc').count() == 4)
        h_key = await pg.evaluate("document.querySelector('details.key').getBoundingClientRect().height")
        check('anahtar ilk ekranda az yer kaplıyor (<140 px)', h_key < 140, h_key)
        await pg.click('details.key summary'); await pg.wait_for_timeout(150)
        check('dokununca açıklama açılıyor', await pg.locator('details.key[open] .lg').count() == 4)
        await pg.click('.tab[data-dom=kozmetik]'); await pg.wait_for_timeout(200); await pg.click('.tab[data-dom=gida]'); await pg.wait_for_timeout(200)
        check('yeniden çizimde açık kalıyor', await pg.locator('details.key[open]').count() == 1)
        # B) sekme geçişi geçici
        await ara(pg, 'parol')
        check('parol → İlaç gösteriliyor + not', await secili(pg) == 'İlaç' and await pg.locator('.moved').count() == 1)
        await pg.click('#clear'); await pg.wait_for_timeout(250)
        check('arama silinince seçilen sekmeye (Gıda) dönülüyor', await secili(pg) == 'Gıda')
        await ara(pg, 'ekmek')
        check('ekmek: gereksiz "sekmesinde yok" notu yok', await pg.locator('.moved').count() == 0 and await secili(pg) == 'Gıda')
        check('otomatik geçiş kalıcı tercihi değiştirmiyor', await pg.evaluate("localStorage.getItem('gk-dom')") == 'gida')
        await ara(pg, 'parol'); await pg.click('.tab[data-dom=gida]'); await pg.wait_for_timeout(250)
        txt = await pg.locator('main').inner_text()
        check('elle Gıda seçilince: kırmızı değil, nötr kart + İlaç düğmesi', 'Gıda listesinde yok' in txt and 'hiçbir listede yok' not in txt and await pg.locator('.sugg [data-dom=ilac]').count() == 1, txt[:200])
        await pg.click('.sugg [data-dom=ilac]'); await pg.wait_for_timeout(250)
        check('İlaç düğmesi sonuçları açıyor', await secili(pg) == 'İlaç' and 'PAROL' in await pg.locator('main').inner_text())
        await pg.click('.tab[data-dom=gida]'); await pg.wait_for_timeout(150)
        # C) son aramalar
        await ara(pg, 'pinar'); await pg.press('#q', 'Enter'); await pg.wait_for_timeout(150)
        await ara(pg, 'sütaş'); await pg.click('#clear'); await pg.wait_for_timeout(250)  # sonucu olan bir arama (sonuçsuzlar yazılmaz)
        chips = await pg.locator('.recent .sg').all_inner_texts()
        check('son aramalar: en yeni başta, yinelenmeden', chips[:3] == ['sütaş', 'pinar', 'parol'], chips)
        await pg.click('.recent .sg >> text=pinar'); await pg.wait_for_timeout(300)
        check('çipe dokununca arama yapılıyor', await pg.input_value('#q') == 'pinar' and await pg.locator('article.card').count() > 0)
        await pg.click('#clear'); await pg.wait_for_timeout(200)
        await pg.click('[data-sonsil]'); await pg.wait_for_timeout(200)
        check('temizle son aramaları siliyor', await pg.locator('.recent').count() == 0)
        # E) sıfır sayılar
        await pg.goto(U + '#k-ekmek'); await pg.wait_for_timeout(400)
        sub = await pg.locator('main h2 + p.small').inner_text()
        check('kategori alt başlığında sıfır yok', ' 0 ' not in (' ' + sub + ' ') and not sub.startswith('0 '), sub)
        await pg.goto(U); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(300)
        # F) yinelenen not
        await ara(pg, 'pinar yogurt')
        hd = await pg.locator('.li .hd').all_inner_texts()
        notes = await pg.locator('.note').all_inner_texts()
        check('Ankara satır başlığı kısaldı', any(h.strip() == 'Ankara · YOĞURT' for h in hd), hd)
        check('not kutusu bir kez duruyor', sum('Üzeri okunmak' in n for n in notes) == 1, notes)
        await pg.click('#clear'); await pg.wait_for_timeout(200)
        # H) dokunma alanı: sekmenin 3 px üstü/altı da sekmeyi seçer
        hit = await pg.evaluate("""() => { const t = document.querySelector('.tab[data-dom=kozmetik]'), r = t.getBoundingClientRect();
          const x = r.left + r.width / 2; return [document.elementFromPoint(x, r.top - 3), document.elementFromPoint(x, r.bottom + 2)].map(e => e && e.closest('.tab') === t); }""")
        check('sekme dokunma alanı ≥ 44 px', all(hit), hit)
        # J) sekmeler sığıyor + ipucu kısa
        for w in (390, 375):
            await pg.set_viewport_size({'width': w, 'height': 844}); await pg.wait_for_timeout(150)
            fit = await pg.evaluate("(() => { const t = document.querySelector('#tabs'); return [t.scrollWidth, t.clientWidth]; })()")
            check(f'{w}px: beş sekme sığıyor', fit[0] <= fit[1], fit)
        # yazı tipi yüklendikten sonra ölç; kutunun iç genişliği kenarlık ve iç boşluk düşülerek hesaplanır
        # (input.clientWidth tarayıcı sürümüne göre iç boşluğu içerebiliyor ya da içermiyor)
        fits = await pg.evaluate("""async () => { const i = document.querySelector('#q'), cs = getComputedStyle(i);
          await document.fonts.load(cs.fontWeight + ' ' + cs.fontSize + ' Manrope', i.placeholder); await document.fonts.ready;
          const c = document.createElement('canvas').getContext('2d'); c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
          const ic = i.getBoundingClientRect().width - ['borderLeftWidth', 'borderRightWidth', 'paddingLeft', 'paddingRight'].reduce((t, k) => t + parseFloat(cs[k]), 0);
          return [Math.round(c.measureText(i.placeholder).width), Math.round(ic)]; }""")
        check('arama ipucu kesilmiyor', fits[0] < fits[1] - 20, fits)
        await pg.set_viewport_size({'width': 390, 'height': 844})
        # K) yazım farkı: kategori adları da önerilir; sonuçsuz arama son aramalara yazılmaz
        await ara(pg, 'makrna'); await pg.press('#q', 'Enter'); await pg.wait_for_timeout(250)
        o = await pg.locator('main .sugg .sg[data-q]').all_inner_texts()
        check('yazım farkında kategori de önerilir ("makrna" → önce Makarna)', o[:2] == ['Makarna', 'Makarna sosu'], o)
        await ara(pg, 'pnar'); await pg.press('#q', 'Enter'); await pg.wait_for_timeout(250)
        o = await pg.locator('main .sugg .sg[data-q]').all_inner_texts()
        check('kısa kategori sözcükleri öneriyi kirletmez ("pnar" → yalnız Pınar)', o == ['Pınar'], o)
        son = await pg.evaluate("JSON.parse(localStorage.getItem('gk-son') || '[]')")
        check('sonuçsuz aramalar son aramalara yazılmaz', 'makrna' not in son and 'pnar' not in son, son)
        await pg.locator('main .sugg .sg[data-q]').first.click(); await pg.wait_for_timeout(300)
        check('öneriye dokununca o arama yapılır', await pg.input_value('#q') == 'Pınar' and await pg.locator('article.card').count() > 0)
        await pg.click('#clear'); await pg.wait_for_timeout(200)
        # I) erişilebilirlik
        for label, setup in [('ana sayfa', None), ('arama', 'pinar yogurt'), ('sonuçsuz arama', 'zzqxw')]:
            if setup: await ara(pg, setup)
            v = await axe_ihlal(pg)
            check('axe ' + label + ': ihlal yok', not v, v)
        await pg.click('#clear'); await pg.wait_for_timeout(200)
        # G) şifre kayıtlı telefonda: Bizim listemiz boş sekmede sade kart
        await pg.evaluate("localStorage.setItem('gk-sifre', %r); localStorage.setItem('gk-ad', 'mayildiz')" % A); await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(700)
        await pg.click('.tab[data-dom=ilac]'); await pg.wait_for_timeout(250)
        card = pg.locator('article.v-us').first
        check('boş sekmede sade kart (önce ekle düğmesi, uzun metin yok)', await card.locator('.us-e').count() == 0 and await card.locator(':scope > .addb').count() == 1, await card.inner_text())
        check('boşken başlıkta 0 yazmıyor', (await pg.locator('.sec', has_text='Bizim listemiz').inner_text()).strip() == 'Bizim listemiz')
        check('şifre kayıtlıyken renk anahtarında 5 renk', await pg.locator('.kc').count() == 5)
        # K) son kontrol 2 haftadan eskiyse (internetsiz kalındıysa ya da kontrol yapılamadıysa) belirgin uyarı
        veri = json.load(open(os.path.join(KOK, 'tests', 'veri', 'data.json'), encoding='utf-8'))
        kt = datetime.fromisoformat(veri['checked'])
        for gun_, eski in ((3, False), (20, True)):
            ctx2 = await b.new_context(viewport={'width': 375, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
            p2 = await ctx2.new_page()
            await p2.clock.set_fixed_time(kt + timedelta(days=gun_))
            await p2.goto(U); await p2.wait_for_selector('.grid'); await p2.wait_for_timeout(300)
            t = await p2.inner_text('#upd'); c = await p2.get_attribute('#upd', 'class')
            if eski:
                sig = await p2.evaluate("(() => { const e = document.querySelector('#upd'); return e.scrollWidth <= e.clientWidth; })()")
                check('20 gün: sarı uyarı, kaç gün olduğu yazıyor, tek satıra sığıyor', 'eski' in c and t.endswith('· 20 gün önce') and sig, (t, c))
                check('uyarının açıklaması (dokununca/üstüne gelince)', 'paketi okuyun' in await p2.get_attribute('#upd', 'title'))
            else:
                check('3 gün: normal görünüm', 'eski' not in c and 'gün önce' not in t, (t, c))
            await ctx2.close()
        check('sayfa hatası yok', not errs, errs)
        await b.close()
    bitir()
asyncio.run(main())
