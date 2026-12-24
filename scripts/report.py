#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Günlük kontrolün sonucunu GitHub bildirimi (issue) metnine çevirir.

Kullanım: python3 -I scripts/report.py <build_klasörü> <site_adresi> [<son tam kontrolden bu yana geçen gün>]
Çıktı:    <build>/issue_title.txt, <build>/issue.md, <build>/kind.txt
kind: "degisiklik" (eklenen/çıkarılan satır var), "sessiz" (bildirim gerekmiyor),
      "kaynak-hatasi" (kaynak BEKLE gündür alınamıyor), "supheli" (yayınlanmadı)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # "python3 -I" ile çalışınca da duyur.py bulunsun
from duyur import duz, ne  # noqa: E402

AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
ADLAR = {'ist_gida': 'İstanbul gıda', 'ist_ilac': 'İstanbul ilaç', 'ist_kozmetik': 'İstanbul bakım-kozmetik',
         'ist_takviye': 'İstanbul takviye', 'ank': 'Ankara',
         'chd_gida': 'Çölyak Hastaları yiyecek', 'chd_icecek': 'Çölyak Hastaları içecek',
         'chd_ilac': 'Çölyak Hastaları ilaç', 'chd_kafe': 'Çölyak Hastaları belediye kafeleri',
         'chd_mekan': 'Çölyak Hastaları mekânlar'}
SRC = {'ist': 'İST', 'ank': 'ANK', 'chd': 'ÇHD'}
BEKLE = 3   # kontrol her gün yapılır: dernek sitesinin bir iki gün açılmaması bildirilmez, ertesi gün yeniden denenir


def tarih(iso):
    try:
        y, m, d = iso[:10].split('-')
        return f'{int(d)} {AYLAR[int(m) - 1]} {y}'
    except Exception:
        return iso


def main():
    b, site = sys.argv[1], sys.argv[2]
    gecen = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].strip('-').isdigit() else BEKLE
    s = json.load(open(os.path.join(b, 'summary.json'), encoding='utf-8'))
    action = s['action']
    missing = [ADLAR.get(k, k) for k in s.get('missing', [])]
    cats = {}
    data = None
    if os.path.exists(os.path.join(b, 'data.json')):
        data = json.load(open(os.path.join(b, 'data.json'), encoding='utf-8'))
        cats = {c['id']: c['n'] for c in data['cats']}
    kind, title, body = 'sessiz', '', []

    if action == 'publish' and data:
        ch = (data.get('changes') or [None])[0]
        today = data['generated'][:10]
        degisen = [dict(x, t=f"{x['e']} → {x['t']}" if duz(x['e']) != duz(x['t']) else x['t']) for x in (ch or {}).get('changed', [])]
        if ch and ch.get('date') == today and (ch['added'] or ch['removed'] or degisen):
            kind = 'degisiklik'
            title = f"Listelerde değişiklik: {tarih(today)} (+{len(ch['added'])} / −{len(ch['removed'])}" + (f' / {len(degisen)} değişen)' if degisen else ')')
            body.append(f'Dernek listeleri kontrol edildi, aşağıdaki satırlar değişti. Sayfa güncellendi: {site}')
            for label, rows in (('Çıkarılan', ch['removed']), ('Değişen', degisen), ('Eklenen', ch['added'])):
                if rows:
                    body.append(f'\n**{label} ({len(rows)})**')
                    for x in rows[:150]:
                        yer = (cats.get(x['ec'], x['ec']) + ' → ' if 'ec' in x else '') + cats.get(x['c'], x['c'])
                        body.append(f"- {SRC.get(x['s'], x['s'])} · {yer} — {x['t']}" + (f' ({ne(x)})' if ne(x) else ''))
                    if len(rows) > 150:
                        body.append(f'- … ve {len(rows) - 150} satır daha (tamamı sayfadaki “Son değişiklikler” bölümünde)')
            src = s.get('sources', {})
            dates = [f"{ADLAR.get(k, k)}: {v.get('previous', '?')} → {v['modified']}" for k, v in src.items() if v.get('changed')]
            if dates:
                body.append('\nSayfası düzenlenen kaynaklar: ' + '; '.join(dates))
        if s.get('esler'):   # satır listede değişti: elle verilen eş artık kullanılmıyor, ürün "tek listede" görünebilir
            kind = 'degisiklik'
            title = title or f"Listelerde değişiklik: {tarih(today)}"
            body.append(f"\n**Elle eşlenen {len(s['esler'])} satır listede değişti; eşi yeniden okunmalı** (`raw/esler.json`):")
            body += [f'- {t}' for t in s['esler'][:20]]
    elif action == 'abort':
        kind = 'supheli'
        title = 'Günlük kontrol: şüpheli veri, yayınlanmadı'
        body.append(s.get('reason', ''))
        body.append('\nDerneklerden birinin sayfa yapısı değişmiş olabilir. Sayfadaki liste olduğu gibi kaldı; '
                    'ayrıştırıcının güncellenmesi gerekiyor.')
    elif action in ('partial', 'no_change'):
        kind = 'kaynak-hatasi'
        title = 'Günlük kontrol: kaynak sayfa alınamıyor'
        body.append(f'Alınamayan: {", ".join(missing)}. Son tam kontrolün üstünden {gecen} gün geçti.')
        body.append('Sayfadaki liste olduğu gibi kaldı; “Son kontrol” tarihi ilerletilmedi. Her gün yeniden denenir; '
                    'sayfalar yeniden alınınca bu bildirim kendiliğinden kapanır.')

    bilgi = [ADLAR.get(k, k) for k in s.get('missing_bilgi', [])]
    if bilgi and kind in ('degisiklik', 'sessiz'):
        body.append('\nBilgi amaçlı listeden alınamayan: ' + ', '.join(bilgi) + ' (önceki sürüm kullanıldı).')
    if s.get('chd_note'):
        if kind == 'sessiz' and not missing:   # listede başka değişiklik yok: yine de haber verilir (açık bildirim varsa haftada bir)
            kind, title = 'supheli', 'Günlük kontrol: Çölyak Hastaları listesi okunamadı'
        body.append('\n' + s['chd_note'])
    if missing and kind == 'degisiklik':
        body.append('\nNot: ' + ', '.join(missing) + ' bugün alınamadı; o kaynaklar için önceki sürüm kullanıldı '
                    've “Son kontrol” tarihi ilerletilmedi.')
    if kind == 'sessiz' and missing:
        kind = 'kaynak-hatasi'
        title = 'Günlük kontrol: kaynak sayfa alınamıyor'
        body.append(f'Alınamayan: {", ".join(missing)}. Diğer kaynaklar işlendi. Son tam kontrolün üstünden {gecen} gün geçti.')
    if kind == 'kaynak-hatasi' and gecen < BEKLE:
        print(f'Alınamayan kaynak: {", ".join(missing)} · son tam kontrol {gecen} gün önce; {BEKLE}. günde bildirilecek.')
        kind = 'sessiz'
    open(os.path.join(b, 'kind.txt'), 'w').write(kind)
    open(os.path.join(b, 'issue_title.txt'), 'w', encoding='utf-8').write(title)
    open(os.path.join(b, 'issue.md'), 'w', encoding='utf-8').write('\n'.join(body) + '\n')
    print(kind, '|', title)


if __name__ == '__main__':
    main()
