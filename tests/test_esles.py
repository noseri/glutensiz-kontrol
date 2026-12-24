#!/usr/bin/env python3
"""İki listedeki aynı ürünün eşleştirilmesi (scripts/derle/esles.py). Yanlış eş, onaylı olmayan ürünü yeşil gösterir; kaçan eş, iki derneğin
de onayladığı ürünü "tek listede" gösterir. Kurallar küçük örneklerle, bütünü elle okunup etiketlenmiş 800 satırla denenir."""
import contextlib, gzip, io, json, os, sys, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, 'scripts')); sys.path.insert(0, os.path.join(KOK, 'tests'))
from ortak import check, bitir
from derle import esles
from derle.ayristir import parse_ank, parse_ist_gida, parse_ist_simple
from derle.cikti import satirlari_isle
from derle.metin import norm
from derle.ortak import make_line

VERI = os.path.join(KOK, 'tests', 'veri')
BOS = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); BOS.write('{"esler": []}'); BOS.close()
CANLI_ESLER, esles.ESLER = esles.ESLER, BOS.name   # küçük örnekler yalnız kurallarla

BASLIK = {'tereyagi': 'TEREYAĞI', 'peynir': 'PEYNİR', 'sut': 'SÜTLER', 'labne': 'LABNE', 'lor': 'LOR', 'un': 'GLUTENSİZ UNLAR', 'baklagil-unu': 'FASULYE – MERCİMEK-NOHUT UNU', 'badem-unu': 'BADEM UNU',
          'kinoa': 'KİNOA', 'sucuk': 'SUCUK', 'alkollu': 'ALKOLLÜ İÇECEKLER', 'tursu': 'TURŞU', 'ekmek': 'EKMEKLER', 'atistirmalik': 'ATIŞTIRMALIK', 'ekmek-ustu': 'EKMEK ÜSTÜ ÇİKOLATA VE EZME',
          'margarin': 'MARGARİN', 'etiket-oku': 'ÜZERİ OKUNARAK ALINMASI GEREKEN ÜRÜNLER', 'cips': 'CİPS', 'recel': 'REÇEL',
          'limonata': 'LİMONATA', 'sicak-cikolata': 'SICAK ÇİKOLATA', 'pirinc-unu': 'PİRİNÇ UNU', 'misir-unu': 'MISIR UNU', 'kefir': 'KEFİR', 'yogurt': 'YOĞURT', 'kahve': 'KAHVE', 'sutlu-tatli': 'SÜTLÜ TATLILAR', 'tavuk': 'TAVUK'}


def kur(*satirlar):
    """('ist', 'tereyagi', 'Eker Tereyağı') … → {(liste, metin): satır}"""
    r = satirlari_isle([make_line(s, 'gida', c, t, BASLIK[c], kind=(k or [None])[0], order=i) for i, (s, c, t, *k) in enumerate(satirlar)])
    return {(ln['src'], ln['text']) + ((ln['brand'],) if sum(x['text'] == ln['text'] and x['src'] == ln['src'] for x in r) > 1 else ()): ln for ln in r}


def st(r, *anahtar): return r[anahtar]['st']


# ---- aynı ürün, farklı söyleyiş
r = kur(('ist', 'tereyagi', 'Eker Tereyağı'), ('ank', 'tereyagi', 'Eker'))
check('başlığın altında yalnız marka: "Eker" / TEREYAĞI = "Eker Tereyağı"', st(r, 'ist', 'Eker Tereyağı') == st(r, 'ank', 'Eker') == 'both')
r = kur(('ist', 'un', 'Kenton Ön Pişirilmiş Fasulye Unu'), ('ist', 'un', 'Kenton Ön Pişirilmiş Mercimek Unu'), ('ist', 'un', 'Kenton Ön Pişirilmiş Nohut Unu'), ('ank', 'baklagil-unu', 'Kenton'))
check('türü başlık söylüyor: "Kenton" / NOHUT UNU = "Kenton Ön Pişirilmiş Nohut Unu"', {ln['st'] for ln in r.values()} == {'both'}, {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'un', 'Kenton Ön Pişirilmiş Nohut Unu'), ('ank', 'baklagil-unu', 'Kenton'))
check('… ama başlık üç un sayıyorsa ve öteki liste yalnız birini yazıyorsa markanın satırı kısmen', st(r, 'ist', 'Kenton Ön Pişirilmiş Nohut Unu') == 'both' and st(r, 'ank', 'Kenton') == 'part')
r = kur(('ist', 'ekmek', 'Dr. Ekmek Glutensiz Ekmekleri'), ('ank', 'ekmek', 'Dr. Ekmek Gluensiz Ekmek çeşitleri'))
check('listedeki yazım hatası eşi kaçırtmaz ("Gluensiz")', {ln['st'] for ln in r.values()} == {'both'})
r = kur(('ist', 'tereyagi', 'Otat Tereyağı'), ('ank', 'tereyagi', 'Orsat'), ('ank', 'tereyagi', '(Tüm markalar serbesttir)', 'note'))
check('Ankara\'nın "Orsat"ı Otat da Ortat da olabilir: birleştirilmez; Otat, Ankara\'nın notuyla iki listede',
      r['ank', 'Orsat']['brand'] == 'orsat' and st(r, 'ank', 'Orsat') == 'one' and st(r, 'ist', 'Otat Tereyağı') == 'both' and r['ist', 'Otat Tereyağı'].get('serbest') is not None and not r['ist', 'Otat Tereyağı'].get('es_sart'))

r = kur(('ist', 'recel', 'Seyitoğlu'), ('ank', 'recel', 'Seyidoğlu'), ('ist', 'cips', 'Crunch Wavy Deniz Tuzlu Nohut Cipsi'), ('ank', 'cips', 'Cipsaş'))
t = esles.takma_adlar(list(r.values()))
check('listede başka yazılmış marka adı aramada asıl markayı açsın diye yazılır', t == {'Seyitoğlu': 'seyidoglu', 'Crunch Wavy': 'cipsas'}, t)
r = kur(('ist', 'atistirmalik', 'Glutensiz Karaorman Muz'))
check('… markayı tanıtan ürün adı ("Karaorman") marka adı sayılmaz', {ln['brand'] for ln in r.values()} == {'ozsut'} and not esles.takma_adlar(list(r.values())), {ln['brand'] for ln in r.values()})
r = kur(('ist', 'peynir', 'Kaya Çiftliği Süt ürünleri'), ('ank', 'lor', 'Mat Doğal Süt Ürünleri'), ('ank', 'peynir', 'Gelibolu Organik tüm ürünleri.'))
check('iki sözcüklü marka adı kısaltılmaz ("Kaya Çiftliği", "Mat Doğal")', {ln['brand'] for ln in r.values()} == {'kayaciftligi', 'matdogal', 'geliboluorganik'}, {ln['brand'] for ln in r.values()})

r = kur(('ist', 'recel', 'Gülsan Gıda Reçelleri'), ('ank', 'recel', 'Gülsan'))
check('"Gülsan Gıda" = "Gülsan"', {ln['brand'] for ln in r.values()} == {'gulsan'} and {ln['st'] for ln in r.values()} == {'both'}, {k: (v['brand'], v['st']) for k, v in r.items()})

# ---- markanın bütün süt ürünlerini tek sözle onaylayan satır
r = kur(('ist', 'sut', 'Dost Süt ürünleri'), ('ank', 'tereyagi', 'Dost'), ('ank', 'labne', 'Dost Akgıda Labne'), ('ank', 'peynir', 'Dost Bisküvili Krem Peynir'), ('ank', 'sut', 'Dost Süt'))
check('"Dost Süt ürünleri" tereyağını ve labneyi de onaylar; başka başlıkta yazdığı için şartlı', st(r, 'ank', 'Dost') == st(r, 'ank', 'Dost Akgıda Labne') == 'both' and r['ank', 'Dost'].get('es_sart') and r['ank', 'Dost Akgıda Labne'].get('es_sart'))
check('… kendi başlığındaki sütü şartsız', st(r, 'ank', 'Dost Süt') == 'both' and not r['ank', 'Dost Süt'].get('es_sart'))
check('… bisküvilisini onaylamaz', st(r, 'ank', 'Dost Bisküvili Krem Peynir') != 'both', st(r, 'ank', 'Dost Bisküvili Krem Peynir'))
r = kur(('ist', 'peynir', 'Otat tüm ürünleri'), ('ank', 'lor', 'Otat Lor'), ('ank', 'sut', 'Otat Süt'))
check('PEYNİR başlığındaki "tüm ürünleri" loru şartsız, sütü şartlı onaylar', st(r, 'ank', 'Otat Lor') == st(r, 'ank', 'Otat Süt') == 'both' and not r['ank', 'Otat Lor'].get('es_sart') and r['ank', 'Otat Süt'].get('es_sart'))
r = kur(('ank', 'peynir', 'Örnek tüm ürünleri'), ('ist', 'tereyagi', 'Örnek Tereyağı'), ('ank', 'tereyagi', '(Tüm markalar serbesttir)', 'note'))
x = r['ist', 'Örnek Tereyağı']; check('… aynı dernek o türde bütün markaları şartsız serbest sayıyorsa dayanak nottur, şart yoktur', x['st'] == 'both' and x.get('serbest') is not None and not x.get('es_sart'))
r = kur(('ist', 'peynir', 'Arpacı Süt Ürünleri Tam Yağlı Beyaz Peynir'), ('ank', 'tereyagi', 'Arpacı'))
check('firma adındaki "Süt Ürünleri" kapsayıcı söz değildir', st(r, 'ank', 'Arpacı') != 'both')
r = kur(('ist', 'peynir', 'Ekici Peynir krem peyniri de dahil tüm ürünleri.'), ('ank', 'kefir', 'Ekici'))
check('"Ekici Peynir … tüm ürünleri" yalnız peynirini anlatır, kefirini onaylamaz', st(r, 'ank', 'Ekici') != 'both')
r = kur(('ist', 'peynir', 'İçim Süt Ürünleri Dikkat :(İçim Bisküvili Büyüme Küpü Gluten içeriyor.)'), ('ank', 'labne', 'İçim Labne'))
check('şart onaylayan satırdaysa eşine de yazılır', st(r, 'ank', 'İçim Labne') == 'both' and r['ank', 'İçim Labne'].get('es_sart'))

r = kur(('ist', 'sut', 'Dost Süt ürünleri (tereyağı hariç)'), ('ank', 'tereyagi', 'Dost'), ('ank', 'labne', 'Dost Labne'))
check('"(tereyağı hariç)" diyen satır tereyağını onaylamaz, ötekileri onaylar', st(r, 'ank', 'Dost') != 'both' and st(r, 'ank', 'Dost Labne') == 'both', {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'peynir', 'İçim Süt Ürünleri (labne hariç) Dikkat :(İçim Bisküvili Büyüme Küpü Gluten içeriyor.)'), ('ank', 'labne', 'İçim Labne'), ('ank', 'peynir', 'İçim Labne Peyniri'))
check('… parantezdeki "labne hariç" labneyi yazmış sayılmaz', st(r, 'ank', 'İçim Labne') != 'both', st(r, 'ank', 'İçim Labne'))
r = kur(('ist', 'peynir', 'Örnek (krem peynir hariç)'), ('ank', 'peynir', 'Örnek Krem Peynir'), ('ank', 'peynir', 'Örnek Beyaz Peynir'))
check('markanın tümünü onaylayan satır hariç tuttuğu ürünü onaylamaz', st(r, 'ank', 'Örnek Krem Peynir') != 'both' and st(r, 'ank', 'Örnek Beyaz Peynir') == 'both', {k: v['st'] for k, v in r.items()})

# ---- "tüm markalar serbesttir" notu
N = ('ank', 'tereyagi', '(Tüm markalar serbesttir)', 'note')
r = kur(('ist', 'tereyagi', 'Özgüllü Tereyağı'), ('ank', 'tereyagi', 'Eker'), N)
x = r['ist', 'Özgüllü Tereyağı']
check('öteki dernek o türde bütün markaları serbest sayıyorsa adını yazmasa da onaylıdır', x['st'] == 'both' and x.get('serbest') == r['ank', N[2]]['id'] and not x['pair'], x['st'])
r = kur(('ist', 'tereyagi', 'Örnek Bisküvili Tereyağı'), N); check('… katkılı çeşidini kapsamaz', st(r, 'ist', 'Örnek Bisküvili Tereyağı') == 'one')
r = kur(('ist', 'limonata', 'Örnek'), ('ist', 'limonata', 'Örnek Bisküvi Parçacıklı Limonata'), ('ank', 'limonata', 'Bütün markalar serbesttir', 'note'))
check('… süt dışındaki türlerde de', st(r, 'ist', 'Örnek') == 'both' and st(r, 'ist', 'Örnek Bisküvi Parçacıklı Limonata') == 'one', {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'peynir', 'Özgüllü Peynir'), ('ank', 'peynir', 'Üzeri okunmak suretiyle tüm peynirler serbest', 'note'))
x = r['ist', 'Özgüllü Peynir']
check('"üzeri okunmak suretiyle" serbest sayan not şartlı onaydır: iki listede ama sarı', x['st'] == 'both' and x.get('es_sart') and x.get('serbest') is not None, x['st'])
r = kur(('ist', 'peynir', 'Örnek Peynir'), ('ank', 'peynir', 'Üzeri okunmak suretiyle tüm peynirler serbest', 'note'), ('ank', 'peynir', 'Örnek Peynir gluten içerir', 'warn'))
check('dernek o marka için gluten uyarısı yazmışsa not geçmez', st(r, 'ist', 'Örnek Peynir') == 'one')
r = kur(('ist', 'kahve', 'Örnek Filtre Kahve'), ('ank', 'kahve', 'Çekirdek halde satılıp kendimizin öğüttüğü tüm kahveler serbesttir.', 'note'))
check('yalnız bir çeşidi anlatan şartlı not ("çekirdek kahve") hazır kahveyi onaylamaz', st(r, 'ist', 'Örnek Filtre Kahve') == 'one')
r = kur(('ist', 'margarin', 'Sana Margarin'), ('ank', 'margarin', 'Bütün margarinler serbesttir', 'note'), ('ank', 'etiket-oku', 'Sana Margarin', 'read'))
x = r['ist', 'Sana Margarin']
check('aynı dernek o marka için "etiketini okuyun" diyorsa onay da şartlıdır', x['st'] == 'both' and x.get('es_sart'), x['st'])

# ---- meyveli yoğurt (Ankara: "MEYVELİ OLANLARA LÜTFEN DİKKAT EDİLSİN")
Y = ('ank', 'yogurt', 'Örnek Meyveli Yoğurtları serbest')
r = kur(('ist', 'yogurt', 'Örnek Yoğurt'), Y); check('"Örnek Yoğurt" onayı meyvelisini kapsamaz', st(r, *Y[::2]) == 'part', st(r, *Y[::2]))
r = kur(('ist', 'peynir', 'Örnek tüm ürünleri'), Y); check('… "tüm ürünleri" kapsar, şartlı', st(r, *Y[::2]) == 'both' and r[Y[::2]].get('es_sart'), st(r, *Y[::2]))
r = kur(('ist', 'peynir', 'Örnek Süt ürünleri'), Y); check('… "süt ürünleri" yalnız sadelerini kapsar', st(r, *Y[::2]) != 'both', st(r, *Y[::2]))
r = kur(('ist', 'yogurt', 'Örnek Meyveli Yoğurt'), ('ank', 'yogurt', 'Üzeri okunmak suretiyle tüm yoğurtlar serbest- MEYVELİ OLANLARA LÜTFEN DİKKAT EDİLSİN.', 'note'))
check('… yoğurtların şartlı notu meyveliyi kapsamaz', st(r, 'ist', 'Örnek Meyveli Yoğurt') == 'one')

# ---- aynı marka, başka ürün
r = kur(('ist', 'sucuk', 'Ege Fermente Tire Şiş Köfte Ali Kasap'), ('ist', 'sucuk', 'Ege Fermente Sucuk Ali Kasap'), ('ank', 'sucuk', 'Ege Fermente Ali Kasap Sucukları'))
check('sucuk onayı köfteyi kapsamaz', st(r, 'ist', 'Ege Fermente Tire Şiş Köfte Ali Kasap') != 'both' and st(r, 'ist', 'Ege Fermente Sucuk Ali Kasap') == 'both')
r = kur(('ist', 'sucuk', 'Örnek Sucuk ve Köfte'), ('ank', 'sucuk', 'Örnek Sucukları'))
check('… ikisini birden sayan satır kısmen onaylıdır', st(r, 'ist', 'Örnek Sucuk ve Köfte') == 'part', {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'cips', 'Crunch Wavy Deniz Tuzlu Nohut Cipsi'), ('ank', 'cips', 'Cipsaş'))
check('Crunch Wavy, Cipsaş\'ın cipsidir', r['ist', 'Crunch Wavy Deniz Tuzlu Nohut Cipsi']['brand'] == 'cipsas' and st(r, 'ist', 'Crunch Wavy Deniz Tuzlu Nohut Cipsi') == 'both')
r = kur(('ist', 'kahve', 'Örnek Sıcak Çikolata'), ('ank', 'sicak-cikolata', 'Örnek'), ('ist', 'atistirmalik', 'Örnek Pirinç Unu'), ('ank', 'pirinc-unu', 'Örnek'))
check('başka başlığa yazılmış sıcak çikolata yine sıcak çikolatadır; öteki türlerde aile değişmez', st(r, 'ist', 'Örnek Sıcak Çikolata') == 'both' and st(r, 'ist', 'Örnek Pirinç Unu') != 'both', {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'alkollu', 'Mey Votka'), ('ank', 'alkollu', 'Mey Rakı'))
check('votka onayı rakıyı kapsamaz', {ln['st'] for ln in r.values()} == {'part'}, {k: v['st'] for k, v in r.items()})
r = kur(('ist', 'ekmek-ustu', 'Gürsoy Ballı Fındık Ezmesi'), ('ank', 'ekmek-ustu', 'Gürsoy Fındık Ezmesi'))
check('çeşnisi farklı ürün aynı ürün sayılmaz', {ln['st'] for ln in r.values()} == {'part'})
r = kur(('ist', 'peynir', 'Bahçıvan'), ('ank', 'peynir', 'Bahçıvan tüm peynir çeşitleri'), ('ank', 'tereyagi', 'Bahçıvan Tereyağı'))
check('peyniri onaylı markanın tereyağı onaylı sayılmaz', st(r, 'ist', 'Bahçıvan') == 'both' and st(r, 'ank', 'Bahçıvan Tereyağı') != 'both')

# ---- un
r = kur(('ist', 'un', 'Nam Glutensiz Mix Un'), ('ank', 'un', 'Nam Un Glutensiz-Adıyaman'))
check('"Glutensiz Mix Un" = "Un Glutensiz"', {ln['st'] for ln in r.values()} == {'both'})
r = kur(('ist', 'un', 'Seges Glutensiz Un'), ('ist', 'un', 'Seges Sade Kek Karışımı'), ('ank', 'un', 'Seges Glutensiz Un'))
check('sade un onayı kek karışımını kapsamaz', st(r, 'ist', 'Seges Glutensiz Un') == 'both' and st(r, 'ist', 'Seges Sade Kek Karışımı') == 'part')
r = kur(('ist', 'badem-unu', 'Wefood Badem Unu'), ('ist', 'kinoa', 'Wefood Beyaz Kinoa, Kinoa unu'), ('ist', 'un', 'Wefood Teff, Teff Unu'), ('ank', 'un', 'Wefood'))
check('UNLAR başlığındaki çıplak marka bütün unlarını onaylar, tanesini onaylamaz', [st(r, 'ist', t) for t in ('Wefood Badem Unu', 'Wefood Beyaz Kinoa, Kinoa unu', 'Wefood Teff, Teff Unu')] == ['both', 'part', 'part'],
      {k: v['st'] for k, v in r.items()})

# ---- bir satırda birden çok marka · aynı ürün iki başlıkta
r = kur(('ist', 'tursu', 'Penguen ve Tat Turşuları'), ('ank', 'tursu', 'Penguen'), ('ank', 'tursu', 'Tat'))
check('"Penguen ve Tat Turşuları" iki markaya da yazılır', [r['ist', 'Penguen ve Tat Turşuları', m]['st'] for m in ('penguen', 'tat')] == ['both', 'both'] and st(r, 'ank', 'Tat') == 'both')
r = satirlari_isle([make_line('ist', 'gida', c, 'Sante01 Glutensiz Hamburger Ekmeği', BASLIK[c]) for c in ('atistirmalik', 'ekmek')] + [make_line('ank', 'gida', 'atistirmalik', 'Sante 01', 'GLUTENSİZ UNLU MAMULLER')])
check('aynı listede iki başlıkta yazan ürünün kararı aynıdır', [ln['st'] for ln in r[:2]] == ['both', 'both'], [ln['st'] for ln in r])


# ---- elle eşler
def dene(kayitlar, *satirlar, ham=None):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        f.write(ham if ham is not None else json.dumps({'esler': kayitlar}, ensure_ascii=False))
    esles.ESLER, cikan = f.name, io.StringIO()
    try:
        with contextlib.redirect_stderr(cikan):
            return kur(*satirlar), cikan.getvalue()
    finally:
        esles.ESLER = BOS.name; os.unlink(f.name)


SAT = (('ist', 'cips', 'Örnek Nar Aromalı Cips'), ('ank', 'cips', 'Örnek Kırmızı Cips'))
K = {'ist': [SAT[0][2]], 'ank': [SAT[1][2]], 'tam': ['ist', 'ank'], 'not': 'örnek'}
r, u = dene([], *SAT); check('elle kayıt yokken eşleşmeyen iki satır', {ln['st'] for ln in r.values()} == {'part'} and not u)
r, u = dene([K], *SAT); check('elle kayıt iki satırı eşler', {ln['st'] for ln in r.values()} == {'both'} and not u, u)
r, u = dene([dict(K, tam=['ist'])], *SAT); check('"tam" yalnız yazılan tarafı onaylar', (st(r, 'ist', SAT[0][2]), st(r, 'ank', SAT[1][2])) == ('both', 'part'))
SARTLI = ('ist', 'cips', 'Örnek Nar Cips Dikkat :(Örnek Çubuk Gluten içeriyor.)')
r, u = dene([dict(K, ist=[SARTLI[2]])], SARTLI, SAT[1])
check('… onaylayan satır şartlıysa şart eşine yazılır, kendisine değil', {ln['st'] for ln in r.values()} == {'both'} and r['ank', SAT[1][2]].get('es_sart') and not r['ist', SARTLI[2]].get('es_sart') and not u, u)
r, u = dene([dict(K, ist=['Örnek Nar Aromalı Cips 50 g'])], *SAT)
check('metni listede değişen kayıt kullanılmaz ve bildirilir', {ln['st'] for ln in r.values()} == {'part'} and 'kullanılmadı' in u and '50 g' in u, u)
r, u = dene([dict(K, kat=['sos'])], *SAT); check('başka kategoriye yazılmış kayıt bu satıra uygulanmaz', {ln['st'] for ln in r.values()} == {'part'} and u)
r, u = dene([dict(K, marka='Başka')], *SAT); check('başka markaya yazılmış kayıt bu satıra uygulanmaz', {ln['st'] for ln in r.values()} == {'part'} and u)
IKI = (('ist', 'recel', 'Örnek Reçel'), ('ank', 'recel', 'Örnek Reçel'))
r, u = dene([{'ist': ['Örnek Reçel'], 'ank': ['Örnek Reçel'], 'tam': [], 'kismi': ['ank'], 'not': 'örnek'}], *IKI)
check('"kismi" kuralın "iki listede" dediği satırı geri çeker', (st(r, 'ist', 'Örnek Reçel'), st(r, 'ank', 'Örnek Reçel')) == ('both', 'part'))
TATLI = (('ist', 'sutlu-tatli', 'Örnek Kazandibi, Keşkül'), ('ank', 'sutlu-tatli', 'Örnek Kazandibi'), ('ank', 'sutlu-tatli', 'Örnek Keşkül'), ('ank', 'sutlu-tatli', 'Örnek Tavuk Göğsülü Kazandibi'))
r, u = dene([{'ist': [TATLI[0][2]], 'ank': [TATLI[3][2]], 'tam': [], 'kismi': ['ank'], 'not': 'örnek'}], *TATLI)
x = r[TATLI[0][::2]]
check('"aynı ürün değil" diyen kayıt karşı satırın gerçek eşlerini silmez, kendini de eş bırakmaz',
      x['st'] == 'both' and sorted(x['pair']) == sorted(r[t[::2]]['id'] for t in TATLI[1:3]) and r[TATLI[3][::2]]['st'] == 'part', (x['st'], x['pair'], [r[t[::2]]['id'] for t in TATLI]))
PIL = (('ist', 'tavuk', 'Örnek Piliç'), ('ank', 'tavuk', 'gibi diğer markaları da yıkayarak tüketebilirsiniz', 'note'))
KN = {'ist': ['Örnek Piliç'], 'ank_not': PIL[1][2], 'tam': ['ist'], 'not': 'örnek'}
r, u = dene([KN], *PIL); x = r['ist', 'Örnek Piliç']
check('elle kayıt onayı nota da bağlayabilir; şart eşe yazılır', x['st'] == 'both' and x.get('es_sart') and x['serbest'] == r['ank', PIL[1][2]]['id'] and not u, (x['st'], u))
r, u = dene([dict(KN, sart=False)], *PIL); x = r['ist', 'Örnek Piliç']; check('… şart satırın kendisinde yazıyorsa bir daha eklenmez', x['st'] == 'both' and not x.get('es_sart'))
r, u = dene([dict(KN, ank_not='gibi diğer markalar')], *PIL); check('… notun metni değişirse kayıt kullanılmaz', st(r, 'ist', 'Örnek Piliç') == 'one' and 'kullanılmadı' in u, u)
MISIR = (('ist', 'misir-unu', 'Örnek Mısır Bulguru Unu ve İrmiği'), ('ank', 'misir-unu', 'Örnek Mısır Unu 500 gr'), ('ank', 'misir-unu', 'Örnek'))
KM = {'ist': [MISIR[0][2]], 'ank': ['Örnek Mısır Unu'], 'tam': ['ank'], 'kismi': ['ist'], 'not': 'örnek'}
r, u = dene([], *MISIR); once = st(r, *MISIR[0][::2])
r, u = dene([KM], *MISIR)
check('karşı satırın metni değişince kayıt düşer ama "kısmen" kararı kalır: satır kendiliğinden yeşile dönmez',
      once == 'both' and st(r, *MISIR[0][::2]) == 'part' and 'kullanılmadı' in u and esles.DUSEN == ['Örnek Mısır Unu'], (once, st(r, *MISIR[0][::2]), esles.DUSEN))
r, u = dene([K], *SAT); check('… kullanılan kayıt düşenler arasında yazmaz', esles.DUSEN == [])
for ad, ham in (('bozuk JSON', '{"esler": [,]}'), ('boş dosya', ''), ('eksik alan', '{}'), ('esler: null', '{"esler": null}'), ('bozuk kayıt', '{"esler": [{"ist": 5}]}'), ('satır yerine null', '{"esler": [{"ist": [null], "ank": ["a"], "tam": ["ist"], "not": "x"}]}'),
                ('tam: "ist"', '{"esler": [{"ist": ["a"], "ank": ["b"], "tam": "ist", "not": "x"}]}'), ('bilinmeyen alan', '{"esler": [{"ist": ["a"], "ank": ["b"], "tam": ["ist"], "tamam": 1, "not": "x"}]}')):
    try:
        dene(None, *SAT, ham=ham); durdu = False
    except ValueError:
        durdu = True
    check(f'esler.json: {ad} → derleme durur, eksik kararla yayın yapılmaz', durdu)

# ---- yayındaki raw/esler.json: biçimi sağlam mı? (Listeden düşen kayıt hata değildir: dernek satırı değiştirmiştir, yeniden okunur.)
d = json.load(open(CANLI_ESLER, encoding='utf-8'))['esler']
bozuk = [k for k in d if not (set(k) <= {'ist', 'ank', 'ist_not', 'ank_not', 'sart', 'tam', 'kismi', 'kat', 'marka', 'not'} and (k.get('ist') or k.get('ist_not')) and (k.get('ank') or k.get('ank_not')) and k.get('not') and
                              set(k['tam']) <= {'ist', 'ank'} and (k['tam'] or k.get('kismi')) and set(k.get('kismi', [])) <= {'ist', 'ank'} - set(k['tam']) and isinstance(k.get('kat', []), list))]
check(f'raw/esler.json: {len(d)} kaydın her birinde satırlar, yön ve gerekçe var', not bozuk, bozuk[:3])
anahtar = [json.dumps([sorted(map(norm, k.get(s) or [k[s + '_not']])) for s in ('ist', 'ank')]) for k in d]
check('raw/esler.json: aynı eş iki kez yazılmamış', len(set(anahtar)) == len(anahtar))

# ---- elle okunmuş satırlar: 24 Aralık 2026 listelerinin dondurulmuş kopyası. İki derneğin listesi değişse de bu test değişmez.
# E öteki liste bütünüyle onaylıyor · K kısmen · H hayır · B metinden kesin değil (temkinli taraf seçildi)
with gzip.open(os.path.join(VERI, 'esles_sayfa.json.gz'), 'rt', encoding='utf-8') as f:
    donuk = json.load(f)
with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
    json.dump(donuk['esler'], f, ensure_ascii=False)
esles.ESLER, s, cikan = f.name, donuk['sayfa'], io.StringIO()
with contextlib.redirect_stderr(cikan):
    lines = satirlari_isle(parse_ist_gida(s['ist_gida']) + parse_ist_simple(s['ist_kozmetik'], 'kozmetik', 'sampuan') + parse_ist_simple(s['ist_takviye'], 'takviye', 'takviye') + parse_ank(s['ank'])[0])
os.unlink(f.name); os.unlink(BOS.name)
check('dondurulmuş listede elle eşlerin hepsi kullanılıyor', not cikan.getvalue(), cikan.getvalue())
var, nota = {}, set()   # nota: onayı öteki derneğin bütün markalar için yazdığı nottan alan satırlar
for ln in lines:
    if ln['kind'] == 'ok':
        k = (ln['src'], ln['cat'], ln['text']); var.setdefault(k, ln['st'])
        if ln.get('serbest') is not None:
            nota.add(k)
kest = {ln['brand']: ln['st'] for ln in lines if ln['src'] == 'ank' and 'Kestaneli' in ln['text']}
check('ithalatçısıyla yazılan ürün iki markayla da bulunur: "Oranca … Le Pain des Fleurs Kestaneli …" İstanbul\'daki "Le Pain des Fleurs Kestaneli" ile iki listede', kest == {'lepaindesfleurs': 'both', 'oranca': 'both'}, kest)
et = json.load(open(os.path.join(VERI, 'esles_etiket.json'), encoding='utf-8'))['satirlar']
fark = [(s, c, t[:70], 'etiket ' + e, 'beklenen ' + b, 'çıkan ' + str(var.get((s, c, t)))) for s, c, t, e, b in et if var.get((s, c, t)) != b]
check(f'elle okunmuş {len(et)} satırın hepsinde sonuç beklenen gibi', len(et) > 700 and not fark, fark[:8])
yanlis = [x for x in et if x[3] == 'H' and x[4] == 'both']   # Güzel Gıda = Güzel Ada Gıda: okuyucu bunu metinden bilemezdi
# okuyucunun "kısmen" (K) ya da "kesin değil" (B) dediği ama sonradan araştırılıp "iki listede" sayılan satırlar tek tek yazılır; listeye girmeyen yenisi testi düşürür
KABUL = {'İçim Süt Ürünleri': 'şartlı; gluten içeren tek ürünü satırda yazıyor', 'Mixmey Meyve Barları': 'Ankara çeşit ayırmıyor, İstanbul çeşitleri sayıyor', 'Samai Cips': 'aynı', 'Temel Gıda Dovido': 'aynı',
         'Dovido Çekirdekli Antep Karası': 'Antep Karası kuru üzümdür (Migros)', 'Dardanel': 'şartları aynı', 'Dr. Oetker Maya': 'şart İstanbul satırında', 'Sek, Eker, Kido, Nestle': 'İstanbul: MEYVE AROMALI SÜT / Sek',
         'Organic Bahçe Glutensiz Un': 'un karışımı', 'Seges Un karışımları': 'un karışımı', 'Söke Glutensiz Un': '"(yeni)" aynı unun yeni hâli', 'Sek, Eker Kido': 'İstanbul: "Sek\'in tüm ürünleri"',
         'Hünnap Keçi Sütlü': 'satış adı "Hünnap Good Keçi Sütlü" (Migros)', 'Dr.Oetker Glutensiz': 'kek unu = kek karışımı', 'Dr Outker Kek Unu': 'aynı', 'Sinangil': 'tek karabuğdaylı unu (Migros, Akakçe)',
         'Mabel Sütlü Çikolata': 'aynı ürün, başka başlık'}
supheli = [(s, c, t[:70], e) for s, c, t, e, b in et if e in 'KB' and b == 'both' and (s, c, t) not in nota and not any(t.startswith(x) for x in KABUL)]
check('okuyucunun kesin bulmadığı satır ancak gerekçesi yazılınca "iki listede" sayılır', not supheli, supheli)
check('öteki listede olmayan hiçbir satır "iki listede" değil (öteki derneğin bütün markaları onaylayan notu dışında)', all((s, c, t) in nota or 'hindistan' in norm(t) for s, c, t, e, b in yanlis), yanlis)
bitir()
