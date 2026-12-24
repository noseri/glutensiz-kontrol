// Glutensiz Kontrol — Dernek listeleri: satır işaretleri, arama, marka kartları, kategori kutuları.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- satır işaretleri
// Metin önce aynı uzunlukta sadeleştirilir (ı/i, ş/s, büyük harf); kalıplar tek yazımla yazılır, "HARİÇ" de "hariç" de bulunur.
const HARF = {'ç':'c','ğ':'g','ı':'i','ö':'o','ş':'s','ü':'u','â':'a','î':'i','û':'u'};
const katla = s => s.replace(/İ/g, 'i').replace(/I/g, 'i').toLowerCase().replace(/[çğıöşüâîû]/g, c => HARF[c]);
const NEG = /\bgluten\s+(?:icer(?:ir|iyor|mektedir|ebilir|digi)|bulun?maktadir|var(?:dir)?\b|ihtiva\s+e\w+)|\bglutenli(?:dir(?:ler)?)?\b|\balma(?:yiniz|yin\b|maliyiz)|\bkullanma(?:yiniz|maliyiz)|\bkullanilmamali(?:dir)?|\btuketilmemeli(?:dir)?|\btuketme(?:yiniz|yin\b)|\byeme(?:yin|yiniz)\b|\byememeliyiz|\byasak(?:tir)?\b|\b(?:serbest|uygun)\s+degil(?:dir)?/g;
const COND = /\bharic(?!en\b)\w*|\bdisinda\w*|\b[^\s(),;:]+\s+olmayanlar\b|\bkapali\s+plastik\w*|\betiket(?:ini|leri|lerine|i|ine)?\s+(?:okuy\w*|dikkat\w*|bak\w*)|\buzeri(?:ni)?\s+oku\w*|\bokuyarak\b|\bokuyun(?:uz)?\b|\bokunmali\w*|\bsadece\s+[^,.;)]{1,60}(?![^\s,.;)])|\b(?:uzerinde\s+|paket\s+arkasinda\s+)?gluten(?:siz|free|\s+free|\s+icermez)\s+(?:yazan\w*|yazili\w*|yazacak|yazmali\w*|yaziyorsa|ibareli\w*|etiketi?\s+olan\w*|etiketli\w*|amblem\w*)|\bglutenfree\s+(?:uyarisi|logosu)\s+\w+|\bgluten(?:siz|free|\s+free)\s+ibare\w*(?:\s+olan\w*)?|[^\s(),;:][^(),;:]{2,59}?\s+(?:kosuluyla|sartiyla)|\bo\s+harfinde\s+nazar\s+boncu[^),;]*|[^\s(-]+\s+olanlara\s+lutfen\s+dikkat|\bdikkat\b/g;
function decorate(text){
  const t = String(text ?? '').replace(/\u0307/g, ''), k = katla(t), isler = [];
  for (const [rx, cls] of [[NEG, 'neg'], [COND, 'cond']]){
    for (const m of k.matchAll(rx)){
      const a = m.index, z = a + m[0].length;
      if (m[0] && !isler.some(x => a < x[1] && z > x[0])) isler.push([a, z, cls]);
    }
  }
  let h = '', i = 0;
  isler.sort((x, y) => x[0] - y[0]).forEach(([a, z, cls]) => { h += esc(t.slice(i, a)) + '<span class="' + cls + '">' + esc(t.slice(a, z)) + '</span>'; i = z; });
  return h + esc(t.slice(i));
}
// ---- aranan ürün ile satır arasındaki bağ
// Arama satırları geniş toplar: marka, kategori, başlık ve sözcük başı. Kartın RENGİ için bu yetmez: "pınar salam"
// araması "Salamuralı Beyaz Peynir"e, "pınar soya sosu" kategorinin adındaki "(soya sosu dahil)"e takılır. Renk yalnızca
// aranan ürünü gerçekten yazan satırlardan çıkar. Bir satır ürünü üç yoldan yazar:
//   kendi metninde ("Tukaş Domates Salçası"); tek tür toplayan kategorisinde (PUDİNG başlığındaki "Dr. Oetker Kakaolu");
//   ya da satırda yalnız marka varsa başlığın saydığı türlerde (KURUYEMİŞ ve ÇEREZLER altındaki "Peyman").
// Sözcük tam ya da Türkçe çekim ekiyle tutmalı: "kek" "keki, kekler"dir, "kekikli" değildir.
const EK = /^(?:y?[iu]|s[iu]|[iu]n|n[iu]n|[dt][ea]n?|l[ea]r(?:[iu](?:n[iu]?n?)?|[dt][ea]n?)?)$/, LI = /^l[iu](?:l[ea]r[iu]?)?$/;
const IKI_HARF = new Set(['un', 'su', 'et']), SERT = {g:'k', b:'p', d:'t'};
let GOVDE = new Map();   // sözcük → çekim eki atılmış hâlleri: "kremalar" ve "kremasi" ikisi de "krema"dır, "ekmegi" "ekmek"tir
function govdeler(w){
  let g = GOVDE.get(w);
  if (!g){
    g = [w];
    for (let i = 2; i < w.length; i++){
      const k = w.slice(0, i);
      if ((i < 3 && !IKI_HARF.has(k)) || !EK.test(w.slice(i))) continue;
      g.push(k);
      if (i > 3 && SERT[k[i - 1]]) g.push(k.slice(0, -1) + SERT[k[i - 1]]);
    }
    GOVDE.set(w, g);
  }
  return g;
}
const ayni = (w, t) => w === t || (w[0] === t[0] && govdeler(w).some(k => govdeler(t).includes(k)));
const ekli = (a, b, rx) => b.length > a.length && a.length > 1 && b.startsWith(a) && rx.test(b.slice(a.length));
// "glutensiz", "ürünleri", "çeşitleri" ürünü ayırmaz
const BOS = /^(?:gluten(?:siz\w*|free|li\w*)?|free|urun\w*|cesi[td]\w*|marka\w*|tum|butun|hepsi|ve|ile|serbest)$/, CESIT = /^(?:glutensiz|glutenfree)$/;
const DOLGU = /^(?:urun\w*|cesi[td]\w*|marka\w*|tum|butun|hepsi|ve|ile)$/;   // aramada da bir şey ayırmaz; satırda yazması beklenmez
let SOZLUK = new Map(), TURC = new Map();   // sekmenin satırlarında geçen bütün sözcükler · tür sözcüğü önbelleği (yeni veri gelince boşalır)
// aramada ürünün adı değil yalnız türü mü yazılmış? "tukaş salça" türü sorar; "tamek domates salçası" bir ürünü (salça kategorisinde "domates" tür değildir)
const turAramasi = (l, P) => { const T = (CAT[l.c] || {}).tur || bosTur, w = T.q.concat(T.h, T.a.filter(x => !T.n.includes(x) || D._ana.has(x))); return P.every(t => w.some(x => ayni(x, t))) || (!T.h.length && P.every(turMu)); };
const turMu = t => { let v = TURC.get(t); if (v === undefined){ v = (D.tur || []).some(x => ayni(x, t)); TURC.set(t, v); } return v; };
// yazılmakta olan yarım sözcük ("pey") listede geçmez, baştan eşleşir; tamamı bilinen sözcük ("salam") yalnız kendisiyle
const yarim = t => !(SOZLUK.get(st.dom) || new Set([t])).has(t);
// satırın onayladığı sözcükler: metni, hariç tutulan adlar çıkarılmış
function metni(l){
  if (!l.mt){
    let s = ' ' + norm(l.t) + ' ';
    const kalan = [];
    l.nx = (l.n || []).map(norm);
    l.nx.forEach(p => { if (s.includes(' ' + p + ' ')) s = s.split(' ' + p + ' ').join(' '); else kalan.push(...p.split(' ')); });
    // tek sözcüklük hariç adın çekimli hâli de onay değildir: "külah … kullanılmaksızın … külahtan kaynaklanabilecek"
    const tek = l.nx.filter(p => p.length > 3 && !p.includes(' '));
    l.mt = s.split(' ').filter(w => w && !tek.some(p => w.startsWith(p) && w.length - p.length <= 4));
    kalan.forEach(x => { const i = l.mt.indexOf(x); if (i >= 0) l.mt.splice(i, 1); });
  }
  return l.mt;
}
const markaSoz = b => (BNORM[b] || '').split(' ').concat(b || []).filter(Boolean);
// ürün sözcükleri: metinden marka adı ve ürünü ayırmayan sözler çıkarılmış. l.su: "süt" yalnız "süt ürünleri" içinde geçiyor
function kendi(l){
  if (!l.ke){
    const mw = markaSoz(l.b), m = metni(l), sut = m.filter(w => w === 'sut').length;
    l.su = sut > 0 && m.filter((w, i) => w === 'sut' && /^urun/.test(m[i + 1] || '')).length === sut;
    l.ke = m.filter(w => !mw.includes(w) && !BOS.test(w));
  }
  return l.ke;
}
// başlığın parantezden öncesi (saydığı türler), parantez içi (şartı) ve birden çok tür mü saydığı
function basligi(l){
  const c = D._bas || (D._bas = new Map());
  if (!c.has(l.h)){ const h = String(D.heads[l.h] || ''), i = h.indexOf('('); c.set(l.h, [norm(i < 0 ? h : h.slice(0, i)).replace(/^ekmek ustu /, '').split(' ').filter(Boolean), i < 0 ? [] : norm(h.slice(i)).split(' ').filter(Boolean), /[-–,/]| ve /i.test(i < 0 ? h : h.slice(0, i))]); }
  return c.get(l.h);
}
const bosTur = {q:[], h:[], a:[], n:[], y:[], k:false};
const uyar = (ws, t, bas) => ws.some(w => ayni(w, t) || (yarim(t) && w.startsWith(t)) || ekli(w, t, LI) || (!(bas && turMu(t)) && ekli(t, w, LI)));
// l satırı aranan ürün sözcüklerinin (P) hepsini yazıyor mu? null: hayır · {d: 2 tam, 1 yalnız ana tür ("sos" → çikolata sosu),
// dis: satırın metninde değil kategorisinde ya da başlığında yazan sözcükler}
function bag(l, P){
  const ke = kendi(l), dis = [], T = (CAT[l.c] || {}).tur || bosTur;
  for (let i = 0; i < P.length; i++) if (!uyar(ke, P[i], i === P.length - 1)) dis.push(P[i]);
  if (!dis.length) return {d: l.su && P.some(t => ayni('sut', t)) ? 1 : 2, dis, baska: baskaTur(T, P)};
  if (l.g === 2){   // satırda yalnız marka adı var: başlığın saydığı bütün türler
    const bas = basligi(l)[0], gen = bas.concat(T.q, T.h, T.a, (CAT[l.c] || {}).ana || []);
    if (!dis.every(t => gen.some(w => ayni(w, t) || (yarim(t) && w.startsWith(t))))) return null;
    // başlığın son sözcüğü de türdür: "BADEM SÜTÜ" altındaki "Alpro" badem sütüdür
    const d = turDuzeyi(T.q.length ? {q: T.q.concat(bas.slice(0, -1)), h: T.h.concat(bas.slice(-1)), a: T.a, k: T.k} : T, P);
    return d ? {d, dis} : null;
  }
  // tek türü yazan ara başlık da satırın türüdür: "GRANÜL KAHVE", "YAŞ PASTA", "PROFİTEROL". Karışık kategoride yalnız bilgi
  // listesinde ("VİSKİ"): Ankara "Mey Cin"i RAKI başlığına yazmış
  const bs = basligi(l), tekBas = !bs[2] && bs[0].length === 1;
  if (!T.h.length && !(tekBas && !KAYNAK(l.s))) return null;
  const ara = tekBas || (!bs[2] && bs[0].some(w => ayni(w, T.h[0]))) ? bs[0] : [];
  const tw = T.q.concat(T.h, T.a, ara);
  if (!dis.every(t => tw.some(w => ayni(w, t) || (yarim(t) && w.startsWith(t))))) return null;
  // aranan tür satırın türü değil, yalnız niteleyeni: "barilla peynirli makarna" ↔ "Barilla Peynirli Cevizli sos" (makarna sosu)
  if (!P.some(t => T.h.concat(T.a).some(w => ayni(w, t))) && dis.some(t => T.q.some(w => ayni(w, t)) && [...D._ana].some(w => ayni(w, t)))) return null;
  // ürünün bir sözcüğü satırda yazıyorsa niteleyen odur: "badem" (metin) + "içeceği" (tür)
  const d = dis.length < P.length || dis.some(t => ara.some(w => ayni(w, t)) && !T.h.some(w => ayni(w, t))) ? 2 : turDuzeyi(T, P);
  return d ? {d, dis} : null;
}
// aranan tür satırda başka türden bir ürünün adında mı geçiyor? "yayla peynir" ↔ maya kategorisindeki "Yayla Peynir, Yoğurt … Mayaları"
const baskaTur = (T, P) => T.h.length > 0 && P.some(t => D._saf.some(w => ayni(w, t))) && !P.some(t => T.h.concat(T.a).some(w => ayni(w, t)));
function turDuzeyi(T, P){
  if (!T.q.length) return 2;
  if (!P.some(t => T.h.concat(T.a).some(w => ayni(w, t)))) return 0;
  return P.some(t => T.q.some(w => ayni(w, t))) ? 2 : T.k ? 0 : 1;
}
// ürün yalnız başlığın şartında geçiyor: "YOĞURT (… MEYVELİ OLANLARA LÜTFEN DİKKAT EDİLSİN)"
function kosulBag(l, P){
  const kw = basligi(l)[1]; if (!kw.length || l.k !== 'ok') return false;
  const kalan = P.filter(t => !bag(l, [t])).map(meyveli);
  return kalan.length > 0 && kalan.every(t => kw.some(w => ayni(w, t)));
}
// aramanın ürün sözcükleri (marka adı ve ürünü ayırmayan sözler çıkarılmış). marka: aramada marka adı da yazılmış mı?
function urunSozleri(b, toks, lines){
  const mw = markaSoz(b), P = [];
  let marka = false;
  toks.forEach(t => {
    if (mw.includes(t) || (t.length > 4 && mw.some(w => w.length > 3 && ayni(w, t)))) marka = true;
    else if (!BOS.test(t)) P.push(t);
  });
  // marka adının başı ("süta", "bal" → Balparmak): markanın hiçbir satırında ürün olarak geçmiyorsa marka adı sayılır
  const kalan = P.filter(t => !(mw.some(w => w.startsWith(t)) && !lines.some(l => bag(l, [t]))));
  return {P: kalan, marka: marka || kalan.length < P.length};
}

// "çilekli yoğurt" da "meyveli yoğurt"tur: dernek meyvelileri hariç tutuyor ya da şarta bağlıyorsa meyvenin adıyla aranan da öyledir
const MEYVELI = /^(?:cilek|muz|visne|kayisi|seftali|bogurtlen|ahududu|frambuaz|portakal|limon|elma|kivi|mango|ananas|karadut|incir)l[iu]$/;
const meyveli = t => MEYVELI.test(t) ? 'meyveli' : t;

// ---- hariç tutulan ürünler
// "Sütaş (krem peynir hariç)": aranan "krem peynir" ise bu satır onay değil, rettir. Hariç tutulan ürün adlarını
// derleyici ayırır (l.n). Satırın ONAYLADIĞI sözcükler: metni (hariç parçaları çıkarılmış), markası ve kategorisi.
const onayli = l => l.nw || (l.nw = metni(l).concat(markaSoz(l.b), ((CAT[l.c] || {}).nn || '').split(' ')).filter(Boolean));
// "helvası" aranınca "helva" yazan satır da onaylar (ek farkı)
const ekFarki = (w, t) => Math.abs(w.length - t.length) <= 4 && (w.startsWith(t) || (w.length >= 4 && t.startsWith(w)));
const kapsar = (l, t) => onayli(l).some(w => w.startsWith(t) || ekFarki(w, t));
// aranan sözcük yalnızca hariç parçasında geçiyorsa satır o ürünü hariç tutuyor demektir; eşleşen adları döndürür
function haricler(l, qt){
  if (!l.n || !qt || !qt.length) return [];
  metni(l);
  if (l.nx.some(p => /\bmeyveli\b/.test(p))) qt = qt.map(meyveli);
  // "yazanoğlu yaz helvası": hariç adında aynen geçen "yaz", marka adının başına ("Yazanoğlu") benziyor diye onaylı sayılmaz
  const ara = qt.filter(t => !kapsar(l, t) || (l.nx.some(p => p.split(' ').includes(t)) && !onayli(l).some(w => ekFarki(w, t))));
  if (!ara.length) return [];
  const uy = (p, t, tam) => p.split(' ').some(w => tam ? w === t : w.startsWith(t) || (w.length > 3 && t.startsWith(w) && t.length - w.length <= 4));   // "külahlı" ↔ "külah"
  const tek = l.n.filter((p, i) => ara.every(t => uy(l.nx[i], t)));   // aranan sözcüklerin hepsi aynı adda: "krem peynir"
  if (tek.length || ara.length < 2) return tek;
  // iki ayrı hariç ürün birlikte arandıysa ("eker höşmerim profiterol") sözcükler tam olarak tutmalı
  return ara.every(t => l.nx.some(p => uy(p, t, true))) ? l.n.filter((p, i) => ara.some(t => uy(l.nx[i], t, true))) : [];
}
const haricMi = (l, qt) => haricler(l, qt).length > 0;
// Aranan ürün hariç mi? '' değil · 'haric' evet · 'cf' bir liste onaylıyor, öteki açıkça hariç tutuyor
// ("Fersan Modena Balsamik Sirkesi" ↔ "balsamik olmaması koşuluyla"). Aranan sözcüklerin hepsini karşılayan onaylı bir
// satır varsa başka satırdaki yarım eşleşme sayılmaz: "sütaş peynir" araması "bisküvili taze peynir"e takılmaz.
function haricKarari(ls, qt){
  const hs = ls.filter(l => haricMi(l, qt));
  if (!hs.length) return '';
  const onay = ls.filter(l => l.k === 'ok' && !haricMi(l, qt) && qt.every(t => kapsar(l, t)));
  if (!onay.length) return 'haric';
  // hariç adın türü aramada yazmasa da olur: "sütaş meyveli" ↔ "(meyveli yoğurtlar hariç)"
  const tutar = (l, p) => { const w = norm(p).split(' '), T = (CAT[l.c] || {}).tur || bosTur, oz = w.filter(x => !T.h.some(h => ayni(h, x))); return (oz.length ? oz : w).every(x => qt.some(t => ekFarki(x, t))); };
  const tam = hs.filter(l => haricler(l, qt).some(p => tutar(l, p)));
  return !tam.length ? '' : onay.some(o => !tam.some(l => l.s === o.s)) ? 'cf' : 'haric';
}
const vele = a => a.length > 1 ? a.slice(0, -1).join(', ') + ' ve ' + a[a.length - 1] : a.join('');   // "İstanbul, Ankara ve Çölyak Hastaları"
// ik: aramada iki listede de bulunan satırların kümesi (urunKarari); verilmezse derleyicinin satır kararı geçerlidir
function lineMark(l, toks, ik){
  if (haricMi(l, toks)) return ['m-no', ICON.no, 'Bu satır aradığınız ürünü hariç tutuyor'];
  if (l.s === 'chd'){   // üçüncü dernek: bilgi; yalnızca uyarısı (gluten içerir) kırmızı
    if (l.x && l.k === 'ok') return ['m-no', ICON.warn, 'İstanbul ya da Ankara bu ürünü hariç tutuyor'];
    if (l.e) return ['m-rd', ICON.eye, 'Etiketi okunarak alınacak: etiketteki gluten uyarısı geçerlidir'];
    if (l.k === 'warn') return ['m-no', ICON.warn, 'Çölyak Hastaları Derneği: gluten uyarısı — almayın'];
    if (l.k === 'read') return ['m-rd', ICON.eye, 'Çölyak Hastaları Derneği: etiketi okunarak alınacak'];
    return ['m-chd', ICON.info, 'Çölyak Hastaları Derneği listesinde · bilgi, rengi değiştirmez'];
  }
  if (l.x && l.k === 'ok' && !(ik && ik.has(l.i))) return ['m-no', ICON.warn, 'Çölyak Hastaları Derneği bu ürün için “gluten içerir” diyor'];
  if (l.k === 'warn') return ['m-no', ICON.warn, 'Gluten uyarısı — almayın'];
  if (l.k === 'read') return ['m-rd', ICON.eye, 'Onay değil: etiketi okunarak alınacak'];
  if (l.k === 'info') return ['m-rd', ICON.eye, 'Bilgi'];
  if (ik ? ik.has(l.i) : l.st === 'both') return ['m-ok', ICON.ok2, ik ? 'Aradığınız ürün diğer listede de var' : 'Diğer listede de var'];
  if (ik && l.st === 'both') return ['m-part', ICON.half, 'Bu satırın karşılığı diğer listede başka bir türde; aradığınız ürün orada yazmıyor'];
  if (l.st === 'part' && l.g && (PB.has(l.i) || (LBY[l.b] || []).some(o => o.c === l.c && o.s !== l.s && o.k === 'ok'))) return ['m-part', ICON.half, 'Bu liste markanın tümünü sayıyor; diğer liste yalnızca belirli ürünleri'];
  if (l.st === 'part') return ['m-part', ICON.half, 'Marka diğer listede var, bu ürün yok'];
  return ['m-one', ICON.ok, 'Yalnızca bu listede'];
}
const KO = {ok:0, info:1, read:2, warn:3}, SO = {both:0, part:1, one:2, mixed:2};
function lineOrder(a, b){
  const ac = a.s === 'chd', bc = b.s === 'chd';
  if (ac !== bc) return ac ? 1 : -1;   // bilgi amaçlı liste en sonda
  if (ac) return (a.k === 'warn' ? 0 : 1) - (b.k === 'warn' ? 0 : 1) || a.i - b.i;   // onun içinde önce uyarılar
  return (KO[a.k] ?? 1) - (KO[b.k] ?? 1) || (SO[a.st] ?? 2) - (SO[b.st] ?? 2) || (a.s === b.s ? a.i - b.i : (a.s === 'ist' ? -1 : 1));
}
function lineRow(l, toks, skip, ik){
  const [cls, ic, tip] = lineMark(l, toks, ik);
  let h = D.heads[l.h];
  // başlık, kartta ayrıca gösterilen notu içeriyorsa (ör. Ankara'nın yoğurt notu) başlığı paranteze kadar kısalt
  if (h && skip && skip.length){
    const hn = norm(h);
    if (skip.some(x => hn.includes(x))){ const cut = h.split('(')[0].replace(/[\s:;,.-]+$/, ''); if (cut) h = cut; }
  }
  const tap = canTap(l);
  return '<li class="li"' + (tap ? ' data-ln="' + l.i + '"' : '') + '><span class="src' + (l.s === 'chd' ? ' s-chd' : '') + '" title="' + SRCN[l.s] + ' listesi">' + SRC[l.s] + '</span>' +
    '<div><div class="tx">' + decorate(l.t) + '</div>' + (h ? '<div class="hd">' + SRCN[l.s] + ' · ' + decorate(h) + '</div>' : '') +
    (l.x && l.k === 'ok' && !(ik && KAYNAK(l.s) && ik.has(l.i)) ? l.x.slice(0, 2).map(x => LN[x] ? '<div class="cx">' + ICON.warn + '<span><b>' + SRCN[LN[x].s] + ':</b> ' + esc(LN[x].t) + '</span></div>' : '').join('') : '') +
    (l.e ? '<div class="cx">' + ICON.warn + '<span><b>Etiketteki uyarı geçerlidir:</b> pakette “gluten içerebilir” yazıyorsa almayın.</span></div>' : '') +
    (tap ? rxAll(lineKeys(l)) + tpk(l.t) : '') + '</div>' +
    '<span class="mk ' + cls + '" role="img" title="' + tip + '" aria-label="' + tip + '">' + ic + '</span></li>';
}
const GST = {
  both: ['c-ok', ICON.ok2, 'İki listede de'],
  sart: ['c-part', ICON.eye, 'İki listede, şartlı'],
  gz: ['c-part', ICON.eye, 'Yalnız “glutensiz” çeşidi'],
  yz: ['c-part', ICON.eye, 'Yalnız adı yazan ürün'],
  mixed: ['c-part', ICON.half, 'Karışık: bazıları tek listede'],
  part: ['c-part', ICON.half, 'Marka iki listede, ürünler farklı'],
  ist: ['c-one', ICON.ok, 'Sadece İstanbul'],
  ank: ['c-one', ICON.ok, 'Sadece Ankara'],
  chd: ['c-chd', ICON.info, 'Yalnız Çölyak Hastaları'],
  cf: ['c-no', ICON.warn, 'Dernekler çelişiyor'],
  dk: ['c-no', ICON.warn, 'Bazı ürünleri glutenli'],
  haric: ['c-no', ICON.no, 'Hariç tutuluyor'],
  yok: ['c-no', ICON.no, 'Bu ürün yok'],
  read: ['c-rd', ICON.eye, 'Etiketi okunarak'],
  warn: ['c-no', ICON.warn, 'Uyarı']
};
function chip(s){ const g = GST[s] || GST.ist; return '<span class="chip ' + g[0] + '">' + g[1] + g[2] + '</span>'; }
// Karar yalnızca VERİLEN satırlardan çıkar (aramada: aranan ürünü yazan satırlar; kategoride: markanın o kategorideki
// satırları). Markanın başka bir ürünü iki listede diye aranan ürün yeşil olmaz.
//   haric aranan ürünü bir dernek açıkça hariç tutuyor (yalnız aramada; toks verilince)
//   both  onaylı satırların HEPSİ iki listede ve şartsız (yeşil olan tek durum) · sart hepsi iki listede ama şartlı
//   gz    hepsi iki listede ama en az bir liste yalnız "glutensiz" çeşidini onaylıyor ("Barilla" ↔ "Barilla Glutensiz")
//   yz    buğdaylı türde yalnız adı yazan ürün onaylı ("Eti" ya da "eti bisküvi" arandı, onaylı olan "Eti Pronot")
//   mixed bir kısmı iki listede, bir kısmı tek listede · part / ist / ank  hiçbiri iki listede değil
//   dk    onaylı satırların yanında gluten uyarısı da var (hangi listeden olursa olsun): yeşil gösterilmez
//   cf    bir dernek onaylıyor, bir başkası aynı ürün için "gluten içerir" diyor ya da hariç tutuyor
//   warn  yalnız uyarı · read yalnız "etiketi oku" · chd yalnız ÇHD
// ara: aramanın bağlamı {ik: iki listede sayılan satırlar, gl: "glutensiz" yazılmış, genel: ürün adı değil yalnız marka ya da tür, P,
//   cel: satırın çelişkisi aranan ürünle mi ilgili}
// "eti" · "eti bisküvi" · "eti kakaolu kek" → onaylı olan yalnız "Eti Pronot"; "bağdat un" → yalnız "Bağdat Mısır Unu"
function yalnizAdi(l, ara){
  if (l.y && (ara.genel || (l.a && !ara.P.some(t => ayni(l.a, t))))) return true;
  if (!ara.P.length) return false;
  if ((bag(l, ara.P) || {}).baska) return true;   // "yayla peynir": onaylı olan peynir değil, peynir mayası
  if (!ara.P.every(t => D.unlu.some(u => ayni(u, t)))) return false;
  const T = (CAT[l.c] || {}).tur || bosTur;   // yalnız marka yazan satırda tür başlıktandır: MISIR UNU, KARABUĞDAY UNU
  return l.g === 2 ? T.h.length > 0 && (T.q.length > 0 || !ara.P.some(t => T.h.some(w => ayni(w, t)))) : kendi(l).some(w => !ara.P.some(t => ayni(w, t)));
}
function durum(ls, toks, ara){
  const core = ls.filter(l => KAYNAK(l.s)), set = core.length ? core : ls;
  const hr = toks ? haricKarari(ls, toks) : '';
  if (hr) return hr;
  if (set.length && set.every(l => l.k === 'warn')) return 'warn';
  if (set.some(l => l.x && l.k === 'ok' && (!ara || !ara.cel || ara.cel(l)))) return 'cf';
  if (ls.some(l => l.k === 'warn')) return 'dk';
  if (set.length && set.every(l => l.k !== 'ok')) return 'read';
  if (!core.length) return 'chd';
  const iki = ara && ara.ik ? l => ara.ik.has(l.i) : l => l.st === 'both';
  const ok = core.filter(l => l.k === 'ok'), nb = ok.filter(iki).length;
  if (nb === ok.length){
    if (ok.some(l => l.w)) return 'sart';
    if (ok.some(l => l.z) && !(ara && ara.gl)) return 'gz';
    const asil = ara && ara.P.length ? ok.filter(l => bag(l, ara.P)) : ok;   // yanına eklenen eş satırlar değil, ürünü yazanlar
    return ara && asil.length && asil.every(l => yalnizAdi(l, ara)) ? 'yz' : 'both';
  }
  if (nb) return 'mixed';
  const ist = ok.some(l => l.s === 'ist'), ank = ok.some(l => l.s === 'ank');
  return (ist && ank) || ok.some(l => l.st === 'part') ? 'part' : ist ? 'ist' : 'ank';
}
// birleşik türün sayfasında ("Sıcak çikolata") satırın karşı listedeki eşi de o türden olmalı: Ankara "Mabel Sütlü Çikolata"yı
// sıcak çikolatalar arasında yazıyor, İstanbul'daki eşi sıradan çikolata
function groupStatus(b, c){
  const ls = (LBY[b] || []).filter(l => l.c === c), q = ((CAT[c] || {}).tur || bosTur).q;
  if (!q.length) return durum(ls);
  const ik = new Set(okL0(ls).filter(l => l.st === 'both' && (e => !e.length || e.some(x => x.c === c || q.some(w => kendi(x).some(k => ayni(k, w))) || (!CAT[x.c].tur.h.length && kendi(x).join(' ') === kendi(l).join(' '))))(esleri(l))).map(l => l.i));
  return durum(ls, null, {ik, genel:false, P:[]});
}

// ---- arama
// satırın aranan kelimeleri: metni, markası, kategorisi ve başlığı (ilk aramada bir kez hesaplanır; 13 bin satırın
// hepsini açılışta sadeleştirmek yavaş telefonda belirgin gecikme yapıyordu)
function wordsOf(l){
  if (!l.ws){ l.nn = norm(l.t); l.ws = l.nn.split(' ').concat(l.b ? (BNORM[l.b] || '').split(' ').concat([l.b]) : [], (CAT[l.c] || {}).nn ? CAT[l.c].nn.split(' ') : [], l.hn ? l.hn.split(' ') : []); }
  return l.ws;
}
const tokMatch = (t, words) => { const ek = !/\d/.test(t); return words.some(w => w.startsWith(t) || (ek && ayni(w, t))); };   // "ton balığı" araması "Balık" yazan satırı da bulur
// aranan sözcükler kategorinin türü mü? 0 tam o tür ("süt", "mısır unu", "kavurma") · 1 türü de içeriyor ("soya sosu" → soslar) ·
// 2 niteleyeni yazılmamış birleşik tür ("nişasta" → mısır nişastası) · 3 yalnız niteleyeni ("badem" → badem unu)
function turUyum(c, qt){
  const P = qt.filter(t => !BOS.test(t)), T = c.tur, var1 = (ws, t) => ws.some(w => ayni(w, t));
  if (!P.length) return 1;
  if (!T.h.length) return T.y.length && P.every(t => var1(T.y, t)) ? 0 : P.some(t => var1(T.y, t)) ? 1 : 3;
  if (!P.some(t => var1(T.h.concat(T.a.filter(w => !T.n.includes(w))), t))) return P.some(t => t.length > 1 && T.h.some(w => w.startsWith(t))) ? 1 : 3;
  if (T.q.length && !P.some(t => var1(T.q, t))) return 2;
  return P.every(t => var1(T.q.concat(T.h, T.a), t)) ? 0 : 1;
}
function sozlukKur(dom){
  if (SOZLUK.has(dom)) return;
  const k = new Set();
  LN.forEach(l => { if (l.d === dom) l.nn.split(' ').forEach(w => k.add(w)); });
  D.cats.forEach(c => { if (c.d === dom) c.nn.split(' ').forEach(w => k.add(w)); });
  D.tur.forEach(w => k.add(w));
  SOZLUK.set(dom, k);
}
// markanın yazılabilecek adları: "Atatürk Orman Çiftliği (AOÇ)" → parantezsiz ya da yalnız parantez içi
const markaAdlari = b => String(BN[b] || b).split(/[()]/).map(x => norm(x).split(' ').filter(Boolean)).filter(x => x.length);
// gevsek: hiçbir satır aramanın bütününü yazmıyor, ama marka listede ("eker süzme yoğurt"): kart markanın satırlarını gösterir
function search(q, gevsek){
  const tam = norm(q); if (!tam) return null;
  const ham = tam.split(' '), oz = ham.filter(t => !DOLGU.test(t)), qt = oz.length ? oz : ham;   // "pınar ürünleri" = "pınar"
  const qn = qt.join(' '), qc = qt.join('');
  const res = new Map(), sonda = new Set(); // brand -> lines · iki listede onaylı satırı olmayan markalar sonda
  const loose = [];      // markasız eşleşen notlar
  for (const l of LN){
    if (l.d !== st.dom) continue;
    const words = wordsOf(l);
    const ok = qt.every(t => tokMatch(t, words)) || (qc.length >= 4 && l.b && (l.b.startsWith(qc) || (BNORM[l.b] || '').replace(/ /g, '').startsWith(qc)));
    if (!ok) continue;
    if (!l.b || l.k === 'note') { loose.push(l); continue; }
    if (!res.has(l.b)) res.set(l.b, []);
    res.get(l.b).push(l);
  }
  if (gevsek) for (const b in LBY){
    const ls = markaAdlari(b).some(ad => ad.every(w => qt.includes(w))) ? LBY[b].filter(l => l.d === st.dom && l.k !== 'note') : [];
    if (ls.some(l => KAYNAK(l.s))) res.set(b, ls);
  }
  if (st.dom !== 'ilac'){
    sozlukKur(st.dom);
    // aramada marka adı yoksa aranan ürünü yazmayan markalar gösterilmez ("soya sosu": her sos markası değil)
    res.forEach((ls, b) => {
      const u = urunSozleri(b, qt, ls), var1 = l => !u.P.length || !!bag(l, u.P) || kosulBag(l, u.P);
      if (!u.marka && !ls.some(var1)) res.delete(b);
      else if (!ls.some(l => KAYNAK(l.s) && l.k === 'ok' && var1(l))) sonda.add(b);
    });
    // "etiketi okunacak firma" bütün ürünleri içindir: "knorr çorba", "clear şampuan" aramasında da görünsün
    for (const l of LN){
      if (l.k !== 'read' || l.d !== st.dom || !KAT_DIS.has(l.c) || !l.b || !markaSoz(l.b).some(w => w.length > 3 && qt.includes(w))) continue;
      if (!res.has(l.b)){ if ([...res.keys()].some(b => markaSoz(b).some(w => qt.includes(w)))) continue; res.set(l.b, []); }
      if (!res.get(l.b).includes(l)) res.get(l.b).push(l);
    }
  }
  // marka adı eşleşme gücüne göre sırala
  const ct = qt.some(t => !BOS.test(t)) ? qt.filter(t => !BOS.test(t)) : qt;   // "glutensiz ekmek": ekmek, "sek ürünleri": sek
  const sn = ct.join(' '), sc = ct.join('');
  const score = b => {
    const n = BNORM[b] || b, nc = n.replace(/ /g, '');
    if (n === tam || n === qn || nc === qc || b === qc || n === sn || nc === sc || b === sc) return 0;
    // "kent": önce "Kent Ekmek" ve "Mondelez / Kent", sonra "Kenton"; ama "balık" bir türdür, "Et ve Balık Kurumu" değil
    if (n.split(' ').includes(qn) && !(turMu(qn) && !n.startsWith(qn))) return n.startsWith(qn) ? 0.5 : 0.6;
    if (n.startsWith(qn) || nc.startsWith(qc)) return 1;
    if (n.split(' ').some(w => qt.includes(w)) || qt.includes(b)) return 2;
    if (n.split(' ').some(w => qt.some(t => w.startsWith(t)))) return 2.5;   // "efe bira": önce Efe, sonra Efes
    return 3;
  };
  const core = b => sonda.has(b) || !res.get(b).some(l => KAYNAK(l.s)) ? 1 : 0;   // eşit eşleşmede iki derneğin onayladığı marka önce
  const brands = [...res.keys()].sort((a, b) => score(a) - score(b) || core(a) - core(b) || res.get(b).length - res.get(a).length || (BN[a] || a).localeCompare(BN[b] || b, 'tr'));
  // "ceviz" hindistan cevizi, "su" meyve suyu değildir: niteleyeni aranmayan birleşik tür (TUR'da "!") gösterilmez
  const cats = D.cats.filter(c => c.d === st.dom && ct.every(t => tokMatch(t, c.nn.split(' '))) && (CATL[c.id] || []).length &&
    !(c.tur.k && !qt.some(t => tokMatch(t, c.tur.q)))).sort((a, b) => turUyum(a, qt) - turUyum(b, qt));
  if (!cats.length && !res.size) { const k = ct.length === 1 && cesitTuru(ct[0]); if (k) cats.push(...D.cats.filter(c => c.d === st.dom && c.tur.h.length && c.tur.q.concat(c.tur.h).join(' ') === CESIT_TUR[k].join(' '))); }   // "spagetti" → Makarna
  return {qn, qt, brands, res, loose, cats, score};
}
function suggestions(qn){
  const qc = qn.replace(/ /g, ''); if (qc.length < 3) return [];
  const seen = new Set(), outS = [];
  for (const b in BNORM){
    if (!(LBY[b] || []).some(l => l.d === st.dom)) continue;
    const n = BNORM[b].replace(/ /g, '');
    const lim = qc.length >= 7 ? 2 : 1;
    const d = Math.min(lev(qc, n), lev(qc, n.slice(0, qc.length)) + (n.length > qc.length ? 0 : 9));
    if (d <= lim && !seen.has(BN[b])) { seen.add(BN[b]); outS.push([d, BN[b]]); }
  }
  for (const c of D.cats){
    if (c.d !== st.dom || !(CATL[c.id] || []).length || seen.has(c.n)) continue;
    const lim = qc.length >= 7 ? 2 : 1;
    // kategori adındaki sözcüklerden biri yazılana yakınsa (kısa sözcükler gürültü yapmasın: "pnar" → "nar" önerilmez)
    const d = Math.min(...c.nn.split(' ').filter(w => w.length >= qc.length - lim + 1).map(w => Math.min(lev(qc, w), lev(qc, w.slice(0, qc.length)) + (w.length > qc.length ? 0 : 9))), 99);
    if (d <= lim){ seen.add(c.n); outS.push([d, c.n]); }
  }
  return outS.sort((a, b) => a[0] - b[0] || a[1].length - b[1].length).slice(0, 6).map(x => x[1]);  // eşit yakınlıkta kısa ad önce ("Makarna", sonra "Makarna sosu")
}
// kartın kararı: yeşil yalnızca gösterilen bütün onaylı ürünler iki listede ve şartsızsa.
// oku: bir dernek aynı marka için ayrıca "etiketini okuyun" diyor
function verdictFor(sts, oku){
  if (sts.includes('haric')) return 'haric';
  if (sts.includes('cf')) return 'cf';
  const iki = s => s === 'both' || s === 'sart' || s === 'gz' || s === 'yz';
  const k = sts.filter(s => iki(s) || ['mixed', 'part', 'ist', 'ank'].includes(s));
  if (sts.includes('dk') || (sts.includes('warn') && sts.some(s => s !== 'warn'))) return 'dk';
  if (k.length && k.every(iki)) return oku || k.some(s => s !== 'both') ? 'sart' : 'ok';
  if (k.some(s => iki(s) || s === 'mixed')) return 'karisik';
  if (k.includes('part')) return 'part';
  if (k.length) return 'one';
  if (sts.includes('read')) return 'rd';
  if (sts.includes('chd')) return 'bilgi';
  return 'no';
}
// ilaçta aynı adla başlayan başka ürün ya da başka biçim aynı ilaç sayılmaz: "Abilify Solüsyon" onayı tableti,
// "Tylol Hot" onayı "Tylol Cold"u kapsamaz (yardımcı maddeler biçime göre değişir)
const BICIM = [/^(tablet|tb|tbl|draje|film)/, /^(kapsul|kap|softjel)$|^kapsul/, /^(surup|suspansiyon|solusyon|likit|cozelti|damla|oral)/, /^(krem|pomad|merhem|jel|losyon|emulgel)/,
  /^(ampul|flakon|enjek|infuzyon|serum|kartus)/, /^(sprey|spray|inhaler|nebul|turbuhaler|aerosol)/, /^(sase|granul|toz|efervesan)/, /^(fitil|supozit|ovul|vajinal)/, /^(patch|flaster|bant)/, /^(sampuan|gargara|gargarasi|dis)$/];
const bicimler = w => w.some(x => /^(goz|kulak|burun)/.test(x)) ? [90] : BICIM.map((r, i) => w.some(x => r.test(x)) ? i : -1).filter(i => i >= 0);   // göz damlası, ağızdan alınan damla değildir
const OLCU = /^\d|^(mg|mcg|gr|g|ml|iu|kapli|film|adet|kutu|doz|forte|fort|plus|tedaviye|baslangic|mikrogram|miligram)$/;
function ayniIlac(core, chd){
  const bA = bicimler(norm(core.t).split(' ')), bZ = bicimler(norm(chd.t).split(' '));
  return !(bA.length && bZ.length && !bA.some(i => bZ.includes(i))) && ayniAd(core, chd);
}
function ayniAd(core, chd){
  const a = norm(core.t).split(' '), z = norm(chd.t).split(' '), ad = (BNORM[core.b] || core.b || '').split(' ');
  return !a.some(w => w.length > 1 && !OLCU.test(w) && !ad.includes(w) && !BICIM.some(r => r.test(w)) && !z.some(x => x.startsWith(w) || w.startsWith(x)));
}
const grupla = ls => { const m = new Map(); ls.forEach(l => { if (!m.has(l.c)) m.set(l.c, []); m.get(l.c).push(l); }); return m; };
// ilaçta yalnızca ÇHD satırı eşleştiyse (ör. ilacın barkodu): iki listenin aynı ilacı ya da firmanın tümünü onaylayan satırı
// varsa onları da göster, karar onlardan çıksın
function ilacGrupla(b, lines){
  const byC = grupla(lines);
  byC.forEach((ls, c) => {
    if (ls.some(l => KAYNAK(l.s)) || ls.every(l => l.k === 'warn')) return;
    const core = (LBY[b] || []).filter(l => l.c === c && KAYNAK(l.s) && (l.k === 'ok' || l.k === 'read') && ls.some(z => ayniIlac(l, z)));
    if (core.length) byC.set(c, core.concat(ls));
  });
  return byC;
}
// Aranan biçim ("zinnat şurup" ya da şurubun barkodu): karşı listede yalnız başka biçimi yazan satır ("Zinnat Tablet") iki
// listede saydırmaz. null: biçim aranmamış, satırın kendi kararı geçerli
function ilacBicimi(b, lines, goster, toks){
  let F = bicimler(toks);
  if (!F.length && !lines.some(l => KAYNAK(l.s))){ const f = lines.map(l => bicimler(norm(l.t).split(' '))); if (f.length && f.every(x => x.length && x.some(i => f[0].includes(i)))) F = f[0]; }
  if (!F.length) return null;
  const uygun = l => (f => !f.length || f.some(i => F.includes(i)))(bicimler(norm(l.t).split(' ')));
  const ik = new Set(okL0(goster).filter(l => l.st === 'both' && uygun(l) && (esleri(l).some(uygun) || okL0(goster).some(e => e.s !== l.s && uygun(e)))).map(l => l.i));
  return {ik, gl:false, genel:false, P:[]};
}
const okL0 = lines => lines.filter(l => l.k === 'ok' && KAYNAK(l.s));
const okuVar = lines => lines.some(l => l.k === 'read' && KAYNAK(l.s));
const esleri = l => (l.p || []).map(i => LN[i]).filter(e => e && e.s !== l.s && KAYNAK(e.s));
// Aranan ürün için hangi satırlar iki listede sayılır? Derleyici satırın BÜTÜNÜNÜ eşler; aramada soru tek ürün içindir.
function ikiListede(core, P, genel){
  const ik = new Set();
  core.forEach(l => {
    if (l.st !== 'both') return;
    // ürünü satırın metni değil kategorisi söylüyorsa karşı listede de aynı tür olmalı: Ankara "Mabel Sütlü Çikolata"yı
    // SICAK ÇİKOLATA başlığına yazmış, İstanbul'daki eşi sıcak çikolata değil
    // (başlıktan gelen tür için de öyle: "Duru" Ankara'da KARABUĞDAY UNU, İstanbul'da yalnız KARABUĞDAY başlığında)
    const dis = bag(l, P).dis, es = esleri(l), T = (CAT[l.c] || {}).tur || bosTur, tw = T.q.concat(T.h, T.a);
    if (!dis.length || !es.length || es.some(e => dis.every(t => bag(e, [t]) || (e.c === l.c && tw.some(w => ayni(w, t)))))) ik.add(l.i);
  });
  if (!genel){   // ürün adıyla arandıysa ("tamek domates salçası") öteki satırın başka ürünleri kararı bozmaz
    core.forEach(l => { if (!ik.has(l.i) && core.some(o => ik.has(o.i) && o.s !== l.s && (o.p || []).includes(l.i))) ik.add(l.i); });
    // bir liste markanın bu türdeki tümünü, öteki aranan ürünü adıyla sayıyor ("Alpro" ↔ "Alpro … Badem İçeceği")
    core.forEach(l => core.forEach(o => { if (l.g && l.s !== o.s && l.c === o.c && ((l.p || []).includes(o.i) || (o.p || []).includes(l.i))){ ik.add(l.i); ik.add(o.i); } }));
  }
  return ik;
}
// Yazılan çeşidin adı satırlarda yoksa ("eker süzme yoğurt") türü ile çeşidi ayır. Yalnız burada sayılan, unla ya da katkıyla
// ilgisi olmayan çeşitler ayrılır; başka her sözcük ("bisküvili", "panelenmiş", "çıtır") kırmızı kalır. Sonuç hiçbir zaman yeşil olmaz.
const YAG = 'tam yarim yagli yagsiz az light laktozsuz klasik sade dogal organik inek keci koyun manda koy', MEYVE = 'visne seftali kayisi portakal elma nar uzum ananas greyfurt karadut cilek mandalina';
const CESITLER = {
  peynir: YAG + ' beyaz kasar tulum hellim cheddar mozzarella cecil orgu dil ezine tost taze eski olgun suzme dilimli rendelenmis rende blok kahvaltilik tuzlu tuzsuz',
  yogurt: YAG + ' suzme kaymakli kaymaksiz homojenize tava ev', sut: YAG + ' uht gunluk pastorize', ayran: YAG + ' yayik tuzlu tuzsuz', kefir: YAG, lor: YAG + ' taze tuzlu tuzsuz',
  tereyagi: YAG + ' tuzlu tuzsuz yayik kahvaltilik', kaymak: YAG + ' taze', labne: YAG + ' taze', margarin: YAG + ' paket kase', bal: YAG + ' cicek cam kestane yayla petek suzme',
  recel: MEYVE + ' incir gul ahududu bogurtlen ayva geleneksel organik', suyu: MEYVE + ' nektari', helva: 'sade kakaolu fistikli antep vanilyali tahin organik', makarna: 'spagetti spaghetti penne burgu fusilli fiyonk ince kalin spiral dirsek',
  tursu: 'salatalik kornison biber lahana', salca: 'domates biber aci tatli', zeytin: 'siyah yesil', ketcap: 'aci tatli', seker: 'kup toz kesme beyaz', cay: 'siyah dokme poset demlik bardak suzen rize', kahve: 'cekirdek'
};
// türünü yazmadan aranan çeşit: "sek kaşar", "barilla penne", "eker sütlaç"
const CESIT_TUR = {kasar:['peynir'], tulum:['peynir'], hellim:['peynir'], cheddar:['peynir'], mozzarella:['peynir'], cecil:['peynir'], spagetti:['makarna'], spaghetti:['makarna'], penne:['makarna'], fusilli:['makarna'],
  sutlac:['sutlu', 'tatli'], kazandibi:['sutlu', 'tatli'], keskul:['sutlu', 'tatli'], muhallebi:['sutlu', 'tatli']};
const MIKTAR = /^(?:\d+(?:lt|litre|l|ml|cl|gr|g|gram|kg|li|lu|adet)?|lt|litre|l|ml|cl|gr|g|gram|kg|kilo|adet|li|lu|paket|kutu|sise|pet)$/;
const cesitTuru = w => Object.keys(CESIT_TUR).find(k => ayni(k, w));
const cesidi = (tur, w) => MIKTAR.test(w) || (CESITLER[tur] || '').split(' ').some(x => ayni(x, w));
// {tur: ['yogurt'], cesit: ['suzme']} ya da null
function cesitAyir(P){
  const Q = P.filter(t => !MIKTAR.test(t)), tek = Q.length === 1 && cesitTuru(Q[0]);
  if (tek) return {tur: CESIT_TUR[tek], cesit: Q};
  const tur = Object.keys(CESITLER).find(k => ayni(k, Q[Q.length - 1] || '') || (k === 'suyu' && /^nektar/.test(Q[Q.length - 1] || ''))), cesit = Q.slice(0, -1);
  if (!tur || !P.length || !cesit.every(w => cesidi(tur, w)) || (!cesit.length && Q.length === P.length)) return null;
  return {tur: tur === 'suyu' ? ['meyve', 'suyu'] : [Q[Q.length - 1]], cesit: cesit.length ? cesit : P.filter(t => MIKTAR.test(t))};
}
// Aranan ürünün satırları ve kararı (ilaç dışında). ozel: 'kosul' ürün yalnız başlığın şartında geçiyor · 'miras' adı yalnız
// ÇHD'de yazıyor ama iki liste markanın o türdeki tümünü onaylıyor · 'tam' başka ürünleri uyarılı markanın adıyla onaylı ürünü
function urunKarari(b, lines, toks, P, gl){
  const hepsi = (LBY[b] || []).filter(l => l.d === st.dom && l.k !== 'note' && !haricMi(l, toks));
  const ust = ls => { const d2 = ls.filter(l => bag(l, P).d === 2); return d2.length ? d2 : ls; };   // "sos" arandı: sade sos varsa çikolata sosu sayılmaz
  const S = hepsi.filter(l => l.k === 'ok' && bag(l, P));
  let core = ust(S.filter(l => KAYNAK(l.s))), chd = ust(S.filter(l => !KAYNAK(l.s))), W = hepsi.filter(l => l.k === 'warn' && bag(l, P)), ozel = '', cesit = [];
  const R = hepsi.filter(l => l.k === 'read' && (KAT_DIS.has(l.c) ? lines.includes(l) : bag(l, P)));
  if (core.length && core.every(l => bag(l, P).d === 1)) ozel = 'ana';   // "sek çikolata": listede yalnız Sek'in sıcak çikolatası var
  const genel = core.every(l => turAramasi(l, P));
  let ik = ikiListede(core, P, genel);
  // ÇHD'nin "gluten içerir" dediği başka bir ürünse ("Pastavilla Bahçe Sos") aranan ürünün ("Pastavilla Meksikan Sos") kararını bozmaz
  const cel = l => (l.x || []).some(i => LN[i] && bag(LN[i], P));
  if (core.length && W.length){   // "mabel bitter çikolata" iki listede de tam bu adla yazıyor: uyarılar markanın başka ürünleri için
    const ad = toks.filter(t => !BOS.test(t)).join(' '), gec = l => (' ' + norm(l.t) + ' ').includes(' ' + ad + ' ');
    if (['ist', 'ank'].every(k => core.some(l => l.s === k && ik.has(l.i) && gec(l))) && core.some(l => norm(l.t) === ad)){
      core = core.filter(gec); W = []; ozel = 'tam';
    }
  }
  if (!core.length){
    const kos = hepsi.filter(l => KAYNAK(l.s) && kosulBag(l, P));
    if (kos.length){ core = kos; ozel = 'kosul'; }
    else {
      // adı yalnız ÇHD'de yazan ürün: iki liste markanın o türdeki tümünü onaylıyorsa ("Sütaş Süt" ↔ "SUTAS SUT CILEK") onlardan çıkar
      const T = l => (CAT[l.c] || {}).tur || bosTur, turu = (l, w) => T(l).h.concat(T(l).a).some(h => ayni(h, w));
      // karışık kategoride türü başlık ya da kategori adı sayar: "Nutella" (EKMEK ÜSTÜ ÇİKOLATA, EZME VE KREMALAR) fındık kremasıdır
      const kapsami = m => T(m).h.length ? T(m).h.concat(T(m).a) : basligi(m)[0].concat(CAT[m.c].nn.split(' ')).filter(w => w.length > 2);
      const tumu = m => m.k === 'ok' && KAYNAK(m.s) && m.g && (m.g === 2 || (T(m).h.length && kendi(m).every(w => turu(m, w))));
      core = hepsi.filter(m => tumu(m) && chd.some(z => z.c === m.c && kendi(z).some(w => kapsami(m).some(k => ayni(k, w)))));
      if (core.length){
        const kw = core.flatMap(m => basligi(m)[1]).filter(w => w.length > 3 && !core.some(m => turu(m, w)));
        ozel = chd.some(z => kendi(z).concat(basligi(z)[0]).some(w => kw.some(k => ayni(k, w)))) ? 'kosul' : 'miras';
        if (ozel === 'miras') cesit = P.filter(t => !core.some(m => bag(m, [t])));   // adını yalnız üçüncü liste yazıyor: rengi iyileştirmez
      }
    }
    ik = new Set(core.filter(l => l.st === 'both').map(l => l.i));
    if (!core.length && !chd.length && !W.length && !R.length){
      const a = cesitAyir(P);
      if (a) core = hepsi.filter(l => l.k === 'ok' && l.g && !l.y && KAYNAK(l.s) && bag(l, a.tur) && (bag(l, a.tur).d === 2 || a.tur.length > 1));
      const asil = a ? core.filter(l => ((CAT[l.c] || {}).tur || bosTur).h.some(w => ayni(w, a.tur[a.tur.length - 1]))) : [];
      if (asil.length) core = asil;   // "muratbey kaşar": peynir satırları, lor değil
      if (core.length){ ozel = 'cesit'; ik = ikiListede(core, a.tur, true); cesit = a.cesit; }
    }
  }
  // yeşil satırın karşı listedeki eşi de görünsün: iki listenin metni yan yana okunur, eşteki şart gözden kaçmaz
  core.slice().forEach(l => {
    if (!ik.has(l.i)) return;
    const es = esleri(l).filter(e => e.c === l.c);
    if (!es.length || es.some(e => core.includes(e))) return;
    const e = es.find(x => bag(x, P)) || es.find(x => x.g) || es[0];
    core.push(e); ik.add(e.i);
  });
  if (!ozel && ik.size && core.some(l => l.x && ik.has(l.i) && !cel(l))) ozel = 'tam';
  let goster = core.concat(core.length || W.length || R.length || chd.length ? chd : [], W, R), v = '';
  if (!goster.length){ goster = lines.filter(l => l.k !== 'read'); v = 'yok'; if (!goster.length) goster = lines; }
  return {goster, v, ozel, ara: {ik, gl, genel, P, cel, cesit}};
}
// kartın kararı: önce bütün satırlardan "aranan ürün hariç mi", sonra ürünün satırları, sonra kategori kategori durum
function karar(b, lines, toks){
  toks = toks || [];
  const ilac = !!lines.length && lines[0].d === 'ilac', gl = toks.some(t => CESIT.test(t));
  let byC = ilac ? ilacGrupla(b, lines) : grupla(lines), goster = [...byC.values()].flat(), ara = ilac ? null : {gl, genel: true, P: []}, ozel = '', v0 = '';
  const hk = haricKarari(goster, toks);
  if (!ilac && !hk && toks.length){
    const {P, marka} = urunSozleri(b, toks, LBY[b] || lines);
    // "koska ürünleri": markanın bütün satırları; "barilla glutensiz": yalnız "glutensiz" yazan satırlar (iki listede varsa)
    if (!P.length && marka && toks.some(t => BOS.test(t)) && !(gl && okL0(lines).length)){
      goster = (LBY[b] || []).filter(l => l.d === lines[0].d && l.k !== 'note'); byC = grupla(goster);
    }
    if (P.length){ ({goster, v: v0, ozel, ara} = urunKarari(b, lines, toks, P, gl)); byC = grupla(goster); }
  }
  if (ilac && !hk) ara = ilacBicimi(b, lines, goster, toks);
  const st1 = new Map([...byC].map(([c, ls]) => { const s = durum(ls, hk ? toks : null, v0 ? null : ara); return [c, s === 'both' && (ozel === 'kosul' || ozel === 'cesit' || ozel === 'miras') ? 'sart' : s === 'both' && ozel === 'ana' ? 'yz' : s]; })), sts = [...st1.values()];
  const v = v0 || verdictFor(sts, okuVar(goster));
  return {byC, goster, st1, sts, hk, ara, ozel, v: hk === 'cf' && v === 'haric' ? 'cf' : v};
}
// kısa satırlar için tek etiket: kartın kararıyla aynı kuraldan
function markaDurumu(b, lines, toks){
  const {sts, v} = karar(b, lines, toks);
  return {ok:'both', karisik:'mixed', rd:'read', bilgi:'chd', no:'warn', sart: sts.length === 1 ? sts[0] === 'both' ? 'sart' : sts[0] : 'sart', one: sts.includes('ist') && sts.includes('ank') ? 'part' : sts.includes('ank') ? 'ank' : 'ist'}[v] || v;
}
const katAd = cs => { const a = cs.map(c => esc(CAT[c].n.split(' (')[0])); return a.length > 3 ? a.slice(0, 3).join(', ') + ' …' : a.join(', '); };
const benzersiz = a => [...new Set(a)];
// aranan sözcükler kullanıcının yazdığı harflerle: "çikolata" (sadeleştirilmiş "cikolata" değil)
const yazildigi = ts => { const ham = (st.q || '').toLocaleLowerCase('tr').split(/[\s,.;:()]+/); return ts.map(t => ham.find(w => norm(w) === t) || t).join(' '); };
// şart ekranda nasıl işaretli? (altı çizili koşul, kırmızı uyarı; işaretlenemeyen söz varsa satırın kendisi)
const sartYeri = ls => { const h = ls.map(l => decorate(l.t) + decorate(D.heads[l.h])).join(''); return /class="cond"/.test(h) ? 'altı çizili ifadeleri' : /class="neg"/.test(h) ? 'kırmızı ifadeleri' : 'satırı dikkatle'; };
function brandCard(b, lines, toks, full){
  const {byC, goster, st1, sts, hk, ara, ozel, v} = karar(b, lines, toks);   // goster: karttaki bütün satırlar
  const ilac = !!lines.length && lines[0].d === 'ilac', ik = ara && v !== 'yok' ? ara.ik : undefined, iki = l => ik ? ik.has(l.i) : l.st === 'both';
  const order = {haric:-3, cf:-2, dk:-1, both:0, sart:0, gz:0, yz:0, mixed:1, part:2, ist:3, ank:3, read:4, chd:5, warn:6};
  const isCond = l => l.k === 'ok' && l.w && KAYNAK(l.s);
  const condC = new Set(goster.filter(isCond).map(l => l.c));
  const cs = [...st1].sort((x, y) => order[x[1]] - order[y[1]] || condC.has(y[0]) - condC.has(x[0]) || CAT[x[0]].n.localeCompare(CAT[y[0]].n, 'tr'));
  const nb = sts.filter(s => ['both', 'sart', 'gz', 'yz'].includes(s)).length;
  const hasWarn = goster.some(l => l.k === 'warn');
  const hasOk = goster.some(l => l.k === 'ok' || l.k === 'read');
  const sartli = condC.size > 0;
  const kabuk = (v, ic, title, sub, sart) => brandCardShell(b, v, ic, title, sub + dokWarn(b), cs, byC, toks, full, sart, ik, ara ? ara.P : []);
  let title, sub;
  if (hasWarn && !hasOk) return kabuk('no', ICON.warn, 'Gluten uyarısı var', 'Listelerde bu marka için uyarı satırı bulunuyor; satırları okuyun.');
  if (v === 'yok'){
    const ad = ara.P.join(' '), yaz = toks.join(' ') === ad ? 'aradığınız ürün' : '“' + esc(yazildigi(ara.P)) + '”';
    return kabuk('no', ICON.no, 'Aradığınız ürün listelerde yok', 'İstanbul ve Ankara bu marka için ' + yaz + ' yazmıyor. ' +
      (st.dom === 'gida' ? 'Kuralınıza göre almıyorsunuz. ' : '') + 'Aşağıdakiler markanın <strong>başka</strong> ürünleri.');
  }
  if (v === 'haric' || (v === 'cf' && hk === 'cf')){
    // hariç tutulan adlardan aramaya en çok uyanı söyle: "krem peynir" arandıysa "kremsimit" değil "krem peynir"
    const puan = ad => { const w = norm(ad).split(' '); return toks.reduce((p, t) => p + Math.max(0, ...w.map(x => x.startsWith(t) ? (x.length - t.length <= 4 ? 3 : 1) : 0)), 0); };
    const hepsi = goster.flatMap(l => haricler(l, toks).map(ad => ({l, ad, p: puan(ad)}))), en = Math.max(0, ...hepsi.map(x => x.p));
    const hs = hepsi.filter(x => x.p === en), kim = ['ist', 'ank', 'chd'].filter(s => hs.some(x => x.l.s === s)).map(s => SRCN[s]);
    // aynı ad iki listede farklı yazılmışsa Türkçe harfli olanı göster ("aromalilar" değil "aromalılar")
    const adlar = new Map();
    hs.forEach(x => { const k = norm(x.ad), a = x.ad.toLocaleLowerCase('tr'), tr = t => (t.match(/[çğıöşü]/g) || []).length; if (!adlar.has(k) || tr(a) > tr(adlar.get(k))) adlar.set(k, a); });
    const ne = [...adlar.entries()].filter(([k], i, a) => !a.some(([m], j) => j !== i && k.length > m.length && (k.endsWith(' ' + m) || (k.startsWith(m) && !k.slice(m.length).includes(' '))))).map(x => x[1]).slice(0, 3).join(', ');
    const onay = v === 'cf' ? benzersiz(goster.filter(l => l.k === 'ok' && !haricMi(l, toks) && toks.every(t => kapsar(l, t))).map(l => SRCN[l.s])).filter(x => !kim.includes(x)) : [];
    return kabuk(v, v === 'cf' ? ICON.warn : ICON.no, v === 'cf' ? 'Dernekler çelişiyor' : 'Hariç tutulan ürün',
      vele(kim) + ' şunu onaylamıyor: <strong>' + esc(ne) + '</strong>. ' + (onay.length ? vele(onay) + ' listesinde ise onaylı.' : ilac ? 'Aradığınız buysa eczacınıza ya da doktorunuza sorun.' : 'Aradığınız buysa almayın.'));
  }
  const okL = okL0(goster), oku = benzersiz(goster.filter(l => l.k === 'read' && KAYNAK(l.s)).map(l => SRCN[l.s]));
  const chdVar = goster.some(l => l.s === 'chd' && l.k === 'ok') ? ' · <span class="chd-n">Çölyak Hastaları listesinde de var</span>' : '';
  const nIki = ['ist', 'ank'].map(s => okL.filter(l => iki(l) && l.s === s)), ikiL = nIki[0].length && nIki[0].length >= nIki[1].length ? nIki[0] : nIki[1], pBoth = ikiL.length;
  // karşı listedeki eşi ekranda olan satır ayrı ürün sayılmaz: "Tamek (Domates ve Biber Salçası)" ↔ "Tamek Domates Salçası"
  const tekL = okL.filter(l => !iki(l) && !okL.some(o => iki(o) && o.s !== l.s && (o.p || []).includes(l.i))), pOne = tekL.length;
  // şartlar: "glutensiz" çeşidi · buğdaylı türde yalnız adı yazan ürün · satırda ya da başlıkta yazan şart
  const gzC = ara && ara.gl ? [] : [...byC.keys()].filter(c => okL.some(l => l.c === c && l.z)), yzC = [...st1].filter(x => x[1] === 'yz').map(x => x[0]);
  const altC = [...condC].filter(c => okL.some(l => l.c === c && l.w && !l.q && !l.z)), notC = [...condC].filter(c => !altC.includes(c) && okL.some(l => l.c === c && l.q));
  const sart = [ozel === 'kosul' ? 'Listenin başlığında bu ürün için şart var: altı çizili ifadeyi okuyun.' : '',
    gzC.length ? katAd(gzC) + ': yalnız paketinde <strong>“glutensiz”</strong> yazan çeşidi.' : '',
    ozel === 'ana' && yzC.length ? 'Listede yalnız <strong>' + katAd(yzC) + '</strong> yazıyor.' :
    yzC.length ? katAd(yzC) + ': yalnız aşağıda <strong>adı yazan</strong> ürünler' + (yzC.some(c => okL.some(l => l.c === c && (l.y || D.unlu.includes(ara.P[0])))) ? '; markanın öteki ürünleri buğdaylı olabilir.' : '.') : '',
    altC.length && ozel !== 'kosul' ? 'Şart var (' + katAd(altC) + '): ' + sartYeri(okL.filter(l => altC.includes(l.c) && l.w)) + ' okuyun.' : '',
    notC.length ? katAd(notC) + ': dernek bütün markalar için uyarı yazmış; alttaki notu okuyun.' : ''].filter(Boolean).join(' ');
  // yalnız marka ya da tür arandı ama onaylar belirli ürünlere
  const yalnizUrun = !!ara && ara.genel && !okL.some(l => l.g);
  const okuT = oku.length ? (oku.length > 1 ? 'İki liste de' : oku[0] + ' listesi') + ' bu marka için ayrıca “etiketini okuyun” diyor.' : '';
  if (v === 'ok'){ title = 'İki listede de var'; sub = ilac ? 'Kutudaki adı, biçimi (tablet, şurup…) ve dozu satırla karşılaştırın.'
    : ozel === 'tam' ? 'Markanın <strong>bazı ürünleri glutenli</strong>: yalnız bu adı taşıyan ürünü alın.'
    : yalnizUrun ? 'Yalnız aşağıda yazan ürünleri; markanın öteki ürünleri listede yok.'
    : ara && ara.genel && !ara.P.length && nb ? 'Yalnız ' + (nb > 3 ? '<strong>' + nb + ' tür</strong>' : '<strong>' + katAd([...st1].filter(x => x[1] === 'both').map(x => x[0])) + '</strong>') + ' için; markanın öteki ürünleri listede yok.'
    : nb > 1 ? nb + ' kategoride' : ''; }
  else if (v === 'sart'){ const kos = benzersiz(sts.filter(s => s !== 'both' && s !== 'read' && s !== 'chd'));
    title = !oku.length && kos.length === 1 && kos[0] === 'gz' ? 'İki listede: yalnız “glutensiz” çeşidi' : !oku.length && kos.length === 1 && kos[0] === 'yz' ? 'İki listede: yalnız adı yazan ürün' : 'İki listede, şartlı';
    sub = [sart, okuT, ara && ara.genel && !ara.P.length && !yzC.length && !oku.length ? 'Öteki ürünleri listede yok.' : ''].filter(Boolean).join(' '); }
  else if (v === 'karisik'){ title = 'Karışık: ürünün satırına bakın'; const ad = benzersiz(ikiL.map(l => esc(l.t.replace(/[\s.,;]+$/, ''))));
    sub = '<strong>' + pBoth + ' ürün iki listede</strong>' + (ad.length < 3 && ad.join('').length < 90 ? ' (' + ad.join(', ') + ')' : '') + (pOne ? ', ' + pOne + ' ürün yalnız tek listede.' : '; öteki listenin satırı daha çok ürünü kapsıyor.') + (sart || okuT ? '<br>' + [sart, okuT].filter(Boolean).join(' ') : ''); }
  else if (v === 'dk'){ title = 'Dikkat: bazı ürünleri glutenli'; sub = 'Kırmızı işaretli satırlardaki ürünleri almayın.' + (!okL.length ? ' Diğerlerinin etiketini okuyun.' : pBoth ? ' ' + pBoth + ' ürünü iki listede onaylı' + (pOne ? ', ' + pOne + ' ürünü tek listede' : '') + '.' : pOne ? ' ' + pOne + ' ürünü tek listede onaylı.' : ''); }
  else if (v === 'part'){ title = okL.length > 1 ? 'Marka iki listede, bu ürünler tek listede' : 'Marka iki listede, bu ürün tek listede'; sub = 'Paketi inceleyerek alın' + (benzersiz(okL.map(l => l.s)).length > 1 ? '; iki listenin metni aşağıda.' : '.') + (sart ? ' ' + sart : '') + (okuT ? ' ' + okuT : ''); }
  else if (v === 'one'){ const only = sts.includes('ist') && !sts.includes('ank') ? 'İstanbul' : (sts.includes('ank') && !sts.includes('ist') ? 'Ankara' : 'tek'); title = 'Yalnızca ' + (only === 'tek' ? 'tek listede' : only + ' listesinde'); sub = '<span class="k">Paketi inceleyerek</span> alın.' + (sart ? ' ' + sart : '') + (okuT ? ' ' + okuT : ''); }
  else if (v === 'rd'){ title = 'Onay listesinde değil — etiketi okunacak'; sub = (oku.length > 1 ? 'İki liste de' : oku.length ? oku[0] + ' listesi' : 'Çölyak Hastaları listesi') + ' bu marka için “etiketini okuyun” diyor: pakette gluten uyarısı varsa almayın.'; }
  else if (v === 'cf'){
    // çelişen taraf: genelde ÇHD "gluten içerir" der; tersi de olur (Ankara "Parafon gluten içerir", ÇHD ilaç listesinde Parafon)
    const kar = benzersiz(goster.filter(l => l.k === 'ok').flatMap(l => (l.x || []).map(x => (LN[x] || {}).s)).filter(Boolean)).map(s => SRCN[s] + ' Derneği');
    title = 'Dernekler çelişiyor';
    sub = ilac ? vele(kar) + ' bu ilaç için <strong>“gluten içerir”</strong> diyor, öteki listede ise onaylı. Eczacınıza ya da doktorunuza sorun.'
      : vele(kar) + ' bu markanın bir ürünü için <strong>“gluten içerir” diyor ya da onay vermiyor</strong>. Kırmızı işaretli satırdaki ürünü almayın; diğerleri için listeleri okuyun.';
  }
  else if (v === 'bilgi'){
    title = 'Yalnızca Çölyak Hastaları Derneği listesinde';
    // aynı adla başlayan başka ilaç ya da başka biçim iki listede olabilir: "yok" demek yanlış olur
    const benzer = ilac ? (LBY[b] || []).filter(l => l.d === 'ilac' && KAYNAK(l.s) && l.k === 'ok') : [];
    sub = benzer.length ? 'İstanbul ve Ankara listelerinde yalnız başka biçimi ya da benzer adlısı var: <strong>' + esc(benzersiz(benzer.map(l => l.t)).slice(0, 2).join(', ')) + '</strong>. Eczacınıza sorun.'
      : 'İstanbul ve Ankara listelerinde yok; bu liste bilgi içindir. ' + (ilac ? 'Eczacınıza sorun.' : '<span class="k">Paketi inceleyerek</span> alın.');
  }
  else { title = 'Uyarı'; sub = 'Aşağıdaki ürün(ler) için gluten uyarısı var.'; }
  if (ozel === 'cesit' && gzC.length) sub = '“' + esc(yazildigi(ara.cesit)) + '” satırlarda yok. ' + sub;   // "barilla penne": onay yalnız glutensiz çeşidine
  else if ((ozel === 'cesit' || ozel === 'miras') && ['sart', 'karisik', 'part', 'one'].includes(v)){
    const kim = ['ist', 'ank'].filter(s => okL.some(l => l.s === s)).map(s => SRCN[s]);
    title = 'Çeşidin adı listede yazmıyor';
    sub = (ara.cesit.length ? '“' + esc(yazildigi(ara.cesit)) + '” satırlarda yok; ' : 'İki listede bu adla yazılı değil; ') + vele(kim) + ' bu markanın <strong>' + katAd([...byC.keys()].filter(c => okL.some(l => l.c === c))) + '</strong> ürünlerini çeşit ayırmadan onaylıyor. Paketi okuyarak alın.' + (sart ? ' ' + sart : '');
  }
  if (v === 'one' && ilac){
    const oteki = ara ? okL0(LBY[b] || []).filter(x => x.d === 'ilac' && !okL.some(o => o.s === x.s) && okL.some(o => ayniAd(x, o) || ayniAd(o, x))) : [];
    sub = oteki.length ? SRCN[oteki[0].s] + ' listesinde yalnız şu yazıyor: <strong>' + esc(benzersiz(oteki.map(x => x.t)).slice(0, 2).join(', ')) + '</strong>. Aradığınız biçimi eczacınıza sorun.'
      : 'Diğer listede adı geçmiyor. Kutudaki <strong>üretici firmayı</strong> aşağıdaki listeyle karşılaştırın.';
  }
  // "abilify": iki listede yalnız solüsyonu var, tableti de satılıyor; adıyla arayana "iki listede" demek yetmez
  let v2 = v;
  if (v === 'ok' && ilac){
    const tek = tekBicim(b, okL, toks);
    if (tek){ v2 = 'sart'; title = 'Yalnız bir biçimi iki listede'; sub = 'Onay şu biçim için: <strong>' + esc(tek) + '</strong>. Öteki biçimleri iki listede yazmıyor; eczacınıza sorun.'; }
  }
  if (['ok', 'sart', 'karisik', 'part', 'one'].includes(v)) sub = sub ? sub + chdVar : chdVar.replace(/^ · /, '');
  const ic = {ok:ICON.ok2, sart:ICON.eye, karisik:ICON.half, dk:ICON.warn, part:ICON.half, one:ICON.ok, rd:ICON.eye, no:ICON.warn, cf:ICON.warn, bilgi:ICON.info}[v2];
  return kabuk(v2, ic, title, sub, sartli && ['karisik', 'dk', 'part', 'one'].includes(v));
}
// adıyla aranan ilacın iki listedeki bütün satırları tek biçimdeyse (solüsyon, krem …) ve başka biçimi de satılıyorsa o satır
function tekBicim(b, okL, toks){
  const bic = l => bicimler(norm(l.t).split(' ')), f = okL.map(bic);
  if (!okL.length || bicimler(toks).length || f.some(x => x.length !== 1 || x[0] !== f[0][0])) return '';
  const baska = (LBY[b] || []).some(l => l.d === 'ilac' && l.k === 'ok' && !KAYNAK(l.s) && okL.some(o => ayniAd(o, l)) && (x => x.length && !x.includes(f[0][0]))(bic(l)));
  return baska ? okL[0].t : '';
}
function repLink(b, v){
  const r = REP[b];
  if (!r || !['ok', 'sart', 'karisik', 'part', 'one'].includes(v)) return '';
  return '<a class="rep" href="' + esc(r.url) + '" target="_blank" rel="noopener" title="Satıcının yayınladığı laboratuvar raporları. Bilgi amaçlıdır, dernek onayı yerine geçmez; raporların çoğu parti bazlı değildir.">' +
    ICON.lab + '<span><b>Analiz raporu var</b> <span class="rs">· ' + r.n + ' rapor' + (r.last ? ', son: ' + fmtMonth(r.last) : '') + ' · Doğa Evinizde</span></span>' + ICON.ext + '</a>';
}
function brandCardShell(b, v, ic, title, sub, cs, byC, toks, full, sartli, ik, P){
  const limit = full ? 99 : 4;
  let rows = '';
  cs.slice(0, limit).forEach(([c, s]) => {
    const hrT = s === 'haric' || s === 'cf' ? toks : [];   // satırın yanındaki "hariç" işareti yalnız karar hariçse
    const all = byC.get(c).slice().sort(lineOrder);
    if (s === 'dk') all.sort((x, y) => (y.k === 'warn') - (x.k === 'warn'));   // uyarılar sayfanın altında kalmasın
    // bilgi amaçlı ÇHD satırları: uyarılar ve ilk birkaçı görünür, kalanı açılır listede
    const coreN = all.filter(l => l.s !== 'chd').length;
    const cxIds = new Set(all.filter(l => l.s !== 'chd' && l.x).flatMap(l => l.x.slice(0, 2)));   // çelişki notunda zaten yazan ÇHD satırları
    const chdL = all.filter(l => l.s === 'chd' && !cxIds.has(l.i)), chdW = chdL.filter(l => l.k === 'warn');
    const chdShow = chdW.concat(chdL.filter(l => l.k !== 'warn').slice(0, Math.max(0, (coreN ? 2 : 4) - chdW.length)));
    const chdHide = chdL.filter(l => !chdShow.includes(l));
    const ls = all.filter(l => l.s !== 'chd').concat(chdShow);
    const shown = new Set(all.map(l => l.i)), extra = [];
    ls.forEach(l => (ik ? ik.has(l.i) : l.st === 'both') && KAYNAK(l.s) && (l.p || []).forEach(pid => { const pl = LN[pid]; if (pl && pl.c !== c && pl.b === b && !shown.has(pid) && (!P.length || bag(pl, P))) { shown.add(pid); extra.push(pl); } }));
    const notes = (CATL[c] || []).filter(n => n.k === 'note' && KAYNAK(n.s) && (n.nb ? n.nb === b && n.t.length > 40 : n.af || /serbest|kosulu|olmamas|okunmal|okuyunuz|kullanilmamal|haric|dikkat|gluten icer/.test(katla(n.t)))).slice(0, 3);
    const nskip = notes.map(n => norm(n.t)).filter(x => x.length > 20);  // aynı not başlıkta da geçiyorsa bir kez göster
    rows += '<div class="crow"><div class="chead"><span class="cname">' + esc(CAT[c].n) + '</span>' + chip(s) + '</div><ul class="ls">' +
      ls.map(l => lineRow(l, hrT, nskip, ik)).join('') + extra.map(l => lineRow(l, hrT, nskip)).join('') + '</ul>' +
      (chdHide.length ? '<details class="chd-more"><summary>Çölyak Hastaları listesinde ' + chdHide.length + ' satır daha</summary><ul class="ls">' + chdHide.map(l => lineRow(l, hrT, nskip)).join('') + '</ul></details>' : '') +
      (extra.length ? '<p class="xc">Diğer listede bu ürün başka bir başlık altında yer alıyor.</p>' : '') +
      notes.map(n => '<div class="note' + (n.af === 1 ? ' af' : '') + '"><span class="src">' + SRC[n.s] + '</span>' + decorate(n.t) + '</div>').join('') + '</div>';
  });
  const moreBtn = cs.length > limit ? '<button class="more" data-brand="' + esc(b) + '">Tüm kategoriler (' + cs.length + ')</button>' : '';
  return '<article class="card v-' + v + '"><div class="verdict"><span class="dot">' + ic + '</span><div><p class="vt" role="heading" aria-level="2">' + esc(BN[b] || b) + '</p><p class="vs"><b class="k">' + title + '</b>' + (sartli ? '<span class="sart">Şartlı</span>' : '') + (sub ? ' · ' + sub : '') + '</p></div></div>' + repLink(b, v) + '<div class="cats">' + rows + '</div>' + moreBtn + '</article>';
}
// kategorideki markaların durum sayıları; kategori sayfasındaki bölümlerle aynı kuraldan (groupStatus)
function catCounts(c){
  const n = {both:0, gz:0, sart:0, mixed:0, part:0, ist:0, ank:0, cf:0, dk:0, chd:0, read:0, warn:0};
  new Set((CATL[c] || []).filter(l => l.b && l.k !== 'note').map(l => l.b)).forEach(b => n[groupStatus(b, c)]++);
  return n;
}
function meter(n){
  const iki = n.both + n.gz, t = iki + n.sart + n.mixed + n.part + n.ist + n.ank || 1;
  return '<span class="meter" aria-hidden="true"><i class="a" style="width:' + (iki / t * 100) + '%"></i><i class="b" style="width:' + ((n.sart + n.mixed + n.part) / t * 100) + '%"></i><i class="c" style="width:' + ((n.ist + n.ank) / t * 100) + '%"></i></span>';
}
function catTile(c){
  const n = catCounts(c.id);
  const iki = n.both + n.gz, tot = iki + n.sart + n.mixed + n.part + n.ist + n.ank + n.cf + n.dk;
  const af = (CATL[c.id] || []).find(l => l.k === 'note' && l.af && KAYNAK(l.s));
  if (!tot && af) return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span><span class="s" style="color:var(--' + (af.af === 1 ? 'ok' : 'one') + ');font-weight:700">' + SRCN[af.s] + ': ' + esc(af.t.replace(/[()]/g, '')) + '</span></button>';
  if (!tot) return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span><span class="s chd-s">' + n.chd + ' marka · yalnız Çölyak Hastaları listesinde</span></button>';
  return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span>' + meter(n) + '<span class="s">' + iki + ' iki listede · ' + (n.sart + n.mixed ? n.sart + n.mixed + ' şartlı ya da karışık · ' : '') + (n.part + n.ist + n.ank) + ' tek listede' + (n.cf + n.dk ? ' · <b style="color:var(--no)">' + (n.cf + n.dk) + ' uyarılı</b>' : '') + '</span></button>';
}
// "beypazarı maden suyu", "torku yarım yağlı süt": tür aramanın sonunda ve tam yazılı, önünde yalnız marka adı ya da bilinen
// bir çeşit varsa o tür için "bütün markalar serbest" diyen not. "eti süt burger", "soğuk çay", "badem sütü" notun ürünü değildir
let MARKA_SOZ = null;
function serbestNotu(qt){
  if (st.dom !== 'gida') return null;
  const Q = qt.filter(t => !MIKTAR.test(t)), soz = SOZLUK.get('gida') || new Set();
  if (!MARKA_SOZ) MARKA_SOZ = new Set(Object.values(BNORM).flatMap(n => n.split(' ')));
  return afNotes('gida').find(n => {
    const T = CAT[n.c].tur, tw = T.q.concat(T.h), bas = Q.slice(0, -tw.length), son = Q.slice(-tw.length), tur = T.h[0];
    if (!T.h.length || !bas.length || !tw.every((w, i) => ayni(w, son[i] || ''))) return false;
    if (tur === 'kahve' && !bas.includes('cekirdek')) return false;   // Ankara: "çekirdek halde satılıp kendimizin öğüttüğü"
    const oz = bas.filter(w => !cesidi(tur, w));
    if (!oz.length || oz.some(w => KATKI.test(w) || (soz.has(w) && !MARKA_SOZ.has(w)))) return false;
    // listedeki bir marka yazıldıysa ("aynes … peynir") kalan bilinmeyen sözcük marka adı değildir
    return !Object.keys(LBY).some(b => markaAdlari(b).some(ad => ad.every(w => oz.includes(w)) && ad.length < oz.length));
  }) || null;
}
// marka adı sanılmaması gereken sözcükler: katkılı ya da başka ürün anlatır
const KATKI = /^(?:bisk|gofret|kek|krak|krok|kruton|musli|granola|gevre|tahil|yulaf|arpa|bugday|cavdar|malt|kepek|kurabi|waffle|wafer|pasta|borek|pizza|erist|bulgur|irmik|galeta|sandvic|burger|hamburger|donut|krep|simit|corek|pogaca|muffin|brownie|bar$|krem|meyve|aroma|sos|cikolata|karamel|kakao|sucuk|sosis|salam|hazir|karisi|pane|citir|kitir|kadayif|dubai|unlu|oreo|cookie|biscuit|crisp|crunch|kornet|kulah|cubuk|dolgu|kapla|kirinti|peksimet|sehriye|makarna|siyez|rusey|ekmek|lavas|baklava|cheesecake|tiramisu|trilec|profiterol|nugget|snitzel|schnitzel|cordon|icli|soguk|ice$|iced|granul|filtre|latte|mocha|soya|badem|hindistan|cevizi|devam|bebek|cocuk|bitki|form|buzlu|kornf|cornf|tost|protein|dondurul|kofte|corba|tatli|helva|(?:cilek|muz|visne|kayisi|seftali|portakal|limon|elma|kivi|mango|incir|vanilya|findik|fistik)l[iu]$)/;
function afNotes(dom){
  const seen = new Set();
  return (LN.filter(l => l.k === 'note' && l.af && l.d === dom && KAYNAK(l.s))).filter(l => { const k = l.c; if (seen.has(k)) return false; seen.add(k); return true; });
}
