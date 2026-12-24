#!/usr/bin/env python3
"""Satırın içindeki şartlar (scripts/derle/sart.py): hariç tutulan ürünler, gluten uyarısı, "etiketi okuyun" kuralı,
"tüm markalar serbest" notu. Hata olursa uygulama hariç tutulan ürünü onaylı gösterir; bu yüzden her kalıp burada denenir."""
import json, os, re, sys
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, 'scripts')); sys.path.insert(0, os.path.join(KOK, 'tests'))
from ortak import check, bitir
from derle.metin import norm
from derle.zenginlestir import classify
from derle.esles import benzer_markalar
from derle.sart import (ELLE, UYARI_MARKASI, baslik_haric, baslik_kosulu, cesit_disi, etiket_kurali, etiketi_yok_say, genel_sart, haric, haric_adlar,
                        serbest, uyari_satiri, yalniz_glutensiz)

# ---- hariç tutulan ürünler
for t, bek in [
    ('Sütaş. (krem peynir hariç)', ['krem peynir']),
    ('Eker Sütlü Tatlıları-( Hoşmerim ve Profiterol dışında )', ['Hoşmerim', 'Profiterol']),
    ('Bağdat Baharat.(Karışımlar, Köfte Baharı ve Köri dışındaki baharatlar.)', ['Karışımlar', 'Köfte Baharı', 'Köri']),
    ('Dr. Oetker Maya. (Paket arkasında Gluten İçermez yazılı olan.) DİKKAT Dr. Oetker Hızlı Maya Gluten İçerebilir', ['Dr. Oetker Hızlı Maya']),
    ('Kafkas Kestane Şekeri (Dikkat Kafkas Kestane ŞEKERLEMESİ Gluten içerir. Kafkas Kestane ŞEKERİ Gluten içermez.)', ['Kafkas Kestane ŞEKERLEMESİ']),
    ('Menüdeki içeceklerden Java Chip Frappucino dışındaki tüm çeşitleri', ['Java Chip Frappucino']),
    ('SANTA FARMA: Firmanın PARAFON dışındaki ilaçları Glutensizdir. PARAFON Gluten içermektedir.', ['PARAFON']),
    ('GÖZDE HELVALARI Yaz helvası hariç', ['Yaz helvası']),
    ('EVLİYA ŞEKERLERİ (Pirinç patlaklı donaci ve Kokolin) hariç bütün Evliya şekerleri serbest', ['Pirinç patlaklı donaci', 'Kokolin']),
    ('Harras (Vahdet et üretimi) Sadece Pastırma ve köfte çeşitlerimizde gluten bulunmaktadır. Sucuk çeşitlerimiz Gluten içermemektedir.', ['Pastırma', 'köfte']),
    ('Mevlana şekerleri glutensiz.Hurma şekerleri(gluten içerir)', ['Hurma şekerleri']),
    ('Sade, Bademli serbest (Serbest olmayanlar) Çikolatalılar, Kakaolular ve Karamelliler.', ['Çikolatalılar', 'Kakaolular', 'Karamelliler']),
    ('VIP Soğuk kahve chocolate mocha serbest. Latte serbest değil.', ['Latte']),
    ('Altınkılıç Kefir(Sadece kayısı keten tohumlu kefirli yoğurtta gluten var.)', ['kayısı keten tohumlu kefirli yoğurt']),
    ('Bağdat Baharat(Karışım Olmayanlar)', ['Karışım']),
    ('DONDURMACI AMCA DONDURMALARI hepsi serbest Donsa yasak', ['Donsa']),
    # aynı şartın başka yazımları: dernek cümleyi değiştirirse ürün onaylı görünmesin
    ('Sütaş Yoğurt- meyveliler hariçtir.', ['meyveliler']), ('Sütaş (krem peynir, meyveli yoğurt haricinde)', ['krem peynir', 'meyveli yoğurt']),
    ('Sütaş (krem peynir harici)', ['krem peynir']), ('Sütaş Yoğurt (meyveli olanlar glutenlidir)', ['meyveli']),
    ('Tadelle (gofretliler gluten içermektedir)', ['gofretliler']), ('Tadelle (gofretlilerde gluten bulunur)', ['gofretlilerde']),
    ('Tadelle (gofretlilerde buğday unu vardır)', ['gofretlilerde']), ('Tadelle (gofretliler uygun değildir)', ['gofretliler']),
    ('Sütaş Yoğurt (meyveliler tüketilmez)', ['meyveliler']), ('Sütaş Yoğurt, meyveli yoğurtları almayınız', ['meyveli yoğurtları']),
    ('Mado sade kesme dondurma tabakta servis edilmesi şartıyla külah ve kornet kullanılmaksızın çeşitlerimizi tüketebilirsiniz', ['külah', 'kornet']),
    # hariç tutulan ürün YOK
    ('Bepanthen haricen kullanılır', []),
    ('Ülker Çikolata gluten içermez', []), ('Firmanın tüm ilaçları Glutensizdir.', []), ('Koska Tahin Helvası', []),
    ('Haribo “gluten içerir” yazıyorsa almayın', []), ('Diğer ürünlerimizde gluten bulunmamaktadır', []),
]:
    check('hariç: ' + t[:70], haric_adlar(t) == bek, haric_adlar(t))
check('başlık: sirkede balsamik ve malt hariç', baslik_haric('SİRKE : (balsamik ve malt olmaması koşuluyla)') == ['balsamik', 'malt'] and baslik_haric('SİRKE') == [])
check('başlıktaki şart: "işlenmemiş olması koşuluyla"', baslik_kosulu('TAVUK : (işlenmemiş olması koşuluyla)') and not baslik_kosulu('PEYNİR'))

# ---- satırın kendisi uyarı
for t, bek in [('Mayaköy Karabuğday Ekmeği gluten içerir', True), ('Mayaköy Karabuğday Ekmeği (GLUTEN İÇERİR)', True), ('Mayaköy Ekmeği – tüketmeyiniz', True),
               ('Tadelle gofret buğday içerir', True), ('Bizim Mutfak hazır çorba gluten ihtiva eder', True), ('Sütaş krem peynir glutenlidir', True),
               ('Sütaş. (krem peynir hariç)', False), ('Mayaköy Ekmeği gluten içermez', False),
               ('Dr. Oetker Maya. DİKKAT Dr. Oetker Hızlı Maya Gluten İçerebilir', False)]:
    check('uyarı satırı: ' + t[:60], uyari_satiri(t) == bek)

# ---- onay değil, "etiketi okuyun" kuralı
for t, bek in [('Kent firmasının (Mondalez) uyguladığı kural olarak şekerleme ürünlerini ambalaj okumadan almayınız.', True), ('Nestle (üzerini okuyarak)', True),
               ('SOLGAR : ŞİŞE ÜZERİNDEKİ ETİKETLERDE ÜRÜNÜN GLUTEN İÇERİP İÇERMEDİĞİ YAZILIDIR.LÜTFEN ETİKET OKUMADAN ALMAYINIZ', True),
               ('Elit (etiketine dikkat edin)', True), ('Pernigotti-Lütfen üzerini okuyunuz', True), ('Vefa Bozacısı (Glutensiz etiketi olan)', False), ('Solgar', False),
               ('Falım (etiketini kontrol edin)', True), ('Falım (etiketlerine bakınız)', True), ('Falım (ambalajı okuyun)', True)]:
    check('etiketi oku: ' + t[:60], etiket_kurali(t) == bek)
check('"gluten içerebilir yazsa da serbest" diyen satır işaretlenir', etiketi_yok_say('BİMDE satılan baharatları gluten içerebilir yazsada serbest') and
      not etiketi_yok_say('Haribo ( üzerini okuyun ) jelly Chocs lerde iz miktarda gluten içerebilir yazar'))

# ---- onay yalnız "glutensiz" çeşidine mi? (sıradan ürünü buğdaylı olan markada kart yeşil olmaz)
for t, m, bek in [('Söke Glutensiz Un', '', True), ('Mısır Unu Glutensiz', '', True), ('Efes Glutensiz Bira', '', True), ('Barilla (Gluten Free)', '', True),
                  ('Glutensiz Ada Ekmekleri', 'glutensiz ada', False), ('Firmanın tüm ürünleri glutensiz.', '', False),
                  ('Kikkoman (sadece bu iki sosu glutensiz.) diğerlerini tüketmeyiniz', '', False), ('www.glutensizada.com', '', False), ('Pınar Süt', '', False)]:
    check('glutensiz çeşidi: ' + t[:60], yalniz_glutensiz(t, m) == bek)
check('"glutensiz çeşidi" sözü çıkınca başka şart kalıyor mu', cesit_disi('Barilla (üzerinde glutensiz yazanlar)') == 'barilla' and
      'haric' in cesit_disi('Barilla Glutensiz (penne hariç)'), cesit_disi('Barilla (üzerinde glutensiz yazanlar)'))

# ---- kategorideki bütün markalar için yazılmış şart (o listenin oradaki onayları şartlı olur)
for t, bek in [('DİKKAT BAZI MEYVE SULARININ Gluten İçerdiği ambalaj üzerinde belirtilmektedir. Meyve suyu alırken lütfen AMBALAJ ÜZERİNİ OKUYUNUZ.', True),
               ('Konservelerin üzeri dikkatli okunmalıdır. Gluten içerikliler kullanılmamalıdır.', True),
               ('gibi tüm markalara ait karabuğday dikkatli bir şekilde ayıklanıp yıkandıktan sonra kullanılabilir.', True),
               ('Üzeri okunmak suretiyle tüm peynirler serbest', False), ('Bütün markalar serbesttir', False), ('Toz Şekeri rondodan geçirerek evde hazırlayabilirsiniz', False)]:
    check('genel şart: ' + t[:60], genel_sart(norm(t)) == bek)

# ---- son ağ: kuralın çözemediği, hiç görülmemiş bir cümle de "şartlı" sayılır (sarı), yeşil olmaz
for t, bek in [('Sütaş Yoğurt (meyvelilerde istisna)', 1), ('Sütaş Yoğurt, meyveliler sakıncalı', 1), ('Sütaş Yoğurt (yalnız sade)', 1), ('Sütaş Yoğurt (meyvelilere arpa ekleniyor)', 1),
               ('Sütaş Yoğurt (meyveliler listeden çıkarıldı)', 1), ('Sütaş Yoğurt', 0), ('Arpacı Süt Ürünleri Tam Yağlı Beyaz Peynir', 0), ('Karabuğday unu', 0)]:
    ln = {'text': t, 'h': 'YOĞURT', 'kind': 'ok', 'domain': 'gida', 'src': 'ist'}; classify(ln)
    check('görülmemiş cümle şartlı sayılır: ' + t[:60], ln['caution'] == bool(bek))

# ---- "tüm markalar serbest" notu: 1 şartsız, 2 şartlı, 0 değil
for t, bek in [('Bütün markalar serbesttir.', 1), ('Tüm markalar kullanılabilir', 1), ('Üzeri okunmak suretiyle tüm peynirler serbest', 2),
               ('Çikolata ürünlerinde bazı çeşitlerde bazı UNLU mamuller kullanılabilir.', 0), ('Dondurulmuş sossuz ve sade sebze ürünlerinin hepsi serbesttir', 2)]:
    check('serbest notu: ' + t[:60], serbest(norm(t)) == bek, serbest(norm(t)))

# ---- gerçek liste
d = json.load(open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8')); L = d['lines']
norms = [norm(l['t']) for l in L]
for rx, ad in ELLE + UYARI_MARKASI:   # metin değiştiyse desen boşa düşer: haftalık güncellemeyi durdurmaz ama burada görünür
    if not any(rx.search(n) for n in norms):
        print('  ! elle okunan cümle listede yok ya da değişmiş, yeniden okuyun:', rx.pattern[:80])
check('hariç tutulan ürünler veriye işlenmiş', all(l.get('n') for l in L if l['k'] in ('ok', 'read') and haric(l['t'])))
KATEGORI = {c['id']: c['d'] for c in d['cats']}
acik = [l['t'][:90] for l in L if l['s'] != 'chd' and l['k'] == 'ok' and KATEGORI[l['c']] != 'ilac' and uyari_satiri(l['t'])]
check('gluten uyarısı olan satır onay sayılmamış', not acik, acik[:3])
kural = [l['t'][:90] for l in L if l['s'] != 'chd' and l['k'] == 'ok' and KATEGORI[l['c']] != 'ilac' and etiket_kurali(l['t'])]
check('"etiketi okuyun" kuralı onay sayılmamış', not kural, kural[:3])
# derleyicinin desenlerinden bağımsız, kaba bir süzgeç: içinde şart kokan bir söz geçen onay satırı mutlaka işaretli olmalı
# (n hariç tutulan ürün, w şart, z yalnız glutensiz çeşidi). Dernek yeni bir yazım kullanırsa burada görünür.
KOKU = re.compile(r'hari[çc](?!en)|d[ıi][şs][ıi]nda|gluten[ -]?li\b|gluten\s+(?:i[çc]er(?!mez|me[ym])|vard?\b|bulunur|bulunmakta)|(?:serbest|uygun) de[ğg]il|yasak|t[üu]ketme|'
                  r'almay[ıi]n|kullanmay|oku(?:madan|yun|yarak)|sadece(?! eczanelerde)|yaln[ıi]z(?! eczanelerde)', re.I)
kacan = [l['t'][:90] for l in L if l['s'] != 'chd' and l['k'] == 'ok' and KOKU.search(l['t'].replace('İ', 'i').replace('I', 'ı')) and not (l.get('n') or l.get('w') or l.get('z'))]
check('şart sözü geçen her onay satırı işaretli (derleyiciden bağımsız süzgeç)', not kacan, kacan[:5])
genel = [(l['s'], l['c'], l['t'][:60]) for l in L if l['s'] != 'chd' and l['k'] in ('note', 'warn') and KATEGORI[l['c']] != 'ilac' and
         re.search(r'(ambalaj|üzer|etiket).{0,60}(oku|dikkat)', l['t'].replace('I', 'ı').replace('İ', 'i').lower()) and 'serbest' not in l['t'].lower() and not l.get('nb')]
acik = [(s, c) for s, c, _ in genel if c != 'etiket-oku' and any(l['s'] == s and l['c'] == c and l['k'] == 'ok' and not (l.get('w') or l.get('z')) for l in L)]
check('kategori notunda "ambalajı okuyun" yazıyorsa oradaki onaylar şartlı', not acik, acik)
AYRI = {('tunas', 'tuntas')}   # yazımı benzeyen ama ayrı oldukları bilinen markalar
for c in benzer_markalar([{'brand': l.get('b'), 'src': l['s'], 'kind': l['k'], 'cat': l['c']} for l in L]):
    if c not in AYRI:
        print('  ! yazımı benzeyen iki marka, aynı firmaysa markalar.py\'ye takma ad ekleyin:', c)
bitir()
