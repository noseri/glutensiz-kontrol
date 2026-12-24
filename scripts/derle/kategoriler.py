# -*- coding: utf-8 -*-
"""Kategori tanımları (ad, alan, aile, eşleşme kalıpları) ve uyarı kalıpları."""
import re


# ------------------------------------------------------------ kategoriler ----
# (id, görünen ad, alan, aile, desenler) — sıra önemli: özel olan önce
CATS = [
    ('etiket-oku', 'Etiketi okunarak alınacak firmalar', 'gida', 'etiket',
     [r'okunarak alinmasi', r'uzeri okunarak', r'uzerini okuyacagimiz unilever gida', r'^unilever',
      r'^kent firmasi', r'^nestle firmasi', r'allerjen uyarisi uygulamasi']),
    ('atistirmalik', 'Atıştırmalık', 'gida', 'atistirmalik', [r'^atistirmalik']),
    ('ayran', 'Ayran', 'gida', 'ayran', [r'^ayran']),
    ('badem-unu', 'Badem unu', 'gida', 'un', [r'^badem unu']),
    ('baharat', 'Baharat', 'gida', 'baharat', [r'^baharat']),
    ('bal', 'Bal', 'gida', 'bal', [r'^bal\b']),
    ('balik', 'Balık', 'gida', 'et', [r'^balik']),
    ('bebek', 'Bebek ve anne ürünleri', 'gida', 'bebek', []),   # Çölyak Hastaları Derneği'nde bölüm; iki listede tek "BEBEK MAMASI" satırı
    ('alkollu', 'Alkollü içkiler (bira, rakı, votka, cin)', 'gida', 'alkol',
     [r'^bira\b', r'^raki\b', r'^ickiler', r'^raki votka']),
    ('sarap', 'Şarap', 'gida', 'alkol', [r'^sarap']),
    ('boza', 'Boza', 'gida', 'boza', [r'^boza']),
    ('bulgur', 'Bulgur (mısır bulguru)', 'gida', 'un', [r'^bulgur']),
    ('chia', 'Chia tohumu', 'gida', 'un', [r'^chia']),
    ('cips', 'Cips', 'gida', 'atistirmalik', [r'^cips']),
    ('cay', 'Çay', 'gida', 'icecek', [r'^cay\b']),
    ('cikolata-sosu', 'Çikolata sosu', 'gida', 'cikolata', [r'^cikolata sosu']),
    ('damla-cikolata', 'Damla çikolata', 'gida', 'cikolata', [r'^damla cikolata']),
    ('sicak-cikolata', 'Sıcak çikolata', 'gida', 'cikolata', [r'^sicak cikolata']),
    ('ekmek-ustu', 'Ekmek üstü çikolata, ezme ve kremalar', 'gida', 'cikolata', [r'^ekmek ustu']),
    ('cikolata', 'Çikolata', 'gida', 'cikolata', [r'^cikolata']),
    ('tatlandirici', 'Tatlandırıcı', 'gida', 'seker', [r'tatlandirici', r'^diyabetikler']),
    ('domates', 'Domates ürünleri', 'gida', 'salca', [r'^domates urun']),
    ('dondurma-kulahi', 'Dondurma külahı', 'gida', 'dondurma', [r'^dondurma kulah']),
    ('dondurulmus-sebze', 'Dondurulmuş sebze', 'gida', 'sebze', [r'^dondurulmus']),
    ('dondurma', 'Dondurma', 'gida', 'dondurma', [r'^dondurma', r'^glutensiz dondurma']),
    ('doner', 'Döner', 'gida', 'et', [r'^doner']),
    ('hamburger', 'Hamburger köftesi', 'gida', 'et', [r'^hamburger']),
    ('ekmek', 'Ekmek', 'gida', 'ekmek', [r'^ekmek']),
    ('lor', 'Lor', 'gida', 'sut', [r'^lor\b']),
    ('lokum', 'Lokum', 'gida', 'seker', [r'^lokum']),
    ('maca', 'Maca tozu', 'gida', 'un', [r'^maca\b']),
    ('makarna-sosu', 'Makarna sosu', 'gida', 'sos', [r'^makarna sos']),
    ('makarna', 'Makarna', 'gida', 'makarna', [r'^makarna', r'^kuskus', r'^noddle', r'^noodle']),
    ('manti', 'Mantı', 'gida', 'makarna', [r'^manti\b']),
    ('margarin', 'Margarin', 'gida', 'yag', [r'^margarin']),
    ('yogurt-mayasi', 'Yoğurt ve kefir mayası', 'gida', 'maya', [r'^yogurt ve kefir mayasi']),
    ('maya', 'Maya', 'gida', 'maya', [r'^maya\b']),
    ('mayonez', 'Mayonez', 'gida', 'sos', [r'^mayonez']),
    ('meyve-suyu', 'Meyve suyu', 'gida', 'icecek', [r'^meyve sulari', r'^meyve suyu']),
    ('aromali-sut', 'Aromalı süt', 'gida', 'sut', [r'^meyve aromali sut']),
    ('bitkisel-icecek', 'Gazlı ve bitkisel içecekler', 'gida', 'icecek', [r'^gazli', r'^badem sutu']),
    ('maden-suyu', 'Maden suyu', 'gida', 'icecek', [r'^maden suyu']),
    ('toz-icecek', 'Toz içecekler', 'gida', 'icecek', []),   # yalnızca Çölyak Hastaları Derneği listesinde
    ('misir-gevregi', 'Mısır gevreği', 'gida', 'atistirmalik', [r'^misir gevreg']),
    ('misir-nisastasi', 'Mısır nişastası', 'gida', 'un', [r'^misir nisasta']),
    ('misir-unu', 'Mısır unu', 'gida', 'un', [r'^misir unu']),
    ('hindistan-cevizi', 'Hindistan cevizi (un, yağ)', 'gida', 'un', [r'^hindistan ?cevizi']),
    ('irmik', 'İrmik (mısır irmiği)', 'gida', 'un', [r'^irmik']),
    ('jambon', 'Jambon, kavurma, füme et', 'gida', 'et', [r'^jambon', r'^kavurma']),
    ('kabartma-tozu', 'Kabartma tozu', 'gida', 'pasta-malz', [r'^kabartma']),
    ('kadayif', 'Kadayıf', 'gida', 'tatli', [r'^kadayif']),
    ('kahve', 'Kahve', 'gida', 'kahve', [r'^kahve', r'^granul kahve', r'^turk kahvesi', r'^nescafe$']),
    ('kinoa', 'Kinoa', 'gida', 'un', [r'^kinoa']),
    ('kakao', 'Kakao', 'gida', 'kahve', [r'^kakao']),
    ('karabugday', 'Karabuğday (greçka) ve unu', 'gida', 'un', [r'^karabugday']),
    ('karbonat', 'Karbonat', 'gida', 'pasta-malz', [r'^karbonat']),
    ('karton-bardak', 'Karton bardak', 'gida', 'diger', [r'^karton bardak']),
    ('diger-gida', 'Diğer ürünler', 'gida', 'diger', []),   # yalnızca Çölyak Hastaları Derneği listesinde
    ('kaymak', 'Kaymak', 'gida', 'sut', [r'^kaymak']),
    ('keciboynuzu', 'Keçiboynuzu (un, öz)', 'gida', 'un', [r'^keciboynuzu']),
    ('kefir', 'Kefir', 'gida', 'sut', [r'^kefir']),
    ('kestane-sekeri', 'Kestane şekeri', 'gida', 'seker', [r'^kestane sekeri']),
    ('kestane-unu', 'Kestane unu', 'gida', 'un', [r'^kestane unu']),
    ('kesme-seker', 'Kesme şeker', 'gida', 'seker2', [r'^kesme seker']),
    ('ketcap', 'Ketçap', 'gida', 'sos', [r'^ketcap']),
    ('kokorec', 'Kokoreç', 'gida', 'et', [r'^kokorec']),
    ('konserve', 'Konserve', 'gida', 'konserve', [r'konserve']),
    ('krem-santi', 'Krem şanti', 'gida', 'pasta-malz', [r'^krem santi']),
    ('krema', 'Krema', 'gida', 'sut', [r'^krema']),
    ('kuruyemis', 'Kuruyemiş ve çerez', 'gida', 'atistirmalik', [r'^kuruyemis']),
    ('labne', 'Labne', 'gida', 'sut', [r'^labne']),
    ('lavas', 'Lavaş ve tortilla', 'gida', 'ekmek', [r'^lavas', r'^tortilla']),
    ('limon-sosu', 'Limon sosu', 'gida', 'sos', [r'^limon sosu']),
    ('limonata', 'Limonata', 'gida', 'icecek', [r'^limonata']),
    ('eriste', 'Erişte', 'gida', 'makarna', [r'^eriste']),
    ('galeta-unu', 'Galeta unu', 'gida', 'un', [r'^galeta']),
    ('baklagil-unu', 'Nohut, mercimek, fasulye unu', 'gida', 'un',
     [r'^fasulye', r'^nohut unu', r'mercimek nohut unu']),
    ('un', 'Glutensiz un ve karışımlar', 'gida', 'un', [r'^glutensiz un', r'^unlar$']),
    ('gullac', 'Güllaç ve yufka', 'gida', 'gullac', [r'^gullac', r'^yufka']),
    ('hardal', 'Hardal', 'gida', 'sos', [r'^hardal']),
    ('corba', 'Hazır çorba', 'gida', 'corba', [r'^hazir corba']),
    ('helva', 'Helva', 'gida', 'seker', [r'^helva']),
    ('hindi', 'Hindi', 'gida', 'et', [r'^hindi\b']),
    ('nar-eksisi', 'Nar ekşisi', 'gida', 'sos', [r'^nar eksisi']),
    ('sos', 'Soslar (soya sosu dahil)', 'gida', 'sos',
     [r'^nar aromali sos', r'^soslar', r'^sos\b', r'^soya sosu', r'^soyali']),
    ('pasta-malzemesi', 'Pasta malzemeleri ve şeker hamuru', 'gida', 'pasta-malz',
     [r'^pasta susleme', r'^pasta malzeme']),
    ('pasta', 'Pasta ve yaş pasta', 'gida', 'tatli', [r'^pasta\b', r'^yas pasta', r'^profiterol']),
    ('pastirma', 'Pastırma', 'gida', 'et', [r'^pastirma']),
    ('patates-unu', 'Patates unu', 'gida', 'un', [r'^patates unu']),
    ('patlamis-misir', 'Patlamış mısır', 'gida', 'atistirmalik', [r'^patlamis misir']),
    ('pamuk-seker', 'Pamuk şeker', 'gida', 'seker', [r'^pamuk seker']),
    ('pekmez-tahin', 'Pekmez ve tahin', 'gida', 'pekmez', [r'^pekmez']),
    ('pestil', 'Pestil ve köme', 'gida', 'atistirmalik', [r'^pestil']),
    ('peynir', 'Peynir', 'gida', 'sut', [r'^peynir']),
    ('pismaniye', 'Pişmaniye', 'gida', 'seker', [r'^pismaniye']),
    ('pirinc-unu', 'Pirinç unu', 'gida', 'un', [r'^pirinc unu']),
    ('puding', 'Puding', 'gida', 'tatli', [r'^puding']),
    ('pudra-sekeri', 'Pudra şekeri', 'gida', 'seker2', [r'^pudra seker']),
    ('recel', 'Reçel', 'gida', 'recel', [r'^recel']),
    ('sakiz', 'Sakız', 'gida', 'seker', [r'^sakiz']),
    ('salam', 'Salam', 'gida', 'et', [r'^salam']),
    ('salca', 'Salça', 'gida', 'salca', [r'^salca']),
    ('salep', 'Salep', 'gida', 'icecek', [r'^salep']),
    ('sirke', 'Sirke', 'gida', 'sos', [r'^sirke']),
    ('sosis', 'Sosis', 'gida', 'et', [r'^sosis']),
    ('spirulina', 'Spirulina', 'gida', 'un', [r'^spirulina']),
    ('sucuk', 'Sucuk', 'gida', 'et', [r'^sucuk']),
    ('sutlu-tatli', 'Sütlü tatlılar', 'gida', 'tatli', [r'^sutlu tatli']),
    ('sut', 'Süt', 'gida', 'sut', [r'^sutler', r'^sut\b']),
    ('salgam', 'Şalgam suyu', 'gida', 'icecek', [r'^salgam']),
    ('sehriye', 'Şehriye', 'gida', 'makarna', [r'^sehriye']),
    ('sekerleme', 'Şekerleme', 'gida', 'seker', [r'^sekerleme']),
    ('tatli', 'Tatlı', 'gida', 'tatli', [r'^tatli\b']),
    ('tarhana', 'Tarhana', 'gida', 'corba', [r'^tarhana']),
    ('tavuk-harci', 'Tavuk ve köfte harcı', 'gida', 'et', [r'^tavuk ve kofte']),
    ('tavuk-suyu', 'Tavuk suyu', 'gida', 'corba', [r'^tavuk suyu']),
    ('tavuk', 'Tavuk', 'gida', 'et', [r'^tavuk']),
    ('teff', 'Teff', 'gida', 'un', [r'^teff']),
    ('tereyagi', 'Tereyağı', 'gida', 'sut', [r'^tereyag']),
    ('toz-seker', 'Toz şeker', 'gida', 'seker2', [r'^toz seker']),
    ('tursu', 'Turşu', 'gida', 'tursu', [r'^tursu']),
    ('vanilya', 'Vanilya', 'gida', 'pasta-malz', [r'^vanilya']),
    ('yogurt', 'Yoğurt', 'gida', 'sut', [r'^yogurt']),
    ('yulaf', 'Yulaf', 'gida', 'un', [r'^yulaf']),
    ('zeytin', 'Zeytin', 'gida', 'konserve', []),   # yalnızca Çölyak Hastaları Derneği listesinde
    # kozmetik / bakım
    ('kozmetik-oku', 'Etiketi okunacak bakım markaları', 'kozmetik', 'etiket',
     [r'kisisel bakim ve temizlik']),
    ('sampuan', 'Şampuan, sabun ve kişisel bakım', 'kozmetik', 'kozmetik', [r'sampuan']),
    ('makyaj', 'Makyaj malzemeleri', 'kozmetik', 'kozmetik', [r'^makyaj']),
    ('dis-macunu', 'Diş macunu', 'kozmetik', 'kozmetik', [r'dis macun']),
    ('deodorant', 'Deodorant', 'kozmetik', 'kozmetik', [r'deodorant']),
    ('krem-gunes', 'Krem, losyon ve güneş koruyucu', 'kozmetik', 'kozmetik',
     [r'gunes koruyucu', r'kremleri', r'losyon']),
    # ilaç ve takviye
    ('ilac-firma', 'İlaç firmaları (tüm ürünleri)', 'ilac', 'ilac', []),
    ('ilac', 'İlaçlar', 'ilac', 'ilac', []),
    ('takviye', 'Tıbbi gıda ve takviyeler', 'takviye', 'takviye', []),
]
CAT = {c[0]: {'id': c[0], 'name': c[1], 'domain': c[2], 'family': c[3]} for c in CATS}
_CAT_RX = [(c[0], c[2], [re.compile(p) for p in c[4]]) for c in CATS]

# Kategorinin kendisi hangi ürün türü? Satırın metninde tür yazmayabilir: PUDİNG başlığı altındaki "Dr. Oetker Kakaolu"
# "kakaolu puding"dir. Yazım: "niteleyen>tür|eş adı"; niteleyen varsa tek başına tür yetmez ("sos" araması çikolata sosunu
# ancak sade sos yoksa bulur), sondaki "!" niteleyen de aranmadıkça hiç sayılmaz ("pınar su" meyve suyu değildir). "~" ile başlayan
# eş ad satırda sayılır ama tek başına kategoriyi açmaz ("mısır" araması bulgur sayfası değildir).
# Birden çok ayrı ürünü toplayan kategorilerin (atıştırmalık, "jambon, kavurma, füme et", "pekmez ve tahin") türü yoktur:
# orada satırın kendi metninde yazmayan ürün onaylı sayılmaz. Ayrı türleri AYRI'da.
TUR = {
    'ayran': 'ayran', 'badem-unu': 'badem>un!', 'baharat': 'baharat', 'bal': 'bal', 'balik': 'balik', 'bebek': 'bebek|mama',
    'sarap': 'sarap', 'boza': 'boza', 'bulgur': 'bulgur|~misir', 'chia': 'chia|~tohum', 'cips': 'cips|chips', 'cay': 'cay|tea',
    'cikolata-sosu': 'cikolata>sos', 'damla-cikolata': 'damla>cikolata', 'sicak-cikolata': 'sicak>cikolata', 'cikolata': 'cikolata|chocolate|chocolat',
    'tatlandirici': 'tatlandirici|seker|stevia|fruktoz', 'domates': 'domates', 'dondurma-kulahi': 'dondurma>kulah', 'dondurulmus-sebze': 'dondurulmus>sebze',
    'dondurma': 'dondurma', 'doner': 'doner', 'hamburger': 'hamburger|kofte', 'ekmek': 'ekmek', 'lor': 'lor|~peynir', 'lokum': 'lokum',
    'maca': 'maca', 'makarna-sosu': 'makarna>sos', 'makarna': 'makarna', 'manti': 'manti', 'margarin': 'margarin',
    'yogurt-mayasi': 'yogurt kefir>maya', 'maya': 'maya', 'mayonez': 'mayonez', 'meyve-suyu': 'meyve>suyu!', 'aromali-sut': 'aromali meyveli>sut',
    'bitkisel-icecek': 'gazli bitkisel>icecek|sut', 'maden-suyu': 'maden>suyu!', 'toz-icecek': 'toz>icecek', 'misir-gevregi': 'misir>gevrek',
    'misir-nisastasi': 'misir>nisasta', 'misir-unu': 'misir>un', 'hindistan-cevizi': 'hindistan>cevizi!', 'irmik': 'irmik|~misir',
    'kabartma-tozu': 'kabartma>toz!', 'kadayif': 'kadayif', 'kahve': 'kahve|coffee', 'kinoa': 'kinoa', 'kakao': 'kakao', 'karabugday': 'karabugday|grecka',
    'karbonat': 'karbonat', 'kaymak': 'kaymak', 'keciboynuzu': 'keciboynuzu', 'kefir': 'kefir', 'kestane-sekeri': 'kestane>seker!',
    'kestane-unu': 'kestane>un', 'kesme-seker': 'kesme>seker', 'ketcap': 'ketcap', 'kokorec': 'kokorec', 'konserve': 'konserve',
    'krem-santi': 'krem>santi', 'krema': 'krema', 'kuruyemis': 'kuruyemis|cerez', 'labne': 'labne|~peynir', 'limon-sosu': 'limon>sos', 'limonata': 'limonata',
    'eriste': 'eriste', 'galeta-unu': 'galeta>un!', 'baklagil-unu': 'nohut mercimek fasulye>un', 'un': 'un|~karisim', 'hardal': 'hardal',
    'corba': 'corba', 'helva': 'helva', 'hindi': 'hindi', 'nar-eksisi': 'nar>eksi!', 'sos': 'sos', 'pasta': 'pasta|~yas', 'pastirma': 'pastirma',
    'patates-unu': 'patates>un', 'patlamis-misir': 'patlamis>misir', 'pamuk-seker': 'pamuk>seker!', 'peynir': 'peynir', 'pismaniye': 'pismaniye',
    'pirinc-unu': 'pirinc>un', 'puding': 'puding', 'pudra-sekeri': 'pudra>seker!', 'recel': 'recel', 'sakiz': 'sakiz', 'salam': 'salam',
    'salca': 'salca', 'salep': 'salep', 'sirke': 'sirke', 'sosis': 'sosis', 'spirulina': 'spirulina', 'sucuk': 'sucuk', 'sutlu-tatli': 'sutlu>tatli',
    'sut': 'sut', 'salgam': 'salgam|~suyu', 'sehriye': 'sehriye', 'sekerleme': 'sekerleme|seker', 'tatli': 'tatli', 'tarhana': 'tarhana',
    'tavuk-harci': 'tavuk kofte>harc!', 'tavuk-suyu': 'tavuk>suyu!', 'tavuk': 'tavuk|pilic', 'teff': 'teff', 'tereyagi': 'tereyagi', 'toz-seker': 'toz>seker', 'tursu': 'tursu',
    'vanilya': 'vanilya', 'yogurt': 'yogurt', 'yulaf': 'yulaf', 'zeytin': 'zeytin',
    'makyaj': 'makyaj', 'dis-macunu': 'dis>macun!', 'deodorant': 'deodorant',
}
AYRI = {'atistirmalik': 'atistirmalik', 'jambon': 'jambon kavurma fume', 'alkollu': 'bira raki votka cin icki', 'gullac': 'gullac yufka',
        'lavas': 'lavas tortilla', 'pekmez-tahin': 'pekmez tahin', 'pestil': 'pestil kome', 'sampuan': 'sampuan sabun', 'krem-gunes': 'krem losyon'}
# Başlığı türleri saymayan karışık kategori: İstanbul'un ATIŞTIRMALIK başlığı altındaki "Schar (Tüm ürünleri)" bunların hepsidir
SAYAR = {'atistirmalik': 'krokan cips biskuvi kek borek kraker gofret kurabiye bar gevrek grissini cubuk'}
# sıradan ürünü buğdaydan (birada arpadan) yapılan kategoriler: burada yalnız adı yazan ya da "glutensiz" çeşidi onaylı olabilir
BUGDAYLI = {'un', 'ekmek', 'makarna', 'sehriye', 'eriste', 'irmik', 'bulgur', 'pasta', 'gullac', 'manti', 'galeta-unu', 'kadayif',
            'lavas', 'dondurma-kulahi', 'tarhana', 'atistirmalik', 'tatli', 'misir-gevregi', 'yulaf'}

# buğdaylı türlerin sözcükleri (kategorisi karışık olan "atıştırmalık" satırlarında tür buradan anlaşılır)
UNLU = re.compile(r'(?:biskuvi|kurabiye|kraker|gofret|borek|boreg|simit|galeta|grissini|pogaca|corek|coreg|muffin|brownie|donut|kornet|baklava|pizza|kruvasan|'
                  r'cookie|bagel|noodle|kuskus|makarna|eriste|sehriye|ekme[kg])|(?:kek|un|tart|pide)(?:i|u|ler\w*|lar\w*)?$')
# aramada yalnız bunlar yazıldıysa ("bağdat un") onay, adında başka söz olan ürüne ("Bağdat Mısır Unu") değil o ürüne bağlıdır
UNLU_TUR = ('un ekmek makarna biskuvi kurabiye kraker gofret kek borek simit galeta grissini pogaca corek tart muffin baklava pizza pide lavas tortilla '
           'noodle kuskus eriste sehriye irmik bulgur tarhana pasta manti kadayif yufka kulah kornet gevrek').split()
# türü de olsa hammadde sayılan sözcükler: "elisa gold karabuğday" araması "Karabuğday Unu"nu bulur. Ötekilerde tür başka ürünün
# adında geçiyorsa aranan ürün o değildir: "yayla peynir" ≠ "Yayla Peynir … Mayaları", "naturpy süt" ≠ "Süt Reçeli"
HAMMADDE = 'karabugday grecka kinoa teff chia spirulina yulaf irmik bulgur keciboynuzu domates misir un'.split()
# ürünü değil yalnız türünü söyleyen sözcükler: "eti bisküvi" markanın bütün bisküvilerini sorar, "eti pronot" bir ürünü
TUR_SOZ = sorted({w for v in TUR.values() for w in re.split(r'[ >|!~]', v) if len(w) > 1} | set('''
biskuvi kek kurabiye kraker gofret borek simit galeta grissini pogaca corek tart muffin brownie donut kornet kulah lavas tortilla yufka
gullac baklava pizza pide gevrek granola musli noodle kuskus bar cubuk patlak krokan atistirmalik jambon kavurma fume et raki votka cin
bira viski icki likor pekmez tahin pestil kome ezme icecek su suyu tozu yag losyon krem sampuan sabun jel macun'''.split()))

# Kategori adlarındaki kelimeler (ürün tarifinden çıkarılır)
CAT_WORDS = {
    'ayran': 'ayran ayrani', 'bal': 'bal bali', 'baharat': 'baharat baharatlar baharati',
    'sicak-cikolata': 'sicak', 'damla-cikolata': 'damla', 'cikolata-sosu': 'sos sosu', 'balik': 'balik ton', 'boza': 'boza bozasi',
    'cikolata': 'cikolata cikolatalar cikolatasi', 'cips': 'cips cipsi chips',
    'dondurma': 'dondurma dondurmasi dondurmalari', 'ekmek': 'ekmek ekmegi ekmekleri ekmekler',
    'lor': 'lor loru', 'lokum': 'lokum lokumu lokumlari', 'makarna': 'makarna makarnasi makarnalari',
    'margarin': 'margarin', 'maya': 'maya mayasi', 'mayonez': 'mayonez', 'kefir': 'kefir',
    'kaymak': 'kaymak kaymagi', 'krema': 'krema', 'labne': 'labne', 'peynir': 'peynir peyniri peynirleri',
    'sut': 'sut sutu sutleri', 'yogurt': 'yogurt yogurdu yogurtlari', 'tereyagi': 'tereyagi tereyag',
    'salca': 'salca salcasi', 'ketcap': 'ketcap', 'hardal': 'hardal', 'sirke': 'sirke sirkesi',
    'sucuk': 'sucuk sucugu', 'sosis': 'sosis', 'salam': 'salam salami', 'helva': 'helva helvasi helvalari',
    'recel': 'recel receli recelleri marmelat', 'tarhana': 'tarhana', 'sehriye': 'sehriye sehriyesi',
    'eriste': 'eriste', 'un': 'un unu unlari', 'kakao': 'kakao', 'kahve': 'kahve kahvesi kahveleri',
    'sakiz': 'sakiz sakizi', 'sekerleme': 'sekerleme seker sekerleri', 'puding': 'puding pudingi',
    'tursu': 'tursu tursulari', 'konserve': 'konserve konservesi konserveleri', 'boza2': '',
    'sarap': 'sarap sarabi saraplari', 'alkollu': 'bira', 'irmik': 'irmik irmigi',
    'bulgur': 'bulgur bulguru', 'misir-unu': 'misir unu', 'pirinc-unu': 'pirinc unu',
    'misir-nisastasi': 'misir nisastasi', 'kabartma-tozu': 'kabartma tozu', 'vanilya': 'vanilya',
    'krem-santi': 'krem santi', 'kestane-unu': 'kestane unu', 'patates-unu': 'patates unu',
    'galeta-unu': 'galeta unu', 'tavuk': 'tavuk', 'doner': 'doner', 'pastirma': 'pastirma',
    'salep': 'salep', 'meyve-suyu': 'meyve suyu sulari', 'limonata': 'limonata',
    'salgam': 'salgam suyu', 'nar-eksisi': 'nar eksisi', 'pekmez-tahin': 'pekmez tahin',
    'gullac': 'gullac', 'kadayif': 'kadayif', 'manti': 'manti', 'corba': 'corba corbalari',
    'kuruyemis': 'kuruyemis', 'misir-gevregi': 'misir gevregi', 'tavuk-harci': 'harc harci', 'dis-macunu': 'dis macunu macunlari',
    'deodorant': 'deodorant', 'sampuan': 'sampuan sampuanlari', 'atistirmalik': 'atistirmalik atistirmaliklar',
    'karabugday': 'karabugday unu', 'keciboynuzu': 'keciboynuzu unu', 'hindistan-cevizi': 'hindistan cevizi',
    'jambon': 'jambon', 'pasta': 'pasta', 'bebek': 'bebek mama mamasi mamalari', 'toz-icecek': 'toz icecek icecegi', 'sutlu-tatli': 'sutlu tatli tatlilari', 'pestil': 'pestil pestili kome',
    'zeytin': 'zeytin zeytini zeytinleri',
}

GENERIC_WORDS = set('''
ve ile veya ya da de tum butun her hepsi hepsini tumu urun urunu urunleri urunler urunlerinin urunlerin
cesit cesitleri cesitler cesidi cesitlerimiz tur turleri turlu aroma aromalar aromalari aromali
glutensiz gluten free glutenfree organik dogal marka markali markalari markasi serbest serbesttir
firma firmasi firmanin www com tr net http https adet gr g kg ml lt l pcs paket kutu
tatlilar atistirmaliklar
'''.split())

CAUTION_RX = re.compile(
    r'\b(haric(?!en\b)\w*|disinda\w*|dikkat|okuyun|okuyunuz|okunmali|okunmalidir|okuyarak|okunarak|'
    r'etiket\w*|ibare\w*|yazan|yazanlar|yazili|yazmali\w*|yazmasi|yaziyorsa|sadece|icerebilir|glutenli\w*|sorgula\w*|kosul\w*|'
    r'sartiyla|uyari\w*|logosu|amblem\w*)\b')
WARN_RX = re.compile(
    r'\b(gluten icer(?:ir|iyor|mektedir|ebilir)|glutenli|almayiniz|almamaliyiz|kullanmayiniz|'
    r'tuketmeyiniz|tuketilmemeli\w*|kullanilmamali\w*|yememeliyiz|tuketmemelerini|yasak|yasaktir)\b')
