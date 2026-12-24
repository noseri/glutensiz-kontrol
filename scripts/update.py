#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Glutensiz Kontrol — günlük güncelleme yardımcısı

Kullanım:
  python3 -I update.py <yeni_ank.json> <yeni_ist.json> <onceki_pages.json> <onceki_data.json> <pipeline.py> <cikti_klasoru> [<yeni_chd.json>]

<yeni_ank.json>  Tarayıcıdan alınan Ankara sayfası: WordPress REST yanıtı ([page] ya da {"body":[page]})
                 veya araç çıktısının kaydedildiği dosya ([{"type":"text","text":"..."}]). Yoksa "-" yazın.
<yeni_ist.json>  İstanbul sayfaları: {"ist_gida": [page], "ist_ilac": [page], "ist_kozmetik": [page],
                 "ist_takviye": [page]} (eksik anahtar olabilir) ya da araç çıktısı dosyası. Yoksa "-".
<yeni_chd.json>  Çölyak Hastaları Derneği sayfaları (fetch.py chd.json): {"chd_gida": [page], ...}. İsteğe bağlı.
                 Bu liste bilgi amaçlıdır: alınamaması "son kontrol" tarihini durdurmaz, önceki sürümü kullanılır;
                 içeriği değişmediyse önceki kaydı (ve tarihi) korunur, çünkü Google Sites düzenleme tarihi vermez.

Çıkış: <cikti_klasoru>/data.json, pages.json, summary.json
summary.json["action"]: "publish" (değişiklik var: data.json + pages.json yayınlanır),
  "checked_only" (tüm kaynaklar alındı, değişiklik yok: yalnız "son kontrol" tarihi güncellenir),
  "partial" (bazı kaynaklar alınamadı, alınanlarda değişiklik yok; yayınlanmaz),
  "no_change" (hiçbir kaynak alınamadı; yayınlanmaz) ya da "abort" (şüpheli veri; yayınlanmaz).
Bazı kaynaklar alınamadığında değişiklik yine yayınlanır ama "son kontrol" tarihi ilerletilmez;
alınamayanlar summary["missing"] içinde listelenir.
"""
import datetime
import importlib.util
import json
import os
import sys

CORE = ['ist_gida', 'ist_ilac', 'ist_kozmetik', 'ist_takviye', 'ank']          # karar veren iki dernek
CHD = ['chd_gida', 'chd_icecek', 'chd_ilac', 'chd_kafe', 'chd_mekan']          # bilgi amaçlı üçüncü dernek
KEYS = CORE + CHD
MIN_LEN = {'ist_gida': 20000, 'ist_ilac': 5000, 'ist_kozmetik': 800, 'ist_takviye': 1500, 'ank': 40000,
           'chd_gida': 30000, 'chd_icecek': 3000, 'chd_ilac': 100000, 'chd_kafe': 2000, 'chd_mekan': 5000}
SRC_LABEL = {'ist': 'İST ', 'ank': 'ANK ', 'chd': 'ÇHD '}


def unwrap(path):
    """Düz JSON, REST yanıtı veya araç çıktısı sarmalayıcısını aç."""
    if not path or path == '-' or not os.path.exists(path):
        return None
    raw = open(path, encoding='utf-8').read().strip()
    try:
        v = json.loads(raw)
    except Exception:
        return None
    for _ in range(4):
        if isinstance(v, list) and v and isinstance(v[0], dict) and v[0].get('type') == 'text' and 'text' in v[0]:
            t = v[0]['text']
            cut = t.rfind('\n\n(captured at origin')
            if cut != -1:
                t = t[:cut]
            try:
                v = json.loads(t)
            except Exception:
                return None
            continue
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except Exception:
                return None
            continue
        break
    return v


def as_page(v):
    """[page] / {"body":[page]} / page -> page dict ya da None"""
    if isinstance(v, dict) and 'body' in v:
        v = v['body']
    if isinstance(v, dict) and 'txt' in v:
        try:
            v = json.loads(v['txt'])
        except Exception:
            return None
    if isinstance(v, list):
        v = v[0] if v else None
    if isinstance(v, dict) and isinstance(v.get('content'), dict) and 'rendered' in v['content'] and v.get('modified'):
        return v
    return None


def main():
    ank_p, ist_p, prev_pages_p, prev_data_p, pipe_p, out_dir = sys.argv[1:7]
    chd_p = sys.argv[7] if len(sys.argv) > 7 else '-'
    os.makedirs(out_dir, exist_ok=True)
    prev_pages = json.load(open(prev_pages_p, encoding='utf-8'))
    prev_data = json.load(open(prev_data_p, encoding='utf-8'))

    fresh = {}
    a = as_page(unwrap(ank_p))
    if a:
        fresh['ank'] = a
    ist = unwrap(ist_p)
    if isinstance(ist, dict):
        for k in CORE[:4]:
            pg = as_page(ist.get(k))
            if pg:
                fresh[k] = pg
    chd = unwrap(chd_p)
    if isinstance(chd, dict):
        for k in CHD:
            pg = as_page(chd.get(k))
            if pg:
                fresh[k] = pg

    pages, report = {}, {}
    for k in KEYS:
        old = (prev_pages.get(k) or [None])[0]
        new = fresh.get(k)
        if new and len(new['content']['rendered']) >= MIN_LEN[k]:
            if k in CHD:   # Google Sites tarih vermez: içerik aynıysa önceki kayıt ve tarihi kalır
                changed = old is None or new['content']['rendered'] != old['content']['rendered']
                pages[k] = [new if changed else old]
            else:
                changed = new['modified'] != old['modified'] or new['content']['rendered'] != old['content']['rendered']
                pages[k] = [new]
            report[k] = {'fetched': True, 'changed': changed, 'modified': pages[k][0]['modified'][:10],
                         'previous': old['modified'][:10] if old else None}
        elif old:
            pages[k] = [old]
            report[k] = {'fetched': False, 'changed': False, 'modified': old['modified'][:10],
                         'note': 'alınamadı ya da çok kısa; önceki sürüm kullanıldı' if new is None else 'çok kısa yanıt; önceki sürüm kullanıldı'}
        else:
            report[k] = {'fetched': False, 'changed': False, 'modified': None, 'note': 'alınamadı; önceki sürüm yok'}

    summary = {'sources': report}
    summary['missing'] = [k for k in CORE if not report[k]['fetched']]
    summary['missing_bilgi'] = [k for k in CHD if not report[k]['fetched']]
    all_fetched = not summary['missing']
    any_change = any(r['changed'] for r in report.values())
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).isoformat(timespec='minutes')

    def degisiklik_yok():
        # içerik aynı: yalnızca "son kontrol" tarihini güncelle (sayfa listelerin güncel olduğunu göstersin)
        if all_fetched:
            summary['action'] = 'checked_only'
        else:
            summary['action'] = 'partial' if any(report[k]['fetched'] for k in CORE) else 'no_change'
        if summary['action'] == 'checked_only':
            prev_data['checked'] = now
            with open(os.path.join(out_dir, 'data.json'), 'w', encoding='utf-8') as f:
                json.dump(prev_data, f, ensure_ascii=False, separators=(',', ':'))
        json.dump(summary, open(os.path.join(out_dir, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    if not any_change:
        return degisiklik_yok()

    spec = importlib.util.spec_from_file_location('gk_pipeline', pipe_p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # değişiklikler, önceki sayfaların bugünkü kodla derlenmişine göre bulunur (okuyucu kodundaki düzeltme "liste değişti" sayılmasın)
    onceki = mod.build(prev_pages, prev_data)[0] if all(prev_pages.get(k) for k in CORE) else None
    data, _ = mod.build(pages, prev_data, onceki)
    summary['esler'] = list(mod.DUSEN)   # metni değiştiği için kullanılamayan elle eşler (raw/esler.json)

    def ok_count(d, src):   # {'': bütün onaylı satırlar, 'gida': …, 'ilac': …}
        dom, n = {c['id']: c['d'] for c in d['cats']}, {'': 0}
        for l in d['lines']:
            if l['s'] == src and l['k'] == 'ok':
                n[''] += 1
                n[dom.get(l['c'])] = n.get(dom.get(l['c']), 0) + 1
        return n

    def eriyen(once, sonra):
        """Onaylı satırlarının çoğu birden kaybolan bölüm: (eski, yeni) ya da None. Bütün listede ve 100 satırdan büyük bölümlerde %40'tan,
        küçük bölümlerde (30-100 satır) %70'ten fazlası: yalnız bir sayfa okunamaz hâle gelirse öbürlerinin çokluğu bunu gizlemesin."""
        return next(((o, sonra.get(d, 0)) for d, o in once.items() if o and (
            (d == '' or o >= 100) and sonra.get(d, 0) < 0.6 * o or o >= 30 and sonra.get(d, 0) < 0.3 * o)), None)

    def onaya_donen(s):
        """Önceki listede yalnız "etiketi okunacak" ya da uyarı olarak geçip şimdi onaylı görünen satır sayısı: bir bölümün başlığı tanınmaz
        hâle gelirse altındaki satırlar onaylıymış gibi çıkar."""
        def adlar(d, *tur):
            return {mod.norm(l['t']) for l in d['lines'] if l['s'] == s and l['k'] in tur}
        once = onceki or prev_data
        return len((adlar(data, 'ok') & adlar(once, 'read', 'warn')) - adlar(once, 'ok'))
    onay = os.environ.get('GK_ONAY') == 'true'   # sayfaya bakılıp değişikliğin gerçek olduğu görüldü (update.yml, elle çalıştırma)
    srcs = ['ist', 'ank'] + (['chd'] if any(l['s'] == 'chd' for l in prev_data['lines']) else [])
    counts = {s: (ok_count(prev_data, s), ok_count(data, s)) for s in srcs}
    bozuk = eriyen(*counts['chd']) if 'chd' in counts and not onay else None
    if bozuk:
        # bilgi amaçlı liste bozuk görünüyor: iki derneğin güncellemesini durdurmadan önceki ÇHD sayfalarıyla derle
        for k in CHD:
            if prev_pages.get(k):
                pages[k] = prev_pages[k]
        data, _ = mod.build(pages, prev_data, onceki)
        summary['chd_note'] = ('Çölyak Hastaları Derneği listesinde onaylı satır sayısı %40\'tan fazla düştü '
                               f'({bozuk[0]} → {bozuk[1]}); sayfa yapısı değişmiş olabilir, önceki sürüm kullanıldı.')
        counts['chd'] = (counts['chd'][0], ok_count(data, 'chd'))
        if not any(report[k]['changed'] for k in KEYS if k not in CHD):   # iki dernekte değişiklik yok: aynı liste her gün yeniden yayınlanmasın
            return degisiklik_yok()
    summary['ok_lines'] = {s: {'onceki': c[0][''], 'yeni': c[1]['']} for s, c in counts.items()}
    suspicious = [f'{s} ({e[0]} onaylı satır → {e[1]})' for s, e in ((s, eriyen(*c)) for s, c in counts.items() if s != 'chd') if e]
    suspicious += [f'{s} ({n} "etiketi okunacak" satır onaylı göründü)' for s, n in ((s, onaya_donen(s)) for s in ('ist', 'ank')) if n >= 5]
    if suspicious and not onay:
        summary['action'] = 'abort'
        summary['reason'] = 'Liste beklenmedik biçimde değişti: ' + ', '.join(suspicious) + \
                            '. Sayfanın düzeni değişmiş olabilir; yayınlanmadı. Dernek sayfasına bakın: değişiklik gerçekse Actions → ' \
                            'Günlük liste kontrolü → Run workflow → "Şüpheli görünüp durdurulan değişikliği yayınla".'
    else:
        summary['action'] = 'publish'
        if not all_fetched:   # eksik kaynak varken "son kontrol" tarihini ilerletme
            data['checked'] = prev_data.get('checked') or prev_data.get('generated')
        ch = data.get('changes') or []
        if ch and ch[0].get('date') == data['generated'][:10]:
            summary['added'] = len(ch[0]['added'])
            summary['removed'] = len(ch[0]['removed'])
            summary['added_sample'] = [SRC_LABEL.get(x['s'], '') + x['t'][:90] for x in ch[0]['added'][:15]]
            summary['removed_sample'] = [SRC_LABEL.get(x['s'], '') + x['t'][:90] for x in ch[0]['removed'][:15]]
            summary['changed'] = len(ch[0].get('changed', []))
            summary['changed_sample'] = [SRC_LABEL.get(x['s'], '') + x['e'][:60] + ' → ' + x['t'][:90] for x in ch[0].get('changed', [])[:15]]
        else:
            summary['added'] = summary['removed'] = summary['changed'] = 0
        with open(os.path.join(out_dir, 'data.json'), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        with open(os.path.join(out_dir, 'pages.json'), 'w', encoding='utf-8') as f:
            json.dump(pages, f, ensure_ascii=False)
    json.dump(summary, open(os.path.join(out_dir, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
