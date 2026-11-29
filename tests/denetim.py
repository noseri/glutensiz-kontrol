#!/usr/bin/env python3
"""Kapsamlı arayüz denetimi: bütün ekranları ve durumları gezer, bulguları yazdırır.
CI'da çalışmaz (karar vermez, rapor üretir); elle:  bash tests/calistir.sh denetim
Bakılanlar: erişilebilirlik (axe, başlıklar, odak dönüşü, klavye), dokunma alanı (etkin alan ≥ 44 px),
taşma ve kesilen metin, dar ekranda akış (320/280 px), yatay telefon, hız (gerçek listeyle), sayfa kayması,
dosya boyutları, aramanın Türkçe harf ve yazım hatası davranışı. Ayrıntı GK_DENETIM (JSON) dosyasına,
ekran görüntüleri GK_EKRAN klasörüne yazılır."""
import asyncio, gzip, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import U, A, API, DLG, tarayici, telefon, ara, axe, ekran

KOK = os.environ.get('GK_KOK', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GERCEK = 'http://localhost:8767/index.html?api=' + API
B = {}

def yaz(bolum, kayit):
    B.setdefault(bolum, []).append(kayit)

# ---- sayfada çalışan ölçümler
HEDEF = """async () => {
  const sec = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [tabindex]:not([tabindex="-1"])';
  const gor = e => e.checkVisibility({visibilityProperty: true, opacityProperty: true});
  const imza = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ([...e.classList].length ? '.' + [...e.classList].sort().join('.') : '') + (Object.keys(e.dataset).length ? '[' + Object.keys(e.dataset).sort().join(',') + ']' : '');
  const kok = document.querySelector('dialog[open]') || document, kume = new Map();
  for (const e of kok.querySelectorAll(sec)){
    if (!gor(e) || (e.tagName === 'A' && e.closest('p'))) continue;   // satır içi bağlantı: WCAG istisnası
    const k = imza(e); if (!kume.has(k)) kume.set(k, []); if (kume.get(k).length < 2) kume.get(k).push(e);
  }
  const ic = (e, x, y) => { const h = document.elementFromPoint(x, y); return !!h && (h === e || e.contains(h) || (h.htmlFor && document.getElementById(h.htmlFor) === e) || (h.tagName === 'LABEL' && h.contains(e))); };
  const out = [];
  for (const [k, l] of kume) for (const e of l){
    e.scrollIntoView({block: 'center', inline: 'nearest'}); await new Promise(r => requestAnimationFrame(r));
    const r = e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    if (!ic(e, cx, cy)){ const h = document.elementFromPoint(cx, cy); out.push({k, ortulu: h ? h.tagName.toLowerCase() + (h.id ? '#' + h.id : '') + '.' + h.className : null}); continue; }
    let a = 0, b = 0, c = 0, d = 0;
    while (a < 40 && ic(e, cx - a - 1, cy)) a++; while (b < 40 && ic(e, cx + b + 1, cy)) b++;
    while (c < 40 && ic(e, cx, cy - c - 1)) c++; while (d < 40 && ic(e, cx, cy + d + 1)) d++;
    const w = a + b + 1, h = c + d + 1;
    if (w < 44 || h < 44) out.push({k, kutu: [Math.round(r.width), Math.round(r.height)], etkin: [w, h], ad: (e.getAttribute('aria-label') || e.innerText || e.value || '').trim().slice(0, 28)});
  }
  scrollTo(0, 0);
  return out;
}"""
TASMA = """() => {
  const r = {sayfa: document.documentElement.scrollWidth - innerWidth, tasan: [], kesik: []};
  const ad = e => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '');
  for (const e of document.querySelectorAll('body *')){
    if (!e.checkVisibility({visibilityProperty: true}) || e.closest('svg')) continue;
    if (e.closest('dialog') && !e.closest('dialog[open]')) continue;
    if (e.scrollWidth <= e.clientWidth + 1 || !e.clientWidth) continue;
    const cs = getComputedStyle(e);
    if (cs.textOverflow === 'ellipsis' || (cs.webkitLineClamp && cs.webkitLineClamp !== 'none')) r.kesik.push(ad(e) + ' «' + e.textContent.trim().slice(0, 40) + '»');
    else if (cs.overflowX === 'visible') r.tasan.push(ad(e) + ' +' + (e.scrollWidth - e.clientWidth) + 'px «' + e.textContent.trim().slice(0, 30) + '»');
  }
  return r;
}"""
BASLIK = """() => ({
  baslik: [...document.querySelectorAll('h1,h2,h3,h4')].filter(h => h.checkVisibility()).map(h => h.tagName + ' ' + h.textContent.trim().slice(0, 34)),
  bolge: ['header', 'main', 'footer', '[role=search]', 'nav'].filter(s => document.querySelector(s)),
  canli: [...document.querySelectorAll('[aria-live],[role=status],[role=alert]')].map(e => (e.id || e.className) + ':' + (e.getAttribute('aria-live') || e.getAttribute('role'))),
  dil: document.documentElement.lang, title: document.title})"""
AXE = """(s) => axe.run(s ? document.querySelector(s) : document, {runOnly: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']})
  .then(r => ({ihlal: r.violations.map(v => ({id: v.id, etki: v.impact, n: v.nodes.length, ornek: v.nodes.slice(0, 3).map(n => n.target.join(' ') + ' — ' + (n.failureSummary || '').split('\\n').slice(1, 2).join(''))})),
              belirsiz: r.incomplete.filter(v => v.id === 'color-contrast').map(v => v.nodes.length)[0] || 0}))"""

async def axe_tara(pg, ad, s=None):
    await pg.evaluate(axe())
    r = await pg.evaluate(AXE, s)
    for v in r['ihlal']:
        yaz('erisilebilirlik', {'ekran': ad, **v})
    if r['belirsiz']:
        yaz('kontrast_belirsiz', {'ekran': ad, 'n': r['belirsiz']})

async def tara(pg, ad, s=None, hedef=True):
    """Bir ekranın bütün otomatik denetimleri."""
    await axe_tara(pg, ad, s)
    if hedef:
        for x in await pg.evaluate(HEDEF):
            yaz('dokunma', {'ekran': ad, **x})
    t = await pg.evaluate(TASMA)
    if t['sayfa'] > 0: yaz('yatay_kayma', {'ekran': ad, 'px': t['sayfa']})
    for x in t['tasan']: yaz('tasma', {'ekran': ad, 'oge': x})
    for x in t['kesik']: yaz('kesik_metin', {'ekran': ad, 'oge': x})
    await ekran(pg, 'denetim_' + ad.replace(' ', '_').replace('/', '-').replace('·', ''))

async def odak_donusu(pg, ad, tetik, kapat='Escape'):
    """Pencere açılınca odak içinde mi, kapanınca tetikleyen öğeye dönüyor mu?"""
    await pg.locator(tetik).first.click(); await pg.wait_for_selector('dialog[open]'); await pg.wait_for_timeout(450)
    ici = await pg.evaluate("(() => { const a = document.activeElement; return [!!a.closest('dialog[open]'), a.tagName.toLowerCase() + (a.id ? '#' + a.id : '') + (a.name ? '[' + a.name + ']' : '')]; })()")
    if kapat == 'Escape': await pg.keyboard.press('Escape')
    else: await pg.click('dialog[open] ' + kapat)
    await pg.wait_for_timeout(400)
    sonra = await pg.evaluate("""t => { const a = document.activeElement, e = document.querySelector(t);
      return [a === document.body ? 'body' : a.tagName.toLowerCase() + (a.id ? '#' + a.id : '') + '.' + a.className, !!e && (a === e || e.contains(a) || a.contains(e))]; }""", tetik)
    yaz('odak', {'pencere': ad, 'acilinca_icinde': ici[0], 'ilk_odak': ici[1], 'kapaninca': sonra[0], 'tetige_dondu': sonra[1], 'kapatma': kapat})

async def klavye(pg, ad, n=14):
    await pg.evaluate('scrollTo(0,0); document.activeElement && document.activeElement.blur()')
    duraklar = []
    for _ in range(n):
        await pg.keyboard.press('Tab'); await pg.wait_for_timeout(60)
        duraklar.append(await pg.evaluate("""(() => { const a = document.activeElement, cs = getComputedStyle(a);
          const iz = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none' || !!a.closest('.search:focus-within, .li:has(.tpk:focus-visible), .us-it:has(.tpk:focus-visible)');
          return (a.id ? '#' + a.id : a.tagName.toLowerCase() + '.' + (a.className || '').toString().split(' ')[0]) + ' «' + (a.getAttribute('aria-label') || a.innerText || a.placeholder || '').trim().slice(0, 18) + '»' + (iz ? '' : ' [odak izi YOK]'); })()"""))
    yaz('klavye', {'ekran': ad, 'sira': duraklar})

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        # ===== 1) şifresiz telefon, açık tema: bütün ekranlar
        pg = await telefon(b)
        yaz('yapi', {'ekran': 'ana sayfa', **await pg.evaluate(BASLIK)})
        await tara(pg, 'ana sayfa')
        await klavye(pg, 'ana sayfa')
        for d in ('ilac', 'kozmetik', 'takviye'):
            await pg.click(f'.tab[data-dom={d}]'); await pg.wait_for_timeout(250)
            await tara(pg, 'ana sayfa · ' + d, hedef=False)
        await pg.click('.tab[data-dom=gida]'); await pg.wait_for_timeout(250)
        await pg.evaluate("document.querySelectorAll('main details').forEach(d => d.open = true)"); await pg.wait_for_timeout(200)
        await tara(pg, 'ana sayfa · bölümler açık')
        for q in ('pinar', 'ülker', 'zzqxw', 'un'):
            await ara(pg, q); await pg.press('#q', 'Enter'); await pg.wait_for_timeout(250)
            await tara(pg, 'arama ' + q)
            yaz('yapi', {'ekran': 'arama ' + q, **await pg.evaluate(BASLIK)})
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await pg.locator('main .grid .cat').nth(1).click(); await pg.wait_for_timeout(400)
        await tara(pg, 'kategori')
        yaz('yapi', {'ekran': 'kategori', **await pg.evaluate(BASLIK)})
        await pg.click('#geri'); await pg.wait_for_timeout(400)
        await odak_donusu(pg, 'giriş', '[data-giris]')
        await pg.click('[data-giris]'); await pg.wait_for_selector('dialog[open]'); await pg.wait_for_timeout(400)
        await tara(pg, 'giriş penceresi', 'dialog[open]')
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        # dar ekran ve büyük yazı (%200 büyütme ≈ 195 px genişlik); yatay telefon
        for w, h, ad in ((320, 640, '320px'), (280, 653, '280px'), (195, 422, 'yazı %200')):
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(250)
            for q in (None, 'pinar'):
                if q: await ara(pg, q); await pg.press('#q', 'Enter'); await pg.wait_for_timeout(250)
                t = await pg.evaluate(TASMA)
                yaz('akis', {'ekran': ad + (' arama' if q else ' ana sayfa'), 'yatay_kayma': t['sayfa'], 'tasan': t['tasan'][:6], 'kesik': len(t['kesik'])})
                await ekran(pg, 'denetim_akis_' + ad.replace(' ', '_').replace('%', '') + ('_arama' if q else ''))
            await pg.click('#geri'); await pg.wait_for_timeout(300)
        await pg.set_viewport_size({'width': 844, 'height': 390}); await pg.wait_for_timeout(300)
        await ara(pg, 'pinar'); await pg.press('#q', 'Enter'); await pg.evaluate('scrollTo(0, 400)'); await pg.wait_for_timeout(500)
        yy = await pg.evaluate("(() => { const b = document.querySelector('#bar').getBoundingClientRect(), y = document.querySelector('#yeni').getBoundingClientRect(); return {cubuk: Math.round(b.height), ekran: innerHeight, oran: Math.round(b.height / innerHeight * 100), dugme: Math.round(y.height)}; })()")
        yaz('yatay_telefon', yy)
        await ekran(pg, 'denetim_yatay')
        await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.click('#geri'); await pg.wait_for_timeout(300)
        await pg.context.close()

        # ===== 2) koyu tema ve yüksek kontrast: ana ekranlar
        for sema, kontrast in (('dark', 'no-preference'), ('light', 'more'), ('dark', 'more')):
            pd = await telefon(b, scheme=sema)
            await pd.emulate_media(contrast=kontrast)
            et = sema + (' kontrast' if kontrast == 'more' else '')
            await axe_tara(pd, et + ' · ana sayfa')
            await ara(pd, 'pinar'); await pd.press('#q', 'Enter'); await pd.wait_for_timeout(250)
            await axe_tara(pd, et + ' · arama')
            await pd.click('#geri'); await pd.wait_for_timeout(300)
            await pd.click('[data-giris]'); await pd.wait_for_selector('dialog[open]'); await pd.wait_for_timeout(400)
            await axe_tara(pd, et + ' · giriş', 'dialog[open]')
            await ekran(pd, 'denetim_' + et.replace(' ', '_') + '_giris')
            await pd.context.close()

        # ===== 3) şifreli telefon: kişisel ekranlar ve pencereler
        a = await telefon(b, A, 'mayildiz')
        yaz('yapi', {'ekran': 'şifreli ana sayfa', **await pa_baslik(a)})
        await tara(a, 'şifreli ana sayfa')
        await ara(a, 'eti'); await a.press('#q', 'Enter'); await a.wait_for_timeout(300)
        await tara(a, 'şifreli arama eti')
        await odak_donusu(a, 'tepki (ürün satırı)', '.li[data-ln] .tx')
        await odak_donusu(a, 'tepki · Vazgeç', '.li[data-ln] .tx', '[data-kapat]')
        await a.locator('.li[data-ln] .tx').first.click(); await a.wait_for_selector(DLG + '[open]'); await a.wait_for_timeout(400)
        await tara(a, 'tepki penceresi', DLG + '[open]')
        await a.click(DLG + ' .tpb[data-v=yeni]'); await a.wait_for_timeout(300)
        await tara(a, 'tepki · bize dokundu formu', DLG + '[open]')
        await a.click(DLG + ' [data-kapat]'); await a.wait_for_timeout(300)
        await a.click('#geri'); await a.wait_for_timeout(400)
        await odak_donusu(a, 'ekle', 'article.v-us .addb')
        await a.click('article.v-us .addb'); await a.wait_for_selector('dialog[open]'); await a.wait_for_timeout(400)
        await tara(a, 'ekle penceresi', 'dialog[open]')
        await a.click('dialog[open] [data-kapat]'); await a.wait_for_timeout(300)
        if await a.locator('[data-duzelt]').count():
            await odak_donusu(a, 'düzelt', '[data-duzelt]')
            await a.locator('[data-duzelt]').first.click(); await a.wait_for_selector('dialog[open]'); await a.wait_for_timeout(400)
            await tara(a, 'düzelt penceresi', 'dialog[open]')
            await a.click('dialog[open] [data-kapat]'); await a.wait_for_timeout(300)
        if await a.locator('.us-it[data-us]').count():
            await odak_donusu(a, 'tepki (bizim liste satırı)', '.us-it[data-us] .us-t')
        await klavye(a, 'şifreli ana sayfa', 18)
        yaz('sayfa_hatasi', {'sifresiz/sifreli': a.errs})
        await a.context.close()

        # ===== 4) hız: gerçek listeyle, ilk açılış ve aramada her harf (4 kat yavaş işlemciyle de)
        for yavas in (1, 4):
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
            ph = await ctx.new_page()
            await ph.add_init_script("""window.__cls = 0; window.__uzun = [];
              new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({type: 'layout-shift', buffered: true});
              new PerformanceObserver(l => { for (const e of l.getEntries()) window.__uzun.push(Math.round(e.duration)); }).observe({type: 'longtask', buffered: true});""")
            if yavas > 1:
                cdp = await ctx.new_cdp_session(ph); await cdp.send('Emulation.setCPUThrottlingRate', {'rate': yavas})
            t0 = time.time(); await ph.goto(GERCEK); await ph.wait_for_selector('main .grid', timeout=60000); hazir = round((time.time() - t0) * 1000)
            await ph.wait_for_timeout(800)
            olc = {}
            for q in ('p', 'pi', 'pin', 'pina', 'pinar', 'ç', 'gl', 'ülker', 'eti kurabiye'):
                olc[q] = round(await ph.evaluate("q => { const t = performance.now(); qi.value = q; st.q = q; st.open.clear(); results(q); out.offsetHeight; return performance.now() - t; }", q), 1)
            m = await ph.evaluate("(() => ({cls: Math.round(window.__cls * 1000) / 1000, uzun: window.__uzun, kartlar: D ? D.lines.length : null}))()")
            yaz('hiz', {'islemci': f'{yavas}x yavaş' if yavas > 1 else 'normal', 'acilis_ms': hazir, 'arama_ms': olc, **m})
            await ctx.close()
        boy = {}
        for f in ('data.json', 'index.html', 'app.css', 'sw.js', 'reports.json'):
            ham = open(os.path.join(KOK, 'site', f), 'rb').read(); boy[f] = [len(ham) // 1024, len(gzip.compress(ham)) // 1024]
        js = b''.join(open(os.path.join(KOK, 'site', 'js', f), 'rb').read() for f in sorted(os.listdir(os.path.join(KOK, 'site', 'js'))))
        boy['js/*'] = [len(js) // 1024, len(gzip.compress(js)) // 1024]
        yaz('boyut_kb_ham_gzip', boy)

        # ===== 5) arama kalitesi (gerçek liste)
        pq = await (await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')).new_page()
        await pq.goto(GERCEK); await pq.wait_for_selector('main .grid', timeout=60000)
        gruplar = [['pinar', 'pınar', 'PINAR', 'Pınar', 'PİNAR'], ['ulker', 'ülker', 'ÜLKER'], ['cikolata', 'çikolata', 'ÇİKOLATA'],
                   ['sut', 'süt'], ['schar', 'schär', 'Schär'], ['nestle', 'nestlé'], ['pnar', 'pınr', 'ülkr', 'cikolta', 'makrna'],
                   ['pinar ayran', 'eti kurabiye', 'glutensiz eti', 'eti glutensiz'], ['500 g', 'un', 'm']]
        for g in gruplar:
            for q in g:
                r = await pq.evaluate("""q => { qi.value = q; st.q = q; st.open.clear(); results(q);
                  const k = [...document.querySelectorAll('article.card')]; return {kart: k.length, ilk: k.slice(0, 3).map(x => (x.querySelector('.vt') || x).textContent.trim().slice(0, 22)),
                  bos: !!document.querySelector('main .empty'), oneri: [...document.querySelectorAll('main .sugg .sg')].map(x => x.textContent.trim()).slice(0, 4),
                  ozet: (document.querySelector('main .sec') || {textContent: ''}).textContent.trim().slice(0, 40)}; }""", q)
                yaz('arama_kalitesi', {'q': q, **r})
        await pq.context.close()
        await b.close()

    yol = os.environ.get('GK_DENETIM', '/tmp/denetim.json')
    json.dump(B, open(yol, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in B.items():
        print(f'\n## {k} ({len(v)})')
        for x in v[:60]: print('  ', json.dumps(x, ensure_ascii=False)[:400])
    print('\nAyrıntı:', yol)

async def pa_baslik(pg): return await pg.evaluate(BASLIK)

asyncio.run(main())
