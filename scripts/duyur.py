#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Günlük kontrolün sonucunu sunucuya yazar ve listede değişeni telefonlara bildirir (sunucu: worker/).

Kullanım (GitHub Actions; hepsi yalnızca Python'un kendi kütüphanesiyle çalışır):
  duyur.py kontrol <data.json>          İki derneğin bütün sayfaları kontrol edildi: "son kontrol" tarihi sunucuya yazılır.
  duyur.py liste <data.json> [<gün>]    Son günlerde değişen satırları telefonlara bildirir. Aynı değişiklik aynı telefona
                                        bir kez gider (sunucu izler); bu yüzden her gün yeniden çağrılabilir.
                                        <gün> verilirse yalnız en az o kadar günlük olanlar.
  duyur.py tarih <data.json>            Dosyadaki "son kontrol" tarihini sunucudaki son tam kontrole getirir (eksik kaynakla yayında).
  duyur.py saat <data.json>             Dosyadaki listenin kaç saat önce derlendiğini yazar.
  duyur.py yas <data.json>              Son tam kontrolün üstünden kaç gün geçtiğini yazar.
  duyur.py canli <data.json> <adres> [<sn>]  Yayındaki liste depodakiyle aynı mı? "ayni", "eski" ya da "bilinmiyor" yazar.
                                        <sn> verilirse aynı olana dek en çok o kadar saniye bekler (yeni yayın hemen görünmeyebilir).
  duyur.py metin <data.json>            Gönderilecek bildirimleri yalnızca ekrana yazar (deneme).

Ortam: BIZIM_API (sunucunun adresi), BIZIM_SIFRE (mayildiz'in şifresi; GitHub'daki ANAHTAR_1).
Sunucuya ulaşılamazsa iş akışı durmaz: uyarı yazılır, ertesi günkü kontrol yeniden dener.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TR = datetime.timezone(datetime.timedelta(hours=3))
GUN_SINIRI = 7        # bundan eski değişiklik artık bildirilmez
SATIR, METIN = 90, 600   # bir değişikliğin ve bütün bildirimin en uzun metni (harf)
SIRA = {'ist': 0, 'ank': 1, 'chd': 2}
LISTE = {'ist': 'İstanbul', 'ank': 'Ankara', 'chd': 'Çölyak Hastaları'}
KISA = {'ist': 'İST', 'ank': 'ANK', 'chd': 'ÇHD'}
TUR = {'read': 'etiketi okunacak', 'warn': 'uyarı', 'note': 'not'}   # onay olmayan satır
KALKTI = {'read': '“etiketi okunacak” bölümünden çıktı', 'warn': 'uyarısı kalktı'}   # "artık onaylı" denmez: karar, uygulamadaki satırdadır
# satırın şartlı ya da olumsuz olduğunu söyleyen sözcükler; kısaltmada görünmez kalırsa ayrıca belirtilir
SART = re.compile(r'hari[çc](?!en)|d[ıi][şs][ıi]nda|gluten(?:li|\s+i[çc]er(?!mez|me[ym]))|de[ğg]il|almay|kullanmay|t[üu]ketmey|yasak|dikkat|'
                  r'oku(?:ma|y)|ko[şs]ul|[şs]art|yaz(?:an|arsa|[ıi]yorsa)|sadece|yaln[ıi]z', re.I)


def oku(yol):
    return json.load(open(yol, encoding='utf-8'))


# ---------------------------------------------------------------- metin ----
def kisalt(t, n=52):
    """Satır metnini bildirime sığdırır; sözcüğün ortasından kesmez."""
    t = re.sub(r'\s+', ' ', t or '').strip(' .;,')
    if len(t) <= n:
        return t
    k = t[:n - 1]
    k = k[:k.rfind(' ')] if ' ' in k[n // 2:] else k
    return k.rstrip(' .;,(-') + '…'


def duz(t):
    return re.sub(r'\s+', ' ', t or '').strip(' .;,')


def degisim(e, t):
    """Metni değişen satır. Kısaysa bütünüyle: yeni metin eskisini içeriyorsa ("X" → "X (light hariç)") yalnız yenisi, yoksa "eski → yeni".
    Uzunsa başı ve yalnız değişen kısmı: satırın sonuna eklenen şart kesilip görünmez kalmasın."""
    e, t = duz(e), duz(t)
    if t.startswith(e) and len(t) <= SATIR:
        return t
    if len(e) + len(t) <= SATIR:
        return e + ' → ' + t
    a, b = e.split(), t.split()
    i = j = 0
    while i < min(len(a), len(b)) and a[i].rstrip('.,;') == b[i].rstrip('.,;'):
        i += 1
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    bas, eski, yeni = (' '.join(x) for x in (b[:i], a[i:len(a) - j], b[i:len(b) - j]))
    bas = kisalt(bas, 34)
    if not eski:
        return (bas + ' ' + kisalt(yeni, 70)).strip()
    if not yeni:
        return bas + ' (kalkan: ' + kisalt(eski.strip('() '), 60) + ')'
    return (bas.rstrip('…') + '…: ' if bas else '') + '“' + kisalt(eski, 40) + '” → “' + kisalt(yeni, 50) + '”'


def ne(x):
    """Satır düz bir onay değilse ne olduğu ("okumadan almayınız" bölümünde, uyarı, kategorinin notu); bölümü değiştiyse yeni durumu."""
    k = x.get('k', 'ok')
    if 'ek' not in x:
        return TUR.get(k, '')
    if k == 'ok':
        return KALKTI.get(x['ek'], '')
    return ', '.join(filter(None, ['artık onaylı değil' if x['ek'] == 'ok' else '', '' if k == 'note' else TUR[k]]))


def ayrinti(x, kat):
    """Satırın yanında, parantez içinde yazılacaklar: kategorisi (değiştiyse eskisi → yenisi; yoksa yalnız metin tek başına anlaşılmıyorsa) ve ne olduğu."""
    c = kat.get(x['c'], '')
    if 'ec' in x:   # "etiketi okunacak firmalar" bölümüne geçtiyse eski kategorisi yeter: yenisini ne() söyler
        c = ' → '.join(y for y in (kat.get(x['ec'], ''), '' if x['c'] == 'etiket-oku' else c) if y)
    elif len(duz(x['t']).split()) > 2:   # "Sek", "Pınar Labne": hangi ürün olduğu kategoriden anlaşılır
        c = ''
    return [y for y in (c, ne(x)) if y]


def bildirim(e, kat=None):
    """Bir değişiklik kaydından {anahtar, baslik, metin}. kat: kategori numarası → adı."""
    kat = kat or {}
    cikan, degisen, eklenen = (sorted(e.get(k) or [], key=lambda x: SIRA[x['s']]) for k in ('removed', 'changed', 'added'))   # karar veren listeler önce
    listeler = sorted({x['s'] for x in cikan + degisen + eklenen}, key=SIRA.get)
    adlar = [LISTE[s] for s in listeler]
    if len(adlar) == 1:
        baslik = adlar[0] + ' listesi değişti'
    else:
        baslik = ', '.join(adlar[:-1]) + ' ve ' + adlar[-1] + ' listeleri değişti'

    def yaz(x):
        nt = x.get('k') == 'note' and 'ek' not in x   # kategorinin notu: Tereyağı notu “Tüm markalar serbesttir”
        t = degisim(x['e'], x['t']) if x.get('e') and duz(x['e']) != duz(x['t']) else kisalt(x['t'], SATIR if nt else 60)
        if nt:
            t = (kat.get(x['c'], '') + ' notu “' + re.sub(r'^\(([^()]*)\)?$', r'\1', t) + '”').strip()
        ek = ['şartlı: tamamını okuyun'] if SART.search(x['t']) and not SART.search(t) else []   # "… Gluten içeriyor", "… hariç" kesilen kısımda kaldı
        ek += ([] if nt else ayrinti(x, kat)) + ([KISA[x['s']]] if len(adlar) > 1 else [])
        return t + (' (' + ', '.join(ek) + ')' if ek else '')

    def bolum(ad, ls, goster):
        if not ls:
            return []
        fazla = len(ls) - goster
        return [ad + ' (' + str(len(ls)) + '): ' + '; '.join(yaz(x) for x in ls[:goster]) + (' ve ' + str(fazla) + ' satır daha' if fazla > 0 else '')]
    for goster in (3, 2, 1):   # her bölümden en çok üç ad; sığmazsa daha az (ad ortasından kesilmez)
        metin = '\n'.join(bolum('Çıkarılan', cikan, goster) + bolum('Değişen', degisen, goster) + bolum('Eklenen', eklenen, goster))
        if len(metin) <= METIN:
            break
    # aynı değişiklik hep aynı anahtarı alır: sıra ya da ek alanlar (numara, marka) anahtarı değiştirmez
    oz = json.dumps([sorted([x['s'], x['c'], x.get('k', ''), x.get('ec', ''), x.get('e', ''), x['t']] for x in ls) for ls in (cikan, degisen, eklenen)], ensure_ascii=False)
    return {'anahtar': 'liste|' + e['date'] + '|' + hashlib.sha256(oz.encode('utf-8')).hexdigest()[:12],
            'baslik': baslik[:80], 'metin': metin[:METIN]}


def kategoriler(data):
    return {c['id']: c['n'] for c in data.get('cats') or []}


def yeni_kayitlar(data, bugun=None, enaz=0):
    """Son günlerin değişiklikleri, eskiden yeniye (yayını bir gün geciken değişiklik de atlanmaz). enaz: en az kaç günlük olanlar."""
    bugun, kat = bugun or datetime.datetime.now(TR).date(), kategoriler(data)
    son = [e for e in data.get('changes') or [] if (e.get('added') or e.get('removed') or e.get('changed'))
           and enaz <= (bugun - datetime.date.fromisoformat(e['date'])).days < GUN_SINIRI]
    return [bildirim(e, kat) for e in reversed(son)]


# --------------------------------------------------------------- sunucu ----
def istek(yontem, yol, govde=None, sifreli=True):
    api = (os.environ.get('BIZIM_API') or '').rstrip('/')
    if not api:
        raise RuntimeError('BIZIM_API tanımlı değil')
    r = urllib.request.Request(api + yol, method=yontem, data=None if govde is None else json.dumps(govde).encode('utf-8'),
                               headers={'User-Agent': 'GlutensizKontrol/1.0 (gunluk kontrol)', 'Accept': 'application/json'})
    if govde is not None:
        r.add_header('Content-Type', 'application/json')
    if sifreli:
        sifre = os.environ.get('BIZIM_SIFRE') or ''
        if not sifre:
            raise RuntimeError('BIZIM_SIFRE tanımlı değil')
        r.add_header('Authorization', 'Bearer ' + urllib.parse.quote(sifre.strip(), safe=''))
    son = None
    for deneme in range(3):
        if deneme:
            time.sleep(float(os.environ.get('DUYUR_BEKLE', '10')) * deneme)
        try:
            with urllib.request.urlopen(r, timeout=60) as x:
                return json.loads(x.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            son = RuntimeError(f'{yontem} {yol}: HTTP {e.code}')
            if e.code < 500 and e.code != 429:   # yeniden denemek düzeltmez
                break
        except (urllib.error.URLError, OSError, ValueError) as e:
            son = RuntimeError(f'{yontem} {yol}: {type(e).__name__}')
    raise son


def gun_farki(iso):
    t = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00'))
    return (datetime.datetime.now(TR) - t).total_seconds() / 86400


def son_kontrol(data):
    """Son tam kontrol: sunucudaki günlük kayıt; ulaşılamazsa depodaki (haftalık) tarih."""
    try:
        k = istek('GET', '/durum', sifreli=False).get('kontrol')
    except Exception as e:
        print(f'::warning::Son kontrol tarihi sunucudan okunamadı ({e}); depodaki tarih kullanıldı.', file=sys.stderr)
        k = None
    return max(filter(None, [k, data.get('checked') or data.get('generated')]), key=lambda x: -gun_farki(x))


def canli(data, adres, bekle=0):
    """Yayındaki data.json depodakiyle aynı mı? (yayın testte ya da yolda kaldıysa anlaşılır)"""
    son = time.time() + bekle
    while True:
        d = canli_bir(data, adres)
        if d == 'ayni' or time.time() >= son:
            return d
        time.sleep(min(15, max(0.1, son - time.time())))


def canli_bir(data, adres):
    try:
        r = urllib.request.Request(adres.rstrip('/') + '/data.json?d=' + str(time.time_ns()), headers={   # aradaki önbellek eskisini vermesin
            'User-Agent': 'GlutensizKontrol/1.0 (yayin denetimi)', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(r, timeout=60) as x:
            y = json.loads(x.read().decode('utf-8'))
        return 'ayni' if y.get('generated') == data.get('generated') else 'eski'
    except Exception as e:
        print(f'::warning::Yayındaki liste okunamadı ({type(e).__name__}).', file=sys.stderr)
        return 'bilinmiyor'


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    is_, data = sys.argv[1], oku(sys.argv[2])
    if is_ == 'metin':
        for b in yeni_kayitlar(data):
            print(b['anahtar'], '|', b['baslik'], '\n' + b['metin'] + '\n')
    elif is_ == 'yas':
        print(int(gun_farki(son_kontrol(data))))
    elif is_ == 'saat':
        print(int(gun_farki(data['generated']) * 24))
    elif is_ == 'tarih':
        data['checked'] = son_kontrol(data)
        with open(sys.argv[2], 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        print('Son tam kontrol:', data['checked'])
    elif is_ == 'canli':
        print(canli(data, sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 0))
    elif is_ == 'kontrol':
        try:
            j = istek('POST', '/durum', {'liste': data['generated']})
            print('Son kontrol tarihi yazıldı:', j.get('kontrol'))
        except Exception as e:
            print(f'::warning::Son kontrol tarihi sunucuya yazılamadı ({e}); yarın yeniden denenecek.')
    elif is_ == 'liste':
        kayitlar = yeni_kayitlar(data, enaz=int(sys.argv[3]) if len(sys.argv) > 3 else 0)
        if not kayitlar:
            print('Bildirilecek yeni değişiklik yok.')
        for b in kayitlar:
            try:
                j = istek('POST', '/duyur', b)
                print(b['baslik'], '→', 'yeni' if j.get('yeni') else 'daha önce bildirildi', '· gönderildi', j.get('gonderildi'), '· kalan', j.get('kalan'))
            except Exception as e:
                print(f'::warning::Değişiklik telefonlara bildirilemedi ({e}); yarınki kontrol yeniden dener.')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
