# -*- coding: utf-8 -*-
"""Derleme: sayfalardan data.json'a; kalıcı ürün numaraları (u) ve haftalık değişiklik kaydı.

İki dernek listesi (İstanbul: Çölyakla Yaşam, Ankara: Çölyak Derneği) birbiriyle eşleştirilir ve yeşil/sarı kararı
onlardan çıkar. Üçüncü liste (Çölyak Hastaları Derneği, İstanbul) BİLGİ amaçlıdır: satırları ayrıca işlenir, iki
listenin sonuçlarına dokunmaz (add_chd). Tek istisna: bu liste bir ürün için açıkça "gluten içerir" diyorsa,
iki listedeki aynı ürünün satırı çelişkili olarak işaretlenir ('x'), ön yüz onu yeşil göstermez.
"""
import datetime
import re

from .metin import fuzzkey, norm, stem, tr_title
from .kategoriler import CAT, CAT_WORDS, GENERIC_WORDS
from .markalar import BRAND_NAME, detect_brand
from .ortak import ALL_FREE_RX, BY_ID, DESC_NOISE, INVENTORY
from .ayristir import parse_ank, parse_ist_gida, parse_ist_simple
from .chd import parse_chd_ilac, parse_chd_list, parse_chd_venues
from .mekan import GN_SOURCE, assign_numbers, build_venues
from .zenginlestir import assign_brand, classify, descriptor, elements, is_generic, strip_urls
from .esles import brand_display, match_ilac, match_lines, unify_brands


# --------------------------------------------------------------- çıktı ----
PIPELINE_VERSION = 5   # 4: her satırda kalıcı ürün numarası (u); 5: Çölyak Hastaları Derneği (bilgi) ve çelişki (x)
SOURCES = {
    'ist': {'name': 'Çölyakla Yaşam Derneği', 'city': 'İstanbul'},
    'ank': {'name': 'Çölyak Derneği', 'city': 'Ankara'},
    'chd': {'name': 'Çölyak Hastaları Derneği', 'city': 'İstanbul', 'bilgi': 1},
}
PAGE_TITLES = (('ist_gida', 'ist', 'Glutensiz Gıdalar'), ('ist_ilac', 'ist', 'Glutensiz İlaçlar'),
               ('ist_kozmetik', 'ist', 'Makyaj ve Bakım'), ('ist_takviye', 'ist', 'Tıbbi Gıda Destekleri'),
               ('ank', 'ank', 'Glutensiz Yiyecek, İçecek ve İlaç Listesi'),
               ('chd_gida', 'chd', 'Glutensiz Yiyecekler'), ('chd_icecek', 'chd', 'Glutensiz İçecekler'),
               ('chd_ilac', 'chd', 'Glutensiz İlaçlar'), ('chd_kafe', 'chd', 'Belediyelerin Glutensiz Kafeleri'),
               ('chd_mekan', 'chd', 'Glutensiz Mekânlar'))
CHD_KEYS = ('chd_gida', 'chd_icecek', 'chd_ilac', 'chd_kafe', 'chd_mekan')

def build(pages, prev=None):
    lines = []
    lines += parse_ist_gida(pages['ist_gida'][0])
    lines += parse_ist_simple(pages['ist_ilac'][0], 'ilac', 'ilac')
    lines += parse_ist_simple(pages['ist_kozmetik'][0], 'kozmetik', 'sampuan')
    lines += parse_ist_simple(pages['ist_takviye'][0], 'takviye', 'takviye')
    ank_lines, extras = parse_ank(pages['ank'][0])
    lines += ank_lines
    for i, ln in enumerate(lines):
        ln['id'] = i
        classify(ln)
    # 1. geçiş: bağlamsız marka envanteri (kaç satırda ilk kelime olarak geçiyor)
    INVENTORY.clear()
    for ln in lines:
        if ln['kind'] in ('ok', 'read') and ln['domain'] != 'ilac':
            k, _ = detect_brand(ln['n'])
            if k:
                INVENTORY[k] = INVENTORY.get(k, 0) + 1
    # 2. geçiş: bağlam markalarıyla birlikte ata
    for ln in lines:
        assign_brand(ln)
    for ln in lines:
        if ln['kind'] == 'note' and ALL_FREE_RX.search(ln['n']):
            ln['af'] = True
    unify_brands(lines)
    BY_ID.clear()
    for ln in lines:
        BY_ID[ln['id']] = ln
        if ln['kind'] == 'ok' and ln.get('brand') and ln['domain'] != 'ilac':
            ln['desc'] = descriptor(ln)
            ln['generic'] = is_generic(ln, ln['desc'])
            ln['elems'] = elements(ln) if not ln['generic'] else []
            ln['desc_raw'] = descriptor(ln, False)
            ln['elems_raw'] = elements(ln, False) if not ln['generic'] else []
        else:
            ln['desc'], ln['generic'], ln['elems'], ln['desc_raw'], ln['elems_raw'] = [], False, [], [], []
    match_lines(lines)
    match_ilac(lines)
    disp = brand_display(lines)
    lines += add_chd(pages, lines, disp, extras)

    # marka × kategori grupları (karar yalnızca İstanbul ve Ankara satırlarından; ÇHD satırları bilgi)
    groups = {}
    for ln in lines:
        if ln['kind'] not in ('ok', 'read', 'warn') or not ln.get('brand'):
            continue
        g = groups.setdefault((ln['brand'], ln['cat']), {'b': ln['brand'], 'c': ln['cat'], 'ist': [], 'ank': []})
        g.setdefault(ln['src'], []).append(ln['id'])
    by_id = {ln['id']: ln for ln in lines}
    for g in groups.values():
        sts = [by_id[i]['st'] for i in g['ist'] + g['ank'] if by_id[i]['kind'] == 'ok']
        if 'both' in sts:
            g['st'] = 'both'
        elif 'part' in sts:
            g['st'] = 'part'
        elif g['ist'] and g['ank']:
            g['st'] = 'both' if CAT[g['c']]['domain'] == 'ilac' else 'part'
        elif g['ist']:
            g['st'] = 'ist'
        elif g['ank']:
            g['st'] = 'ank'
        else:
            g['st'] = 'chd'

    srcs = {}
    for key, src, title in PAGE_TITLES:
        if key not in pages:
            continue
        p = pages[key][0]
        srcs.setdefault(src, dict(SOURCES[src], pages=[]))['pages'].append(
            {'title': title, 'url': p['link'], 'modified': p['modified'][:10]})

    out_lines = []
    heads, head_idx = [], {}
    for ln in lines:
        h = ln['h'] or ''
        if h not in head_idx:
            head_idx[h] = len(heads)
            heads.append(h)
        rec = {'i': ln['id'], 's': ln['src'], 'c': ln['cat'], 't': ln['text'], 'h': head_idx[h],
               'k': ln['kind']}   # 'u' (kalıcı ürün numarası) aşağıda assign_uids ile eklenir
        if ln.get('brand'):
            rec['b'] = ln['brand']
        if ln.get('st'):
            rec['st'] = ln['st']
        if ln.get('pair'):
            rec['p'] = ln['pair']
        if ln.get('generic'):
            rec['g'] = 1
        if ln.get('caution'):
            rec['w'] = 1
        if ln.get('af'):
            rec['af'] = 1
        if ln.get('cx'):
            rec['x'] = sorted(set(ln['cx']))[:12]
        out_lines.append(rec)

    for key, kind in (('chd_kafe', 'kafe'), ('chd_mekan', 'mekan')):
        if key in pages:
            extras[key] = parse_chd_venues(pages[key][0], kind)
    # mekânlar: iki derneğin mekân bölümleri ve Glutensiz Nokta tek listede (aynı mekân birleşir)
    extras['mekanlar'] = build_venues(extras)
    for key in ('chd_kafe', 'chd_mekan', 'mekan', 'otel'):
        extras.pop(key, None)
    if any('gn' in v['k'] for v in extras['mekanlar']):
        srcs['gn'] = GN_SOURCE
    used_brands = {ln['brand'] for ln in lines if ln.get('brand')}
    data = {
        'v': PIPELINE_VERSION,
        'generated': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).isoformat(
            timespec='minutes'),
        'sources': srcs,
        'cats': [{'id': c['id'], 'n': c['name'], 'd': c['domain']} for c in CAT.values()],
        'brands': {b: disp.get(b, b) for b in sorted(used_brands)},
        'heads': heads,
        'lines': out_lines,
        'groups': sorted(groups.values(), key=lambda g: (g['b'], g['c'])),
        'extras': extras,
        'changes': [],
    }
    data['son_u'] = assign_uids(out_lines, prev, data['brands'], {c['id']: c['d'] for c in data['cats']})
    data['son_m'] = assign_numbers(extras['mekanlar'], prev)   # mekân notları bu numaraya bağlı
    data['changes'] = diff_changes(data, prev)
    data['checked'] = data['generated']
    return data, lines


# ------------------------------------------------- Çölyak Hastaları Derneği ----
def add_chd(pages, lines, disp, extras):
    """Çölyak Hastaları Derneği satırlarını İstanbul/Ankara sonuçlarına dokunmadan hazırlar (bilgi amaçlı).

    Sayfalar yoksa (eski kayıt) boş liste döner. Satır kimlikleri İstanbul/Ankara satırlarının ardından gelir.
    Marka ve kategori yiyecek/içecek ayrıştırıcısında (chd.parse_chd_list) sayfanın blok yapısına göre belirlenir;
    İstanbul/Ankara'daki markalar aynı anahtarla yazılır (aynı kartta görünsün diye). Çelişkiler find_conflicts'te.
    """
    if not all(k in pages for k in ('chd_gida', 'chd_icecek', 'chd_ilac')):
        return []
    core = {'names': {}, 'count': {}, 'cats': {}}
    for ln in lines:
        b = ln.get('brand')
        if b and ln['kind'] in ('ok', 'read', 'warn') and ln['domain'] != 'ilac':
            core['names'][b] = disp.get(b, b)
            core['count'][b] = core['count'].get(b, 0) + 1
            core['cats'].setdefault(b, set()).add(ln['cat'])
    chd = parse_chd_list(pages['chd_gida'][0], True, core) + parse_chd_list(pages['chd_icecek'][0], False, core) + \
        parse_chd_ilac(pages['chd_ilac'][0])
    base = len(lines)
    for k, ln in enumerate(chd):
        ln['id'] = base + k
        classify(ln)
    names = {}
    for ln in chd:
        if ln['domain'] == 'ilac':
            assign_brand(ln)
        else:
            ln['brand'], ln['span'] = ln.get('bk'), None
            if ln['brand'] and ln['kind'] == 'note':
                ln['kind'] = 'ok'   # ayrıştırıcı markalı satırı not saymadı ("Firmamızda gluten içerikli … bulunmamaktadır")
            if ln['brand'] and ln.get('bdisp'):
                names.setdefault(ln['brand'], ln['bdisp'])
            if ln['brand'] is None and ln['kind'] in ('ok', 'read'):
                ln['kind'] = 'note'   # markasız satır ("Türk kahvesi", "Matcha çayı"): kategoride genel bilgi olarak
        b = ln.get('brand')
        if b and b not in BRAND_NAME and b not in core['names'] and \
                (len(b) < 3 or not re.search(r'[a-z]{2}', b) or b in CHD_NOT_BRAND):
            ln['brand'] = None   # "%50 kakaolu …", "si", "yazıyorsa": marka değil
        if ln['kind'] == 'note' and ALL_FREE_RX.search(ln['n']):
            ln['af'] = True
    known = {}
    for ln in lines:
        if ln.get('brand'):
            known.setdefault(fuzzkey(ln['brand']), ln['brand'])
    for ln in chd:
        b = ln.get('brand')
        if b and b not in BRAND_NAME and b not in known.values() and fuzzkey(b) in known:
            ln['brand'] = known[fuzzkey(b)]
    for ln in chd:
        BY_ID[ln['id']] = ln
        ln['st'], ln['pair'] = None, []
        if ln['kind'] in ('ok', 'warn') and ln.get('brand') and ln['domain'] != 'ilac':
            ln['desc'] = descriptor(ln)
            ln['generic'] = ln['kind'] == 'ok' and is_generic(ln, ln['desc'])
        else:
            ln['desc'], ln['generic'] = [], False
    find_conflicts(lines, chd)
    cd = brand_display([ln for ln in chd if ln['domain'] == 'ilac'])
    for ln in chd:
        b = ln.get('brand')
        if b and b not in disp:
            disp[b] = names.get(b) or cd.get(b) or tr_title(b)
    return chd


CHD_NOT_BRAND = set('''islenmemis bircok yaziyorsa uzerinde uzerine icerik urun urunler urunleri marketlerde satilan
glutensiz bunlarin bunlar her tum butun hepsi bazi diger'''.split())
CONFLICT_STOP = set('''gluten icerir iceren iceriyor icermektedir icerebilir icerebilmektedir glutenli bugday protein
proteini kodlu kod urunlerimiz urunleri urunu urunler eser iz miktarda miktar almayiniz almayin yemeyin bunyesinde
sakin artik dikkat bar'''.split())


_CATW = {w for v in CAT_WORDS.values() for w in v.split()}


def _ctoks(ln, cat_words=False):
    """Çelişki karşılaştırması için ürün kelimeleri (marka, genel kelimeler, ölçüler ve uyarı kelimeleri hariç);
    cat_words=False ise kategori adları da ("sos", "suyu", "chocolate") — örtüşme ölçüsü bunlarla şişmesin."""
    bw = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']}
    out = set()
    for t in strip_urls(ln['n']).split():
        if t in bw or t in GENERIC_WORDS or t in DESC_NOISE or t in CONFLICT_STOP or len(t) < 3 or t[0].isdigit() or \
                (t in _CATW and not cat_words):
            continue
        out.add(stem(t))
    return out


def find_conflicts(lines, chd):
    """ÇHD'nin "gluten içerir" satırı ↔ İstanbul/Ankara'nın onay satırı: aynı marka, aynı kategori ailesi ve
    aynı ürün (ürün kelimeleri örtüşüyor) ya da marka geneli onay. İki tarafa da 'cx' (karşı satır kimlikleri) yazar.

    Temkin: İstanbul/Ankara satırı ürünü zaten bir şarta bağlıyorsa ("barbunya pilaki hariç") ya da aynı liste o
    marka için kendi uyarısını yazıyorsa (Mabel'in kodlu ürünleri) çelişki sayılmaz.
    """
    by_b = {}
    for ln in lines:
        if ln['kind'] == 'ok' and ln.get('brand') and ln['domain'] != 'ilac':
            by_b.setdefault(ln['brand'], []).append(ln)
    warned = {(ln['src'], ln['brand'], CAT[ln['cat']]['family']) for ln in lines
              if ln['kind'] == 'warn' and ln.get('brand')}
    for w in chd:
        if w['kind'] != 'warn' or not w.get('brand') or w['domain'] == 'ilac':
            continue
        wt = _ctoks(w)
        if not wt:
            continue   # yalnızca başlık: "KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:"
        fam = CAT[w['cat']]['family']
        for m in by_b.get(w['brand'], []):
            if CAT[m['cat']]['family'] != fam or (m['src'], m['brand'], fam) in warned:
                continue
            mt = _ctoks(m)
            if not _ctoks(m, True):
                hit = m['cat'] == w['cat']   # marka geneli onay ("Dimes") ↔ aynı kategoride markanın bir ürünü
            elif not mt:
                hit = False   # yalnız kategori adı: "Kinder Chocolate" bir üründür, marka geneli değil
            else:
                common = wt & mt
                hit = bool(common) and (wt <= mt or len(common) >= 2) and not m.get('caution')
            if hit:
                m.setdefault('cx', []).append(w['id'])
                w.setdefault('cx', []).append(m['id'])


UID_STOP = {'ve', 'ile', 'mg', 'ml', 'gr', 'kg', 'lt', 'cl', 'iu'}
# gıda ve kozmetikte gramaj/hacim aynı ürünün farklı yazımıdır; ilaç ve takviyede doz ayrı üründür
UID_OLCU = re.compile(r'^\d+(?:[.,]\d+)?(?:g|gr|kg|ml|cl|lt|l|cc|adet)?$')


def assign_uids(out_lines, prev, brands, cat_domain):
    """Her satıra kalıcı ürün numarası (u) verir; tepkiler ve kişisel kayıtlar bu numaraya bağlanır.

    Önceki haftanın verisiyle eşleştirir:
      1) aynı kaynak ve aynı metin (önce aynı kategoride) → aynı numara;
      2) kalanlar: aynı kaynak, aynı marka ve aynı alanda metni en benzer satır → numarayı devralır
         (yazımı değişmiş satır; gıda ve kozmetikte gramaj farkı sayılmaz). Benzerlik en az 0.6 ve ikinci adaydan en az 0.15 fazla olmalı;
         emin değilse devralmaz, satır yeni ürün sayılır;
      3) kalanlara yeni numara. Numaralar hiçbir zaman yeniden kullanılmaz (son_u).
    Döndürür: şimdiye kadar verilmiş en büyük numara.
    """
    from collections import defaultdict, deque
    prev = prev or {}
    old = [l for l in prev.get('lines', []) if isinstance(l.get('u'), int)]
    son = max([int(prev.get('son_u') or 0)] + [l['u'] for l in old])
    allb = dict(prev.get('brands') or {}); allb.update(brands or {})
    used = set()

    def take(q):
        while q:
            u = q.popleft()
            if u not in used:
                used.add(u)
                return u
        return None
    by_text_cat, by_text = defaultdict(deque), defaultdict(deque)
    for l in old:
        k = (l['s'], norm(l['t']))
        by_text_cat[k + (l['c'],)].append(l['u'])
        by_text[k].append(l['u'])
    for l in out_lines:
        l.pop('u', None)
        u = take(by_text_cat[(l['s'], norm(l['t']), l['c'])])
        if u is not None:
            l['u'] = u
    for l in out_lines:
        if 'u' not in l:
            u = take(by_text[(l['s'], norm(l['t']))])
            if u is not None:
                l['u'] = u

    def toks(l):
        bw = set(norm(allb.get(l.get('b'), '') or '').split())
        olcu = cat_domain.get(l['c']) in ('gida', 'kozmetik')
        return {w for w in norm(l['t']).split()
                if len(w) > 1 and w not in UID_STOP and w not in bw and not (olcu and UID_OLCU.match(w))}
    bucket = defaultdict(list)
    for l in old:
        if l['u'] not in used:
            bucket[(l['s'], l.get('b') or '', cat_domain.get(l['c']))].append((l['u'], toks(l)))
    pairs = []
    for l in out_lines:
        if 'u' in l:
            continue
        a = toks(l)
        cands = bucket.get((l['s'], l.get('b') or '', cat_domain.get(l['c'])), [])
        if not a or not cands:
            continue
        scored = sorted(((len(a & b) / len(a | b), u) for u, b in cands if b), reverse=True)
        if not scored:
            continue
        best, u = scored[0]
        second = scored[1][0] if len(scored) > 1 else 0.0
        if best >= 0.6 and best - second >= 0.15:
            pairs.append((best, u, l))
    for best, u, l in sorted(pairs, key=lambda x: -x[0]):
        if u not in used and 'u' not in l:
            used.add(u)
            l['u'] = u
    for l in out_lines:
        if 'u' not in l:
            son += 1
            l['u'] = son
    return son


def diff_changes(new, prev):
    history = list(prev.get('changes', [])) if prev else []
    if not prev:
        return history
    known = set((prev.get('sources') or {}).keys()) or {'ist', 'ank'}

    def keyset(d):   # önceki listede hiç olmayan kaynak (yeni eklenen dernek) değişiklik sayılmaz
        return {(l['s'], norm(l['t'])): l for l in d['lines'] if l['k'] in ('ok', 'read', 'warn') and l['s'] in known}
    a, b = keyset(prev), keyset(new)
    added = [b[k] for k in b.keys() - a.keys()]
    removed = [a[k] for k in a.keys() - b.keys()]
    if added or removed:
        entry = {'date': new['generated'][:10],
                 'added': [{'s': l['s'], 't': l['t'], 'c': l['c']} for l in added][:400],
                 'removed': [{'s': l['s'], 't': l['t'], 'c': l['c']} for l in removed][:400]}
        history = [entry] + history
    return history[:12]
