#!/usr/bin/env python3
"""Günlük kontrolün sonucunu uygulama (scripts/apply.sh, report.py) ve telefon bildirimi (scripts/duyur.py).

Gerçek depo, GitHub ve sunucu yerine: geçici bir git deposu, çağrıları yazan sahte bir `gh` ve küçük bir sahte sunucu.
"""
import copy, datetime, http.server, json, os, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import check, bitir, KOK
sys.path.insert(0, os.path.join(KOK, 'scripts'))
import duyur

TR = datetime.timezone(datetime.timedelta(hours=3))
SIFRE = 'deneme-gizli-9876'
simdi = lambda gun=0, saat=0: (datetime.datetime.now(TR) - datetime.timedelta(days=gun, hours=saat)).isoformat(timespec='minutes')
gunu = lambda gun=0: (datetime.datetime.now(TR) - datetime.timedelta(days=gun)).date().isoformat()

# ------------------------------------------------------------ bildirim metni ----
S = lambda s, t, u=None, b=None: {k: v for k, v in (('s', s), ('t', t), ('c', 'peynir'), ('u', u), ('b', b)) if v}
e = {'date': '2026-12-22', 'removed': [S('chd', 'Ahmet ipek sucukları', 7), S('chd', 'Ahmet İpek döner', 8)], 'added': [S('chd', 'BOLÇİ Şemsiye Çikolata', 9)]}
b = duyur.bildirim(e)
check('tek liste: başlıkta listenin adı, önce çıkarılan', b['baslik'] == 'Çölyak Hastaları listesi değişti'
      and b['metin'] == 'Çıkarılan (2): Ahmet ipek sucukları; Ahmet İpek döner\nEklenen (1): BOLÇİ Şemsiye Çikolata', b)
e2 = {'date': '2026-12-22', 'removed': [S('chd', 'X', 1), S('ank', 'Y', 6)], 'added': [], 'changed': [dict(S('ist', 'Sütaş (krem peynir hariç)', 5), e='Sütaş')]}
b2 = duyur.bildirim(e2)
check('metni değişen satır "değişen", çıkarılıp eklenmiş değil; karar veren liste önce', b2['baslik'] == 'İstanbul, Ankara ve Çölyak Hastaları listeleri değişti'
      and b2['metin'] == 'Çıkarılan (2): Y (ANK); X (ÇHD)\nDeğişen (1): Sütaş (krem peynir hariç) (İST)', b2)
b3 = duyur.bildirim({'date': '2026-12-22', 'added': [], 'removed': [], 'changed': [dict(S('ist', 'Eti Burçak Sade'), e='Eti Burçak Kakaolu')]})
check('adı değişen satırda eski ad da görünür (çıkan ürün gizlenmez)', b3['metin'] == 'Değişen (1): Eti Burçak Kakaolu → Eti Burçak Sade', b3)
cok = {'date': '2026-12-22', 'added': [], 'removed': [S('ist', f'Ürün {i} ' + 'çok uzun bir ad ' * 6, i) for i in range(1, 40)]}
bc = duyur.bildirim(cok)
check('uzun değişiklik kısaltılır, kalan sayılır', len(bc['metin']) <= 600 and 've 36 satır daha' in bc['metin'] and bc['metin'].count('…') == 3, bc['metin'])
uzun = {'date': '2026-12-22', **{k_: [S(s, f'{ad} {i} ' + 'uzunca bir ürün adı ' * 4, i) for i in range(9)] for k_, s, ad in (('removed', 'ist', 'Çıkan'), ('added', 'chd', 'Gelen'))}, 'changed': [dict(S('ank', f'Yeni ad {i} ' + 'x' * 30), e=f'Eski ad {i} ' + 'y' * 30) for i in range(9)]}
bu = duyur.bildirim(uzun)['metin']
check('üç bölüm de kalabalıksa her bölümden daha az ad yazılır; ad ortasından kesilmez', len(bu) <= 600 and [s[:9] for s in bu.split('\n')] == ['Çıkarılan', 'Değişen (', 'Eklenen ('] and all(s.endswith('satır daha') for s in bu.split('\n')), (len(bu), bu))
# hangi ürün olduğu, eklenen şart ve onay olmadığı bildirimin kendisinden anlaşılmalı
KAT = {'kefir': 'Kefir', 'ayran': 'Ayran', 'peynir': 'Peynir', 'yogurt': 'Yoğurt', 'cikolata': 'Çikolata', 'tereyagi': 'Tereyağı', 'etiket-oku': 'Etiketi okunarak alınacak firmalar'}
UZUN = 'Altınkılıç Sade, Çilekli, Ballı, Muzlu, Yaban Mersinli, Orman Meyveli, Light, Sade Laktozsuz Kefir'
def metin(tur, **x): return duyur.bildirim({'date': '2026-12-22', 'added': [], 'removed': [], tur: [x]}, KAT)['metin'].split(': ', 1)[1]
for ad, bek, alinan in (
    ('yalnız marka adı: kategorisi yazılır', 'Sek (Kefir)', metin('removed', s='ist', t='Sek.', c='kefir')),
    ('uzun satırın sonuna eklenen şart görünür', 'Altınkılıç Sade, Çilekli, Ballı… (kayısılı ve keten tohumlu hariç)', metin('changed', s='ist', e=UZUN + '.', t=UZUN + ' (kayısılı ve keten tohumlu hariç)', c='kefir')),
    ('uzun satırdan kalkan şart görünür', 'Altınkılıç Sade, Çilekli, Ballı… (kalkan: kayısılı ve keten tohumlu hariç)', metin('changed', s='ist', t=UZUN, e=UZUN + ' (kayısılı ve keten tohumlu hariç)', c='kefir')),
    ('uzun satırın ortasında değişen sözcük görünür', 'Altınkılıç Sade, Çilekli, Ballı…: “Muzlu” → “Kayısılı”', metin('changed', s='ist', e=UZUN, t=UZUN.replace('Muzlu', 'Kayısılı'), c='kefir')),
    ('başka kategoriye taşınan', 'Danem (Peynir → Yoğurt)', metin('changed', s='ank', e='Danem', t='Danem', c='yogurt', ec='peynir')),
    ('"okumadan almayınız" bölümüne taşınan', 'Toybox (Çikolata, artık onaylı değil, etiketi okunacak)', metin('changed', s='ank', e='Toybox', t='Toybox', c='etiket-oku', ec='cikolata', k='read', ek='ok')),
    ('okunacaklar bölümünden çıkan ("artık onaylı" denmez)', 'Toybox (Çikolata, “etiketi okunacak” bölümünden çıktı)', metin('changed', s='ank', e='Toybox', t='Toybox', c='cikolata', ek='read')),
    ('eklenen uyarı onay gibi okunmaz', 'Kinder Bueno gluten içerir (uyarı)', metin('added', s='ist', t='Kinder Bueno gluten içerir', c='cikolata', k='warn')),
    ('kısaltmada görünmeyen şart ayrıca belirtilir', 'İçim Süt Ürünleri Büyüme Küpü ve Bisküvili Puding… (şartlı: tamamını okuyun)', metin('added', s='ist', t='İçim Süt Ürünleri Büyüme Küpü ve Bisküvili Puding çeşitleri Gluten içeriyor', c='kefir')),
    ('görünen kısımda şart zaten varsa eklenmez', 'Eti Burçak (kakaolu hariç) bir de çok uzun bir açıklama…', metin('added', s='ist', t='Eti Burçak (kakaolu hariç) bir de çok uzun bir açıklama cümlesi daha var', c='kefir')),
    ('gizlenen olumsuzluk', 'Bir marka ve çok uzun bir ürün adı ile devam eden satırın… (şartlı: tamamını okuyun)', metin('added', s='ist', t='Bir marka ve çok uzun bir ürün adı ile devam eden satırın sonunda gluten içeriyor', c='kefir')),
    ('kalkan "tüm markalar serbest" notu', 'Tereyağı notu “Tüm markalar serbesttir”', metin('removed', s='ank', t='(Tüm markalar serbesttir)', c='tereyagi', k='note')),
    ('başlığa eklenen şart', 'Kefir notu “KEFiR : (meyveli olanlar hariç)”', metin('added', s='ist', t='KEFiR : (meyveli olanlar hariç)', c='kefir', k='note'))):
    check('bildirim metni, ' + ad, alinan == bek, alinan)
karisik = copy.deepcopy(e2); karisik['removed'].reverse()
for x in karisik['removed'] + karisik['changed']: x.pop('u', None)
check('anahtar içerikten: sıra ve ek alanlar değiştirmez, içerik değişince değişir', duyur.bildirim(karisik)['anahtar'] == b2['anahtar'] != b['anahtar']
      and b['anahtar'].startswith('liste|2026-12-22|') and len(b['anahtar']) <= 80, (b['anahtar'], b2['anahtar']))
check('aynı ad aynı gün iki kategoriden sırayla çıkarsa iki ayrı duyurudur', len({duyur.bildirim({'date': '2026-12-22', 'added': [], 'removed': [{'s': 'ist', 't': 'Sek', 'c': c_}]})['anahtar'] for c_ in ('kefir', 'ayran')}) == 2)
D = {'generated': simdi(), 'changes': [dict(e, date=gunu(0)), dict(e2, date=gunu(1)), dict(e, date=gunu(8)), {'date': gunu(2), 'added': [], 'removed': []}]}
k = duyur.yeni_kayitlar(D)
check('son 7 günün değişiklikleri, eskiden yeniye; eski ve boş kayıtlar yok', [x['anahtar'].split('|')[1] for x in k] == [gunu(1), gunu(0)], k)
# ---------------------------------------------- değişen satırları ayırma (derleyici) ----
from derle.cikti import degisenler
MARKA = {'sutas': 'Sütaş', 'eti': 'Eti', 'pinar': 'Pınar', 'sek': 'Sek', 'parol': 'Parol'}
def ayir(removed, added):
    a, r, c = degisenler([dict(S(*x), k='ok') for x in added], [dict(S(*x), k='ok') for x in removed], MARKA)
    return sorted(x['t'] for x in a), sorted(x['t'] for x in r), sorted((x['e'], x['t']) for x in c)
check('şart eklenen satır: çıkarılmış değil, değişmiş', ayir([('ist', 'Sütaş', 1, 'sutas')], [('ist', 'Sütaş (krem peynir hariç)', 2, 'sutas')]) == ([], [], [('Sütaş', 'Sütaş (krem peynir hariç)')]))
check('şart kalkan satır da değişmiş sayılır', ayir([('ank', 'Pınar Labne (light hariç)', 1, 'pinar')], [('ank', 'Pınar Labne', 2, 'pinar')])[2] == [('Pınar Labne (light hariç)', 'Pınar Labne')])
check('kalıcı numarası aynı kalan satır değişmiştir', ayir([('ist', 'Eti X Y Z', 7, 'eti')], [('ist', 'Eti Q', 7, 'eti')]) == ([], [], [('Eti X Y Z', 'Eti Q')]))
check('"tüm ürünler" satırı tek tek ürünlere bölünürse değişmiş sayılmaz', ayir([('ist', 'Sütaş', 1, 'sutas')], [('ist', 'Sütaş Labne', 2, 'sutas'), ('ist', 'Sütaş Kaşar', 3, 'sutas')]) == (['Sütaş Kaşar', 'Sütaş Labne'], ['Sütaş'], []))
check('başka marka, başka liste ve başka ürün eşleşmez', ayir([('ist', 'Pınar Labne', 1, 'pinar'), ('ank', 'Eti Burçak', 2, 'eti'), ('ist', 'Eti Kakaolu Gofret', 3, 'eti')],
      [('ist', 'Sek Labne', 4, 'sek'), ('ist', 'Eti Burçak', 5, 'eti'), ('ist', 'Eti Kakaolu Kek', 6, 'eti')])[2] == [])
check('hangisi olduğu belli değilse eşleştirilmez', ayir([('ist', 'Eti Burçak', 1, 'eti')], [('ist', 'Eti Burçak Sade', 2, 'eti'), ('ist', 'Eti Burçak Kakaolu', 3, 'eti')])[2] in ([], [('Eti Burçak', 'Eti Burçak Kakaolu')], [('Eti Burçak', 'Eti Burçak Sade')]))
check('hiçbir satır kaybolmaz', all(sum(map(len, ayir(r_, a_)[:2])) + 2 * len(ayir(r_, a_)[2]) == len(r_) + len(a_) for r_, a_ in
      [([('ist', 'Eti Burçak', 1, 'eti'), ('ist', 'Eti Burçak Sade', 2, 'eti')], [('ist', 'Eti Burçak Kakaolu', 3, 'eti'), ('ist', 'Eti Burçak (sade hariç)', 4, 'eti')]), ([('chd', 'A')], [('chd', 'A (glutensiz)')])]))

# ---------------------------------------------- hiçbir değişiklik gözden kaçmasın (derleyici) ----
from derle.cikti import diff_changes
def veri(*satirlar, heads=('KEFİR', 'AYRAN', 'BALIK : (işlenmemiş olması koşuluyla)')):   # satır: (liste, kategori, tür, metin[, başlık no])
    return {'generated': '2026-12-23T10:33+03:00', 'sources': {'ist': {}, 'ank': {}, 'chd': {}}, 'brands': {'sek': 'Sek'}, 'heads': list(heads),
            'lines': [dict({'s': x[0], 'c': x[1], 'k': x[2], 't': x[3], 'h': x[4] if len(x) > 4 else 0, 'u': i + 1}, **({'b': 'sek'} if x[3].startswith('Sek') else {})) for i, x in enumerate(satirlar)]}
def fark(once, sonra, onceki=None):
    e_ = (diff_changes(sonra, once, onceki) or [{}])[0]
    return {k_: [{a: x[a] for a in x if a not in 'ub'} for x in e_[k_]] for k_ in ('removed', 'changed', 'added') if e_.get(k_)}
K, A_ = ('ist', 'kefir', 'ok', 'Sek.'), ('ist', 'ayran', 'ok', 'Sek', 1)
check('aynı ad iki kategoride: yalnız birinden çıkarılınca da görülür', fark(veri(K, A_), veri(A_)) == {'removed': [{'s': 'ist', 't': 'Sek.', 'c': 'kefir'}]}, fark(veri(K, A_), veri(A_)))
check('aynı ad başka kategoriye de eklenince görülür', fark(veri(A_), veri(K, A_)) == {'added': [{'s': 'ist', 't': 'Sek.', 'c': 'kefir'}]}, fark(veri(A_), veri(K, A_)))
f = fark(veri(K), veri(('ist', 'ayran', 'ok', 'Sek', 1)))
check('başka kategoriye taşınan satır: eski ve yeni kategorisiyle "değişen"', f == {'changed': [{'s': 'ist', 't': 'Sek', 'e': 'Sek.', 'c': 'ayran', 'ec': 'kefir'}]}, f)
f = fark(veri(('ank', 'kefir', 'ok', 'Toybox')), veri(('ank', 'kefir', 'read', 'Toybox')))
check('onaydan "okumadan almayınız" bölümüne geçen satır görülür', f == {'changed': [{'s': 'ank', 't': 'Toybox', 'e': 'Toybox', 'c': 'kefir', 'k': 'read', 'ek': 'ok'}]}, f)
f = fark(veri(('ank', 'kefir', 'ok', 'A'), ('ank', 'kefir', 'note', '(Tüm markalar serbesttir)'), ('chd', 'kefir', 'note', 'Bilgi notu')), veri(('ank', 'kefir', 'ok', 'A')))
check('karar veren listenin kategori notu kalkınca görülür; bilgi listesinin notu sayılmaz', f == {'removed': [{'s': 'ank', 't': '(Tüm markalar serbesttir)', 'c': 'kefir', 'k': 'note'}]}, f)
f = fark(veri(('ist', 'kefir', 'ok', 'A')), veri(('ist', 'kefir', 'ok', 'A'), heads=['KEFİR : (meyveli olanlar hariç)']))
check('kategorinin başlığına şart eklenince görülür', f == {'added': [{'s': 'ist', 't': 'KEFİR : (meyveli olanlar hariç)', 'c': 'kefir', 'k': 'note'}]}, f)
f = fark(veri(('ist', 'balik', 'ok', 'A', 2)), veri(('ist', 'balik', 'ok', 'A', 2), heads=['', '', 'BALIK : (işlenmemiş ve sossuz olması koşuluyla)']))
check('başlıktaki şart değişince "değişen"', list(f) == ['changed'] and f['changed'][0]['e'].endswith('(işlenmemiş olması koşuluyla)'), f)
f = fark(veri(('ank', 'peynir', 'ok', 'A')), veri(('ank', 'peynir', 'ok', 'A'), ('ank', 'peynir', 'note', 'Üzeri okunmak suretiyle tüm peynirler serbest'), heads=['PEYNİR (Üzeri okunmak suretiyle tüm peynirler serbest)']))
check('başlığın içindeki not iki kez yazılmaz', len(f.get('added', [])) == 1 and list(f) == ['added'], f)
f = fark(veri(K), veri(('ist', 'ayran', 'ok', 'Sek.')), onceki=veri(('ist', 'ayran', 'ok', 'Sek.')))
check('okuyucu kodu düzelince (dernek sayfası aynı) değişiklik sayılmaz', f == {}, f)
check('değişiklik yoksa kayıt da yok; yeni eklenen dernek değişiklik değildir', fark(veri(K, A_), veri(K, A_)) == {} and fark(dict(veri(K), sources={'ist': {}}), veri(K, ('ank', 'kefir', 'ok', 'B'))) == {})

eskiler = json.load(open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8')).get('changes', [])
check('listedeki gerçek kayıtlardan bildirim çıkarılabiliyor', all(duyur.bildirim(x)['metin'] for x in eskiler if x['added'] or x['removed']))

# --------------------------------------------------------------- sahte sunucu ----
SUN = {'durum': {'kontrol': None, 'liste': None}, 'istek': [], 'kod': 200, 'canli': None}


class Sunucu(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def yanit(self, kod, veri):
        g = json.dumps(veri).encode(); self.send_response(kod); self.send_header('content-type', 'application/json'); self.send_header('content-length', str(len(g))); self.end_headers(); self.wfile.write(g)
    def do_GET(self):
        if self.path.split('?')[0] == '/site/data.json': SUN.setdefault('sorgu', []).append(self.path); return self.yanit(200, SUN['canli']) if SUN['canli'] else self.yanit(404, {})
        SUN['istek'].append(('GET', self.path, None, self.headers.get('Authorization')))
        self.yanit(SUN['kod'], SUN['durum'])
    def do_POST(self):
        v = json.loads(self.rfile.read(int(self.headers['content-length'])))
        SUN['istek'].append(('POST', self.path, v, self.headers.get('Authorization')))
        if SUN['kod'] != 200: return self.yanit(SUN['kod'], {'hata': 'x'})
        if self.path == '/durum': SUN['durum'] = {'kontrol': simdi(), 'liste': v['liste']}; return self.yanit(200, SUN['durum'])
        self.yanit(200, {'yeni': True, 'gonderildi': 2, 'kalan': 0, 'silinen': 0})


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Sunucu); threading.Thread(target=srv.serve_forever, daemon=True).start()
API = 'http://127.0.0.1:%d' % srv.server_address[1]

# ----------------------------------------------------- geçici depo ve sahte gh ----
T = tempfile.mkdtemp(); os.makedirs(T + '/bin')
open(T + '/bin/gh', 'w').write('#!/usr/bin/env bash\nprintf "%s\\n" "$*" >> "$GH_KAYIT"\n[ "$1 $2" = "${GH_BOZUK:-}" ] && { echo "HTTP 502" >&2; exit 1; }\ncase "$1 $2" in\n  "issue list") [ -n "${GH_ACIK:-}" ] && [[ "$*" == *"${GH_ETIKET:-kaynak-hatasi}"* ]] && echo "$GH_ACIK" ;;\n'
                               '  "issue view") echo "$GH_GUNCEL" ;;\nesac\nexit 0\n'); os.chmod(T + '/bin/gh', 0o755)
ORT = dict(os.environ, PATH=T + '/bin:' + os.environ['PATH'], BIZIM_API=API, BIZIM_SIFRE=SIFRE, SITE_URL=API + '/site/', DUYUR_BEKLE='0', GIT_CONFIG_GLOBAL='/dev/null', GIT_TERMINAL_PROMPT='0')
ORT.pop('YEDEK_SIFRE', None); ORT.pop('GITHUB_EVENT_NAME', None)


def git(*a, cwd): return subprocess.run(['git', *a], cwd=cwd, env=ORT, capture_output=True, text=True, check=True).stdout


def ortam(checked, action, missing=(), changes=None, sunucu_kontrol=None, kod=200, **gh):
    """Yeni bir depo kurar, derlemenin çıktısını koyar, apply.sh'yi çalıştırır; sonucu özetler."""
    kok = tempfile.mkdtemp(dir=T); uzak, c = kok + '/uzak.git', kok + '/c'
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', uzak], check=True, env=ORT); subprocess.run(['git', 'clone', '-q', uzak, c], check=True, env=ORT, capture_output=True)
    shutil.copytree(os.path.join(KOK, 'scripts'), c + '/scripts', ignore=shutil.ignore_patterns('__pycache__', 'derle'))
    for d in ('site', 'raw', 'out/build'): os.makedirs(c + '/' + d)
    eski = {'generated': simdi(20), 'checked': checked, 'cats': [{'id': 'peynir', 'n': 'Peynir'}], 'changes': []}
    json.dump(eski, open(c + '/site/data.json', 'w')); json.dump({'brands': {}}, open(c + '/site/reports.json', 'w')); json.dump({'x': 1}, open(c + '/raw/pages.json', 'w'))
    open(c + '/.gitignore', 'w').write('out/\n__pycache__/\n')
    git('checkout', '-q', '-B', 'main', cwd=c); git('add', '-A', cwd=c); git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'ilk', cwd=c); git('push', '-q', 'origin', 'main', cwd=c)
    oz = {'action': action, 'missing': list(missing), 'missing_bilgi': [], 'sources': {}}
    if action == 'abort': oz['reason'] = 'Onaylı satır sayısı %40\'tan fazla düştü: ist'
    if action in ('checked_only', 'publish'):
        yeni = dict(eski, checked=simdi() if not missing else checked)
        if action == 'publish': yeni.update(generated=simdi(), changes=changes or []); json.dump({'x': 2}, open(c + '/out/build/pages.json', 'w'))
        json.dump(yeni, open(c + '/out/build/data.json', 'w'))
    json.dump(oz, open(c + '/out/build/summary.json', 'w'))
    SUN.update(durum={'kontrol': sunucu_kontrol, 'liste': eski['generated']}, istek=[], kod=kod)
    env = dict(ORT, GH_KAYIT=kok + '/gh.log', GITHUB_OUTPUT=kok + '/cikti', **gh); open(env['GH_KAYIT'], 'w').close(); open(env['GITHUB_OUTPUT'], 'w').close()
    r = subprocess.run(['bash', 'scripts/apply.sh'], cwd=c, env=env, capture_output=True, text=True)
    return {'kod': r.returncode, 'cikti': r.stdout + r.stderr, 'deploy': open(env['GITHUB_OUTPUT']).read().strip(), 'gh': open(env['GH_KAYIT']).read(),
            'kayit': git('log', '--format=%s', 'main', cwd=uzak).strip().split('\n'), 'durum': [i for i in SUN['istek'] if i[:2] == ('POST', '/durum')],
            'duyur': [i for i in SUN['istek'] if i[1] == '/duyur'], 'veri': json.loads(git('show', 'main:site/data.json', cwd=uzak)), 'eski': eski, 'c': c, 'env': env}


# ---------------------------------------------------------- günlük kontrol ----
r = ortam(simdi(2), 'checked_only', sunucu_kontrol=simdi(1))
check('değişiklik yok, hafta dolmamış: sayfa yeniden yayınlanmaz, depoya kayıt düşmez', r['kod'] == 0 and r['deploy'] == 'deploy=false' and r['kayit'] == ['ilk'], r)
check('ama son kontrol tarihi sunucuya şifreyle yazılır', len(r['durum']) == 1 and r['durum'][0][2] == {'liste': r['eski']['generated']} and r['durum'][0][3] == 'Bearer ' + SIFRE, r['durum'])
check('değişmeyen günde bildirim (issue) yok, şifre günlüğe düşmez', 'issue create' not in r['gh'] and SIFRE not in r['cikti'], (r['gh'], r['cikti']))
r = ortam(simdi(7), 'checked_only', sunucu_kontrol=simdi(1))
check('haftada bir "son kontrol" kaydı ve yayın', r['deploy'] == 'deploy=true' and r['kayit'][0].startswith('Son kontrol: ') and r['veri']['checked'] > r['eski']['checked'] and len(r['durum']) == 1, r)
r = ortam(simdi(6, 11), 'checked_only', sunucu_kontrol=simdi(1))
check('6 gün 11 saatte henüz haftalık değil (sınır 6,5 gün: kontrol saati biraz kaysa da her hafta bir kayıt düşer)', r['deploy'] == 'deploy=false', r['deploy'])

deg = [dict(e2, date=gunu(0))]
r = ortam(simdi(2), 'publish', changes=deg, sunucu_kontrol=simdi(1))
check('liste değişti: kaydedilir, yayın başlar, bildirim (issue) açılır', r['kod'] == 0 and r['deploy'] == 'deploy=true' and r['kayit'][0].startswith('Listeler güncellendi') and 'issue create --title Listelerde değişiklik' in r['gh']
      and '(+0 / −2 / 1 değişen)' in r['gh'] and 'Sütaş → Sütaş (krem peynir hariç)' in open(r['c'] + '/out/build/issue.md').read(), r)
r = ortam(simdi(2), 'publish', changes=[{'date': gunu(0), 'added': [], 'removed': [], 'changed': e2['changed']}], sunucu_kontrol=simdi(1))
check('yalnız metni değişen satır da değişikliktir', 'issue create --title Listelerde değişiklik' in r['gh'] and r['kayit'][0].startswith('Listeler güncellendi'), r['gh'])
r = ortam(simdi(2), 'publish', changes=deg, sunucu_kontrol=simdi(1))
check('son kontrol yeni listeyle yazılır; telefon bildirimi yayından önce GÖNDERİLMEZ', len(r['durum']) == 1 and r['durum'][0][2]['liste'] == r['veri']['generated'] and not r['duyur'], (r['durum'], r['duyur']))
r = ortam(simdi(2), 'publish', missing=['ist_ilac'], changes=deg, sunucu_kontrol=simdi(1))
check('eksik kaynakla yayın: son kontrol, sunucudaki son tam kontrolde kalır (ne ilerler ne geri gider)', r['deploy'] == 'deploy=true' and not r['durum'] and r['eski']['checked'] < r['veri']['checked'] == SUN['durum']['kontrol'] and 'bugün alınamadı' in open(r['c'] + '/out/build/issue.md').read(), r['durum'])

for bozuk in ('issue create', 'issue comment'):
    r = ortam(simdi(2), 'publish' if bozuk == 'issue create' else 'abort', changes=deg, sunucu_kontrol=simdi(1), GH_BOZUK=bozuk, **({} if bozuk == 'issue create' else {'GH_ACIK': '9', 'GH_ETIKET': 'supheli', 'GH_GUNCEL': '2026-01-01T00:00:00Z'}))
    check(f'GitHub bir an yanıt vermezse (gh {bozuk}) iş sürer, liste yayınlanır', r['kod'] == 0 and r['deploy'] == 'deploy=' + ('true' if bozuk == 'issue create' else 'false') and '::warning::GitHub bildirimi' in r['cikti'], (r['kod'], r['deploy'], r['cikti'][-300:]))
r = ortam(simdi(2), 'partial', missing=['ist_gida'], sunucu_kontrol=simdi(1))
check('kaynak bir gün alınamadı: sessiz, yayın yok', r['kod'] == 0 and r['deploy'] == 'deploy=false' and 'issue' not in r['gh'].replace('issue list --label kaynak-hatasi', '') and not r['durum'] and '3. günde bildirilecek' in r['cikti'], r)
r = ortam(simdi(5), 'no_change', missing=['ist_gida', 'ank'], sunucu_kontrol=simdi(3, 2))
check('kaynak 3 gündür alınamıyor: bildirim açılır', 'issue create --title Günlük kontrol: kaynak sayfa alınamıyor' in r['gh'] and '3 gün geçti' in open(r['c'] + '/out/build/issue.md').read(), r['gh'])
r = ortam(simdi(6), 'no_change', missing=['ank'], sunucu_kontrol=simdi(4), GH_ACIK='17', GH_GUNCEL=(datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ'))
check('aynı sorun için açık bildirim varsa her gün yazılmaz', 'issue create' not in r['gh'] and 'issue comment' not in r['gh'] and r['kod'] == 0, r['gh'])
r = ortam(simdi(12), 'no_change', missing=['ank'], sunucu_kontrol=simdi(11), GH_ACIK='17', GH_GUNCEL=(datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=8)).strftime('%Y-%m-%dT%H:%M:%SZ'))
check('bir haftadan uzun sürerse altına yazılır', 'issue comment 17' in r['gh'], r['gh'])
r = ortam(simdi(2), 'checked_only', sunucu_kontrol=simdi(4), GH_ACIK='17', GH_GUNCEL=simdi(1))
check('kaynaklar yeniden alınınca açık bildirim kapanır', 'issue close 17' in r['gh'], r['gh'])
r = ortam(simdi(2), 'abort', sunucu_kontrol=simdi(1))
check('şüpheli veri: yayın yok, son kontrol ilerlemez, bildirim açılır', r['deploy'] == 'deploy=false' and not r['durum'] and 'şüpheli veri' in r['gh'], r)
r = ortam(simdi(2), 'checked_only', kod=503)
check('sunucuya ulaşılamıyorsa kontrol yine biter, uyarı yazılır', r['kod'] == 0 and '::warning::Son kontrol tarihi sunucuya yazılamadı' in r['cikti'] and SIFRE not in r['cikti'], r['cikti'][-400:])
check('geçici hatada yeniden denenir (3 kez)', len(r['durum']) == 3, len(r['durum']))
r = ortam(simdi(4), 'no_change', missing=['ank'], kod=503)
check('sunucu yokken gün sayısı depodaki tarihten', '4 gün geçti' in open(r['c'] + '/out/build/issue.md').read(), r['cikti'][-300:])

# ------------------------------- günlük kontrolün son adımı: dünkü yayın yolda kalmış mı, haberi gitmiş mi ----
def denetle(deploy, yayinda, liste_saati=30, **gh):
    """scripts/denetle.sh: depodaki liste liste_saati önce derlendi, dün ve bugün birer değişikliği var; yayinda: sitede görünen liste."""
    kok = tempfile.mkdtemp(dir=T); shutil.copytree(os.path.join(KOK, 'scripts'), kok + '/scripts', ignore=shutil.ignore_patterns('__pycache__', 'derle')); os.makedirs(kok + '/site')
    d = {'generated': simdi(0, liste_saati), 'checked': simdi(), 'cats': [], 'changes': [dict(e, date=gunu(0)), dict(e2, date=gunu(1))]}
    json.dump(d, open(kok + '/site/data.json', 'w')); SUN.update(istek=[], kod=200, canli=d if yayinda == 'ayni' else dict(d, generated=simdi(9)))
    env = dict(ORT, GH_KAYIT=kok + '/gh.log', DEPLOY=deploy, **gh); open(env['GH_KAYIT'], 'w').close()
    r = subprocess.run(['bash', 'scripts/denetle.sh'], cwd=kok, env=env, capture_output=True, text=True)
    return {'kod': r.returncode, 'cikti': r.stdout + r.stderr, 'gh': open(env['GH_KAYIT']).read(), 'gun': [i[2]['anahtar'].split('|')[1] for i in SUN['istek'] if i[1] == '/duyur']}
dun, bugun_ = gunu(1), gunu(0)
r = denetle('false', 'ayni')
check('yayın tamam: gönderilememiş haberler yeniden denenir, yayın başlatılmaz', r['kod'] == 0 and r['gun'] == [dun, dun, bugun_] and 'workflow run' not in r['gh'] and 'issue create' not in r['gh'], r)
r = denetle('false', 'eski')
check('yayın yolda kalmış: dünkü haber yine gider, yayın yeniden başlar, GitHub bildirimi açılır', r['kod'] == 0 and r['gun'] == [dun] and 'workflow run pages.yml --ref main' in r['gh'] and 'issue create --title Yeni liste yayınlanamadı' in r['gh'], r)
r = denetle('false', 'eski', GH_ACIK='5', GH_ETIKET='yayin-hatasi')
check('... açık bildirim varken ikincisi açılmaz', 'issue create' not in r['gh'] and 'workflow run' in r['gh'], r['gh'])
r = denetle('false', 'ayni', GH_ACIK='5', GH_ETIKET='yayin-hatasi')
check('... yayınlanınca bildirim kapanır', 'issue close 5' in r['gh'], r['gh'])
r = denetle('false', 'eski', liste_saati=0)
check('liste bir saatten yeniyse yayını sürüyordur: karışılmaz', r['kod'] == 0 and 'workflow run' not in r['gh'] and 'issue create' not in r['gh'], r)
for d_ in ('true', ''):
    r = denetle(d_, 'eski')
    check('bugün yayın başladıysa ya da kayıt yapılamadıysa yalnız dünkü haber gider' + f' (deploy "{d_}")', r['kod'] == 0 and r['gun'] == [dun] and 'workflow run' not in r['gh'], r)
r = denetle('false', 'eski', GH_BOZUK='workflow run')
check('GitHub yayını o an başlatamazsa iş düşmez, bildirim yine açılır', r['kod'] == 0 and '::warning::Yayın başlatılamadı' in r['cikti'] and 'issue create' in r['gh'], r)

# ---------------------------------------------- çekim: takılan site öbürlerini engellemez ----
import fetch
SAAT = [0.0]
class Saat:   # sahte saat: istekler ve beklemeler gerçek süre harcamadan ilerletir
    monotonic = staticmethod(lambda: SAAT[0]); time = staticmethod(lambda: SAAT[0])
    @staticmethod
    def sleep(s): SAAT[0] += s
def cek(yanit):
    """fetch.main'i sahte sitelerle çalıştırır; yanit(url) → içerik uzunluğu ya da None (zaman aşımı)."""
    ist = []
    def al(url, sure):
        ist.append(url); n = yanit(url)
        if n is None: SAAT[0] += min(sure, fetch.TIMEOUT); raise TimeoutError('zaman aşımı')
        SAAT[0] += 40; return n
    sayfa = lambda n: {'content': {'rendered': 'x' * n}, 'modified': '2026-12-22T10:00:00'}
    esk = fetch.time, fetch.get_json, fetch.get_html, fetch.gsite_content, sys.argv, sys.stdout
    k = tempfile.mkdtemp(dir=T); SAAT[0] = 0.0
    fetch.time, fetch.get_json, fetch.get_html, fetch.gsite_content = Saat, lambda u, sure=150: sayfa(al(u, sure)), lambda u, sure=150: 'x' * al(u, sure), lambda h: h
    sys.argv, sys.stdout = ['fetch.py', k], open(os.devnull, 'w')
    try: fetch.main()
    finally: sys.stdout.close(); fetch.time, fetch.get_json, fetch.get_html, fetch.gsite_content, sys.argv, sys.stdout = esk
    oku = lambda f: json.load(open(f'{k}/{f}.json', encoding='utf-8'))
    return {'dk': SAAT[0] / 60, 'ank': bool(oku('ank')), 'ist': set(oku('ist')), 'chd': set(oku('chd')), 'istek': ist, 'rapor': oku('fetch_report')}
r = cek(lambda u: 60000)
check('bütün siteler açık: 10 sayfa, sayfa başına tek istek', r['ank'] and len(r['ist']) == 4 and len(r['chd']) == 5 and len(r['istek']) == 10, r)
r = cek(lambda u: None if 'colyak.org.tr' in u else 60000)
check('İstanbul sitesi takılırsa Ankara ve Çölyak Hastaları yine alınır, süre 45 dakikayı aşmaz', r['ank'] and not r['ist'] and len(r['chd']) == 5 and r['dk'] <= 45.5, (r['dk'], r['ank'], r['chd']))
r = cek(lambda u: None)
check('hiçbir site açılmazsa da 45 dakikada biter', not r['ank'] and not r['ist'] and not r['chd'] and r['dk'] <= 45.5 and all(not x['ok'] for x in r['rapor'].values()) and len(r['rapor']) == 10, r['dk'])
ilk = {'n': 0}
def bir_kez(u):
    if 'pages/8644' in u: ilk['n'] += 1; return None if ilk['n'] == 1 else 60000
    return 60000
r = cek(bir_kez)
check('tek seferlik zaman aşımı öbür adresle atlatılır', len(r['ist']) == 4 and r['dk'] < 15, (r['ist'], r['dk']))

# ------------------------------------------------- duyur.py: yayın denetimi ve gönderim ----
def duy(*a, veri=None, **ek):
    y = os.path.join(T, 'veri.json'); json.dump(veri if veri is not None else D, open(y, 'w'))
    p = subprocess.run([sys.executable, '-I', os.path.join(KOK, 'scripts', 'duyur.py'), a[0], y, *a[1:]], env=dict(ORT, **ek), capture_output=True, text=True); return p.returncode, p.stdout, p.stderr
SUN.update(istek=[], kod=200, canli=D)
check('yayındaki liste aynı', duy('canli', API + '/site/')[1].strip() == 'ayni')
SUN['canli'] = dict(D, generated=simdi(3)); check('yayındaki liste eski (yayın yolda kalmış)', duy('canli', API + '/site/')[1].strip() == 'eski')
SUN['canli'] = None; check('yayın okunamıyorsa karar verilmez', duy('canli', API + '/site/')[1].strip() == 'bilinmiyor')
SUN['canli'] = dict(D, generated=simdi(3)); threading.Timer(1.0, lambda: SUN.update(canli=D)).start()
SUN['sorgu'] = []
check('yeni yayının görünmesini bekler', duy('canli', API + '/site/', '4')[1].strip() == 'ayni')
check('her soruşta adres farklı: aradaki önbellek eski listeyi vermesin', len(SUN['sorgu']) > 1 and len(set(SUN['sorgu'])) == len(SUN['sorgu']), SUN['sorgu'])
SUN['istek'] = []; kod, c_, h_ = duy('liste')
g = [i for i in SUN['istek'] if i[1] == '/duyur']
check('değişiklikler eskiden yeniye gönderilir', kod == 0 and [i[2]['anahtar'].split('|')[1] for i in g] == [gunu(1), gunu(0)] and all(set(i[2]) == {'anahtar', 'baslik', 'metin'} for i in g), g)
SUN['istek'] = []; duy('liste', '1'); g = [i for i in SUN['istek'] if i[1] == '/duyur']
check('yalnız dünden kalanlar istenirse bugünkü değişiklik gönderilmez (yayını bitince gider)', [i[2]['anahtar'].split('|')[1] for i in g] == [gunu(1)], g)
SUN['istek'] = []; kod, c_, h_ = duy('liste', veri={'generated': simdi(), 'changes': [dict(e, date=gunu(9))]})
check('eski değişiklik bildirilmez', kod == 0 and not SUN['istek'] and 'yeni değişiklik yok' in c_, c_)
SUN.update(istek=[], kod=500); kod, c_, h_ = duy('liste'); check('bildirim gönderilemezse iş akışı düşmez, uyarı yazılır', kod == 0 and '::warning::Değişiklik telefonlara bildirilemedi' in c_ and SIFRE not in c_ + h_, c_)
SUN.update(istek=[], kod=401); kod, c_, h_ = duy('kontrol'); check('şifre tanınmıyorsa yeniden denenmez', kod == 0 and len(SUN['istek']) == 1 and 'HTTP 401' in c_, (c_, len(SUN['istek'])))
SUN.update(istek=[], kod=200); kod, c_, h_ = duy('kontrol', BIZIM_SIFRE=''); check('şifre tanımlı değilse uyarı', kod == 0 and 'tanımlı değil' in c_ and not SUN['istek'], c_)
shutil.rmtree(T, ignore_errors=True)
bitir()
