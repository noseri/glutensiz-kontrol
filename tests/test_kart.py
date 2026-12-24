#!/usr/bin/env python3
"""Aranan ürünün kartı, dernek sayfasından ekrana kadar: 24 Aralık 2026 listelerinin dondurulmuş kopyası derlenir, uygulama o veriyle
açılır, aramalar tek tek yapılır. Beklenen renk ve cümle elle okunan satırlardan yazıldı (tests/veri/kart_beklenen.json); dernek listesi
değişse de bu test değişmez. Kod değişince bir satır düşerse önce iki listenin satırını oku, sonra ya kodu ya beklentiyi düzelt."""
import asyncio, contextlib, gzip, io, json, os, sys, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, 'scripts')); sys.path.insert(0, os.path.join(KOK, 'tests'))
from playwright.async_api import async_playwright
from ortak import check, bitir, tarayici, telefon
from derle import esles
from derle.cikti import build

VERI = os.path.join(KOK, 'tests', 'veri')
RENK = {'ok': 'yeşil', 'sart': 'sarı', 'karisik': 'sarı, karışık', 'part': 'tek liste (ayrı ürünler)', 'one': 'tek liste', 'rd': 'etiketi okunacak', 'haric': 'hariç', 'no': 'kırmızı'}
KART = """q => { st.noAuto = true; st.dom = st.pick = 'gida'; st.q = q; results(q); const e = out.querySelector('article.card'); if (!e) return ['yok', '', ''];
  return [(e.className.match(/v-([a-z]+)/) || [])[1] || 'yok', e.querySelector('.vt').textContent, e.querySelector('.vs').textContent.replace(/\\s+/g, ' ').trim()]; }"""


def derle():
    with gzip.open(os.path.join(VERI, 'esles_sayfa.json.gz'), 'rt', encoding='utf-8') as f:
        d = json.load(f)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(d['esler'], f, ensure_ascii=False)
    esles.ESLER, s = f.name, d['sayfa']
    with contextlib.redirect_stderr(io.StringIO()):
        veri, _ = build({k: [p] for k, p in dict(s, ist_ilac=dict(s['ist_takviye'], content={'rendered': ''})).items()})
    os.unlink(f.name)
    return json.dumps(veri, ensure_ascii=False)


async def main():
    veri, bek = derle(), json.load(open(os.path.join(VERI, 'kart_beklenen.json'), encoding='utf-8'))['aramalar']
    async with async_playwright() as p:
        b = await tarayici(p); pg = await telefon(b)
        await pg.route('**/data.json*', lambda r: r.fulfill(body=veri, content_type='application/json')); await pg.reload(); await pg.wait_for_selector('.grid')
        check('uygulama dondurulmuş listeyle açıldı', await pg.evaluate("LN.length") > 3000 and await pg.evaluate("D.generated") == json.loads(veri)['generated'])
        for q, renk, marka, soz in bek:
            r = await pg.evaluate(KART, q)
            check(f'{q}: {RENK[renk]}' + (f' · “{soz}”' if soz else ''), r[0] == renk and (not marka or r[1] == marka) and (not soz or soz in r[2]), r)
        check('sayfa hatası yok', not pg.errs, pg.errs)
        await b.close()

if __name__ == '__main__':
    asyncio.run(main())
    bitir()
