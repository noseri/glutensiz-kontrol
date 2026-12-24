#!/usr/bin/env python3
"""Doğal ürünler (marka taşımayan et, sebze, bakliyat …) ve mekân kartındaki "Ne yenir" satırı; sabit test verisiyle.

- Doğal ürünün adı aranınca derneklerin sözüyle cevap çıkar; marka, işlenmiş ürün ya da bilinmeyen sözcükte çıkmaz.
- Glutenli tahıl kırmızıdır; "hiçbir listede yok" denmez.
- Mekân kartında ne yenebileceği, uyarı, kaynak ve tarihi; bilgi yoksa açıkça "yazmıyor"; lokanta rehberi.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import A, check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

# arama → (grup, görünen ad); None: doğal ürün sayılmaz
ADLAR = {
    'biftek': ('et', 'Biftek'), 'tavuk baget': ('tavuk', 'Tavuk baget'), 'kırmızı biber': ('baharat', 'Pul biber'), 'kapya biber': ('sebze', 'Biber'), 'kuru fesleğen': ('baharat', 'Kuru fesleğen'), 'kuru biber': ('kurusebze', 'Kuru biber'),
    'et': ('et', 'Kırmızı et'), 'dana kuşbaşı': ('et', 'Kuşbaşı'), 'kuzu eti': ('et', 'Kuzu eti'), 'DANA KIYMA 500 GR': ('kiyma', 'Kıyma'),
    'tavuk göğsü': ('tavuk', 'Tavuk göğsü'), 'hamsi': ('balik', 'Hamsi'), 'ıspanak': ('sebze', 'Ispanak'), 'ISPANAK': ('sebze', 'Ispanak'), '2 kg patates': ('sebze', 'Patates'),
    'kırmızı mercimek': ('bakliyat', 'Mercimek'), 'mercimek glutensiz mi?': ('bakliyat', 'Mercimek'), 'nohut': ('bakliyat', 'Nohut'), 'baldo pirinç': ('pirinc', 'Pirinç'),
    'karabuğday': ('karabugday', 'Karabuğday'), 'kinoa': ('tane', 'Kinoa'), 'çiğ badem': ('kuruyemis', 'Badem'), 'kuru incir': ('kurumeyve', 'Kuru incir'), 'kuru domates': ('kurusebze', 'Kuru domates'), 'kuru elma': ('kurumeyve', 'Kuru elma'), 'paketli mercimek': ('bakliyat', 'Mercimek'),
    'dondurulmuş bezelye': ('donuk', 'Dondurulmuş bezelye'), 'parmak patates': ('donuk', 'Parmak patates'), 'köy yumurtası': ('yumurta', 'Yumurta'), 'zeytinyağı': ('yag', 'Zeytinyağı'),
    'bulgur': ('glutenli', 'Bulgur'), 'siyez': ('glutenli', 'Siyez'), 'siyez bulguru': ('glutenli', 'Bulgur'), 'arpa': ('glutenli', 'Arpa'), 'dövme buğday': ('glutenli', 'Yarma'), 'buğday glutensiz mi': ('glutenli', 'Buğday'), 'yulaf ezmesi': ('yulaf', 'Yulaf'),
    'yarım kilo kıyma': ('kiyma', 'Kıyma'), 'bir demet maydanoz': ('sebze', 'Maydanoz'), 'pembe domates': ('sebze', 'Domates'), 'ceviz içi': ('kuruyemis', 'Ceviz'), 'hindi göğsü': ('tavuk', 'Hindi'),
    'elma dilim': ('donuk', 'Parmak patates'), 'elma dilimleri 1 kg': ('donuk', 'Parmak patates'), 'kuru sarımsak': ('sebze', 'Sarımsak'), 'elma kurusu': ('kurumeyve', 'Kuru elma'), 'mercimek glutenli mi': ('bakliyat', 'Mercimek'),
    'et ürünleri': None, 'tavuk ürünleri': None, 'et çeşitleri': None, 'glutenli tavuk': None, 'dondurulmuş tavuk ürünleri': None, 'ham': None, 'bey': None, 'kajun': None, 'tavuk şiş': None, 'midye tava': None, 'dana rosto': None, 'patates tatlısı': None, 'dondurulmuş kalamar': None, 'dondurulmuş karides': ('balik', 'Karides'),
    'yumurta glutenlimi': ('yumurta', 'Yumurta'), 'mercimek glutensiz midir': ('bakliyat', 'Mercimek'), 'bulgur glutensizmi': ('glutenli', 'Bulgur'), 'kızartmalık patates': ('sebze', 'Patates'),
    'baget': None, 'glutensiz baget': None, 'rosto': None, 'dilimli tavuk göğsü': None, 'eti': None, 'namet biftek': None, 'pınar tavuk göğsü': None, 'elma suyu': None, 'domates salçası': None, 'mercimek çorbası': None, 'mercimek köftesi': None, 'mısır ekmeği': None, 'mısır gevreği': None,
    'tavuk nugget': None, 'tavuk harcı': None, 'şalgam suyu': None, 'patates cipsi': None, 'soya sosu': None, 'balık kroket': None, 'fındık ezmesi': None, 'sebze çorbası': None, 'buğday çimi': None,
    'glutensiz bulgur': None, 'glutensiz yulaf': None, 'et suyu': None, 'nar ekşisi': None, 'kuru köfte': None, 'arpacı': None, 'elmalı kurabiye': None}

async def kartlar(pg):
    return await pg.evaluate("[...document.querySelectorAll('#out > article.card')].map(c => [c.className.replace('card', '').trim(), c.querySelector('.vt').textContent, c.querySelector('.vs').textContent])")

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        pg = await telefon(b)
        # ---- adların tanınması
        r = await pg.evaluate("qs => qs.map(q => { const d = dogalBul(q); return d && [d.g.id, d.ad]; })", list(ADLAR))
        yanlis = [(q, x) for (q, bek), x in zip(ADLAR.items(), r) if (tuple(x) if x else None) != bek]
        check(f'doğal ürün adı tanınır; marka, işlenmiş ürün ve bilinmeyen sözcük tanınmaz ({len(ADLAR)} arama)', not yanlis, yanlis)
        n = await pg.evaluate("(() => { const ad = DOGAL.flatMap(g => g.ad.split('|').flatMap(x => x.split('=').map(y => [g.id, y]))); return [ad.length, ad.filter(([id, y]) => { const d = dogalBul(y); return !d || d.g.id !== id; }).map(x => x.join(': '))]; })()")
        check(f'tablodaki {n[0]} adın her biri kendi grubunu bulur', n[0] > 350 and not n[1], n[1])
        n = await pg.evaluate("Object.values(BN).filter(m => dogalBul(m))")
        check('hiçbir marka adı doğal ürün sanılmaz', not n, n)
        n = await pg.evaluate("DOGAL.filter(g => !g.n || !DG_V[g.v] || !(g.yap || []).length || (g.v === 'ok' && !['tuz'].includes(g.id) && !(g.ist && g.ank)) || Object.keys(g.not || {}).some(a => !dgSay(g).includes(a))).map(g => g.id)")
        check('her grubun hükmü, öğüdü; "serbest" diyenlerin iki dernekten de sözü var', not n, n)

        # ---- kart
        await ara(pg, 'biftek')
        k = await kartlar(pg)
        check('"biftek": yeşil doğal ürün kartı, "hiçbir listede yok" yok', len(k) == 1 and k[0][0] == 'dogal v-ok' and k[0][1] == 'Biftek' and 'İki dernek de serbest' in k[0][2], k)
        t = await pg.locator('article.dogal').inner_text()
        check('kartta ne yapılacağı ve iki derneğin sözü', 'Kasaptan' in t and 'Sığır, dana, kuzu etleri' in t and 'Et, tavuk, balık' in t and await pg.locator('article.dogal .src').all_inner_texts() == ['İST', 'ANK'], t)
        check('derneğin şartı altı çizili', await pg.locator('article.dogal .cond').count() >= 1)
        await ara(pg, 'mercimek')
        k = await kartlar(pg)
        check('"mercimek": önce doğal ürün, altında markalar', k[0][0] == 'dogal v-sart' and 'ayıklayın' in await pg.locator('article.dogal').inner_text() and len(k) > 1, k[:3])
        await ara(pg, 'kuzu eti')
        check('"kuzu eti" Eti markasını getirmez', [x[1] for x in await kartlar(pg)] == ['Kuzu eti'], await kartlar(pg))
        await ara(pg, 'eti')
        check('"eti" yine marka', (await kartlar(pg))[0][1] == 'Eti' and await pg.locator('article.dogal').count() == 0, await kartlar(pg))
        await ara(pg, 'bulgur')
        k = await kartlar(pg)
        check('"bulgur": kırmızı "glutenli" kartı, altında glutensiz mısır bulgurları', k[0][0] == 'dogal v-no' and 'Glutenli' in k[0][2] and 'mısır ya da karabuğdaydır' in await pg.locator('article.dogal').inner_text() and await pg.locator('main h2').count() == 1, k)
        await ara(pg, 'glutensiz bulgur')
        check('"glutensiz bulgur": kırmızı kart yok, liste kategorisi açılır', await pg.locator('article.dogal').count() == 0 and await pg.locator('main h2').count() == 1)
        await ara(pg, 'yulaf')
        t = await pg.locator('article.dogal').inner_text()
        check('"yulaf": "Sıradan yulafı yemeyin", glutensiz yazan için doktor', 'Sıradan yulafı yemeyin' in t and 'doktorunuza' in t, t)
        await ara(pg, 'badem')
        t = await pg.locator('article.dogal').inner_text()
        check('"badem": çiği ile kavrulmuşu ayrılıyor', 'kavrulmuşu olmayabilir' in t and 'işlenmemiş' in t, t)
        # derneğin anmadığı ürüne sözü yazılmaz
        await ara(pg, 'karides')
        k = await kartlar(pg)
        check('yalnız bir derneğin andığı üründe "iki dernek de" denmez, öbürünün sözü gösterilmez', 'İstanbul serbest sayıyor, Ankara ayrıca yazmıyor' in k[0][2] and await pg.locator('article.dogal .src').all_inner_texts() == ['İST'], k)
        await ara(pg, 'ciğer')
        check('sakatat: "Dernekler sakatatı ayrıca yazmıyor"', 'ayrıca yazmıyor' in (await kartlar(pg))[0][2], await kartlar(pg))
        await ara(pg, 'kuru domates')
        check('kuru meyve için söylenen "açık alabilirsiniz" kuru sebzeye yazılmaz', await pg.locator('article.dogal .src').count() == 0 and 'alerjen' in await pg.locator('article.dogal').inner_text())
        await ara(pg, 'midye')
        check('ürüne özgü uyarı kartta: "Midye tava unlanır, yemeyin"', 'Midye tava unlanır, yemeyin' in await pg.locator('article.dogal').inner_text())
        await ara(pg, 'bift')
        t = await pg.locator('#out').inner_text()
        check('yazarken ("bift") kırmızı değil: "Doğal bir ürün mü arıyorsunuz?" ve öneri', 'Doğal bir ürün mü' in t and await pg.locator('.v-no').count() == 0 and await pg.locator('[data-q="Biftek"]').count() == 1, t[:200])
        await pg.locator('[data-q="Biftek"]').click(); await pg.wait_for_timeout(300)
        check('öneriye dokununca doğal ürün kartı', (await kartlar(pg))[0][1] == 'Biftek')
        await ara(pg, 'biftekk')
        check('yazım hatasında da öneri', await pg.locator('[data-q="Biftek"]').count() == 1)
        await ara(pg, 'piriç')
        check('yanlış yazılan adın önerisinde en yakını önce ("piriç" → Pirinç)', await pg.locator('#out [data-q]').first.get_attribute('data-q') == 'Pirinç')
        for q, ad in (('yafa portakal', 'Portakal'), ('tavuk şiş', 'Tavuk')):
            await ara(pg, q); t = await pg.locator('#out').inner_text()
            check(f'bilinmeyen sözcükle ("{q}"): kırmızı değil; sade hâli önerilir, işlenmişi için kural yazar', await pg.locator('.v-no').count() == 0 and await pg.locator(f'[data-q="{ad}"]').count() == 1 and 'almıyorsunuz' in t, t[:200])
        for q in ('mercimek çorbası', 'midye tava', 'tavuk nugget', 'yulaf ekmeği', 'irmik helvası', 'ıspanak böreği', 'elma turtası', 'unlanmış balık', 'una bulanmış hamsi', 'arnavut ciğeri'):
            await ara(pg, q)
            check(f'unlu ya da işlenmiş olan ("{q}") öneriye çevrilmez', await pg.locator('.dg-oneri').count() == 0 and await pg.locator('article.dogal.v-ok').count() == 0)
        await ara(pg, 'kürek eti'); k = await kartlar(pg)
        check('sondaki "eti" marka sayılmaz ("kürek eti")', [x[1] for x in k] == ['Kürek'], k)
        await ara(pg, 'defne yaprağı'); t = await pg.locator('article.dogal').inner_text()
        check('altında liste yoksa kart "aşağıdaki" demez', 'aşağıdaki' not in t and 'listeden seçin' in t, t)
        await ara(pg, 'siyah zeytin')
        check('türün listedeki adı başkaysa onunla aranır ("siyah zeytin")', await pg.locator('.v-no').count() == 0, await kartlar(pg))
        await ara(pg, 'qqxyz biftek')
        check('bilinmeyen marka + doğal ürün: onay yok, "paketli bir ürünse almıyorsunuz"', await pg.locator('article.dogal').count() == 0 and 'paketli bir ürünse kuralınıza göre almıyorsunuz' in await pg.locator('.dg-oneri').inner_text(), await kartlar(pg))
        # başka sekmeden: İlaç'ta "ıspanak" → Gıda
        await ara(pg, ''); await pg.click('[data-dom=ilac]'); await pg.wait_for_timeout(200)
        await ara(pg, 'biftek')
        check('İlaç sekmesinden aranınca Gıda\'daki cevap gösterilir', await pg.locator('article.dogal').count() == 1 and 'sekmesinde yok' in await pg.locator('.moved').inner_text())
        await pg.click('[data-dom=takviye]'); await pg.wait_for_timeout(250)
        check('sekme elle seçilince de kırmızı değil: Gıda\'daki cevaba düğme', await pg.locator('.v-no').count() == 0 and await pg.locator('#out [data-dom=gida]').count() == 1)
        await pg.click('#out [data-dom=gida]'); await pg.wait_for_timeout(250)
        check('düğme cevabı açar', await pg.locator('article.dogal').count() == 1)
        await ara(pg, ''); await pg.click('[data-dom=gida]'); await pg.wait_for_timeout(200)

        # ---- Doğal ürünler sayfası
        kutu = pg.locator('main .grid .cat').first
        check('ana sayfada kategorilerin başında "Doğal ürünler"', 'Doğal ürünler' in await kutu.inner_text())
        await kutu.click(); await pg.wait_for_timeout(300)
        bas = await pg.locator('#out .sec span:first-child').all_inner_texts()
        check('sayfa: sade hâliyle yenir, dikkat ister, glutenli', await pg.locator('main h2').inner_text() == 'Doğal ürünler' and bas == ['Sade hâliyle yenir', 'Dikkat ister', 'Glutenli'], bas)
        sat = pg.locator('.brow[data-ob="dogal|bakliyat"]')
        await sat.click(); await pg.wait_for_timeout(300)
        t = await pg.locator('.bdet').inner_text()
        check('gruba dokununca adları, öğüdü ve derneklerin sözü açılır', await sat.get_attribute('aria-expanded') == 'true' and 'Nohut' in t and 'ayıklayın' in t and 'Bakliyatların tüm çeşitleri' in t, t)
        await pg.locator('.brow[data-ob="dogal|balik"]').click(); await pg.wait_for_timeout(300)
        t = ' '.join(await pg.locator('.bdet').all_inner_texts())
        check('grup açılınca ürüne özgü uyarıların hepsi görünür', all(x in t for x in ('Midye tava unlanır', 'Kalamar tava unlanır', 'Yengeç: Hazır “yengeç çubuğu”', 'Mercimek: ABD’de')), t)
        v = await axe_ihlal(pg)
        check('erişilebilirlik (Doğal ürünler sayfası)', not v, v)
        await ekran(pg, 'dogal_sayfa')
        await pg.evaluate('history.back()'); await pg.wait_for_timeout(300); await pg.evaluate('history.back()'); await pg.wait_for_timeout(300)
        check('iki geri: ana sayfa', await pg.evaluate("!location.hash && !!document.querySelector('main .grid')"))
        await ara(pg, 'kırmızı mercimek')
        v = await axe_ihlal(pg, '#out')
        check('erişilebilirlik (doğal ürün kartı)', not v, v)

        # ---- mekân kartı: ne yenir
        await ara(pg, ''); await pg.click('[data-dom=mekan]'); await pg.wait_for_timeout(300)
        kart = lambda ad: pg.locator('.vn', has=pg.locator('.vn-h b', has_text=ad)).first
        t = await kart('Mr. Dumpling').inner_text()
        check('kartta ne yenir, uyarı, kaynak ve ayı', all(x in t for x in ('Ne yenir: Glutensiz mantı, pişi', 'Siparişte “glutensiz” diye belirtin', 'Kaynak: Mekânın menüsü, Ekim 2026')) and 'eski bilgi' not in t, t)
        a = kart('Mr. Dumpling').locator('.vn-k a')
        check('kaynak bağlantısı yeni sekmede', await a.get_attribute('href') == 'https://ornek.test/menu' and await a.get_attribute('rel') == 'noopener')
        t = await kart('Kırlangıç').inner_text()
        check('kaynak "bütün ürünleri glutensiz" diyorsa etiketi var', 'Bütün ürünleri glutensiz' in t and 'Ne yenir: Yemek' in t, t)
        t = await kart('Dönerci Ali Usta').inner_text()
        check('listenin kendi notu da "Ne yenir"; kaynağı o liste', 'Ne yenir: Glutensiz Döner' in t and 'Kaynak: Çölyak Hastaları Derneği listesi' in t, t)
        await pg.click('[data-il=Ankara]'); await pg.wait_for_timeout(250)
        t = await kart('Alles').inner_text()
        check('satış yeri "Ne satılır" der; kaynağı dernek listesi', 'Ne satılır: Ekmek, erişte' in t and 'Kaynak: Ankara listesi, Kasım 2026' in t, t)
        check('bilgi yoksa açıkça yazar', 'Ne yenebileceği yazmıyor; arayıp sorun' in await kart('Nazlıcan').inner_text())
        await pg.click('[data-il="İzmir"]'); await pg.wait_for_timeout(250)
        t = await kart('Pizza Locale').inner_text()
        check('iki yıldan eski kaynak işaretli', 'Ocak 2022 (eski bilgi)' in t, t)
        await pg.click('[data-il=diger]'); await pg.wait_for_timeout(250)
        t = await kart('Pisa').inner_text()
        check('yalnız uyarı olan kart; bozuk bağlantı düz yazı', 'Kapanmış olabilir' in t and 'Ne yenir' not in t and await kart('Pisa').locator('.vn-k a').count() == 0, t)
        await pg.click('[data-il=otel]'); await pg.wait_for_timeout(250)
        check('otelde "rezervasyondan önce sorun"', 'rezervasyondan önce sorun' in await pg.locator('.vn').first.inner_text())
        await ara(pg, 'mantı')
        check('Mekânlar araması yiyeceği de bulur ("mantı")', await kart('Mr. Dumpling').count() == 1)
        await ara(pg, 'glutensiz')
        bas = await pg.locator('#out .sec span:first-child').all_inner_texts()
        check('birden çok şehirde sonuç varsa önce İstanbul', bas[1] == 'İstanbul', bas[:4])

        # ---- lokanta rehberi
        await ara(pg, ''); await pg.click('[data-il="İstanbul"]'); await pg.wait_for_timeout(250)
        r = pg.locator('details.rh')
        check('Mekânlar\'ın başında kapalı duran rehber', await r.count() == 1 and not await r.evaluate('d => d.open'))
        await r.locator('summary').click(); await pg.wait_for_timeout(200)
        t = await r.inner_text()
        check('rehber: isteyin, sorun, yemeyin; kaynağıyla', all(x in t for x in ('İsteyin', 'Sorun', 'Yemeyin', 'pirinçli yayla çorbası', 'Şehriyesiz pirinç pilavı', 'galeta unu', 'Bulgur', 'Ankara Çölyak Derneği')), t)
        v = await axe_ihlal(pg, '#out')
        check('erişilebilirlik (mekân kartları ve rehber)', not v, v)
        await ekran(pg, 'mekan_rehber')
        await ara(pg, 'qqxyzlokanta')
        check('listede olmayan lokanta aranınca da rehber var', await pg.locator('details.rh').count() == 1 and 'eşleşen mekân yok' in await pg.locator('#out').inner_text())
        check('sayfa hatası yok', not pg.errs, pg.errs)
        await pg.context.close()

        # ---- koyu temada ve dar ekranda
        pd = await telefon(b, scheme='dark')
        for q in ('biftek', 'kırmızı mercimek', 'siyez'):
            await ara(pd, q); v = await axe_ihlal(pd, '#out')
            check(f'koyu temada "{q}" kartı okunur', not v, v)
        await ara(pd, ''); await pd.click('[data-dom=mekan]'); await pd.wait_for_timeout(300)
        v = await axe_ihlal(pd, '#out'); check('koyu temada mekân kartları okunur', not v, v)
        await pd.set_viewport_size({'width': 320, 'height': 640}); await pd.wait_for_timeout(200)
        tas = await pd.evaluate("[...document.querySelectorAll('#out *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > innerWidth + 1 && !e.closest('.il-row'); }).map(e => e.className).slice(0, 5)")
        check('320 px ekranda mekân kartları taşmıyor', not tas, tas)
        check('sayfa hatası yok (koyu, dar)', not pd.errs, pd.errs)
        await b.close()
    bitir()

asyncio.run(main())
