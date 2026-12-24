# -*- coding: utf-8 -*-
"""Mekânda ne yenir: mekân kartındaki "Ne yenir" satırı.

İki kaynaktan gelir:
1. raw/mekan_yemek.json: elle araştırılmış kayıtlar (mekânın kendi sayfası, belediye, tarihli haber, derneğin ürün
   satırı). Her kaydın kimin söylediği, bağlantısı ve tarihi vardır; kart bunu gösterir.
2. Mekânın listedeki notu yiyecek sayıyorsa o not ("Glutensiz mantı çeşitleri, …"). Kaynağı o listedir.
İkisi de yoksa alan boş kalır ve uygulama "yazmıyor, arayıp sorun" der: tahmin yazılmaz.

Mekâna eklenen alan: ye = {y: yiyecekler, u: uyarı, s: 1 (satış yeri), tam: 1, k: [[kim söylüyor, bağlantı, YYYY-AA], …]}
Elle kayıt mekânın kalıcı numarasına (n) bağlıdır; ili ya da adı tutmazsa kullanılmaz (yanlış mekâna yazılmasın diye).
Derneğin ürün satırına dayanan kayıt (liste), satır listeden çıkınca kendiliğinden düşer.
Bu bilgi yardımcıdır: dosya ya da bir kayıt bozuksa yalnız o atlanır ve bildirilir, dernek listesinin yayını durmaz.
"""
import json
import os
import re
import sys

from .mekan import ROOT, _base
from .metin import clean, norm, tr_lower, tr_title

KAYIT = os.path.join(ROOT, 'raw', 'mekan_yemek.json')

_YEMEK = re.compile(
    r'\b(?:manti|pisi|makarna|salata|(?:cup ?)?kek|cake|cheesecake|brownie|kurabiye|kunefe|(?:cig ?)?kofte|doner|tost|tavuk|izgara|'
    r'baklava|kadayif|ekmek|pizza|lahmacun|pide|kebap|kebab|balik|muhallebi|sutlac|kazandibi|keskul|hambu?i?rger|hamburger|burger|'
    r'cheeseburger|pilav|lokum|pasta|simit|pogaca|steak|sandvic|lokma|dondurma|waffle|kahvalti|corba|patates|tatli|atistirmalik|'
    r'borek|gozleme|durum|kruvasan|kumpir)\w*')
# paketli ürün satan yer: "Paketli ürünler", "glutensiz market ürünleri", "… ürünleri bulunmaktadır", "… bayiidir"
_SATIS = re.compile(r'\bpaketli\b|\bmarket urun|\burunler\w* bayi|\bdondurulmus urunler')
_URUNLERI = re.compile(r'\burunler\w*(?: \w+){0,3} (?:var\b|mevcut|bulunmakt)')   # "Sevgi Fırınının ürünleri bulunmaktadır"
_SATIS_AD = re.compile(r'\b(?:market|gross?|bakkal|sarkuteri|lokman hekim|yoresel urunler|gurme|gida|dogal organik|lokum atolyesi|halk ekmek baskent)\b')
_TAM_NOT = re.compile(r'(?:butun|tum|sadece) (?:urunleri? )?glutensiz(?: urunler?)?')
# yiyecek adı geçse de "ne yenir" olmayan not: uyarı, şube listesi, telefon, olumsuz cümle
_DEGIL = re.compile(r'\b(?:degil\w*|yok(?:tur)?|hassasiyet\w*|icer(?:ir|iyor|mekte|ebilir)\w*)\b|^sube(?:ler)?\b')


def yemek_notu(v, n):
    """Listedeki not yiyecekleri sayıyor mu? → 'y' (yenir), 's' (satılır) ya da None."""
    t = norm(n)
    if _DEGIL.search(t):
        return None
    ad = (norm(v.get('ad')).split() or [''])[0]
    if t.split()[:1] == [ad] and 'glutensiz' not in t:   # şubenin adı: "Bağ Burger Kafe Demirkapı"
        return None
    satis = bool(_SATIS.search(t))
    if not satis and not _YEMEK.search(t) and not _URUNLERI.search(t):
        return None
    return 's' if satis or _SATIS_AD.search(norm(v.get('ad'))) else 'y'


# kaynaktaki yazım yanlışları (yalnız görünen metin)
_YAZIM = [(re.compile(a), b) for a, b in (
    (r'\bpiiza\b', 'pizza'), (r'\bHambuırger\b', 'hamburger'), (r'\bFirin\b', 'Fırın'), (r'\b([Ss])akizli\b', r'\1akızlı'),
    (r'\blavas göturup\b', 'lavaş götürüp'), (r'\bbulunmaktdır\b', 'bulunmaktadır'), (r'\bekmeginizle\b', 'ekmeğinizle'),
    (r'\bcheese cake tatları\b', 'cheesecake'), (r'\bcup kek\b', 'cupcake'),
    (r'\bsezar salata ayrı bir yerde ekmekler sevgi fırını glutensizden\b', 'sezar salata (ayrı bir yerde), ekmekler Sevgi Fırını’ndan'),
    (r'\bızgara ürünleri balık ürünleri glutensiz tatlılar\b', 'ızgara, balık, glutensiz tatlılar'),
    (r'\bProfiterol supangle hariç Sütlü tatlılar\b', 'Sütlü tatlılar (profiterol ve supangle hariç)'))]


def _cumle(t):
    """Not metni cümle düzeninde: "GLUTENSİZ TOST" → "Glutensiz tost"; "Açıklama : Tavukgöğsü" → "Tavukgöğsü"."""
    t = re.sub(r'^\s*Açıklama\s*:\s*', '', clean(t))
    t = re.sub(r'\s+([,;.])', r'\1', t)
    t = re.sub(r'(?<=\w)\(', ' (', re.sub(r'([,;])(?=[^\s\d])', r'\1 ', t)).strip(' .,;')
    if t.startswith('(') and t.endswith(')'):
        t = t[1:-1].strip()
    if t and not re.search('[a-zçğıöşü]', t):
        t = tr_lower(t)
    for a, b in _YAZIM:
        t = a.sub(b, t)
    return tr_title(t[:1]) + t[1:] if t else t


def kayitlar(yol=KAYIT):
    """Elle araştırılmış kayıtlar; dosya yoksa ya da okunamıyorsa boş."""
    try:
        with open(yol, encoding='utf-8') as f:
            return list(json.load(f)['mekan'])
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('mekan_yemek.json okunamadı, "Ne yenir" kayıtları kullanılmıyor:', repr(e), file=sys.stderr)
        return []


def _liste_kaynagi(r, lines, srcs):
    """Kayıt derneğin ürün satırlarına dayanıyorsa kaynağı: ["Ankara listesi", bağlantı, YYYY-AA]; satırlardan biri çıkmışsa None."""
    src, marka, turler = r['liste']
    var = {ln['cat'] for ln in lines if ln['src'] == src and ln.get('brand') == marka and ln['kind'] == 'ok'}
    if not set(turler) <= var or src not in srcs:
        return None
    p = srcs[src]['pages'][0]
    return [srcs[src]['city'] + ' listesi', p['url'], (p.get('modified') or '')[:7]]


def _not_kaynagi(v, srcs):
    """Listedeki notun kaynağı: not taşıyan iki listeden (ÇHD, Ankara) mekânın geçtiği. İkisinde de geçiyorsa hangisi olduğu bilinmez: None."""
    k = [x for x in v.get('k', []) if x in ('chd', 'ank')]
    if len(k) != 1 or k[0] not in srcs:
        return None
    s = srcs[k[0]]
    if k[0] == 'ank':
        p = s['pages'][0]
        return [s['city'] + ' listesi', p['url'], (p.get('modified') or '')[:7]]
    aranan = 'kafeler' if v.get('tur') == 'kafe' else 'mekanlar'
    p = next((p for p in s['pages'] if p['url'].endswith(aranan)), {})
    return [s['name'] + ' listesi', p.get('url', ''), (p.get('modified') or '')[:7]]


def _kayit(r, by, lines, srcs):
    """Bir elle kaydı mekânlarına yazar; kullanılamayan numaraları döndürür."""
    kalan = []
    k = [list(x) for x in r.get('kaynak') or []]
    if any(len(x) != 3 or not all(isinstance(y, str) for y in x) for x in k):
        raise ValueError('kaynak [kim, bağlantı, YYYY-AA] olmalı')
    if r.get('liste'):
        lk = _liste_kaynagi(r, lines, srcs)
        k = [lk] + k if lk else None
    ye = {a: r[b] for a, b in (('y', 'ne'), ('u', 'uyari'), ('s', 'satis'), ('tam', 'tam')) if r.get(b)}
    if not all(isinstance(ye.get(a, ''), str) for a in 'yu'):
        raise ValueError('ne ve uyari metin olmalı')
    ad = set(_base({'il': r['il'], 'ad': r['ad']}).split())
    for n in r['n']:
        v = by.get(n)
        if k is None or not v or v['il'] != r['il'] or not set(_base(v).split()) & ad:
            kalan.append('%s %s (%s)' % (n, r['ad'], 'satırı listeden çıkmış' if k is None else 'mekân yok ya da adı tutmuyor'))
            continue
        v['ye'] = dict(ye, k=k)
    return kalan


def ne_yenir(vs, lines=(), srcs=None, kayit=None):
    """Mekânlara 'ye' alanını ekler. Döndürdüğü liste: kullanılamayan elle kayıtlar (mekân ya da dayandığı satır artık yok)."""
    srcs = srcs or {}
    by = {v['n']: v for v in vs if v.get('n')}
    kalan = []
    for r in kayitlar() if kayit is None else kayit:
        try:
            kalan += _kayit(r, by, lines, srcs)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
            kalan.append('%.80s (bozuk kayıt: %r)' % (r, e))
    for v in vs:
        nt = [(n, yemek_notu(v, n)) for n in v.get('not', [])
              if not (v.get('tam') and _TAM_NOT.fullmatch(norm(n)))]   # etikette zaten yazan cümle ikinci kez not olarak durmasın
        ys = [_cumle(n) for n, t in nt if t]
        if ys and not v.get('ye', {}).get('y'):
            kisa = all(len(y) <= 40 for y in ys)
            # kısa notlar tek satırda: "Glutensiz tost, tavuk ızgara, köfte ızgara"
            v.setdefault('ye', {})['y'] = ', '.join([ys[0]] + [tr_lower(y[:1]) + y[1:] for y in ys[1:]]) if kisa else '. '.join(ys)
            if any(t == 's' for _, t in nt):
                v['ye']['s'] = 1
            nk = _not_kaynagi(v, srcs)
            if nk:
                v['ye']['k'] = v['ye'].get('k', []) + [nk]
        v['not'] = [n for n, t in nt if not t]
        if not v['not']:
            v.pop('not')
    return kalan
