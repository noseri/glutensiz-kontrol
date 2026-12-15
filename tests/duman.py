#!/usr/bin/env python3
"""Duman testi: gerçek liste (site/data.json) açılıyor ve aranabiliyor mu? Haftalık güncellemeden sonra da çalışır.
Belirli bir ürüne bağlı değildir; yalnızca listenin sağlam olduğunu denetler."""
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import KOK, check, bitir, tarayici

U = os.environ.get('GK_SITE_GERCEK', 'http://localhost:8767') + '/index.html'
d = json.load(open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8'))
L = d['lines']
check('liste biçimi: sürüm ve satırlar', d.get('v', 0) >= 4 and len(L) > 1000, (d.get('v'), len(L)))
check('her satırda kalıcı numara, hepsi farklı', all(isinstance(l.get('u'), int) for l in L) and len({l['u'] for l in L}) == len(L))
check('son verilen numara satırlardakinden küçük değil', d.get('son_u', 0) >= max(l['u'] for l in L))
check('iki listeden de satır var', {'ist', 'ank'} <= {l['s'] for l in L})
if 'chd' in d.get('sources', {}):   # üçüncü dernek (bilgi amaçlı) ve mekânlar
    check('Çölyak Hastaları satırları var, bilgi olarak işaretli', sum(l['s'] == 'chd' for l in L) > 1000 and d['sources']['chd'].get('bilgi') == 1)
    vs = d['extras'].get('mekanlar', [])
    check('mekânlar: üç kaynaktan, İstanbul ve Ankara dolu', len(vs) >= 150 and {'chd', 'ank', 'gn'} <= {k for v in vs for k in v['k']}
          and sum(v['il'] == 'İstanbul' for v in vs) >= 80 and sum(v['il'] == 'Ankara' for v in vs) >= 30, len(vs))
    check('mekânlar: her birinde ad, il ve kimlik; kimlikler farklı', all(v.get('ad') and v.get('il') and v.get('id') for v in vs)
          and len({v['id'] for v in vs}) == len(vs))
    check('mekânlar: her birinde kalıcı numara (notlar buna bağlı), hepsi farklı, son verilenden büyük değil',
          all(isinstance(v.get('n'), int) and v['n'] > 0 for v in vs) and len({v['n'] for v in vs}) == len(vs) and d.get('son_m', 0) >= max(v['n'] for v in vs))
    check('çelişki işaretleri iki yönlü', all(any(l['i'] in L[x].get('x', []) for x in l['x']) for l in L if l.get('x')))
async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(U); await pg.wait_for_selector('.grid', timeout=15000)
        check('ana sayfa açıldı, kategoriler çizildi', await pg.locator('.grid a, .grid button').count() > 10)
        for q in ('ekmek', 'glutensiz', 'cips'):   # kategori adı da olabilir, marka kartı da
            await pg.fill('#q', q); await pg.wait_for_timeout(400)
            # bilgi amaçlı listenin "gluten içerir" uyarısı kırmızı kart olabilir; ama onaylı sonuç da olmalı
            check(f'"{q}" araması sonuç veriyor', await pg.locator('article.card, main h2').count() > 0 and await pg.locator('.v-ok, .v-one, .v-part, .cat, .brow').count() > 0)
        await pg.fill('#q', 'qqqxyzbulunmaz'); await pg.wait_for_timeout(400)
        check('bulunmayan aramada kırmızı kart', await pg.locator('.v-no').count() == 1)
        await pg.fill('#q', ''); await pg.wait_for_timeout(300)
        await pg.click('[data-dom=mekan]'); await pg.wait_for_timeout(400)
        check('Mekânlar sekmesi: İstanbul mekânları ilçe ilçe', await pg.locator('.vn').count() >= 50 and await pg.locator('#out .sec').count() >= 10)
        await pg.fill('#q', 'kadıköy'); await pg.wait_for_timeout(400)
        check('Mekânlar sekmesinde arama ("kadıköy")', await pg.locator('.vn').count() >= 5)
        await pg.fill('#q', ''); await pg.wait_for_timeout(300)
        check('sayfa hatası yok', not errs, errs)
        await b.close()
asyncio.run(main())
bitir()
