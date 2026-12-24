#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Glutensiz Kontrol — dernek listelerini çeker.

İstanbul (Çölyakla Yaşam) ve Ankara sitelerini WordPress veri arayüzünden (REST), Çölyak Hastaları
Derneği'ni (Google Sites) sayfanın kendisinden alır. Google Sites sayfasının içeriği, her istekte değişen
sınıf adlarından arındırılmış sade HTML'e çevrilir (<p>, kalın kısım <strong>, kırmızı/altı çizili satır
sınıfla işaretli, bağlantılar korunur); böylece içerik değişmedikçe kayıt da değişmez.

Kullanım:  python3 -I scripts/fetch.py <çıktı_klasörü> [--yalniz ist,ank,chd] [--ham]
Çıktı:     <klasör>/ank.json  -> [sayfa]
           <klasör>/ist.json  -> {"ist_gida": [sayfa], "ist_ilac": [...], ...}  (alınamayan anahtar yazılmaz)
           <klasör>/chd.json  -> {"chd_gida": [sayfa], "chd_icecek": [...], ...}
           <klasör>/fetch_report.json -> her sayfa için durum, süre, deneme sayısı
           --ham: Google Sites sayfalarının ham HTML'i de <klasör>/ham/ altına yazılır (hata ayıklama için)
Alınamayan sayfa çıkışı bozmaz: update.py o sayfa için önceki sürümü kullanır ve durumu raporlar.
İstanbul sitesi yavaş (istek başına 30-60 sn): uzun zaman aşımı, sıralı istek ve tekrar deneme. Bir site hiç yanıt vermezse
öbürleri yine alınsın diye süre sınırlıdır: sayfa başına 10, toplam 45 dakika (iş akışının sınırı 60); ilk sayfası alınamayan
sitenin kalan sayfaları bir kez denenir. Ankara (tek sayfa) önce alınır.
Çölyak Hastaları Derneği sitesinde robots.txt yok (404): kısıt tanımlanmamış; yine de günde bir, sıralı
ve aralıklı istenir.
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

FIELDS = 'id,modified,modified_gmt,slug,link,title,content'
SOURCES = {
    'ank': ('https://www.colyakankara.org.tr', 2278, 'glutensiz-ilac-ve-yiyecek-listesi'),
    'ist_gida': ('https://colyak.org.tr', 8644, 'glutensiz-urunler'),
    'ist_ilac': ('https://colyak.org.tr', 8646, 'glutensiz-ilaclar'),
    'ist_kozmetik': ('https://colyak.org.tr', 9136,
                     'glutensiz-sabun-sampuan-cilt-agiz-bakim-dis-macunlari-makyaj-urunleri-vb'),
    'ist_takviye': ('https://colyak.org.tr', 8787, 'tibbi-gida-destekleri'),
}
CHD_BASE = 'https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/'
CHD_SOURCES = {   # anahtar: (sayfa yolu, başlık)
    'chd_gida': ('glutensiz-yiyecekler', 'Glutensiz Yiyecekler'),
    'chd_icecek': ('glutensiz-içecekler', 'Glutensiz İçecekler'),
    'chd_ilac': ('glutensiz-ilaçlar', 'Glutensiz İlaçlar'),
    'chd_kafe': ('belediyelerce-faaliyete-geçen-glutensiz-kafeler', 'Belediyelerce Faaliyete Geçen Glutensiz Kafeler'),
    'chd_mekan': ('glutensiz-mekanlar', 'Glutensiz Mekanlar'),
}
TIMEOUT = 150
ATTEMPTS = 3
SAYFA_SURE, TOPLAM_SURE = 10 * 60, 45 * 60   # sn
SON = [None]   # bütün çekimin bitmesi gereken an (main başlatır)
UA = 'Mozilla/5.0 (compatible; GlutensizKontrol/1.0; gunluk liste kontrolu)'


def kalan(basla):
    """Bu sayfa için kalan süre (sn): sayfa ve toplam sınırın küçüğü."""
    simdi = time.monotonic()
    return min(basla + SAYFA_SURE, SON[0] or basla + SAYFA_SURE) - simdi


def get_json(url, sure=TIMEOUT):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=max(1, min(TIMEOUT, sure))) as r:
        body = r.read()
    return json.loads(body.decode('utf-8'))


def get_html(url, sure=TIMEOUT):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html',
                                               'Accept-Language': 'tr-TR,tr;q=0.9'})
    with urllib.request.urlopen(req, timeout=max(1, min(TIMEOUT, sure))) as r:
        return r.read().decode('utf-8', 'replace')


# ------------------------------------------------------------ Google Sites ----
_FOOTER = ('SOSYAL MEDYADA BİZİ TAKİP EDİN', 'Kemankeş Kara Mustafa', 'YARDIMLAŞMA VE DAYANIŞMA')
_BLOCKS = ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6')


def _style(el):
    return (el.get('style') or '').replace(' ', '').lower()


def _is_bold(el):
    for p in [el] + list(el.parents):
        if getattr(p, 'name', None) in _BLOCKS or p.name == 'section':
            break
        if p.name in ('b', 'strong'):
            return True
        m = re.search(r'font-weight:(\d+|bold)', _style(p))
        if m:
            return m.group(1) == 'bold' or int(m.group(1)) >= 600
    return False


def _is_red(el):
    for p in [el] + list(el.parents):
        if getattr(p, 'name', None) in _BLOCKS or p.name == 'section':
            break
        m = re.search(r'(?<![-a-z])color:(#[0-9a-f]{6}|#[0-9a-f]{3}|rgb\((\d+),(\d+),(\d+)\))', _style(p))
        if m:
            c = m.group(1)
            if c.startswith('rgb'):
                r, g, b = int(m.group(2)), int(m.group(3)), int(m.group(4))
            else:
                h = c[1:] if len(c) == 7 else ''.join(x * 2 for x in c[1:])
                r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            return r >= 0x99 and g <= 0x66 and b <= 0x66
    return False


def _is_underline(el):
    for p in [el] + list(el.parents):
        if getattr(p, 'name', None) in _BLOCKS or p.name == 'section':
            break
        if p.name == 'u' or 'underline' in _style(p):
            return True
    return False


def gsite_content(html):
    """Google Sites sayfasının içerik bölümlerini sade HTML'e çevir.

    Her blok (<p>, <li>, <h1-6>) bir satır olur. Kalın yazılmış kısımlar <strong> içinde; satırın büyük kısmı
    kırmızıysa class="r", altı çiziliyse class="u" eklenir. <br> korunur, bağlantılar <a href> olarak kalır.
    Site üst bilgisi, gezinme ve alt bilgi (adres, sosyal medya) alınmaz.
    """
    from html import escape
    from bs4 import BeautifulSoup, NavigableString
    soup = BeautifulSoup(html, 'lxml')
    for t in soup(['script', 'style', 'noscript', 'svg', 'nav', 'header']):
        t.decompose()
    out = []
    for sec in soup.find_all('section'):
        if sec.find_parent('section'):
            continue
        text = sec.get_text(' ', strip=True)
        if not text or (len(text) < 1500 and any(f in text for f in _FOOTER)):
            continue
        for blk in sec.find_all(_BLOCKS):
            if blk.find(_BLOCKS):
                continue   # yalnız en içteki bloklar: içindekiler ayrıca alınır
            runs, total, red, und = [], 0, 0, 0   # runs: [metin, kalın, bağlantı]
            for node in blk.descendants:
                if getattr(node, 'name', None) == 'br':
                    runs.append(['\n', False, None])
                    continue
                if not isinstance(node, NavigableString) or node.parent.name in ('script', 'style'):
                    continue
                s = str(node)
                n = len(s.strip())
                href = None
                a = node.find_parent('a')
                if a is not None and a.get('href') and a.find_parent(_BLOCKS) is blk:
                    href = a['href']
                    m = re.match(r'https?://www\.google\.com/url\?q=([^&]+)', href)
                    if m:   # Google Sites dış bağlantıları yönlendirme adresiyle sarar
                        href = urllib.parse.unquote(m.group(1))
                bold = bool(n) and _is_bold(node.parent)
                if n:
                    total += n
                    red += n if _is_red(node.parent) else 0
                    und += n if _is_underline(node.parent) else 0
                if runs and runs[-1][1] == bold and runs[-1][2] == href and runs[-1][0] != '\n':
                    runs[-1][0] += s
                else:
                    runs.append([s, bold, href])
            if not total:
                continue
            body = ''
            for s, bold, href in runs:
                if s == '\n':
                    body += '<br>'
                    continue
                piece = escape(s, quote=False)
                if bold and s.strip():
                    piece = '<strong>' + piece + '</strong>'
                if href:
                    piece = '<a href="' + escape(href) + '">' + piece + '</a>'
                body += piece
            body = re.sub(r'\s+', ' ', body).strip()
            cls = ' '.join(c for c, v in (('r', red / total >= 0.6), ('u', und / total >= 0.6)) if v)
            tag = blk.name if blk.name in ('li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6') else 'p'
            out.append('<' + tag + (' class="' + cls + '"' if cls else '') + '>' + body + '</' + tag + '>')
    return '\n'.join(out)


def fetch_gsite(key, path, title, ham_dir=None):
    url = CHD_BASE + urllib.parse.quote(path)
    link = CHD_BASE + path
    errors = []
    basla = time.monotonic()
    for attempt in range(1, ATTEMPTS + 1):
        if kalan(basla) <= 0:
            errors.append('süre doldu')
            break
        t0 = time.time()
        try:
            html = get_html(url, kalan(basla))
            if ham_dir:
                with open(os.path.join(ham_dir, key + '.html'), 'w', encoding='utf-8') as f:
                    f.write(html)
            content = gsite_content(html)
            if len(content) < 500:
                errors.append(f'{url}: içerik bulunamadı ({len(content)} karakter)')
            else:
                today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).strftime('%Y-%m-%dT%H:%M:%S')
                page = {'id': key, 'slug': path, 'link': link, 'title': {'rendered': title},
                        'modified': today, 'content': {'rendered': content}}
                return page, {'ok': True, 'url': url, 'attempt': attempt, 'seconds': round(time.time() - t0, 1),
                              'length': len(content), 'modified': today}
        except urllib.error.HTTPError as e:
            errors.append(f'{url}: HTTP {e.code} ({round(time.time() - t0, 1)} sn)')
        except Exception as e:
            errors.append(f'{url}: {type(e).__name__}: {e} ({round(time.time() - t0, 1)} sn)')
        if attempt < ATTEMPTS:
            time.sleep(max(0, min(20 * attempt, kalan(basla))))
    return None, {'ok': False, 'errors': errors[-6:]}


def valid(page):
    return isinstance(page, dict) and isinstance(page.get('content'), dict) and \
        isinstance(page['content'].get('rendered'), str) and page.get('modified')


def fetch_one(base, pid, slug, deneme=ATTEMPTS):
    """Önce sayfa kimliğiyle, olmazsa kısa adıyla (sayfa yeniden oluşturulmuşsa) dener."""
    basla = time.monotonic()
    urls = [f'{base}/wp-json/wp/v2/pages/{pid}?_fields={FIELDS}',
            f'{base}/wp-json/wp/v2/pages?slug={slug}&_fields={FIELDS}',
            f'{base}/?rest_route=/wp/v2/pages/{pid}&_fields={FIELDS}']
    errors = []
    for attempt in range(1, deneme + 1):
        for url in urls:
            if kalan(basla) <= 0:
                errors.append('süre doldu')
                return None, {'ok': False, 'errors': errors[-6:]}
            t0 = time.time()
            try:
                v = get_json(url, kalan(basla))
                if isinstance(v, list):
                    v = v[0] if v else None
                if valid(v):
                    return v, {'ok': True, 'url': url, 'attempt': attempt, 'seconds': round(time.time() - t0, 1),
                               'length': len(v['content']['rendered']), 'modified': v['modified']}
                errors.append(f'{url}: geçersiz yanıt')
            except urllib.error.HTTPError as e:
                errors.append(f'{url}: HTTP {e.code} ({round(time.time() - t0, 1)} sn)')
            except Exception as e:   # zaman aşımı, bağlantı, JSON
                errors.append(f'{url}: {type(e).__name__}: {e} ({round(time.time() - t0, 1)} sn)')
        if attempt < deneme:
            time.sleep(max(0, min(30 * attempt, kalan(basla))))
    return None, {'ok': False, 'errors': errors[-6:]}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0]
    only = None
    if '--yalniz' in sys.argv:
        only = set(sys.argv[sys.argv.index('--yalniz') + 1].split(','))
    ham_dir = os.path.join(out, 'ham') if '--ham' in sys.argv else None
    os.makedirs(out, exist_ok=True)
    if ham_dir:
        os.makedirs(ham_dir, exist_ok=True)
    ist, chd, report = {}, {}, {}
    ank = None
    SON[0] = time.monotonic() + TOPLAM_SURE
    kapali = set()   # hiç yanıt alınamayan siteler

    def say(key, rep):
        state = f"tamam  {rep['seconds']:>6} sn  {rep['length']:>7} karakter  düzenleme {rep['modified']}" if rep['ok'] \
            else 'ALINAMADI  ' + ' | '.join(rep['errors'][-2:])
        print(f'{key:13} {state}', flush=True)
    for key, (base, pid, slug) in SOURCES.items():
        if only and key.split('_')[0] not in only:
            continue
        page, rep = fetch_one(base, pid, slug, 1 if base in kapali else ATTEMPTS)
        if not page:
            kapali.add(base)
        report[key] = rep
        say(key, rep)
        if page:
            if key == 'ank':
                ank = [page]
            else:
                ist[key] = [page]
    for key, (path, title) in CHD_SOURCES.items():
        if only and 'chd' not in only:
            continue
        page, rep = fetch_gsite(key, path, title, ham_dir)
        report[key] = rep
        say(key, rep)
        if page:
            chd[key] = [page]
        time.sleep(3)
    with open(os.path.join(out, 'ist.json'), 'w', encoding='utf-8') as f:
        json.dump(ist, f, ensure_ascii=False)
    with open(os.path.join(out, 'ank.json'), 'w', encoding='utf-8') as f:
        json.dump(ank if ank else [], f, ensure_ascii=False)
    with open(os.path.join(out, 'chd.json'), 'w', encoding='utf-8') as f:
        json.dump(chd, f, ensure_ascii=False)
    with open(os.path.join(out, 'fetch_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    ok = sum(1 for r in report.values() if r['ok'])
    print(f'{ok}/{len(report)} sayfa alındı')


if __name__ == '__main__':
    main()
