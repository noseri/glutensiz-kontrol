#!/usr/bin/env python3
"""Test verisine (tests/veri/data.json) Çölyak Hastaları Derneği (ÇHD) örnek satırlarını ve mekânlarını ekler.

Test verisi 25 Kasım 2026'daki gerçek listenin dondurulmuş kopyasıdır (yalnız İstanbul ve Ankara). ÇHD listesi
sonradan eklendi; arayüz testleri onun davranışını (bilgi amaçlı satır, çelişki, yalnız ÇHD'de olan ürün, ilaç barkodu,
uzun satır listesinin kısaltılması, mekânlar) bu küçük ve sabit örneklerle dener. Çalıştırınca önceki ÇHD satırları
silinip yeniden eklenir (tekrar çalıştırmak güvenli): python3 tests/veri/chd_ekle.py
"""
import json
import os

YOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')
d = json.load(open(YOL, encoding='utf-8'))

# ---- önceki ÇHD izlerini temizle
core = [l for l in d['lines'] if l['s'] != 'chd']
assert [l['i'] for l in core] == list(range(len(core))), 'İstanbul/Ankara satır kimlikleri sıralı olmalı'
for l in core:
    l.pop('x', None)
d['lines'] = core
for g in d['groups']:
    g.pop('chd', None)
d['groups'] = [g for g in d['groups'] if g['ist'] or g['ank']]
d['son_u'] = max(l['u'] for l in core)

ids = {l['i']: l for l in core}
def ank_satir(b, c):
    return next(l for l in core if l['s'] == 'ank' and l.get('b') == b and l['c'] == c)

def bas(h):
    if h not in d['heads']:
        d['heads'].append(h)
    return d['heads'].index(h)

ORNEK = [   # (kategori, metin, tür, marka, başlık)
    ('cikolata', 'Kinder Chocolate Maxi', 'ok', 'kinder', 'ÇİKOLATALAR'),
    ('cikolata', 'Kinder Bueno', 'warn', 'kinder', 'ÇİKOLATALAR'),
    ('cikolata', 'Kinder Joy', 'warn', 'kinder', 'ÇİKOLATALAR'),
    ('meyve-suyu', 'Dimes 7/24 karışık meyve suyu gluten içerir', 'warn', 'dimes', 'MEYVE SULARi :'),
    ('bebek', 'LAKTAMİL, Lactamil ürünümüz gluten içermemektedir.', 'ok', 'laktamil', 'BEBEK ve EMZİREN Anne ürünleri'),
    ('sekerleme', 'AKİDE ŞEKERLERİNİN HEPSİ SERBEST', 'note', None, 'ŞEKERLEME :'),
    ('ilac', 'LEVOPRONT 30 MG/5 ML 150 ML SURUP(8699514573715)', 'ok', 'levopront', 'Glutensiz İlaçlar'),
    ('ilac', 'PAROL 500 MG 20 TABLET(8699717010109)', 'ok', 'parol', 'Glutensiz İlaçlar'),
    ('ilac', 'PAROL 500 MG 30 TABLET(8699717010093)', 'ok', 'parol', 'Glutensiz İlaçlar'),
    ('ilac', 'PAROL 120 MG/5 ML 150 ML SURUP(8699717150010)', 'ok', 'parol', 'Glutensiz İlaçlar'),
    ('ilac', 'PAROL 250 MG/5 ML 150 ML SURUP(8699717150027)', 'ok', 'parol', 'Glutensiz İlaçlar'),
    ('ilac', 'PAROL 10 MG/ML 100 ML INFUZYON(8699717770010)', 'ok', 'parol', 'Glutensiz İlaçlar'),
    ('ilac', 'ARTRIL JEL %5 40 GR JEL(8699502340152)', 'ok', 'artril', 'Glutensiz İlaçlar'),
]
assert not any(l.get('b') in ('laktamil', 'artril') for l in core), 'yalnız ÇHD örnekleri İstanbul/Ankara listesinde olmamalı'
for k, (c, t, kind, b, h) in enumerate(ORNEK):
    rec = {'i': len(d['lines']), 's': 'chd', 'c': c, 't': t, 'h': bas(h), 'k': kind, 'u': d['son_u'] + 1}
    d['son_u'] += 1
    if b:
        rec['b'] = b
    if kind == 'note' and 'SERBEST' in t:
        rec['af'] = 1
    d['lines'].append(rec)

# ---- çelişki: Ankara "Dimes" (meyve suyu, marka geneli) ↔ ÇHD "Dimes 7/24 ... gluten içerir"
dimes = ank_satir('dimes', 'meyve-suyu')
uyari = next(l for l in d['lines'] if l['s'] == 'chd' and l.get('b') == 'dimes')
dimes['x'], uyari['x'] = [uyari['i']], [dimes['i']]

# ---- gruplar, kategoriler, markalar, kaynak
gby = {(g['b'], g['c']): g for g in d['groups']}
for l in d['lines']:
    if l['s'] != 'chd' or not l.get('b') or l['k'] not in ('ok', 'read', 'warn'):
        continue
    g = gby.get((l['b'], l['c']))
    if g is None:
        g = gby[(l['b'], l['c'])] = {'b': l['b'], 'c': l['c'], 'ist': [], 'ank': [], 'st': 'chd'}
        d['groups'].append(g)
    g.setdefault('chd', []).append(l['i'])
d['groups'].sort(key=lambda g: (g['b'], g['c']))
for c in ({'id': 'bebek', 'n': 'Bebek ve anne ürünleri', 'd': 'gida'},):
    if not any(x['id'] == c['id'] for x in d['cats']):
        d['cats'].append(c)
d['brands'].update({'laktamil': 'Laktamil', 'artril': 'Artril'})
d['brands'] = dict(sorted(d['brands'].items()))
d['sources']['chd'] = {'name': 'Çölyak Hastaları Derneği', 'city': 'İstanbul', 'bilgi': 1, 'pages': [
    {'title': 'Glutensiz Yiyecekler', 'url': 'https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-yiyecekler', 'modified': '2026-12-04'},
    {'title': 'Glutensiz İlaçlar', 'url': 'https://www.colyakhastalaridernegi.com.tr/glutensiz-hayat/glutensiz-ilaçlar', 'modified': '2026-12-04'}]}

# ---- mekânlar
V = lambda **k: dict({'ad': '', 'yer': '', 'kurum': '', 'sube': '', 'adres': '', 'harita': '', 'tel': [], 'not': [], 'tam': False}, **k)
d['extras']['chd_mekan'] = [
    V(ad='Glutensiz.com', yer='Maltepe', adres='İdealtepe Mh. Dik sk. No:1/7 (1B)', harita='https://share.google/9iWYFiIIOcb3zMUyr',
      tel=[['0 216 305 83 63', '02163058363']], **{'not': ['Sadece glutensiz urunler']}, tam=True),
    V(ad='Tatlı Fırın', yer='Kadıköy', sube='Şube 1', adres='19 Mayıs Mh. Turaboğlu sk. No:6 Kozyatağı / Kadıköy/İstanbul',
      harita='https://share.google/miebCaugq7awC2PFO', tel=[['0216 766 68 78', '02167666878']], **{'not': ['Bütün ürünleri glutensiz']}, tam=True),
    V(ad='Dönerci Ali Usta', yer='Bahçelievler', adres='Yenibosna, Adnan Kahveci Blv. No:44/A Bahçelievler', harita='javascript:alert(1)',
      tel=[['444 1 254', '4441254']], **{'not': ['Glutensiz Döner']}),
]
d['extras']['chd_kafe'] = [
    V(ad='Kırlangıç Glutensiz Cafe', yer='İstanbul/Beylikdüzü', kurum='Beylikdüzü Belediyesi',
      adres='Cumhuriyet, Cumhuriyet Cd. 26/1, 34520 Beylikdüzü/İstanbul', harita='https://share.google/sWnCCMYl4keAo1VNA',
      tel=[['(0212) 873 56 17', '02128735617']]),
]
d['v'] = 5
with open(YOL, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
print('ÇHD satırı:', sum(1 for l in d['lines'] if l['s'] == 'chd'), '· toplam:', len(d['lines']))
