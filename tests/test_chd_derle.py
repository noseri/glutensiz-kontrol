#!/usr/bin/env python3
"""Çölyak Hastaları Derneği (ÇHD) listesinin derlenmesi: python3 tests/test_chd_derle.py

- Google Sites sayfası sade HTML'e çevriliyor (fetch.py), satırlar doğru türde ayrışıyor (uyarı, koşullu, not, ürün).
- Sayfa yapısı: marka blokları (kalın başlık, numaralı firma listesi, madde işaretleri), satır sonundaki marka,
  uyarıdan sonra biten blok, "X üretimi Y", alt marka; kategori satırın kendi ürün adından.
- Mekân ve belediye kafesi sayfaları alanlarına ayrılıyor.
- ÇHD eklenince İstanbul/Ankara satırları ve grupların kararı birebir aynı kalıyor (bilgi amaçlı).
- Çelişki: ÇHD'nin "gluten içerir" dediği ürünü onaylayan satır işaretleniyor; şartlı satır işaretlenmiyor.
- Haftalık güncelleme: ÇHD içeriği aynıysa tarihi korunuyor, ÇHD alınamazsa "son kontrol" durmuyor.
"""
import copy, importlib.util, json, os, re, subprocess, sys, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, 'scripts'))
from derle.chd import _classify, chd_rows, neg_kind, parse_chd_ilac, parse_chd_list, parse_chd_venues, strip_marker   # noqa: E402
from derle.metin import norm   # noqa: E402
import fetch   # noqa: E402
spec = importlib.util.spec_from_file_location('gk', os.path.join(KOK, 'scripts', 'pipeline.py'))
gk = importlib.util.module_from_spec(spec); spec.loader.exec_module(gk)
from derle import cikti   # noqa: E402
ok = bad = 0
def check(n, c, i=''):
    global ok, bad
    if c: ok += 1; print('  ✓', n)
    else: bad += 1; print('  ✗', n, i)
def page(html, key='chd_x'):
    return {'id': key, 'link': 'https://ornek/' + key, 'modified': '2026-12-04T10:00:00', 'title': {'rendered': key},
            'content': {'rendered': html}}

# ---- Google Sites → sade HTML
gs = '''<html><body><header>Site başlığı</header><nav><a href="/x">Menü</a></nav>
<section><p><span style="font-weight: 700; color: #ff0000; text-decoration: underline;">ACI BADEM KURABİYESİ</span></p>
<p><span style="font-weight:700">ZEMAK </span><span style="font-weight:400">Kajun Baharatı</span><br><span>ikinci satır</span></p>
<p><a href="https://www.google.com/url?q=https%3A%2F%2Fshare.google%2FAbc&amp;sa=D"><span>Harita</span></a> Tel: 0212</p>
<ul><li><p><span>Liste öğesi</span></p></li></ul></section>
<section><p>SOSYAL MEDYADA BİZİ TAKİP EDİN</p><p>Kemankeş Kara Mustafa Paşa Mh.</p></section></body></html>'''
out = fetch.gsite_content(gs)
check('Google Sites: başlık kırmızı/altı çizili sınıfıyla, kalın kısım <strong>', '<p class="r u"><strong>ACI BADEM KURABİYESİ</strong></p>' in out, out)
check('Google Sites: baştaki kalın marka ve <br> korunuyor', '<p><strong>ZEMAK </strong>Kajun Baharatı<br>ikinci satır</p>' in out, out)
check('Google Sites: yönlendirme bağlantısı açılıyor', '<a href="https://share.google/Abc">Harita</a>' in out, out)
check('Google Sites: üst bilgi, menü ve alt bilgi alınmıyor', 'Site başlığı' not in out and 'Menü' not in out and 'SOSYAL' not in out, out)
check('Google Sites: iç içe blokta yalnız içteki satır', out.count('Liste öğesi') == 1, out)
r = chd_rows(out)
check('satırlar: kalın oran ve baştaki kalın kısım', r[1]['lead'] == 'ZEMAK' and 0.2 < r[1]['bold'] < 0.6 and r[2]['text'] == 'ikinci satır', r[:3])

# ---- satır türü
for t, beklenen in [('TAT Barbunya Pilaki (GLUTEN içerir)', 'warn'), ("M&M's CRISPY 36G Gluten içerir", 'warn'),
                    ('PARTY CİPSLER ARTIK GLUTEN İÇERİYOR SAKIN YEMEYİN', 'warn'), ('Soya sosu (Glutenli)', 'warn'),
                    ('Altınkılıç Kefir(Sadece kayısı keten tohumlu kefirli yoğurtta gluten var.)', None),
                    ('Nuri Toplar sade kahveleri glutensizdir - Dikkat Sütlü kahveleri gluten içerir', 'read'),
                    ('Haribo ( üzerini okuyun ) jelly Chocs lerde iz miktarda gluten içerebilir yazar', 'read'),
                    ('Snickers Bar 50G Glutensiz', None), ('Başyazıcı sucuk gluten içermez', None)]:
    check(f'tür: "{t[:42]}" → {beklenen}', neg_kind(t) == beklenen, neg_kind(t))
check('sıra numarası ve madde işareti atılıyor', [strip_marker(x) for x in ('1-Balaban Boza', '12. Activia', '• Kinder Joy', '*Afia Pekmez', '21 Gönenli süt', '0/0 100 Meyve')] ==
      ['Balaban Boza', 'Activia', 'Kinder Joy', 'Afia Pekmez', 'Gönenli süt', '0/0 100 Meyve'])

yiyecek = page('\n'.join([
    '<p><strong>GLUTENSİZ FİRMA ONAYLI YİYECEKLER</strong></p>',
    '<p class="r u"><strong>ÇİKOLATALAR</strong></p>',
    '<p><strong>KİNDER CHOCOLATE</strong></p>', '<p>• Kinder Surprise</p>',
    '<p class="r"><strong>KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:</strong></p>', '<p class="r"><strong>• Kinder Bueno</strong></p>',
    '<p class="r"><strong>NOT: KİNDER İN BU ÜRÜNLERİ DIŞINDAKİLER SERBEST</strong></p>',
    '<p><strong>ZEMAK</strong> Bitter Çikolata</p>', '<p>1-Fıstıklı Tablet</p>',
    '<p class="r u"><strong>KONSERVELER:</strong></p>', '<p class="r"><strong>TAT Barbunya Pilaki (GLUTEN içerir)</strong></p>',
    '<p>TURŞU : Bütün turşular serbest</p>', '<p>Fotoğraf açıklaması yok.</p>']))
ls = parse_chd_list(yiyecek, True)
by = {l['text']: l for l in ls}
check('yiyecek: başlıktan önceki tanıtım satırları alınmıyor', 'GLUTENSİZ FİRMA ONAYLI YİYECEKLER' not in by)
check('yiyecek: kırmızı-altı çizili başlık kategori oluyor', by['Kinder Surprise']['cat'] == 'cikolata' and by['TAT Barbunya Pilaki (GLUTEN içerir)']['cat'] == 'konserve')
check('yiyecek: kırmızı "GLUTEN İÇEREN" başlığı ve altındaki kırmızı madde uyarı', by['KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:']['kind'] == 'warn' and by['Kinder Bueno']['kind'] == 'warn')
kn = by.get('KİNDER İN BU ÜRÜNLERİ DIŞINDAKİLER SERBEST', {})
check('yiyecek: "NOT: ... DIŞINDAKİLER SERBEST" uyarı bloğunu bitiriyor; markalı satır, "NOT:" atılıyor', kn.get('kind') is None and kn.get('bk') == 'kinder'
      and by['ZEMAK Bitter Çikolata']['kind'] is None, kn)
check('yiyecek: baştaki kalın marka adı bağlam oluyor', by['ZEMAK Bitter Çikolata']['ctx'] == 'zemak' and by['Fıstıklı Tablet']['ctx'] == 'zemak')
check('yiyecek: tek başına kırmızı "(GLUTEN içerir)" satırı uyarı', by['TAT Barbunya Pilaki (GLUTEN içerir)']['kind'] == 'warn')
check('yiyecek: büyük harfli ad + küçük harfli ürün → marka yalnız ad ("TAT")', by['TAT Barbunya Pilaki (GLUTEN içerir)']['bk'] == 'tat', by['TAT Barbunya Pilaki (GLUTEN içerir)'].get('bk'))
check('yiyecek: satır içi ara başlık ("TURŞU : ...") kategori + not', by.get('Bütün turşular serbest', {}).get('cat') == 'tursu' and by['Bütün turşular serbest']['kind'] == 'note')
check('yiyecek: fotoğraf açıklaması gibi gürültü alınmıyor', not any('Fotoğraf' in t for t in by))

icecek = page('\n'.join(['<p><strong>FİRMA ONAYLI GLUTENSİZ İÇECEKLER</strong></p>', '<p>KAHVE:</p>', '<p>1.Cezbeli Türk Kahvesi</p>',
                         '<p>MEYVE SULARi :</p>', '<p>4.Dimes 7/24 karışık meyve suyu gluten içerir</p>', '<p>BÜTÜN UHT SÜTLER SERBEST BURDA İSMİ YOKSA BİLE</p>']))
ls = parse_chd_list(icecek, False)
by = {l['text']: l for l in ls}
check('içecek: biçimsiz başlıklar ("KAHVE:") kategori', by['Cezbeli Türk Kahvesi']['cat'] == 'kahve' and by['Dimes 7/24 karışık meyve suyu gluten içerir']['cat'] == 'meyve-suyu')
check('içecek: "gluten içerir" satırı uyarı, genel "hepsi serbest" notu not', by['Dimes 7/24 karışık meyve suyu gluten içerir']['kind'] == 'warn' and by['BÜTÜN UHT SÜTLER SERBEST BURDA İSMİ YOKSA BİLE']['kind'] == 'note')
# ---- sayfa yapısı: bloklar, markalar, kategoriler (gerçek sayfadaki kalıplarla)
yapi = page('\n'.join([
    '<p><strong>GLUTENSİZ FİRMA ONAYLI YİYECEKLER</strong></p>',
    '<p class="r u"><strong>SOSLAR</strong></p>',
    '<p><strong>KOZA GIDA ÜRÜNLERİ</strong></p>',
    '<p>1-BEYAZ ÇİKOLATA SOS 2 LT X 3 ADET</p>', '<p>2-DIJON HARDALI 210 Gr. X 12 Ad.</p>', '<p>3-RENDE MOZARELLA 2 KG X 6 PK</p>',
    '<p>4-15 cm MISIRLI TORTİLLA EKMEĞİ 60 Ad.</p>',
    '<p>TAT Pastavilla Bahçe Sos (GLUTEN içerir)</p>', '<p>Limon sosu Glutensiz</p>',
    '<p class="r u"><strong>ŞEKERLEMELER</strong></p>',
    '<p><strong>HACI ŞERİF</strong></p>', '<p>*Fıstıklı lokum</p>', '<p>*Bademli lokum</p>',
    '<p>1-Antep fıstıklı krokan(pike) TEMPO</p>',
    '<p><strong>EVLİYA</strong></p>', '<p>Evliya akide şekeri</p>', '<p class="r">Evliya buğdaylı lokum gluten içerir</p>', '<p>Kuzeyli helva</p>',
    '<p class="r u"><strong>SALÇALAR</strong></p>',
    '<p><strong>TAT ÜRÜNLERİ</strong></p>', '<p>TATLI BİBER SALÇASI- ACI- BİBER SALÇASI-KETÇAP-MAYONEZ-DOMATES PÜRESİ</p>',
    '<p class="r u"><strong>MAYA</strong></p>', '<p>Mauri üretimi Efsane hamur mayası</p>']))
core = {'names': {'pastavilla': 'Pastavilla', 'tat': 'Tat', 'efsane': 'Efsane'}, 'count': {'pastavilla': 2, 'tat': 5, 'efsane': 1},
        'cats': {}}
ls = parse_chd_list(yapi, True, core)
by = {l['text']: l for l in ls}
koza = [l for l in ls if l['bk'] == 'kozagida']
check('yapı: numaralı firma listesinin bütün satırları başlıktaki markada', len(koza) == 4 and koza[0]['bdisp'] == 'Koza Gıda', [l['text'] for l in koza])
check('yapı: firma listesinde kategori her ürünün kendi adından (çikolata sosu, hardal, peynir, tortilla)',
      [l['cat'] for l in koza] == ['cikolata-sosu', 'hardal', 'peynir', 'lavas'], [l['cat'] for l in koza])
p = by['TAT Pastavilla Bahçe Sos (GLUTEN içerir)']
check('yapı: üretici + İstanbul/Ankara markası → o marka; genel başlık altında belirli tür (makarna sosu)',
      p['bk'] == 'pastavilla' and p['cat'] == 'makarna-sosu' and p['kind'] == 'warn', p)
check('yapı: ürün başka kategorideyse sayfa başlığı yerine firma başlığı görünüyor (yoksa başlık yok)',
      koza[2]['h'] == 'KOZA GIDA ÜRÜNLERİ' and p['h'] == '' and by['Fıstıklı lokum']['h'] == 'HACI ŞERİF', (koza[2]['h'], p['h'], by['Fıstıklı lokum']['h']))
check('yapı: markasız satırın türü de belirli ("Limon sosu" → limon sosu)', by['Limon sosu Glutensiz']['cat'] == 'limon-sosu' and not by['Limon sosu Glutensiz']['bk'])
check('yapı: kalın marka başlığının altındaki maddeler o markada', by['Fıstıklı lokum']['bk'] == by['Bademli lokum']['bk'] == 'haciserif')
check('yapı: satır sonundaki büyük harfli marka ("... TEMPO")', by['Antep fıstıklı krokan(pike) TEMPO']['bk'] == 'tempo')
check('yapı: kırmızı uyarıdan sonraki yeni ad bloğu bitiriyor', by['Evliya buğdaylı lokum gluten içerir']['kind'] == 'warn'
      and by['Kuzeyli helva']['bk'] != 'evliya' and by['Evliya akide şekeri']['cat'] == 'sekerleme', by['Kuzeyli helva'].get('bk'))
tat = [l for l in ls if l['bk'] == 'tat']
check('yapı: tireyle sıralanmış firma ürünleri ayrı satır, her biri kendi kategorisinde',
      [l['text'] for l in tat] == ['TATLI BİBER SALÇASI', 'ACI BİBER SALÇASI', 'KETÇAP', 'MAYONEZ', 'DOMATES PÜRESİ']
      and [l['cat'] for l in tat] == ['salca', 'salca', 'ketcap', 'mayonez', 'domates'], [(l['text'], l['cat']) for l in tat])
check('yapı: "X üretimi Y" → Y markası', by['Mauri üretimi Efsane hamur mayası']['bk'] == 'efsane')
for t, c in [('Dijon hardalı', 'hardal'), ('Peynirli poğaça', None), ('Pastavilla Bahçe Sos', 'makarna-sosu'), ('Bitter çikolata', 'cikolata')]:
    check(f'ürün türü: "{t}" → {c}', _classify(norm(t), first=True)[0] == c, _classify(norm(t), first=True))

il = parse_chd_ilac(page('<p><strong> MOBİL CİHAZLARDA ARAMA YAPMAK İÇİN </strong></p>\n<p>PAROL 500 MG 20 TABLET(8699717010109)</p>'))
check('ilaç: satır barkoduyla aynen, tanıtım alınmıyor', [l['text'] for l in il] == ['PAROL 500 MG 20 TABLET(8699717010109)'] and il[0]['domain'] == 'ilac')

# ---- mekânlar
kafe = parse_chd_venues(page('\n'.join([
    '<p><strong>YEREL YÖNETİMLERCE FAALİYETE GEÇİRİLEN GLUTENSİZ TESİSLER</strong></p>',
    '<h2>KÜTAHYA</h2>', '<p>BÜYÜKŞEHİR BELEDİYESİ</p>', '<h2>GLUTENSİZ CAFE</h2>', '<h2>&amp; RESTAURANT</h2>',
    '<p class="u"><a href="https://share.google/ektx">G. Kemal, Cumhuriyet Cd. No:46, 43100 Kütahya Merkez/Kütahya</a></p>',
    '<h2>SAMSUN</h2>', '<p>BÜYÜKŞEHİR BELEDİYESİ</p>', '<h2>GLUTENSİZ CAFE</h2>', '<p class="u">Hançerli, Ticaret Borsası, 55020 İlkadım/Samsun</p>',
    '<p class="u"><a href="https://www.google.com/search?q=x">0531 462 75 28</a></p>'])), 'kafe')
check('kafe: il, belediye, birleşen ad, harita', len(kafe) == 2 and kafe[0]['ad'] == 'Glutensiz Cafe & Restaurant' and kafe[0]['yer'] == 'Kütahya'
      and kafe[0]['kurum'] == 'Büyükşehir Belediyesi' and kafe[0]['harita'] == 'https://share.google/ektx', kafe[:1])
check('kafe: bağlantısız adres (posta kodu) ve arama bağlantısındaki telefon', kafe[1]['adres'].startswith('Hançerli') and kafe[1]['tel'] == [['0531 462 75 28', '05314627528']] and not kafe[1]['harita'], kafe[1])
mekan = parse_chd_venues(page('\n'.join([
    '<h1>MALTEPE</h1>', '<h2>GLUTENSİZ.COM</h2>', '<p class="u"><a href="https://share.google/9i">İdealtepe Mh.Dik sk. No:1/7 (1B)</a></p>',
    '<p class="u">0 <a href="https://www.google.com/search?q=y">216 305 83 63</a></p>', '<p>Sadece glutensiz urunler</p>',
    '<h1>BAĞCILAR</h1>', '<h2>SİVAS EVİ</h2>', '<h2>MUHSİN YAZICIOĞLU KONAĞI</h2>', '<p>Glutensiz sivas köftesi</p>',
    '<h1>EYÜPSULTAN</h1>', '<h2>KASAP DÖNER</h2>', '<p>VİALAND AVM</p>', '<p class="u"><a href="https://share.google/k">Yeşilpınar, Şht. Metin Kaya Sk. No: 11, 34065 Eyüpsultan/İstanbul</a></p>'])), 'mekan')
m = {v['ad']: v for v in mekan}
check('mekân: ilçe, ad (".com" küçük), telefon (bölünmüş satır), "tamamen glutensiz"', m['Glutensiz.com']['yer'] == 'Maltepe' and m['Glutensiz.com']['tel'] == [['0 216 305 83 63', '02163058363']]
      and m['Glutensiz.com']['tam'], m.get('Glutensiz.com'))
check('mekân: art arda iki başlık tek ad', 'Sivas Evi · Muhsin Yazıcıoğlu Konağı' in m, list(m))
check('mekân: şube adı adresten ayrı', m['Kasap Döner']['sube'] == 'Vialand AVM' and m['Kasap Döner']['adres'].startswith('Yeşilpınar'), m['Kasap Döner'])

# ---- derleme: ÇHD bilgi amaçlı, iki listeye dokunmuyor
pages = json.load(open(os.path.join(KOK, 'raw', 'pages.json'), encoding='utf-8'))
if all(k in pages for k in cikti.CHD_KEYS):
    yalin = {k: v for k, v in pages.items() if not k.startswith('chd_')}
    a, _ = gk.build(copy.deepcopy(yalin))
    b, _ = gk.build(copy.deepcopy(pages))
    n = len(a['lines'])
    check('ÇHD eklenince İstanbul/Ankara satırları birebir aynı (çelişki işareti hariç)',
          all(x == {k: v for k, v in y.items() if k != 'x'} for x, y in zip(a['lines'], b['lines'][:n])) and all(l['s'] == 'chd' for l in b['lines'][n:]))
    ga = {(g['b'], g['c']): g['st'] for g in a['groups']}
    check('grupların kararı aynı; yalnız ÇHD\'de olan grup "chd"', all(g['st'] == ga[(g['b'], g['c'])] for g in b['groups'] if (g['b'], g['c']) in ga)
          and all(g['st'] == 'chd' for g in b['groups'] if (g['b'], g['c']) not in ga))
    check('İstanbul/Ankara marka adları değişmiyor', all(b['brands'][k] == v for k, v in a['brands'].items()))
    check('kaynaklarda ÇHD bilgi olarak, beş sayfasıyla', b['sources']['chd'].get('bilgi') == 1 and len(b['sources']['chd']['pages']) == 5)
    vs = b['extras'].get('mekanlar', [])
    check('mekânlar tek listede derlendi (dernekler + Glutensiz Nokta)', len(vs) >= 150 and {'chd', 'ank', 'gn'} <= {k for v in vs for k in v['k']}
          and 'gn' in b['sources'], len(vs))
    # ÇHD "gluten içerir" ↔ iki listenin onayı iki yönlüdür; ters çelişki (iki liste hariç tutuyor, ÇHD onaylıyor) yalnız ÇHD satırındadır
    ters = [l for l in b['lines'] if l.get('x') and l['s'] == 'chd' and l['k'] == 'ok']
    check('her çelişki iki yönlü (ters çelişki hariç)', all(any(l['i'] in b['lines'][x].get('x', []) for x in l['x']) for l in b['lines'] if l.get('x') and l not in ters))
    check('ters çelişkinin karşısında İstanbul ya da Ankara satırı var', all(b['lines'][x]['s'] in ('ist', 'ank') for l in ters for x in l['x']))
    # yeni eklenen kaynak "bu hafta değişenler"e yazılmaz
    ch = cikti.diff_changes(b, a)
    check('ilk kez eklenen ÇHD satırları değişiklik sayılmıyor', not ch or not any(x['s'] == 'chd' for x in ch[0]['added']))

# ---- çelişki kuralı (yapay satırlarla; gerçek liste haftadan haftaya değişebilir)
def S(i, src, t, kind, brand, cat='meyve-suyu', caution=False):
    return {'id': i, 'src': src, 'text': t, 'n': norm(t), 'kind': kind, 'brand': brand, 'domain': 'gida', 'cat': cat, 'caution': caution}
core = [S(0, 'ank', 'Dimes', 'ok', 'dimes'), S(1, 'ist', 'Tat Konserveleri (barbunya pilaki hariç)', 'ok', 'tat', 'konserve', True),
        S(2, 'ist', 'Kinder Chocolate', 'ok', 'kinder', 'cikolata'), S(3, 'ist', 'Mabel', 'ok', 'mabel', 'cikolata'),
        S(4, 'ist', '73048 kodlu draje', 'warn', 'mabel', 'cikolata')]
chd = [S(10, 'chd', 'Dimes 7/24 karışık meyve suyu gluten içerir', 'warn', 'dimes'), S(11, 'chd', 'TAT Barbunya Pilaki (GLUTEN içerir)', 'warn', 'tat', 'konserve'),
       S(12, 'chd', 'Kinder Bueno', 'warn', 'kinder', 'cikolata'), S(13, 'chd', '73049 Kodlu Buğday draje sütlü', 'warn', 'mabel', 'cikolata'),
       S(14, 'chd', 'KİNDER GLUTEN İÇEREN ÜRÜNLERİMİZ:', 'warn', 'kinder', 'cikolata')]
cikti.find_conflicts(core, chd)
check('çelişki: marka geneli onay ("Dimes") ↔ ürün uyarısı', core[0].get('cx') == [10] and chd[0].get('cx') == [0])
check('çelişki değil: iki listedeki satır ürünü zaten hariç tutuyor', not core[1].get('cx'))
check('çelişki değil: başka ürün ("Kinder Chocolate" ↔ "Kinder Bueno")', not core[2].get('cx'))
check('çelişki değil: aynı liste o markanın kendi uyarısını yazıyor (Mabel)', not core[3].get('cx'))
check('çelişki değil: yalnızca başlık satırı', not chd[4].get('cx'))

# ---- günlük güncelleme: ÇHD içeriği aynıysa tarih korunur; ÇHD alınamazsa "son kontrol" durmaz; ÇHD bozulursa her gün boşuna yayın yapılmaz
if all(k in pages for k in cikti.CHD_KEYS):
    with tempfile.TemporaryDirectory() as t:
        ist = {k: pages[k] for k in ('ist_gida', 'ist_ilac', 'ist_kozmetik', 'ist_takviye')}
        json.dump(ist, open(os.path.join(t, 'ist.json'), 'w'), ensure_ascii=False)
        json.dump(pages['ank'], open(os.path.join(t, 'ank.json'), 'w'), ensure_ascii=False)
        taze = {k: [dict(pages[k][0], modified='2030-01-01T09:00:00')] for k in cikti.CHD_KEYS}   # Google Sites: her çekişte bugünün tarihi
        json.dump(taze, open(os.path.join(t, 'chd.json'), 'w'), ensure_ascii=False)
        json.dump(pages, open(os.path.join(t, 'pages.json'), 'w'), ensure_ascii=False)
        veri = os.path.join(KOK, 'site', 'data.json')
        def calistir(*ek, o=None, **ort):
            o = o or os.path.join(t, 'out' + str(len(ek)))
            subprocess.run([sys.executable, '-I', os.path.join(KOK, 'scripts', 'update.py'), os.path.join(t, 'ank.json'), os.path.join(t, 'ist.json'),
                            os.path.join(t, 'pages.json'), veri, os.path.join(KOK, 'scripts', 'pipeline.py'), o, *ek], check=True, capture_output=True, env=dict(os.environ, **ort))
            return json.load(open(os.path.join(o, 'summary.json')))
        s1 = calistir(os.path.join(t, 'chd.json'))
        check('güncelleme: ÇHD içeriği aynı → değişiklik yok, tarihi korunuyor', s1['action'] == 'checked_only' and not s1['sources']['chd_gida']['changed']
              and s1['sources']['chd_gida']['modified'] == pages['chd_gida'][0]['modified'][:10], s1['sources']['chd_gida'])
        s2 = calistir()
        check('güncelleme: ÇHD alınamadı → yine "son kontrol" ilerliyor, bilgi olarak raporlanıyor', s2['action'] == 'checked_only' and not s2['missing']
              and set(s2['missing_bilgi']) == set(cikti.CHD_KEYS), s2.get('missing_bilgi'))
        bozuk = {k: [dict(p[0], content={'rendered': '<p>' + 'sayfa düzeni değişti ' * 9000 + '</p>'} if k in ('chd_gida', 'chd_icecek') else p[0]['content'])] for k, p in taze.items()}
        json.dump(bozuk, open(os.path.join(t, 'chd3.json'), 'w'), ensure_ascii=False); o3 = os.path.join(t, 'out3')
        s3 = calistir(os.path.join(t, 'chd3.json'), o=o3)
        d3, d0 = (json.load(open(y, encoding='utf-8')) for y in (os.path.join(o3, 'data.json'), veri))
        check('güncelleme: ÇHD sayfası okunamaz hâle gelirse önceki liste kalır, sayfa boşuna yeniden yayınlanmaz, son kontrol ilerler', s3['action'] == 'checked_only' and '%40' in s3.get('chd_note', '')
              and (d3['generated'], d3['lines'], d3['changes']) == (d0['generated'], d0['lines'], d0['changes']) and d3['checked'] > d0['checked'], (s3['action'], s3.get('chd_note')))
        gida = [dict(pages['ist_gida'][0], modified='2030-01-01T09:00:00', content={'rendered': bozuk['chd_gida'][0]['content']['rendered']})]
        json.dump(dict(ist, ist_gida=gida), open(os.path.join(t, 'ist.json'), 'w'), ensure_ascii=False)
        s4 = calistir(os.path.join(t, 'chd.json'), o=os.path.join(t, 'out4'))
        check('güncelleme: karar veren listenin yalnız gıda sayfası okunamazsa da yayınlanmaz', s4['action'] == 'abort' and 'ist (' in s4['reason'] and not os.path.exists(os.path.join(t, 'out4', 'data.json')), s4.get('reason'))
        s5 = calistir(os.path.join(t, 'chd.json'), o=os.path.join(t, 'out5'), GK_ONAY='true')
        check('güncelleme: durdurulan değişiklik elle onaylanınca yayınlanır', s5['action'] == 'publish' and s5['removed'] + s5['changed'] > 0, (s5['action'], s5.get('removed')))
        def ist_ile(anahtar, icerik, ad):   # İstanbul'un bir sayfası değişmiş; sayfa bugün o bölümü taşımıyorsa deneme atlanır
            json.dump(dict(ist, **{anahtar: [dict(pages[anahtar][0], modified='2030-01-01T09:00:00', content={'rendered': icerik})]}), open(os.path.join(t, 'ist.json'), 'w'), ensure_ascii=False)
            return calistir(os.path.join(t, 'chd.json'), o=os.path.join(t, ad))
        dom = {c['id']: c['d'] for c in d0['cats']}
        if sum(l['s'] == 'ist' and l['k'] == 'ok' and dom[l['c']] == 'takviye' for l in d0['lines']) >= 30:
            s6 = ist_ile('ist_takviye', '<p>Değerli üyelerimiz, sayfamız yenilenmektedir; güncel listemiz yakında yayınlanacaktır.</p>' * 40, 'out6')
            check('güncelleme: küçük bir sayfanın yerine duyuru konursa da yayınlanmaz', s6['action'] == 'abort', (s6['action'], s6.get('removed')))
        h = pages['ist_kozmetik'][0]['content']['rendered']; m = re.search(r'<h\d[^>]*>[^<]*Okuyacağımız[^<]*</h\d>', h)
        okunacak = {cikti.norm(l['t']) for l in d0['lines'] if l['s'] == 'ist' and l['k'] == 'read' and dom[l['c']] == 'kozmetik'} - {cikti.norm(l['t']) for l in d0['lines'] if l['s'] == 'ist' and l['k'] == 'ok'}
        if m and len(okunacak) >= 5:
            s7 = ist_ile('ist_kozmetik', h.replace(m.group(0), '<p>Unilever markaları</p>'), 'out7')
            check('güncelleme: "etiketi okunacak" bölümünün başlığı tanınmaz hâle gelirse altındakiler onaylı diye yayınlanmaz', s7['action'] == 'abort' and 'onaylı göründü' in s7['reason'], (s7['action'], s7.get('reason')))
            s8 = ist_ile('ist_kozmetik', h.replace(m.group(0), '<p>' + re.sub('<[^>]+>', '', m.group(0)) + '</p>'), 'out8')
            check('güncelleme: aynı başlık düz paragraf olarak yazılırsa hiçbir şey değişmiş sayılmaz', s8['action'] == 'publish' and s8['added'] + s8['removed'] + s8['changed'] == 0, s8)
        subprocess.run([sys.executable, '-I', os.path.join(KOK, 'scripts', 'report.py'), o3, 'https://ornek/', '0'], check=True, capture_output=True)
        r3 = [open(os.path.join(o3, f), encoding='utf-8').read() for f in ('kind.txt', 'issue_title.txt', 'issue.md')]
        check('güncelleme: ... ve bu durum GitHub bildirimine yazılır', r3[0] == 'supheli' and 'Çölyak Hastaları' in r3[1] and '%40' in r3[2], r3)
# ---- mekânlar: iki derneğin mekân bölümleri ve Glutensiz Nokta tek listede
from derle.mekan import build_venues, tel_yaz, yer_of   # noqa: E402
V = lambda **k: dict({'ad': '', 'yer': '', 'kurum': '', 'sube': '', 'adres': '', 'harita': '', 'tel': [], 'not': [], 'tam': False}, **k)
kuleli = dict(ad='Kuleli Sosyal Tesisleri', kurum='Bahçelievler Belediyesi', adres='Zafer, Yıldırım Beyazıt Cd. No:28, 34194 Bahçelievler/İstanbul')
ex = {'chd_mekan': [V(ad='Mr.Dumpling', yer='Ataşehir', sube='Metropol AVM Şubesi', adres='Atatürk, Ataşehir Blv. 10-1 A, 34758 Ataşehir/İstanbul',
                      harita='https://share.google/x', tel=[['0 216 784 15 91', '02167841591']], **{'not': ['Glutensiz mantı']}),
                    V(ad='Hafız Mustafa', yer='Çok Şubeli İşletmeler', sube='Tüm Şubeleri', **{'not': ['Sütlü tatlılar']}),
                    V(yer='Bahçelievler', **kuleli)],
      'chd_kafe': [V(yer='İstanbul', **kuleli)],
      'mekan': [{'name': 'FLAMİNGO KIZILAY PASTANESİ-ANKARA', 'details': ['Adres: Selanik Caddesi No: 30/ A Kızılay/ ANKARA', 'Tel: 0 312 418 31 85 – 0312 417 57 44']},
                {'name': 'SEVGİ FIRINI -ANKARA-Sadece Glutensiz ürün hizmeti vermektedir.', 'details': ['Turgut Özal Mah. Safitürk Bulv. No:5 Batıkent/ANKARA', 'Tel: 05538211513']},
                {'name': 'DELİ PASTA', 'details': ['1.Alacaatlı Mah.', '3381.Cd No:59/6', 'Çankaya 06810 Ankara', 'Tel: 0312 2363404']},
                {'name': 'STARBUCKS CAFE', 'details': ['Ankara’da 50 mağazası ile hizmet vermektedir.']}],
      'otel': [{'name': 'TUI MAGIC LİFE', 'details': ['Kadriye Mah. 5.Sok. No: 9/1 Serik/ANTALYA', 'TEL: 0242 710 05 00']}]}
G = lambda il, ad, tel, la='', lo='', h='': {'il': il, 'ad': ad, 'tel': tel, 'enlem': la, 'boylam': lo, 'hedef': h}
gn = [G('İstanbul', 'Mr. Dumpling Ataşehir', '0216 784 15 91', '40.99352', '29.12184', 'Atatürk, Ataşehir Blv. 10-1 A, 34758 Ataşehir/İstanbul'),
      G('İstanbul', 'Guru Cafe Moda', '0216 519 20 22', '40.98585', '29.02609', 'Caferağa, Dr. Esat Işık Cd. 9/B, 34710 Kadıköy/İstanbul'),
      G('İstanbul', 'Guru Cafe Kuzguncuk', '0216 519 20 22', '41.03526', '29.03035', 'kuzguncuk'),
      G('İstanbul', 'Glutensiz Gurme Etiler', '0212 287 29 00', '41.08042', '29.03423', 'glutensiz.com etiler'),
      G('İstanbul', 'Bi Nevi Deli', '0 212 358 60 32', '41.07959', '29.03313', 'bi nevi deli'),
      G('Ankara', 'Flamingo Pastanesi', '0312 418 31 85 – 0312 417 57 44', '39.92020', '32.85620', 'flamingo pastane kızılay'),
      G('Çorum', 'Pisa Glutensiz Cafe', '0553 272 00 34', '38.45194', '27.10683', 'Karakeçili Mahallesi, Alaybey Sk. No:88, 19030 Çorum Merkez/Çorum'),
      G('Aydın', 'Foodie Patisserie / Kuşadası', '0532 407 48 20')]
vs = build_venues(ex, gn)
by = {v['ad']: v for v in vs}
md = by.get('Mr.Dumpling', {})
check('mekân: iki listedeki aynı mekân birleşiyor (aynı telefon), konum ve adres korunuyor', md.get('k') == ['chd', 'gn'] and md.get('ilce') == 'Ataşehir'
      and md.get('ll') == [40.99352, 29.12184] and md.get('harita') == 'https://share.google/x' and md.get('tel') == [['0216 784 15 91', '02167841591']], md)
check('mekân: aynı listenin şubeleri ortak telefona rağmen ayrı (Guru Cafe Moda / Kuzguncuk)', by['Guru Cafe Moda']['ilce'] == 'Kadıköy'
      and by['Guru Cafe Kuzguncuk']['ilce'] == 'Üsküdar' and by['Guru Cafe Kuzguncuk'].get('semt') == 'Kuzguncuk')
check('mekân: ÇHD\'nin iki sayfasındaki aynı belediye tesisi tek kart, belediye kafesi', sum(v['ad'] == 'Kuleli Sosyal Tesisleri' for v in vs) == 1
      and by['Kuleli Sosyal Tesisleri']['tur'] == 'kafe' and by['Kuleli Sosyal Tesisleri']['ilce'] == 'Bahçelievler')
check('mekân: "Tüm şubeleri" denen işletme zincir, adresiz', by['Hafız Mustafa']['tur'] == 'zincir' and 'sube' not in by['Hafız Mustafa'])
fl = by.get('Flamingo Kızılay Pastanesi', {})
check('mekân: Ankara listesi büyük harften okunur ada, semt ve ilçe (Kızılay → Çankaya), GN ile birleşik', fl.get('k') == ['ank', 'gn']
      and fl.get('ilce') == 'Çankaya' and fl.get('semt') == 'Kızılay' and len(fl.get('tel', [])) == 2, fl)
check('mekân: "Sadece glutensiz ürün" → bütün ürünleri glutensiz; ad temiz', by.get('Sevgi Fırını', {}).get('tam') is True and by['Sevgi Fırını']['ilce'] == 'Yenimahalle')
check('mekân: satırlara bölünmüş adres birleşiyor, ilçesi bulunuyor', by['Deli Pasta']['adres'] == '1.Alacaatlı Mah., 3381.Cd No:59/6, Çankaya 06810 Ankara'
      and by['Deli Pasta']['ilce'] == 'Çankaya' and by['Deli Pasta']['tel'] == [['0312 236 34 04', '03122363404']])
check('mekân: şube ya da mağaza sayısı yazan adressiz kayıt zincir (Starbucks)', by['Starbucks Cafe']['tur'] == 'zincir')
tui = by.get('Tui Magic Life', {})
check('mekân: otel; Latin ad doğru yazılıyor, il ve ilçe adresten', tui.get('tur') == 'otel' and tui.get('il') == 'Antalya' and tui.get('ilce') == 'Serik', tui)
check('mekân: başka şehri gösteren konum atılıyor (Pisa, Çorum)', 'll' not in by['Pisa Glutensiz Cafe'] and by['Pisa Glutensiz Cafe']['il'] == 'Çorum')
check('mekân: adresi yazmayan mekâna yakınındaki mekânın ilçesi (Bi Nevi Deli → Beşiktaş)', by['Bi Nevi Deli'].get('ilce') == 'Beşiktaş'
      and by['Glutensiz Gurme Etiler'].get('semt') == 'Etiler')
check('mekân: "Ad / Şube" ayrılıyor', by['Foodie Patisserie'].get('sube') == 'Kuşadası')
check('mekân: kimlikler farklı, İstanbul başta', len({v['id'] for v in vs}) == len(vs) and vs[0]['il'] == 'İstanbul')
check('mekân: adres çözümleme', yer_of('Bağlarbaşı Cad. No: 78/B Abidinpaşa/Mamak/ANKARA', 'Ankara') == ('Mamak', 'Abidinpaşa')
      and yer_of('Hacibayram Caddesi 41 Numara, Ulus/Ankara', 'Ankara') == ('Altındağ', 'Ulus')
      and yer_of('Kızılot 262 Manavgat/Antalya', 'Antalya') == ('Manavgat', ''))
# kalıcı numara: notlar 'm|<numara>' anahtarıyla bağlı; yazım ya da telefon değişse de numara korunur
from derle.mekan import assign_numbers   # noqa: E402
son = assign_numbers(vs, None)
check('mekân numarası: 1’den başlar, her mekânın ayrı numarası', sorted(v['n'] for v in vs) == list(range(1, len(vs) + 1)) and son == len(vs))
prev = {'extras': {'mekanlar': copy.deepcopy(vs)}, 'son_m': son}
vs2 = build_venues(ex, gn[1:] + [G('İstanbul', 'Yeni Glutensiz Kafe', '0216 111 22 33')])   # Mr.Dumpling'in GN eşi çıktı, yeni mekân geldi
for v in vs2:
    if v['ad'] == 'Guru Cafe Moda':
        v['id'] = 'mdegisti'; v['tel'] = [['0216 999 99 99', '02169999999']]   # kimlik ve telefon değişti, ad ve ilçe aynı
son2 = assign_numbers(vs2, prev)
n1, n2 = {v['ad']: v['n'] for v in vs}, {v['ad']: v['n'] for v in vs2}
check('mekân numarası: kimlik değişse de ad, şube ve ilçe aynıysa korunur', n2['Guru Cafe Moda'] == n1['Guru Cafe Moda'] and n2['Mr.Dumpling'] == n1['Mr.Dumpling'])
check('mekân numarası: yeni mekâna yeni numara, eski numaralar yeniden kullanılmaz', n2['Yeni Glutensiz Kafe'] == son + 1 and son2 == son + 1
      and len(set(n2.values())) == len(n2))
check('mekân: telefon tek biçimde', tel_yaz('0555169 06 76', '05551690676') == '0555 169 06 76' and tel_yaz('444 1 254', '4441254') == '444 1 254')

print(f'\n{ok} geçti, {bad} kaldı'); sys.exit(1 if bad else 0)
