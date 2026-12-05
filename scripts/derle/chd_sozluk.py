# -*- coding: utf-8 -*-
"""Çölyak Hastaları Derneği listesine özel sözlük: marka yazımları, marka olamayacak kelimeler, düzeltmeler.

İstanbul/Ankara ayrıştırmasını etkilememesi için ortak marka listesinden (markalar.py) ayrı tutulur.
Yazımlar norm() + boşluksuz biçimde karşılaştırılır; aynı satırda en uzun eşleşme kazanır.
"""

# (görünen ad, [yazım varyantları]) — sayfada ya tutarsız yazılmış ya da ilk kelimesi tek başına marka olmayan adlar
CHD_BRANDS = [
    ('Koza Gıda', ['koza gida', 'koza']),
    ('M&M’s', ['m&ms', 'm & ms']),
    ('Mars', ['mars gida turkiye', 'mars gida', 'mars']),
    ('Skittles', ['skittles', 'skt frt', 'skt']),
    ('Twix', ['twix']),
    ('Chex', ['cinnamon chex', 'chex']),
    ('Metro Chef', ['metro chef']),
    ('Mister Potato', ['mister potato']),
    ('Perfect Puffs', ['perfect puffs']),
    ('Sweet Tastic', ['sweet tastic']),
    ('Elmataş', ['citir elma elmatas', 'elmatas']),
    ('Callebaut', ['callebaut', 'calleabut']),
    ('Hacı Şerif', ['haci serif']),
    ('Hacı Bekir', ['sekerci haci bekir', 'haci bekir']),
    ('Pamuk Dede', ['pamuk dede']),
    ('H Gıda', ['h gida']),
    ('Farmer’s Snack', ['farmers snack']),
    ('Candymaker’s', ['candymakers']),
    ('Kurme Bar', ['kurme bar', 'kurme']),
    ('Safranbolu Çikolata Müzesi', ['saframbolu cikolata muzesi', 'safranbolu cikolata muzesi']),
    ('Arife', ['damla cikolata arife', 'arife']),
    ('Seğmen', ['segmen kardesler', 'segmen']),
    ('Ece (Afyon)', ['afyon ece']),
    ('Seçkin (Afyon)', ['afyon seckin']),
    ('Afyon Lokum Atölyesi', ['afyon lokum atolyesi']),
    ('Malatya Pazarı', ['malatya pazari']),
    ('Çerezya', ['malatya pazari uretimi cerezya', 'cerezya']),
    ('Ali Kasap', ['ege fetmente', 'ege fermente']),
    ('Et ve Balık Kurumu', ['et balik magazalari', 'et balik kurumu']),
    ('Osmanoğlu', ['osmanoglu']),
    ('Ayaş Şakir Efendi', ['sakir efendi ayas', 'sakir efendi']),
    ('Ayaş Tunç', ['ayas tunc']),
    ('Kurukahveci Mehmet Efendi', ['mehmet efendi']),
    ('Abdullah Efendi', ['abdullah efendi']),
    ('Hamit Efendi Kahvecisi', ['kim kim hamit efendi', 'hamit efendi']),
    ('Tarihi Adıyaman Kahvecisi', ['tarihi adiyaman kahvecisi']),
    ('Nuri Toplar', ['nuri toplar']),
    ('Cafe Salvador', ['cafe salvador']),
    ('Fiero', ['fireo']),
    ('Milkino', ['danone tikvesli uretimi olan a101', 'milkino', 'milkno']),
    ('Doğanay', ['glutensiz yaziyorsa analiz yaptirmadan', 'doganay', 'dogan ay']),
    ('Kıyakdo', ['kahramanmaras kiyakdo', 'kiyakdo']),
    ('Sunar', ['sunar misir', 'sunar']),
    ('Akra', ['akra']),
    ('Uğur Bey', ['ugur bey']),
    ('Ünver Kardeşler', ['unver kardesler']),
    ('Natu Life', ['natu life']),
    ('Öztaylan', ['oztaylan yayla', 'oztaylan']),
    ('Doğadan', ['dogadan bizim', 'dogadan']),
    ('Dr. Gusto', ['dr gusto']),
    ('Dr. Paste', ['dr paste']),
    ('Özmer', ['ozmer fo', 'ozmer']),
    ('Şeker Dünyası', ['seker dunyasinin', 'seker dunyasi']),
    ('Kingtom', ['kingtom', 'king tom']),
    ('Assan Foods', ['assanfoods', 'assan foods', 'assan gida']),
    ('Kar Nişasta', ['kar nisasta']),
    ('Evde', ['evde markasi', 'evde']),
    ('Şekerşugar', ['sekersugar', 'seker sugar']),
    ('Zuibo', ['zuibo']),
    ('Pat', ['pat patates']),
    ('SMA', ['sma optipro', 'sma']),
    ('Nut Master', ['nut master']),
    ('Bol Nut', ['bol nut']),
    ('El Et', ['el et']),
    ('McDonald’s', ['mcdonalds', 'mc donalds']),
    ('Quick Milk', ['quick milk']),
    ('Vegilat', ['vegilat']),
    ('Çikonella', ['saray cikonella', 'cikonella']),
    ('Hakkı Efendi', ['hakki efendi']),
    ('İmren (Safranbolu)', ['saframbolu imren', 'safranbolu imren']),
    ('Kilikya', ['killikaya']),
    ('Anadolu Tarım', ['anadolu tarim']),
]

# Marka olamayacak ilk kelimeler (markalar.STOP_FIRST'e ek): ürün, tat, renk, biçim, mağaza, genel kelimeler
CHD_GENERIC = set('''
susam antep yer fistik fistigi fistikli cevizli findikli bademli sutlu kakaolu cilekli muzlu visneli limonlu
portakalli aromali naneli balli kayisili incirli meyveli karamelli hindistancevizli bitter sutlu
erkek kiz kendin ahsap cifte farkli gullu yapboz minik special spesiyal ozel cesit karisik
kalp yuvarlak burgu horoz metre sokakta yuzde kacak carsida cig geleneksel tarihi normal tescilli
dana kuzu pilic kiyma isil pismis yaprak baton dilim dilimli blok kare teneke
kurumsal bilindik taninmis taninan pastanede marketlerde marketlerdeki magazalarindaki magazalarda
bimde bim a101 a101lerde a101de sok sokta migrosta hakmar hakmarda carrefour macro macroda
probiotik probiyotik kombiotik prebiotik kimiz pet
siyah kirmizi mavi gumus renkli granul kirik kaskas vermicelli yenilebilir likit bazli cam simleri
listede listeye hepsinin tumunu bircok cogu cesitli cesitlerinin cesitlerimiz cesitlerin urunumuz
urunlerimizin urunlerimizde urunleri urunlerinin sekerli sekersiz diyabetik fruktoz turk turkish delight
acili acisiz yumurta aki tozu ince koftelik pilavlik matcha kombu menengic tatlar tatlari lezzetler
cilek muz limon portakal elma armut ananas mango kivi visne kayisi cevizi
buble bubble topping dekoratif dekor sivi pasta krokanlari
alev tuy elegance kelebek kartopu turuncu kafes yelpaze bukle domino truf
chili chocolate choco cheese sweet caramel cotton candy popping fruit fruits mixed mix honey honep nut nuts
bar bars coconut crispy crunchy original classic mini maxi super extra cookies cookie chips tortilla brown
rice protein energy meringue sprinkles hot spicy pure fresh ice tea cola strawberry banana apple orange
lemon berry jelly gum drops toffee cream milk tutti frutti uncoated flavoured sachet salsa medium taco
shells nachos plantain sea salt baby veggie veggies smoke smoked chef premium egg surpriz spesial
bunyesinde semsiye dondurulmus donmus pamuk yerfistigi kola akide elmali
alic ahu ahududu bogurtlen dag seftali karadut gul ayva kiraz yabanmersini mersini kizilcik frambuaz
bergamot menekse anason anasonlu susamli tarcin cicek nane sarimsak soya salgam psyllium sodalar meyvesularinin naturel
uretimi uretim uretici ureticisi imalati uht garnitur garnitor nuga instant
'''.split())

# Başlık satırının sonundaki marka dışı kelimeler: "TOYBOX GLUTENSİZ ÜRÜNLER", "AFİA NIN SERBEST OLAN ÜRÜNLERİ"
HEAD_TAIL = set('''
urunleri urunler urunlerimiz urunlerimizi urunu glutensiz gluten icermeyen iceren icermez glutenli ve serbest
olan onayli onay listesi liste gida gidasi gidanin san tic ltd sti as pastacilik sanayi ticaret markasi markali
nin in un nun nn n ait ilgili cesitleri tum butun urun bebek
'''.split())

# Kesin gürültü: mektup selamları, imzalar, resim açıklamaları, bağlantı satırları
CHD_NOISE = [
    r'^mars gida turkiye tuketici', r'^turk gida kodeksi', r'^bu yonetmelik isiginda',
    r'^gluten iceren ve icermeyen urunler listesi', r'genel mudurlugu$', r'^urun listeleri vahdet yanik',
    r'^firmamizin alerjen yonetimi', r'^iyi calismalar', r'^ozge kocabas', r'\bfotograf \d', r'\bicin tikla\b',
    r'^gluten icermeyen urunlerimiz$',
]
