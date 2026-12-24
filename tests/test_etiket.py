#!/usr/bin/env python3
"""Kategori sayfasında ve kartta eşleşme etiketi: "Marka iki listede, ürünler farklı" yalnız iki listenin de o türde yazdığı marka içindir;
tek listedeki markanın altında öteki listenin ne yazdığı, "tüm markalar serbesttir" notuyla onaylanan üründe notun kendisi görünür."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

# test verisi eski biçimde (yeni alanlar yok); yeni derlemenin yazdığı alanlar burada eklenir
YENI = """() => {
  const not = LN.find(l => l.c === 'tereyagi' && l.k === 'note' && l.af === 1);
  LN.filter(l => l.c === 'tereyagi' && l.s === 'ist' && l.b === 'ozgullu').forEach(l => { l.st = 'both'; delete l.p; l.f = not.i; });
  const t = LN.find(l => l.c === 'tereyagi' && l.b === 'otat'); t.t = 'Örnek Süt Tereyağı'; delete t.ws;   // satırında markanın adı geçmiyor
  // şartlı not ("Üzeri okunmak suretiyle tüm sütler serbest") ve şartsız not + "etiketini okuyun" (Sana)
  const sn = LN.find(l => l.c === 'sut' && l.k === 'note' && /okunmak/.test(l.t)), mn = LN.find(l => l.c === 'margarin' && l.k === 'note' && l.af === 1); sn.af = 2;
  for (const [b, c, n] of [['yorukoglu', 'sut', sn], ['sana', 'margarin', mn]]) LN.filter(l => l.b === b && l.c === c && l.s === 'ist' && l.k === 'ok').forEach(l => { l.st = 'both'; delete l.p; l.f = n.i; l.w = l.r = 1; });
  D.marka_not = {otat: 'Listedeki “Örnek Süt”, Otat sayıldı.'};
  home();
}"""
# yeni derlemede: İstanbul tek ürünü yazıyor, Ankara'nın satırı daha çoğunu kapsıyor; Ankara satırı artık iki listede sayılmaz
DAR = """() => { for (const [b, c] of [['glutensizada', 'ekmek'], ['alpro', 'bitkisel-icecek']]){
  const i = LBY[b].find(l => l.c === c && l.s === 'ist'), a = LBY[b].find(l => l.c === c && l.s === 'ank');
  i.st = 'both'; i.p = [a.i]; a.st = 'part'; a.p = [i.i]; if (i.t.toLowerCase() === b) i.g = 2; } }"""
# denetimde yanlış yeşil çıkan aramaların satırları, yeni derlemedeki hâliyle; "o": markanın bütün süt ürünlerini tek sözle onaylayan satır
DENETIM = """() => {
  const bul = (b, s, c, re) => LBY[b].find(l => l.s === s && l.c === c && (!re || re.test(l.t)));
  const ekle = (s, c, b, t) => LN.push({i: LN.length, u: 9e5 + LN.length, h: 0, k: 'ok', st: 'one', s, c, b, t});
  const es = (x, sx, y, sy) => { x.st = sx; y.st = sy; x.p = [y.i]; y.p = [x.i]; };
  const sucuk = bul('alikasap', 'ank', 'sucuk'), kofte = bul('alikasap', 'ist', 'sucuk', /Köfte/);
  es(bul('alikasap', 'ist', 'sucuk', /Sucuk/), 'both', sucuk, 'both'); kofte.st = 'part'; kofte.p = [sucuk.i];
  sucuk.g = 1; bul('alikasap', 'ist', 'sucuk', /Sucuk/).g = 1;
  ekle('ank', 'aromali-sut', 'eker', 'Sek, Eker, Kido meyve Aromalı sütler serbest'); ekle('ank', 'yogurt', 'eker', 'Sek, Eker Kido, Meyveli Yoğurtları serbest');
  const f = bul('falim', 'ist', 'sakiz'), g = bul('falim', 'ank', 'sakiz'); f.k = 'read'; delete f.st; delete f.p; g.st = 'one'; delete g.p;
  es(bul('kale', 'ist', 'atistirmalik'), 'part', bul('kale', 'ank', 'pestil'), 'both');
  ekle('ist', 'atistirmalik', 'seyidoglu', 'Seyidoğlu Leblebi');
  [['otat', 'ist'], ['ozgullu', 'ist'], ['sek', 'ist'], ['sek', 'ank']].forEach(([b, s]) => { bul(b, s, 'peynir').o = 1; });
  // "Dost Süt ürünleri" (SÜTLER) tereyağını adıyla yazmıyor: iki listede ama şartlı
  const dg = bul('dost', 'ist', 'sut'), dt = bul('dost', 'ank', 'tereyagi'); dg.o = 1; dt.t = 'Dost Tereyağı'; dt.st = 'both'; dt.p = [dg.i]; dt.w = dt.r = 1;
  ekle('ank', 'aromali-sut', 'yorukoglu', 'Sek, Eker, Kido meyve Aromalı sütler serbest');
  D.takma = {'Seyitoğlu': 'seyidoglu'};
  useData(D); home();
}"""
# satırın yalnız bir kısmının eşi başka başlıkta ("Yayla … Mayaları"); adı Danone'nin satırında hariç tutulan marka (Activia)
URUN = """() => {
  const bul = (b, s, c) => LBY[b].find(l => l.s === s && l.c === c), ym = bul('yayla', 'ist', 'maya'), ya = bul('yayla', 'ank', 'yogurt-mayasi'), yi = bul('yayla', 'ist', 'yogurt-mayasi');
  ym.st = 'part'; ym.p = [ya.i]; yi.st = ya.st = 'both'; yi.p = [ya.i]; ya.p = [yi.i, ym.i];
  bul('danone', 'ist', 'yogurt').n = ['ACTİVİA']; D.brands.activia = 'Activia'; delete D._hb;
  LN.push({i: LN.length, u: 9.5e5, h: 0, k: 'ok', s: 'chd', c: 'yogurt', b: 'activia', t: 'ACTIVIA SADE YOĞURT'});
  useData(D); home();
}"""
KART = "(e => [e.className, e.querySelector('.vt').innerText, e.querySelector('.vs').innerText.replace(/\\s+/g, ' ')])(document.querySelector('article.card'))"
KAT = "c => { document.querySelector('[data-cat=' + c + ']').click(); }"
BOLUM = """b => { let s = null; for (const e of document.querySelectorAll('#out .sec, #out .brow')){ if (e.classList.contains('sec')) s = e.innerText.replace(/\\s+/g, ' ').trim(); else if (e.dataset.ob === b) return s; } return null; }"""
AC = "b => { const e = document.querySelector('[data-ob=\"' + b + '\"]'); if (e.getAttribute('aria-expanded') !== 'true') e.click(); }"
ALT = "b => document.querySelector('[data-ob=\"' + b + '\"]').nextElementSibling.innerText.replace(/\\s+/g, ' ')"


async def main():
    async with async_playwright() as p:
        b = await tarayici(p); pg = await telefon(b)
        # ---- eski veri biçimi: yeni alanlar yokken de etiket doğru, hata yok
        await pg.evaluate(KAT, 'tereyagi'); await pg.wait_for_timeout(400)
        s = await pg.evaluate(BOLUM, 'tereyagi|bahcivan')
        check('yalnız Ankara\'nın yazdığı tereyağı "Sadece Ankara" bölümünde (marka İstanbul\'da peynirle geçse de)', s and s.startswith('Sadece Ankara'), s)
        fark = await pg.evaluate("""() => { const m = new Map(); CATL.tereyagi.forEach(l => { if (l.b && l.k === 'ok' && KAYNAK(l.s)) m.set(l.b, (m.get(l.b) || new Set()).add(l.s)); });
          return [...m].filter(([b, k]) => k.size < 2 && groupStatus(b, 'tereyagi') === 'part').map(x => x[0]); }""")
        check('tek listenin yazdığı hiçbir marka "ürünler farklı" değil', not fark, fark)
        await pg.evaluate(AC, 'tereyagi|bahcivan'); await pg.wait_for_timeout(200)
        a = await pg.evaluate(ALT, 'tereyagi|bahcivan')
        check('açılınca öteki listenin ne yazdığı görünür', 'İstanbul listesinde bu markanın Tereyağı kaydı yok. İstanbul bu markadan yalnız Peynir yazıyor.' in a, a)
        await pg.evaluate(AC, 'tereyagi|lurpak'); await pg.wait_for_timeout(200)
        a = await pg.evaluate(ALT, 'tereyagi|lurpak'); check('öteki listede hiç geçmeyen marka: "hiç kaydı yok"', 'İstanbul listesinde bu markanın hiç kaydı yok.' in a, a)
        await pg.evaluate(AC, 'tereyagi|pinar'); await pg.wait_for_timeout(200)
        a = await pg.evaluate(ALT, 'tereyagi|pinar'); check('çok türü varsa ilk üçü ve kalan sayısı yazar', ' tür daha.' in a and '…' not in a, a)
        await pg.evaluate("home()"); await pg.wait_for_timeout(300)
        await ara(pg, 'bahçıvan tereyağı')
        k = await pg.evaluate("document.querySelector('article.card').className + ' ' + document.querySelector('article.card .vs').innerText")
        check('aramada da: yalnızca Ankara listesinde, İstanbul yalnız peynir yazıyor', 'v-one' in k and 'Yalnızca Ankara listesinde' in k and 'İstanbul bu markadan yalnız Peynir yazıyor' in k, k)
        # öteki listede aynı türün başka ürünü varken "yalnız Atıştırmalık yazıyor" denmez; o satır yazar
        await pg.evaluate(DAR)
        await ara(pg, 'glutensiz ada sandviç ekmeği')
        k = await pg.evaluate("document.querySelector('article.card').className + ' ' + document.querySelector('article.card .vs').innerText")
        check('aramada: öteki listede aynı türün başka ürünü varsa o satır yazar', 'v-one' in k and 'İstanbul bu türde yalnız şunu yazıyor: “Glutensiz Ada 216 Ekmeği”.' in k and 'bu markadan' not in k, k)
        await ara(pg, 'alpro yulaf içeceği')
        k = await pg.evaluate("document.querySelector('article.card .vs').innerText")
        check('… satırda yalnız markanın adı varsa başlığıyla', 'yalnız şunu yazıyor: “Alpro” (BADEM SÜTÜ).' in k, k)
        k = await pg.evaluate("otekiListe('alpro', 'bitkisel-icecek', LBY.alpro.filter(l => l.s === 'ank'))")
        check('… süzülmüş kategori sayfasında da "kaydı yok" denmez', 'kaydı yok' not in k and 'BADEM SÜTÜ' in k, k)
        # ---- yeni veri: not onayı ve birleşen marka adı
        await ara(pg, ''); await pg.evaluate(YENI); await pg.wait_for_timeout(300)
        await pg.evaluate(KAT, 'tereyagi'); await pg.wait_for_timeout(400)
        s = await pg.evaluate(BOLUM, 'tereyagi|ozgullu'); check('öteki derneğin "tüm markalar serbesttir" dediği üründe marka "İki listede de" bölümünde', s and s.startswith('İki listede de'), s)
        await pg.evaluate(AC, 'tereyagi|ozgullu'); await pg.wait_for_timeout(200); a = await pg.evaluate(ALT, 'tereyagi|ozgullu')
        check('… açılınca onayı veren not ve nedeni görünür', 'Tüm markalar serbesttir' in a and 'Ankara markanın adını yazmıyor ama bu türde bütün markaları serbest sayıyor.' in a, a)
        await pg.evaluate(AC, 'tereyagi|otat'); await pg.wait_for_timeout(200); a = await pg.evaluate(ALT, 'tereyagi|otat')
        check('satırında adı geçmeyen birleşik markanın nedeni yazar', 'Örnek Süt”, Otat sayıldı' in a, a)
        await ekran(pg, 'etiket_tereyagi')
        ih = await axe_ihlal(pg); check('erişilebilirlik ihlali yok', not ih, ih)
        # ---- not şartlıysa: iki listede ama sarı; şart ekranda
        for mk, c, q, kat, kart in (('yorukoglu', 'sut', 'yörükoğlu süt', 'bu türde bütün markaları bu şartla serbest sayıyor.', 'bütün markaları şartlı serbest sayıyor: alttaki notu okuyun.'),
                                    ('sana', 'margarin', 'sana margarin', 'Ama bu marka için ayrıca “etiketini okuyun” diyor.', '“tüm markalar serbest” diyor. İki liste de bu marka için ayrıca “etiketini okuyun” diyor.')):
            await pg.evaluate("home()"); await pg.wait_for_timeout(200); await pg.evaluate(KAT, c); await pg.wait_for_timeout(300)
            s = await pg.evaluate(BOLUM, f'{c}|{mk}'); await pg.evaluate(AC, f'{c}|{mk}'); await pg.wait_for_timeout(200); a = await pg.evaluate(ALT, f'{c}|{mk}')
            check(f'şartlı not, kategori sayfası ({mk}): "İki listede, şartlı" ve nedeni', s and s.startswith('İki listede, şartlı') and kat in a, (s, a))
            await pg.evaluate("home()"); await ara(pg, q)
            k = await pg.evaluate("(e => [e.className, e.querySelector('.vs').innerText, [...e.querySelectorAll('.note')].map(n => n.innerText).join(' ')])(document.querySelector('article.card'))")
            check(f'… kartta: yeşil değil, şart ve not görünür ({mk})', 'v-ok' not in k[0] and 'şartlı' in k[1].lower() and kart in k[1] and 'serbest' in k[2], k)
        await pg.evaluate("home()"); await ara(pg, 'özgüllü tereyağı')
        k = await pg.evaluate("document.querySelector('article.card').className + ' ' + document.querySelector('article.card .vs').innerText")
        check('aramada yeşil; onayın nottan geldiği yazar', 'v-ok' in k and 'tüm markalar serbest' in k and 'adını ayrıca yazmıyor' in k, k)
        await ara(pg, 'otat yoğurt')
        check('adı satırlarda geçen türde birleşme notu gösterilmez', 'Otat sayıldı' not in await pg.evaluate("document.querySelector('article.card').innerText"))
        # ---- denetimde bulunanlar: her birinin sonucu ve cümlesi
        await pg.evaluate("home()"); await pg.evaluate(DENETIM); await pg.wait_for_timeout(300)
        async def kart(q):
            await ara(pg, q); return await pg.evaluate(KART)
        k = await kart('ali kasap sucuk'); check('Ali Kasap sucuğu iki listede', 'v-ok' in k[0], k)
        k = await kart('ali kasap şiş köfte'); check('… sucuğun eşi olan Ankara satırı şiş köfteyi yeşil yapmaz', 'v-one' in k[0] and 'Ankara bu türde yalnız şunu yazıyor: “Ege Fermente Ali Kasap Sucukları”.' in k[2], k)
        k = await kart('wefood kinoa köftesi'); check('Ankara\'nın GLUTENSİZ UNLAR başlığındaki "Wefood" yalnız unu onaylar: kinoa köftesi yeşil değil', 'v-ok' not in k[0] and 'v-sart' not in k[0], k)
        for q, soz in (('eker yoğurt', 'Meyveli yoğurdu ayrı: yalnız Ankara listesinde.'), ('eker süt', 'Meyve aromalı sütü ayrı: yalnız Ankara listesinde.')):
            k = await kart(q); check(f'"{q}": sade ürün yeşil, çeşnilisi ayrıca söylenir', 'v-ok' in k[0] and soz in k[2], k)
        k = await kart('eker meyveli yoğurt'); check('… çeşnilisi adıyla aranınca yeşil değil; İstanbul\'un yalnız sadesini yazdığı görünür', 'v-one' in k[0] and 'İstanbul bu türde yalnız şunu yazıyor: “Eker Yoğurt”.' in k[2], k)
        k = await kart('falım sakız'); check('öteki liste "etiketini okuyun" diyorsa onaylamadığı yazar', 'v-one' in k[0] and 'İstanbul bu türde markayı onaylamıyor, “etiketini okuyun” diyor.' in k[2] and 'bu markadan yalnız' not in k[2], k)
        k = await kart('Kale Pestil ve Köme www.kaleshop.com.tr'); im = await pg.evaluate("[...document.querySelectorAll('article.card li.li .mk')].map(e => e.className)")
        check('eşi başka başlıkta ve daha çok ürün sayıyorsa onayın yalnız aranana olduğu yazar, dayanağı da tikli', 'v-ok' in k[0] and 'Yalnız aradığınız ürün' in k[2] and len(im) == 2 and all('m-ok' in x for x in im), (k, im))
        k = await kart('seyidoğlu'); check('iki listede ayrı ayrı ürünü olan marka: "Her ürünü yalnız tek listede"', 'v-one' in k[0] and k[2].startswith('Her ürünü yalnız tek listede'), k)
        # ---- "Sek'in tüm ürünleri", "Özgüllü Süt Ürünlerinin tüm çeşitleri": adı ayrıca yazmayan sade süt ürünü
        k = await kart('sek labne'); check('ürünün adı yazmıyorsa iki listenin genel sözü de yeşil yapmaz: kart sarı, dayanağı yazar', 'v-sart' in k[0] and '“labne” ayrıca yazmıyor; iki liste de markanın bütün süt ürünlerini onaylıyor.' in k[2], k)
        k = await kart('otat lor'); check('biri markanın tümünü, öteki o türde bütün markaları onaylıyorsa da öyle', 'v-sart' in k[0] and 'Ankara Lor için “Bütün markaların ürünleri serbesttir” diyor.' in k[2], k)
        k = await kart('otat krema'); check('Ankara\'nın "Otat tüm peynir çeşitleri" sözü kremayı onaylamaz', 'v-one' in k[0] and 'Ankara bu markanın o ürününü yazmıyor.' in k[2], k)
        k = await kart('özgüllü kaymak'); check('yalnız bir liste bütün süt ürünlerini onaylıyorsa kart sarı, kırmızı değil', 'v-one' in k[0] and 'İstanbul markanın bütün süt ürünlerini onaylıyor' in k[2], k)
        for q in ('sek bisküvili yoğurt', 'otat meyveli lor', 'özgüllü bisküvi'):
            k = await kart(q); check(f'… bu söz katkılı ya da süt dışı ürünü kapsamaz ("{q}")', 'v-ok' not in k[0] and 'v-one' not in k[0] and 'bütün süt ürünlerini' not in k[2], k)
        k = await kart('sek kaymak'); check('… PEYNİR başlığındaki söz kaymağı onaylıyorsa kart sarı ve nedeni yazar', 'v-sart' in k[0] and 'Bu söz Peynir başlığında yazıyor: paketi okuyarak alın.' in k[2], k)
        k = await kart('dost tereyağı'); check('onay yalnız başka başlıktaki geniş sözden geliyorsa: iki listede, şartlı; sözün kendisi yazar',
                                               'v-sart' in k[0] and 'İstanbul bu ürünü adıyla yazmıyor; onayı “Dost Süt ürünleri” sözünden geliyor: paketi okuyarak alın.' in k[2], k)
        k = await kart('dost'); check('… yalnız marka aranınca hangi ürünü yazmadığı söylenir', 'İstanbul şunu adıyla yazmıyor: Tereyağı; onayı “Dost Süt ürünleri” sözünden geliyor' in k[2], k)
        await pg.evaluate("home()"); await pg.wait_for_timeout(200); await pg.evaluate(KAT, 'tereyagi'); await pg.wait_for_timeout(300)
        s = await pg.evaluate(BOLUM, 'tereyagi|dost'); await pg.evaluate(AC, 'tereyagi|dost'); await pg.wait_for_timeout(200); a = await pg.evaluate(ALT, 'tereyagi|dost')
        check('… kategori sayfasında da', s and s.startswith('İki listede, şartlı') and 'Dost Süt ürünleri' in a and 'onay bu genel sözden geliyor' in a, (s, a)); await pg.evaluate("home()")
        await ara(pg, 'eker aromalı süt'); k = await pg.evaluate("document.querySelector('article.card').innerText")
        check('birden çok marka sayan satırda işaretin yalnız bu markanın olduğu yazar', 'işaret yalnız Eker içindir' in k, k)
        k = await kart('seyitoğlu helva'); check('listede başka yazılmış marka adıyla aranınca asıl marka açılır', k[1] == 'Seyidoğlu', k)
        # ---- satırın bir kısmı öteki listede başka başlıkta; adı başka markanın satırında "gluten içeriyor" diye geçen ürün
        await pg.evaluate("home()"); await pg.evaluate(URUN); await pg.wait_for_timeout(300)
        await pg.evaluate(KAT, 'maya'); await pg.wait_for_timeout(300)
        s = await pg.evaluate(BOLUM, 'maya|yayla'); await pg.evaluate(AC, 'maya|yayla'); await pg.wait_for_timeout(200); a = await pg.evaluate(ALT, 'maya|yayla')
        check('peynir, yoğurt ve kefir mayası tek satırda, öteki liste yalnız ikisini yazıyor: "Karışık"; öteki listenin satırı görünür', s and s.startswith('Karışık') and 'YOĞURT VE KEFİR MAYASI' in a and 'bir kısmını' in a, (s, a)); await pg.evaluate("home()")
        k = await kart('activia'); check('başka markanın satırında "gluten içeriyor" denen ürün kendi adıyla aranınca da onaysız; üçüncü liste onaylıyorsa çelişki', 'v-cf' in k[0] and 'İstanbul şunu onaylamıyor: activia' in k[2], k)
        check('sayfa hatası yok', not pg.errs, pg.errs)
        await b.close()
asyncio.run(main())
bitir()
