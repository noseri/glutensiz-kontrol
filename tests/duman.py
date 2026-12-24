#!/usr/bin/env python3
"""Duman testi: gerçek liste (site/data.json) açılıyor ve aranabiliyor mu? Haftalık güncellemeden sonra da çalışır.
Belirli bir ürüne bağlı değildir; yalnızca listenin sağlam olduğunu denetler."""
import asyncio, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from ortak import KOK, check, bitir, tarayici

U = os.environ.get('GK_SITE_GERCEK', 'http://localhost:8767') + '/index.html'
d = json.load(open(os.path.join(KOK, 'site', 'data.json'), encoding='utf-8'))
L = d['lines']
check('liste biçimi: sürüm ve satırlar', d.get('v', 0) >= 4 and len(L) > 1000, (d.get('v'), len(L)))
check('her satırda kalıcı numara, hepsi farklı', all(isinstance(l.get('u'), int) for l in L) and len({l['u'] for l in L}) == len(L))
check('son verilen numara satırlardakinden küçük değil', d.get('son_u', 0) >= max(l['u'] for l in L))
check('iki listeden de satır var', {'ist', 'ank'} <= {l['s'] for l in L})
if 'chd' in d.get('sources', {}):   # üçüncü dernek (bilgi amaçlı) ve mekânlar
    check('Çölyak Hastaları satırları var, bilgi olarak işaretli', sum(l['s'] == 'chd' for l in L) > 1000 and d['sources']['chd'].get('bilgi') == 1)
    vs = d['extras'].get('mekanlar', [])
    check('mekânlar: üç kaynaktan, İstanbul ve Ankara dolu', len(vs) >= 150 and {'chd', 'ank', 'gn'} <= {k for v in vs for k in v['k']}
          and sum(v['il'] == 'İstanbul' for v in vs) >= 80 and sum(v['il'] == 'Ankara' for v in vs) >= 30, len(vs))
    check('mekânlar: her birinde ad, il ve kimlik; kimlikler farklı', all(v.get('ad') and v.get('il') and v.get('id') for v in vs)
          and len({v['id'] for v in vs}) == len(vs))
    check('mekânlar: her birinde kalıcı numara (notlar buna bağlı), hepsi farklı, son verilenden büyük değil',
          all(isinstance(v.get('n'), int) and v['n'] > 0 for v in vs) and len({v['n'] for v in vs}) == len(vs) and d.get('son_m', 0) >= max(v['n'] for v in vs))
    ye = [v for v in vs if v.get('ye')]
    check(f'mekânlar: ne yenebileceği yazan kart var ({sum(1 for v in ye if v["ye"].get("y"))}/{len(vs)})', sum(1 for v in ye if v['ye'].get('y')) >= 20)
    check('mekânlar: "Ne yenir" kaynaklarının kimi, bağlantısı ve ayı sağlam', all(len(k) == 3 and k[0] and re.match(r'(?:https?://.+)?$', k[1]) and re.match(r'(?:20\d\d-\d\d)?$', k[2]) for v in ye for k in v['ye'].get('k', [])),
          [(v['ad'], v['ye']['k']) for v in ye if any(len(k) != 3 or not re.match(r'(?:20\d\d-\d\d)?$', k[2]) for k in v['ye'].get('k', []))][:6])
    check('çelişki işaretleri iki yönlü (iki listenin hariç tuttuğu, ÇHD\'nin onayladığı ürün hariç)',
          all(any(l['i'] in L[x].get('x', []) for x in l['x']) for l in L if l.get('x') and not (l['s'] == 'chd' and l['k'] == 'ok')))
# Kart kararının değişmez kuralları, gerçek listenin bütün satırlarında (sitenin kendi arama ve kart koduyla):
#   1) kart yeşilse ekrandaki İstanbul/Ankara satırlarının HEPSİ iki listede, şartsız ve uyarısızdır;
#   2) bir satırın hariç tuttuğu ürün markasıyla aranınca kart yeşil ya da sarı değil, kırmızıdır;
#   3) gluten uyarısı satırı kendi sözcükleriyle aranınca kart yeşil ya da sarı değildir;
#   4) marka + ürün türü araması yeşilse o tür iki listenin satırında, tek türlü kategorisinde ya da başlığının parantezden
#      önceki bölümünde gerçekten yazıyordur ("pınar salam" ↔ "Salamuralı", "pınar soya sosu" ↔ "Soslar (soya sosu dahil)");
#   5) yeşil kartta "glutensiz" çeşidine bağlı satır yoktur (arama "glutensiz" demedikçe);
#   6) "altı çizili ifadeyi okuyun" diyen kartta altı çizili bir ifade vardır;
#   7) Çölyak Hastaları Derneği satırları olmasa da yeşil kart yeşil kalır (üçüncü liste rengi iyileştirmez).
#   8) onaylı her satır kendi yazısıyla aranınca markası bulunur; "X ürünleri" araması da X'i ilk sırada bulur (yanlış kırmızı yok).
#   9) ilaç barkodu yeşilse iki listede de o ilaç ya biçimi yazılmadan ya da aynı biçimiyle yazıyordur (tablet onayı şurubu kapsamaz).
#  10) çeşit ("sek kaşar", "eker süzme yoğurt"): yeşilse listelerden biri çeşidi adıyla yazıyor, öteki de onu kapsıyordur; iki liste
#      markanın o türdeki tümünü onaylıyorsa kırmızı değildir. Bilinmeyen ya da unlu sözcükte ("bisküvili", "panelenmiş") onay rengi
#      çıkmaz; "bütün markalar serbest" notu da yalnız o türün kendisi için geçerlidir. Kategori sayfası ile sayılar aynıdır.
#   4 ve 5 sitenin kendi eşleştirmesine değil, burada ayrıca yazılmış sade bir okumaya dayanır.
KURALLAR = r"""(() => {
  const kart = (q, dom, b) => {
    st.dom = st.pick = dom; const r = search(q); if (!r) return null;
    const ls = r.res.get(b); if (!ls) return null;
    const d = document.createElement('div'); d.innerHTML = brandCard(b, ls, r.qt, true);
    return d.firstElementChild;
  };
  const renk = k => (k.className.match(/v-([a-z]+)/) || [])[1], SARI = ['ok', 'sart', 'karisik', 'part', 'one', 'bilgi'];
  const h = {yesil: [], haric: [], uyari: [], tur: [], cesit: [], cizili: [], chd: [], kayip: [], bicim: [], cesitAdi: [], etiket: [], oteki: [], tik: [], no: 0, ne: 0, ncs: 0, ni: 0, n: 0, nh: 0, nu: 0, nt: 0, nc: 0, nb: 0};
  // sade okuma: sözcük aynen ya da en çok dört harflik çekim ekiyle ("-lı" eki başka üründür: "çikolatalı gofret" çikolata değil)
  const yazar = (metin, t) => norm(metin).split(' ').some(w => { const n = Math.min(w.length, t.length), k = t.replace(/(si|su|[iu])$/, ''); return w === t || (Math.abs(w.length - k.length) <= 4 && w.startsWith(k.length > 2 ? k.replace(/[kptgbd]$/, '') : k) && !/l[iu]$/.test(w.slice(Math.max(0, k.length - 1))) && !/is$|ek$|ik$/.test(w.slice(k.length))); });
  const TURLER = ['çikolata', 'bisküvi', 'kek', 'kraker', 'gofret', 'makarna', 'un', 'ekmek', 'süt', 'yoğurt', 'peynir', 'kefir', 'dondurma', 'sos', 'soya sosu', 'salça', 'mayonez', 'puding', 'reçel', 'bal', 'helva', 'lokum', 'sucuk', 'salam', 'sosis', 'jambon', 'kavurma', 'kahve', 'sıcak çikolata', 'kakao', 'cips', 'sakız', 'tahin', 'votka', 'bira', 'meyveli yoğurt', 'ayran', 'lor', 'labne', 'kaymak', 'krema', 'tereyağı'];
  const cekirdek = b => (LBY[b] || []).some(l => l.s === 'ist' && l.k === 'ok') && (LBY[b] || []).some(l => l.s === 'ank' && l.k === 'ok');
  const denetle = (k, q, l0) => {   // yeşil ve sarı kartlarda 5, 6 ve 7
    const r = renk(k), yazi = k.querySelector('.vs').textContent;
    if (/altı çizili/.test(yazi) && !k.querySelector('.cond')) h.cizili.push(q);
    // "İstanbul bu markadan yalnız Peynir yazıyor": öteki listede ekrandaki türde satır varsa bu cümle yanlış olur; o zaman satırın kendisi yazar
    const tur = [...k.querySelectorAll('.cname')].map(x => x.textContent), alan = (D.cats.find(c => c.n === tur[0]) || {}).d;
    if (r === 'one' && alan !== 'ilac' && /^Yalnızca (İstanbul|Ankara)/.test(yazi)){
      const o = /^Yalnızca İst/.test(yazi) ? 'ank' : 'ist', ot = (LBY[l0.b] || []).filter(l => l.s === o && l.k === 'ok' && l.d === alan), ay = ot.some(l => tur.includes(CAT[l.c].n));
      // öteki liste o türde markayı yalnız "etiketini okuyun" diye yazıyorsa bunu söyler (Falım sakız)
      const rd = !ay && LBY[l0.b].some(l => l.s === o && l.k === 'read' && tur.includes(CAT[l.c].n)), son = norm(q).split(' ').pop();
      h.no++;
      // "özgüllü kaymak": İstanbul bütün süt ürünlerini onaylıyor, Ankara kaymağını yazmıyor
      if (/ ayrıca yazmıyor; /.test(yazi) ? ot.some(l => l.o || CAT[l.c].tur.h.includes(son)) :
          /bu türde yalnız/.test(yazi) !== ay || /bu türde markayı onaylamıyor/.test(yazi) !== rd || /bu markadan yalnız/.test(yazi) !== (!ay && !rd && ot.length > 0)) h.oteki.push(q.slice(0, 60) + ' → ' + yazi.slice(0, 160));
    }
    if (r !== 'ok') return;
    h.nc++;
    if (alan !== 'ilac'){   // yeşil karttaki her çift tikin dayanağı var: satır iki listede, ya da ekrandaki öyle bir satırın eşi, ya da markanın bütün ununu onaylayan satırın karşılığı
      const s1 = search(q), K = karar(l0.b, s1.res.get(l0.b), s1.qt), ik = (K.ara || {}).ik, un = norm(q).split(' ').some(w => /^un(u|lari?)?$/.test(w));
      if (ik && K.goster.some(l => l.k === 'ok' && KAYNAK(l.s) && ik.has(l.i) && l.st !== 'both' && !K.goster.some(o => o.st === 'both' && o.s !== l.s && (o.p || []).includes(l.i))
        && !(un && (l.p || []).some(i => LN[i].g === 2 && LN[i].c === 'un')))) h.tik.push(q.slice(0, 60));
      // onay başka başlıktaki geniş bir sözden geliyorsa ("Dost Süt ürünleri" → tereyağı) kart yeşil olmaz; peynir sözü loru ve labneyi kapsar
      const genel = (e, c) => e.o && e.c !== c && !(e.c === 'peynir' && ['lor', 'labne'].includes(c)), son = norm(q).split(' ').pop();
      if (K.goster.some(l => l.k === 'ok' && KAYNAK(l.s) && l.st === 'both' && !l.f && (l.p || []).length && l.p.every(i => genel(LN[i], l.c)))
        || (/ ayrıca yazmıyor; /.test(yazi) && K.goster.some(l => genel(l, son)))) h.tik.push('geniş söz: ' + q.slice(0, 60));
    }
    const satir = [...k.querySelectorAll('li.li')].filter(x => !x.querySelector('.src.s-chd'));
    if (!/gluten/.test(norm(q)) && !/gluten/.test(norm(BN[l0.b])) && satir.some(x => /(^| )gluten ?(siz|free)( |$)/.test(norm(x.querySelector('.tx').textContent)) && !/(ibaresi|oldugu|urunleri glutensiz)/.test(norm(x.querySelector('.tx').textContent)))) h.cesit.push(q);
  };
  for (const l of LN){
    if (l.s === 'chd' || !l.b || l.k !== 'ok') continue;
    const k = kart(l.t, l.d, l.b); if (!k){ if (norm(l.t).split(' ').length <= 15) h.kayip.push(l.t.slice(0, 60)); continue; }   // uzun cümle aramaya yazılmaz
    h.n++; denetle(k, l.t, l);
    if (renk(k) !== 'ok') continue;
    // karşı listenin "markanın tümü" satırı eş olarak gösterilebilir: o liste ürünü zaten kapsıyor
    const kotu = [...k.querySelectorAll('li.li')].filter(x => !x.querySelector('.src.s-chd')).some(x => !x.querySelector('.mk.m-ok') && !/markanın tümünü/.test(x.querySelector('.mk').title)) || k.querySelector('.m-no');
    if (kotu) h.yesil.push(l.t.slice(0, 80));
  }
  for (const b in BN){
    if ((LBY[b] || []).some(l => l.d === 'gida') && cekirdek(b)) for (const t of TURLER){
      const q = BN[b].replace(/\s*\(.*/, '') + ' ' + t, k = kart(q, 'gida', b); if (!k) continue;
      h.nt++; denetle(k, q, LBY[b][0]);
      if (renk(k) !== 'ok') continue;
      const ts = norm(t).split(' ').filter(x => !norm(BN[b]).split(' ').includes(x)), var1 = l => ts.every(x => yazar([l.t.replace(/\([^)]*(hari[çc]|d[ıi][şs][ıi]nda|gluten i[çc]er)[^)]*\)/gi, ' '), (CAT[l.c].n || '').split(/[(,]/)[0], (D.heads[l.h] || '').split('(')[0]].join(' '), x));
      // bir liste ürünü adıyla, öteki markanın o türdeki tümünü sayabilir ("Sek Yoğurt" ↔ "Sek … Meyveli Yoğurtları")
      // ya da markanın bütün süt ürünlerini tek sözle onaylayabilir ("Dost Süt ürünleri" ↔ "Dost Peynir")
      const SUT = 'sut ayran yogurt kefir peynir lor labne kaymak krema tereyagi'.split(' '), son = ts[ts.length - 1];
      const adi = l => (l.o && ts.length === 1 && SUT.includes(son)) || var1(l), tumu = l => l.g && yazar([l.t, (CAT[l.c].n || '').split(/[(,]/)[0], (D.heads[l.h] || '').split('(')[0]].join(' '), son);
      const butun = l => (n => n.includes(' ') && (' ' + norm(l.t) + ' ').includes(' ' + n + ' '))(norm((CAT[l.c].n || '').split(/[(,]| ve /)[0]));   // "Fo … Pasta Malzemeleri": kategorinin tümü ("Toz kaymak" da)
      const gm = s => LBY[b].filter(l => l.s === s && l.k === 'ok' && l.d === 'gida'), G = {ist: gm('ist'), ank: gm('ank')};
      // biri ürünü adıyla sayar; öteki de ya adıyla, ya markanın o türdeki tümüyle, ya da "tüm markalar serbesttir" notuyla
      const oteki = (s, o) => G[s].some(l => adi(l) || tumu(l) || ((l.g === 2 || butun(l)) && G[o].some(x => adi(x) && x.c === l.c))) || (ts.length === 1 && LN.some(n => n.s === s && n.k === 'note' && n.af === 1 && CAT[n.c].tur.h.includes(son)));
      if (!(G.ist.some(adi) && oteki('ank', 'ist')) && !(G.ank.some(adi) && oteki('ist', 'ank'))) h.tur.push(q);
      // üçüncü liste olmadan da yeşil mi?
      const hepsi = LBY[b]; LBY[b] = hepsi.filter(l => l.s !== 'chd'); h.nb++;
      const k2 = kart(q, 'gida', b); LBY[b] = hepsi;
      if (k2 && renk(k2) !== 'ok') h.chd.push(q + ' → ' + renk(k2));
    }
    if (cekirdek(b) && BN[b]){   // "pınar ürünleri" de "pınar" gibi önce Pınar'ı açar
      st.noAuto = true; const ilk = q => { st.dom = st.pick = LBY[b][0].d; results(q); const e = out.querySelector('article.card .vt, .brow .bn, .card.v-no .vt'); return e && e.textContent; };
      const ad = BN[b].replace(/\s*\(.*/, ''), a1 = ilk(ad), a2 = ilk(ad + ' ürünleri'); if (a1 !== a2) h.kayip.push(ad + ' ürünleri: ' + a1 + ' ↔ ' + a2);
    }
    const k = (LBY[b] || []).length && kart(BN[b], LBY[b][0].d, b);
    if (k) denetle(k, BN[b], LBY[b][0]);
    if (k && renk(k) === 'ok' && (k.querySelector('.m-no') || k.querySelector('.m-part') || k.querySelector('.m-one'))) h.yesil.push('marka: ' + BN[b]);
  }
  for (const l of LN){
    if (!l.b || l.d === 'ilac') continue;
    if (l.n) for (const ad of l.n){
      const q = norm(ad).split(' ').filter(w => !norm(BN[l.b] || '').split(' ').includes(w)).join(' '); if (!q) continue;
      const k = kart((BN[l.b] || l.b) + ' ' + q, l.d, l.b); if (!k) continue;
      h.nh++; if (SARI.includes(renk(k))) h.haric.push(BN[l.b] + ' ' + q + ' → ' + renk(k));
    }
    if (l.k === 'warn'){
      const k = kart(l.t, l.d, l.b); if (!k) continue;
      h.nu++; if (SARI.includes(renk(k))) h.uyari.push(l.t.slice(0, 70) + ' → ' + renk(k));
    }
  }
  const BIC = ['tablet|draje|film|tb', 'kapsul', 'surup|suspansiyon|solusyon|damla|oral|cozelti|likit', 'krem|pomad|merhem|jel|losyon|emulgel', 'ampul|flakon|enjek|infuzyon|serum|kartus', 'sprey|spray|inhaler|aerosol|turbuhaler|nebul',
    'sase|granul|toz|efervesan', 'fitil|supozit|ovul|vajinal', 'patch|flaster|bant'].map(x => new RegExp('(^| )(' + x + ')')), bic = t => /(^| )(goz|kulak|burun)/.test(norm(t)) ? [90] : BIC.map((r, i) => r.test(norm(t)) ? i : -1).filter(i => i >= 0);
  for (const l of LN){
    const bk = l.s === 'chd' && l.d === 'ilac' && l.b && (l.t.match(/\((\d{8,14})/) || [])[1]; if (!bk || !cekirdek(l.b)) continue;
    const k = kart(bk, 'ilac', l.b); if (!k) continue; h.ni++;
    const f = bic(l.t); if (renk(k) !== 'ok' || !f.length) continue;
    if (!['ist', 'ank'].every(s => LBY[l.b].some(o => o.s === s && o.k === 'ok' && (x => !x.length || x.some(i => f.includes(i)))(bic(o.t))))) h.bicim.push(l.t);
  }
  st.noAuto = true;
  const bak = q => { st.dom = st.pick = 'gida'; st.q = q; results(q); const e = out.querySelector('article.card'); return e ? renk(e) : out.querySelector('.brow') ? 'kategori' : 'yok'; };
  const ONAY = ['ok', 'sart', 'karisik', 'part', 'one'], RISK = ['bisküvili', 'gofretli', 'panelenmiş', 'çıtır', 'kadayıflı', 'oreolu', 'unlu', 'ekmekli', 'soğuk', 'badem', 'qwerty'];
  // çeşit: marka × (tür + çeşit). Yeşilse iki listeden biri çeşidi adıyla, öteki adıyla ya da markanın o türdeki tümüyle onaylamıştır
  for (const b in BN) for (const c of new Set((LBY[b] || []).filter(l => l.d === 'gida' && l.k === 'ok' && KAYNAK(l.s)).map(l => l.c))){
    const T = CAT[c].tur, tur = T.h[0]; if (!tur || !CESITLER[tur] || T.q.length || norm(BN[b]).split(' ').some(w => w.startsWith(tur))) continue;
    const ad = BN[b].replace(/\s*\(.*/, ''), gm = s => LBY[b].filter(l => l.s === s && l.k === 'ok' && l.c === c), tumu = l => l.g && !l.y, yaz = (l, w) => norm(l.t).split(' ').some(x => x === w || (x.startsWith(w) && x.length - w.length <= 4));
    const cs = CESITLER[tur].split(' '), sec = [...new Set([cs[cs.length - 1], cs[(b.length * 7) % cs.length], ...(tur === 'peynir' ? ['kasar', 'tulum', 'hellim'] : tur === 'makarna' ? ['penne'] : [])])];
    for (const w of sec){
      const q = ad + ' ' + w + (CESIT_TUR[w] ? '' : ' ' + tur), r = bak(q); h.ncs++;
      const [i, a] = [gm('ist'), gm('ank')], kapsar2 = ls => ls.some(l => yaz(l, w) || tumu(l)), adla = i.concat(a).some(l => yaz(l, w));
      if (r === 'ok' && !(kapsar2(i) && kapsar2(a) && adla)) h.cesitAdi.push(q + ' → yeşil');
      if (i.some(tumu) && a.some(tumu) && ['no', 'yok'].includes(r)) h.cesitAdi.push(q + ' → kırmızı');
    }
    // "Schar (Tüm ürünleri)": bir liste markanın bütün ürünlerini onaylıyorsa kart "tek listede" der ve bu sözü yazar
    const w0 = RISK[(b.length * 3 + c.length) % RISK.length], w = norm(w0).startsWith(tur) ? 'gofretli' : w0, q = ad + ' ' + w + ' ' + tur, r = bak(q);   // "ekmekli ekmek" ekmektir
    const butun = r === 'one' && /diyerek markanın bütün ürünlerini onaylıyor/.test((out.querySelector('article.card .vs') || {}).textContent || '');
    if (ONAY.concat('rd').includes(r) && !butun && !LBY[b].some(l => l.k === 'read' || yaz(l, norm(w)))) h.cesitAdi.push(q + ' → ' + r);
  }
  // birleşik tür: "Barilla Arrabiata Sos" (makarna sosu) makarnayı onaylamaz: "barilla arrabiata makarna" yeşil olamaz
  for (const l of LN){
    if (l.s === 'chd' || l.k !== 'ok' || !l.b || l.d !== 'gida') continue;
    const T = CAT[l.c].tur, q0 = T.q.find(w => D._ana.has(w)); if (!q0 || norm(l.t).includes(q0)) continue;
    for (const w of norm(l.t).split(' ').filter(w => w.length > 3 && !norm(BN[l.b]).split(' ').includes(w) && !T.h.concat(T.a).some(x => w.startsWith(x)))){
      const q = BN[l.b].replace(/\s*\(.*/, '') + ' ' + w + ' ' + q0; h.ncs++;
      if (bak(q) === 'ok' && !(LBY[l.b] || []).some(x => x.k === 'ok' && norm(x.t).includes(w) && (norm(x.t).includes(q0) || CAT[x.c].tur.h[0] === q0))) h.cesitAdi.push(q + ' → yeşil');
    }
  }
  // "bütün markalar serbest" notu: bilinmeyen marka + tür → sarı; araya başka ürün anlatan sözcük girerse kırmızı
  for (const n of afNotes('gida')){
    const T = CAT[n.c].tur, tur = T.q.concat(T.h).join(' '); if (!T.h.length || T.h[0] === 'kahve') continue;
    if (!['one', 'rd'].includes(bak('qqqxyz ' + tur))) h.cesitAdi.push('qqqxyz ' + tur + ' → ' + bak('qqqxyz ' + tur));
    for (const w of RISK.slice(0, -1)) if (ONAY.concat('rd').includes(bak('qqqxyz ' + w + ' ' + tur))) h.cesitAdi.push('qqqxyz ' + w + ' ' + tur + ' → onay rengi');
    for (const w of ['burger', 'çorbası', 'tatlısı', 'lahmacun']) if (ONAY.concat('rd').includes(bak('qqqxyz ' + tur + ' ' + w))) h.cesitAdi.push('qqqxyz ' + tur + ' ' + w + ' → onay rengi');
  }
  // kategori sayfasındaki bölümler ana sayfadaki sayılarla aynı kuraldan
  for (const c of D.cats){
    if (!(CATL[c.id] || []).length) continue;
    const d = document.createElement('div'); d.innerHTML = catView(c.id); const n = catCounts(c.id), yesil = d.querySelectorAll('.brow .chip.c-ok').length;
    if (yesil !== n.both) h.cesitAdi.push('kategori ' + c.n + ': sayfada ' + yesil + ', sayımda ' + n.both);
    // etiket: "ürünler farklı" iki listenin de o türde yazdığı marka içindir; tek listede olan "Sadece …"dır ve altında öteki listenin ne yazdığı görünür
    const m = new Map(); CATL[c.id].forEach(l => { if (l.b && l.k === 'ok' && KAYNAK(l.s)) m.set(l.b, (m.get(l.b) || new Set()).add(l.s)); });
    m.forEach((k, b) => { const s = groupStatus(b, c.id), tek = s === 'ist' || s === 'ank'; h.ne++;
      if ((s === 'part' && k.size < 2) || (tek && (k.size > 1 || !k.has(s))) || (tek && c.d !== 'ilac' && !otekiListe(b, c.id, LBY[b].filter(l => l.c === c.id)))) h.etiket.push(BN[b] + ' / ' + c.n + ' → ' + s);
      // aramayla süzülmüş kategoride yalnız bir listenin satırları kalmış olabilir: öteki listede bu türde satır varken "kaydı yok" denmez
      if (k.size > 1) for (const x of k) if (/kaydı yok/.test(otekiListe(b, c.id, LBY[b].filter(l => l.c === c.id && l.s === x)))) h.etiket.push(BN[b] + ' / ' + c.n + ': ' + x + ' satırlarıyla süzülünce "kaydı yok"'); });
  }
  st.q = ''; st.noAuto = false; st.dom = st.pick = 'gida'; home();
  return h;
})()"""

# Doğal ürün cevabı ("biftek", "mercimek") listeye karışmaz: hiçbir markanın adı doğal ürün sayılmaz ve bilinen bir markanın adı aramada
# yok sayılmaz ("namet biftek"). Adı zaten günlük bir sözcük olan birkaç marka ("Sade Organik", "Kaya") dışında.
DOGAL_KURAL = r"""(() => {
  const ad = b => BN[b].replace(/\s*\(.*/, ''), bs = Object.keys(BN).filter(b => BN[b]), Y = ['biftek', 'mercimek', 'tavuk göğsü', 'ıspanak', 'badem'];
  const bul = (q, id) => { const d = dogalBul(q); return d && d.g.id === id; };
  return {n: bs.length, tek: bs.filter(b => dogalBul(BN[b]) || dogalBul(ad(b))).map(ad), iki: bs.filter(b => Y.some(y => dogalBul(ad(b) + ' ' + y))).map(ad),
    kayip: DOGAL.flatMap(g => g.ad.split('|').flatMap(x => x.split('=')).filter(y => !bul(y, g.id)))};
})()"""

async def main():
    async with async_playwright() as p:
        b = await tarayici(p)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(U); await pg.wait_for_selector('.grid', timeout=15000)
        check('ana sayfa açıldı, kategoriler çizildi', await pg.locator('.grid a, .grid button').count() > 10)
        h = await pg.evaluate(KURALLAR)
        check(f'yeşil kart: gösterilen bütün satırlar iki listede, şartsız ve uyarısız ({h["n"]} satır ve bütün markalar arandı)', h['n'] > 3000 and not h['yesil'], h['yesil'][:8])
        check(f'hariç tutulan ürün arandığında kart onay rengi değil ({h["nh"]} arama)', h['nh'] >= 40 and not h['haric'], h['haric'][:12])
        check(f'gluten uyarısı satırı arandığında kart onay rengi değil ({h["nu"]} arama)', h['nu'] >= 50 and not h['uyari'], h['uyari'][:12])
        check(f'marka + tür araması yeşilse o tür iki listede de yazıyor ({h["nt"]} arama)', h['nt'] >= 500 and not h['tur'], h['tur'][:12])
        check(f'yeşil kartta "yalnız glutensiz çeşidi" satırı yok ({h["nc"]} yeşil kart)', h['nc'] >= 300 and not h['cesit'], h['cesit'][:12])
        check('"altı çizili" diyen kartta altı çizili ifade var', not h['cizili'], h['cizili'][:12])
        check(f'üçüncü liste olmadan da yeşil kart yeşil ({h["nb"]} kart)', h['nb'] >= 100 and not h['chd'], h['chd'][:12])
        check('onaylı her satır kendi yazısıyla bulunur; "X ürünleri" aramasında da önce X çıkar', not h['kayip'], h['kayip'][:12])
        check(f'yeşil ilaç barkodunun biçimi iki listede de yazıyor ({h["ni"]} barkod)', h['ni'] >= 200 and not h['bicim'], h['bicim'][:12])
        check(f'çeşit adları: yeşil yalnız adı yazıyorsa, bilinmeyen ve unlu çeşit onaysız ({h["ncs"]} arama)', h['ncs'] >= 200 and not h['cesitAdi'], h['cesitAdi'][:12])
        check(f'kategoride marka etiketi: "ürünler farklı" yalnız iki listenin de yazdığı türde, tek listedekinin altında açıklaması var ({h["ne"]} marka)', h['ne'] >= 1000 and not h['etiket'], h['etiket'][:12])
        check(f'tek listedeki ürünün kartında öteki listenin ne yazdığı doğru ({h["no"]} kart)', h['no'] >= 300 and not h['oteki'], h['oteki'][:8])
        check('yeşil karttaki her çift tikin dayanağı var', not h['tik'], h['tik'][:12])
        g = await pg.evaluate(DOGAL_KURAL)
        check('doğal ürün adlarının her biri bulunuyor', not g['kayip'], g['kayip'][:8])
        check(f'marka adı doğal ürün sanılmıyor, aramada yok sayılmıyor ({g["n"]} marka)', len(g['tek']) <= 5 and len(g['iki']) <= 15, (g['tek'][:8], g['iki'][:20]))
        await pg.fill('#q', 'ıspanak'); await pg.wait_for_timeout(400)
        check('"ıspanak": ilk kart doğal ürün cevabı', await pg.evaluate("document.querySelector('#out > article.card').className.includes('dogal v-ok')"))
        for q in ('ekmek', 'glutensiz', 'cips'):   # kategori adı da olabilir, marka kartı da
            await pg.fill('#q', q); await pg.wait_for_timeout(400)
            # bilgi amaçlı listenin "gluten içerir" uyarısı kırmızı kart olabilir; ama onaylı sonuç da olmalı
            check(f'"{q}" araması sonuç veriyor', await pg.locator('article.card, main h2').count() > 0 and await pg.locator('.v-ok, .v-one, .v-part, .cat, .brow').count() > 0)
        await pg.fill('#q', 'qqqxyzbulunmaz'); await pg.wait_for_timeout(400)
        check('bulunmayan aramada kırmızı kart', await pg.locator('.v-no').count() == 1)
        await pg.fill('#q', 'qqqxyz maden suyu'); await pg.wait_for_timeout(400)   # Ankara: "Bütün markalar serbesttir"
        check('"bütün markalar serbest" türünde bilinmeyen marka kırmızı değil, derneğin notu görünür', await pg.locator('.v-no').count() == 0 and 'markalar' in await pg.locator('.v-one .note').inner_text())
        await pg.fill('#q', 'qqqxyz bisküvili süt'); await pg.wait_for_timeout(400)
        check('unlu çeşitte o not geçerli değil: kırmızı kart', await pg.locator('.v-no').count() == 1)
        await pg.fill('#q', ''); await pg.click('[data-dom=ilac]'); await pg.fill('#q', 'qqqxyzbulunmaz'); await pg.wait_for_timeout(400)
        check('listede olmayan ilaç: "almıyorsunuz" denmez, eczacıya yönlendirir', await pg.locator('.v-no').count() == 0 and 'eczacınıza' in await pg.locator('.ilac-yok').inner_text())
        await pg.fill('#q', ''); await pg.click('[data-dom=gida]')
        await pg.fill('#q', ''); await pg.wait_for_timeout(300)
        await pg.click('[data-dom=mekan]'); await pg.wait_for_timeout(400)
        check('Mekânlar sekmesi: İstanbul mekânları ilçe ilçe', await pg.locator('.vn').count() >= 50 and await pg.locator('#out .sec').count() >= 10)
        await pg.fill('#q', 'kadıköy'); await pg.wait_for_timeout(400)
        check('Mekânlar sekmesinde arama ("kadıköy")', await pg.locator('.vn').count() >= 5)
        await pg.fill('#q', ''); await pg.wait_for_timeout(300)
        check('sayfa hatası yok', not errs, errs)
        await b.close()
asyncio.run(main())
bitir()
