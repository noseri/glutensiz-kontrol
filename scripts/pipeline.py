#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Glutensiz Liste Birleştirici — işleme hattının giriş noktası

Kullanım:
  python3 -I pipeline.py pages.json data.json [onceki_data.json] [--tarihi-koru]

--tarihi-koru: kaynaklar yeniden çekilmeden derlenirken (ör. raw/mekan_yemek.json değişti) önceki "son kontrol" tarihi kalır.

pages.json biçimi (WordPress REST API sayfa nesneleri):
  {"ist_gida": [page], "ist_ilac": [page], "ist_kozmetik": [page],
   "ist_takviye": [page], "ank": [page]}

Çıktı: ön yüzün okuduğu data.json

Kod scripts/derle/ paketindedir; her katman yalnızca kendinden öncekileri kullanır:
  metin → kategoriler → markalar → ortak → ayristir → zenginlestir → esles → cikti
update.py, reports.py ve testler bu dosyayı yükler; aşağıdaki adlar onlar içindir.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # "python3 -I" ile çalışınca da derle/ bulunsun
from derle.cikti import PIPELINE_VERSION, build, assign_uids, diff_changes  # noqa: E402,F401
from derle.esles import DUSEN  # noqa: E402,F401
from derle.metin import clean, norm, compact, fuzzkey, tr_lower, tr_title, stem  # noqa: E402,F401


def main():
    yol = [a for a in sys.argv[1:] if a != '--tarihi-koru']
    pages = json.load(open(yol[0], encoding='utf-8'))
    prev = None
    if len(yol) > 2:   # kalıcı ürün ve mekân numaraları önceki dosyadan gelir: okunamıyorsa baştan numara vermek yerine dur
        with open(yol[2], encoding='utf-8') as f:
            prev = json.load(f)
    data, _ = build(pages, prev)
    if prev and '--tarihi-koru' in sys.argv:
        data.update({k: prev[k] for k in ('generated', 'checked') if k in prev})
    with open(yol[1], 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    n = data['lines']
    print('satır:', len(n), ' grup:', len(data['groups']), ' marka:', len(data['brands']))


if __name__ == '__main__':
    main()
