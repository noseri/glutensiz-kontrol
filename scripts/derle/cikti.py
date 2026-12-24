# -*- coding: utf-8 -*-
"""Derleme: sayfalardan data.json'a; kalıcı ürün numaraları (u) ve değişiklik kaydı.

İki dernek listesi (İstanbul: Çölyakla Yaşam, Ankara: Çölyak Derneği) birbiriyle eşleştirilir ve yeşil/sarı kararı
onlardan çıkar. Üçüncü liste (Çölyak Hastaları Derneği, İstanbul) BİLGİ amaçlıdır: satırları ayrıca işlenir, iki
listenin sonuçlarına dokunmaz (add_chd). Tek istisna: bu liste bir ürün için açıkça "gluten içerir" diyorsa,
iki listedeki aynı ürünün satırı çelişkili olarak işaretlenir ('x'), ön yüz onu yeşil göstermez.
"""
import datetime
import re
import sys
from collections import Counter, defaultdict

from .metin import compact, fuzzkey, norm, stem, tr_title
from .kategoriler import AYRI, BUGDAYLI, CAT, CAT_WORDS, CAUTION_RX, GENERIC_WORDS, HAMMADDE, SAYAR, TUR, TUR_SOZ, UNLU, UNLU_TUR, WARN_RX
from .markalar import ARAMA_ADI, BRAND_NAME, MARKA_NOT, detect_brand
from .ortak import BY_ID, DESC_NOISE, INVENTORY
from .ayristir import markalari_ayir, parse_ank, parse_ist_gida, parse_ist_simple
from .chd import parse_chd_ilac, parse_chd_list, parse_chd_venues
from .mekan import GN_SOURCE, assign_numbers, build_venues
from .yemek import ne_yenir
from .sart import ISARET, SUPHE, baslik_haric, baslik_kosulu, cesit_disi, etiketi_yok_say, genel_sart, haric, haric_adlar, serbest, uyari_markasi, yalniz_glutensiz
from .zenginlestir import FLAVOR, FORM, _DESC_SKIP, assign_brand, classify, descriptor, elements, is_generic, strip_urls
from .esles import brand_display, genel_soz, kapsayan_soz, match_ilac, match_lines, takma_adlar, tek_un, unify_brands


# --------------------------------------------------------------- çıktı ----
PIPELINE_VERSION = 7   # 4: her satırda kalıcı ürün numarası (u); 5: Çölyak Hastaları Derneği (bilgi) ve çelişki (x);
#                        6: hariç tutulan ürünler (n), "glutensiz" çeşidi (z), etiketteki uyarı geçerli (e), şartlı serbest (af 2),
#                           satırda yalnız marka adı var (g 2), buğdaylı türde yalnız adı yazan ürün (y, a), kategorinin ürün türü (t)
#                        7: öteki derneğin "tüm markalar serbesttir" notu (f), birden çok markalı satır her markaya ayrı, elle eşler (raw/esler.json)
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


def satirlari_isle(lines):
    """Ayrıştırılmış satırlar → türü, markası, karşı listedeki eşi ve şartı belli satırlar (testler de bunu çağırır)"""
    lines = markalari_ayir(lines)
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
    uyari_bagla(lines)
    for ln in lines:
        if ln['kind'] == 'note':
            ln['af'] = serbest(ln['n'])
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
    glutensiz_cesidi(lines)
    genel_sartlar(lines)
    es_sartlari(lines)
    return lines


def es_sartlari(lines):
    """Onayı veren satır başka kategorideyse ve şartlıysa şart eşine de yazılır: "İçim Labne" ↔ "İçim Süt Ürünleri Dikkat: (… gluten içeriyor)" (PEYNİR).
    Onay yalnız başka başlıktaki geniş bir sözden geliyorsa da ürün iki listede ama şartlıdır: "Dost" / TEREYAĞI ↔ "Dost Süt ürünleri" / SÜTLER"""
    by_id = {ln['id']: ln for ln in lines}
    for ln in lines:
        if ln['kind'] == 'ok' and ln.get('st') == 'both' and ln['domain'] != 'ilac' and not ln.get('caution') and ln.get('pair'):
            es = [by_id[p] for p in ln['pair']]
            if all(m.get('caution') and not m.get('not_sart') and m['cat'] != ln['cat'] for m in es) or all(genel_soz(m, ln) for m in es):   # kategorinin genel notu (meyve suları) o kategoriyi anlatır
                ln['es_sart'] = True


def build(pages, prev=None, onceki=None):
    lines = []
    lines += parse_ist_gida(pages['ist_gida'][0])
    lines += parse_ist_simple(pages['ist_ilac'][0], 'ilac', 'ilac')
    lines += parse_ist_simple(pages['ist_kozmetik'][0], 'kozmetik', 'sampuan')
    lines += parse_ist_simple(pages['ist_takviye'][0], 'takviye', 'takviye')
    ank_lines, extras = parse_ank(pages['ank'][0])
    lines = satirlari_isle(lines + ank_lines)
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
        if ln.get('serbest') is not None:
            rec['f'] = ln['serbest']   # öteki dernek bu türde bütün markaları serbest sayıyor: onayı veren not satırı
        if ln['src'] != 'chd' and ln['kind'] == 'ok' and ln.get('brand') and kapsayan_soz(ln):
            rec['o'] = 1           # "Dost Süt ürünleri", "Dalgıçlar Tüm ürünleri": markanın bütün sade süt ürünleri
        if ln.get('generic') and not tek_un(ln):
            rec['g'] = 2 if yalniz_marka(ln) else 1   # 2: satırda ürün adı yok; başlığın saydığı bütün türleri onaylar
        if ln.get('caution'):
            rec['w'] = 1
        if ln.get('es_sart'):
            rec['w'] = rec['r'] = 1   # şart öteki listenin satırında: "İçim Labne" ↔ "İçim Süt Ürünleri Dikkat: (… Büyüme Küpü gluten içeriyor)"
        if ln.get('not_sart'):
            rec['q'] = 1           # şart kategorinin notunda yazıyor ("ambalaj üzerini okuyunuz"), satırda değil
        if ln.get('gz'):
            rec['z'] = 1           # yalnız paketinde "glutensiz" yazan çeşidi (markanın buğdaylı ürünleri de var)
        elif ln['src'] != 'chd' and ln['kind'] == 'ok' and ln.get('brand') and unlu_urun(ln):
            rec['y'] = 1           # buğdaylı türde yalnız adı yazan ürün: markanın öteki bisküvileri onaylı değil
            a = ayirt_edici(ln)
            if a:
                rec['a'] = a
        if ln.get('nb'):
            rec['nb'] = ln['nb']   # firmanın kendi açıklaması: yalnız o markanın kartında görünür
        if ln.get('af'):
            rec['af'] = ln['af']   # 1 bütün markalar serbest, 2 şartla serbest
        if ln['kind'] in ('ok', 'read'):
            n = haric_adlar(ln['text']) + [x for x in baslik_haric(ln['h']) if x not in ln['n'].split()]
            if n:
                rec['n'] = n       # satırın hariç tuttuğu ürünler: bunlar aranınca satır onay sayılmaz
        if ln['src'] == 'chd' and ln['kind'] in ('ok', 'read') and etiketi_yok_say(ln['text']):
            rec['e'] = 1           # "etiketteki uyarıyı dikkate almayın" diyen satır: ön yüz tersini yazar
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
        'cats': [dict({'id': c['id'], 'n': c['name'], 'd': c['domain'], 'f': c['family']}, **({'t': TUR[c['id']]} if c['id'] in TUR else {}),
                      **({'y': AYRI[c['id']]} if c['id'] in AYRI else {}), **({'s': SAYAR[c['id']]} if c['id'] in SAYAR else {}))
                 for c in CAT.values()],
        'tur': TUR_SOZ,
        'unlu': UNLU_TUR,
        'ham': HAMMADDE,
        'brands': {b: disp.get(b, b) + (' (' + KISA_AD[b] + ')' if b in KISA_AD else '') for b in sorted(used_brands)},
        'marka_not': {compact(ad): n for ad, n in MARKA_NOT.items() if compact(ad) in used_brands},
        'takma': dict(takma_adlar(lines), **{ad: compact(m) for ad, m in ARAMA_ADI.items() if any(ln.get('brand') == compact(m) for ln in lines)}),
        'heads': heads,
        'lines': out_lines,
        'groups': sorted(groups.values(), key=lambda g: (g['b'], g['c'])),
        'extras': extras,
        'changes': [],
    }
    data['son_u'] = assign_uids(out_lines, prev, data['brands'], {c['id']: c['d'] for c in data['cats']})
    data['son_m'] = assign_numbers(extras['mekanlar'], prev)   # mekân notları bu numaraya bağlı
    for x in ne_yenir(extras['mekanlar'], lines, srcs):   # kartlardaki "Ne yenir" (raw/mekan_yemek.json ve listenin notları)
        print('mekan_yemek.json: kullanılamayan kayıt:', x, file=sys.stderr)
    if prev and prev.get('v') != PIPELINE_VERSION and prev.get('sources') and \
            {k: v['pages'] for k, v in srcs.items()} == {k: v['pages'] for k, v in prev['sources'].items()}:
        data['changes'] = prev.get('changes', [])   # liste aynı, yalnız okuyucu değişti: "bu hafta değişenler"e yazılmaz
    else:
        data['changes'] = diff_changes(data, prev, onceki)
    data['checked'] = data['generated']
    return data, lines


# kısa adıyla da aranan marka
KISA_AD = {'ataturkormanciftligi': 'AOÇ'}


# ------------------------------------------------- Çölyak Hastaları Derneği ----
def uyari_bagla(lines):
    """Markasız kalan uyarı ve açıklamaları ait oldukları markaya bağlar (yoksa o markanın kartında görünmezler).

    - "MABEL FİRMASININ AÇIKLAMASI;" notunun ardından gelen notlar ve ürün kodlu uyarı Mabel'indir.
    - "… bazı meyve sularına Dimes ve 7/24 gibi gluten uyarısı eklemişlerdir" notu Dimes için uyarıdır.
    """
    firma = None
    for ln in lines:
        yer = (ln['src'], ln['cat'])
        m = re.match(r'^(.+?) firmasinin aciklamasi\b', ln['n']) if ln['kind'] == 'note' else None
        if m:
            firma = (detect_brand(m.group(1))[0], yer)
        elif firma and (ln['kind'] not in ('note', 'warn') or yer != firma[1]):
            firma = None
        if firma and firma[0]:
            if ln['kind'] == 'warn' and not ln.get('brand'):
                ln['brand'], ln['span'] = firma[0], None
            elif ln['kind'] == 'note':
                ln['nb'] = firma[0]
        elif ln['kind'] == 'note' and re.search(r'\bgluten uyarisi\b', ln['n']):
            b = next((x['brand'] for x in lines if x['kind'] == 'ok' and x.get('brand') and (x['src'], x['cat']) == yer and
                      re.search(r'\b' + re.escape(norm(BRAND_NAME.get(x['brand'], x['brand']))) + r'\b', ln['n'])), None)
            if b:
                ln['kind'], ln['brand'], ln['span'] = 'warn', b, None


def genel_sartlar(lines):
    """Kategorinin bütün markaları için yazılmış şart (meyve suyu, konserve, karabuğday) o listenin oradaki onaylarını şartlı yapar"""
    yer = {(ln['src'], ln['cat']) for ln in lines if ln['kind'] in ('note', 'warn') and ln['src'] != 'chd' and ln['domain'] != 'ilac' and genel_sart(ln['n'])}
    for ln in lines:
        if ln['kind'] == 'ok' and (ln['src'], ln['cat']) in yer:
            ln['not_sart'] = not ln.get('caution')   # şart satırda değil, kategorinin notunda
            ln['caution'] = True


def glutensiz_cesidi(lines):
    """Onay ürünün yalnız "glutensiz" çeşidine mi? Üç yoldan: satırın kendisi yazar ("Söke Glutensiz Un"); başlığı yazar
    ("ÜZERİNDE GLUTENSİZ YAZAN …", un ve ekmekte marka geneli satır); öteki listedeki eşlerinin hepsi yazar
    ("Barilla" ↔ "Barilla Glutensiz"): iki listeden biri çeşide bağlıyorsa çıplak marka satırı da bağlıdır."""
    by_id = {ln['id']: ln for ln in lines}
    for ln in lines:
        if ln['kind'] != 'ok' or not ln.get('brand') or ln['domain'] == 'ilac':
            continue
        h, marka = norm(ln['h'] or ''), norm(BRAND_NAME.get(ln['brand'], ln['brand']))
        kendi = yalniz_glutensiz(ln['text'], marka)
        ln['gz'] = kendi or bool(re.search(r'uzerinde glutensiz yazan', h)) or \
            ('gluten' not in marka and ln['cat'] in ('un', 'ekmek') and bool(ln.get('generic')) and 'glutensiz' in h)
        if kendi and ln.get('caution'):   # "(glutensiz yazmalı)": tek şart çeşidin kendisi; "sadece yaş pastası" gibi başka şart varsa kalır
            k = cesit_disi(ln['text'])
            ln['caution'] = bool(CAUTION_RX.search(k) or WARN_RX.search(k) or ISARET.search(k) or SUPHE.search(k)) or baslik_kosulu(ln['h'])
    for ln, es in [(ln, [by_id[p] for p in ln.get('pair', [])]) for ln in lines if ln.get('st') == 'both' and ln['kind'] == 'ok' and not ln.get('gz')]:
        if es and ln['domain'] != 'ilac' and all(p.get('gz') for p in es):
            ln['gz_es'] = True
    for ln in lines:
        if ln.pop('gz_es', None):
            ln['gz'] = True


def _urun_sozleri(ln):
    """Satırın marka adı, genel sözler, şart ve hariç tutulan adlar dışındaki sözcükleri"""
    t = ln['n'].split()
    if ln.get('span'):
        t = t[:ln['span'][0]] + t[ln['span'][1]:]
    t = re.sub(r'\btatli ve tuzlu\b', ' ', strip_urls(' '.join(t))).split()   # "Tatlı ve Tuzlu Çeşitleri": markanın tümü
    dis = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']} | {w for a in haric(ln['text']) for w in a.split()}
    return [w for w in t if w not in dis and w not in GENERIC_WORDS and w not in DESC_NOISE and w not in _DESC_SKIP and
            not CAUTION_RX.fullmatch(w) and len(w) > 1 and not re.search(r'\d', w)]


def yalniz_marka(ln):
    """Satırda marka adından başka ürün sözcüğü yok: "Clear", "Sek’in tüm ürünleri", "Sütaş (krem peynir hariç)".
    Türünü yazan satır markanın tümü değildir: "Nachos Chips Casa Fiesta" cipstir, başlıkta yazan bisküvi ve kek değil"""
    dis = set(norm(BRAND_NAME.get(ln['brand'], '')).split()) | {ln['brand']} | {w for a in haric(ln['text']) for w in a.split()}
    t = re.sub(r'\btatli ve tuzlu\b|\batistirmalik\w*', ' ', ln['n']).split()
    return not _urun_sozleri(ln) and not any(w in TUR_SOZ or w in ('nachos', 'chips', 'ice', 'tea', 'icetea', 'tamari') for w in t if w not in dis)


def unlu_urun(ln):
    """Markanın tümünü değil belirli bir ürününü sayan satır ve ürün sıradan hâliyle buğdaylı (bisküvi, kek, makarna, un …)"""
    # Starbucks satırındaki kek, "tüm içecekler" sözünü daraltmaz
    return not ln.get('generic') and 'iceceklerden' not in ln['n'].split() and (ln['cat'] in BUGDAYLI - {'atistirmalik'} or
                                      any(UNLU.match(w) for w in ln['n'].split() if ln['cat'] == 'atistirmalik' or not re.match(r'un(?:u|lar\w*)?$', w)))


def ayirt_edici(ln):
    """Markanın hemen ardından gelen seri adı: "Eti Pronot … bisküvileri" → "pronot" (tür, çeşni ve biçim sözleri değil)"""
    t = ln['n'].split()
    w = t[ln['span'][1]] if ln.get('span') and ln['span'][1] < len(t) else ''
    if len(w) < 3 or w not in _urun_sozleri(ln) or stem(w) in FLAVOR or stem(w) in FORM or UNLU.match(w) or \
            w in ('cous', 'ada') or re.match(r'on ?pis|cig|hazir|tarim|ziraat|leblebi|sorgum', w) or any(len(x) >= 4 and w[:4] == x[:4] for x in TUR_SOZ):
        return ''
    return w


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
        b = uyari_markasi(ln['n'])
        if b:
            ln['kind'], ln['bk'] = 'warn', b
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
        if ln['kind'] == 'note':
            ln['af'] = serbest(ln['n'])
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
    ters_celiski(lines, chd)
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


def ters_celiski(lines, chd):
    """İstanbul/Ankara bir ürünü hariç tutuyor ya da "gluten içerir" diyor, ÇHD aynı ürünü onaylıyor.

    Ör. Ankara "PARAFON gluten içermektedir" ↔ ÇHD ilaç listesinde Parafon; İstanbul "Sütaş yoğurt (meyveli yoğurtlar
    hariç)" ↔ ÇHD "Sütaş meyveli yoğurt". Yalnız ÇHD satırına 'cx' yazılır: iki listenin kararı zaten şartlı ya da uyarı.
    """
    onay = {}
    for ln in chd:
        if ln['kind'] == 'ok' and ln.get('brand'):
            onay.setdefault(ln['brand'], []).append(ln)
    for w in lines:
        if not w.get('brand'):
            continue
        ilac = w['domain'] == 'ilac'
        if w['kind'] == 'ok':
            adlar = [a.split() for a in haric(w['text'])]
        elif w['kind'] == 'warn' and not ilac:
            adlar = [sorted(_ctoks(w, True))]
        else:
            continue
        for ad in adlar:
            # ilaçta hariç tutulan ad markanın kendisidir ("Santa Farma: Parafon dışındaki"), gıdada firmanın ürünü
            for m in onay.get(ad[0] if ilac and ad else w['brand'], []):
                if (m['domain'] == 'ilac') != ilac or (not ilac and CAT[m['cat']]['family'] != CAT[w['cat']]['family']):
                    continue
                kel = set(ad) - {w['brand']} - set(norm(BRAND_NAME.get(w['brand'], '')).split())
                kendi = {stem(t) for a in haric(m['text']) for t in a.split()}   # ÇHD de aynı ürünü hariç tutuyorsa çelişki yok
                var = {stem(t) for t in m['n'].split()} - kendi
                if kel and all(stem(t) in var for t in kel):
                    m.setdefault('cx', []).append(w['id'])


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


def diff_changes(new, prev, onceki=None):
    """Listede çıkarılan, eklenen ve değişen satırlar; önceki kayıtların başına eklenir.

    onceki: önceki sayfaların BUGÜNKÜ kodla derlenmişi (update.py verir). Verilirse onunla karşılaştırılır: okuyucu kodu değişince
    bir satırın kategorisi ya da metni farklı çıkarsa bu, derneğin yaptığı bir değişiklik gibi telefonlara bildirilmesin.
    """
    history = list(prev.get('changes', [])) if prev else []
    if not prev:
        return history
    known = set((prev.get('sources') or {}).keys()) or {'ist', 'ank'}   # önceki listede hiç olmayan kaynak (yeni eklenen dernek) değişiklik sayılmaz
    a, b = karsilastirilan(onceki or prev, known), karsilastirilan(new, known)

    # u: satırın kalıcı numarası, b: marka, k: tür (onaylı satırda yazılmaz); değişende e: eski metin, ec: eski kategori, ek: eski tür
    def kayit(l):
        return {k: l[k] for k in ('s', 't', 'e', 'c', 'ec', 'k', 'ek', 'u', 'b') if l.get(k) and not (k == 'k' and l[k] == 'ok')}
    sira = {'ist': 0, 'ank': 1, 'chd': 2}

    def dizi(ls):    # karar veren listeler önce; aynı girdiden hep aynı sıra
        return [kayit(l) for l in sorted(ls, key=lambda l: (sira.get(l['s'], 9), l['c'], norm(l['t']), l['t'], l['k']))][:400]
    added, removed, changed = degisenler([b[k] for k in b.keys() - a.keys()], [a[k] for k in a.keys() - b.keys()],
                                         dict(prev.get('brands') or {}, **(new.get('brands') or {})))
    if added or removed or changed:
        entry = {'date': new['generated'][:10], 'added': dizi(added), 'removed': dizi(removed)}
        if changed:
            entry['changed'] = dizi(changed)
        history = [entry] + history
    return history[:12]


def karsilastirilan(d, known):
    """(liste, kategori, tür, metin) → satır.

    Kategori ve tür de anahtardadır: aynı ad birçok kategoride geçer ("Sek" kefirde, ayranda, sütte); yalnız kefirden çıkarılırsa ya da
    bir ürün "okumadan almayınız" bölümüne taşınırsa değişiklik görülsün. Karar veren iki listenin notları ("Tüm markalar serbesttir",
    "ambalaj üzerini okuyunuz") ve şartlı başlıkları ("BALIK : (işlenmemiş olması koşuluyla)") da birer satırdır (tür: note).
    """
    r, notlar, heads = {}, defaultdict(set), d.get('heads') or []
    for l in d['lines']:
        if l['s'] in known and (l['k'] in ('ok', 'read', 'warn') or (l['k'] == 'note' and l['s'] != 'chd')):
            n = norm(l['t'])
            r[(l['s'], l['c'], l['k'], n)] = l
            if l['k'] == 'note' and n:
                notlar[(l['s'], l['c'])].add(n)
    for s, c, h in {(l['s'], l['c'], l['h']) for l in d['lines'] if l['s'] in known and l['s'] != 'chd' and l.get('h', len(heads)) < len(heads)}:
        t, n = heads[h], norm(heads[h])
        if ('(' in t or baslik_kosulu(t)) and not any(x in n for x in notlar[(s, c)]):   # başlığın içindeki not ayrıca satırsa iki kez yazılmaz
            r.setdefault((s, c, 'note', n), {'s': s, 'c': c, 'k': 'note', 't': t})
    return r


def degisenler(added, removed, brands):
    """Değişen satırları eklenen ve çıkarılanlardan ayırır: "Sakıpağa Labne" → "Sakıpağa Labne (light hariç)" ne eklemedir ne çıkarma.

    1. Metni aynı kalıp kategorisi ya da türü değişen satır (listede başka yere taşınmış); aynı metin birden çok yerdeyse eşleştirilmez.
    2. Aynı liste, aynı kategori ve aynı markada: kalıcı numarası aynı kalan, parantez dışı metni aynı olan (şart eklenmiş ya da
       kalkmış) ya da sözcüklerinin en az yarısı ortak olan satırlar. İki adaydan hangisi olduğu belli değilse eşleştirilmez.
    """
    def oz(l):
        cekirdek = norm(re.sub(r'\([^)]*\)?', ' ', l['t']))
        marka = set(norm(brands.get(l.get('b'), '') or '').split())
        return cekirdek, {w for w in norm(l['t']).split() if len(w) > 1 and w not in marka}

    def puan(x, y):
        if (x['s'], x['c'], x.get('b')) != (y['s'], y['c'], y.get('b')):
            return 0
        if x.get('u') and x.get('u') == y.get('u'):
            return 3
        (cx, wx), (cy, wy) = o[id(x)], o[id(y)]
        if cx and cx == cy:
            return 2
        return len(wx & wy) / len(wx | wy) if (x.get('b') or x['k'] == y['k'] == 'note') and wx and wy else 0

    def degisen(x, y):
        return dict(x, e=y['t'], **({'ec': y['c']} if y['c'] != x['c'] else {}), **({'ek': y['k']} if y['k'] != x['k'] else {}))
    added, removed = (sorted(ls, key=lambda l: (l['t'], l['s'], l['c'], l['k'])) for ls in (added, removed))
    changed, biten = [], set()

    def metni(l):
        return l['s'], norm(l['t'])
    na, nr = Counter(map(metni, added)), Counter(map(metni, removed))
    tek = {metni(y): y for y in removed if nr[metni(y)] == 1}
    for x in added:
        y = tek.get(metni(x))
        if y and na[metni(x)] == 1:
            biten |= {id(x), id(y)}
            changed.append(degisen(x, y))
    added, removed = ([l for l in ls if id(l) not in biten] for ls in (added, removed))
    o = {id(l): oz(l) for l in added + removed}
    yer = {}
    for y in removed:
        yer.setdefault((y['s'], y['c'], y.get('b')), []).append(y)
    adaylar = []
    for x in added:
        ps = sorted(((puan(x, y), i, y) for i, y in enumerate(yer.get((x['s'], x['c'], x.get('b')), []))), key=lambda p: -p[0])
        if ps and ps[0][0] >= 0.5 and (len(ps) == 1 or ps[0][0] - ps[1][0] >= 0.1):
            adaylar.append((ps[0][0], x, ps[0][2]))
    for _, x, y in sorted(adaylar, key=lambda p: -p[0]):
        if id(y) not in biten:
            biten |= {id(x), id(y)}
            changed.append(degisen(x, y))
    return [l for l in added if id(l) not in biten], [l for l in removed if id(l) not in biten], changed
