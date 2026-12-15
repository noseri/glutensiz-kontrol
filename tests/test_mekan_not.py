#!/usr/bin/env python3
"""Mekân notları: "gittik, güvenliydi" ve "bize dokundu". İki telefon (mayildiz ve heyybenbus), sabit test verisi.
Test verisindeki İstanbul mekânları ve kalıcı numaraları: 4 Tatlı Fırın (Kadıköy), 5 Glutensiz.com (Maltepe)."""
import asyncio, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import A, H, check, bitir, tarayici, telefon, ara, axe_ihlal, ekran

DLG = 'dialog[aria-labelledby=mnH]'
AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
BUGUN = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
gun = lambda d: f'{d.day} {AYLAR[d.month - 1]} {d.year}'
kart = lambda pg, ad: pg.locator('#out .vn', has_text=ad).first

async def mekanlar(pg):
    await pg.click('[data-dom=mekan]'); await pg.wait_for_timeout(300)
    if await pg.locator('.il[data-il="İstanbul"]').count():
        await pg.click('.il[data-il="İstanbul"]'); await pg.wait_for_timeout(200)
BITSIN = "e => Promise.all(e.getAnimations({subtree: true}).map(x => x.finished.catch(() => 0)))"   # açılış animasyonu bitmeden renk karşıtlığı ölçülmez
async def gittik(pg, ad):
    await kart(pg, ad).locator('button.vn-b[data-mn]').click(); await pg.wait_for_selector(DLG + '[open]')
    await pg.locator(DLG).evaluate(BITSIN)
async def yenile(pg):
    await pg.reload(); await pg.wait_for_selector('.vn'); await pg.wait_for_timeout(900)

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        # ---- şifresiz telefon: not düğmesi ve not yok
        z = await telefon(b); await mekanlar(z)
        check('şifresiz: "Gittik" düğmesi yok', await z.locator('.vn').count() > 0 and await z.locator('button[data-mn]').count() == 0)
        await z.context.close()

        a = await telefon(b, A, 'mayildiz')
        await mekanlar(a)
        check('her mekân kartında "Gittik" düğmesi', await a.locator('.vn').count() == await a.locator('.vn button.vn-b[data-mn]').count() > 0)
        check('henüz not yok: Gittiklerimiz seçeneği ve durum satırı yok', await a.locator('.il[data-il=gittik]').count() == 0 and await a.locator('.vn-st').count() == 0)
        # 1) pencere
        await gittik(a, 'Glutensiz.com')
        check('pencere: mekân adı ve yeri', await a.inner_text('#mnH') == 'Glutensiz.com' and 'Maltepe' in await a.inner_text('#mnSub'))
        check('tarih bugün, ileri tarih seçilemez', await a.input_value(f'{DLG} [name=mtarih]') == BUGUN.isoformat() and await a.get_attribute(f'{DLG} [name=mtarih]', 'max') == BUGUN.isoformat())
        check('başta: "Kaydet" yok (Güvenliydi dokununca kaydedilir), neden seçimi gizli, ipucu görünür', await a.locator(f'{DLG} .btn').is_hidden()
              and await a.locator(f'{DLG} [data-mdk]').first.is_hidden() and 'hemen kaydedilir' in await a.inner_text('#mnIp'))
        v = await axe_ihlal(a, DLG); check('pencere erişilebilir (axe)', not v, v)
        # 2) güvenliydi: dokununca kaydedilir, pencere kapanır, "Geri al"
        await a.fill(f'{DLG} [name=mnotu]', 'Glutensiz poğaça aldık')
        await a.click(f'{DLG} .tpb[data-m=guvenli]'); await a.wait_for_timeout(900)
        check('"Güvenliydi": pencere kapanır, bildirimde "Geri al"', await a.locator(DLG + '[open]').count() == 0 and (await a.inner_text('#toast')).startswith('Kaydedildi: güvenliydi')
              and await a.locator('#toast .tst-e').inner_text() == 'Geri al')
        st = kart(a, 'Glutensiz.com').locator('.vn-st.ok')
        check('kartta: "Güvenliydi · mayildiz <tarih>" ve not', await st.count() == 1 and 'Güvenliydi · mayildiz' in await st.inner_text() and 'Glutensiz poğaça aldık' in await st.inner_text())
        await a.click('#toast .tst-e'); await a.wait_for_timeout(900)
        check('"Geri al": kayıt silinir', await kart(a, 'Glutensiz.com').locator('.vn-st').count() == 0 and 'Geri alındı' in await a.inner_text('#toast'))
        await gittik(a, 'Glutensiz.com'); await a.click(f'{DLG} .tpb[data-m=guvenli]'); await a.wait_for_timeout(900)
        check('yeniden "Güvenliydi": Gittiklerimiz (1)', await a.locator('.il[data-il=gittik]').count() == 1 and '1' in await a.inner_text('.il[data-il=gittik]'))
        # 3) ileri tarih
        await gittik(a, 'Glutensiz.com')
        await a.evaluate("document.querySelector('%s [name=mtarih]').value = '%s'" % (DLG, (BUGUN + timedelta(days=2)).isoformat()))
        await a.click(f'{DLG} .tpb[data-m=guvenli]'); await a.wait_for_timeout(300)
        check('ileri tarih: kaydedilmez, uyarı', 'İleri bir tarih' in await a.inner_text(f'{DLG} .err') and await a.locator(DLG + '[open]').count() == 1)
        await a.keyboard.press('Escape'); await a.wait_for_timeout(200)

        # ---- ikinci telefon: diğerinin notunu görür, "bize dokundu" ekler
        h = await telefon(b, H, 'heyybenbus')
        await mekanlar(h)
        check('heyybenbus: mayildiz’in notu görünüyor', 'Güvenliydi · mayildiz' in await kart(h, 'Glutensiz.com').locator('.vn-st.ok').inner_text())
        await gittik(h, 'Tatlı Fırın')
        await h.click(f'{DLG} .tpb[data-m=dokundu]'); await h.wait_for_timeout(150)
        check('"Bize dokundu": neden seçimi ve "Kaydet" açılır, not etiketi değişir', await h.locator(f'{DLG} .dk-n').is_visible() and await h.locator(f'{DLG} .btn').is_visible()
              and 'Ne oldu' in await h.inner_text('#mnNotL') and (await h.inner_text(f'{DLG} [data-kapat]')).strip() == 'Vazgeç')
        await h.click(f'{DLG} .nb[data-dn=bulasma]')
        await h.fill(f'{DLG} [name=mnotu]', 'akşam karın ağrısı')
        await ekran(h, 'mekan_not_pencere')
        await h.click(f'{DLG} .btn'); await h.wait_for_timeout(900)
        dk = kart(h, 'Tatlı Fırın').locator('.vn-st.dk')
        t = await dk.inner_text() if await dk.count() == 1 else ''
        check('kartta uyarı: "Bize dokundu · tarih · kim — not · neden"', all(x in t for x in ('Bize dokundu', gun(BUGUN), 'heyybenbus', 'akşam karın ağrısı', 'Çapraz bulaşma')), t)
        check('kaydedildi bildirimi', 'ikinizde de uyarı' in await h.inner_text('#toast'))

        # ---- birinci telefon: yeniler, ikisini de görür; Gittiklerimiz
        await yenile(a); await mekanlar(a)
        check('mayildiz: heyybenbus’un "bize dokundu" uyarısı görünüyor', await kart(a, 'Tatlı Fırın').locator('.vn-st.dk').count() == 1)
        await a.click('.il[data-il=gittik]'); await a.wait_for_timeout(250)
        bas = await a.locator('#out .sec').all_inner_texts()
        check('Gittiklerimiz: önce dokunanlar, sonra güvenli bulduklarımız', [x.split('\n')[0] for x in bas[:2]] == ['Bize dokunanlar', 'Güvenli bulduklarımız'], bas)
        check('Gittiklerimiz: kartta il de yazıyor', 'İstanbul' in await kart(a, 'Glutensiz.com').locator('.vn-m').inner_text())
        await a.locator('#out').evaluate(BITSIN)
        v = await axe_ihlal(a, '#out'); check('Gittiklerimiz erişilebilir (axe)', not v, v)
        await ekran(a, 'mekan_gittiklerimiz')
        # durum satırına dokununca geçmiş; başkasının kaydı silinemez
        await kart(a, 'Tatlı Fırın').locator('.vn-st.dk').click(); await a.wait_for_selector(DLG + '[open]')
        ul = a.locator('#mnL')
        check('geçmişte heyybenbus’un kaydı, mayildiz’de "Sil" yok', 'heyybenbus' in await ul.inner_text() and await ul.locator('[data-msil]').count() == 0)
        await a.keyboard.press('Escape'); await a.wait_for_timeout(200)

        # ---- kendi kaydını silme
        await yenile(h); await mekanlar(h)
        await kart(h, 'Tatlı Fırın').locator('.vn-st.dk').click(); await h.wait_for_selector(DLG + '[open]')
        await h.click(f'{DLG} [data-msil]'); await h.click(f'{DLG} [data-msilevet]'); await h.wait_for_timeout(900)
        check('kendi kaydını sildi: geçmiş ve kartta uyarı yok', await h.locator('#mnL').is_hidden() and await kart(h, 'Tatlı Fırın').locator('.vn-st').count() == 0)
        await h.keyboard.press('Escape')

        # ---- ürün aramasındaki mekân kartında da not görünür
        await a.click('[data-dom=gida]'); await a.wait_for_timeout(200)
        await ara(a, 'maltepe')
        check('Gıda aramasında mekân kartında not', await a.locator('#out .vn-st.ok').count() == 1)
        hedef = await a.evaluate("[...document.querySelectorAll('#out .vn-st, #out .vn-b')].filter(e => e.getBoundingClientRect().height < 32).map(e => e.innerText.slice(0, 30))")
        check('not satırları ve düğmeler en az 32 px', not hedef, hedef)
        for n, pg in (('mayildiz', a), ('heyybenbus', h)):
            check(f'sayfa hatası yok ({n})', not pg.errs, pg.errs)
        await b.close()
    bitir()
asyncio.run(main())
