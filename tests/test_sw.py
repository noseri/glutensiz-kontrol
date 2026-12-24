#!/usr/bin/env python3
"""Hızlı açılış ve çevrimdışı çalışma (service worker): ayrı bir site kopyasında (8766), sabit test verisiyle."""
import asyncio, hashlib, http.server, json, os, shutil, signal, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import KOK, check, bitir, tarayici
KOPYA = os.environ['GK_SW_KOPYA']
shutil.copy(os.environ['GK_SW_VERI'], os.path.join(KOPYA, 'data.json'))  # her çalıştırmada temiz başlangıç
U = 'http://localhost:8766/index.html'
# ---- sürüm değişimi: test aracı bağlı olmayan Chrome'da
# Playwright bağlıyken Chrome yeni service worker'ı bazen "bekliyor"da bırakıp sayfayı asıyor (GitHub'da yayını üç kez durdurdu); düz Chrome'da
# 338 sürüm değişiminin hiçbirinde sayfa takılmadı. Burada uygulama bir çerçevede açılır, dıştaki sayfa durumunu sunucuya bildirir ve ne
# yapacağını ondan öğrenir. Dış sayfa service worker'ın kapsamı dışındadır: uygulamanın içinden yoklansaydı eski sürüm hiç boş kalmaz,
# yenisi beklerdi (Chrome, eski sürümün işi bitmeden yenisine geçmez).
DIS = """<!doctype html><title>dış sayfa</title><body><script>
const bekle = ms => new Promise(t => setTimeout(t, ms)); let c = null, acilis = 0, no = 0, sonuc = null;
(async () => { for (;; await bekle(100)) try {
  const w = c && c.contentWindow, b = w ? [...w.document.scripts].map(s => s.getAttribute('src')).filter(Boolean) : [], r = await navigator.serviceWorker.getRegistration('/u/');
  const k = await (await fetch('/test', {method: 'POST', body: JSON.stringify({acilis, no, sonuc, hata: (w && w.__hata) || [], ana: !!(w && w.document.querySelector('main .grid')), betik: b.length, surum: [...new Set(b.map(x => x.split('?v=')[1]))],
    onbellek: await caches.keys(), etkin: r && r.active && r.active.state, bekleyen: !!(r && (r.installing || r.waiting))})})).json();
  if (k.ac){ if (c) c.remove(); c = document.createElement('iframe'); c.style.cssText = 'width:390px;height:844px;border:0'; c.src = '/u/'; document.body.append(c); acilis++; }
  if (k.no !== no){ sonuc = await c.contentWindow.eval(k.js); no = k.no; }
} catch (e) {} })();</script>"""
HATA = "<script>window.__hata = []; addEventListener('error', e => __hata.push(e.message)); addEventListener('unhandledrejection', e => __hata.push(String(e.reason)));</script>"
ORTAK = {'kok': '', 'ag': True, 'son': None, 'ac': False, 'no': 0, 'js': ''}

class Pages(http.server.SimpleHTTPRequestHandler):
    """GitHub Pages gibi: her dosyayı tarayıcıya 10 dakika saklatır, değişmediyse 304 der, ?v= dosyayı değiştirmez. Uygulama /u/ altındadır."""
    def log_message(self, *a): pass
    def yaz(self, kod, tur, g=b'', **ek):
        self.send_response(kod); self.send_header('Content-Type', tur); self.send_header('Content-Length', str(len(g)))
        for k, v in ek.items(): self.send_header(k.replace('_', '-'), v)
        self.end_headers(); self.wfile.write(g)
    def do_POST(self):
        ORTAK['son'] = json.loads(self.rfile.read(int(self.headers['Content-Length']))); ac, ORTAK['ac'] = ORTAK['ac'], False
        self.yaz(200, 'application/json', json.dumps({'ac': ac, 'no': ORTAK['no'], 'js': ORTAK['js']}).encode())
    def do_GET(self):
        yol = self.path.split('?')[0]
        if yol == '/': return self.yaz(200, 'text/html; charset=utf-8', DIS.encode(), Cache_Control='no-store')
        if not ORTAK['ag']: self.close_connection = True; return   # internet yok: yanıtsız kapanır
        dosya = os.path.join(ORTAK['kok'], (yol[3:] or 'index.html') if yol.startswith('/u/') else '-')
        if not os.path.isfile(dosya): return self.yaz(404, 'text/plain')
        with open(dosya, 'rb') as f: g = f.read()
        e = '"' + hashlib.md5(g).hexdigest() + '"'
        if self.headers.get('If-None-Match') == e: self.send_response(304); self.send_header('ETag', e); self.send_header('Cache-Control', 'max-age=600'); return self.end_headers()
        self.yaz(200, self.guess_type(dosya), g, ETag=e, Cache_Control='max-age=600')

def surum_degisimi(chrome):
    """Uygulama kapatılıp açılır (yenileme değil: yenileme tarayıcının sakladığı kopyayı atlar). Yayından az önce açılmışsa da eski sayfa yeni betiklerle karışmamalı."""
    def yayinla(surum):
        kok = os.path.join(t, surum); shutil.copytree(os.environ['GK_SW_HAM'], kok); y = os.path.join(kok, 'index.html')
        with open(y, encoding='utf-8') as f: h = f.read()
        with open(y, 'w', encoding='utf-8') as f: f.write(h.replace('<head>', '<head>' + HATA, 1))
        subprocess.run(['bash', os.path.join(KOK, 'scripts', 'surum.sh'), kok, surum], check=True, capture_output=True); ORTAK['kok'] = kok
    def bekle(kosul, sn=60):   # eski sürüm, son işinden sonra en çok 30 saniye "boşta" sayılmayabilir
        son = time.time() + sn
        while time.time() < son:
            d = ORTAK['son']
            if d and kosul(d): return d
            time.sleep(0.05)
        return ORTAK['son'] or {}
    def ac():
        once = (ORTAK['son'] or {}).get('acilis', 0); ORTAK['ac'] = True
        return bekle(lambda d: d['acilis'] != once and d['ana'], 20)   # ana sayfa çizilmezse süre dolar, son durum döner
    yerlesti = lambda s: lambda d: d.get('onbellek') == ['gk-' + s] and d['etkin'] == 'activated' and not d['bekleyen']
    tam = lambda d, s: (d.get('surum'), d.get('betik'), d.get('ana'), d.get('hata')) == ([s], 11, True, [])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        yayinla('once'); srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Pages); threading.Thread(target=srv.serve_forever, daemon=True).start()
        c = subprocess.Popen([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run', '--disable-background-networking', '--user-data-dir=' + os.path.join(t, 'profil'),
                              f'http://localhost:{srv.server_port}/'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            ac(); a = [bekle(lambda d: d['ana'] and yerlesti('once')(d)), ac()]
            check('ilk kurulum: uygulama açılıyor, önbelleği hazır', yerlesti('once')(a[0]) and all(tam(d, 'once') for d in a), a)
            yayinla('sonra'); ilk = ac(); g = bekle(yerlesti('sonra'))
            check('yeni sürüm: ilk açılış tek sürümle ve eksiksiz', tam(ilk, 'once') or tam(ilk, 'sonra'), ilk)
            check('yeni sürüm kuruldu, eski önbellek silindi', yerlesti('sonra')(g), g)
            d = ac(); check('ikinci açılış yeni sürümle, eksiksiz (eski sayfa + yeni betik karışmaz)', tam(d, 'sonra'), d)
            ORTAK['ag'] = False; d = ac(); check('internetsiz açılış da yeni sürümle', tam(d, 'sonra'), d)
            ORTAK.update(no=1, js="(async () => { const q = document.querySelector('#q'); q.value = 'pinar'; q.dispatchEvent(new Event('input', {bubbles: true})); await new Promise(t => setTimeout(t, 600)); return document.querySelectorAll('article.card').length; })()")
            d = bekle(lambda d: d['no'] == 1); check('yeni sürüm internetsiz de arıyor', d.get('no') == 1 and (d.get('sonuc') or 0) > 0, d)
        finally:
            os.killpg(c.pid, signal.SIGKILL); c.wait(); srv.shutdown()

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
        check('stil ve 11 betik sürümleriyle önbellekte', len(ekler) == 12 and all(u.endswith('?v=test1') for u in ekler), ekler)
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
        await pg.fill('#q', ''); await pg.wait_for_timeout(500); await pg.reload(); await pg.wait_for_selector('.grid'); await pg.wait_for_timeout(1500)
        u = await pg.inner_text('#upd')
        check('internet gelince "çevrimdışı" kalkıyor', 'çevrimdışı' not in u, u)
        check('sayfa hatası yok', not errs, errs)
        await b.close(); chrome = p.chromium.executable_path
    surum_degisimi(os.environ.get('GK_CHROME') or chrome)
    bitir()
asyncio.run(main())
