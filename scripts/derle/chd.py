# -*- coding: utf-8 -*-
"""Çölyak Hastaları Derneği (İstanbul) sayfaları: yiyecek, içecek ve ilaç listeleri, mekânlar, belediye kafeleri.

Uygulamada bu dernek listesi BİLGİ amaçlıdır: yeşil/sarı kararı yalnızca İstanbul (Çölyakla Yaşam) ve Ankara
listelerine göre verilir, bu listenin satırları kartlarda ek bilgi olarak görünür. Tek istisna güvenlik içindir:
bu liste bir ürün için açıkça "gluten içerir" diyorsa (uyarı satırı) o ürün yeşil görünmez (bkz. cikti.py).

Sayfalar fetch.py'de Google Sites'tan sade HTML'e çevrilir: satır başına bir blok (<p>, <li>, başlıklar <h1>/<h2>);
kalın kısım <strong>, kırmızı satır class="r", altı çizili class="u", bağlantılar <a href>.

Yiyecek sayfası düzensiz yazılmıştır; satırlar şu yapıyla okunur:
- Kategori başlığı: kırmızı, altı çizili kalın satır ("DONDURMA :"); satır içi ara başlık ("TURŞU : Bütün turşular serbest").
- Marka başlığı: yalnız marka adından oluşan satır ("GÜLSAN", "ŞEKER DÜNYASI", "TOYBOX GLUTENSİZ ÜRÜNLER",
  "KOSKA ÜRÜNLERİ"). Altındaki markasız satırlar ("CHILI POPCORN …", "1-Yulaf …") o markanındır; blok başka bir
  markayla, yeni başlıkla ya da numaralı listenin bitişiyle kapanır. Kalın/büyük harfli marka ("KOSKA Badem şekeri")
  yalnız kendi satırının markasıdır.
- Numaralı liste bir önceki satırın ürünleridir ("KOSKA Koştat" → "1-Yulaf Energy Bites"); satır sonundaki büyük harfli
  marka ("1.Mayonez sade COLORADO", "1-Antep fıstıklı krokan TEMPO") de tanınır.
- Bir firmanın bütün ürünlerini sayan bloklarda (Koza, Afia, TAT, Koska…) kategori ürün adından bulunur:
  "Afia Ketçap" ketçaptır, çikolata başlığı altında olsa da.
İçecek sayfasında biçim yoktur: başlıklar "KAHVE:" gibi büyük harfli ya da iki noktayla biten satırlardır.
"""
import re

from bs4 import BeautifulSoup, NavigableString

from .metin import clean, compact, norm, tr_lower, tr_title
from .kategoriler import CAT, CAT_WORDS
from .markalar import BRAND_NAME, LEAD_SKIP, STOP_FIRST, _BRAND_ALIAS
from .ortak import canon_cat_strict, is_upperish, make_line
from .chd_sozluk import CHD_BRANDS, CHD_GENERIC, CHD_NOISE, HEAD_TAIL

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
_NOISE2 = re.compile('|'.join(CHD_NOISE))
POS_RX = re.compile(
    r'\b(glutensiz\w*|gluten (?:icermez|icermemektedir|icermiyor|icermeyen|icermedigi\w*|bulunmamaktadir|yok)|'
    r'gluten free|serbest(?!\s+degil)\w*|tuketebilirsiniz|tuketilebilir|icermezler|bulunmamakta\w*)\b')
# olumsuz ifade bir koşula bağlıysa uyarı değil, "etiketi okuyun" satırıdır
COND_RX = re.compile(r'\b(eger\w*|varsa|yaziyorsa|yazmiyorsa|okuyun\w*|okuyarak|okumadan|yazanlar|kontrol edin|'
                     r'bakin\w*|asagidaki|listesi)\b')
NEG_RX = re.compile(
    r'\b(gluten icer(?:ir|iyor|mektedir|ebilir|ebilmektedir|digini)|gluten iceren\w*|glutenli|gluten var|'
    r'bugday proteini iceren|arpa gluteni|almayiniz|almayin|almamaliyiz|kullanmayiniz|tuketmeyiniz|tuketmeyin|'
    r'yemeyin|icmeyin|tuketilmemeli\w*|kullanilmamali\w*|yememeliyiz|yasak\w*|serbest degil)\b')
# onay değil, "etiketi okuyarak alın" talimatı
READ_RX = re.compile(r'\b(okuyun\w*|okuyarak|okunarak|okuyunuz|alerjen (?:uyari\w*|bolum\w*|kism\w*)|'
                     r'sorgula\w*|kontrol ed\w*)\b')
# "içermez ama aynı hatta üretiliyor": koşullu
TRACE_RX = re.compile(r'\b(bulasma\w*|iz miktar\w*|eser miktar\w*|ayni hat\w*|capraz)\b')
# cümle gibi başlayan, marka taşımayan satırlar: not
_SENT = set('''icerik urun urunler urunlerimiz urunlerimizi urunlerimizin bu bunlarin bunlar bunlarin firma firmamiz
firmamizda firmanin firmasinin ayrica eger her hangi bazi bazilarinda kurumsal ev acik paketlenmis listede
liste listeye listemize lutfen not dikkat sevgili degerli yonetmelik cunku ama ancak yani tum butun
hepsi hepsini hepsinin gluten glutenle uretim uretici ureticisi uzerini uzerlerini mutlaka icerigini kefirlere
sallama demleme cevap istanbul gelecekte olurda asagdaki asagidaki'''.split())
# önceki satırın markası hakkında devam eden cümle: "bunların dışındaki baharatlar gluten içermez"
_CONT = set('''bunlarin bunlar bunun diger digerleri sadece firmamizda firmamiz firmamizin urunlerimiz
urunlerimizde urunlerimizin listeye icerik markanin ozellikle'''.split())
_HEAD_EXTRA = [   # (desen, kategori): ortak kategori desenlerine uymayan başlıklar (yalnızca bu liste için)
    (r'^keci ?boynuzu', 'keciboynuzu'),
    (r'^aci ?badem kurabiye', 'atistirmalik'), (r'^bebek', 'bebek'), (r'^hashas ezmesi', 'ekmek-ustu'),
    (r'^krokan', 'sekerleme'), (r'^kuru meyve', 'kuruyemis'), (r'^findik\b', 'kuruyemis'),
    (r'^meyveli yogurt', 'yogurt'), (r'^probiyotik|^probiotik', 'yogurt-mayasi'), (r'^tahin pekmez', 'pekmez-tahin'),
    (r'^sahlep|^salep', 'salep'), (r'^(?:sicak )+cikolata', 'sicak-cikolata'), (r'^viski', 'alkollu'),
    (r'^toz icecek', 'toz-icecek'), (r'^sodalar', 'bitkisel-icecek'), (r'^dis macun', 'dis-macunu'),
    (r'^ketcap', 'ketcap'), (r'^kokorec', 'kokorec'), (r'^meyveli aromali sut', 'aromali-sut'),
    (r'^zeytin\b', 'zeytin'),
]
_HEAD_EXTRA = [(re.compile(p), c) for p, c in _HEAD_EXTRA]
_HEAD_FIRST = _HEAD_EXTRA[:1]
_CATWORDS = {w for c in CAT.values() for w in norm(c['name']).split()} | {w for v in CAT_WORDS.values() for w in v.split()}   # ortak desenlerden önce bakılanlar ("KEÇİ BOYNUZU UNU" un değil keçiboynuzu)
# "KOZA GIDA'NIN 420 ADET ÜRÜNÜ LİSTEMİZE EKLENMİŞTİR" gibi karışık firma blokları
_MIXED_BLOCK = re.compile(r'\b\d{2,4} adet urunu\b')

# ------------------------------------------------- ürün adından kategori ----
# (desen, kategori, güçlü): satırın SONUNDAKİ (Türkçede baş isim sondadır) en uzun eşleşme ürünün türüdür.
# Güçlü desenler bir başlık altındaki tek satırı da başka kategoriye taşır ("MADO Fıstık ezmesi" → ekmek üstü);
# zayıf olanlar ("bar", "sos", "şeker", tat adları) yalnız bir firmanın karışık ürün bloğunda kullanılır.
_PKW = [(re.compile(r'(?<![a-z0-9])(?:' + p + r')(?![a-z0-9])'), c, s) for p, c, s in [
    (r'pekmez sucu\w*|cevizli sucuk\w*|pestil\w*|kome', 'pestil', True),
    (r'kestane sekeri\w*', 'kestane-sekeri', True),
    (r'pamuk seker\w*|cotton candy', 'pamuk-seker', True),
    (r'krem ?santi\w*', 'krem-santi', True),
    (r'kabartma tozu\w*', 'kabartma-tozu', True),
    (r'sekerli vanilin|vanilin\w*', 'vanilya', True),
    (r'misir nisasta\w*|nisasta\w*', 'misir-nisastasi', True),
    (r'misir unu\w*', 'misir-unu', True), (r'pr?inc unu\w*', 'pirinc-unu', True),
    (r'patates unu\w*', 'patates-unu', True), (r'kestane unu\w*', 'kestane-unu', True),
    (r'galeta unu\w*', 'galeta-unu', True), (r'badem unu\w*', 'badem-unu', True),
    (r'keci ?boynuzu (?:unu|ozu)\w*|keciboynuzu (?:unu|ozu)', 'keciboynuzu', True),
    (r'pekmez\w*', 'pekmez-tahin', True),
    (r'tahin|tahinler\w*|tahini', 'pekmez-tahin', True),
    (r'misir irmig\w*|irmik\w*|irmig\w*', 'irmik', True), (r'yulaf ezme\w*|yulaf', 'yulaf', True),
    (r'makarna sos\w*|pastavilla', 'makarna-sosu', True),
    (r'nar eksi\w*|nareksi\w*', 'nar-eksisi', True),
    (r'limon sos\w*', 'limon-sosu', True),
    (r'(?:domates|biber) salca\w*|salca\w*', 'salca', True),
    (r'domates (?:pure\w*|rende\w*|suyu|sulari)|domates biber pure\w*', 'domates', True),
    (r'pure|puresi|pureleri', 'domates', False),
    (r'(?:meyve|berry) puresi', 'diger-gida', False),
    (r'meyve suyu|meyve sulari|meyvesu\w*|nektar\w*', 'meyve-suyu', True),
    (r'(?:soya|pirinc|badem|yulaf|kinoa)\w* (?:\w+ )?icecegi|bitkisel icecek\w*|badem sutu', 'bitkisel-icecek', True),
    (r'(?:cilekli|kakaolu|muzlu|cikolatali|aromali|vanilyali) sut\w*|sut (?:muzlu|cilekli|kakaolu|kakao|cilek|cikolatali)',
     'aromali-sut', True),
    (r'icecek toz\w*|toz icecek\w*', 'toz-icecek', True),
    (r'(?:yogurt|kefir|peynir|kimiz) mayasi', 'yogurt-mayasi', True),
    (r'hamur mayasi|instant maya|maya|mayasi|mayalari', 'maya', True),
    (r'ketcap\w*', 'ketcap', True), (r'mayonez\w*', 'mayonez', True), (r'hardal\w*', 'hardal', True),
    (r'sirke\w*', 'sirke', True), (r'tursu\w*', 'tursu', True), (r'recel\w*|marmelat\w*', 'recel', True),
    (r'helva\w*', 'helva', True), (r'lokum\w*|turkish delight', 'lokum', True), (r'pismaniye\w*', 'pismaniye', True),
    (r'sakiz\w*', 'sakiz', True),
    (r'puding\w*|muhallebi\w*|supangle|keskul\w*|sutlac\w*|kazandibi|tavuk ?gogsu|krem karamel', 'puding', True),
    (r'dondurma\w*', 'dondurma', True), (r'gelato|sorbe', 'dondurma', False),
    (r'peynir\w*|parmesan\w*|mozarella|mozzarella|mascarpone|ricott\w*|cheddar|gouda|edam|emmantel|hellim|labne\w*',
     'peynir', True),
    (r'yogurt\w*|yogurd\w*', 'yogurt', True), (r'kefir\w*', 'kefir', True), (r'ayran\w*', 'ayran', True),
    (r'tereyag\w*', 'tereyagi', True), (r'margarin\w*', 'margarin', True),
    (r'(?:findik|fistik|yer fistigi|yerfistigi|antep fistigi|badem|tahinli|kakaolu findik|sutlu findik) '
     r'(?:kremasi|kremalari|ezmesi|ezmeleri)|\w+ ezmesi|ezme\w*|surulebilir', 'ekmek-ustu', True),
    (r'krema|kremasi|kremalari', 'krema', False),
    (r'sucuk\w*|sucug\w*|sucu', 'sucuk', True), (r'salam\w*', 'salam', True), (r'sosis\w*', 'sosis', True),
    (r'pastirma\w*', 'pastirma', True), (r'jambon\w*|kavurma\w*', 'jambon', True),
    (r'kaburga', 'jambon', True), (r'fume\w*', 'jambon', False),
    (r'doner\w*', 'doner', True), (r'(?:tavuk|kofte|citirpane) harci\w*', 'tavuk-harci', True),
    (r'makarna\w*|spagetti|penne|noodle\w*|noddle\w*|kuskus', 'makarna', True),
    (r'sehriye\w*', 'sehriye', True), (r'eriste\w*', 'eriste', True),
    (r'corba\w*', 'corba', True), (r'tarhana\w*', 'tarhana', True), (r'bulgur\w*', 'bulgur', True),
    (r'cips\w*|chips', 'cips', True), (r'patlamis misir\w*|popcorn', 'patlamis-misir', True),
    (r'misir gevreg\w*|gevrek\w*|cornflakes|granola', 'misir-gevregi', True),
    (r'taco shell\w*|lavas\w*', 'lavas', True), (r'tortilla|taco|wrap', 'lavas', False),
    (r'salsa\w*|guacamole|ranch|barbeku\w*|bbq', 'sos', True),
    (r'kraker\w*|biskuvi\w*|kurabiye\w*|gofret\w*|energy bites|bar|barlar\w*|atistirmalik\w*|patlag\w*',
     'atistirmalik', False),
    (r'damla (?:cikolata\w*|ve ciko)|ciko parca|damla drop\w*', 'damla-cikolata', False),
    (r'cikolata|cikolatasi|cikolatalar\w*|chocolate|soko|cik|draje\w*|pralin\w*|madlen\w*|truf\w*', 'cikolata', False),
    (r'(?:beyaz |bitter |sutlu )?cikolata (?:surup\w*|surub\w*|sos\w*)', 'cikolata-sosu', True),
    (r'dekor\w* (?:\w+ ){0,2}cikolata\w*', 'pasta-malzemesi', False),
    (r'mantar\w*', 'konserve', False),
    (r'sekerleme\w*|jole\w*|jelly|lolipop\w*|akide\w*|bonbon\w*|seker|sekeri|sekerler\w*|krokan\w*|candy|drops|'
     r'marsh ?mallow|beze|lolly', 'sekerleme', False),
    (r'kakao|kakaosu', 'kakao', False),
    (r'kahve|kahvesi|kahveleri|coffee|nescafe|nespresso|bir ?arada|1 arada', 'kahve', True),
    (r'espresso|cappuccino|latte', 'kahve', False),
    (r'cay|cayi|caylar\w*|chai|ice tea', 'cay', False),
    (r'salep\w*|sahlep\w*', 'salep', True), (r'sicak cikolata\w*', 'sicak-cikolata', True),
    (r'salgam\w*', 'salgam', True),
    (r'tuz|tuzu|tuzlar\w*|saltflake|baharat\w*|pul biber|karabiber|kimyon|kekik|sumak|tarcin|zencefil|curry|kori|'
     r'cesni\w*', 'baharat', False),
    (r'sos|sosu|soslar\w*|soslari|sauce|dip|glaze', 'sos', False),
    (r'konserve\w*|garnitur\w*|garnitor\w*|yaprak sarma|kozlenmis \w+|turlu|bamya|enginar|bezelye|kapari\w*|'
     r'ananas dilim\w*|ananas parca\w*|menemen harci|(?:dogranmis|soyulmus|kurutulmus) domates|haslanmis \w+|'
     r'patlican salata\w*|pilaki', 'konserve', False),
    (r'tatlandirici\w*|fruktoz|meyve sekeri|stevia|sakarin|aspartam|sukraloz', 'tatlandirici', True),
    (r'bal|bali|ballar\w*', 'bal', False),
    (r'un|unu|unlari', 'un', False),
    (r'patates|donmus|dondurulmus', 'dondurulmus-sebze', False),
    (r'pasta|pastasi|pastalari|cheesecake', 'pasta', False),
    (r'gida boya\w*|boya\w*|seker hamuru\w*|figur hamuru|cicek hamuru|cikolata hamuru|kaplama hamur\w*|pasta jel\w*|'
     r'topping|vermicelli|sprinkles|sedef|simleri|dekor\w*|pasta dolgu\w*|pasta sos\w*|pastacilik', 'pasta-malzemesi',
     False),
    (r'sut|sutu|sutler\w*', 'sut', False),
    (r'mama|mamasi|mamalari', 'bebek', False),
]]
# başlık sonundaki ürün kelimesi ("TATBAK ÇİKOLATALARI", "DUTPINAR PEKMEZLERİ"): marka değil, başlığın ürünü
_PROD_TOK = re.compile(
    r'(?:cikolata|seker|sekerleme|helva|lokum|pekmez|sucuk|sucug|dondurma|konserve|baharat|recel|krokan|tahin|'
    r'makarna|sut|kahve|salca|maya|tatli|pure|sos|ezme|krema|cips|mama|sakiz|biskuvi|kraker|gofret|puding|sirke|'
    r'tursu|bulgur|irmik|irmig|kefir|yogurt|yogurd|peynir|ayran|salep|corba|tarhana|sehriye|eriste|jole|draje|kakao|'
    r'doner|salam|sosis|pastirma|jambon|kavurma|ketcap|mayonez|hardal|marmelat|icecek|pasta|vanilin|cay|akide)'
    r'(?:lari|leri|lar|ler|si|su|i|u|lik|cilik|larimiz|lerimiz|leme|lemeleri|lemesi)?|chocolate|chips|candy|un|unu|bal')
_STORE = set('bim bimde a101 a101lerde a101de sok sokta hakmar carrefour macro marketlerde '
             'marketlerdeki magazalarindaki magazalarda magaza satilan satilir de da deki daki'.split())
_LEAD_SKIP = LEAD_SKIP - {'oranca', 'orancaorganik', 'migros'}
GENERIC = (STOP_FIRST | CHD_GENERIC) - {'sade'}
# birbirine yakın kategoriler: tek satır bunlar arasında taşınmaz ("SÜTLÜ TATLILAR" altındaki sütlaç puding değil)
_NEAR = [{'puding', 'sutlu-tatli'}, {'salca', 'domates'}, {'cikolata', 'damla-cikolata'}, {'kahve', 'kakao'},
         {'maya', 'yogurt-mayasi'}]


_MODIF = re.compile(r'\s(?:aromali|aroma|aromasi|lezzetli|soslu|dolgulu|kaplamali|kapli|parcacikli|parcali|'
                    r'ezmeli|kremali|tozlu|ozlu)\b')


_SUFFIX_RX = re.compile(r'(?:li|lu|siz|suz|la|le|da|de|ta|te|dan|den)$')


def _suffixed(rx, w):
    """Tek kelimelik eşleşme ekli mi: eki atınca kalan kök de aynı kalıba uyuyorsa ("peynirli" → peynir).
    "Çikolata", "pasta", "tortilla", "Pastavilla" ek almış sayılmaz: kökleri ("çikola", "pas") ürün adı değil."""
    if ' ' in w or len(w) <= 4:
        return False
    m = _SUFFIX_RX.search(w)
    return bool(m) and m.start() >= 3 and rx.fullmatch(w[:m.start()]) is not None


_MAKER = {'gida', 'gidanin', 'uretimi', 'uretimidir', 'uretim', 'imalati', 'firmasi', 'sanayi'}
_MADE = {'uretimi', 'uretimidir', 'uretim', 'imalati'}


def _first_pos(n, cat):
    """Kategorinin satırdaki ilk (eksiz) eşleşmesinin yeri; yoksa satır uzunluğu."""
    pos = len(n)
    for rx, c, _ in _PKW:
        if c == cat:
            for m in rx.finditer(n):
                if not (_MODIF.match(n, m.end()) or _suffixed(rx, m.group(0))):
                    pos = min(pos, m.start())
                    break
    return pos


def _classify(n, first=False, prefer_strong=False):
    """(baş isim kategorisi, güçlü mü, eşleşen kategoriler).

    Ürün adında baş isim sondadır: satır sonuna en yakın, en uzun eşleşme ("Antep fıstıklı krokan" → şekerleme);
    ardından "aromalı/kaplı" gelen isim tat belirtir ("Peynir aromalı", "Çikolata kaplı lokum").
    first=True: birden çok ürün sayan tek satırda ilk güçlü eşleşme ("LAFIESTA SALSA CHEDDAR CHEESE" → sos)."""
    best, cats, firsts, lasts = None, set(), None, None
    for rx, c, s in _PKW:
        for m in rx.finditer(n):
            w = m.group(0)
            if _MODIF.match(n, m.end()) or _suffixed(rx, w):
                continue   # sıfat ya da hâl eki: "peynirli", "bulgurla", "pastada"
            cats.add(c)
            key = (m.end(), m.end() - m.start())
            if best is None or key > best[0]:
                best = (key, c, s)
            if s and (firsts is None or (m.start(), -(m.end() - m.start())) < firsts[0]):
                firsts = ((m.start(), -(m.end() - m.start())), c, s)
            if s and (lasts is None or key > lasts[0]):
                lasts = (key, c, s)
    if first and firsts:
        return firsts[1], True, cats
    if best and not best[2] and lasts and prefer_strong:
        return lasts[1], True, cats
    return (best[1], best[2], cats) if best else (None, False, cats)


# ---------------------------------------------------------- yardımcılar ----
_ENUM_RX = re.compile(r'^\s*(\d{1,3})(?:\s*[.)\-–]+\s*|\s+(?!(?:si|ü|u|lu|lü|li|lı)\b)(?=[A-Za-zÇĞİÖŞÜçğıöşü]{2})'
                      r'|(?=[A-ZÇĞİÖŞÜ][a-zçğıöşü])|(?=[A-ZÇĞİÖŞÜ]{3}))')


def strip_marker(t):
    """Baştaki sıra numarasını ve madde işaretini at: '1-Balaban Boza', '12. Activia', '• Kinder', '*Afia', '8Sek'."""
    t = re.sub(r'^\s*[•·*▪◦]+\s*', '', t)
    m = _ENUM_RX.match(t)
    if m:
        t = t[m.end():]
    return re.sub(r'^\s*[-–]+\s*', '', t).strip()


def _enum(t):
    m = _ENUM_RX.match(re.sub(r'^\s*[•·*▪◦]+\s*', '', t))
    return int(m.group(1)) if m else None


def _ifix(s):
    """Sayfadaki 'DiYABETiKLER iÇiN' yazımı: büyük harfli kelimedeki küçük i → İ."""
    def fix(m):
        w = m.group(0)
        up = [c for c in w if c.isalpha() and c != 'i']
        if 'i' in w and len(up) >= 2 and all(c.isupper() for c in up):
            return w.replace('i', 'İ')
        return w
    return re.sub(r'[A-Za-zÇĞİÖŞÜçğıöşü]+', fix, s or '')


def is_neg(n):
    return bool(NEG_RX.search(n)) and not POS_RX.search(n)


_EXC = re.compile(r'\b(sadece|haric|disinda|bazi\w*|yalnizca|yalniz)\b')


def neg_kind(t):
    """Satır olumsuz bir ifade taşıyorsa türü: 'warn' (açıkça gluten içerir / almayın), 'read' (koşula bağlı:
    "gluten varsa yazar, okuyun", ya da "sade olanlar glutensiz, sütlüler gluten içerir" gibi karışık) ya da None.
    Olumsuz kısım parantez içinde bir istisnaysa ana ifade olumludur:
    "Altınkılıç Kefir(Sadece kayısı keten tohumlu kefirli yoğurtta gluten var.)" → None (şartlı satır);
    ama "TAT Barbunya Pilaki (GLUTEN içerir)" → 'warn'."""
    n = norm(t)
    if not NEG_RX.search(n):
        return None
    if COND_RX.search(n) or POS_RX.search(n):
        return 'read'
    outside = norm(re.sub(r'\([^)]*\)?', ' ', t))
    inside = norm(' '.join(re.findall(r'\(([^)]*)\)?', t)))
    if outside.split() and not NEG_RX.search(outside) and _EXC.search(inside):
        return None
    return 'warn'


def _kind(t, n):
    k = neg_kind(t)
    if k:
        return k
    if READ_RX.search(n) or (TRACE_RX.search(n) and POS_RX.search(n)):
        return 'read'
    return None


def head_cat(text):
    """Başlık metninin kategorisi (ortak desenler, sonra bu listeye özel desenler) ya da None."""
    n = re.sub(r'^[\s:–\-*]+', '', norm(text))
    for rx, c in _HEAD_FIRST:
        if rx.search(n):
            return c
    cid = canon_cat_strict(text)
    if cid and cid not in ('etiket-oku', 'kozmetik-oku', 'ilac-firma', 'ilac', 'takviye'):
        return cid
    for rx, c in _HEAD_EXTRA:
        if rx.search(n):
            return c
    return None


def _clean_head(t):
    return clean(_ifix(t)).rstrip(' :').strip() or t


def _cap(w):
    """Büyük harfli kelimenin baş harfi büyük yazımı: Türkçe ('HACI' → 'Hacı', 'HANIMDAN' → 'Hanımdan') ya da
    Latin ('VALONIA' → 'Valonia', 'SLIMFIT' → 'Slimfit')."""
    if 'I' in w and not any(c in 'ÇĞİÖŞÜ' for c in w) and \
            re.search(r'[WXQ]|I[AOEU]|UI|IT$|IFE$|[^AEIOUÖÜ]Y$|IPP|LL|TT|FF|SS|CK|TH|PH', w):
        return w[:1] + w[1:].lower()
    return tr_title(tr_lower(w))


def _disp(words):
    """Görünen marka adı: büyük harfle yazılmışsa 'Tayyarzade', karışık yazılmışsa olduğu gibi ('NussKnacker')."""
    out = []
    for w in words:
        w = w.strip(' .,;:-*•()')
        if not w:
            continue
        letters = [c for c in w if c.isalpha()]
        if letters and all(c.isupper() for c in letters):
            w = w if len(words) == 1 and len(letters) <= 3 else _cap(w)   # tek kelimelik kısaltma: TMO, APM
        elif letters and all(c.islower() for c in letters):
            w = tr_title(w)   # "nilky" → "Nilky"
        out.append(w)
    return ' '.join(out)


def _key(toks):
    return re.sub(r'[^a-z0-9]', '', ''.join(toks))


# --------------------------------------------------------------- markalar ----
class _Names:
    """Marka adı sözlüğü: ortak liste, bu listeye özel yazımlar, İstanbul/Ankara'daki markalar, sayfadaki adlar."""

    def __init__(self, core):
        self.core = core.get('names', {})            # anahtar → görünen ad (İstanbul/Ankara)
        self.core_cnt = core.get('count', {})        # anahtar → satır sayısı
        self.core_cats = core.get('cats', {})        # anahtar → kategoriler
        self.alias, self.disp, self.strong = {}, {}, set()
        for v, k in _BRAND_ALIAS.items():
            self.alias.setdefault(v, k)
        for k in BRAND_NAME:
            self.strong.add(k)
            self.disp[k] = BRAND_NAME[k]
        for k, d in self.core.items():
            ck = compact(d)
            if len(ck) >= 3 and ck not in self.alias and ck not in GENERIC and not head_cat(ck):
                self.alias[ck] = k
            if k not in self.alias and k not in GENERIC and len(k) >= 3 and not head_cat(k) and not _classify(k)[0]:
                self.alias[k] = k
            if self.core_cnt.get(k, 0) >= 2:
                self.strong.add(k)
            self.disp.setdefault(k, d)
        for d, vs in CHD_BRANDS:
            cands = [compact(d)] + [compact(v) for v in vs]
            key = next((c for c in cands if c in self.core), None) or \
                next((self.alias[c] for c in cands if c in self.alias and self.alias[c] in self.core), None) or \
                _key([compact(d)])
            self.disp.setdefault(key, d)
            self.strong.add(key)
            for c in cands:
                self.alias[c] = key
        self.listed = set(BRAND_NAME) | {self.alias[compact(v)] for _, vs in CHD_BRANDS for v in vs}
        self.page = {}       # sayfada açıkça marka olarak yazılmış adlar: boşluksuz yazım → anahtar
        self.page_first = {}

    def match(self, toks, start=0, page=True):
        """toks[start:] başında bilinen bir ad var mı? → (anahtar, kelime sayısı, güç) — en uzun eşleşme."""
        for k in range(min(6, len(toks) - start), 0, -1):
            s = ''.join(toks[start:start + k])
            if s in self.alias:
                key = self.alias[s]
                if k == 1 and (s in _STORE or ((s in GENERIC or len(s) < 2) and key not in self.listed)):
                    continue
                return key, k, ('known' if key in self.strong else 'page')
            if page and s in self.page:
                return self.page[s], k, 'page'
        return None, 0, None

    def add_page(self, toks, words):
        if not toks:
            return
        s = ''.join(toks)
        if s in self.alias or s in self.page or self.match(toks, page=False)[0]:
            return
        key = _key(toks)
        self.page[s] = key
        self.disp.setdefault(key, _disp(words) or tr_title(' '.join(toks)))
        if len(toks) > 1:
            self.page_first.setdefault(toks[0], key)

    def name(self, key, words=None, toks=None):
        if key not in self.disp:
            self.disp[key] = _disp(words or []) or tr_title(' '.join(toks or [key]))
        return key


def _words(t):
    return re.findall(r"[^\s,;:().]+", t)


def _span_words(t, toks, k):
    """Metinde, verilen ilk k normalize kelimeyi oluşturan özgün kelimeler (görünen ad için): baştan başlayarak aranır
    ("DİKKAT: Momstok anne çayı" → "Momstok")."""
    ws = _words(t)
    target = ''.join(toks[:k])
    for i in range(len(ws)):
        for j in range(i + 1, min(len(ws), i + k + 3) + 1):
            c = compact(' '.join(ws[i:j]))
            if c == target:
                return ws[i:j]
            if len(c) > len(target):
                break
    return [tr_title(x) for x in toks[:k]]


def _name_toks(toks, max_k=3):
    """Bilinmeyen ad: ürün/genel kelimeye kadar olan ilk kelimeler."""
    out = []
    for t in toks[:max_k]:
        if t in GENERIC or t in HEAD_TAIL or _PROD_TOK.fullmatch(t) or t in _STORE or t in _SENT or t in _CONT or \
                re.match(r'^\d', t) or (len(t) < 2 and t != '&') or (len(t) <= 2 and out):
            break
        out.append(t)
    return out


def _lead_brand(r, nm):
    """Satır başındaki kalın kısım bir marka adıysa (anahtar, kelime sayısı) — "ZEMAK Kajun", "MARS GIDA: …"."""
    lead = re.split(r'[(]', r['lead'] or '')[0]
    if not norm(lead):
        return None
    lt = norm(strip_marker(_ifix(lead))).split()
    if not lt or head_cat(lead):
        return None
    ext = _caps_ext(r, lt)
    if ext:
        key, k, _ = nm.match(lt + ext, page=False)
        if key and k > len(lt):
            return key, k                    # "SARAY ÇİKONELLA" → bilinen iki kelimelik ad
        if not key:                          # kalın kelime bilinen bir marka değilse ad büyük harfle sürer
            nt = [x for x in lt + ext]
            return nm.name(_key(nt), _span_words(r['t'], nt, len(nt)), nt), len(nt)
        # "FİSKOBİRLİK NUGA …": kalın kelime zaten marka, devamı ürün adı
    key, k, _ = nm.match(lt)
    if key:
        return key, k
    while lt and lt[0] in _LEAD_SKIP and len(lt) > 1:
        lt = lt[1:]
    key, k, _ = nm.match(lt)
    if key:
        return key, k
    lt = _caps_cut(_ifix(lead), lt)
    nt = _name_toks(lt)
    if not nt:
        return None
    return nm.name(_key(nt), _span_words(_ifix(lead), lt, len(nt)), nt), len(nt)


def _caps_cut(lead, lt):
    """Kalın kısım büyük harfli ad + küçük harfli ürünse yalnız ad: "TAT Barbunya Pilaki" → TAT."""
    lw = [re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', w) for w in _words(strip_marker(lead))]
    caps = next((i for i, w in enumerate(lw) if not (w and w.isupper())), len(lw))
    if 0 < caps < len(lw) and len(lw) == len(lt) and any(sum(c.islower() for c in w) >= 2 for w in lw[caps:]):
        return lt[:caps]
    return lt


def _caps_ext(r, lt):
    """Kalın kısım yalnız ilk kelimeyse ve ad büyük harfle sürüyorsa devamı: "<b>DOLCE</b> MASUM MAĞAZA …" → MASUM."""
    if len(lt) != 1 or lt[0] in GENERIC:
        return []
    ws = _words(r['t'])
    if not ws or compact(ws[0]) != lt[0]:
        return []
    out = []
    for w in ws[1:3]:
        lw = re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', w)
        tw = norm(w)
        if not lw or not lw.isupper() or len(lw) < 2 or tw in GENERIC or tw in HEAD_TAIL or tw in _STORE \
                or _PROD_TOK.fullmatch(tw) or ' ' in tw:
            break
        out.append(tw)
    return out


_UNIT = re.compile(r'(?i)^(?:ml|gr|g|kg|lt|l|cl|ad|adet|x|pk|pcs|kt|mm|cm|gram|kutu|koli|paket|kap|litre|kilo)\.?$')


def _caps_brand(r, nm):
    """Baştaki büyük harfli kelime (devamı küçük harfle): "SÜTAŞ Tatlım Muzlu Puding", "HÜPTRİK Çılgın Çilekler"."""
    ws = _words(r['t'])
    if len(ws) < 2:
        return None
    w0 = re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', ws[0])
    low = [w for w in ws[1:] if not re.search(r'\d', w) and not _UNIT.match(w)
           and sum(1 for c in w if c.islower()) >= 2]
    run = 0
    for w in ws:
        lw = re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', w)
        if not lw or not lw.isupper():
            break
        run += 1
    if len(w0) < 2 or not w0.isupper() or not low or run > 2:
        return None
    toks = r['toks']
    key, k, _ = nm.match(toks)
    if key:
        return key, k
    caps = []
    for w in ws[:3]:
        lw = re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', w)
        if not lw or not lw.isupper():
            break
        caps.append(w)
    nt = _name_toks(norm(' '.join(caps)).split(), 2)
    if not nt:
        return None
    return nm.name(_key(nt), caps[:len(nt)], nt), len(nt)


def _anchor_brand(n, nm):
    """Marka satırın içinde: "Osmanoğlu markası", "Şok marketlerde martat markalı", "BİM DE SATILAN YURDUM"."""
    m = re.search(r'(?:^|\s)((?:[a-z0-9]+ ){0,1}[a-z0-9]+) (?:markasi|markali)\b', ' '.join(n.split()[:9]))
    if m:
        toks = [t for t in m.group(1).split() if t not in GENERIC and t not in _STORE]
        if toks:
            key, k, _ = nm.match(toks)
            return key or nm.name(_key(toks), None, toks)
    m = re.search(r'\bsatilan ([a-z0-9]+(?: [a-z0-9]+)?)', ' '.join(n.split()[:7]))
    if m:
        toks = m.group(1).split()
        key, k, _ = nm.match(toks)
        if key:
            return key
        nt = _name_toks(toks, 1)
        if nt:
            return nm.name(_key(nt), None, nt)
    return None


def _own(r, nm):
    """Satırın kendi markası → (anahtar, güç). Güç: 'explicit' (kalın ya da büyük harfli baş, "X markası"),
    'known' (ortak listede / iki listede geçen ad), 'page' (sayfada başka yerde marka olarak yazılmış),
    'weak' (yalnızca ilk kelime) ya da (None, None)."""
    toks = r['toks']
    key, k, _ = nm.match(toks, page=False)
    lb = _lead_brand(r, nm)
    if key and (k >= 3 or (lb and k > lb[1])):
        return key, 'known'
    if lb:
        return lb[0], 'explicit'
    cb = _caps_brand(r, nm)
    if cb:
        return cb[0], 'explicit'
    key, k, st = nm.match(toks)
    if key:
        return key, st
    s = 0
    while s < len(toks) - 1 and toks[s] in _LEAD_SKIP:
        s += 1
    key, k, st = nm.match(toks, s)
    if key:
        return key, st
    n0 = norm(re.sub(r'\([^)]*\)?', ' ', r['t']))
    a = _anchor_brand(n0, nm)
    if a:
        return a, 'explicit'
    if toks and (toks[s] in GENERIC or toks[s] in _STORE):
        for j in range(s + 1, min(6, len(toks))):   # "Pamuk şeker ŞEKER DÜNYASI COTTON CANDY …"
            key, k, st = nm.match(toks, j, page=False)
            if key and k >= 2:
                return key, st
        return None, None
    t0 = toks[s] if toks else ''
    if not t0 or re.match(r'^\d', t0) or (len(t0) < 3 and t0 not in BRAND_NAME) or t0 in _SENT or t0 in _CONT:
        return None, None
    if t0 in nm.page_first:
        return nm.page_first[t0], 'page'
    return nm.name(t0, _span_words(r['t'], toks[s:], 1), [t0]), 'weak'


def _trailing(r, nm):
    """Satır sonundaki büyük harfli marka: "19.Simit sosu OBA", "1-Antep fıstıklı krokan(pike) TEMPO"."""
    ws = _words(r['t'])
    if len(ws) < 2:
        return None
    w = re.sub(r'[^A-Za-zÇĞİÖŞÜçğıöşü]', '', ws[-1])
    head = ' '.join(ws[:-1])
    if len(w) < 3 or not w.isupper() or sum(1 for c in head if c.islower()) < 3:
        return None
    t = norm(w)
    if t in GENERIC or _PROD_TOK.fullmatch(t) or t in _STORE:
        return None
    key, k, _ = nm.match([t])
    return key or nm.name(_key([t]), [w], [t])


def _header(r, nm, styled):
    """Marka başlığı mı? → {'key','strength','product','label','mixed'} ya da None.

    "GÜLSAN", "TOYBOX GLUTENSİZ ÜRÜNLER", "AFİA NIN SERBEST OLAN ÜRÜNLERİ", "TATBAK ÇİKOLATALARI", "STARBUCKS :",
    "KOZA GIDA NIN 420 ADET ÜRÜNÜ LİSTEMİZE EKLENMİŞTİR."; düz yazılmış tek marka satırı ("ŞEKER DÜNYASI") zayıf başlıktır:
    altına yalnız ürün tarifiyle başlayan satırları alır."""
    t, n = r['t'], r['n']
    if _MIXED_BLOCK.search(n):
        lt = n.split()
        key, k, _ = nm.match(lt)
        nt = _name_toks(lt[:k] if key else lt, 3)
        if key or nt:
            return {'key': key or nm.name(_key(nt), _span_words(t, lt, len(nt)), nt), 'strength': 'strong',
                    'product': False, 'label': True, 'mixed': True, 'kst': 'known'}
        return None
    main = re.sub(r'\([^)]*\)?', ' ', t)
    if re.search(r'\d', main) or '+' in main or r['num'] is not None or neg_kind(t) == 'warn':
        return None
    toks = norm(main).split()
    if not toks or len(toks) > 9:
        return None
    if 'markasi' in toks:
        i = toks.index('markasi')
        tail, body = toks[i + 1:], toks[:i]
        if not body or any(not (_PROD_TOK.fullmatch(x) or x in GENERIC) for x in tail):
            return None
        product, rest = bool(tail), body
    else:
        rest, product = list(toks), False
        while rest and (rest[-1] in HEAD_TAIL or rest[-1] in _STORE or _PROD_TOK.fullmatch(rest[-1])):
            product = product or bool(_PROD_TOK.fullmatch(rest[-1]))
            rest.pop()
    if not rest or len(rest) > 4:
        return None
    rn = ' '.join(rest)
    if NEG_RX.search(rn) or POS_RX.search(rn) or set(rest) & {'hepsi', 'butun', 'tum', 'her', 'tumu', 'bircok'}:
        return None
    bold = r['bold'] >= 0.9
    styled_hdr = styled and (r['red'] or r['und']) and r['bold'] >= 0.6
    colon = main.rstrip().endswith(':')
    tailw = len(rest) < len(toks)
    lead_cover = bool(r['lead']) and compact(_ifix(r['lead'])).startswith(rest[0][:max(3, len(rest[0]) - 1)])
    key, k, kst = nm.match(rest)
    if key and k == len(rest):
        pass
    elif (any(x in GENERIC or x in _SENT for x in rest) or head_cat(main) or _classify(norm(main))[0]) and not bold:
        return None
    elif bold or styled_hdr or (tailw and len(rest) == 1) or (colon and len(rest) <= 3) or \
            (len(toks) == 1 and len(rest[0]) >= 3):
        key, kst = nm.name(_key(rest), _span_words(_ifix(main), rest, len(rest)), rest), 'new'
    else:
        return None
    strong = bold or styled_hdr or colon or (tailw and not product) or (tailw and (lead_cover or r['bold'] >= 0.5))
    return {'key': key, 'strength': 'strong' if strong else 'weak', 'product': product, 'kst': kst,
            'label': 'listesi' in toks or 'liste' in toks or colon, 'mixed': styled_hdr and not head_cat(t)}


def _distinct(toks, key_toks):
    """Kardeş satır karşılaştırması için ayırt edici kelimeler (marka, genel, ürün kelimeleri hariç)."""
    return {x for x in toks if len(x) >= 4 and x not in GENERIC and x not in key_toks and not _PROD_TOK.fullmatch(x)
            and x not in _SENT and not re.match(r'^\d', x)}


# ----------------------------------------------------------- yiyecek/içecek ----
_ALLFREE = re.compile(r'\b(hepsi|hepsini|butun|tum)\b.*\bserbest|\bserbest\b.*\b(hepsi|ismi burda yoksa)')
# genel açıklama satırları (markası yok): "Elmalı şekerler (gıda boyası …)", "ELMALI ŞEKER ÇÖLYAK AÇISINDAN SORUN YOK …"
_CHD_NOTE = re.compile(r'^(elmali seker|pamuk sekerlerini|akide sekerlerinin|sokakta satilan|kacak caylar|'
                       r'carsida cekilen|balzamik ve malt|kurumsal)')


def _split_dash_list(t):
    """"TATLI BİBER SALÇASI- ACI- BİBER SALÇASI-DOMATES SALÇASI-…" → ürünler. Tek kelimelik parça ürünse ("HARDAL",
    "MAYONEZ") kendi satırı; niteleyen kelimeyse ("ACI", "SOĞANLI") sonrakine eklenir."""
    parts = [p.strip() for p in re.split(r'\s*-\s*', t)]
    out, carry = [], ''
    for p in parts:
        if not p:
            continue
        if len(p.split()) == 1 and not carry and (norm(p) in ('aci', 'tatli', 'sebze') or re.search(r'(?:li|lu)$', norm(p))):
            carry = p   # sonrakini niteleyen kelime: "ACI- BİBER SALÇASI", "SOĞANLI-BİBERLİ DOĞRANMIŞ DOMATES"
            continue
        out.append((carry + ' ' + p).strip() if carry and carry.upper() in ('ACI', 'TATLI') else
                   ((carry + '-' + p) if carry else p))
        carry = ''
    if carry:
        out.append(carry)
    return out


def _prep(page):
    rows = chd_rows(page['content']['rendered'])
    out, started = [], False
    for i, r in enumerate(rows):
        raw = _ifix(r['text'])
        n0 = norm(raw)
        if not n0 or NOISE_RX.match(n0) or _NOISE2.search(n0):
            continue
        if not started:
            if re.search(r'(glutensiz )?firma onayli', n0):
                started = True
            continue
        t = strip_marker(raw)
        n = norm(t)
        if not n:
            continue
        lead = _ifix(r['lead'])
        m = re.match(re.escape(lead) + r'([A-Za-zÇĞİÖŞÜçğıöşü]+)', raw) if lead else None
        if m:
            lead += m.group(1)   # kalın kısım kelimenin ortasında bitmiş: "<b>ALTUNİZAD</b>E LOKUM"
        rec = {'i': i, 'raw': raw, 't': t, 'n': n, 'toks': n.split(), 'red': 'r' in r['cls'], 'und': 'u' in r['cls'],
               'bold': r['bold'], 'lead': lead, 'num': _enum(raw),
               'bullet': bool(re.match(r'^\s*[•·*▪◦]', raw))}
        prev = out[-1] if out else None
        if prev and prev['red'] == rec['red'] and not (prev['red'] and prev['und']) and not rec['num'] and \
                not prev['t'].rstrip().endswith(':') and not head_cat(prev['t']) and \
                not rec['bullet'] and ((t.startswith('(') and len(rec['toks']) <= 25) or
                                       (t[:1].islower() and len(rec['toks']) <= 6)):
            prev['t'] = clean(prev['t'] + ' ' + t)   # bir önceki satırın devamı: "(Elban tahin)", "birçok ürünü mevcut"
            prev['n'] = norm(prev['t'])
            prev['toks'] = prev['n'].split()
            prev['merged'] = True
            continue
        out.append(rec)
    for a, b in zip(out, out[1:] + [None]):
        a['next_num'] = b['num'] if b else None
    return out


def parse_chd_list(page, styled, core=None):
    """Yiyecek (styled=True: başlıklar kırmızı/altı çizili) ve içecek (styled=False: düz metin) sayfaları.

    core: İstanbul/Ankara markaları {'names': {anahtar: ad}, 'count': {anahtar: satır}, 'cats': {anahtar: {kategori}}}
    — aynı markanın aynı anahtarla yazılması ve kategorinin hizalanması için. Satırlar 'bk' (marka anahtarı ya da
    None) ve 'bdisp' (görünen ad) taşır.
    """
    nm = _Names(core or {})
    rows = _prep(page)
    for r in rows:   # ön tarama: sayfada açıkça marka olarak yazılmış adlar (sonraki düz yazımları da tanınsın)
        ld = re.split(r'[(]', r['lead'])[0] if r['lead'] else ''
        lt = _caps_cut(ld, norm(strip_marker(ld)).split()) if ld else []
        nt = _name_toks([x for x in lt if x not in _LEAD_SKIP] if lt else [], 4)
        if nt and not head_cat(r['lead']):
            nm.add_page(nt, _span_words(r['lead'], lt, len(nt)))
    lines = []
    st = {'cat': None, 'head': '', 'blk': None, 'warn': None, 'run': None, 'prev': None, 'bul': None}

    def emit(r, text, kind, key, c=None, blk=None, order=None):
        dom = CAT[st['cat']]['domain'] if st['cat'] in CAT else 'gida'
        if key:   # üretici adından sonra İstanbul/Ankara'da ayrı marka: "TAT Pastavilla Bahçe Sos" → Pastavilla
            tt = norm(text).split()
            k1, n1, _ = nm.match(tt, page=False)
            if k1 != key:   # sayfada bir kez geçen ad: "Mauri üretimi Efsane hamur mayası"
                n1 = next((x for x in (1, 2, 3) if ''.join(tt[:x]) == key), 0)
                k1 = key if n1 else k1
            j = n1
            while j < len(tt) and j < n1 + 3 and tt[j] in _MAKER:
                j += 1                           # "Mauri üretimi Efsane …", "AHENK GIDA gıda üretimi Serel …"
            made = any(tt[x] in _MADE for x in range(n1, j))
            if k1 == key and j < len(tt) and (made or (j == n1 and tt[n1] not in GENERIC)):
                k2, n2, s2 = nm.match(tt, j, page=False)
                if k2 and k2 != key and k2 in nm.core and (s2 == 'known' or made):
                    key = k2
        if key and re.match(r'(?i)\s*not\s*[:.]\s*\S', text):
            text = re.sub(r'(?i)^\s*not\s*[:.]\s*', '', text)   # markalı satır not değil: "NOT: MABEL İN BU ÜRÜNLERİ …"
        ln = make_line(SRC, dom, c or st['cat'], text, st['head'], key, kind, r['i'] if order is None else order,
                       bool(key))
        ln['bk'] = key
        ln['_n'] = norm(text)
        ln['_blk'] = blk
        ln['_hc'] = st['cat']
        lines.append(ln)
        return ln

    def cat_of(ln, blk_mixed=None, fallback=None):
        """Satırın kategorisi: blokta ürün adından; tek satırda yalnız güçlü ve başlıkla çelişen ürün adı taşır."""
        head_c = ln['cat']
        n = ln['_n']
        if blk_mixed is None:
            n = norm(re.sub(r'\([^)]*\)?', ' ', ln['text'])) or n
            n = re.sub(r'^.*\b(?:haric|disinda|disindaki)\b', '', n).strip() or n   # "X ve Y dışında kalan ürünlerimiz"
        if ln['bk']:
            bt = (set(norm(nm.disp.get(ln['bk'], '')).split()) | {ln['bk']}) - {'pastavilla'}   # ad, ürün türünü de söylüyor
            n = ' '.join(x for x in n.split() if x not in bt)
        best, strong, cats = _classify(n, first=blk_mixed is None, prefer_strong=bool(blk_mixed))
        if blk_mixed is not None:
            if best and (strong or blk_mixed):
                return best
            return fallback or head_c
        hfam = CAT[head_c]['family'] if head_c in CAT else None
        if best and strong and best != head_c and head_c == hfam and best in CAT and CAT[best]['family'] == hfam and \
                _first_pos(n, best) <= _first_pos(n, head_c):
            return best   # genel başlık altında daha belirli tür: "SOSLAR" → "Pastavilla Bahçe Sos" makarna sosu;
            # ama satır önce genel ürünü sayıyorsa ("Keçi sütü … çikolatalı süt") başlık kalır
        if ln['kind'] in (None, 'ok') and best and strong and best != head_c and head_c not in cats and \
                not any(best in g and head_c in g for g in _NEAR) and \
                not any(c != best and c in CAT and CAT[c]['family'] == hfam for c in cats):
            return best
        return head_c

    def close_block():
        b = st['blk']
        st['blk'] = None
        if not b:
            return
        kids = [x for x in b['items'] if x['kind'] != 'note']
        strong_cats = set()
        for x in kids:
            best, strong, _ = _classify(x['_n'])
            if best and strong:
                strong_cats.add(best)
        mixed = b['mixed'] or len(strong_cats) >= 3
        fb = 'diger-gida' if b['mixed'] else None
        for x in kids:
            x['cat'] = cat_of(x, mixed, fb) if x['cat'] == b['cat0'] else x['cat']
        h = b['hdr']
        info = bool(re.search(r'\([^)]*,', h['text']))   # "Sarelle (Findikli, Bitterli, Duo)"
        if kids and (not (b['product'] or info) or b['label'] or any(x['_n'] == h['_n'] for x in kids)):
            h['_drop'] = True
        elif kids:
            h['cat'] = cat_of(h, mixed, fb)
        else:
            h['cat'] = cat_of(h)

    def heading_of(r):
        t = r['t']
        if neg_kind(t) == 'warn':
            return None, None, None
        head_part = re.split(r'[(]', t)[0]
        hpw = norm(head_part).split()
        lead_c = head_cat(r['lead']) if r['lead'] else None
        cid, rest = None, None
        if styled and (r['red'] or r['und']) and (r['bold'] >= 0.6 or lead_c or (r['red'] and len(hpw) <= 6)) \
                and len(hpw) <= 12:
            cid = head_cat(t) or lead_c
        elif not styled and len(hpw) <= 5 and (is_upperish(head_part) or head_part.rstrip().endswith(':') or
                                               r['raw'].lstrip().startswith('*')):
            cid = head_cat(t)
        if cid:
            rest = clean(re.sub(r'[()]', ' ', t.split(':', 1)[1])) if ':' in t else ''
            if not norm(rest):
                paren = re.search(r'\(([^)]{3,})\)?', t)
                rest = clean(paren.group(1)) if paren and len(norm(paren.group(1)).split()) >= 3 else ''
            return cid, rest, t.split(':', 1)[0] if ':' in t else t
        pre = t.split(':', 1)[0] if ':' in t else None
        if pre is not None and 0 < len(norm(pre).split()) <= 3 and head_cat(pre):
            rest = clean(t.split(':', 1)[1])   # satır içi ara başlık: "TURŞU : Bütün turşular serbest"
            if rest.startswith('(') and len(norm(rest).split()) <= 2:
                rest = ''   # "SÜTLÜ TATLILAR: (PASTANEDE SATILAN)"
            return head_cat(pre), rest, pre
        if r['lead'] and lead_c and lead_c != st['cat'] and 1 <= len(norm(r['lead']).split()) <= 3 and \
                len(r['toks']) > len(norm(r['lead']).split()) + 2 and all(x in _CATWORDS for x in norm(r['lead']).split()):
            return lead_c, t, r['lead']   # "PATLAMIŞ MISIR Eğerki patlatılan yeri biliyorsanız …"
        return None, None, None

    def note_like(r, key, stg=None):
        n, words = r['n'], r['toks']
        if key and not (stg == 'weak' and (_ALLFREE.search(n) or 'hepsi' in words or _CHD_NOTE.match(n))):
            return False
        if words[0] in _SENT or _ALLFREE.search(n) or 'hepsi' in words or len(words) > 6:
            return True
        if re.search(r'\b(yonetmelig\w*|kodeksi|tebligi|alabilirsiniz|tercih edin)\b', n):
            return True
        return False

    def member(r, key, stg, b):
        """Satır açık bloğun mu? → (evet/hayır, marka, güç). Bloğun ürünlerinin yazımıyla aynı yazılmış satırdaki
        bilinen ad bloğun ürün adıdır ("KOSKA" bloğunda "SULTAN LOKUMLAR")."""
        t, toks = r['t'], r['toks']
        numbered = r['num'] is not None and (b['num'] or not b['items']) and b['strength'] == 'strong'
        caps = not any(c.islower() for c in t)
        kids_caps = [x for x in b['items'] if not any(c.islower() for c in x['text'])]
        if key and stg == 'known' and key != b['key'] and caps and b['items'] and \
                len(kids_caps) * 2 >= len(b['items']):
            key, stg = None, None   # "KOSKA" bloğunda "SULTAN LOKUMLAR", Koza'da "407-RAMA KREMA"
        if numbered:
            return True, key, stg   # numaralı firma listesi: "KOZA GIDA'NIN 420 ADET ÜRÜNÜ" → "25-TURITELLA - …"
        if key and stg in ('explicit', 'known') and key != b['key']:
            return False, key, stg
        if b['num'] and r['num'] is None and not (toks[0] in GENERIC) and \
                not (r.get('next_num') and 0 < r['next_num'] - b['last'] <= 2):
            return False, key, stg   # numaralı liste bitti (numarası bozuk yazılmış tek satır hariç: "S256-İYAH …")
        if key == b['key'] or toks[0] in GENERIC or toks[0] in _CONT or re.match(r'^\d', toks[0]):
            return True, key, stg
        if b['strength'] == 'weak':
            return bool(_distinct(toks, b['ktoks']) & b['words']), key, stg
        if b['warned'] and not r['red']:
            return False, key, stg   # firmanın kırmızı uyarısından sonra gelen yeni ad: Evliya'dan sonra "Kalipso …"
        return True, key, stg

    def process(r):
        t, n, toks = r['t'], r['n'], r['toks']
        # ---- kategori başlığı
        cid, rest, htext = heading_of(r)
        if cid:
            close_block()
            st.update(cat=cid, head=_clean_head(htext), warn=None, run=None, prev=None, bul=None)
            if rest and norm(rest):
                rr = dict(r, t=rest, n=norm(rest), toks=norm(rest).split(), lead='', num=None)
                key, stg = _own(rr, nm) if rest != t else (None, None)
                if key and stg in ('explicit', 'known') and not note_like(rr, None):
                    st['prev'] = emit(rr, rest, _kind(rest, rr['n']), key)
                    st['prev']['cat'] = cat_of(st['prev'])
                else:
                    emit(rr, rest, 'note', None)
            return
        if st['cat'] is None:
            return
        # ---- ara etiket ("Gluten içermeyen ürünlerimiz:") ve büyük harfli genel ara başlık ("ŞEKERLİ VANİLİN")
        if not st['blk'] and t.rstrip().endswith(':') and len(toks) <= 6 and \
                _own(r, nm)[1] not in ('explicit', 'known'):
            return
        # ---- marka başlığı
        hb = None if (st['warn'] and r['red']) else _header(r, nm, styled)
        b = st['blk']
        if hb and b and (hb['key'] == b['key'] or (b['strength'] == 'strong' and hb['strength'] == 'weak' and
                                                     member(r, *_own(r, nm), b)[0])):
            hb = None   # "KOSKA ÜRÜNLERİ" bloğundaki "KOSKA", "SULTAN LOKUMLAR"; "MUDURNU" altındaki "Harnup pekmezi"
        if hb and not r.get('merged'):
            close_block()
            st['warn'] = None
            st['run'] = None
            st['bul'] = None
            ln = emit(r, t, _kind(t, n), hb['key'])
            st['blk'] = {'key': hb['key'], 'strength': hb['strength'], 'product': hb['product'], 'label': hb['label'],
                         'mixed': hb['mixed'], 'items': [], 'hdr': ln, 'cat0': st['cat'], 'num': False, 'warned': False,
                         'last': 0,
                         'words': set(), 'ktoks': set(norm(nm.disp.get(hb['key'], '')).split()) | {hb['key']}}
            ln['_blk'] = st['blk']
            st['prev'] = ln
            return
        if not st['blk'] and len(toks) <= 3 and is_upperish(t) and all(x in GENERIC or _PROD_TOK.fullmatch(x)
                                                                       for x in toks) and 'hepsi' not in toks:
            st['prev'] = None
            return
        key, stg = _own(r, nm)
        kind = _kind(t, n)
        if toks[0] == 'dikkat' and len(toks) <= 6 and not POS_RX.search(n):
            kind = 'warn'   # "DİKKAT: Momstok anne çayı" (açıklaması bir sonraki satırda)
        # ---- kırmızı uyarı bloğunun devamı ("KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:" altındaki kırmızı maddeler)
        w = st['warn']
        if w and r['red']:
            k2 = key if (key and stg in ('explicit', 'known') and key != w['key']) else w['key']
            if POS_RX.search(n) and not NEG_RX.search(n):   # "NOT: MABEL İN BU ÜRÜNLERİ DIŞINDAKİLER SERBEST"
                st['warn'] = None
                ln = emit(r, t, kind, k2, blk=w['blk'])
            else:
                ln = emit(r, t, 'warn', k2, blk=w['blk'])
            if w['blk'] is not None:
                w['blk']['items'].append(ln)
            else:
                ln['cat'] = cat_of(ln)
            st['prev'] = ln
            return
        st['warn'] = None
        # ---- marka bloğu: bu satır bloğun mu?
        b = st['blk']
        if b:
            numbered = r['num'] is not None and (b['num'] or not b['items']) and b['strength'] == 'strong'
            inb, key, stg = member(r, key, stg, b)
            if not inb:
                close_block()
                b = None
        if b:
            if (toks[0] in _SENT and toks[0] not in _CONT and not (key and stg in ('explicit', 'known'))) or \
                    _CHD_NOTE.match(n):
                emit(r, t, 'note', None, blk=None)
                return
            if b['strength'] == 'strong' and len(t.split('-')) >= 5 and not any(c.islower() for c in t):
                parts = _split_dash_list(t)
            else:
                parts = [t]
            if numbered:
                lb = _lead_brand(r, nm)
                k2 = lb[0] if lb else (_trailing(r, nm) or b['key'])
            else:
                k2 = key if (key and stg in ('explicit', 'known')) else (_trailing(r, nm) or b['key'])
            for j, p in enumerate(parts):
                pn = norm(p)
                ln = emit(r, p, _kind(p, pn) if len(parts) > 1 else kind, k2, blk=b, order=r['i'] + j / 100)
                b['items'].append(ln)
                if ln['kind'] == 'warn' and r['red']:
                    st['warn'] = {'key': k2, 'blk': b}
                    b['warned'] = True
            b['words'] |= _distinct(toks, b['ktoks'])
            if r['num'] is not None:
                b['num'] = True
                b['last'] = r['num']
            elif b['num']:
                b['last'] += 1
            st['prev'] = ln
            return
        # ---- bağımsız satır
        prev = st['prev']
        if r['num'] is not None:
            run = st['run']
            if run is None or r['num'] in (1, 2) and r['num'] <= run['last']:
                owner = prev['bk'] if (prev is not None and prev['kind'] != 'note' and prev.get('_num') is None) else None
                run = st['run'] = {'owner': owner, 'last': r['num']}
            run['last'] = r['num']
        else:
            st['run'] = None
        if r['bullet']:   # madde işaretli liste ilk maddenin markasıyla: "*HACI ŞERİF …" → "*Erkek Bebek Dökme …"
            if st.get('bul') and not (key and stg in ('explicit', 'known')):
                key, stg = st['bul'], 'explicit'
        else:
            st['bul'] = None
        if not (key and stg in ('explicit', 'known')):
            tr = _trailing(r, nm)
            if tr and (r['num'] is not None or (prev is not None and prev.get('_tr') == tr)):
                key, stg = tr, 'explicit'
            elif r['num'] is not None and st['run'] and st['run']['owner'] and (not key or toks[0] in GENERIC):
                key, stg = st['run']['owner'], 'explicit'
            elif toks[0] in _CONT and prev is not None and prev['bk']:
                key, stg = prev['bk'], 'explicit'   # "bunların dışındaki baharatlar gluten içermez"
        if kind == 'warn' and not key:
            kind = 'note'   # markasız genel uyarı: "Soya sosu (Glutenli)"
        elif note_like(r, key, stg):
            kind = 'note'
        ln = emit(r, t, kind, key if kind != 'note' else None)
        if r['bullet'] and not st.get('bul') and ln['bk']:
            st['bul'] = ln['bk']
        ln['_num'] = r['num']
        ln['_tr'] = _trailing(r, nm)
        ln['cat'] = cat_of(ln)
        if kind == 'warn' and r['red']:
            st['warn'] = {'key': key, 'blk': None}
        st['prev'] = ln

    for r in rows:
        process(r)
    close_block()
    out, seen = [], set()
    for ln in lines:
        if ln.get('_drop'):
            continue
        sig = (ln['bk'], ln['cat'], ln['kind'], ln['_n'])
        if sig in seen:
            continue
        seen.add(sig)
        ln['bdisp'] = nm.disp.get(ln['bk']) if ln['bk'] else None
        ln['ctx'] = ln['bk']
        if ln['cat'] != ln['_hc']:   # ürün kendi adıyla başka kategoride: sayfa başlığı ("KOKOREÇ") onu anlatmıyor
            hdr = (ln['_blk'] or {}).get('hdr')
            ln['h'] = hdr['text'] if hdr is not None and hdr is not ln else ''
        ln['domain'] = CAT[ln['cat']]['domain']
        for k in ('_n', '_blk', '_num', '_tr', '_drop', '_hc'):
            ln.pop(k, None)
        out.append(ln)
    return out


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
