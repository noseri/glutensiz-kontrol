# -*- coding: utf-8 -*-
"""Marka birleştirme ve iki listedeki aynı ürünlerin eşleştirilmesi."""
import difflib
import json
import os
import re
import sys

from .metin import clean, compact, fuzzkey, norm, tr_lower, tr_title
from .kategoriler import CAT, CAT_WORDS, CAUTION_RX, GENERIC_WORDS, HAMMADDE, TUR, UNLU
from .markalar import _BRAND_ALIAS, BRAND_NAME
from .ortak import BY_ID, DESC_NOISE, ILAC_BRANDS
from .sart import baslik_haric, haric
from .zenginlestir import MULTI_FORM, TOKDF, _DESC_SKIP, cekimli, elem_ok, ilac_adi, lines_match, strip_urls, yazim


# ------------------------------------------------------- marka birleştirme ----
def benzer_markalar(lines):
    """Aynı kategori ailesinde, yalnız bir listede görünen ve yazımı çok benzeyen marka çiftleri: aynı firma mı, elle bakılır.

    Kendiliğinden birleştirilmez: "Tunas" ile "Tuntaş" iki ayrı helva markasıdır, birleşince tek listedeki ürün iki listede
    görünüyordu. Aynı firmaysa markalar.py'ye takma ad olarak eklenir ("Capy" → Cappy).
    """
    fam_src, out = {}, []
    for ln in lines:
        b = ln.get('brand')
        if b and ln['kind'] in ('ok', 'read') and ln['src'] != 'chd':
            fam = CAT[ln['cat']]['family'] if ln['cat'] in CAT else ln['cat']
            fam_src.setdefault(fam, {}).setdefault(b, set()).add(ln['src'])
    for bmap in fam_src.values():
        for a in (b for b, s in bmap.items() if s == {'ist'}):
            for b in (b for b, s in bmap.items() if s == {'ank'}):
                if min(len(a), len(b)) >= 5 and a[0] == b[0] and difflib.SequenceMatcher(None, a, b).ratio() >= 0.86:
                    out.append((a, b))
    return out


def unify_brands(lines):
    """İki liste arasında yalnız çift harf farkı olan aynı markaları birleştir: patisswiss/patiswiss"""
    keys = {}
    for ln in lines:
        if ln.get('brand'):
            keys.setdefault(ln['brand'], set()).add(ln['src'])
    remap = {}
    by_fk = {}
    for k in keys:
        by_fk.setdefault(fuzzkey(k), []).append(k)
    for fk, ks in by_fk.items():
        if len(ks) > 1:
            target = sorted(ks, key=lambda k: (k not in BRAND_NAME, -len(keys[k]), k))[0]
            for k in ks:
                if k != target:
                    remap[k] = target
    for ln in lines:
        if ln.get('brand') in remap:
            ln['brand'] = remap[ln['brand']]
    return remap


def yazilisi(ln):
    """Markanın satırdaki özgün yazımı ("Crunch Wavy"); bulunamazsa boş"""
    a, z = ln['span']
    flat = [w for w in re.findall(r"[^\s,;:()]+", ln['text']) for _ in norm(w).split()]   # sözcükler, sadeleştirilmiş hâldeki sırayla hizalı
    if len(flat) < z:
        return ''
    seen, disp = set(), []
    for w in flat[a:z]:
        if id(w) not in seen:
            disp.append(w)
            seen.add(id(w))
    return ' '.join(disp).strip(' .,-')


URUN_ADI = {'karaorman', 'citirelma'}   # Özsüt'ün pastası, Elmataş'ın kurutulmuş elması: markayı tanıtır ama marka adı değildir


def takma_adlar(lines):
    """Listede başka yazılmış marka adları: {"Seyitoğlu": "seyidoglu", "Crunch Wavy": "cipsas"}. Aramada asıl marka bununla da bulunur."""
    out = {}
    for ln in lines:
        b = ln.get('brand')
        if ln['src'] == 'chd' or ln['domain'] == 'ilac' or ln['kind'] != 'ok' or not ln.get('span') or b not in BRAND_NAME:
            continue
        ad, asil = yazilisi(ln), norm(BRAND_NAME[b]).split()
        sz = norm(ad).split()   # yalnız markalar.py'de yazan adlar; ortak sözcüğü varsa yalnız yazım farkı ("Elize Gold" = Elisa Gold), kısaltma ya da firma eki değil
        if compact(ad) != b and compact(ad) not in URUN_ADI and _BRAND_ALIAS.get(compact(ad)) == b and (not any(w in asil for w in sz) or (len(sz) == len(asil) and all(x[0] == y[0] for x, y in zip(sz, asil)))):
            out.setdefault(tr_title(tr_lower(ad)) if ad.isupper() else ad, b)
    return out


def brand_display(lines):
    """Her marka anahtarı için en uygun görünen ad."""
    forms = {}
    for ln in lines:
        b = ln.get('brand')
        if not b or b in BRAND_NAME:
            continue
        if ln.get('span'):
            form = yazilisi(ln)
            if form:
                forms.setdefault(b, []).append(form)
    out = dict(BRAND_NAME)
    ILAC_BRANDS.clear()
    ILAC_BRANDS.update(ln['brand'] for ln in lines if ln.get('brand') and ln['domain'] == 'ilac' and ln['cat'] == 'ilac')
    for ln in lines:
        b = ln.get('brand')
        if b and ln.get('cat') == 'ilac-firma' and b not in BRAND_NAME and b not in forms:
            name = re.split(r'\s*:|\s+[Ff][İIi]rma', ln['text'])[0]
            name = re.sub(r'(?i)\s+(i̇laç|ilaç|ilac|iLAÇ)\b.*$', '', name).strip(' .:')
            forms.setdefault(b, []).append(' '.join(tr_title(tr_lower(w)) for w in name.split()))
    for b, fl in forms.items():
        def score(f):
            has_tr = any(c in f for c in 'çğıöşüÇĞİÖŞÜ')
            mixed = f[:1].isupper() and not f.isupper()
            return (fl.count(f), has_tr, mixed, -len(f))
        best = max(set(fl), key=score)
        if best.isupper() and len(best) > 3:
            if b in ILAC_BRANDS:   # ilaç adları uluslararası: I -> i
                best = ' '.join(w[:1] + w[1:].replace('İ', 'i').replace('I', 'i').lower() for w in best.split())
            else:
                best = ' '.join(tr_title(tr_lower(w)) for w in best.split())
        out[b] = best
    return out

# ------------------------------------------------------------- eşleştirme ----
KAPSAR = re.compile(r'\b(tum|butun|cesitleri|recelleri|urunleri|urunler)\b')
# başlığı ürünü daraltan marka geneli satır: "BADEM SÜTÜ" altındaki "Alpro" yulaf içeceğini kapsamaz
KAPSAM = [(re.compile(r'^badem sut'), re.compile(r'\bbadem')), (re.compile(r'^hindistan ?cevizi unu'), re.compile(r'\bunu?\b'))]
DISLA = [(re.compile(r'garnitursuz olmasi'), re.compile(r'\b(garnitur|fasulyeli|misirli|soslu|acili)'))]


def baslik_uygun(m, ln):
    """Marka geneli m satırının başlığı ln satırındaki ürünü de kapsıyor mu?"""
    h = norm(m['h'] or '')
    parts = [norm(p) for p in re.split(r'[,;/]| ve ', ln['text']) if norm(p)] or [ln['n']]
    if len(parts) > 1 and ln['brand'] and len(parts[0].split()) <= 1:
        parts = parts[1:]
    for a, b in KAPSAM:
        if a.search(h) and not ln['generic'] and not all(b.search(p) for p in parts):
            return False
    for a, b in DISLA:
        if a.search(h) and b.search(ln['n']):
            return False
    return not any(re.search(r'\b' + re.escape(x) + r'\w*', ln['n']) for x in baslik_haric(m['h']))


# Genel ("marka X") onayın kategori dışına taşabileceği güvenli durumlar: metinde bu ifade geçiyorsa
ALT_CAT = [(re.compile(p), c) for p, c in [
    (r'\b(fasulye|mercimek|nohut) unu', 'baklagil-unu'), (r'\bsicak cikolata', 'sicak-cikolata'),
    (r'\bmisir unu', 'misir-unu'), (r'\bpirinc unu', 'pirinc-unu'), (r'\bmisir nisastasi', 'misir-nisastasi'),
    (r'\bmisir irmigi', 'irmik'), (r'\bmisir bulguru', 'bulgur'), (r'\bkarabugday unu', 'karabugday'),
    (r'\bkeci ?boynuzu (unu|ozu)', 'keciboynuzu'), (r'\bhindistan ?cevizi (unu|yagi)', 'hindistan-cevizi'),
    (r'\bkestane unu', 'kestane-unu'), (r'\bgaleta unu', 'galeta-unu'), (r'\bpatates unu', 'patates-unu'),
    (r'\bkabartma tozu', 'kabartma-tozu'), (r'\bkrem santi', 'krem-santi'), (r'\bpudra sekeri', 'pudra-sekeri'),
    (r'\bnar eksisi', 'nar-eksisi'), (r'\bkinoa unu', 'kinoa'), (r'\bteff unu', 'teff'),
    (r'\b(yogurt|kefir)\b.*\bmaya', 'yogurt-mayasi'), (r'\bpestil', 'pestil'), (r'\bbadem unu', 'badem-unu'),
    (r'\bmisir gevreg', 'misir-gevregi'), (r'\b(patlamis misir|popcorn)', 'patlamis-misir'), (r'\btarhana', 'tarhana'),
]]
# adı başka türle karışmayan ürün, başlığı hangi ailede olursa olsun odur: İstanbul "Fiero Sıcak Çikolata"yı KAHVE başlığına yazıyor
AILESIZ = {'sicak-cikolata'}


def ogeler(ln):
    """Satırın saydığı ürünler, marka adı ve ürünü ayırmayan sözler çıkarılmış: "Wefood Teff unu ve Teff tohumu" → [[teff, unu], [teff, tohumu]]"""
    marka = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']}
    if ln.get('span'):   # markanın satırdaki yazımı: "Organic Bahçe" (Organik Bahçe)
        marka |= set(ln['n'].split()[ln['span'][0]:ln['span'][1]])
    out, metin = [], ln.get('oz') or ln['text']
    haricler = [set(ad.split()) for ad in haric(metin)]   # "Sütaş Yoğurt (meyveli yoğurtlar hariç)": meyveli, satırın saydığı ürün değildir
    for p in re.split(r'[,;/()]|\s[–-]\s|–|\s(?:ve|ile|veya)\s', re.sub(r'\([^()]*(?i:hari[cç]|d[ıi][şs][ıi]nda|gluten i[çc]er)[^()]*\)', ' ', metin), flags=re.I):
        w = [t for t in strip_urls(yazim(norm(p))).split() if t not in marka and t not in GENERIC_WORDS and t not in DESC_NOISE and
             t not in _DESC_SKIP and len(t) > 1 and not re.search(r'\d', t)]
        if w and not any(set(w) <= h for h in haricler):
            out.append(w)
    return out


def dislar(m, ln):
    """m satırı ln'nin ürününü açıkça hariç tutuyor mu? "Dost Süt ürünleri (tereyağı hariç)" ↔ "Dost" / TEREYAĞI"""
    adlar = [ad.split() for ad in haric(m['text'])]
    if not adlar:
        return False
    w = [t for o in ogeler(ln) for t in o] + CAT_WORDS.get(ln['cat'], '').split()
    return any(all(any(cekimli(x, t) or cekimli(t, x) for x in w) for t in ad) for ad in adlar)


def coverage_cats(ln):
    """Satırın ürünleri hangi kategorilerde de geçer? {kategori: bütün ürünleri mi}"""
    cats, fam = {ln['cat']: True}, CAT[ln['cat']]['family']
    for rx, c in ALT_CAT:
        if rx.search(ln['n']) and (CAT[c]['family'] == fam or c in AILESIZ):
            cats[c] = True
    # "Wefood Badem Unu" (BADEM UNU başlığı) da undur: öteki listede GLUTENSİZ UNLAR altındaki "Wefood" onu da kapsar. Tanesi ve
    # köftesi un değildir: "Wefood Beyaz Kinoa, Kinoa unu, Kinoa Köftesi" kısmen kapsanır
    if fam == 'un' and ln['cat'] != 'galeta-unu':
        og = ogeler(ln)
        unlu = [any(t in ('un', 'unu', 'unlari') for t in o) for o in og]
        if any(unlu):
            cats['un'] = all(u or not any(t in HAMMADDE or t in ('koftesi', 'yagi', 'ozu', 'rendesi', 'tozu') for t in o) for u, o in zip(unlu, og))
    return cats


# birbirinin yerine geçmeyen türler: "Ali Kasap Sucukları" şiş köfteyi, "Mey Votka" rakıyı onaylamaz
AYRIK = [x.split() for x in ('sucuk salam sosis jambon kavurma doner pastirma kofte', 'raki votka cin viski likor bira sarap', 'pekmez tahin')]


def tur_catisir(m, ln):
    """Marka geneli m satırının saydığı tür ile ln satırının adını verdiği tür ayrı mı? 2 hiç uymuyor · 1 bir kısmı ("Sucuk ve Köfte" ↔ "Sucukları")"""
    def turler(n, grup):
        return {w for t in n.split() for w in grup if cekimli(t, w)}
    sonuc = 0
    for grup in AYRIK:
        a, b = turler(m['n'], grup) or turler(norm(m['h'] or ''), grup), turler(ln['n'], grup)
        if a and b and not b <= a:
            sonuc = max(sonuc, 1 if a & b else 2)
    return sonuc


def meyveli_ayri(m, ln):
    """Marka geneli "Eker Yoğurt" meyvelisini onaylamaz (Ankara: "MEYVELİ OLANLARA LÜTFEN DİKKAT EDİLSİN"); "tüm ürünleri" diyen ya da meyveliyi yazan onaylar"""
    return ln['cat'] == 'yogurt' and 'meyveli' in ln['n'].split() and 'meyveli' not in m['n'].split() and not KAPSAR.search(m['n'])


_YALIN_UN = set('un unu unlari karisim karisimi karisimlari mix'.split())


def yalin_un(ln):
    """Markanın sade glutensiz unu: "Nam Glutensiz Mix Un" = "Nam Un Glutensiz"; ekmek ve kek karışımı ya da light unu değil"""
    w = [t for o in ogeler(ln) for t in o] if ln['cat'] == 'un' else []
    return any(t.startswith('un') for t in w) and all(t in _YALIN_UN for t in w)


def tek_un(ln):
    """Sade un satırı markanın bütün unlarını onaylamaz ("Slimini Glutensiz Un"); "Yuva Glutensiz Unları", "tüm un çeşitleri" onaylar"""
    return yalin_un(ln) and not KAPSAR.search(ln['n']) and not re.search(r'\b(unlari|karisimlari)\b', ln['n'])


def product_words(ln):
    """Satırda marka adı dışında ürün kelimesi var mı? ("Danone" hayır, "Nachos Chips Casa Fiesta" evet)"""
    bw = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']}
    return [t for t in strip_urls(ln['n']).split()
            if t not in bw and t not in GENERIC_WORDS and t not in DESC_NOISE and len(t) > 1 and not t[0].isdigit()]


def match_lines(lines):
    """Her onaylı satır için diğer listede karşılığını bul."""
    idx = {}
    for ln in lines:
        if ln['kind'] != 'ok' or not ln.get('brand') or ln['domain'] == 'ilac':
            continue
        idx.setdefault(ln['brand'], []).append(ln)
    for ln in lines:
        ln['st'] = None
        ln['pair'] = []
    TOKDF.clear()
    for brand, lst in idx.items():
        for ln in lst:
            c = TOKDF.setdefault((brand, CAT[ln['cat']]['family'], ln['src']), {})
            for t in set(ln['desc_raw']) | set(ln['desc']):
                c[t] = c.get(t, 0) + 1
    for brand, lst in idx.items():
        for ln in lst:
            other = [m for m in lst if m['src'] != ln['src'] and m['domain'] == ln['domain']]
            if not other:
                ln['st'] = 'one'
                continue
            fam = CAT[ln['cat']]['family']
            cov = coverage_cats(ln)
            pairs, covered = [], False
            for m in other:   # birebir aynı ürün metni, farklı başlık altında (yalnız marka adı değil)
                if m['cat'] != ln['cat'] and CAT[m['cat']]['family'] == fam and product_words(ln) and \
                        difflib.SequenceMatcher(None, ln['n'], m['n']).ratio() >= 0.95:
                    covered = True
                    pairs.append(m['id'])
            # 1) diğer listede bu kategoride marka geneli onay
            kismi = []
            for m in other:
                if not m['generic'] or m['cat'] not in cov or not baslik_uygun(m, ln) or tur_catisir(m, ln) == 2 or meyveli_ayri(m, ln) or dislar(m, ln):
                    continue
                # "Organic Bahçe Glutensiz Un" bir üründür; markanın bütün unlarını, ekmek ve kek karışımını yalnız çıplak marka satırı onaylar
                if tek_un(m) and not yalin_un(ln):
                    if ln['cat'] == 'un':
                        kismi.append(m['id'])
                    continue
                if cov[m['cat']] and not tur_catisir(m, ln):
                    covered = True
                    pairs.append(m['id'])
                else:
                    kismi.append(m['id'])
            if ln['generic']:
                # metni diğer listedeki bir ürün satırının içinde birebir geçiyorsa ("Kinder Chocolate")
                core = ' '.join(w for w in ln['n'].split() if not CAUTION_RX.fullmatch(w))
                for m in other:
                    # yalnız marka adı ("Pastavilla") karşıdaki belirli ürünün metninde de geçer: bu, markanın tümü demek değil
                    if m['cat'] == ln['cat'] and not m['generic'] and len(core) >= 6 and core in m['n'] and \
                            (product_words(ln) or KAPSAR.search(m['n'])):
                        covered = True
                        pairs.append(m['id'])
                if covered:
                    ln['st'] = 'both'
                else:
                    same = [m for m in other if CAT[m['cat']]['family'] == fam]
                    ln['st'] = 'part' if same else 'one'
                    pairs = [m['id'] for m in same if m['cat'] == ln['cat']] or [m['id'] for m in same]
                ln['pair'] = list(dict.fromkeys(pairs))[:12]
                continue
            # 2) ürün bazında eşleşme
            whole = False
            wpairs, epairs = [], []
            for m in other:
                if m['generic']:
                    continue
                mt = lines_match(ln, m, CAT[m['cat']]['family'] == fam)
                if mt:
                    (wpairs if mt == 'whole' else epairs).append(m['id'])
                    whole = whole or mt == 'whole'
            pairs += wpairs or epairs
            # liste satırı yalnızca öğe bazında eşleştiyse: öğelerinin hepsi karşılık buldu mu?
            if not covered and not whole and pairs and ln.get('elems'):
                found = 0
                for k, e in enumerate(ln['elems']):
                    for pid in pairs:
                        pm = BY_ID[pid]
                        if pm['cat'] == ln['cat']:
                            ee, ys = e, (pm.get('elems') or [pm['desc']])
                        else:
                            er = ln.get('elems_raw') or []
                            ee = er[k] if k < len(er) else e
                            ys = pm.get('elems_raw') or [pm['desc_raw']]
                        xs = ln['elems'] if pm['cat'] == ln['cat'] else (ln.get('elems_raw') or ln['elems'])
                        if any(elem_ok(ee, y, xs, ys, ln) for y in ys):
                            found += 1
                            break
                if found < len(ln['elems']):
                    ln['st'] = 'part'
                    ln['pair'] = list(dict.fromkeys(pairs))[:12]
                    continue
            if covered or pairs:
                ln['st'] = 'both'
            else:
                same = [m for m in other if CAT[m['cat']]['family'] == fam]
                ln['st'] = 'part' if same or kismi else 'one'
                pairs = kismi or [m['id'] for m in same if m['cat'] == ln['cat']] or [m['id'] for m in same]
            ln['pair'] = list(dict.fromkeys(pairs))[:12]
    tamamla(lines, idx)
    elle_esler(lines)
    ayni_satirlar(idx)


# -------------------------------------------------------- ikinci geçiş ----
# Yukarıdaki kurallar satırı satırla karşılaştırır. Kalanlar öteki listenin SÖZÜNÜN neyi kapsadığına bakılarak bulunur.
def _onayla(ln, esler):
    if ln['st'] != 'both':
        ln['pair'] = []
    ln['st'] = 'both'
    ln['pair'] = list(dict.fromkeys(ln['pair'] + [m['id'] for m in esler]))[:12]


def _not_onayla(ln, nt, sart=False):
    """Onayı öteki derneğin bütün markalar için yazdığı not veriyor; sart: not şartlı ve şart satırın kendisinde yazmıyor"""
    ln['st'], ln['pair'], ln['serbest'] = 'both', [], nt['id']
    if sart and not ln.get('caution'):
        ln['es_sart'] = True


# markanın türdeki tümünü tek sözle onaylayan satırın karşısında, öteki listenin o türü tek sözle yazan satırı aranır; bunlar birden
# çok ürünü toplayan başlıklarda yapılmaz ("Patiswiss" / ATIŞTIRMALIK ↔ "Patisswiss Nohut Cipsi")
GENIS = set('atistirmalik kuruyemis un ekmek sos konserve pasta-malzemesi bitkisel-icecek meyve-suyu ekmek-ustu sekerleme gullac pasta tatli'.split())
# başlığın saydığı ayrı ürünler: "FASULYE – MERCİMEK-NOHUT UNU" altındaki "Kenton" üçünü birden onaylar
SAYILAN = {'baklagil-unu': 'fasulye mercimek nohut', 'pekmez-tahin': 'pekmez tahin', 'jambon': 'jambon kavurma fume', 'yogurt-mayasi': 'yogurt kefir',
           'pestil': 'pestil kome'}
_NOTR = set('on pisirilmis onpisirilmis yeni taze hazir'.split())
_BICIM = set('un sut sos seker toz su suyu harc macun yag oz'.split())   # tek başına türü söylemeyen sözler
_ES_ANLAM = {'misir-gevregi': {'corn', 'flakes', 'cornflakes', 'cornflaxes'}, 'patlamis-misir': {'patlamis', 'misir', 'popcorn'}}


def turu_yazan(ln, digerleri):
    """Marka geneli ln ("Kenton" / NOHUT UNU) ↔ öteki listenin aynı türü tek sözle yazan satırları ("Kenton Ön Pişirilmiş Nohut Unu")"""
    c = ln['cat']
    if c in GENIS or (c not in TUR and c not in SAYILAN):
        return []
    # başlık "KARABUĞDAY GREÇKA" ise un, "HİNDİSTAN CEVİZİ UNU" ise yağ onaylı sayılmaz: biçimi başlık söyler
    bas = set(norm(re.split(r'[(]', ln['h'] or '')[0]).split()) - {'ve'}
    tw = (set(CAT_WORDS.get(c, '').split()) - MULTI_FORM.get(c, set())) | _ES_ANLAM.get(c, set()) | bas
    asil = (set(re.split(r'[ >|!~]', TUR.get(c, ''))) | set(SAYILAN.get(c, '').split())) - _BICIM - {''}
    es, var = [], set()
    for m in digerleri:
        for o in ogeler(m):
            o = [t for t in o if t not in _NOTR]
            v = {w for t in o for w in tw if cekimli(t, w)}
            if o and all(any(cekimli(t, w) for w in tw) for t in o) and (m['cat'] == c or any(cekimli(w, x) for w in v for x in asil)):
                es.append(m)
                var |= v
                break
    gerek = {w for w in SAYILAN.get(c, '').split() if w in bas}
    return es if gerek <= var else []


# "Dost Süt ürünleri", "Dalgıçlar Tüm ürünleri": hangi başlıkta yazarsa yazsın markanın sade süt ürünlerinin hepsi
SADE_SUT = set('sut ayran yogurt kefir peynir lor labne kaymak krema tereyagi'.split())
_KAPSAYAN = set('tum butun hepsi sut urunleri urunlerinin urunler cesitleri dogal organik ciftligi'.split())   # "Ekici Peynir … tüm ürünleri" yalnız peynirdir
# sade sayılan çeşit sözleri; başka bir söz ("çilekli", "bisküvili") varsa ürün sade değildir
SADE = set('''sade klasik dogal organik geleneksel koy yayla ciftlik taze olgun eski inek keci koyun manda tam yarim yagli yagsiz light laktozsuz laktozlu suzme
kaymakli tuzlu tuzsuz yayik uht pastorize gunluk beyaz kasar tulum hellim dil orgu cecil lor akgida ak gida ciftligi sutun'''.split())


def kapsayan_soz(ln):
    n = norm(re.sub(r'\([^)]*\)?|(?i:dikkat).*', ' ', ln['text']))
    marka = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']}
    w = [t for t in n.split() if t not in marka]
    # "Kebir Süt tüm çeşitleri" (PEYNİR) öyle değildir: Ankara aynı sözü "Kebir Süt Tüm peynir çeşitleri" diye yazıyor
    return ln['cat'] in SADE_SUT and any(t.startswith('urunler') for t in w) and ('sut' in w or any(t in ('tum', 'butun') for t in w)) and \
        all(t in _KAPSAYAN or len(t) < 3 for t in w)


PEYNIRLER = {'peynir', 'lor', 'labne'}


def genel_soz(m, ln):
    """m, ln'yi başka başlıkta yazan geniş bir sözle mi onaylıyor? "Otat tüm ürünleri" İstanbul'un PEYNİR başlığında yazıyor; sütünün adını
    yazmıyor. Söz kesin değildir: aynı liste "Atatürk Orman Çiftliği tüm ürünleri" derken dondurmasını "kapalı plastik" diye ayırıyor"""
    return kapsayan_soz(m) and m['cat'] != ln['cat'] and not (m['cat'] == 'peynir' and ln['cat'] in PEYNIRLER)


# şartlı notu her markanın ürününe uyan türler. Ötekilerde not yalnız bir çeşidi anlatır ("çekirdek halde satılıp öğüttüğümüz kahveler",
# "karabuğday ayıklanıp yıkandıktan sonra"): uyan satırlar elle yazılır (raw/esler.json)
SARTLI_NOT = {'sut', 'ayran', 'yogurt', 'peynir', 'margarin'}


# "bütün markalar serbest" notu türün kendisi içindir: "Bisküvi Parçacıklı Limonata"yı kapsamaz
KATKILI = re.compile(r'\b(?:' + UNLU.pattern + r'|tahil\w*|yulaf\w*|malt\w*|musli\w*|granola\w*|gevre\w*|parcacik\w*|parca\w*|dolgulu|kaplama\w*)')


def meyveli(ln):
    return ln['cat'] == 'yogurt' and 'meyveli' in ln['n'].split()


def sade(ln):
    tw = {w for c in SADE_SUT | {ln['cat']} for w in CAT_WORDS.get(c, '').split()}
    return all(t in SADE or any(cekimli(t, w) or t == w for w in tw) for o in ogeler(ln) for t in o)


def tamamla(lines, idx):
    """Eşi kalan satırlar için: türü tek sözle yazan satır, "bütün süt ürünleri" sözü ve kategorinin "tüm markalar serbesttir" notu"""
    notlar = {}
    for ln in lines:
        if ln['kind'] == 'note' and ln.get('af') and ln['src'] != 'chd':
            notlar.setdefault((ln['src'], ln['cat']), []).append(ln)
    okunacak, uyarili = ({(ln['src'], ln['brand']) for ln in lines if ln['kind'] == k and ln.get('brand')} for k in ('read', 'warn'))
    for brand, lst in idx.items():
        for ln in lst:
            if ln['st'] == 'both':
                continue
            other = [m for m in lst if m['src'] != ln['src'] and m['domain'] == ln['domain']]
            es = turu_yazan(ln, [m for m in other if CAT[m['cat']]['family'] == CAT[ln['cat']]['family'] or ln['cat'] in AILESIZ]) if ln['generic'] else []
            if not es and yalin_un(ln):
                es = [m for m in other if yalin_un(m)]
            if not es and ln['cat'] in SADE_SUT and not kapsayan_soz(ln):
                # "Sek'in tüm ürünleri" meyveli yoğurdunu da onaylar, "Dost Süt ürünleri" yalnız sade olanları
                es = [m for m in other if kapsayan_soz(m) and (sade(ln) or (meyveli(ln) and re.search(r'\b(tum|butun)\b', m['n'])))]
            es = [m for m in es if not dislar(m, ln)]
            genel = es and all(genel_soz(m, ln) for m in es)
            if es and not genel:
                _onayla(ln, es)
                continue
            # öteki dernek bu türde BÜTÜN markaları serbest sayıyor (Ankara / TEREYAĞI: "Tüm markalar serbesttir"): markanın adını yazmasa da
            # onaylıyor. Not şartlıysa ("Üzeri okunmak suretiyle tüm sütler serbest") ya da dernek bu markayı "etiketini okuyun" diye
            # ayırmışsa (Sana, Becel) onay da şartlıdır: ürün iki listede ama sarı. Dernek marka için gluten uyarısı yazmışsa not geçmez
            nt = notlar.get(('ank' if ln['src'] == 'ist' else 'ist', ln['cat']), [])
            if nt and (nt[0]['src'], brand) in uyarili:
                nt = []
            sartli = next((x for x in nt if x['af'] == 2), nt[0] if nt and (nt[0]['src'], brand) in okunacak else None)
            if nt and sartli is None and (sade(ln) if ln['cat'] in SADE_SUT else not KATKILI.search(ln['n'])):
                _not_onayla(ln, nt[0])
            elif genel:   # şartsız not yoksa başka başlıktaki geniş söz: iki listede ama şartlı (es_sartlari)
                _onayla(ln, es)
            elif sartli is not None and ln['cat'] in SARTLI_NOT and not meyveli(ln):
                _not_onayla(ln, sartli, True)


def ayni_satirlar(idx):
    """Aynı dernek aynı ürünü iki başlığa yazmışsa ("Sante01 Glutensiz Hamburger Ekmeği" hem atıştırmalık hem ekmek) karar da aynıdır"""
    for lst in idx.values():
        ayni = {}
        for ln in lst:
            if not ln['generic'] and product_words(ln):
                ayni.setdefault((ln['src'], ln['n']), []).append(ln)
        for g in ayni.values():
            iki = next((ln for ln in g if ln['st'] == 'both'), None)
            for ln in g if iki else []:
                if ln['st'] != 'both':
                    ln['st'], ln['pair'] = 'both', list(iki['pair'])
                    ln.update({k: iki[k] for k in ('serbest', 'es_sart') if iki.get(k) is not None})


# Kuralların çözemediği, elle okunup eşleştirilmiş satırlar: raw/esler.json (alanları orada yazar). Metin listede değişirse kayıt kendiliğinden düşer.
ESLER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'raw', 'esler.json')


DUSEN = []   # son derlemede kullanılamayan kayıtlar (listede metni değişmiş); günlük kontrol raporuna yazılır


def esler_oku(yol):
    """Kayıtlar "iki listede" kararını hem verir hem geri alır: dosya eksik ya da bozuksa derleme durur, yanlış karar yayınlanmaz"""
    with open(yol, encoding='utf-8') as f:
        d = json.load(f)
    kayitlar = d.get('esler') if isinstance(d, dict) else None
    if not isinstance(kayitlar, list):
        raise ValueError('esler.json: "esler" listesi yok')
    for k in kayitlar:
        def metinler(x):
            return isinstance(x, list) and x and all(isinstance(t, str) and t.strip() for t in x)
        if not (isinstance(k, dict) and set(k) <= {'ist', 'ank', 'ist_not', 'ank_not', 'sart', 'tam', 'kismi', 'kat', 'marka', 'not'} and
                all(metinler(k[a]) for a in ('ist', 'ank', 'kat') if a in k) and all(isinstance(k[a], str) and k[a].strip() for a in ('ist_not', 'ank_not', 'marka') if a in k) and
                isinstance(k.get('not'), str) and all(isinstance(k.get(a, []), list) and set(k.get(a, [])) <= {'ist', 'ank'} for a in ('tam', 'kismi')) and
                'tam' in k and (k['tam'] or k.get('kismi')) and not set(k['tam']) & set(k.get('kismi', [])) and
                ('ist' in k) + ('ist_not' in k) == 1 and ('ank' in k) + ('ank_not' in k) == 1 and ('ist' in k or 'ank' in k)):
            raise ValueError('esler.json: bozuk kayıt: ' + json.dumps(k, ensure_ascii=False)[:200])
    return kayitlar


def elle_esler(lines, yol=None):
    kayitlar = esler_oku(yol or ESLER)
    DUSEN.clear()
    yer, notlar = {}, {}
    for ln in lines:
        if ln['kind'] == 'ok' and ln.get('brand'):
            yer.setdefault((ln['src'], norm(ln['text'])), []).append(ln)
        elif ln['kind'] == 'note' and ln['src'] != 'chd':
            notlar.setdefault((ln['src'], norm(ln['text'])), []).append(ln)
    for k in kayitlar:
        suz = [ln for s in ('ist', 'ank') for t in k.get(s, ()) for ln in yer.get((s, norm(t)), [])
               if ('kat' not in k or ln['cat'] in k['kat']) and ('marka' not in k or ln['brand'] == compact(k['marka']))]
        ist, ank = ([ln for ln in suz if ln['src'] == s] for s in ('ist', 'ank'))
        nt = [ln for s in ('ist', 'ank') if s + '_not' in k for ln in notlar.get((s, norm(k[s + '_not'])), [])]
        eksik = [t for s in ('ist', 'ank') for t in k.get(s, ()) if not any(ln['src'] == s and norm(ln['text']) == norm(t) for ln in suz)] + \
            [k[s] for s in ('ist_not', 'ank_not') if s in k and not nt]
        tam, kismi = set(k['tam']), set(k.get('kismi', ()))
        if eksik:   # bir satırı bile değişen kayıt onay vermez: elle verilen karar o metne aitti
            print('esler.json: listede bulunamayan satır, kayıt kullanılmadı:', ' | '.join(eksik)[:160], file=sys.stderr)
            DUSEN.append(eksik[0][:160])
            for ln in ist + ank:   # ama "kısmen" kararı kalır: kural bu satıra yanlışlıkla "iki listede" dediği için yazılmıştı
                if ln['src'] in kismi and ln['st'] == 'both':
                    ln['st'] = 'part'
                    ln.pop('serbest', None)
            continue
        if nt:   # onayı öteki derneğin bütün markalar için yazdığı not veriyor
            for ln in ist + ank:
                _not_onayla(ln, nt[0], k.get('sart', True))
            continue
        for src, ben, o in (('ist', ist, ank), ('ank', ank, ist)):
            for ln in ben:
                if src in tam:
                    _onayla(ln, o)
                    if not ln.get('caution') and all(m.get('caution') for m in o):
                        ln['es_sart'] = True
                elif src in kismi or (tam and ln['st'] != 'both'):   # kuralın bulduğu öteki eşler silinmez
                    ln['pair'] = list(dict.fromkeys([m['id'] for m in o] + (ln['pair'] if ln['st'] == 'part' else [])))[:12]
                    ln['st'] = 'part'
                    ln.pop('serbest', None)
                    if not tam:   # kayıt "aynı ürün değil" diyor: karşı satır da bunu eşi saymaz ("Kazandibi" ↔ "Tavuk Göğsülü Kazandibi")
                        for m in o:
                            if m['src'] not in kismi:
                                m['pair'] = [i for i in m['pair'] if i != ln['id']]


def match_ilac(lines):
    """İlaçlar: İstanbul'daki her ilacın adı (ilac_adi) Ankara metninde geçiyor mu? (ve tersi)"""
    ist = [ln for ln in lines if ln['domain'] == 'ilac' and ln['src'] == 'ist' and ln['kind'] == 'ok']
    ank = [ln for ln in lines if ln['domain'] == 'ilac' and ln['src'] == 'ank' and ln['kind'] == 'ok']
    ank_text = ' ' + ' '.join(ln['n'] for ln in ank) + ' '
    ist_text = ' ' + ' '.join(ln['n'] for ln in ist) + ' '
    for ln in ist + ank:
        ln['st'], ln['pair'] = 'one', []
    for ln in ist:
        if ln['cat'] == 'ilac-firma':
            for m in ank:
                if m['cat'] == 'ilac-firma' and m['brand'] and (m['brand'] == ln['brand'] or
                                                                fuzzkey(m['brand']) == fuzzkey(ln['brand'])):
                    ln['st'] = 'both'
                    ln['pair'].append(m['id'])
                    m['st'] = 'both'
                    m['pair'].append(ln['id'])
            continue
        key = ' '.join(ilac_adi(ln['n']))
        if key and len(key) >= 3 and (' ' + key + ' ') in ank_text:
            ln['st'] = 'both'
    for m in ank:
        if m['cat'] == 'ilac' and m['st'] != 'both':
            # Ankara satırı uzun bir liste olabilir: içindeki adların İstanbul'da geçme oranı
            # "12,5 mg" ondalık sayıdır; "Lev-End Oral Çözelti, 100 mg/ml 300 ml"de virgülden sonrası dozdur: liste değil
            names = [x for x in re.split(r'(?<!\d),|,(?!\d)|;', m['text']) if re.match(r'(?:%\S+\s+)?[a-z]{2}', norm(x))]
            if len(names) <= 1:
                key = ' '.join(ilac_adi(m['n']))
                if key and (' ' + key + ' ') in ist_text:
                    m['st'] = 'both'
            else:
                m['st'] = 'mixed'
