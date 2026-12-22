#!/usr/bin/env python3
"""Üçüncü dernek listesi (Çölyak Hastaları Derneği, ÇHD) ve mekânlar.

ÇHD bilgi amaçlıdır: satırları kartta görünür ama yeşil/sarı kararı değiştirmez. Tek istisna gluten uyarısıdır: bu dernek
iki listedeki bir ürün için "gluten içerir" diyorsa kart "Dernekler çelişiyor" der; markanın başka bir ürünü için diyorsa
("Kinder Bueno") marka araması yeşil değil "Dikkat: bazı ürünleri glutenli" gösterir.
Örnek satırlar tests/veri/chd_ekle.py ile test verisine eklenir.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import U, check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

KART = '#out article.card'
async def kart(pg, i=0):
    el = pg.locator(KART).nth(i)
    return {'cls': await el.get_attribute('class'), 'ad': await el.locator('.vt').inner_text(),
            'baslik': await el.locator('.vs > b.k').inner_text(), 'metin': await el.inner_text()}

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        for scheme in ['light', 'dark']:
            pg = await telefon(b, scheme=scheme)
            if scheme == 'light':
                # ---- renk anahtarı ve kaynaklar
                check('renk anahtarında "Bilgi" (gri) var', 'Bilgi' in await pg.locator('details.key .kg').inner_text())
                await pg.click('details.key summary'); await pg.wait_for_timeout(200)
                check('açıklama: üçüncü dernek rengi değiştirmez', 'rengi değiştirmez' in await pg.locator('details.key .legend').inner_text())
                await pg.click('details.key summary')
                src = await pg.evaluate("[...document.querySelectorAll('.src-l a')].map(a => a.textContent)")
                check('kaynak listesinde Çölyak Hastaları sayfaları', sum('Çölyak Hastaları' in x for x in src) == 2, src)
                # yalnız ÇHD'de olan kategori: kutucuk karar vermez
                t = await pg.locator('.cat[data-cat=bebek]').inner_text()
                check('yalnız ÇHD kategorisi: "yalnız Çölyak Hastaları listesinde"', 'yalnız Çölyak Hastaları' in t and await pg.locator('.cat[data-cat=bebek] .meter').count() == 0, t)
                # ÇHD'nin "hepsi serbest" notu Ankara'nın "tüm markalar serbest" listesine karışmıyor
                t = await pg.evaluate("[...document.querySelectorAll('details.fold')].filter(d => d.querySelector('summary').innerText.includes('serbest')).map(d => d.textContent).join(' ')")
                check('ÇHD "hepsi serbest" notu Ankara\'nın serbest kategorilerine girmiyor', 'AKİDE' not in t)

                # ---- marka araması: onaylı ürünlerin yanında gluten uyarısı da varsa kart yeşil olmaz
                await ara(pg, 'kinder')
                k = await kart(pg)
                check('Kinder: Bueno ve Joy uyarılı, kart yeşil değil: "Dikkat: bazı ürünleri glutenli"', 'v-dk' in k['cls'] and k['baslik'] == 'Dikkat: bazı ürünleri glutenli', k['baslik'])
                check('Kinder: iki listede onaylı ürün sayısı yazıyor', 'iki listede onaylı' in k['metin'], k['metin'][:200])
                chd_rows = pg.locator(KART + ' li.li:has(.src.s-chd):visible')
                check('Kinder: ÇHD uyarıları görünür, iki listenin satırlarının altında', await chd_rows.count() == 2 and
                      await pg.evaluate("(() => { const li = [...document.querySelectorAll('#out article.card ul.ls > li.li')]; const i = li.findIndex(x => x.querySelector('.s-chd')); return i > 0 && li.slice(i).every(x => x.querySelector('.s-chd')); })()"))
                marks = await pg.evaluate("[...document.querySelectorAll('#out article.card li.li:has(.s-chd) .mk')].map(m => m.className + '|' + m.getAttribute('aria-label'))")
                check('Kinder: ÇHD uyarıları kırmızı, bilgi satırı gri işaretli', sum('m-no' in x for x in marks) == 2 and sum('m-chd' in x and 'rengi değiştirmez' in x for x in marks) == 1, marks)
                more = pg.locator(KART + ' details.chd-more')
                check('Kinder: ÇHD bilgi satırı kısaltılmış listede ("1 satır daha")', await more.count() == 1 and '1 satır daha' in await more.locator('summary').inner_text())
                await more.locator('summary').click(); await pg.wait_for_timeout(150)
                check('Kinder: açılınca "Kinder Chocolate Maxi" (ÇHD) görünüyor', 'Kinder Chocolate Maxi' in await more.inner_text())
                check('Kinder: kırmızı satırları almayın uyarısı', 'Kırmızı işaretli satırlardaki ürünleri almayın' in k['metin'])

                await ara(pg, 'kinder bueno')
                k = await kart(pg)
                check('"kinder bueno": yalnız ÇHD uyarısı eşleşti → "Gluten uyarısı var"', 'v-no' in k['cls'] and k['baslik'] == 'Gluten uyarısı var', k)
                check('"kinder bueno": kategori etiketi "Uyarı" (iki listenin yeşili değil)', await pg.locator(KART + ' .chip').first.inner_text() == 'Uyarı')

                # ---- çelişki
                await ara(pg, 'dimes')
                k = await kart(pg)
                check('Dimes: "Dernekler çelişiyor" (kırmızı), sarı değil', 'v-cf' in k['cls'] and k['baslik'] == 'Dernekler çelişiyor', k['baslik'])
                ank = pg.locator(KART + ' li.li:has(.cx)')
                check('Dimes: Ankara satırında kırmızı üçgen ve ÇHD\'nin sözü', await ank.count() == 1 and 'm-no' in await ank.locator('.mk').get_attribute('class')
                      and 'Dimes 7/24 karışık meyve suyu gluten içerir' in await ank.locator('.cx').inner_text())
                check('Dimes: ÇHD uyarısı ikinci kez satır olarak yazılmıyor', 'gluten içerir' not in ' '.join(await pg.locator(KART + ' li.li:has(.s-chd)').all_inner_texts()))
                check('Dimes: kategori etiketi "Dernekler çelişiyor"', 'Dernekler çelişiyor' in ' '.join(await pg.locator(KART + ' .chip').all_inner_texts()))
                check('Dimes: süt kategorisi yine "Sadece Ankara"', 'Sadece Ankara' in ' '.join(await pg.locator(KART + ' .chip').all_inner_texts()))
                v = await axe_ihlal(pg, '#out')
                check('erişilebilirlik (çelişki kartı): ihlal yok', not v, v)

                # ---- yalnız ÇHD'de olan ürün: gri bilgi kartı
                await ara(pg, 'laktamil')
                k = await kart(pg)
                check('Laktamil: gri "bilgi" kartı, yeşil/sarı değil', 'v-bilgi' in k['cls'] and k['baslik'] == 'Yalnızca Çölyak Hastaları Derneği listesinde', k)
                check('Laktamil: "paketi inceleyerek" uyarısı', 'Paketi inceleyerek' in k['metin'])

                # ---- kategori sayfası
                await ara(pg, '')
                await pg.click('.cat[data-cat=bebek]'); await pg.wait_for_timeout(300)
                t = await pg.locator('#out').inner_text()
                check('kategori sayfası: "Yalnız Çölyak Hastaları listesinde (bilgi)" bölümü', 'Yalnız Çölyak Hastaları listesinde (bilgi)' in t and 'Laktamil' in t, t[:300])
                await pg.go_back(); await pg.wait_for_timeout(300)

                # ---- ilaç: barkod, kısaltılan uzun liste
                await pg.click('[data-dom=ilac]'); await pg.wait_for_timeout(200)
                await ara(pg, '8699514573715')
                k = await kart(pg)
                check('barkodla arama: ilaç bulundu, karar iki listeden ("İki listede de var")', k['ad'] == 'Levopront' and 'v-ok' in k['cls'], k)
                check('barkodla arama: iki listenin satırları da gösteriliyor', await pg.locator(KART + ' li.li:not(:has(.s-chd))').count() >= 2)
                await ara(pg, 'parol')
                k = await kart(pg)
                check('Parol: karar değişmedi ("Yalnızca İstanbul listesinde")', k['baslik'] == 'Yalnızca İstanbul listesinde' and 'Çölyak Hastaları listesinde de var' in k['metin'], k['baslik'])
                more = pg.locator(KART + ' details.chd-more')
                check('Parol: fazla ÇHD satırı kısaltıldı ("3 satır daha")', await more.count() == 1 and '3 satır daha' in await more.locator('summary').inner_text()
                      and await pg.locator(KART + ' li.li:has(.s-chd):visible').count() == 2)
                await more.locator('summary').click(); await pg.wait_for_timeout(150)
                check('Parol: açılınca hepsi görünüyor', await pg.locator(KART + ' li.li:has(.s-chd):visible').count() == 5)
                await ara(pg, 'artril')
                k = await kart(pg)
                check('Artril (yalnız ÇHD ilaç listesinde): gri bilgi kartı', 'v-bilgi' in k['cls'], k)

                # ---- mekânlar: ürün aramasında kısa blok, Mekânlar sekmesine geçiş
                await pg.click('[data-dom=gida]'); await pg.wait_for_timeout(200)
                await ara(pg, 'maltepe')
                t = await pg.locator('#out').inner_text()
                check('"maltepe": mekânlar bölümü, Glutensiz.com', 'Mekânlar' in t and 'Glutensiz.com' in t, t[:200])
                check('"maltepe": kırmızı "hiçbir listede yok" kartı yok', await pg.locator('.v-no').count() == 0)
                check('"maltepe": telefon tel: bağlantısı', await pg.locator('a.vn-b[href^="tel:"]').first.get_attribute('href') == 'tel:02163058363')
                yol = pg.locator('a.vn-b[target=_blank]').first
                check('"maltepe": yol tarifi kaynağın harita bağlantısı, yeni sekmede', (await yol.get_attribute('href')).startswith('https://share.google/')
                      and await yol.get_attribute('rel') == 'noopener')
                check('"maltepe": "Bütün ürünleri glutensiz" etiketi', await pg.locator('.vn-tam').count() == 1)
                check('"maltepe": iki listede (ÇHD, GN) ve diğer listedeki adı', await pg.locator('.vn').first.locator('.vn-src .src').all_inner_texts() == ['ÇHD', 'GN']
                      and 'Glutensiz Gurme Maltepe' in t)
                check('"maltepe": Mekânlar sekmesine geçiş düğmesi', await pg.locator('[data-mq]').count() == 1)
                await ara(pg, 'döner')
                t = await pg.locator('#out').inner_text()
                check('"döner": ürün sonuçlarının altında mekân (Dönerci Ali Usta)', 'Dönerci Ali Usta' in t)
                check('güvenlik: javascript: adresi bağlantıya dönüşmüyor', await pg.locator('a[href^="javascript"]').count() == 0)
                await ara(pg, 'qqxyzmekan')
                check('bulunmayan aramada yine kırmızı kart (mekân da yok)', await pg.locator('.v-no').count() == 1)
                await ara(pg, 'beylikdüzü')
                await pg.click('[data-mq]'); await pg.wait_for_timeout(300)
                check('geçiş düğmesi: Mekânlar sekmesi aynı aramayla açılıyor', await pg.locator('.tab[data-dom=mekan]').get_attribute('aria-pressed') == 'true'
                      and 'Kırlangıç Glutensiz Cafe' in await pg.locator('#out').inner_text())

                # ---- Mekânlar sekmesi
                await ara(pg, '')
                check('Mekânlar: arama kutusu mekân arıyor', (await pg.get_attribute('#q', 'placeholder')).startswith('Semt'))
                il = await pg.locator('.il').all_inner_texts()
                check('Mekânlar: şehir seçimi (İstanbul seçili)', [x.split('\n')[0].split(' ')[0] for x in il] == ['İstanbul', 'Ankara', 'İzmir', 'Diğer', 'Oteller']
                      and await pg.locator('.il[data-il="İstanbul"]').get_attribute('aria-pressed') == 'true', il)
                bas = await pg.locator('#out .sec').all_inner_texts()
                check('Mekânlar: İstanbul ilçe ilçe', all(any(x in b for b in bas) for x in ('Maltepe', 'Kadıköy', 'Beylikdüzü', 'Ataşehir')), bas)
                t = await pg.locator('#out').inner_text()
                check('Mekânlar: belediye kafesi kurum adıyla', 'Beylikdüzü Belediyesi' in t)
                check('Mekânlar: Nerede Glutensiz ve GluGuard bağlantı olarak', await pg.locator('a[href^="https://www.neredeglutensiz.com"]').count() == 1
                      and await pg.locator('a[href^="https://gluguard.com"]').count() == 1)
                dn = pg.locator('.vn', has_text='Dönerci Ali Usta').locator('a.vn-b[target=_blank]')
                check('Mekânlar: javascript: bağlantı yerine adla harita araması', (await dn.get_attribute('href')).startswith('https://www.google.com/maps/search/'))
                await pg.click('[data-il=Ankara]'); await pg.wait_for_timeout(250)
                fl = pg.locator('.vn', has_text='Flamingo')
                check('Ankara: Flamingo iki listede (ANK, GN), semti yazıyor', await fl.count() == 1 and await fl.locator('.vn-src .src').all_inner_texts() == ['ANK', 'GN']
                      and 'Kızılay' in await fl.locator('.vn-m').inner_text())
                check('seçilen şehir hatırlanıyor', await pg.evaluate("localStorage.getItem('gk-il')") == 'Ankara')
                await pg.click('[data-il=diger]'); await pg.wait_for_timeout(250)
                pisa = pg.locator('.vn', has_text='Pisa Glutensiz Cafe')
                check('diğer şehirler: şehir başlıklı (Çorum)', any('Çorum' in b for b in await pg.locator('#out .sec').all_inner_texts()))
                check('başka şehirdeki yanlış konum kullanılmıyor (adla arama)', 'Pisa' in await pisa.locator('a.vn-b[target=_blank]').get_attribute('href'))
                await pg.click('[data-il=otel]'); await pg.wait_for_timeout(250)
                check('Oteller: otel kartları ve derneğin uyarısı', await pg.locator('.vn').count() >= 10 and 'TEYİT' not in await pg.locator('#out').inner_text()
                      and 'teyit' in await pg.locator('#out').inner_text())
                await ara(pg, 'kızılay')
                check('Mekânlar sekmesinde arama ("kızılay")', await pg.locator('.vn', has_text='Flamingo').count() == 1)
                await ara(pg, 'qqxyzmekan')
                t = await pg.locator('#out').inner_text()
                check('Mekânlar: bulunmayan aramada ürün kararı yok', 'eşleşen mekân yok' in t and await pg.locator('.v-no').count() == 0)
                await ara(pg, '')
                await pg.click('[data-il="İstanbul"]'); await pg.wait_for_timeout(250)
                v = await axe_ihlal(pg, '#out')
                check('erişilebilirlik (Mekânlar): ihlal yok', not v, v)
                hedef = await pg.evaluate("[...document.querySelectorAll('#out .vn-b, #out .il')].filter(e => e.getBoundingClientRect().height < 32).map(e => e.innerText.slice(0, 30))")
                check('mekân düğmeleri en az 32 px yüksek', not hedef, hedef)
                await ekran(pg, 'mekanlar')
                await pg.click('[data-dom=gida]'); await pg.wait_for_timeout(200)
            # ---- iki temada renk karşıtlığı (gri bilgi rengi)
            await ara(pg, 'laktamil')
            kont = await pg.evaluate("""(() => {
              const lum = c => { const m = c.match(/[\\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
              const oran = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
              const r = s => { const e = document.querySelector(s); const cs = getComputedStyle(e); return oran(cs.color, cs.backgroundColor); };
              return [r('#out article.card .chip'), r('#out article.card .verdict .dot'), r('#out article.card .mk')];
            })()""")
            check(f'{scheme}: bilgi rengi okunur (karşıtlık ≥ 4.5)', all(x >= 4.5 for x in kont), [round(x, 2) for x in kont])
            check(f'{scheme}: sayfa hatası yok', not pg.errs, pg.errs)
            await pg.context.close()
        await b.close()
asyncio.run(main())
bitir()
