#!/usr/bin/env python3
"""Test verisine (tests/veri/data.json) Çölyak Hastaları Derneği (ÇHD) örnek satırlarını ve mekânlarını ekler.

Test verisi 25 Kasım 2026'daki gerçek listenin dondurulmuş kopyasıdır (yalnız İstanbul ve Ankara). ÇHD listesi
sonradan eklendi; arayüz testleri onun davranışını (bilgi amaçlı satır, çelişki, yalnız ÇHD'de olan ürün, ilaç barkodu,
uzun satır listesinin kısaltılması, mekânlar) bu küçük ve sabit örneklerle dener. Çalıştırınca önceki ÇHD satırları
silinip yeniden eklenir (tekrar çalıştırmak güvenli): python3 tests/veri/chd_ekle.py
"""
import json
import os
import sys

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
# Glutensiz Nokta'dan sabit örnekler; dernek mekânlarıyla birlikte tek listeye derlenir (gerçek derlemeyle aynı kod)
GN = [
    {'il': 'İstanbul', 'ad': 'Glutensiz Gurme Maltepe', 'tel': '0216 305 83 63', 'enlem': '40.92700', 'boylam': '29.12329', 'hedef': 'glutensiz ada'},
    {'il': 'İstanbul', 'ad': 'Mr. Dumpling Ataşehir', 'tel': '0216 784 15 91', 'enlem': '40.99352', 'boylam': '29.12184',
     'hedef': 'Atatürk, Ataşehir Blv. 10-1 A, 34758 Ataşehir/İstanbul'},
    {'il': 'Ankara', 'ad': 'Flamingo Pastanesi', 'tel': '0312 418 31 85 – 0312 417 57 44', 'enlem': '39.92020', 'boylam': '32.85620', 'hedef': 'flamingo pastane kızılay'},
    {'il': 'İzmir', 'ad': 'Pizza Locale Alsancak', 'tel': '0232 463 45 60', 'enlem': '38.43248', 'boylam': '27.14272', 'hedef': 'pizza locale'},
    {'il': 'Çorum', 'ad': 'Pisa Glutensiz Cafe', 'tel': '0553 272 00 34', 'enlem': '38.45194', 'boylam': '27.10683',
     'hedef': 'Karakeçili Mahallesi, Alaybey Sk. No:88, 19030 Çorum Merkez/Çorum'},
]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'scripts'))
from derle.mekan import GN_SOURCE, assign_numbers, build_venues   # noqa: E402
from derle.yemek import ne_yenir   # noqa: E402
ex = d['extras']
ANK = os.path.join(os.path.dirname(YOL), 'ank_mekan.json')   # Ankara listesinin mekân ve otel bölümü (dondurulmuş kopya)
if 'mekan' in ex:
    with open(ANK, 'w', encoding='utf-8') as f:
        json.dump({'mekan': ex['mekan'], 'otel': ex['otel']}, f, ensure_ascii=False, indent=0)
else:
    ex.update(json.load(open(ANK, encoding='utf-8')))
ex['mekanlar'] = build_venues(ex, GN)
d['son_m'] = assign_numbers(ex['mekanlar'], None)   # kalıcı mekân numarası: notlar 'm|<numara>' anahtarıyla bağlı
# "Ne yenir" örnekleri: kaynağı ve uyarısı olan, eski bilgi, dernek satırına dayanan, bütün ürünleri glutensiz, bozuk bağlantı
no = {v['ad']: v['n'] for v in ex['mekanlar']}
K = lambda ad, il, **k: dict({'n': [no[ad]], 'il': il, 'ad': ad}, **k)
kalan = ne_yenir(ex['mekanlar'], [{'src': l['s'], 'cat': l['c'], 'brand': l.get('b'), 'kind': l['k']} for l in d['lines']], d['sources'], [
    K('Mr. Dumpling Ataşehir', 'İstanbul', ne='Glutensiz mantı, pişi', uyari='Siparişte “glutensiz” diye belirtin', kaynak=[['Mekânın menüsü', 'https://ornek.test/menu', '2026-10']]),
    K('Pizza Locale Alsancak', 'İzmir', ne='Glutensiz hamurla pizza', uyari='Ayrı fırın hâlâ var mı, sorun', kaynak=[['Gezi yazısı', 'https://ornek.test/yazi', '2022-01']]),
    K('Alles Glutensiz', 'Ankara', ne='Ekmek, erişte', satis=1, liste=['ank', 'alles', ['ekmek', 'eriste']]),
    K('Kırlangıç Glutensiz Cafe', 'İstanbul', ne='Yemek, atıştırmalık', tam=1, kaynak=[['Belediye haberi', 'https://ornek.test/haber', '2026-05']]),
    K('Pisa Glutensiz Cafe', 'Çorum', uyari='Kapanmış olabilir; gitmeden arayın', kaynak=[['Bozuk kaynak', 'javascript:alert(1)', '2026-10']])])
assert not kalan, kalan
for k in ('chd_mekan', 'chd_kafe', 'mekan', 'otel'):
    ex.pop(k, None)
d['sources']['gn'] = GN_SOURCE
d['v'] = 5
with open(YOL, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
print('ÇHD satırı:', sum(1 for l in d['lines'] if l['s'] == 'chd'), '· toplam:', len(d['lines']))
