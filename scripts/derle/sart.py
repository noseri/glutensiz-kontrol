# -*- coding: utf-8 -*-
"""Satırın içindeki şartlar: hangi ürünler HARİÇ tutuluyor, satır onay mı yoksa yalnızca "etiketi okuyun" kuralı mı?

Neden ayrı: "Sütaş (krem peynir hariç)" satırı Sütaş'ı onaylar ama krem peyniri onaylamaz. Hariç tutulan sözcükler
ayrılmazsa uygulamada "sütaş krem peynir" araması bu satırı bulur ve ürünü onaylıymış gibi gösterir.
"""
import re
import unicodedata

from .metin import norm

# harf harf sadeleştirme: noktalama ve uzunluk korunur (parantez, cümle ve virgül sınırları gerekir)
_HARF = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')


def _sade(t):
    """Uzunluğu değiştirmeden sadeleştirir: sonuçtaki konumlar özgün metindekiyle aynıdır."""
    return ''.join(c if len(c) == 1 else c[0] for c in (x.lower() for x in t.translate(_HARF)))


# "gluten içerir / içeriyor / içerebilir / içermektedir / ihtiva eder / bulunur / var", "glutenlidir", "buğday içerir"
# (içermez, bulunmamaktadır, yok değil)
_ICERIR = re.compile(r'\bgluten\s+(?:icer(?:ir|iyor|ebilir|mektedir|mekte)|bulun?maktadir|bulunur|ihtiva\s+e(?:der|diyor|tmektedir)|var(?:dir)?)\b|'
                     r'\bglutenli(?:dir(?:ler)?\b|\s*$)|\bbugday\s+unu\s+mevcut\b(?!\s+degil)|'
                     r'\b(?:bugday|arpa|cavdar)(?:\s+(?:unu|proteini|malti|nisastasi))?\s+(?:icer(?:ir|iyor|mektedir)|bulunur|bulunmaktadir|vardir)\b')
# tırnak içindeki ya da "yazılı ise / yazıyorsa" gibi koşula bağlı söz ürün adı değil, etikette aranacak yazıdır
_ETIKET_SOZU = re.compile(r'[“"„][^”"“]*[”"]|\bgluten\s+icer\w*\s+(?:veya\s+gluten\s+\w+\s+)?(?:yazili|yazan|yazarsa|yaziyor|yazsa|yazmiyorsa|ibareli)\w*|\bbugday\s+icer\w*\s+yaz\w*')
_DISINDA = re.compile(r'\bdisinda\w*(?:\s+kalan)?')
_HARIC = re.compile(r'\bharic(?!en\b)\w*')          # hariç, hariçtir, haricinde, harici ("haricen kullanılır" değil)
_YASAK = re.compile(r'(\S+)\s+yasak\w*')            # "… hepsi serbest Donsa yasak"
# "Latte serbest değil", "gofretliler uygun değildir", "… için onay veremiyorlar"
_DEGIL = re.compile(r'([^,;]+?)\s+(?:serbest|uygun|glutensiz)\s+degil\w*|([^,;]+?)\s+icin\s+(?:\w+\s+)?onay\s+ver(?:eme|me)\w*')
_KULLANMADAN = re.compile(r'((?:\w+\s+(?:ve|veya|ya\s+da)\s+)?\w+)\s+kullan(?:ilmaksizin|ilmadan|madan)\b')   # "külah ve kornet kullanılmaksızın"
_OLMAYANLAR = re.compile(r'\bserbest\s+olmayanlar\)?\s*:?\s*(.+)$')   # "(Serbest olmayanlar) Çikolatalılar, Kakaolular"
_PARANTEZ_OLMAYAN = re.compile(r'\(\s*(?!serbest\b)([^()]{3,40}?)\s+olmayanlar\s*\)')     # "Bağdat Baharat(Karışım Olmayanlar)"
_PARANTEZ_ICERIR = re.compile(r'([^.:;(),]+)\(\s*gluten\s+icerir\s*\)')     # "Akide şekerleri glutensiz.Hurma şekerleri(gluten içerir)"
_PARANTEZ_HARIC = re.compile(r'\(([^()]*)\)\s*haric(?!en\b)\w*')       # "(Pirinç patlaklı donaci ve Kokolin) hariç bütün …"
_ALMA = re.compile(r'\b(?:almayiniz|almayin|kullanmayiniz|tuketmeyiniz|tuketmeyin|yemeyin|yemeyiniz|tuketilmemeli\w*|kullanilmamali\w*|'
                   r'tuketilmez|kullanilmaz|onerilmez|onerilmiyor|tavsiye\s+edilmez)\b')
_KOSUL = re.compile(r'\bokumadan\b|\byazi(?:li|yorsa)\b|\byazarsa\b|\bdiger\w*|\beger\b|\byazmayan\w*')
_AYIR = re.compile(r'\s*(?:,|/|&|\+|;|\bve\b|\bveya\b|\bile\b)\s*')
# hariç tutulan ürünün adı sayılmayan sözcükler
_BOS = set('''dikkat firma firmanin firmasinin firmasi urun urunleri urunu urunler urunlerini uretimi menudeki iceceklerden yiyeceklerden
diger digerleri digerlerini bu su bunlar bunlarin bunun olan olanlar tum butun hepsi sadece yalniz ayrica gluten iceren
ise de da in edin yani ancak lutfen icin gida gidanin ama cesitlerimizde cesidimizde urunlerimizde urunlerimizin
cesitleri cesit olanlari iz miktarda eser lerde larda ler lar colyakli colyaklilar colyaklilara colyak hastalari
yaziyorsa eger ki'''.split())


def _adlar(parca):
    """Hariç tutulan parçayı ürün adlarına böl: "HÖŞMERİM ve PROFİTEROL" → ["hosmerim", "profiterol"]"""
    out = []
    for p in _AYIR.split(parca):
        toks = [w for w in norm(p).split() if w not in _BOS and len(w) > 1 and not w.isdigit()]
        while len(toks) > 1 and any(t[:5] == toks[0][:5] for t in toks[1:]):
            toks.pop(0)   # "Gözde helvaları yaz helvası hariç" → yaz helvası
        if len(toks) > 2 and any(t[:5] == toks[1][:5] for t in toks[2:]):
            toks = toks[2:]
        if toks:
            out.append(' '.join(toks[-6:]))
    return out


def _cumleler(text):
    """(cümle, parantez içi mi) çiftleri; etikette aranacak yazılar ("gluten içerir" yazıyorsa …) atılmış hâlde."""
    s = _ETIKET_SOZU.sub(lambda m: ' yaziyorsa ' if 'icer' in m.group(0) else ' ', _sade(text))   # "… yazıyorsa almayın" koşulu kalsın
    icler = re.findall(r'\(([^()]*)\)?', s)
    dis = re.sub(r'\([^()]*\)?', ' . ', s)
    for blok in icler + [dis]:
        for c in re.split(r'(?<!\bdr)[.!?…:]+|\bdikkat\b', blok):
            if norm(c):
                yield c, blok is not dis


# kuralın okuyamadığı karma cümleler: (satırı tanıyan desen, hariç tutulan ürünler). Metin değişirse desen tutmaz ve
# tests/test_sart.py uyarır; o zaman satır yeniden okunup burası güncellenir.
ELLE = [
    (re.compile(r'^sutas urunleri biskuvili buyumix\b.*\bdisindaki urunler gluten icermiyor'),
     ('biskuvili buyumix', 'biskuvili taze peynir', 'biskuvili uht sut', 'kremsimit', 'susamli cubuklu eritme peynir')),
    (re.compile(r'^altinkilic kefir sadece kayisi keten tohumlu\b'), ('kayisi keten tohumlu kefirli yogurt',)),
    (re.compile(r'^dostino ak gida uretimi bebe biskuvililer haric'), ('bebe biskuvililer',)),
    (re.compile(r'^nuri toplar sade kahveleri glutensizdir dikkat sutlu\b'), ('sutlu kahveleri',)),
    (re.compile(r'^akdo dondurmalari gluten iceren urunlerimiz 1 oreolu\b.*\bbunlarin disindakiler gluten icermez'),
     ('oreolu', 'kestaneli', 'meyve sakizli', 'mangolu', 'mini kornet', 'italyan karamelli', 'hindistan cevizli',
      'bitter cikolatali', 'soguk salep')),
    (re.compile(r'\bbiskuvili buyume kupu ve incir tahilli kefir disinda kalan\b'), ('biskuvili buyume kupu', 'incir tahilli kefir')),
    (re.compile(r'^destan sanita gida\b.*\bsadece kimyon icin onay veremiyorlar'), ('kimyon',)),
    # hariç tutulan ürün adı içermeyenler
    (re.compile(r'^haci serif glutensiz cikolatalar\b.*\byazanlar serbest degil'), ()),
    (re.compile(r'^diger urunlerimiz olan jelly sakiz\b.*\byasal alerjen limiti'), ()),
    (re.compile(r'^chocolat stella dikkat chili ve baobab fruit\b.*\bglutenli'), ()),   # yalnız iki ürünü onaylı: satır "şartlı" kalır
]
# firması yazmayan uyarı satırı → marka anahtarı (ham sayfada o markanın ürünlerinin arasında duruyor)
UYARI_MARKASI = [
    (re.compile(r'^soya sosu glutenli$'), 'everfresh'),
]


def uyari_markasi(n):
    return next((b for rx, b in UYARI_MARKASI if rx.search(n)), None)


def haric_adlar(text):
    """hariç tutulan adların satırdaki özgün yazımı: ["krem peynir"], ["HÖŞMERİM", "PROFİTEROL"]"""
    text = unicodedata.normalize('NFC', text)
    s, out = _sade(text), []
    for ad in haric(text):
        kalip = r'\b' + r'\W+'.join(map(re.escape, ad.split()))
        m = re.search(kalip + r'\b', s) or (' ' in ad and re.search(kalip, s))   # "… kefirli yoğurtta gluten var" → "… kefirli yoğurt"
        out.append(text[m.start():m.end()] if m else ad)
    return out


def haric(text):
    """Satırın açıkça hariç tuttuğu ya da "gluten içerir" dediği ürün adları (sadeleştirilmiş), sırayla ve bir kez."""
    text = unicodedata.normalize('NFC', text)
    n = norm(text)
    out = []
    for rx, adlar in ELLE:
        if rx.search(n):
            return list(adlar)
    if etiketi_yok_say(text):
        return []
    s = _sade(text)
    for rx in (_PARANTEZ_HARIC, _PARANTEZ_ICERIR, _PARANTEZ_OLMAYAN):
        for m in rx.finditer(s):
            out += _adlar(m.group(1))
    m = _OLMAYANLAR.search(s)
    if m:
        out += _adlar(m.group(1))
    for cumle, ic in _cumleler(text):   # parantez içleri ayrı, parantez dışı ayrı okunur
        # parantez dışında yalnızca son virgülden ya da tireden sonrası: "A, B, C hariç" → C, "Yoğurt- meyveliler hariçtir" → meyveliler
        son = lambda m: cumle[:m.start()] if ic else re.split(r',|\s-|-\s|–', cumle[:m.start()])[-1]
        m = _HARIC.search(cumle)
        if m:
            out += _adlar(son(m))
        m = _DISINDA.search(cumle)
        if m:   # "A, B ve C dışındaki ürünler" → hepsi; "… içeceklerden X dışındaki" → X
            out += _adlar(cumle[:m.start()] if ic else re.sub(r'^.*\b\w+(?:den|dan)\s+', '', cumle[:m.start()]))
        for m in _DEGIL.finditer(cumle):
            out += _adlar(m.group(1) or m.group(2))
        m = _ICERIR.search(cumle)
        if m:
            out += _adlar(cumle[:m.start()])
        for m in _KULLANMADAN.finditer(cumle):
            out += _adlar(m.group(1))
        m = _YASAK.search(cumle)
        if m:
            out += _adlar(m.group(1))
        m = _ALMA.search(cumle)
        if m and not _KOSUL.search(cumle):   # "meyveli yoğurtları almayınız"
            out += _adlar(son(m))
    return list(dict.fromkeys(out))


def uyari_satiri(text):
    """Satırın KENDİSİ gluten uyarısı mı? "X ekmeği gluten içerir", "X (GLUTEN İÇERİR)", "X tüketmeyiniz".

    Uyarı cümlesi başka bir ürünün adını veriyorsa ("… Dikkat: Y gluten içerir") satır onay kalır, Y hariç listesine girer.
    """
    cs = list(_cumleler(text))
    kotu = [c for c, _ in cs if _ICERIR.search(c) or (_ALMA.search(c) and not _KOSUL.search(c))]
    if not kotu:
        return False
    if len(kotu) == len(cs):
        return True
    adsiz = [c for c in kotu if not norm(re.split(_ICERIR if _ICERIR.search(c) else _ALMA, c)[0])]
    return bool(adsiz)


# onay değil, "etiketi okuyup karar verin" kuralı: iki listede yazması ürünü yeşil yapmaz
_KURAL = re.compile(
    r'okumadan\s+alm\w+|okumaniz\s+gerek\w*|okuyunuz|etiket\w*\s+okuyun|etiketine\s+dikkat|icerik\s+bilgisi\s+okunmali|'
    r'(?:uzeri|uzerini|uzerlerini|ambalaji|ambalajini|etiketi|etiketini|etiketlerini|icindekiler|icindekileri)\s+oku(?:yarak|yun|nmali)|'
    r'(?:etiket|ambalaj)\w*\s+(?:bilgilerine\s+)?(?:bakin\w*|kontrol\s+ed\w+)|'
    r'gluten\s+yazmiyorsa|yazili\s+ise\s+tuketil\w+|yazili\s+olanlar\s+kullanilmaya\w+')


def etiket_kurali(text):
    return bool(_KURAL.search(re.sub(r'\s+', ' ', _sade(text))))


# "gluten içerebilir yazsa da serbest", "… yazısını dikkate almayınız": etiketteki uyarıyı yok say diyen satır
# başlıktaki ürün şartı: "TAVUK : (işlenmemiş olması koşuluyla)", "SİRKE : (balsamik ve malt olmaması koşuluyla)"
_BASLIK_KOSUL = re.compile(r'\b(?:olmasi|olmamasi)\s+kosuluyla\b')
_BASLIK_HARIC = re.compile(r'\(\s*([^()]*?)\s+olmamasi\b')
# paketin üstünde aranacak işaret: "O harfinde nazar boncuğu resmi olan Koska", "üzerinde glutensiz yazacak"
ISARET = re.compile(r'\bolmayanlar\b|\bnazar boncu\w* (?:resmi )?olan\b|\byazacak\b|\bkapali plastik\w*\b')
# onay yalnız ürünün "glutensiz" çeşidine: "Söke Glutensiz Un", "Polonez glütensiz pastırma", "(glutensiz yazmalı)".
# "tüm ürünleri glutensiz", "şu iki ürünü glutensiz." ve "glutensiz ibaresi mevcuttur" çeşit değil, bilgidir.
_CESIT = re.compile(r'(?:(\S+)\s+)?\bgluten[\s-]?(?:siz|free)\b(?!\s+(?:ibaresi|oldugu|ve laktoz))(\s*(?:[.;:)]|$))?')
_CESIT_SART = re.compile(r'\b(?:uzerinde\s+|paket\w*\s+)?gluten[\s-]?(?:siz|free)\b(?:\s+(?:yaz\w+|ibareli\w*|etiketi\s+olan\w*|etiketli\w*|amblemi?\w*))?')


def yalniz_glutensiz(text, marka=''):
    """Marka adı "Glutensiz Ada" gibiyse adındaki söz sayılmaz"""
    if 'gluten' in marka:
        return False
    s = re.sub(r'\b(?:www\.)?\S+\.(?:com|net|org)\S*', ' ', _sade(unicodedata.normalize('NFC', text)))
    s = re.sub(r'\byiyeceklerden ise gluten\S*', ' ', s)   # Starbucks: içeceklerin tümü onaylı, "glutensiz" yalnız keki içindir
    for m in _CESIT.finditer(s):
        # "… sadece bu iki sosu glutensiz.) diğerlerini tüketmeyiniz" yüklemdir; "Mısır Unu Glutensiz" çeşittir
        yuklem = m.group(2) and re.search(r'[iu]$', m.group(1) or '') and re.search(r'[a-z]', s[m.end():])
        if not yuklem and not re.search(r'(?:urunleri|cesitleri|hepsi|tumu|tamami)$', m.group(1) or ''):
            return True
    return False


def cesit_disi(text):
    """Satırın "glutensiz çeşidi" sözleri çıkarılmış, sadeleştirilmiş hâli: geriye başka bir şart kalıyor mu diye bakmak için"""
    return norm(_CESIT_SART.sub(' ', _sade(unicodedata.normalize('NFC', text))))


# kategorideki BÜTÜN markalar için yazılmış şart: "Bazı meyve sularının gluten içerdiği … ambalaj üzerini okuyunuz",
# "Konservelerin üzeri dikkatli okunmalıdır", "… karabuğday dikkatli bir şekilde ayıklanıp yıkandıktan sonra kullanılabilir".
# "Üzeri okunmak suretiyle tüm peynirler serbest" değil: o, adı yazmayan markalara verilen izindir.
_GENEL_SART = re.compile(r'\b(?:ambalaj|etiket|uzeri)\w*\b.*\b(?:okuyun\w*|okunmali\w*|dikkat\s+ed\w*)|\bayiklan\w*\b.*\byikan\w*')


def genel_sart(n):
    """n: sadeleştirilmiş not metni"""
    return bool(_GENEL_SART.search(n) and (re.search(r'\bgluten|\buyari', n) or 'yikan' in n) and not re.search(r'\bserbest\b', n))


def baslik_kosulu(h):
    return bool(_BASLIK_KOSUL.search(_sade(h or '')))


def baslik_haric(h):
    """Başlığın hariç tuttuğu ürünler: "SİRKE : (balsamik ve malt olmaması koşuluyla)" → ["balsamik", "malt"]"""
    m = _BASLIK_HARIC.search(_sade(h or ''))
    return _adlar(m.group(1)) if m else []


# şart gibi görünen ama gluten şartı olmayan sözler: nerede satıldığı, ambalajında "glutensiz" yazdığı
ZARARSIZ = re.compile(r'\bsadece eczanelerde\b|\bglutensiz ibaresi ?mevcuttur\b')

# son ağ: yukarıdaki kurallar cümleyi çözemese bile bu sözlerden biri geçen onay satırı "şartlı" sayılır (sarı), yeşil olmaz.
# Dernek şartı hiç görülmemiş bir cümleyle yazarsa hata güvenli tarafta kalır.
SUPHE = re.compile(r'\bgluten (?:icer(?!me)|var|bulun(?!ma[mz])|ihtiva)\w*|\b(?:yasak|tuketme|tuketilme|almay|alinma[mzy]|kullanma[ym]|'
                   r'kullanilma[mzy]|okumadan|degil|yalniz|bugday|cavdar|kontrol ed|bakin|onerilme|tavsiye edilme|istisna|olmayan|olmama|olmaz|supheli|sakinca|cikaril|risk)\w*|'
                   r'\barpa\b|\b(?:eser|iz) miktar')

_YOKSAY = re.compile(r'yazisini\s+dikkate\s+almay\w+|icerebilir\s+yazsa\w*|yasa\s+geregi\s+gluten|ambalajlarin\s+hepsine\s+yazildigi')


def etiketi_yok_say(text):
    return bool(_YOKSAY.search(re.sub(r'\s+', ' ', _sade(text))))


# "bütün markalar serbest" notu: 1 şartsız, 2 şartlı ("üzeri okunmak suretiyle", "sossuz ve sade"), 0 değil.
# "kullanılabilir" tek başına yetmez: "bazı UNLU mamuller kullanılabilir" bir uyarıdır, izin değil.
_SERBEST = re.compile(r'\b(?:serbest\w*|(?:kullanmasi|kullanilmasi) uygundur)\b')
_KULLANILIR = re.compile(r'\bkullanilabilir\b')
_HEPSI = re.compile(r'\b(?:tum|butun|hepsi|hepsinin|her)\b')
_SARTLI = re.compile(r'\b(?:okun\w*|okuy\w*|dikkat\w*|sart\w*|kosul\w*|genellikle|kurumsal|bilindik|taninmis|ibare\w*|amblem\w*|'
                     r'yazan|yoksa|sossuz|sade|cekirdek|ayikla\w*|yika\w*|olursa|ama)\b')
_UNLU = re.compile(r'\b(?:unlu|bugday\w*|arpa\w*|nisasta\w*|tahilli|glutenli|tuketmeyin\w*)\b')


def serbest(n):
    """n: sadeleştirilmiş not metni"""
    if _UNLU.search(n) or not (_SERBEST.search(n) or (_KULLANILIR.search(n) and _HEPSI.search(n))):
        return 0
    return 2 if _SARTLI.search(n) else 1
