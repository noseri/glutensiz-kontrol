# -*- coding: utf-8 -*-
"""Mekânlar: dernek listelerindeki mekânları ve Glutensiz Nokta'nın listesini tek listede toplar.

Kaynaklar
- chd: Çölyak Hastaları Derneği "Glutensiz Mekânlar" (İstanbul, ilçe ilçe) ve "Belediyelerin glutensiz kafeleri"
- ank: Ankara Çölyak Derneği listesinin mekân ve otel bölümleri
- gn:  Glutensiz Nokta "Glutensiz Mekanlar" tablosu (raw/glutensiz_nokta.tsv, elle alınmış kopya)

Her mekân: {id, ad, sube, il, ilce, semt, adres, tel, harita, ll, not, tam, tur, kurum, k}
- tur: 'mekan' | 'kafe' (belediye) | 'otel' | 'zincir' (şube adresi verilmeyen, "tüm şubeleri" denen işletme)
- tam: kaynak "bütün ürünleri / sadece glutensiz" diyorsa (addaki "glutensiz" kelimesinden çıkarılmaz)
- k:   mekânın geçtiği kaynaklar; aynı mekân birden çok listede geçiyorsa birleştirilir (aynı ilde, aynı telefon ya da
       aynı ad ve uyumlu ilçe; aynı kaynağın kendi satırları birleştirilmez: zincirin şubeleri ayrı kalır)
"""
import hashlib
import math
import os
import re

from .chd import _TAM, _cap, _phones
from .metin import clean, norm, tr_title

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GN_TSV = os.path.join(ROOT, 'raw', 'glutensiz_nokta.tsv')
GN_SOURCE = {'name': 'Glutensiz Nokta', 'city': 'Türkiye', 'mekan': 1,
             'pages': [{'title': 'Glutensiz Mekanlar', 'url': 'https://glutensiznokta.com.tr/glutensiz-mekanlar/',
                        'modified': '2025-08-06'}]}

# 81 il (görünen ad) ve yaklaşık merkezleri (koordinat denetimi için; yalnız listede geçenlerin merkezi var)
ILLER = ('Adana Adıyaman Afyonkarahisar Ağrı Aksaray Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir Bartın Batman '
         'Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce Edirne Elazığ '
         'Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir Kahramanmaraş '
         'Karabük Karaman Kars Kastamonu Kayseri Kilis Kırıkkale Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa '
         'Mardin Mersin Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Şanlıurfa Siirt Sinop Sivas Şırnak '
         'Tekirdağ Tokat Trabzon Tunceli Uşak Van Yalova Yozgat Zonguldak').split()
IL = {norm(x): x for x in ILLER}
IL.update({'afyon': 'Afyonkarahisar', 'urfa': 'Şanlıurfa', 'maras': 'Kahramanmaraş', 'antep': 'Gaziantep',
           'izmit': 'Kocaeli', 'adapazari': 'Sakarya', 'icel': 'Mersin'})
MERKEZ = {'İstanbul': (41.01, 28.98), 'Ankara': (39.93, 32.86), 'İzmir': (38.42, 27.14), 'Bursa': (40.19, 29.06),
          'Afyonkarahisar': (38.76, 30.54), 'Denizli': (37.78, 29.09), 'Amasya': (40.65, 35.83), 'Aydın': (37.85, 27.85),
          'Kocaeli': (40.77, 29.92), 'Samsun': (41.29, 36.33), 'Kayseri': (38.73, 35.49), 'Antalya': (36.90, 30.70),
          'Adıyaman': (37.76, 38.28), 'Gaziantep': (37.07, 37.38), 'Manisa': (38.61, 27.43), 'Isparta': (37.76, 30.55),
          'Balıkesir': (39.65, 27.88), 'Çorum': (40.55, 34.95), 'Eskişehir': (39.78, 30.52), 'Şanlıurfa': (37.16, 38.79),
          'Ordu': (40.98, 37.88), 'Tunceli': (39.11, 39.55), 'Trabzon': (41.00, 39.72), 'Elazığ': (38.68, 39.22),
          'Konya': (37.87, 32.48), 'Yalova': (40.65, 29.27), 'Sakarya': (40.78, 30.40), 'Adana': (37.00, 35.32),
          'Uşak': (38.68, 29.41), 'Malatya': (38.35, 38.31)}

# Büyük üç şehirde mekânlar ilçe ilçe gösterilir: ilçeler ve sık geçen semtlerin ilçesi
ILCE = {
    'İstanbul': ('Adalar Arnavutköy Ataşehir Avcılar Bağcılar Bahçelievler Bakırköy Başakşehir Bayrampaşa Beşiktaş Beykoz '
                 'Beylikdüzü Beyoğlu Büyükçekmece Çatalca Çekmeköy Esenler Esenyurt Eyüpsultan Fatih Gaziosmanpaşa '
                 'Güngören Kadıköy Kağıthane Kartal Küçükçekmece Maltepe Pendik Sancaktepe Sarıyer Silivri Sultanbeyli '
                 'Sultangazi Şile Şişli Tuzla Ümraniye Üsküdar Zeytinburnu').split(),
    'Ankara': ('Akyurt Altındağ Ayaş Bala Beypazarı Çamlıdere Çankaya Çubuk Elmadağ Etimesgut Evren Gölbaşı Güdül Haymana '
               'Kahramankazan Kalecik Keçiören Kızılcahamam Mamak Nallıhan Polatlı Pursaklar Sincan Şereflikoçhisar '
               'Yenimahalle').split(),
    'İzmir': ('Aliağa Balçova Bayındır Bayraklı Bergama Beydağ Bornova Buca Çeşme Çiğli Dikili Foça Gaziemir Güzelbahçe '
              'Karabağlar Karaburun Karşıyaka Kemalpaşa Kınık Kiraz Konak Menderes Menemen Narlıdere Ödemiş Seferihisar '
              'Selçuk Tire Torbalı Urla').split(),
}
SEMT = {
    'İstanbul': {'Kadıköy': 'Moda Caddebostan Suadiye Göztepe Fenerbahçe Bostancı Erenköy Kozyatağı Koşuyolu Acıbadem '
                            'Fikirtepe Kalamış Caferağa Feneryolu Hasanpaşa Rasimpaşa',
                 'Üsküdar': 'Kuzguncuk Altunizade Çengelköy Beylerbeyi',
                 'Beşiktaş': 'Etiler Levent Bebek Ortaköy Ulus Akaretler',
                 'Şişli': 'Teşvikiye Nişantaşı Osmanbey Bomonti Feriköy Mecidiyeköy Esentepe',
                 'Beyoğlu': 'Galata Karaköy Cihangir Taksim Tophane',
                 'Fatih': 'Sirkeci Eminönü Aksaray Laleli Sultanahmet Kocamustafapaşa',
                 'Sarıyer': 'Maslak Emirgan İstinye Tarabya Yeniköy',
                 'Bakırköy': 'Florya Yeşilköy Ataköy İncirli Kartaltepe',
                 'Küçükçekmece': 'Sefaköy Halkalı Cennet',
                 'Bağcılar': 'Güneşli',
                 'Pendik': 'Kurtköy',
                 'Ataşehir': 'Buyaka'},
    'Ankara': {'Çankaya': 'Kızılay Dikimevi Balgat Sıhhıye Kavaklıdere Küçükesat Esat Emek Çukurambar Beytepe Çayyolu '
                          'Ümitköy Bahçelievler Tandoğan Kennedy Mebusevler Cebeci Gaziosmanpaşa Oran Dikmen Ayrancı',
               'Altındağ': 'Ulus Hacıbayram',
               'Keçiören': 'Etlik',
               'Yenimahalle': 'Batıkent İvedik Demetevler Ostim',
               'Etimesgut': 'Eryaman Bağlıca',
               'Mamak': 'Abidinpaşa'},
    'İzmir': {'Karşıyaka': 'Bostanlı Mavişehir Yalı', 'Konak': 'Alsancak Göztepe Kemeraltı',
              'Çeşme': 'Alaçatı Ilıca', 'Güzelbahçe': 'Yelki'},
}
ILCE_N = {il: {norm(x): x for x in v} for il, v in ILCE.items()}
SEMT_N = {il: {norm(s): (ilce, s) for ilce, ss in v.items() for s in ss.split()} for il, v in SEMT.items()}
# il yazılmamış otel adresleri: "Side Manavgat", "Serik Antalya"
ILCE_IL_D = {}
ILCE_IL = {norm(x): il for il, xs in {
    'Antalya': 'Alanya Manavgat Serik Kemer Kumluca Muratpaşa Konyaaltı Kepez Side Belek',
    'Muğla': 'Bodrum Datça Ortaca Dalyan Fethiye Marmaris', 'Aydın': 'Didim Kuşadası',
    'Balıkesir': 'Ayvalık Sarımsaklı', 'İzmir': 'Seferihisar Çeşme Urla'}.items() for x in xs.split()
    if not ILCE_IL_D.update({norm(x): x})}

_GENEL = set(('cafe kafe kafesi cafesi restoran restaurant restorani lokanta lokantasi pastane pastanesi pastaneleri '
              'firin firini firinlari bakery coffee glutensiz gluten free sube subesi subeleri merkez ve & the '
              'tesisleri sosyal ltd sti ankara istanbul izmir').split())
_ADRES_RX = re.compile(r'\b(?:cad|cd|cadde\w*|sok|sk|sokak|bulv|blv|bulvar\w*|mah|mh|mahalle\w*|no\s*[:.]?\s*\d|avm|'
                       r'pazar\w*|park\w*|karşısı|iş ?merkezi|plaza|sitesi|mevki\w*)\b|\d+\.\s*(?:cad|cd|sok|sk)|'
                       r'\w\s*/\s*[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü]+\s*$', re.I)


_KEEP_UP = {'AVM', 'OSB', 'BBQ', 'TMO', 'GSF'}
_IKI = {'VE', 'OF', 'DE', 'DA', 'LA', 'EL', 'IL', 'İL', 'AL', 'LE', 'BU', 'Dİ', 'DI', 'NO'}


def _ad(s):
    """Büyük harfle yazılmış adı okunur yaz: 'FLAMİNGO KIZILAY PASTANESİ' → 'Flamingo Kızılay Pastanesi',
    'TUI MAGIC LİFE' → 'Tui Magic Life'; karışık yazılmış ad olduğu gibi kalır."""
    s = clean(s).strip(' ,;-–.')
    letters = [c for c in s if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return s

    def word(m):
        w = m.group(0)
        if w in _KEEP_UP or (len(w) == 2 and w.isupper() and w not in _IKI):
            return w   # kısaltma: AVM, BC
        if w.lower() in ('ve', 'ile', 'of', 'and'):
            return w.lower()
        if 'I' in w and not any(c in 'ÇĞİÖŞÜ' for c in w) and re.search(r'IC$', w):
            return w[:1] + w[1:].lower()   # Latin: MAGIC
        return _cap(w)
    return re.sub(r'[A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû]+', word, s)


def _id(*parts):
    return 'm' + hashlib.sha1('|'.join(norm(p or '') for p in parts).encode('utf-8')).hexdigest()[:8]


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def il_of(text):
    """Metindeki il adı (son geçen): 'Ataşehir/İstanbul' → İstanbul, 'Serik Antalya' → Antalya."""
    found = None
    for w in norm(text).split():
        if w in IL:
            found = IL[w]
    return found


def yer_of(text, il):
    """Adresten ilçe ve semt: 'Kızılay/ ANKARA' → ('Çankaya', 'Kızılay'); 'Abidinpaşa/Mamak/ANKARA' → ('Mamak', '')."""
    if not text:
        return '', ''
    ilce_n, semt_n = ILCE_N.get(il, {}), SEMT_N.get(il, {})
    words = norm(re.sub(r'\([^)]*\)', ' ', text)).split()
    ilce = semt = ''
    # önce "X/İl" kalıbı, sonra metindeki son ilçe ya da semt adı
    for m in re.finditer(r'([A-Za-zÇĞİÖŞÜçğıöşüâî.]+)\s*[/\\–-]\s*([A-Za-zÇĞİÖŞÜçğıöşüâî]+)', text):
        a, b = norm(m.group(1)), norm(m.group(2))
        if IL.get(b) == il or b in ilce_n:
            if a in ilce_n:
                ilce = ilce_n[a]
            elif a in semt_n:
                ilce, semt = semt_n[a]
            elif b in ilce_n:
                ilce = ilce_n[b]
    if not ilce:
        for w in words:
            if w in ilce_n:
                ilce = ilce_n[w]
            elif w in semt_n and not ilce:
                ilce, semt = semt_n[w]
    if not ilce and il and il not in ILCE:   # diğer şehirler: "Muratpaşa/Antalya" → Muratpaşa
        m = re.search(r'([A-Za-zÇĞİÖŞÜçğıöşüâî]+)\s*[/\\]\s*' + re.escape(il.split()[0][:4]), text, re.I)
        if m and norm(m.group(1)) not in IL and norm(m.group(1)) != 'merkez':
            ilce = _ad(m.group(1))
    return ilce, semt


def tel_yaz(disp, dig):
    """Telefonun görünen yazısı tek biçimde: '0555169 06 76' → '0555 169 06 76'; '444 1 254' olduğu gibi."""
    if len(dig) == 11 and dig.startswith('0'):
        return f'{dig[:4]} {dig[4:7]} {dig[7:9]} {dig[9:]}'
    return clean(disp)


def _tels(texts):
    out, seen = [], set()
    for t in texts:
        for disp, dig in _phones(t):
            if dig not in seen:
                seen.add(dig)
                out.append([tel_yaz(disp, dig), dig])
    return out


def _rec(**kw):
    r = {'ad': '', 'sube': '', 'il': '', 'ilce': '', 'semt': '', 'adres': '', 'tel': [], 'harita': '', 'll': None,
         'not': [], 'tam': False, 'tur': 'mekan', 'kurum': '', 'k': [], 'pg': set()}
    r.update(kw)
    return r


# ------------------------------------------------------------------ kaynaklar
def from_chd(mekan, kafe):
    out = []
    for v in mekan or []:
        zincir = norm(v.get('yer')) == 'cok subeli isletmeler'
        il = il_of(v.get('adres', '')) or 'İstanbul'
        ilce, semt = yer_of(v.get('adres', ''), il)
        if not ilce and not zincir and il == 'İstanbul':
            ilce = ILCE_N['İstanbul'].get(norm(v.get('yer')), '')
        sube = v.get('sube', '')
        if zincir and norm(sube) in ('tum subeleri', 'tum subeler', 'butun subeleri'):
            sube = ''
        out.append(_rec(ad=v['ad'], sube=sube, il=il, ilce=ilce, semt=semt, adres=v.get('adres', ''),
                        tel=[[tel_yaz(*t), t[1]] for t in v.get('tel', [])], harita=v.get('harita', ''),
                        tam=bool(v.get('tam')), tur='zincir' if zincir else 'mekan', kurum=v.get('kurum', ''),
                        k=['chd'], pg={'chd_mekan'}, **{'not': list(v.get('not', []))}))
    for v in kafe or []:
        yer = [x.strip() for x in re.split(r'\s*/\s*', v.get('yer', '')) if x.strip()]
        il = IL.get(norm(yer[0]), yer[0]) if yer else (il_of(v.get('adres', '')) or '')
        ilce, semt = yer_of(v.get('adres', ''), il)
        if len(yer) > 1:
            ilce = ilce or ILCE_N.get(il, {}).get(norm(yer[1]), yer[1])
        out.append(_rec(ad=v['ad'], sube=v.get('sube', ''), il=il, ilce=ilce, semt=semt, adres=v.get('adres', ''),
                        tel=[[tel_yaz(*t), t[1]] for t in v.get('tel', [])], harita=v.get('harita', ''), tam=bool(v.get('tam')),
                        tur='kafe', kurum=v.get('kurum', ''), k=['chd'], pg={'chd_kafe'}, **{'not': list(v.get('not', []))}))
    return out


_ANK_TAM = re.compile(r'\s*[-–]?\s*sadece\s+glutensiz\s+ürün\s+hizmeti\s+vermektedir\.?', re.I)


_BASKASI = re.compile(r'\b(?:yapan|ureten|olan)\b.*\burunleri\b')
_ADRES_NOT = re.compile(r'^(.{15,}?/ ?ANKARA)[ .]+(\S.{20,})$')   # adresle aynı satırda devam eden öğüt


def from_ank(mekan, otel):
    """Ankara listesi: ad büyük harfli ("CEMALİ CAFE -ANKARA"), ayrıntı satırları adres, telefon ve not karışık."""
    out = []
    for v, tur in [(x, 'mekan') for x in mekan or []] + [(x, 'otel') for x in otel or []]:
        name = clean(v.get('name', ''))
        # "Tamamen glutensiz üretim yapan Sevgi Fırınının ürünleri bulunmaktadır": tamamen glutensiz olan bu kafe değil
        tam = bool(_ANK_TAM.search(name)) or any(_TAM.search(norm(d)) and not _BASKASI.search(norm(d)) for d in v.get('details', []))
        name = _ANK_TAM.sub('', name)
        name = re.sub(r'\s*[-–]\s*(ANKARA|Ankara)\s*[-–]?\s*$', '', name).strip(' .-–')
        extra = ''
        m = re.search(r'\s*\(([^)]*)\)\s*(.*)$', name)
        if m:   # "OSKAR PASTANESİ (Oskarcoffeekitchen) sipariş üzerine hizmet veriyor"
            extra = clean((m.group(1) + ' · ' + m.group(2)).strip(' ·'))
            name = name[:m.start()].strip()
        adres, notes, tels, ad_bitti = [], [], [], False
        dets = [clean(re.sub(r'^\s*adres\s*:\s*', '', d, flags=re.I)) for d in v.get('details', [])]
        dets = [x for d in dets for x in ((_ADRES_NOT.match(d).groups() if _ADRES_NOT.match(d) and not _phones(d) else (d,)))]
        for i, d in enumerate(dets):
            ph = _phones(d)
            rest = re.sub(r'\b(?:tel|gsm|cep)\b\.?\s*:?', '', d, flags=re.I)
            for disp, _ in ph:
                rest = rest.replace(disp, ' ')
            rest = rest.strip(' -–/,;')
            if re.match(r'(?i)www\.|https?:', d):
                continue
            if ph and len(norm(rest)) <= 3:
                tels.append(d)
                ad_bitti = bool(adres)
            elif not ad_bitti and not ph and len(d) < 140 and (_ADRES_RX.search(d) or (tur == 'otel' and i == 0) or
                                                               (adres and len(d) < 40 and il_of(d))):
                adres.append(d)   # adres birkaç satıra bölünmüş olabilir: "1.Alacaatlı Mah." "3381.Cd No:59/6" "Çankaya …"
            else:
                notes.append(d)
                ad_bitti = ad_bitti or bool(adres)
                if ph:
                    tels.append(d)
        adres = ', '.join(adres)
        il = il_of(adres) or ('Ankara' if tur == 'mekan' else il_of(name))
        if not il and tur == 'otel':
            il = next((ILCE_IL[w] for w in norm(adres).split() if w in ILCE_IL), '')
        ilce, semt = yer_of(adres, il)
        if not ilce and il and il not in ILCE:
            ilce = next((ILCE_IL_D[w] for w in norm(adres + ' ' + name).split() if w in ILCE_IL and ILCE_IL[w] == il), '')
        zincir = not adres and any(re.search(r'(?i)şube|mağaza', d) for d in v.get('details', []))
        if tur == 'otel' and il:   # "MİRAGE PARK RESORT ANTALYA" → "Mirage Park Resort"
            name = re.sub(r'\s+' + re.escape(il.upper().replace('İ', 'İ')) + r'$', '', name) if name.isupper() else name
            name = re.sub(r'(?i)\s+' + re.escape(norm(il)) + r'$', '', name)
        notes = ([extra] if extra else []) + notes
        out.append(_rec(ad=_ad(name), il=il, ilce=ilce, semt=semt, adres=_ad(adres),
                        tel=_tels(tels), tam=tam, tur='zincir' if zincir else tur, k=['ank'], pg={'ank'}, **{'not': notes}))
    return out


def load_gn(path=GN_TSV):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding='utf-8') as f:
        lines = [x.rstrip('\n') for x in f if x.strip() and not x.startswith('#')]
    head = lines[0].split('\t')
    for x in lines[1:]:
        rows.append(dict(zip(head, (x.split('\t') + [''] * len(head))[:len(head)])))
    return rows


def from_gn(rows):
    out = []
    for r in rows:
        il = IL.get(norm(r['il']), r['il'])
        hedef = r.get('hedef', '')
        adres = hedef if re.search(r'\d', hedef) and (',' in hedef or '/' in hedef) else ''
        ilce, semt = yer_of(adres or hedef + ' ' + r['ad'], il)
        if not ilce:
            ilce, semt = yer_of(r['ad'], il)
        ll = None
        try:
            ll = [round(float(r['enlem']), 5), round(float(r['boylam']), 5)]
        except (KeyError, ValueError):
            pass
        if ll and il in MERKEZ and _km(ll, MERKEZ[il]) > 200:
            ll = None   # bağlantıdaki konum başka bir şehirde: yanlış bağlantı
        ad, sube = r['ad'], ''
        m = re.match(r'(.+?)\s+/\s+(.+)$', ad)   # "Yağcıoğlu / Florya Şubesi", "Foodie Patisserie / Kuşadası"
        if m:
            ad, sube = m.group(1), m.group(2)
        tur = 'otel' if re.search(r'(?i)\b(otel|hotel|pansiyon)\b', r['ad']) else 'mekan'
        out.append(_rec(ad=ad, sube=sube, il=il, ilce=ilce, semt=semt, adres=adres, tel=_tels([r.get('tel', '')]), ll=ll,
                        tur=tur, k=['gn'], pg={'gn'}))
    return out


# ------------------------------------------------------------------ birleştirme
def _base(r):
    """Karşılaştırma için ad: genel kelimeler, ilçe/semt adları ve şube kelimeleri atılır ("Mr. Dumpling Ataşehir" → "mr dumpling")."""
    yer = set(ILCE_N.get(r['il'], {})) | set(SEMT_N.get(r['il'], {})) | {norm(r['il'])}
    ws = [w for w in norm(r['ad']).split() if w not in _GENEL and w not in yer]
    return ' '.join(ws) or norm(r['ad'])


def _same(a, b):
    if a['il'] != b['il'] or a['pg'] & b['pg'] or 'zincir' in (a['tur'], b['tur']):
        return False   # aynı sayfanın satırları birleşmez (zincirin şubeleri); ÇHD'nin iki sayfası birleşebilir
    ba, bb = _base(a), _base(b)
    ta, tb = set(ba.split()), set(bb.split())
    tel = {t[1] for t in a['tel']} & {t[1] for t in b['tel']}
    if tel and (ta & tb or (a['ilce'] and a['ilce'] == b['ilce'])):
        return True   # aynı telefon: ad ortak ya da aynı ilçe ("Glutensiz.com" = "Glutensiz Gurme Maltepe")
    if ba == bb and len(ba) >= 4:
        return not (a['ilce'] and b['ilce'] and a['ilce'] != b['ilce'])
    return False


def _merge(a, b):
    if _base(a) != _base(b) and not (set(_base(a).split()) & set(_base(b).split())):
        a['adlar'] = a.get('adlar', []) + [b['ad']]   # öteki listedeki adı: aramada bulunur, kartta yazar
    for f in ('sube', 'ilce', 'semt', 'adres', 'harita', 'kurum'):
        if not a[f] and b[f]:
            a[f] = b[f]
    if len(b['adres']) > len(a['adres']) and 'gn' not in b['k']:
        a['adres'] = b['adres']
    a['ll'] = a['ll'] or b['ll']
    seen = {t[1] for t in a['tel']}
    a['tel'] += [t for t in b['tel'] if t[1] not in seen]
    a['not'] += [n for n in b['not'] if norm(n) not in {norm(x) for x in a['not']}]
    a['tam'] = a['tam'] or b['tam']
    a['k'] = sorted(set(a['k']) | set(b['k']), key=['chd', 'ank', 'gn'].index)
    a['pg'] |= b['pg']
    if a['tur'] == 'mekan' and b['tur'] in ('kafe', 'otel'):
        a['tur'] = b['tur']
    return a


def build_venues(extras, gn_rows=None):
    """extras (Ankara ve ÇHD ayrıştırmasının mekân bölümleri) → birleşik mekân listesi."""
    vs = from_chd(extras.get('chd_mekan'), extras.get('chd_kafe')) + \
        from_ank(extras.get('mekan'), extras.get('otel')) + from_gn(load_gn() if gn_rows is None else gn_rows)
    out = []
    for v in vs:
        twin = next((o for o in out if _same(o, v)), None)
        if twin:
            _merge(twin, v)
        else:
            out.append(v)
    # adresi yazılmamış mekân: konumu bilinen en yakın mekânın ilçesi (1,2 km içinde)
    for v in out:
        if v['il'] in ILCE and not v['ilce'] and v['ll']:
            near = [(_km(v['ll'], o['ll']), o['ilce']) for o in out if o is not v and o['il'] == v['il'] and o['ll'] and o['ilce']]
            near = [x for x in near if x[0] <= 1.2]
            if near:
                v['ilce'] = min(near)[1]
    for v in out:
        v['ad'] = clean(v['ad'])
        if v['ad'] == v['ad'].lower():   # "file market" → "File Market"
            v['ad'] = ' '.join(tr_title(w) for w in v['ad'].split())
        v.pop('pg')
        v['id'] = _id(v['il'], v['ad'], v['sube'], v['ilce'], v['tel'][0][1] if v['tel'] else '')
        if not v['ll']:
            v.pop('ll')
        for f in ('sube', 'semt', 'adres', 'harita', 'kurum', 'ilce'):
            if not v[f]:
                v.pop(f)
        if not v['not']:
            v.pop('not')
        if not v['tel']:
            v.pop('tel')
        if not v['tam']:
            v.pop('tam')
    out.sort(key=lambda v: (v['il'] != 'İstanbul', norm(v['il']), norm(v.get('ilce', 'zzz')), norm(v['ad'])))
    return out


# ------------------------------------------------------------------ kalıcı numara
def assign_numbers(vs, prev):
    """Kalıcı mekân numarası 'n' (notlar 'm|<n>' anahtarıyla bu numaraya bağlanır). Önceki derlemedeki aynı mekânın
    numarası korunur: aynı kimlik; olmazsa aynı il, ad, şube ve ilçe; olmazsa aynı ilde aynı telefon ve ortak ad.
    Kalanlara yeni numara verilir; numaralar hiçbir zaman yeniden kullanılmaz (son_m)."""
    old = [p for p in ((prev or {}).get('extras') or {}).get('mekanlar', []) if isinstance(p.get('n'), int)]
    son = max([int((prev or {}).get('son_m') or 0)] + [p['n'] for p in old])
    used = set()
    key = lambda v: (v.get('il'), norm(v.get('ad')), norm(v.get('sube', '')), v.get('ilce', ''))
    by_id, by_key, by_tel = {}, {}, {}
    for p in old:
        by_id.setdefault(p.get('id'), p)
        by_key.setdefault(key(p), p)
        for t in p.get('tel', []):
            by_tel.setdefault((p.get('il'), t[1]), []).append(p)

    def take(v, p):
        if p is not None and p['n'] not in used:
            v['n'] = p['n']
            used.add(p['n'])
            return True
        return False
    rest = [v for v in vs if not take(v, by_id.get(v['id']))]
    rest = [v for v in rest if not take(v, by_key.get(key(v)))]
    later = []
    for v in rest:
        bv = set(_base(v).split())
        c = next((p for t in v.get('tel', []) for p in by_tel.get((v['il'], t[1]), [])
                  if p['n'] not in used and bv & set(_base(p).split())), None)
        if not take(v, c):
            later.append(v)
    for v in later:
        son += 1
        v['n'] = son
    return son
