#!/usr/bin/env python3
"""Hızlı açılış ve çevrimdışı çalışma (service worker): ayrı bir site kopyasında (8766), sabit test verisiyle."""
import asyncio, functools, hashlib, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import KOK, check, bitir, tarayici
KOPYA = os.environ['GK_SW_KOPYA']
shutil.copy(os.environ['GK_SW_VERI'], os.path.join(KOPYA, 'data.json'))  # her çalıştırmada temiz başlangıç
U = 'http://localhost:8766/index.html'
class Pages(http.server.SimpleHTTPRequestHandler):
    """GitHub Pages gibi: her dosyayı tarayıcıya 10 dakika saklatır, değişmediyse 304 der, ?v= dosyayı değiştirmez."""
    def log_message(self, *a): pass
    def do_GET(self):
        yol = self.path.split('?')[0]; yol += 'index.html' if yol.endswith('/') else ''
        with open(self.translate_path(yol), 'rb') as f: g = f.read()
        e = '"' + hashlib.md5(g).hexdigest() + '"'; ayni = self.headers.get('If-None-Match') == e
        self.send_response(304 if ayni else 200); self.send_header('ETag', e); self.send_header('Cache-Control', 'max-age=600')
        if not ayni: self.send_header('Content-Type', self.guess_type(yol)); self.send_header('Content-Length', str(len(g)))
        self.end_headers()
        if not ayni: self.wfile.write(g)

async def yayin(b):
    """Uygulama yayından az önce açılmışsa: tarayıcının sakladığı eski sayfa yeni sürümün betikleriyle karışmamalı."""
    with tempfile.TemporaryDirectory() as t:
        kok = os.path.join(t, 's')
        def yayinla(surum):
            shutil.rmtree(kok, ignore_errors=True); shutil.copytree(os.environ['GK_SW_HAM'], kok); subprocess.run(['bash', os.path.join(KOK, 'scripts', 'surum.sh'), kok, surum], check=True, capture_output=True)
        yayinla('once'); srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Pages, directory=kok)); threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow', is_mobile=True, has_touch=True); errs = []
        async def ac(kurulan=None):   # uygulama açılır; kurulan: bu sürümün service worker'ı yerleşene dek beklenir
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{srv.server_port}/'); await pg.wait_for_timeout(700)   # ana ekrandaki uygulamanın adresi (index.html değil: o, kurulumda zaten tazelenir)
            for _ in range(75):
                if not kurulan or await pg.evaluate("async s => { const k = await caches.keys(), r = await navigator.serviceWorker.getRegistration(); return k.length === 1 && k[0] === 'gk-' + s && !!r && !!r.active && r.active.state === 'activated' && !r.installing && !r.waiting; }", kurulan): break
                await pg.wait_for_timeout(200)
            r = await pg.evaluate("({surum: [...new Set([...document.scripts].map(s => (s.getAttribute('src') || '').split('?v=')[1]).filter(Boolean))], ana: !!document.querySelector('main .grid')})"); await pg.close(); return r
        a = [await ac('once'), await ac()]; yayinla('sonra')
        ilk, ikinci = await ac('sonra'), await ac(); await ctx.set_offline(True); agsiz = await ac()
        check('10 dakika saklatan sunucuda yeni sürüm: ilk açılış tek sürümle, eksiksiz', a == [{'surum': ['once'], 'ana': True}] * 2 and len(ilk['surum']) == 1 and ilk['ana'], (a, ilk))
        check('... ikinci açılış yeni sürümle, eksiksiz (eski sayfa + yeni betik karışmaz)', ikinci == {'surum': ['sonra'], 'ana': True} and not errs, (ikinci, errs))
        check('... internetsiz açılış da yeni sürümle', agsiz == {'surum': ['sonra'], 'ana': True} and not errs, (agsiz, errs))
        await ctx.close(); srv.shutdown()

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow', is_mobile=True, has_touch=True)
        await ctx.add_init_script("""window.__upd = []; document.addEventListener('DOMContentLoaded', () => { const el = document.querySelector('#upd');
          new MutationObserver(() => window.__upd.push(el.textContent)).observe(el, {childList: true, characterData: true, subtree: true}); });""")
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(U); await pg.wait_for_selector('.grid')
        await pg.evaluate("navigator.serviceWorker.ready.then(() => true)")
        await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(800)
        check('service worker sayfayı kontrol ediyor', await pg.evaluate("!!navigator.serviceWorker.controller"))
        keys = await pg.evaluate("caches.keys()")
        check('önbellek bu sürüme özgü (gk-test1)', keys == ['gk-test1'], keys)
        ekler = await pg.evaluate("caches.open('gk-test1').then(c => c.keys()).then(ks => ks.map(r => r.url.split('/').pop()).filter(u => u.includes('?v=')))")
        check('stil ve 10 betik sürümleriyle önbellekte', len(ekler) == 11 and all(u.endswith('?v=test1') for u in ekler), ekler)
        upd0 = await pg.inner_text('#upd')
        check('çevrimiçi: çevrimdışı yazmıyor', 'çevrimdışı' not in upd0, upd0)
        # sunucudaki liste değişiyor
        d = json.load(open(os.path.join(KOPYA, 'data.json'), encoding='utf-8'))
        from datetime import datetime, timedelta, timezone
        bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
        AY = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
        YENI = f'{bugun.day} {AY[bugun.month - 1]} {bugun.year}'
        d['generated'] = bugun.isoformat(); d['checked'] = bugun.isoformat()
        json.dump(d, open(os.path.join(KOPYA, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        await pg.reload(); await pg.wait_for_selector('.grid')
        await pg.wait_for_function("t => document.querySelector('#upd').textContent.includes(t)", arg=YENI, timeout=6000)
        seq = [x for x in await pg.evaluate('window.__upd') if x.strip()]
        check('önce telefondaki liste (eski tarih), sonra yenisi gösterildi', seq and YENI not in seq[0] and YENI in seq[-1], seq)
        check('arka planda yeni liste alınıp sayfa kendiliğinden yenilendi', True)
        tt = await pg.inner_text('#toast')
        check('"Listeler güncellendi" bildirimi', tt.startswith('Listeler güncellendi · ' + YENI), tt)
        # çevrimdışı
        await ctx.set_offline(True)
        t0 = time.time(); await pg.reload(); await pg.wait_for_selector('.grid', timeout=8000); dt = time.time() - t0
        check(f'internetsiz açılış hızlı ({dt:.2f} sn)', dt < 2.5, dt)
        await pg.wait_for_function("document.querySelector('#upd').textContent.includes('çevrimdışı')", timeout=6000)
        check('internetsizken "çevrimdışı" yazıyor', True)
        await pg.fill('#q', 'pinar'); await pg.wait_for_timeout(300)
        check('internetsiz arama çalışıyor', await pg.locator('article.card').count() > 0)
        await ctx.set_offline(False)
        await pg.fill('#q', ''); await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(1500)
        u = await pg.inner_text('#upd')
        check('internet gelince "çevrimdışı" kalkıyor', 'çevrimdışı' not in u, u)
        # yeni sürüm yayınlanıyor: telefon yeni dosyalara karışıksız geçmeli
        shutil.rmtree(KOPYA); shutil.copytree(os.environ['GK_SW_HAM'], KOPYA)
        subprocess.run(['bash', os.path.join(KOK, 'scripts', 'surum.sh'), KOPYA, 'test2'], check=True, capture_output=True)
        await pg.reload(); await pg.wait_for_selector('.grid')
        # Sürüm değişimi bitene dek bekle: yeni service worker etkin, sırada bekleyen yok, eski önbellek silinmiş.
        # (wait_for_function, söz (Promise) döndüren ifadeyi beklemeden doğru sayar; evaluate ise sözü bekler.
        #  Değişim sürerken sayfa yeniden açılırsa test aracına bağlı Chrome'da sayfa asılı kalabiliyor.)
        async def degisim():
            return await pg.evaluate("""async () => { const k = await caches.keys(), r = await navigator.serviceWorker.getRegistration();
              return {onbellek: k, etkin: r && r.active && r.active.state, bekleyen: !!(r && (r.installing || r.waiting))}; }""")
        son = time.time() + 15; g = await degisim()
        while (g['onbellek'] != ['gk-test2'] or g['etkin'] != 'activated' or g['bekleyen']) and time.time() < son:
            await pg.wait_for_timeout(200); g = await degisim()
        check('yeni sürüm kuruldu, eski önbellek silindi (gk-test2)', g == {'onbellek': ['gk-test2'], 'etkin': 'activated', 'bekleyen': False}, g)
        await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(500)
        src = await pg.evaluate("[...document.scripts].map(s => s.getAttribute('src')).filter(Boolean)")
        check('sayfa yeni sürümün betikleriyle açıldı', len(src) == 10 and all(x.endswith('?v=test2') for x in src), src)
        await ctx.set_offline(True)
        await pg.reload(); await pg.wait_for_selector('.grid', timeout=8000)
        src = await pg.evaluate("[...document.scripts].map(s => s.getAttribute('src')).filter(Boolean)")
        await pg.fill('#q', 'pinar'); await pg.wait_for_timeout(300)
        check('yeni sürüm internetsiz de açılıyor ve arıyor', all(x.endswith('?v=test2') for x in src) and await pg.locator('article.card').count() > 0, src)
        await ctx.set_offline(False)
        check('sayfa hatası yok', not errs, errs)
        await ctx.close(); await yayin(b)
        await b.close()
    bitir()
asyncio.run(main())
