#!/usr/bin/env python3
"""Mekânda ne yenir (scripts/derle/yemek.py): listedeki yiyecek notunun tanınması, elle araştırılmış kayıtların doğru
mekâna bağlanması, dayandığı satır listeden çıkınca kaydın düşmesi ve raw/mekan_yemek.json dosyasının sağlamlığı."""
import copy
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import KOK, check, bitir
sys.path.insert(0, os.path.join(KOK, 'scripts'))
from derle.metin import norm   # noqa: E402
from derle.yemek import KAYIT, kayitlar, ne_yenir, yemek_notu   # noqa: E402

# ---- listedeki notlar: yiyecek mi, satılan ürün mü, ikisi de değil mi?
BEKLENEN = [
    ('Mr.Dumpling', 'Glutensiz mantı çeşitleri,glutensiz kaşarlı ve çikolatalı pişi', 'y'), ('Kuleli Sosyal Tesisleri', 'TAVUK IZGARA', 'y'),
    ('Mado', 'Profiterol supangle hariç Sütlü tatlılar', 'y'), ('Dönerci Hamza', 'Çölyak hastası olduğunuzu belirtirseniz tabakta döner yiyebilirsiniz.', 'y'),
    ('Luna Cafe', 'Tamamen glutensiz üretim yapan Sevgi Fırınının ürünleri bulunmaktadır.', 'y'), ('Mayalı Hane', 'Mayalıhane ekmekleri Cemre Lokman Hekim, ve Alles Glutensiz’ e sipariş ile getirilmektedir.', 'y'),
    ('Ebruli Doğal Bakkal', 'Paketli ürünler', 's'), ('Migros', 'Glutensiz market ürünleri', 's'), ('Mercan Organik', 'Sante 01 ve Pideci Arif Glutensiz Ürünler bayiidir.', 's'),
    ('Cemre Lokman Hekim', 'Glutensiz ürünler bulunmaktadır.', 's'),
    ('Paşa Döner', 'Gluten hassasiyeti ve çölyak olduğumuzu mutlaka belirtmemiz gerekiyor. Pilav bulyon içeriyor.', None),
    ('Saray Muhallebi', 'Şubeler: Beyoğlu, Teşvikiye, Bakirköy (Manhattan Pizza), Galleria Avm', None), ('Bağ Kafe', 'Bağ Burger Kafe Demirkapı', None),
    ('Özler Döner', 'Uğur Bey yönetici çölyak hakkında bilgili.', None), ('Ankamall Super Kumpir', 'Yemek katında', None), ('Kimeros Park', 'TEL: 0242 815 18', None),
    ('Örnek Kafe', 'Baklavaları glutensiz değildir', None), ('Örnek Kafe', 'Glutensiz ekmek yoktur', None), ('Rolla', 'Glutensiz Restaurant', None)]
yanlis = [(a, n, yemek_notu({'ad': a}, n)) for a, n, b in BEKLENEN if yemek_notu({'ad': a}, n) != b]
check(f'liste notu: yiyecek, satılan ürün ve öteki notlar ayrılıyor ({len(BEKLENEN)} örnek)', not yanlis, yanlis)

V = lambda n, ad, il='İstanbul', **k: dict({'n': n, 'ad': ad, 'il': il, 'tur': 'mekan', 'k': ['chd']}, **k)
def kur(vs, kayit=(), lines=(), srcs=None):
    vs = copy.deepcopy(vs); kalan = ne_yenir(vs, lines, srcs, list(kayit)); return {v['n']: v for v in vs}, kalan
v, _ = kur([V(1, 'Kuleli Sosyal Tesisleri', **{'not': ['GLUTENSİZ TOST', 'TAVUK IZGARA', 'KÖFTE IZGARA']}), V(2, 'Saray Muhallebi', **{'not': ['Şubeler: Etiler', 'Açıklama : Tavukgöğsü, Kazandibi, Firin sütlaç']}),
            V(3, 'Tatlı Fırın', tam=True, **{'not': ['ŞUBE 3', 'Bütün ürünleri glutensiz']}), V(4, 'Neyzade')])
check('kısa notlar tek cümlede, büyük harften kurtulmuş', v[1]['ye'] == {'y': 'Glutensiz tost, tavuk ızgara, köfte ızgara'} and 'not' not in v[1], v[1])
check('yiyecek notu "Ne yenir"e geçer, öteki not yerinde kalır; yazım yanlışı düzelir', v[2]['ye']['y'] == 'Tavukgöğsü, Kazandibi, Fırın sütlaç' and v[2]['not'] == ['Şubeler: Etiler'], v[2])
check('"Bütün ürünleri glutensiz" etikette yazar, ikinci kez not olmaz', v[3]['not'] == ['ŞUBE 3'] and 'ye' not in v[3], v[3])
check('bilgi yoksa alan boş kalır (tahmin yazılmaz)', 'ye' not in v[4] and 'not' not in v[4], v[4])

# ---- elle araştırılmış kayıt
K = {'n': [22, 30], 'il': 'İstanbul', 'ad': 'Kirpi', 'ne': 'Glutensiz penne', 'uyari': 'Çapraz bulaşma riski', 'kaynak': [['Kirpi menüsü', 'https://ornek.test/', '2026-12']]}
vs = [V(22, 'Kirpi Kafe', sube='Akaretler', **{'not': ['Glutensiz makarna', 'Otopark var']}), V(30, 'Başka Kafe')]
v, kalan = kur(vs, [K])
check('kayıt mekâna yiyecek, uyarı ve kaynağıyla yazılır; listedeki yiyecek notunun yerine geçer', v[22]['ye'] == {'y': 'Glutensiz penne', 'u': 'Çapraz bulaşma riski', 'k': K['kaynak']} and v[22]['not'] == ['Otopark var'], v[22])
check('adı tutmayan mekâna yazılmaz, bildirilir', 'ye' not in v[30] and len(kalan) == 1 and kalan[0].startswith('30 Kirpi'), kalan)
v, kalan = kur([V(22, 'Kirpi Kafe', il='Ankara')], [K])
check('ili tutmayan mekâna yazılmaz', 'ye' not in v[22] and len(kalan) == 2, kalan)
v, kalan = kur([V(22, 'Kirpi Kafe', **{'not': ['Glutensiz makarna']})], [dict(K, n=[22], ne='')])
check('yalnız uyarısı olan kayıt listenin yiyecek notunu silmez', v[22]['ye']['y'] == 'Glutensiz makarna' and v[22]['ye']['u'] == 'Çapraz bulaşma riski', v[22])
# derneğin ürün satırına dayanan kayıt: satır durdukça geçerli, tarihi listeden
L = {'n': [117], 'il': 'Ankara', 'ad': 'Cemali', 'ne': 'Ekmek, mantı', 'liste': ['ank', 'cemalikafe', ['ekmek', 'manti']]}
S = {'ank': {'city': 'Ankara', 'pages': [{'url': 'https://liste.test/', 'modified': '2026-11-28'}]}}
satir = lambda c, k='ok': {'src': 'ank', 'cat': c, 'brand': 'cemalikafe', 'kind': k}
v, kalan = kur([V(117, 'Cemali Cafe', il='Ankara')], [L], [satir('ekmek'), satir('manti')], S)
check('dernek satırına dayanan kayıt: kaynağı liste, tarihi listenin tarihi', v[117]['ye'] == {'y': 'Ekmek, mantı', 'k': [['Ankara listesi', 'https://liste.test/', '2026-11']]} and not kalan, v[117])
v, kalan = kur([V(117, 'Cemali Cafe', il='Ankara')], [L], [satir('ekmek')], S)
v2, _ = kur([V(117, 'Cemali Cafe', il='Ankara')], [L], [satir('ekmek'), satir('manti', 'read')], S)
check('o satır listeden çıkınca ya da onay olmaktan çıkınca kayıt kullanılmaz', 'ye' not in v[117] and 'ye' not in v2[117] and 'listeden' in kalan[0], (v, v2, kalan))

# ---- bozuk kayıt ya da dosya derlemeyi durdurmaz: yalnız o atlanır, bildirilir
B = [dict(K, n=57), dict(K, n=['22']), {a: b for a, b in K.items() if a != 'n'}, {a: b for a, b in K.items() if a != 'il'}, {a: b for a, b in K.items() if a != 'ad'}, dict(K, kaynak=[['yalnız ad']]),
     dict(K, kaynak='yazı'), dict(K, liste=['ank', 'x']), dict(K, ne=5), 'yazı', None]
v, kalan = kur([V(22, 'Kirpi Kafe'), V(57, 'Kirpi Bostancı')], B + [K], srcs=S)
check(f'bozuk kayıtlar atlanır, sağlam olan yazılır ({len(B)} bozukluk)', v[22]['ye']['y'] == 'Glutensiz penne' and 'ye' not in v[57] and len(kalan) >= len(B), (v, len(kalan)))
v, _ = kur([V(22, 'Kirpi Kafe')], [dict(K, n=[22], kaynak=None)])
check('kaynağı boş kayıt derlemeyi durdurmaz', v[22]['ye']['k'] == [], v[22])
with tempfile.TemporaryDirectory() as t:
    for ad, icerik in (('virgül', '{"mekan": [{},]}'), ('anahtar yok', '{"a": 1}'), ('liste değil', '{"mekan": 5}'), ('boş', '')):
        y = os.path.join(t, 'k.json'); open(y, 'w', encoding='utf-8').write(icerik)
        check(f'okunamayan dosya ({ad}): kayıtsız devam eder', kayitlar(y) == [])
    check('dosya yoksa kayıtsız devam eder', kayitlar(os.path.join(t, 'yok.json')) == [])

# ---- listedeki notun kaynağı: hangi listeden geldiği belliyse yazılır
S2 = {'ank': S['ank'], 'chd': {'name': 'Çölyak Hastaları Derneği', 'pages': [{'url': 'https://chd.test/kafeler', 'modified': '2026-11-01'}, {'url': 'https://chd.test/mekanlar', 'modified': '2026-12-04'}]}}
v, _ = kur([V(1, 'Dönerci', **{'not': ['Glutensiz döner']}), V(2, 'Belediye Kafesi', tur='kafe', **{'not': ['Glutensiz tost']}), V(3, 'Luna Cafe', k=['ank', 'gn'], **{'not': ['Glutensiz kek']}),
            V(4, 'İki Listede', k=['ank', 'chd'], **{'not': ['Glutensiz kek']})], srcs=S2)
check('liste notunun kaynağı ve ayı; iki listede birden geçen mekânda kaynak uydurulmaz', [v[1]['ye']['k'], v[2]['ye']['k'][0][1], v[3]['ye']['k'][0][0], v[4]['ye'].get('k')]
      == [[['Çölyak Hastaları Derneği listesi', 'https://chd.test/mekanlar', '2026-12']], 'https://chd.test/kafeler', 'Ankara listesi', None], v)

# ---- raw/mekan_yemek.json: yayındaki mekânlarla
R = kayitlar(); ns = [n for r in R for n in r['n']]
check(f'kayıt dosyası: {len(R)} kayıt, her mekân en çok bir kez', len(R) >= 40 and len(set(ns)) == len(ns), [n for n in set(ns) if ns.count(n) > 1])
bozuk = [r['ad'] for r in R if not (r.get('kaynak') or r.get('liste')) or not (r.get('ne') or r.get('uyari') or r.get('tam'))
         or any(len(k) != 3 or not re.match(r'https?://\S+$', k[1]) or not re.match(r'20\d\d-(0[1-9]|1[0-2])$', k[2]) for k in r.get('kaynak', []))
         or set(r) - {'n', 'il', 'ad', 'ne', 'uyari', 'satis', 'tam', 'kaynak', 'liste'}]
check('her kaydın kaynağı (kim, bağlantı, ay) ya da dayandığı dernek satırı var', not bozuk, bozuk)
uzun = [(r['ad'], len(r.get('ne', '')), len(r.get('uyari', ''))) for r in R if len(r.get('ne', '')) > 110 or len(r.get('uyari', '')) > 130]
check('metinler karta sığacak kısalıkta', not uzun, uzun)
d = json.load(open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8'))
vs = {v['n']: v for v in d['extras']['mekanlar']}
# Buradan sonrası dernek listesine bağlıdır: liste değişince kayıt eskiyebilir. Yayını durdurmaz, yalnız yazılır
bagli = [n for r in R for n in r['n'] if any((vs.get(n, {}).get('ye') or {}).get(a) for a in ('y', 'u', 'tam'))]
print(f'  · yayındaki mekânlara bağlı kayıt: {len(bagli)}/{len(ns)}', '' if len(bagli) == len(ns) else 'elden geçirilecek: ' + str(sorted(set(ns) - set(bagli))))
olumsuz = [(r['ad'], r['ne']) for r in R if re.search(r'\b(?:degil|yoktur|icerir|icermektedir)\b', norm(r.get('ne', '')))]
check('kayıtların "Ne yenir" metninde olumsuz cümle ya da gluten uyarısı yok', not olumsuz, olumsuz)
bitir()
