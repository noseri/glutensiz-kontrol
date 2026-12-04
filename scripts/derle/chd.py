# -*- coding: utf-8 -*-
"""Çölyak Hastaları Derneği (İstanbul) sayfaları: yiyecek, içecek ve ilaç listeleri, mekânlar, belediye kafeleri.

Uygulamada bu dernek listesi BİLGİ amaçlıdır: yeşil/sarı kararı yalnızca İstanbul (Çölyakla Yaşam) ve Ankara
listelerine göre verilir, bu listenin satırları kartlarda ek bilgi olarak görünür. Tek istisna güvenlik içindir:
bu liste bir ürün için açıkça "gluten içerir" diyorsa (uyarı satırı) o ürün yeşil görünmez (bkz. cikti.py).

Sayfalar fetch.py'de Google Sites'tan sade HTML'e çevrilir: satır başına bir blok (<p>, <li>, başlıklar <h1>/<h2>);
kalın kısım <strong>, kırmızı satır class="r", altı çizili class="u", bağlantılar <a href>.
Yiyecek sayfasında kategori başlıkları kırmızı ve altı çizili kalın satırlardır; kırmızı satırlar ayrıca uyarı
bloklarıdır ("KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:" ve altındaki kırmızı maddeler). İçecek sayfasında biçim yoktur:
başlıklar "KAHVE:" gibi büyük harfli ya da iki noktayla biten satırlardır.
"""
import re

from bs4 import BeautifulSoup, NavigableString

from .metin import clean, compact, norm, tr_lower, tr_title
from .kategoriler import CAT
from .markalar import BRAND_NAME, detect_brand
from .ortak import canon_cat_strict, is_upperish, make_line

SRC = 'chd'
_BLOCKS = ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6')


# ------------------------------------------------------------ satırlar ----
def chd_rows(html):
    """Sade HTML → satırlar: [{'text', 'tag', 'cls', 'bold', 'lead', 'hrefs'}]; <br> ayrı satır olur.

    bold: satırdaki harflerin kalın yazılmış oranı; lead: satırın başındaki kalın kısım (çoğu zaman marka adı).
    """
    soup = BeautifulSoup(html or '', 'lxml')
    rows = []
    for blk in soup.find_all(_BLOCKS):
        cls = set(blk.get('class') or [])
        segs = [[]]
        for node in blk.descendants:
            if getattr(node, 'name', None) == 'br':
                segs.append([])
                continue
            if not isinstance(node, NavigableString):
                continue
            a = node.find_parent('a')
            segs[-1].append((str(node), node.find_parent(['strong', 'b']) is not None,
                             a.get('href') if a is not None else None))
        for parts in segs:
            text = clean(''.join(p[0] for p in parts))
            if not text:
                continue
            letters = len(re.sub(r'\s', '', text)) or 1
            nb = sum(len(re.sub(r'\s', '', s)) for s, b, _ in parts if b)
            lead = ''
            for s, b, _ in parts:
                if not s.strip():
                    lead += s if lead else ''
                    continue
                if not b:
                    break
                lead += s
            rows.append({'text': text, 'tag': blk.name, 'cls': cls, 'bold': round(min(1.0, nb / letters), 2),
                         'lead': clean(lead), 'hrefs': list(dict.fromkeys(h for _, _, h in parts if h))})
    return rows


# ------------------------------------------------------------- kalıplar ----
NOISE_RX = re.compile(
    r'^(fotograf aciklamasi yok|goruntunun olasi icerigi|merhaba|saygilarimizla|afiyet olsun|mobil cihazlarda|'
    r'tarayicinizin|gruplandirilmis yiyecekler|tesekkur ederiz|iyi gunler|onayli$|gonul rahatligiyla)')
POS_RX = re.compile(
    r'\b(glutensiz\w*|gluten (?:icermez|icermemektedir|icermiyor|icermeyen|icermedigi\w*|bulunmamaktadir|yok)|'
    r'gluten free|serbest(?!\s+degil)\w*|tuketebilirsiniz|tuketilebilir|icermezler|bulunmamakta\w*)\b')
# olumsuz ifade bir koşula bağlıysa uyarı değil, "etiketi okuyun" satırıdır
COND_RX = re.compile(r'\b(eger\w*|varsa|yaziyorsa|yazmiyorsa|okuyun\w*|okuyarak|okumadan|yazanlar|kontrol edin|'
                     r'bakin\w*|asagidaki|listesi)\b')
NEG_RX = re.compile(
    r'\b(gluten icer(?:ir|iyor|mektedir|ebilir|ebilmektedir|digini)|gluten iceren|glutenli|gluten var|'
    r'bugday proteini iceren|arpa gluteni|almayiniz|almayin|almamaliyiz|kullanmayiniz|tuketmeyiniz|tuketmeyin|'
    r'yemeyin|icmeyin|tuketilmemeli\w*|kullanilmamali\w*|yememeliyiz|yasak\w*|serbest degil)\b')
# cümle gibi başlayan, marka taşımayan satırlar: not
_SENT = set('''icerik urun urunler urunlerimiz urunlerimizi urunlerimizin bu bunlarin bunlar bunlarin firma firmamiz
firmamizda firmanin firmasinin ayrica eger her hangi bazi bazilarinda kurumsal ev acik paketlenmis listede
liste listeye listemize lutfen not dikkat sevgili degerli yonetmelik cunku ama ancak yani ozellikle tum butun
hepsi hepsini gluten glutenle uretim uretici ureticisi uzerini uzerlerini mutlaka icerigini kefirlere
sallama demleme cevap istanbul gelecekte olurda'''.split())
_HEAD_EXTRA = [   # (desen, kategori): ortak kategori desenlerine uymayan başlıklar (yalnızca bu liste için)
    (r'^aci ?badem kurabiye', 'atistirmalik'), (r'^bebek', 'bebek'), (r'^hashas ezmesi', 'ekmek-ustu'),
    (r'^krokan', 'sekerleme'), (r'^kuru meyve', 'kuruyemis'), (r'^findik\b', 'kuruyemis'),
    (r'^meyveli yogurt', 'yogurt'), (r'^probiyotik|^probiotik', 'yogurt-mayasi'), (r'^tahin pekmez', 'pekmez-tahin'),
    (r'^sahlep|^salep', 'salep'), (r'^(?:sicak )+cikolata', 'sicak-cikolata'), (r'^viski', 'alkollu'),
    (r'^toz icecek', 'toz-icecek'), (r'^sodalar', 'bitkisel-icecek'), (r'^dis macun', 'dis-macunu'),
    (r'^ketcap', 'ketcap'), (r'^kokorec', 'kokorec'),
]
_HEAD_EXTRA = [(re.compile(p), c) for p, c in _HEAD_EXTRA]
# "KOZA GIDA'NIN 420 ADET ÜRÜNÜ" gibi karışık firma blokları: kategori ürün adından tahmin edilir
_MIXED_BLOCK = re.compile(r'\b\d{2,4} adet urunu\b')
_GUESS = [(re.compile(r'\b' + p + r'\b'), c) for p, c in [
    (r'sirke\w*', 'sirke'), (r'sicak cikolata', 'sicak-cikolata'), (r'peynir\w*|parmesan|mascarpone|ricott\w*', 'peynir'),
    (r'krema\w*', 'krema'), (r'hardal\w*', 'hardal'), (r'mayonez\w*', 'mayonez'), (r'ketcap\w*', 'ketcap'),
    (r'cikolata\w*|choc\w*|soko', 'cikolata'), (r'sos\w*|glaze', 'sos'), (r'cay\w*|chai', 'cay'),
    (r'kahve\w*|coffee|espresso', 'kahve'), (r'pure\w*|salca\w*|domates\w*', 'domates'),
    (r'konserve\w*|ananas|zeytin\w*', 'konserve'), (r'baharat\w*|biber\w*|kimyon|tuz\w*', 'baharat'),
    (r'surup\w*|syrup', 'tatli'), (r'un|unu|nisasta\w*', 'un'), (r'makarna\w*|pasta', 'makarna'),
    (r'tatli\w*|puding\w*|kek\w*', 'tatli'), (r'dondurma\w*', 'dondurma'), (r'yag\w*|margarin\w*', 'margarin'),
]]


def strip_marker(t):
    """Baştaki sıra numarasını ve madde işaretini at: '1-Balaban', '12. Activia', '• Kinder', '*Afia'."""
    t = re.sub(r'^\s*[•·*▪◦-]+\s*', '', t)
    t = re.sub(r'^\s*\d{1,3}\s*(?:[.)\-–]\s*|\s+(?=[A-Za-zÇĞİÖŞÜçğıöşü]))', '', t)
    return t.strip()


def is_neg(n):
    return bool(NEG_RX.search(n)) and not POS_RX.search(n)


_EXC = re.compile(r'\b(sadece|haric|disinda|bazi\w*|yalnizca|yalniz)\b')


def neg_kind(t):
    """Satır olumsuz bir ifade taşıyorsa türü: 'warn' (açıkça gluten içerir / almayın), 'read' (koşula bağlı:
    "gluten varsa yazar, okuyun") ya da None. Olumsuz kısım parantez içinde bir istisnaysa ana ifade olumludur:
    "Altınkılıç Kefir(Sadece kayısı keten tohumlu kefirli yoğurtta gluten var.)" → None (şartlı satır);
    ama "TAT Barbunya Pilaki (GLUTEN içerir)" → 'warn'."""
    n = norm(t)
    if not NEG_RX.search(n) or POS_RX.search(n):
        return None
    if COND_RX.search(n):
        return 'read'
    outside = norm(re.sub(r'\([^)]*\)?', ' ', t))
    inside = norm(' '.join(re.findall(r'\(([^)]*)\)?', t)))
    if outside.split() and not NEG_RX.search(outside) and _EXC.search(inside):
        return None
    return 'warn'


def head_cat(text):
    """Başlık metninin kategorisi (ortak desenler, sonra bu listeye özel desenler) ya da None."""
    cid = canon_cat_strict(text)
    if cid and cid not in ('etiket-oku', 'kozmetik-oku', 'ilac-firma', 'ilac', 'takviye'):
        return cid
    n = re.sub(r'^[\s:–\-*]+', '', norm(text))
    for rx, c in _HEAD_EXTRA:
        if rx.search(n):
            return c
    return None


def guess_cat(n, default):
    for rx, c in _GUESS:
        if rx.search(n):
            return c
    return default


NAMES = {}   # marka anahtarı → metindeki yazımı ("KOZA GIDA" → kozagida); görünen ad için (cikti.add_chd)


def name_form(key, text):
    """Metnin başındaki, anahtarı oluşturan kelimeler: ('hero', 'HERO BABY Glutensiz…') → 'Hero'."""
    words = re.findall(r"[^\s,;:()]+", text or '')
    for k in range(1, min(4, len(words)) + 1):
        f = ' '.join(words[:k]).strip(' .,-*•')
        if compact(f) == key:
            return ' '.join(tr_title(tr_lower(w)) for w in f.split()) if f.isupper() or f.islower() else f
    return None


def _brand_of(text):
    part = re.sub(r'[:(].*$', '', text)
    k, _ = detect_brand(norm(part))
    if k and k not in NAMES:
        f = name_form(k, part)
        if f:
            NAMES[k] = f
    return k


# ----------------------------------------------------------- yiyecek/içecek ----
_INSTR = re.compile(r'\b(hepsi|serbest\w*|okuyun\w*|dikkat|mutlaka|kurumsal|butun|tum|ama|yinede|olabilir\w*|olursa|degil)\b')
_ALLFREE = re.compile(r'\b(hepsi|hepsini|butun|tum)\b.*\bserbest|\bserbest\b.*\b(hepsi|ismi burda yoksa)')


def _note_or_none(t, words, lead):
    """Markasız genel açıklama/talimat satırı mı? ("BÜTÜN UHT SÜTLER SERBEST", "Ürün listeleri ... alınmıştır")"""
    n = ' '.join(words)
    if words[0] in _SENT and not lead:
        return True
    if is_upperish(t) and len(words) > 9 and _INSTR.search(n) and not re.search(r'\d', n):
        return True
    if ('asagidaki' in n and not lead) or re.search(r'\b(yonetmelig\w*|kodeksi|tebligi)\b', n):
        return True
    if _ALLFREE.search(n) and not lead and detect_brand(n)[0] not in BRAND_NAME:
        return True
    return False


def parse_chd_list(page, styled):
    """Yiyecek (styled=True: başlıklar kırmızı/altı çizili) ve içecek (styled=False: düz metin) sayfaları."""
    rows = chd_rows(page['content']['rendered'])
    lines = []
    cat, heading, ctx = None, '', None
    started, warn_block, mixed = False, False, False

    def add(text, kind=None, c=None, ctx_=None, force=False, i=0):
        c = c or cat
        lines.append(make_line(SRC, CAT[c]['domain'], c, text, heading, ctx_, kind, i, force))
    for i, r in enumerate(rows):
        t0 = r['text']
        n0 = norm(t0)
        if not n0 or NOISE_RX.match(n0):
            continue
        if not started:
            if re.search(r'(glutensiz )?firma onayli', n0):
                started = True
            continue
        red, und = 'r' in r['cls'], 'u' in r['cls']
        bold = r['bold'] >= 0.6
        t = strip_marker(t0)
        n = norm(t)
        if not n:
            continue
        words = n.split()
        # ---- kırmızı uyarı bloğunun devamı ("KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:" altındaki kırmızı maddeler)
        if warn_block and red:
            if POS_RX.search(n) and not NEG_RX.search(n):
                add(t, 'note', i=i)
                warn_block = False
                continue
            own = _brand_of(t)
            add(t, 'warn', ctx_=ctx, force=bool(ctx) and not (own and (own in BRAND_NAME or own == ctx)), i=i)
            continue
        warn_block = False
        # ---- başlık mı?
        head_part = re.split(r'[(]', t)[0]
        hp_words = norm(head_part).split()
        styled_head = styled and (red or und) and (bold or bool(r['lead'] and head_cat(r['lead']))) and len(hp_words) <= 12
        cid = None
        if styled_head:
            cid = head_cat(t) or (head_cat(r['lead']) if r['lead'] else None)
        elif not styled and len(hp_words) <= 5 and (is_upperish(head_part) or head_part.rstrip().endswith(':')
                                                     or t0.lstrip().startswith('*')):
            cid = head_cat(t)
        pre = t.split(':', 1)[0] if ':' in t else None
        if not cid and pre is not None and 0 < len(norm(pre).split()) <= 3 and not r['lead'][len(pre):].strip(' :'):
            cid = head_cat(pre)   # satır içi ara başlık: "TURŞU : Bütün turşular serbest"
        if cid and neg_kind(t) != 'warn':
            cat, heading, ctx, mixed = cid, t, None, False
            rest = clean(re.sub(r'[()]', ' ', t.split(':', 1)[1])) if ':' in t else ''
            paren = re.search(r'\(([^)]{3,})\)?', t)
            if norm(rest):   # başlıkla aynı satırdaki açıklama ya da ürün: "TURŞU : Bütün turşular serbest"
                add(rest, 'note' if _INSTR.search(norm(rest)) or len(norm(rest).split()) <= 1 else None, i=i)
            elif paren and len(norm(paren.group(1)).split()) >= 2:
                add(clean(paren.group(1)), 'note', i=i)
            continue
        if styled_head and not NEG_RX.search(n) and len(words) <= 4 and not re.search(r'\d', n) and cat:
            ctx, heading, mixed = _brand_of(t), t, True   # marka başlığı: "ASSANFOODS", "TAT GLUTENSİZ ÜRÜNLER"
            continue
        if cat is None:
            continue
        if _MIXED_BLOCK.search(n):
            mixed = True
            ctx = _brand_of(r['lead'] or t)
            add(t, 'note', i=i)
            continue
        lcat = guess_cat(n, 'diger-gida') if mixed else cat
        # ---- kırmızı satır: uyarı (bloğun başı olabilir)
        if red and (neg_kind(t) == 'warn' or (n.startswith('dikkat') and not POS_RX.search(n))):
            ctx = _brand_of(t) or ctx
            add(t, 'warn', c=lcat, ctx_=ctx, i=i)
            warn_block = True
            continue
        # ---- marka bağlamı: tamamı kalın kısa satır ya da baştaki kalın marka adı
        force = False
        if r['bold'] >= 0.9 and len(words) <= 5 and not NEG_RX.search(n):
            ctx = _brand_of(t) or ctx
        elif r['lead'] and len(norm(r['lead']).split()) <= 5 and not head_cat(r['lead']):
            b = _brand_of(r['lead'])
            if b:
                ctx, force = b, True
        kind = neg_kind(t)
        if words[0] == 'dikkat' and len(words) <= 6 and not POS_RX.search(n):
            kind = 'warn'   # "DİKKAT: Momstok anne çayı" (açıklaması bir sonraki satırda)
        elif not mixed and _note_or_none(t, words, r['lead']):
            kind = 'note'
        add(t, kind, c=lcat, ctx_=ctx if kind != 'note' else None, force=force and kind != 'note', i=i)
    return lines


# ------------------------------------------------------------------ ilaç ----
def parse_chd_ilac(page):
    """'ARTRIL JEL %5 40 GR JEL(8699502340152)' biçimli satırlar; barkod metinde kalır (barkodla arama)."""
    lines = []
    for i, r in enumerate(chd_rows(page['content']['rendered'])):
        t = r['text']
        n = norm(t)
        if not n or NOISE_RX.match(n):
            continue
        lines.append(make_line(SRC, 'ilac', 'ilac', t, 'Glutensiz İlaçlar', None, None, i))
    return lines


# --------------------------------------------------------------- mekânlar ----
_MAP = re.compile(r'share\.google|maps\.app\.goo\.gl|goo\.gl/maps|google\.[a-z.]+/maps|maps\.google\.')
_TEL = re.compile(r'(?:\+?90[\s-]*)?\(?0?\s*\(?\d{3}\)?[\s.-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}\b|\b444[\s.-]*\d[\s.-]*\d{3}\b')
_TAM = re.compile(r'\b(butun urunleri glutensiz|sadece glutensiz|tamamen glutensiz|tum urunleri glutensiz)')


_KEEP_UP = {'AVM', 'XXL', 'EAH', 'AŞ', 'BBQ'}


def _title(s):
    """'KIRLANGIÇ GLUTENSİZ CAFE' → 'Kırlangıç Glutensiz Cafe'; 'İSTANBUL/BEYLİKDÜZÜ' → 'İstanbul/Beylikdüzü'."""
    s = clean(s).strip(' ,;-–')
    if not s or not is_upperish(s):
        return s

    def word(m):
        w = m.group(0)
        if w in _KEEP_UP:
            return w
        if w.lower() in ('ve', 'ile') or (m.start() > 0 and s[m.start() - 1] == '.' and w.lower() in ('com', 'net', 'org')):
            return tr_lower(w)
        return tr_title(tr_lower(w))
    return re.sub(r'[A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû]+', word, s)


def _phones(text):
    out = []
    for m in _TEL.finditer(text):
        d = re.sub(r'\D', '', m.group(0))
        if len(d) == 10 and not d.startswith('0'):
            d = '0' + d
        if len(d) == 11 or d.startswith('444'):
            out.append((m.group(0).strip(), d))
    return out


def parse_chd_venues(page, kind):
    """Mekân sayfaları → [{'ad','yer','ilce','kurum','sube','adres','harita','tel','not','tam'}].

    kind='kafe' (belediye kafeleri: <h2>İL</h2><p>.. BELEDİYESİ</p><h2>AD</h2>) ya da
    kind='mekan' (İstanbul: <h1>İLÇE</h1><h2>AD</h2>, ardından şube, adres, telefon, açıklama).
    """
    rows = chd_rows(page['content']['rendered'])
    out, cur, region, kurum, prev_tag = [], None, '', '', None
    for k, r in enumerate(rows):
        t, n = r['text'], norm(r['text'])
        nxt = rows[k + 1] if k + 1 < len(rows) else None
        if r['tag'] == 'h1':
            region, cur, kurum, prev_tag = _title(t), None, '', 'h1'
            continue
        if r['tag'] in ('h2', 'h3'):
            if nxt and nxt['tag'] == 'p' and 'belediye' in norm(nxt['text']) and \
                    (kind == 'kafe' or not cur or cur.get('adres') or cur.get('not')):
                if kind == 'kafe':
                    region = _title(t)
                prev_tag = 'h2bolge'
                continue
            if cur is not None and prev_tag == 'h2' and not (cur['adres'] or cur['tel'] or cur['not'] or cur['sube']):
                cur['ad'] = clean(cur['ad'] + (' ' if t.lstrip().startswith('&') else ' · ') + _title(t))
                continue
            cur = {'ad': _title(t), 'yer': region, 'kurum': _title(kurum), 'sube': '', 'adres': '', 'harita': '',
                   'tel': [], 'not': [], 'tam': False}
            kurum = ''
            out.append(cur)
            prev_tag = 'h2'
            continue
        prev_tag = r['tag']
        if 'belediye' in n and len(n.split()) <= 4:
            kurum = t
            continue
        if cur is None:
            continue
        maps = [h for h in r['hrefs'] if _MAP.search(h)]
        ph = _phones(t)
        rest = t
        for raw, _ in ph:
            rest = rest.replace(raw, ' ')
        rest = clean(re.sub(r'[/|,;]+\s*$', '', rest))
        if maps and not (ph and not norm(rest)):
            cur['harita'] = cur['harita'] or maps[0]
            cur['adres'] = clean((cur['adres'] + ' ' if cur['adres'] else '') + t) if not cur['adres'] or \
                maps[0] == cur['harita'] else cur['adres']
            continue
        if ph and len(norm(rest).split()) <= 2:
            for raw, d in ph:
                if d not in [x[1] for x in cur['tel']]:
                    cur['tel'].append([clean(raw), d])
            continue
        if not cur['sube'] and not cur['adres'] and not cur['not'] and not cur['tel'] and len(n.split()) <= 4 \
                and is_upperish(t) and not re.search(r'\d', t):
            cur['sube'] = _title(t)   # şube adı: "VİALAND AVM", "ŞUBE 3"
            continue
        if cur['adres'] and re.match(r'^[^,\d]{2,30}/\s*[İI]stanbul\s*$', t):
            cur['adres'] = clean(cur['adres'] + ' ' + t)   # "Maltepe / İstanbul"
            continue
        if not cur['adres'] and not cur['not'] and (re.search(r'\b(mah|mh|cad|cd|sok|sk|no|blv|bulvar\w*|kat|avm)\b', n)
                                                     or re.search(r'\b\d{5}\b', t)):
            if t.count(',') >= 4 and not re.search(r'\b\d{5}\b|\bno\b', n):
                cur['not'].append('Şubeler: ' + t)   # "Beyoğlu, Teşvikiye, Osmanbey, ..." şube listesi
            else:
                cur['adres'] = t
            continue
        cur['not'].append(t)
        if _TAM.search(n):
            cur['tam'] = True
    for v in out:
        v['adres'] = clean(v['adres']).strip(' ,')
    return [v for v in out if v['ad']]
