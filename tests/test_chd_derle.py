#!/usr/bin/env python3
"""Çölyak Hastaları Derneği (ÇHD) listesinin derlenmesi: python3 tests/test_chd_derle.py

- Google Sites sayfası sade HTML'e çevriliyor (fetch.py), satırlar doğru türde ayrışıyor (uyarı, koşullu, not, ürün).
- Mekân ve belediye kafesi sayfaları alanlarına ayrılıyor.
- ÇHD eklenince İstanbul/Ankara satırları ve grupların kararı birebir aynı kalıyor (bilgi amaçlı).
- Çelişki: ÇHD'nin "gluten içerir" dediği ürünü onaylayan satır işaretleniyor; şartlı satır işaretlenmiyor.
- Haftalık güncelleme: ÇHD içeriği aynıysa tarihi korunuyor, ÇHD alınamazsa "son kontrol" durmuyor.
"""
import copy, importlib.util, json, os, subprocess, sys, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, 'scripts'))
from derle.chd import chd_rows, neg_kind, parse_chd_ilac, parse_chd_list, parse_chd_venues, strip_marker   # noqa: E402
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
                    ('Nuri Toplar sade kahveleri glutensizdir - Dikkat Sütlü kahveleri gluten içerir', None),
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
check('yiyecek: "... DIŞINDAKİLER SERBEST" notu uyarı bloğunu bitiriyor', by['NOT: KİNDER İN BU ÜRÜNLERİ DIŞINDAKİLER SERBEST']['kind'] == 'note' and by['ZEMAK Bitter Çikolata']['kind'] is None)
check('yiyecek: baştaki kalın marka adı bağlam oluyor', by['ZEMAK Bitter Çikolata']['ctx'] == 'zemak' and by['Fıstıklı Tablet']['ctx'] == 'zemak')
check('yiyecek: tek başına kırmızı "(GLUTEN içerir)" satırı uyarı', by['TAT Barbunya Pilaki (GLUTEN içerir)']['kind'] == 'warn')
check('yiyecek: satır içi ara başlık ("TURŞU : ...") kategori + not', by.get('Bütün turşular serbest', {}).get('cat') == 'tursu' and by['Bütün turşular serbest']['kind'] == 'note')
check('yiyecek: fotoğraf açıklaması gibi gürültü alınmıyor', not any('Fotoğraf' in t for t in by))

icecek = page('\n'.join(['<p><strong>FİRMA ONAYLI GLUTENSİZ İÇECEKLER</strong></p>', '<p>KAHVE:</p>', '<p>1.Cezbeli Türk Kahvesi</p>',
                         '<p>MEYVE SULARi :</p>', '<p>4.Dimes 7/24 karışık meyve suyu gluten içerir</p>', '<p>BÜTÜN UHT SÜTLER SERBEST BURDA İSMİ YOKSA BİLE</p>']))
ls = parse_chd_list(icecek, False)
by = {l['text']: l for l in ls}
check('içecek: biçimsiz başlıklar ("KAHVE:") kategori', by['Cezbeli Türk Kahvesi']['cat'] == 'kahve' and by['Dimes 7/24 karışık meyve suyu gluten içerir']['cat'] == 'meyve-suyu')
check('içecek: "gluten içerir" satırı uyarı, genel "hepsi serbest" notu not', by['Dimes 7/24 karışık meyve suyu gluten içerir']['kind'] == 'warn' and by['BÜTÜN UHT SÜTLER SERBEST BURDA İSMİ YOKSA BİLE']['kind'] == 'note')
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
    check('mekân ve belediye kafeleri derlendi', len(b['extras'].get('chd_mekan', [])) >= 20 and len(b['extras'].get('chd_kafe', [])) >= 10)
    check('her çelişki iki yönlü', all(any(l['i'] in b['lines'][x].get('x', []) for x in l['x']) for l in b['lines'] if l.get('x')))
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

# ---- haftalık güncelleme: ÇHD içeriği aynıysa tarih korunur; ÇHD alınamazsa "son kontrol" durmaz
if all(k in pages for k in cikti.CHD_KEYS):
    with tempfile.TemporaryDirectory() as t:
        ist = {k: pages[k] for k in ('ist_gida', 'ist_ilac', 'ist_kozmetik', 'ist_takviye')}
        json.dump(ist, open(os.path.join(t, 'ist.json'), 'w'), ensure_ascii=False)
        json.dump(pages['ank'], open(os.path.join(t, 'ank.json'), 'w'), ensure_ascii=False)
        taze = {k: [dict(pages[k][0], modified='2030-01-01T09:00:00')] for k in cikti.CHD_KEYS}   # Google Sites: her çekişte bugünün tarihi
        json.dump(taze, open(os.path.join(t, 'chd.json'), 'w'), ensure_ascii=False)
        json.dump(pages, open(os.path.join(t, 'pages.json'), 'w'), ensure_ascii=False)
        veri = os.path.join(KOK, 'site', 'data.json')
        def calistir(*ek):
            o = os.path.join(t, 'out' + str(len(ek)))
            subprocess.run([sys.executable, '-I', os.path.join(KOK, 'scripts', 'update.py'), os.path.join(t, 'ank.json'), os.path.join(t, 'ist.json'),
                            os.path.join(t, 'pages.json'), veri, os.path.join(KOK, 'scripts', 'pipeline.py'), o, *ek], check=True, capture_output=True)
            return json.load(open(os.path.join(o, 'summary.json')))
        s1 = calistir(os.path.join(t, 'chd.json'))
        check('güncelleme: ÇHD içeriği aynı → değişiklik yok, tarihi korunuyor', s1['action'] == 'checked_only' and not s1['sources']['chd_gida']['changed']
              and s1['sources']['chd_gida']['modified'] == pages['chd_gida'][0]['modified'][:10], s1['sources']['chd_gida'])
        s2 = calistir()
        check('güncelleme: ÇHD alınamadı → yine "son kontrol" ilerliyor, bilgi olarak raporlanıyor', s2['action'] == 'checked_only' and not s2['missing']
              and set(s2['missing_bilgi']) == set(cikti.CHD_KEYS), s2.get('missing_bilgi'))
print(f'\n{ok} geçti, {bad} kaldı'); sys.exit(1 if bad else 0)
