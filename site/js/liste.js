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
// Aynı sözcüğün iki yazılışı ("keçi boynuzu" / "keçiboynuzu", "Ice Tea" / "soğuk çay"): dernekler, paketler ve arama karışık yazıyor.
// Satır da arama da tek biçime çevrilir
const YAZIM = {'keci boynuz': 'keciboynuz', 'tere yag': 'tereyag', metvak: 'met vak', aycekirde: 'ay cekirde', 'ay cicek': 'aycicek', 'cicek yag': 'aycicek yag', 'zeytin yag': 'zeytinyag', 'ice tea': 'icetea', 'iced tea': 'icetea', 'soguk cay': 'icetea',
  'surpriz yumurta': 'surprise', chips: 'cips', ketchup: 'ketcap', surpriz: 'surprise', arrabbiata: 'arrabiata', arabbiata: 'arrabiata', arabiata: 'arrabiata', napoliten: 'napolitana', napoletana: 'napolitana'};
const YAZIM_RX = new RegExp('\\b(?:' + Object.keys(YAZIM).join('|') + ')|\\b([23]) ?u? ?(?:1|bir) arada', 'g');   // "3’ü bir arada", "3ü1 arada"
const bitisik = s => s.replace(YAZIM_RX, (m, n) => n ? n + ' bir arada' : YAZIM[m]);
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
    let s = ' ' + bitisik(norm(l.t)) + ' ';
    const kalan = [];
    l.nx = (l.n || []).map(norm);
    l.nx.forEach(p => { const cek = p.includes(' ') ? s.replace(new RegExp(' ' + p + '[dt][ea] ', 'g'), ' ') : s;   // "kefirli yoğurtta gluten var"
      if (s.includes(' ' + p + ' ')) s = s.split(' ' + p + ' ').join(' '); else if (cek !== s) s = cek; else kalan.push(...p.split(' ')); });
    // tek sözcüklük hariç adın çekimli hâli de onay değildir: "külah … kullanılmaksızın … külahtan kaynaklanabilecek"
    const tek = l.nx.filter(p => p.length > 3 && !p.includes(' '));
    l.mt = s.split(' ').filter(w => w && !tek.some(p => w.startsWith(p) && w.length - p.length <= 4));
    kalan.forEach(x => { const i = l.mt.indexOf(x); if (i >= 0) l.mt.splice(i, 1); });
  }
  return l.mt;
}
// satırda başka harfle yazılmış marka adı da markadır: "Elize Gold" = Elisa Gold, "Dr Outker" = Dr. Oetker (aynı sayıda sözcük, aynı baş harfler); "Crunch Wavy" gibi seri adı değildir
const yazimFarki = a => { const x = norm(a).split(' '), y = (BNORM[(D.takma || {})[a]] || '').split(' '); return x.length === y.length && x.every((w, i) => w[0] === y[i][0]); };
const markaSoz = b => { const m = D._ms || (D._ms = new Map()); if (!m.has(b)) m.set(b, [...new Set((BNORM[b] || '').split(' ').concat(b || [], ...Object.keys(D.takma || {}).filter(a => D.takma[a] === b && yazimFarki(a)).map(a => norm(a).split(' '))).filter(Boolean))]); return m.get(b); };
// ürün sözcükleri: metinden marka adı ve ürünü ayırmayan sözler çıkarılmış. l.su: "süt" yalnız "süt ürünleri" içinde ya da firma
// adında geçiyor ("Kebir Süt Tüm peynir çeşitleri")
function kendi(l){
  if (!l.ke){
    const mw = markaSoz(l.b), m = metni(l), sut = m.filter(w => w === 'sut').length;
    const su = l.c === 'sut' || l.c === 'aromali-sut' ? /^urun/ : /^(?:urun|tum$|butun$|cesit)/;
    l.su = sut > 0 && m.filter((w, i) => w === 'sut' && su.test(m[i + 1] || '')).length === sut;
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
  // "Arpacı Süt Ürünleri Tam Yağlı Beyaz Peynir" sütü yazmıyor ("arpacı süt ürünleri" diye firma adıyla arandıysa satır yine bulunur)
  const sutsuz = l.su && !l.o && KAYNAK(l.s) && !/\bsut urun/.test(norm(st.q || ''));
  for (let i = 0; i < P.length; i++) if (!uyar(ke, P[i], i === P.length - 1) || (sutsuz && ayni('sut', P[i]))) dis.push(P[i]);
  if (!dis.length) return {d: l.su && P.some(t => ayni('sut', t)) ? 1 : 2, dis, baska: baskaTur(T, P)};
  // eş ad ("~") yalnız türün adıyla birlikte sayılır: LOR başlığındaki "Dost", "lor peyniri"dir ama aranan "kaşar peyniri" değildir. "karışım" un
  // kategorisinin adında geçer ama "Slimini Glutensiz Un" karışım değildir ("Golda Hazır Kek Unu" ise kek karışımıdır)
  if (dis.some(t => T.n.some(n => ayni(n, t))) && !P.some(t => T.h.includes('un') ? !dis.includes(t) && !T.h.some(w => ayni(w, t)) : T.h.some(w => ayni(w, t)))) return null;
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
  // "kebir süt peynir": süt firmanın adındadır ("Kebir Süt Tüm peynir çeşitleri")
  if (P.length > 1 && P[0] === 'sut' && mw.includes(toks[toks.indexOf('sut') - 1]) && (LBY[b] || []).some(l => kendi(l) && l.su && !l.o)) P.shift();
  // marka adının başı ("süta", "bal" → Balparmak): markanın hiçbir satırında ürün olarak geçmiyorsa marka adı sayılır. Adın o sözcüğü tam
  // yazılmışsa sayılmaz: "balaban bal" bal arıyor
  const kalan = P.filter(t => !(mw.some(w => w.startsWith(t) && !toks.includes(w)) && !lines.some(l => bag(l, [t]))));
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
  // yalnız türü yazılan sade ürün hariç tutulan çeşit değildir: "altınkılıç yoğurt" ↔ "kayısı keten tohumlu kefirli yoğurt"
  const yalinTur = p => ara.every(t => turMu(t) && !D.unlu.some(u => ayni(u, t)) && uy(p.split(' ').pop(), t)) && p.split(' ').some(w => w.length > 2 && !turMu(w) && !markaSoz(l.b).includes(w));
  const tek = l.n.filter((p, i) => ara.every(t => uy(l.nx[i], t)) && !yalinTur(l.nx[i]));   // aranan sözcüklerin hepsi aynı adda: "krem peynir"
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
  if (ik ? ik.has(l.i) : l.st === 'both') return ['m-ok', ICON.ok2, l.f ? SRCN[(LN[l.f] || {}).s] + ' bu türde bütün markaları ' + ((LN[l.f] || {}).af === 1 ? '' : 'şartlı ') + 'serbest sayıyor' : ik ? 'Aradığınız ürün diğer listede de var' : 'Diğer listede de var'];
  if (ik && l.st === 'both') return ['m-part', ICON.half, 'Bu satırın karşılığı diğer listede başka bir türde; aradığınız ürün orada yazmıyor'];
  // öteki liste markayı bu kategoride hiç yazmıyorsa satır düpedüz "yalnız bu listede"dir; marka orada başka ürünüyle geçse de
  if (l.st === 'part' && (PB.has(l.i) || (LBY[l.b] || []).some(o => o.c === l.c && o.s !== l.s && o.k === 'ok' && KAYNAK(o.s))))
    return ['m-part', ICON.half, l.g ? 'Bu liste markanın tümünü sayıyor; diğer liste yalnızca belirli ürünleri' : PB.has(l.i) ? 'Bu satırdaki ürünlerin bir kısmı diğer listede de var' : 'Diğer listede bu markanın başka bir çeşidi yazıyor, bu ürün yok'];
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
//         ya da bir liste markanın tümünü, öteki belirli ürünlerini onaylıyor ("Kaanlar" ↔ "Kaanlar Kaşar peyniri"): adı yazanlar iki listede
//   mixed bir kısmı iki listede, bir kısmı tek listede · part iki liste de markayı yazıyor ama ürünler başka · ist / ank yalnız o liste yazıyor
//   dk    onaylı satırların yanında gluten uyarısı da var (hangi listeden olursa olsun): yeşil gösterilmez
//   cf    bir dernek onaylıyor, bir başkası aynı ürün için "gluten içerir" diyor ya da hariç tutuyor
//   warn  yalnız uyarı · read yalnız "etiketi oku" · chd yalnız ÇHD
// ara: aramanın bağlamı {ik: iki listede sayılan satırlar, gl: "glutensiz" yazılmış, genel: ürün adı değil yalnız marka ya da tür, P,
//   cel: satırın çelişkisi aranan ürünle mi ilgili}
// Satır, arananla aynı türden daha dar bir ürünü mü yazıyor? "barilla sos" ↔ "Barilla Arrabiata Sos", "peyman karışık kuruyemiş" ↔
// "Çiğ Karışık Kuruyemiş": onay yalnız adı yazan üründedir. Satır virgülle, "ve" ile parçalara ayrılır; çeşidi tek başına yazan parça
// ("Meyve Barları Böğürtlen, Çilek …" ↔ "çilek bar") ürünün kendisidir
const DOLGU2 = /^(?:\d.*|%.*|&|[a-z]|gr|kg|ml|cl|lt|adet|paket\w*|www|com|tr|da|de|bir|bu|icin|gibi|olan\w*|oldugu|dahil|firma\w*|uretim\w*|uretti\w*|gida|san|tic|ltd|sti|as|nin|yeni|sade|klasik|organik|dogal|serbest\w*|satil\w*|uzerinde|belirtil\w*|ibaresi\w*|mevcut\w*|\w*ambalaji|unlu|mamul\w*|etiketi|bozaci\w*|belediyesi|buyuksehir|ihe|diyabetikler|nestle|nescafe|nespresso)$/;
const BUTUNU = [['aci', 'tatli'], ['laktozlu', 'laktozsuz'], ['tuzlu', 'tuzsuz'], ['siyah', 'yesil'], ['sekerli', 'sekersiz']];   // ikisi birden yazıyorsa ürünün tümüdür
const TUR_BUTUNU = {salca: [['domates', 'biber'], ['domates', 'biber', 'aci', 'tatli']], kaymak: [['inek', 'manda']]};
// satırın virgülle, "ve" ile ya da yinelenen marka adıyla ("Mabel Sütlü Çikolata Mabel Bitter Çikolata") ayrılan parçaları. Tek tire ürünün
// adını sürdürür ("Filtre Kahve – PERU"), birden çoksa çeşit sayar ("Sade – Cheddarli – Kekikli Zeytinli")
function parcalar(l){
  if (!l.pc){ const mw = markaSoz(l.b);
    l.pc = l.t.split(/[,;:\/()]/).flatMap(p => (d => d.length === 2 ? [p] : d)(p.split(/\s[-–—]\s|–/))).flatMap(p => p.split(/\s(?:ve|&|ile)\s/i)).flatMap(p => { const gor = new Set();
      return bitisik(norm(p)).split(' ').reduce((a, w) => { if (w && mw.includes(w)){ if (gor.has(w)){ a.push([]); gor.clear(); } gor.add(w); } else if (w) a[a.length - 1].push(w); return a; }, [[]]); }).filter(ws => ws.length); }
  return l.pc;
}
// markanın öteki yazılışlarının sözcükleri ("Crunch Wavy" → Cipsaş)
const takmaSoz = b => Object.keys(D.takma || {}).filter(a => D.takma[a] === b).flatMap(a => norm(a).split(' '));
// Aranan sözcükler satırın aynı ürününde mi? "polonez hindi jambon" ↔ "Polonez Jambon, Polonez Kavurma, … (Hindi Füme Eti …)": hayır.
// Türünü yazmayan parça komşusundan alır: "Zeytinli, Portakallı ve Sade kurabiyeleri" sağdan yalnız türü, "Meyve Barları Böğürtlen, Çilek" soldan hepsini
const ORTAK = {salca: ['biber']};   // "acı ve tatlı biber salçası"
function birArada(l, P){
  const T = (CAT[l.c] || {}).tur || bosTur, tw = T.q.concat(T.h, T.a, ORTAK[l.c] || []), ke = kendi(l), dis = takmaSoz(l.b).concat(l.a || []);
  const W = P.filter(t => uyar(ke, t, false) && !/^(?:organik|dogal)$/.test(t) && !dis.some(x => ayni(x, t)));
  if (W.length < 2) return true;
  // "tahinli pekmez" ↔ "Üzüm Pekmezi, Tahin, Tahinli Krema": pekmezin içindeki tahin ayrı satılan tahin değildir; ikisi aynı parçada yazmalı
  if (W.some(t => /l[iu]$/.test(t) && T.h.concat(T.y).some(x => ayni(x, t.slice(0, -2))))) return parcalar(l).some(ws => W.every(t => uyar(ws, t, false)));
  const tur = T.h.length ? w => tw.some(x => ayni(x, w)) : turMu, son = W[W.length - 1], TW = T.h.length ? W.filter(tur) : turMu(son) ? [son] : W.filter(tur), ps = parcalar(l);
  return ps.some((ws, i) => {
    const eks = W.filter(t => !uyar(ws, t, false));
    if (!eks.length) return true;
    if (eks.length === W.length || (TW.length < W.length && W.every(t => TW.includes(t) || eks.includes(t)))) return false;   // parça ürünü değil yalnız türü yazıyor
    if (ws.some(w => tur(w) && !W.some(t => uyar([w], t, false)))) return false;                                             // parçanın kendi türü var, aranan o değil
    const bas = x => x.some(tur), sag = ps.slice(i + 1).find(bas), sol = ps.slice(0, i).reverse().find(bas);
    return (!!sag && eks.every(t => TW.includes(t) && uyar(sag, t, false))) || (!!sol && eks.every(t => uyar(sol, t, false)));
  });
}
// markaya tireyle bağlanan ikinci ad: "Cezbeli-Selamlique Türk Kahveleri"
const tireli = l => (l.t.match(/[^\s-]+-[^\s-]+/g) || []).map(x => x.split('-').map(norm)).flatMap(([a, z]) => markaSoz(l.b).includes(a) ? [z] : markaSoz(l.b).includes(z) ? [a] : []);
function darMi(l, P, soz){   // soz: listenin aranan ürünü yazan bütün satırlarının sözcükleri ("Sek Laktozlu Süt" + "Sek Laktozsuz Süt" sütün tümüdür)
  const T = (CAT[l.c] || {}).tur || bosTur, tw = T.q.concat(T.h, T.a), mw = markaSoz(l.b), ad = takmaSoz(l.b).concat(tireli(l));
  const fazla = ws => { const w = ' ' + ws.join(' ') + ' ', bit = ws.find((x, i) => i < ws.length - 1 && x + ws[i + 1] === l.b);   // "Murat Bey" = Muratbey
    return (bit ? w.replace(' ' + bit + ' ' + ws[ws.indexOf(bit) + 1] + ' ', ' ') : w).split(' ').filter(x => x && !mw.includes(x) && !ad.includes(x) && !BOS.test(x) && !DOLGU2.test(x) && !tw.some(t => ayni(t, x)) && !(T.y.includes('fume') && ayni('et', x)) && !P.some(t => uyar([x], t, false))); };   // "Hindi Füme Eti" = hindi füme
  if (l.g === 2){ const b = basligi(l); return !b[2] && fazla(b[0].filter(x => !((CAT[l.c] || {}).ana || []).some(a => ayni(a, x)))).length > 0; }
  if (l.o) return false;
  if (!birArada(l, P)) return true;
  if (l.g || (l.a && P.some(t => ayni(l.a, t))) || / (?:tum|butun|hepsi) /.test(' ' + norm(l.t) + ' ')) return false;   // l.a: aranan serinin adı ("eti pronot")
  const oz = P.filter(t => !tw.some(x => ayni(x, t))), ara = oz.length ? oz : P, ps = parcalar(l);
  let uy = ps.filter(ws => ara.every(t => uyar(ws, t, false)));
  const m = soz || metni(l), dar = ws => { const f = fazla(ws); return f.length > 0 && !BUTUNU.concat(TUR_BUTUNU[l.c] || []).some(c => f.every(x => c.includes(x)) && c.every(x => m.includes(x))); };
  if (uy.length) return uy.every(dar);
  // aranan sözcükler satırın ayrı parçalarında ("krem" · "Kekikli Zeytinli"): her birinin yalın yazıldığı bir parça olmalı
  uy = ara.filter(t => !DOLGU2.test(t) && !(ara.length > 1 && turMu(t))).map(t => ps.filter(ws => uyar(ws, t, false))).filter(x => x.length);
  return uy.length ? uy.some(x => x.every(dar)) : ps.length > 0 && ps.every(dar);   // türü başlık söylüyor: KURUYEMİŞ altında "Badem"
}
// "eti" · "eti bisküvi" · "eti kakaolu kek" → onaylı olan yalnız "Eti Pronot"; "bağdat un" → yalnız "Bağdat Mısır Unu"
function yalnizAdi(l, ara){
  if (l.y && (ara.genel || (l.a && !ara.P.some(t => ayni(l.a, t))))) return true;
  if (!ara.P.length) return false;
  if ((bag(l, ara.P) || {}).baska) return true;   // "yayla peynir": onaylı olan peynir değil, peynir mayası
  if (!ara.P.every(t => D.unlu.some(u => ayni(u, t)))) return false;
  const T = (CAT[l.c] || {}).tur || bosTur;   // yalnız marka yazan satırda tür başlıktandır: MISIR UNU, KARABUĞDAY UNU
  return l.g === 2 ? T.h.length > 0 && (T.q.length > 0 || !ara.P.some(t => T.h.some(w => ayni(w, t)))) : kendi(l).some(w => !ara.P.some(t => ayni(w, t)));
}
// "muratbey kaymak": onay "Muratbey tüm ürünleri" sözünden geliyorsa öteki listenin peynir notundaki şart kaymağa ait değildir
const sartVar = (l, ara) => l.w && !(ara && ara.hepTur && l.r);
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
    if (ok.some(l => sartVar(l, ara))) return 'sart';
    if (ok.some(l => l.z) && !(ara && ara.gl)) return 'gz';
    const asil = ara && ara.P.length ? ok.filter(l => bag(l, ara.P)) : ok;   // yanına eklenen eş satırlar değil, ürünü yazanlar
    if (!ara || ara.hepTur || !asil.length) return 'both';
    // tür aramasında da öyle: "tariş lokum" ↔ iki listede de yalnız "Tariş İncir Lokumu", "barilla sos" ↔ bir listede markanın tümü, ötekinde üç sosu
    const kanit = !ara.P.length ? [] : asil.filter(l => l.st === 'both' || !l.g);   // markanın tümünü yazıp yalnız bir kısmı eşleşen satır kanıt değildir
    // iki listeden birinin kanıtı darsa onay o ürünlerledir: "muratbey peynir" ↔ "Muratbey Kaşar"
    const dar = s => (k => k.length > 0 && k.every(l => darMi(l, ara.P, k.flatMap(metni))))(kanit.filter(l => l.s === s));
    return asil.every(l => yalnizAdi(l, ara)) || dar('ist') || dar('ank') ? 'yz' : 'both';
  }
  const tek = ok.filter(l => !iki(l)), ist = ok.some(l => l.s === 'ist'), ank = ok.some(l => l.s === 'ank');
  if (nb) return tek.every(l => l.g && l.s === tek[0].s) && ok.some(l => l.s !== tek[0].s) ? 'yz' : 'mixed';
  // satırdaki ürünlerin bir kısmı öteki listede başka başlıkta yazıyor: "Kale Pestil Köme, Cevizli … Pestil Tatlısı" ↔ PESTİL VE KÖME
  if ((!ara || !ara.P.length) && ok.some(l => l.st === 'part' && PB.has(l.i))) return 'mixed';
  // marka öteki listede yalnız başka bir türüyle geçiyorsa ("Bahçıvan" İstanbul'da peynir) burada "ürünler farklı" değil, tek listededir
  return ist && ank ? 'part' : ist ? 'ist' : 'ank';
}
// iki satırın ürün sözcükleri aynı mı? "Pınar Kakaolu sos" (ÇİKOLATA SOSU) ↔ "Pınar Kakaolu Sos" (SOS)
const ayniUrun = (x, l) => (a => a(x).length > 0 && a(x) === a(l))(z => kendi(z).filter(w => !DOLGU2.test(w)).sort().join(' '));
// birleşik türün sayfasında ("Sıcak çikolata") satırın karşı listedeki eşi de o türden olmalı: Ankara "Mabel Sütlü Çikolata"yı
// sıcak çikolatalar arasında yazıyor, İstanbul'daki eşi sıradan çikolata
function groupStatus(b, c){
  const ls = (LBY[b] || []).filter(l => l.c === c), q = ((CAT[c] || {}).tur || bosTur).q, ok = okL0(ls);
  // "Saklı Cennet Manda Tereyağı": Ankara "tüm tereyağları serbest" diyor, İstanbul yalnız manda tereyağını yazıyor
  const dar = s => s === 'both' && ok.every(l => l.f && darMi(l, [])) ? 'yz' : s;
  if (!q.length) return dar(durum(ls));
  const ik = new Set(ok.filter(l => l.st === 'both' && (e => !e.length || e.some(x => x.c === c || q.some(w => kendi(x).some(k => ayni(k, w))) || ayniUrun(x, l)))(esleri(l))).map(l => l.i));
  return dar(durum(ls, null, {ik, genel:false, P:[]}));
}

// ---- arama
// satırın aranan kelimeleri: metni, markası, kategorisi ve başlığı (ilk aramada bir kez hesaplanır; 13 bin satırın
// hepsini açılışta sadeleştirmek yavaş telefonda belirgin gecikme yapıyordu)
function wordsOf(l){
  if (!l.ws){ l.nn = bitisik(norm(l.t)); l.ws = l.nn.split(' ').concat(l.b ? (BNORM[l.b] || '').split(' ').concat([l.b]) : [], (CAT[l.c] || {}).nn ? CAT[l.c].nn.split(' ') : [], l.hn ? l.hn.split(' ') : []); }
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
// ("Halk Ekmek (Ankara)": şehir marka adı değildir, "nuhun ankara spagetti" onu aramaz)
const markaAdlari = b => String(BN[b] || b).split(/[()]/).map(x => norm(x).split(' ').filter(Boolean)).filter(x => x.length && !/^(?:ankara|istanbul|izmir)$/.test(x.join(' ')));
// gevsek: hiçbir satır aramanın bütününü yazmıyor, ama marka listede ("eker süzme yoğurt"): kart markanın satırlarını gösterir
function search(q, gevsek){
  const tam = bitisik(norm(q)); if (!tam) return null;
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
// listede başka yazılmış marka adı ("Seyitoğlu" → Seyidoğlu, "Crunch Wavy" → Cipsaş): sorguyu asıl adıyla yazar; yoksa boş
// yalnizYazim: yalnız harf farkı ("eliza gold tarhana" → Elisa Gold); "crunch wavy" arandığında satırları kendi adıyla bulunur
function asilAdla(q, yalnizYazim){
  const n = ' ' + norm(q) + ' ', a = Object.keys(D.takma || {}).filter(x => n.includes(' ' + norm(x) + ' ') && (!yalnizYazim || (yazimFarki(x) && !(BNORM[D.takma[x]] || '').startsWith(norm(x))))).sort((x, y) => y.length - x.length)[0];
  return a ? [String(BN[D.takma[a]]).split(' (')[0]].concat(n.replace(' ' + norm(a) + ' ', ' ').trim().split(' ').filter(Boolean).map(t => yazildigi([t]))).join(' ') : '';
}
// ayrı yazılan marka adı: "murat bey tereyağı" → "Muratbey tereyağı"; yoksa boş
function bitisikMarka(q){
  const w = norm(q).split(' ');
  for (let n = 3; n > 1; n--) for (let i = 0; i + n <= w.length; i++){
    const k = w.slice(i, i + n).join('');
    if (k.length > 4 && (LBY[k] || []).some(l => l.d === st.dom)) return [yazildigi(w.slice(0, i)), String(BN[k]).split(' (')[0], yazildigi(w.slice(i + n))].filter(Boolean).join(' ');
  }
  return '';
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
  for (const a in D.takma || {}){   // "crunch vavy" → Crunch Wavy
    if (!(LBY[D.takma[a]] || []).some(l => l.d === st.dom) || seen.has(a) || yazimFarki(a)) continue;   // yazım farkı önerilmez, doğrusu yukarıda
    const d = lev(qc, norm(a).replace(/ /g, '')); if (d <= (qc.length >= 7 ? 2 : 1)){ seen.add(a); outS.push([d, a]); }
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
// "Otat tüm ürünleri" İstanbul'un PEYNİR başlığında: peynirini, lorunu, labnesini onaylar; sütü için kesin değildir (derleyicide genel_soz)
const genelSoz = (e, c) => !!e.o && e.c !== c && !(e.c === 'peynir' && (c === 'lor' || c === 'labne'));
// onayı öteki listenin başka başlıktaki geniş bir sözünden gelen satırın dayanağı: "Dost" / TEREYAĞI ← "Dost Süt ürünleri" / SÜTLER
const genelEs = l => (es => l.r && es.length && es.every(e => genelSoz(e, l.c)) ? es : [])(l.f ? [] : esleri(l));
const sozu = e => e.t.split(/\s*(?:dikkat|\()/i)[0].replace(/[\s.:,;]+$/, '');
// Aranan ürün için hangi satırlar iki listede sayılır? Derleyici satırın BÜTÜNÜNÜ eşler; aramada soru tek ürün içindir.
function ikiListede(core, P, genel){
  const ik = new Set(), un = P.some(t => /^un(u|lari?)?$/.test(t));
  core.forEach(l => {
    // satır unun yanında tanesini de sayıyor ("Wefood Teff, Teff Unu"): GLUTENSİZ UNLAR başlığındaki "Wefood" yalnız ununu onaylar.
    // Aranan sözcüklerin hepsi satırın o parçasında yazmalı: "teff tohumu ve unu", "kinoa köftesi ve kinoa unu" iki listede değildir
    if (l.st === 'part' && un && parcada(l, P) && esleri(l).some(e => e.g === 2 && e.c === 'un')) ik.add(l.i);
    if (l.st !== 'both') return;
    // ürünü satırın metni değil kategorisi söylüyorsa karşı listede de aynı tür olmalı: Ankara "Mabel Sütlü Çikolata"yı
    // SICAK ÇİKOLATA başlığına yazmış, İstanbul'daki eşi sıcak çikolata değil
    // (başlıktan gelen tür için de öyle: "Duru" Ankara'da KARABUĞDAY UNU, İstanbul'da yalnız KARABUĞDAY başlığında)
    const dis = (bag(l, P) || {dis: P}).dis, es = esleri(l), T = (CAT[l.c] || {}).tur || bosTur, tw = T.q.concat(T.h, T.a);
    // çok ürünlü satırın eşleri ayrı satırlardaysa aranan ürünü biri yazmalı: "Polmak Gold Kremfıstık, Sweety, Balfıstık ve Yağda kavrulmuş fıstık"
    if (!genel && !dis.length && !l.g && es.length > 1 && !es.some(e => e.g || e.o || bag(e, P))) return;
    if (!dis.length || !es.length || es.some(e => e.o || (T.h.length > 0 && ayniUrun(e, l)) || dis.every(t => bag(e, [t]) || (e.c === l.c && tw.some(w => ayni(w, t)))))) ik.add(l.i);
  });
  // "dardanel ton balığı": İstanbul balıkları sayıyor (yanında mısır da var), Ankara BALIK başlığında markanın tümünü onaylıyor.
  // Garnitürlüsü ("mısırlı ton") o başlığın şartına uymaz; "Koska Organik" de Koska'nın light reçelini onaylamaz
  if (!genel && !P.some(t => GARNITUR.test(t))) core.forEach(l => {
    const tw = ((CAT[l.c] || {}).tur || bosTur).h.concat((ALT_TUR[l.c] || '').split(' ')).filter(Boolean);
    if (l.st === 'part' && !l.g && P.some(t => tw.some(w => ayni(w, t))) && esleri(l).some(e => e.g === 2 && e.st === 'both' && e.c === l.c && (e.p || []).includes(l.i) && !kendi(e).some(w => KISIT.test(w) && !P.some(t => ayni(t, w))))) ik.add(l.i);
  });
  if (!genel){   // ürün adıyla arandıysa ("tamek domates salçası") öteki satırın başka ürünleri kararı bozmaz
    // bağ yalnız "iki listede" denen satırdan gelir; kısmen eşleşen satırın bağı yakın üründür, onay değil ("Ali Kasap Sosis" → "Şiş Köfte")
    const bagli = (o, l) => o.st === 'both' && (o.p || []).includes(l.i);
    core.forEach(l => { if (!ik.has(l.i) && core.some(o => ik.has(o.i) && o.s !== l.s && bagli(o, l))) ik.add(l.i); });
    // bir liste markanın bu türdeki tümünü, öteki aranan ürünü adıyla sayıyor ("Alpro" ↔ "Alpro … Badem İçeceği")
    core.forEach(l => core.forEach(o => { if (l.g && l.s !== o.s && l.c === o.c && (bagli(l, o) || bagli(o, l))){ ik.add(l.i); ik.add(o.i); } }));
  }
  return ik;
}
const ALT_TUR = {balik: 'ton somon hamsi uskumru sardalya levrek cipura alabalik'};
const GARNITUR = /^(?:misirli|fasulyeli|soslu|acili|sebzeli|biberli|zeytinli|salata\w*)$/, KISIT = /^(?:organik|light|diyabetik|sekersiz|laktozsuz)$/;
// aranan sözcüklerin hepsi satırın aynı parçasında mı? "Wefood Beyaz, Siyah Chia ve Chia unu": beyaz · siyah chia · chia unu
const parcada = (l, P) => l.t.split(/[,;\/()]|\sve\s/i).some(p => (ws => P.every(t => ws.some(w => ayni(w, t))))(norm(p).split(' ')));
// Yazılan çeşidin adı satırlarda yoksa ("eker süzme yoğurt") türü ile çeşidi ayır. Yalnız burada sayılan, unla ya da katkıyla
// ilgisi olmayan çeşitler ayrılır; başka her sözcük ("bisküvili", "panelenmiş", "çıtır") kırmızı kalır. Sonuç hiçbir zaman yeşil olmaz.
const YAG = 'tam yarim yagli yagsiz az light laktozsuz klasik sade dogal organik inek keci koyun manda koy', MEYVE = 'visne seftali kayisi portakal elma nar uzum ananas greyfurt karadut cilek mandalina';
const CESITLER = {
  peynir: YAG + ' beyaz kasar tulum hellim cheddar mozzarella cecil orgu dil ezine tost taze eski olgun suzme dilimli rendelenmis rende blok kahvaltilik tuzlu tuzsuz krem ucgen burgu',
  yogurt: YAG + ' suzme kaymakli kaymaksiz homojenize tava ev', sut: YAG + ' uht gunluk pastorize', ayran: YAG + ' yayik tuzlu tuzsuz', kefir: YAG, lor: YAG + ' taze tuzlu tuzsuz',
  tereyagi: YAG + ' tuzlu tuzsuz yayik kahvaltilik', kaymak: YAG + ' taze', labne: YAG + ' taze', margarin: YAG + ' paket kase', bal: YAG + ' cicek cam kestane yayla petek suzme',
  recel: MEYVE + ' incir gul ahududu bogurtlen ayva geleneksel organik', suyu: MEYVE + ' nektari', helva: 'sade kakaolu fistikli antep vanilyali tahin organik', makarna: 'spagetti spaghetti penne rigate rigatoni farfalle linguine tagliatelle fettuccine burgu fusilli fiyonk ince kalin spiral dirsek',
  tursu: 'salatalik kornison biber lahana', salca: 'domates biber aci tatli', zeytin: 'siyah yesil', ketcap: 'aci tatli', seker: 'kup toz kesme beyaz', cay: 'siyah dokme poset demlik bardak suzen rize', kahve: 'cekirdek filtre turk granul espresso',
  maya: 'instant kuru yas toz', cikolata: 'sutlu bitter beyaz', sirke: 'elma uzum', sucuk: 'kangal parmak fermente dilimli', mayonez: 'light', pekmez: 'uzum dut keciboynuzu harnup',
  baharat: 'karabiber kimyon nane kekik sumak zencefil zerdecal tarcin karanfil isot kirmizi pul toz biber yenibahar defne corek otu susam',
  konserve: 'bezelye misir fasulye barbunya nohut bamya garnitur mantar ispanak', ekmek: 'baget tost hamburger sandvic bazlama', balik: 'ton somon hamsi uskumru sardalya levrek cipura alabalik'
};
// türünü yazmadan aranan çeşit: "sek kaşar", "barilla penne", "eker sütlaç"
const CESIT_TUR = {kasar:['peynir'], tulum:['peynir'], hellim:['peynir'], cheddar:['peynir'], mozzarella:['peynir'], cecil:['peynir'], ezine:['peynir'], spagetti:['makarna'], spaghetti:['makarna'], penne:['makarna'], fusilli:['makarna'],
  karabiber:['baharat'], kimyon:['baharat'], nane:['baharat'], kekik:['baharat'], sumak:['baharat'], zerdecal:['baharat'], tarcin:['baharat'], zencefil:['baharat'], isot:['baharat'],
  sutlac:['sutlu', 'tatli'], kazandibi:['sutlu', 'tatli'], keskul:['sutlu', 'tatli'], muhallebi:['sutlu', 'tatli']};
const MIKTAR = /^(?:\d+(?:lt|litre|l|ml|cl|gr|g|gram|kg|li|lu|adet)?|lt|litre|l|ml|cl|gr|g|gram|kg|kilo|adet|li|lu|paket|kutu|sise|pet)$/;
const TAVUK = 'gogus gogsu but baget kanat bonfile pirzola fileto butun kiyma ciger taslik'.split(' ');
const cesitTuru = w => Object.keys(CESIT_TUR).find(k => ayni(k, w));
const meyveAromali = l => l.c === 'aromali-sut' && /\bmeyve/.test(norm(l.t + ' ' + (D.heads[l.h] || '')));   // "MEYVE AROMALI SÜT": çikolatalısı değil
const cesidi = (tur, w) => MIKTAR.test(w) || (CESITLER[tur] || '').split(' ').some(x => ayni(x, w));
// {tur: ['yogurt'], cesit: ['suzme']} ya da null. Tür sözcüğü başta da olabilir: "heinz ketçap acı"
const AROMALI = /^(?:cikolatali|kakaolu|vanilyali|karamelli|balli|fistikli|bademli|findikli)$/;
function cesitAyir(P){
  const Q = P.filter(t => !MIKTAR.test(t)), parca = Q.length > 1 && /^(?:tavuk|pilic|hindi)$/.test(Q[0]) && Q.slice(1).every(w => TAVUK.some(x => ayni(x, w)));
  if (parca) return {tur: ['tavuk'], cesit: Q.slice(1)};   // "keskinoğlu tavuk göğsü"
  // "sek çilekli süt" aromalı süttür
  if (Q.length > 1 && Q.some(w => ayni('sut', w)) && Q.every(w => ayni('sut', w) || MEYVELI.test(w) || AROMALI.test(w))) return {tur: ['aromali', 'sut'], cesit: Q.filter(w => !ayni('sut', w)), meyvesiz: Q.some(w => AROMALI.test(w))};
  // "taze kaşar", "dilimli kaşar": çeşidin kendisi türü söylüyor
  const ct = Q.find(w => cesitTuru(w)), kt = ct && CESIT_TUR[cesitTuru(ct)];
  if (kt && Q.every(w => w === ct || kt.some(t => ayni(t, w)) || kt.some(t => cesidi(t, w)))) return {tur: kt, cesit: Q.filter(w => !kt.some(t => ayni(t, w)))};
  const bul = w => Object.keys(CESITLER).find(k => ayni(k, w || '') || (k === 'suyu' && /^nektar/.test(w || ''))), i = Q.map(w => !!bul(w)).lastIndexOf(true), tur = bul(Q[i]), cesit = Q.filter((w, j) => j !== i);
  if (!tur || !P.length || !cesit.every(w => cesidi(tur, w)) || (!cesit.length && Q.length === P.length)) return null;
  return {tur: tur === 'suyu' ? ['meyve', 'suyu'] : [Q[i]], cesit: cesit.length ? cesit : P.filter(t => MIKTAR.test(t))};
}
// Türü hiç yazılmamış çeşit: "coca cola zero", "cappy şeftali", "superfresh brokoli", "schar baget". Yalnız markanın o kategorideki tümünü
// onaylayan satırı varsa ve sözcüklerin hepsi o türün çeşidiyse
const TURSUZ = {'bitkisel-icecek': 'zero light sekersiz kafeinsiz portakal portakalli limon limonlu mandalina mandalinali elma elmali visne visneli karisik tropikal sade klasik', 'meyve-suyu': MEYVE + ' limon karisik tropikal nektari',
  recel: MEYVE + ' incir gul ahududu bogurtlen ayva', baharat: CESITLER.baharat, konserve: 'garnitur bezelye', ekmek: 'baget', 'dondurulmus-sebze': 'brokoli ispanak bezelye misir havuc fasulye bamya kabak karnabahar patlican biber pirasa bruksel lahanasi borulce enginar'};
function tursuz(P, hepsi){
  const Q = P.filter(t => !MIKTAR.test(t)); if (!Q.length) return [];
  const cs = Object.keys(TURSUZ).filter(c => Q.every(w => TURSUZ[c].split(' ').some(x => ayni(x, w))));
  return hepsi.filter(l => cs.includes(l.c) && l.k === 'ok' && KAYNAK(l.s) && !l.y && turGenel(l));
}
// satır markanın bu türdeki tümünü mü sayıyor? "Sütaş Süt", "Danone Yoğurt (ACTİVİA Gluten İÇERİYOR)", "A.O.Ç. … aromalıları da dahil tüm Süt çeşitleri"
const turGenel = l => !!l.g || turunTumu(l) || / tum (?:[a-z]+ )?cesit/.test(' ' + norm(l.t)) || (((l.n || []).length > 0 || /\bicerm[ei]/.test(norm(l.t))) && (T => (s => s.some(w => T.h.some(h => ayni(h, w))) && s.every(w => markaSoz(l.b).includes(w) || BOS.test(w) || T.h.some(h => ayni(h, w))))(norm(sozu(l)).split(' ')))((CAT[l.c] || {}).tur || bosTur));
// "Tamek Sebze ve Bakliyat Konserveleri", "Superfresh (… sebze-meyve ürünleri)": ürün adı değil, türün tümü
const turunTumu = l => (l.c === 'konserve' || l.c === 'dondurulmus-sebze') && kendi(l).filter(w => !DOLGU2.test(w)).every(w => /^(?:sebze|bakliyat|konserve|meyve|dondurulmus|sossuz|islenmemis|patates)/.test(w));
// tek sözle bütün ürünleri onaylanan markanın adı ayrıca yazılmayan sade süt ürünleri: "Sek’in tüm ürünleri" → "sek labne"
const SUT_TUR = ['sut', 'ayran', 'yogurt', 'kefir', 'peynir', 'lor', 'labne', 'kaymak', 'krema', 'tereyagi'];
// Aranan ürünün satırları ve kararı (ilaç dışında). ozel: 'hep' adı yazmıyor ama liste markanın bütün süt ürünlerini onaylıyor · 'kosul' ürün yalnız başlığın şartında geçiyor · 'miras' adı yalnız
// ÇHD'de yazıyor ama iki liste markanın o türdeki tümünü onaylıyor · 'tam' başka ürünleri uyarılı markanın adıyla onaylı ürünü
function urunKarari(b, lines, toks, P, gl){
  const hepsi = (LBY[b] || []).filter(l => l.d === st.dom && l.k !== 'note' && !haricMi(l, toks));
  // "sos" arandı: sade sos varsa çikolata sosu sayılmaz. "ali kasap sucuk": SUCUK başlığındaki "Tire Şiş Köfte" başka üründür
  // (un karışımları değil: "Ekmek Karışımı" da undur)
  const baskaAd = l => { const T = (CAT[l.c] || {}).tur || bosTur; return !T.h.includes('un') && bag(l, P).dis.length > 0 && kendi(l).some(w => turMu(w) && !T.q.concat(T.h, T.a, P).some(t => ayni(t, w))); };
  const ust = ls => { const d2 = ls.filter(l => bag(l, P).d === 2), r = d2.length ? d2 : ls; return ['ist', 'ank'].every(s => r.some(l => l.s === s && !bag(l, P).dis.length)) ? r.filter(l => !baskaAd(l)) : r; };
  // "yayla kefir" ↔ "Yayla Peynir, Yoğurt … Kefir Mayaları": satır mayayı yazıyor, kefiri değil
  const mayasi = l => ((CAT[l.c] || {}).tur || bosTur).h.includes('maya') && !!(bag(l, P) || {}).baska;
  const S = hepsi.filter(l => l.k === 'ok' && bag(l, P) && !mayasi(l));
  // çeşidi yazmayan ama markanın o türdeki tümünü onaylayan satırlar: "sek taze kaşar" ↔ "Sek’in tüm ürünleri". Süt ürününde öteki liste yalnız
  // geniş bir söz yazıyorsa o da sayılır ("dost kaşar": Ankara PEYNİR / "Dost-Ak Gıda", İstanbul SÜTLER / "Dost Süt ürünleri")
  const basDar = (l, a) => l.g === 2 && darMi(l, a.tur.concat(a.cesit, a.tur[0] === 'aromali' && !a.meyvesiz ? ['meyve'] : []));
  const cesitSatir = a => {
    // başlığı türden dar olan marka satırı da çeşidi onaylamaz: "Kurukahveci Mehmet Efendi" (Türk Kahvesi) ↔ "filtre kahve"
    const son = a.tur[a.tur.length - 1], c = hepsi.filter(l => l.k === 'ok' && turGenel(l) && !l.y && KAYNAK(l.s) && !basDar(l, a) && (a.tur.length > 1 || l.c !== 'aromali-sut') && !(a.meyvesiz && meyveAromali(l)) && bag(l, a.tur) && (bag(l, a.tur).d === 2 || a.tur.length > 1)),
      asil = c.filter(l => ((CAT[l.c] || {}).tur || bosTur).h.some(w => ayni(w, son))), r = asil.length ? asil : c;   // "muratbey kaşar": peynir satırları, lor değil
    return r.length && SUT_TUR.some(t => ayni(t, son)) && a.tur.length < 2 ? r.concat(hepsi.filter(l => l.o && l.k === 'ok' && KAYNAK(l.s) && !r.some(x => x.s === l.s || esleri(x).some(e => e.s === l.s && e.c === x.c && turGenel(e))))) : r;
  };
  let core = ust(S.filter(l => KAYNAK(l.s))), chd = ust(S.filter(l => !KAYNAK(l.s))), W = hepsi.filter(l => l.k === 'warn' && bag(l, P)), ozel = '', cesit = [], dayanak = [];
  const R = hepsi.filter(l => l.k === 'read' && (KAT_DIS.has(l.c) ? lines.includes(l) : bag(l, P)));
  if (core.length && core.every(l => bag(l, P).d === 1)) ozel = 'ana';   // "sek çikolata": listede yalnız Sek'in sıcak çikolatası var
  // "eker süt": aromalı sütü ve meyveli yoğurdu ayrı üründür; yalnız tek listede yazıyorsa sade ürünün kararını bozmaz, kartta sözle yazar
  let cesnili = [];
  if (P.length && !P.some(t => /^(meyve|aroma)/.test(t)) && core.every(l => turAramasi(l, P))){
    const c = core.filter(l => l.c === 'aromali-sut' || ((l.st !== 'both' || l.r) && l.c === 'yogurt' && !(l.n || []).length && metni(l).some(w => w.startsWith('meyveli')))), s = core.filter(l => !c.includes(l));
    if (c.length && s.length){ core = s; cesnili = c; }
  }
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
  let hepNot = null, hepTur = '', hepGenel = null;
  if (!W.length && P.length === 1 && core.every(l => l.o && bag(l, P).d === 1)){   // "kay süt": yalnız "Kay Süt ürünlerinin tüm çeşitleri" yazıyor
    const t = SUT_TUR.find(x => ayni(x, P[0])), o = t ? hepsi.filter(l => l.o && l.k === 'ok' && KAYNAK(l.s)) : [], kay = benzersiz(o.map(l => l.s));
    if (o.length){   // öteki liste susuyorsa o türün "bütün markalar serbest" notuna bakılır; şartlı not varsa o geçerlidir
      if (kay.length < 2) hepNot = (CATL[t] || []).filter(n => n.k === 'note' && n.af && KAYNAK(n.s) && n.s !== kay[0]).sort((a, b) => b.af - a.af)[0] || null;
      core = o; ozel = 'hep'; hepTur = t; hepGenel = o.find(l => genelSoz(l, t)) || null; ik = new Set(kay.length > 1 || hepNot ? o.map(l => l.i) : []);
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
      const tumu = m => m.k === 'ok' && KAYNAK(m.s) && m.g && (m.g === 2 || (T(m).h.length && kendi(m).every(w => turu(m, w) || DOLGU2.test(w) || /^(?:disinda\w*|haric\w*|olmayan\w*)$/.test(w))));
      // aranan tür satırın türü değilse ("tire süt sucuk" ↔ DÖNER, "çelikler tahin" ↔ HELVA) onay da değildir
      core = hepsi.filter(m => tumu(m) && P.every(t => !turMu(t) || kapsami(m).some(k => ayni(k, t))) && chd.some(z => z.c === m.c && (P.some(t => T(m).h.some(h => ayni(h, t))) || kendi(z).some(w => kapsami(m).some(k => ayni(k, w))))));
      if (core.length){
        const kw = core.flatMap(m => basligi(m)[1]).filter(w => w.length > 3 && !core.some(m => turu(m, w)));
        ozel = chd.some(z => kendi(z).concat(basligi(z)[0]).some(w => kw.some(k => ayni(k, w)))) ? 'kosul' : 'miras';
        if (ozel === 'miras') cesit = P.filter(t => !core.some(m => bag(m, [t])));   // adını yalnız üçüncü liste yazıyor: rengi iyileştirmez
      }
    }
    ik = new Set(core.filter(l => l.st === 'both').map(l => l.i));
    if (!core.length && !W.length && !R.length){   // çeşidi yalnız üçüncü liste yazıyorsa da ("bağdat karabiber")
      const a = cesitAyir(P);
      if (a){
        core = cesitSatir(a); ik = ikiListede(core, a.tur, true); cesit = a.cesit;
        core.forEach(l => { const es = esleri(l); if (es.length && es.every(e => basDar(e, a))) ik.delete(l.i); });
        // "Dost-Ak Gıda" (PEYNİR) ← "Dost Süt ürünleri" (SÜTLER): geniş söz satırın altında dayanak olarak görünür, ayrı başlık açmaz
        core.forEach(o => { if (o.o && core.some(l => !l.o && ik.has(l.i) && l.s !== o.s)) ik.add(o.i); });
        dayanak = core.filter(o => o.o && core.some(l => !l.o && ik.has(l.i) && (l.p || []).includes(o.i)) && !core.some(l => !l.o && l.c === o.c));
        core = core.filter(l => !dayanak.includes(l));
      }
      if (!core.length){ core = tursuz(P, hepsi); ik = new Set(core.filter(l => l.st === 'both').map(l => l.i)); cesit = P; }
      if (core.length) ozel = 'cesit';
      else {   // "Schar (Tüm ürünleri)" GLUTENSİZ UN başlığında: yalnız glutensiz ürün yapan firma. Öteki liste ürünü yazmıyor. PEYNİR
        // başlığındaki "Tarım Kredi Birliği tüm ürünleri" öyle değildir: makarnası buğdaylıdır
        core = hepsi.filter(l => l.k === 'ok' && KAYNAK(l.s) && l.g === 2 && / tum urunleri /.test(' ' + norm(l.t) + ' '));
        if (core.some(l => l.c === 'un') && !P.some(t => /^(?:bugday|arpa|cavdar|irmik|siyez|kuskus)/.test(t))){ ozel = 'tumu'; ik = new Set(); } else core = [];
      }
    }
  }
  // bir liste çeşidi başlığında yazıyor (Ankara, Türk Kahvesi: "Kurukahveci Mehmet Efendi"), öteki markanın bütün kahvelerini onaylıyor:
  // ikisi de açık onaydır
  if (!ozel && core.length && benzersiz(core.map(l => l.s)).length === 1 && !core.some(l => ik.has(l.i))){
    const a = cesitAyir(P), o = a && a.cesit.length ? cesitSatir(a).filter(l => l.s !== core[0].s && l.g === 2) : [];
    if (o.length && core.every(l => l.g === 2)){ core = core.concat(o); ik = new Set(core.map(l => l.i)); }
  }
  // yeşil satırın karşı listedeki eşi de görünsün: iki listenin metni yan yana okunur, eşteki şart gözden kaçmaz
  if (ozel !== 'hep') core.slice().forEach(l => {
    // "sek yarım yağlı süt": dayanak "Sek’in tüm ürünleri"dir, "Sek Laktozlu Süt" değil
    if (!ik.has(l.i) || (ozel === 'cesit' && (l.o || dayanak.some(o => o.s !== l.s)))) return;
    const es = esleri(l).filter(e => e.c === l.c);
    if (!es.length || es.some(e => core.includes(e))) return;
    const e = es.find(x => bag(x, P)) || es.find(turGenel) || es[0];
    core.push(e); ik.add(e.i);
  });
  if (!ozel && ik.size && core.some(l => l.x && ik.has(l.i) && !cel(l))) ozel = 'tam';
  let goster = core.concat(core.length || W.length || R.length || chd.length ? chd : [], W, R), v = '';
  if (!goster.length){ goster = lines.filter(l => l.k !== 'read'); v = 'yok'; if (!goster.length) goster = lines; }
  return {goster, v, ozel, ara: {ik, gl, genel, P, cel, cesit, dayanak, cesnili, hepNot, hepTur, hepGenel}};
}
// adı, başka bir markanın satırında hariç tutulan ürün olarak yazan marka: {activia: [Danone satırı]}
function haricBaska(b){
  if (!D._hb){ D._hb = new Map(); const ad = new Map(Object.entries(BNORM).map(([k, n]) => [n, k]));
    LN.forEach(l => { if (l.n && KAYNAK(l.s)) l.n.forEach(p => { const k = ad.get(norm(p)); if (k && k !== l.b) D._hb.set(k, (D._hb.get(k) || []).concat(l)); }); }); }
  return D._hb.get(b) || [];
}
// kartın kararı: önce bütün satırlardan "aranan ürün hariç mi", sonra ürünün satırları, sonra kategori kategori durum
function karar(b, lines, toks){
  toks = toks || [];
  const hb = lines.length && lines[0].d !== 'ilac' ? haricBaska(b).filter(l => haricMi(l, toks)) : [];
  if (hb.length) lines = hb.concat(lines);   // "activia": İstanbul "Danone Yoğurt (ACTİVİA Gluten İÇERİYOR)" diyor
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
  const st1 = new Map([...byC].map(([c, ls]) => { const s = durum(ls, hk ? toks : null, v0 ? null : ara); return [c, s === 'both' && ['kosul', 'cesit', 'miras', 'hep'].includes(ozel) ? 'sart' : s === 'both' && ozel === 'ana' ? 'yz' : s]; })), sts = [...st1.values()];
  const v = v0 || verdictFor(sts, okuVar(goster));
  return {byC, goster, st1, sts, hk, ara, ozel, v: hk === 'cf' && v === 'haric' ? 'cf' : v};
}
// kısa satırlar için tek etiket: kartın kararıyla aynı kuraldan
function markaDurumu(b, lines, toks){
  const {sts, v} = karar(b, lines, toks);
  return {ok:'both', karisik:'mixed', rd:'read', bilgi:'chd', no:'warn', sart: sts.length === 1 ? sts[0] === 'both' ? 'sart' : sts[0] : 'sart', one: sts.includes('ist') && sts.includes('ank') ? 'part' : sts.includes('ank') ? 'ank' : 'ist'}[v] || v;
}
// marka öteki listede ne ile geçiyor? Aynı türde başka ürünü varsa o yazar ("İstanbul bu türde yalnız şunu yazıyor: “Glutensiz Ada 216 Ekmeği”."),
// yoksa öteki türleri ("İstanbul bu markadan yalnız Peynir yazıyor."); hiç geçmiyorsa boş. turler: ekrandaki kategoriler
function otekindeNe(b, s, turler){
  const K = CAT[turler[0]] || {}, uzak = c => +(CAT[c].f !== K.f);   // önce yakın türler: tereyağına bakana peynir, çikolata sosundan önce
  const buTur = (LBY[b] || []).filter(l => l.s === s && turler.includes(l.c));
  // öteki liste bu türde markayı yazıyor ama onaylamıyor: Elit çikolata, Ankara "etiketine dikkat edin"
  if (buTur.some(l => l.k === 'read') && !buTur.some(l => l.k === 'ok')) return ' ' + SRCN[s] + ' bu türde markayı onaylamıyor, “etiketini okuyun” diyor.';
  const hepsi = (LBY[b] || []).filter(l => l.s === s && l.k === 'ok' && l.d === K.d), kisa = t => t.length > 70 ? t.slice(0, 68).replace(/\s+\S*$/, '') + ' …' : t;
  // satırda yalnız markanın adı varsa türü başlık söyler: Alpro (BADEM SÜTÜ)
  const ayni = benzersiz(hepsi.filter(l => turler.includes(l.c)).map(l => '“' + kisa(l.t.trim()) + '”' + (l.g === 2 ? ' (' + String(D.heads[l.h] || '').split(/[(:]/)[0].trim() + ')' : '')));
  if (ayni.length) return ' ' + SRCN[s] + ' bu türde yalnız ' + (ayni.length > 1 ? 'şunları' : 'şunu') + ' yazıyor: ' + esc(ayni.slice(0, 2).join(', ')) + (ayni.length > 2 ? ' ve ' + (ayni.length - 2) + ' satır daha' : '') + '.';
  const cs = benzersiz(hepsi.map(l => l.c)).sort((x, y) => uzak(x) - uzak(y) || CATL[y].length - CATL[x].length);
  if (!cs.length) return '';
  const ad = cs.slice(0, 3).map(c => esc(CAT[c].n.split(' (')[0])).join(', ') + (cs.length > 3 ? ' ve ' + (cs.length - 3) + ' tür daha' : '');
  return ' ' + SRCN[s] + ' bu markadan ' + (cs.length > 1 ? 'yalnız şunları yazıyor: <strong>' + ad + '</strong>.' : 'yalnız <strong>' + ad + '</strong> yazıyor.');
}
// iki ayrı ad aynı marka sayılıyorsa ("Good Cops" = Hünnap) ve satırda markanın adı geçmiyorsa nedeni yazar
const markaNotu = (b, ls) => (n => n && ls.some(l => KAYNAK(l.s) && l.k === 'ok' && !(' ' + norm(l.t) + ' ').includes(' ' + BNORM[b] + ' ')) ? '<p class="xc">' + esc(n) + '</p>' : '')((D.marka_not || {})[b]);
// "Sek, Eker, Kido, Nestle Nesquik … sütler serbest" her markanın kartında aynı metinle durur; işaret yalnız o markanındır
const cokMarka = (b, ls) => ls.some(l => KAYNAK(l.s) && l.k === 'ok' && (CATL[l.c] || []).some(o => o.b !== b && o.s === l.s && o.t === l.t)) ? '<p class="xc">Bir satırda birden çok marka yazıyor; işaret yalnız ' + esc(BN[b] || b) + ' içindir.</p>' : '';
const katAd = cs => { const a = cs.map(c => esc(CAT[c].n.split(' (')[0])); return a.length > 3 ? a.slice(0, 3).join(', ') + ' …' : a.join(', '); };
const benzersiz = a => [...new Set(a)];
// aranan sözcükler kullanıcının yazdığı harflerle: "çikolata" (sadeleştirilmiş "cikolata" değil)
const yazildigi = ts => { const ham = (st.q || '').toLocaleLowerCase('tr').split(/[\s,.;:()]+/); return ts.map(t => ham.find(w => norm(w) === t) || t.replace(/^[a-z0-9]+$/, x => { const k = Object.keys(GOSTER).find(y => x.startsWith(y)); return k ? GOSTER[k] + x.slice(k.length) : x; })).join(' '); };
const GOSTER = {keciboynuz: 'keçiboynuz', tereyagi: 'tereyağı', icetea: 'soğuk çay', surprise: 'sürpriz', ketcap: 'ketçap'};   // tek yazıma çevrilen sözcükler (bitisik)
// şart ekranda nasıl işaretli? (altı çizili koşul, kırmızı uyarı; işaretlenemeyen söz varsa satırın kendisi)
const sartYeri = ls => { const h = ls.map(l => decorate(l.t) + decorate(D.heads[l.h])).join(''); return /class="cond"/.test(h) ? 'altı çizili ifadeleri' : /class="neg"/.test(h) ? 'kırmızı ifadeleri' : 'satırı dikkatle'; };
function brandCard(b, lines, toks, full){
  const {byC, goster, st1, sts, hk, ara, ozel, v} = karar(b, lines, toks);   // goster: karttaki bütün satırlar
  const ilac = !!lines.length && lines[0].d === 'ilac', ik = ara && v !== 'yok' ? ara.ik : undefined, iki = l => ik ? ik.has(l.i) : l.st === 'both';
  const order = {haric:-3, cf:-2, dk:-1, both:0, sart:0, gz:0, yz:0, mixed:1, part:2, ist:3, ank:3, read:4, chd:5, warn:6};
  const isCond = l => l.k === 'ok' && sartVar(l, ara) && KAYNAK(l.s);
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
  // onayı satırın metni değil başlığı daraltıyorsa: "Kurukahveci Mehmet Efendi" (Türk Kahvesi)
  const basD = c => { const ls = okL.filter(l => l.c === c && ara && ara.P.length && darMi(l, ara.P)); return ls.length && ls.every(l => l.g === 2) ? benzersiz(ls.map(l => SRCN[l.s] + ' markayı yalnız <strong>' + esc(String(D.heads[l.h] || '').split(/[(:]/)[0].trim()) + '</strong> başlığında yazıyor')) : []; };
  const altC = [...condC].filter(c => okL.some(l => l.c === c && l.w && !l.q && !l.r && !l.z)), notC = [...condC].filter(c => !altC.includes(c) && okL.some(l => l.c === c && l.q)),
    esC = [...condC].filter(c => !altC.includes(c) && okL.some(l => l.c === c && l.r && !l.f && !genelEs(l).length)),
    genelC = okL.filter(l => iki(l) && condC.has(l.c)).reduce((m, l) => { const e = genelEs(l)[0]; if (e) m.set(e, (m.get(e) || new Set()).add(l.c === 'yogurt' && metni(l).some(w => w.startsWith('meyveli')) ? 'Meyveli yoğurt' : esc(CAT[l.c].n.split(' (')[0]))); return m; }, new Map()),
    // onay öteki derneğin bütün markalar için yazdığı şartlı nottan geliyor ("Üzeri okunmak suretiyle tüm sütler serbest"); not şartsızsa
    // şart o derneğin bu marka için ayrıca "etiketini okuyun" demesidir (Sana, Becel)
    serC = benzersiz(okL.filter(l => l.f && l.w && iki(l)).map(l => SRCN[(LN[l.f] || {}).s] + ', <strong>' + esc(CAT[l.c].n.split(' (')[0]) + '</strong> için markanın adını yazmıyor ama ' +
      ((LN[l.f] || {}).af === 1 ? '“tüm markalar serbest” diyor.' : 'bütün markaları şartlı serbest sayıyor: alttaki notu okuyun.')));
  const sart = [ozel === 'kosul' ? 'Listenin başlığında bu ürün için şart var: altı çizili ifadeyi okuyun.' : '',
    gzC.length ? katAd(gzC) + ': yalnız paketinde <strong>“glutensiz”</strong> yazan çeşidi.' : '',
    ozel === 'ana' && yzC.length ? 'Listede yalnız <strong>' + katAd(yzC) + '</strong> yazıyor.' :
    yzC.length && yzC.every(c => basD(c).length) ? yzC.map(c => esc(CAT[c].n.split(' (')[0]) + ': ' + basD(c).join('; ')).join('. ') + '.' :
    yzC.length ? katAd(yzC) + ': yalnız aşağıda <strong>adı yazan</strong> ürünler' + (yzC.some(c => okL.some(l => l.c === c && (l.y || D.unlu.includes(ara.P[0])))) ? '; markanın öteki ürünleri buğdaylı olabilir.' : '.') : '',
    altC.length && ozel !== 'kosul' ? 'Şart var (' + katAd(altC) + '): ' + sartYeri(okL.filter(l => altC.includes(l.c) && l.w)) + ' okuyun.' : '',
    esC.length ? katAd(esC) + ': öteki listenin satırındaki şartı da okuyun.' : '',
    ...[...genelC].map(([e, ad]) => SRCN[e.s] + (ara && ara.P.length ? ' bu ürünü adıyla yazmıyor' : (ad.size > 1 ? ' şunları' : ' şunu') + ' adıyla yazmıyor: <strong>' + [...ad].slice(0, 3).join(', ') + (ad.size > 3 ? ' …' : '') + '</strong>') + '; onayı “' + esc(sozu(e)) + '” sözünden geliyor: ' + (e.w ? 'o satırdaki şartı da okuyun.' : 'paketi okuyarak alın.')),
    notC.length ? katAd(notC) + ': dernek bütün markalar için uyarı yazmış; alttaki notu okuyun.' : ''].concat(serC).filter(Boolean).join(' ');
  // yalnız marka ya da tür arandı ama onaylar belirli ürünlere
  const yalnizUrun = !!ara && ara.genel && !okL.some(l => (l.g && !(l.g === 2 && darMi(l, ara.P))) || l.o || esleri(l).some(e => e.o) || / (tum|butun|cesit\w*) /.test(' ' + norm(l.t) + ' '));
  const cesSoz = benzersiz(((ara || {}).cesnili || []).map(l => (l.c === 'yogurt' ? 'Meyveli yoğurdu' : meyveAromali(l) ? 'Meyve aromalı sütü' : 'Aromalı sütü') + ' ayrı: ' + (l.st === 'both' ? l.r || l.w ? 'iki listede, şartlı.' : 'iki listede.' : 'yalnız ' + SRCN[l.s] + ' listesinde.'))).join(' ');
  // yeşil sayılan satır aranan ürünün yanında başka ürün de sayıyorsa ("Mader Mısır Bulguru Unu ve İrmiği") onay yalnız aranana
  const kismi = l => l.st === 'part' && !l.g && !l.o, baskaEs = l => ik && l.st === 'both' ? esleri(l).filter(e => e.c !== l.c && !ik.has(e.i)) : [];   // eşi başka başlıkta: satırı kartta ayrıca gösterilir
  const kismen = !!ara && okL.some(l => iki(l) && (kismi(l) || (x => x.length && x.every(kismi))(baskaEs(l)))) ? 'Yalnız aradığınız ürün: aynı satırdaki ötekiler iki listede değil.' : '';
  // "Sek’in tüm ürünleri", "Dost Süt ürünleri": markanın bütün sade süt ürünlerini onaylayan liste; o zaman "öteki ürünleri listede yok" denmez
  const hep = benzersiz((LBY[b] || []).filter(l => l.o && l.k === 'ok' && KAYNAK(l.s)).map(l => l.s)), hepsi = 'İki liste de markanın <strong>bütün süt ürünlerini</strong> onaylıyor.',
    otekiler = hep.length ? 'öteki süt ürünlerini yalnız ' + SRCN[hep[0]] + ' onaylıyor.' : 'markanın öteki ürünleri listede yok.';
  const okuT = oku.length ? (oku.length > 1 ? 'İki liste de' : oku[0] + ' listesi') + ' bu marka için ayrıca “etiketini okuyun” diyor.' : '';
  // onay öteki derneğin "tüm markalar serbesttir" notundan geliyorsa markanın adı orada aranmasın
  const notlu = benzersiz(okL.filter(l => l.f && !l.w && iki(l)).map(l => SRCN[(LN[l.f] || {}).s] + ', <strong>' + esc(CAT[l.c].n) + '</strong> için “tüm markalar serbest” diyor'));
  if (v === 'ok'){ title = 'İki listede de var'; sub = ilac ? 'Kutudaki adı, biçimi (tablet, şurup…) ve dozu satırla karşılaştırın.'
    : ozel === 'tam' ? 'Markanın <strong>bazı ürünleri glutenli</strong>: yalnız bu adı taşıyan ürünü alın.'
    : yalnizUrun ? 'Yalnız aşağıda yazan ürünleri; ' + (ara.P.length ? 'markanın bu türde başka ürünü listede yok.' : otekiler)
    : ara && ara.genel && !ara.P.length && hep.length > 1 ? hepsi
    : ara && ara.genel && !ara.P.length && nb ? 'Yalnız ' + (nb > 3 ? '<strong>' + nb + ' tür</strong>' : '<strong>' + katAd([...st1].filter(x => x[1] === 'both').map(x => x[0])) + '</strong>') + ' için; ' + otekiler
    : nb > 1 ? nb + ' kategoride' : '';
    if (notlu.length) sub = (sub ? sub + ' ' : '') + notlu.join('; ') + '; markanın adını ayrıca yazmıyor.'; }
  else if (v === 'sart'){ const kos = benzersiz(sts.filter(s => s !== 'both' && s !== 'read' && s !== 'chd'));
    const tamC = [...st1].filter(x => x[1] === 'both').map(x => x[0]);   // "polonez": pastırması yalnız glutensiz çeşidiyle, sucuğu ve salamı şartsız iki listede
    title = !oku.length && !tamC.length && kos.length === 1 && kos[0] === 'gz' ? 'İki listede: yalnız “glutensiz” çeşidi' : !oku.length && !tamC.length && kos.length === 1 && kos[0] === 'yz' ? 'İki listede: yalnız adı yazan ürün' : 'İki listede, şartlı';
    sub = [sart, okuT, ara && ara.genel && !ara.P.length && !yzC.length && !oku.length ? hep.length > 1 ? hepsi : hep.length ? otekiler[0].toUpperCase().replace('O', 'Ö') + otekiler.slice(1) : tamC.length ? katAd(tamC) + ': <strong>iki listede de var</strong>. Başka ürünü listede yok.' : 'Öteki ürünleri listede yok.' : ''].filter(Boolean).join(' '); }
  else if (v === 'karisik'){ title = 'Karışık: ürünün satırına bakın'; const ad = benzersiz(ikiL.map(l => esc(l.t.replace(/[\s.,;]+$/, ''))));
    sub = !pBoth ? 'Satırdaki ürünlerin <strong>bir kısmı</strong> iki listede: iki listenin metnini karşılaştırın.' + (sart || okuT ? '<br>' + [sart, okuT].filter(Boolean).join(' ') : '') :
      '<strong>' + pBoth + ' ürün iki listede</strong>' + (ad.length < 3 && ad.join('').length < 90 ? ' (' + ad.join(', ') + ')' : '') + (pOne ? ', ' + pOne + ' ürün yalnız tek listede.' : '; öteki listenin satırı daha çok ürünü kapsıyor.') + (sart || okuT ? '<br>' + [sart, okuT].filter(Boolean).join(' ') : ''); }
  else if (v === 'dk'){ title = 'Dikkat: bazı ürünleri glutenli'; sub = 'Kırmızı işaretli satırlardaki ürünleri almayın.' + (!okL.length ? ' Diğerlerinin etiketini okuyun.' : pBoth ? ' ' + pBoth + ' ürünü iki listede onaylı' + (pOne ? ', ' + pOne + ' ürünü tek listede' : '') + '.' : pOne ? ' ' + pOne + ' ürünü tek listede onaylı.' : ''); }
  else if (v === 'part'){ title = okL.length > 1 ? 'Marka iki listede, bu ürünler tek listede' : 'Marka iki listede, bu ürün tek listede'; sub = 'Paketi inceleyerek alın' + (benzersiz(okL.map(l => l.s)).length > 1 ? '; iki listenin metni aşağıda.' : '.') + (sart ? ' ' + sart : '') + (okuT ? ' ' + okuT : ''); }
  else if (v === 'one'){ const only = sts.includes('ist') && !sts.includes('ank') ? 'İstanbul' : (sts.includes('ank') && !sts.includes('ist') ? 'Ankara' : 'tek'); const ne = ilac || only === 'tek' ? '' : otekindeNe(b, only === 'İstanbul' ? 'ank' : 'ist', [...byC.keys()]); title = only === 'tek' ? 'Her ürünü yalnız tek listede' : 'Yalnızca ' + only + ' listesinde';
    sub = '<span class="k">Paketi inceleyerek</span> alın.' + (only === 'tek' ? ' Hangi ürün hangi listede, aşağıda yazıyor.' : ne) + (sart ? ' ' + sart : '') +
      (/etiketini okuyun/.test(ne) ? (oku.length > 1 ? ' ' + only + ' da ayrıca “etiketini okuyun” diyor.' : '') : okuT ? ' ' + okuT : ''); }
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
  if (ozel === 'hep'){
    const kay = benzersiz(okL.filter(l => l.o).map(l => l.s)), n = ara.hepNot, ad = '“' + esc(yazildigi(ara.P)) + '” ayrıca yazmıyor';
    sub = (v === 'one' ? '<span class="k">Paketi inceleyerek</span> alın. ' : '') + ad + (kay.length > 1 ? '; iki liste de markanın <strong>bütün süt ürünlerini</strong> onaylıyor.' : '; ' + SRCN[kay[0]] + ' markanın <strong>bütün süt ürünlerini</strong> onaylıyor' +
      (n ? ', ' + SRCN[n.s] + ' <strong>' + esc(CAT[ara.hepTur].n) + '</strong> için “' + esc(n.t.replace(/^\(|\)$/g, '')) + '” diyor.' : ', ' + SRCN[kay[0] === 'ist' ? 'ank' : 'ist'] + ' bu markanın o ürününü yazmıyor.')) + (ara.hepGenel && v !== 'one' ? (kay.length > 1 ? ' Bu söz <strong>' : kay[0] === 'ist' ? ' İstanbul’un sözü <strong>' : ' Ankara’nın sözü <strong>') + esc(CAT[ara.hepGenel.c].n) + '</strong> başlığında yazıyor: paketi okuyarak alın.' : v !== 'one' ? ' Paketi okuyarak alın.' : '') + (altC.length ? ' ' + sart : '') + (okuT ? ' ' + okuT : '');
  }
  else if ((ozel === 'cesit' || ozel === 'miras') && ['sart', 'karisik', 'part', 'one'].includes(v) && !(ozel === 'cesit' && gzC.length && okL.every(l => gzC.includes(l.c)))){
    const okT = okL.concat(ara.dayanak || []), kim = ['ist', 'ank'].filter(s => okT.some(l => l.s === s)).map(s => SRCN[s]);
    title = 'Çeşidin adı listede yazmıyor';
    // "Koska … Organik": onay markanın bütün reçellerine değil, yalnız organik olanlara
    const kisit = kim.map(k => okT.filter(l => SRCN[l.s] === k).map(l => norm(l.t).split(' ').filter(w => KISIT.test(w)))).map(x => x.length && x.every(y => y.length) ? x.flat() : null), ortak = kisit.every(Boolean) && kisit.length ? [...new Set(kisit[0])].filter(w => kisit.every(x => x.includes(w))) : [];
    // iki liste başka türleri sayıyorsa ayrı ayrı: "İstanbul bu markanın bütün süt, Ankara Peynir ürünlerini …"
    const turler = kim.map(k => okT.every(l => SRCN[l.s] !== k || (l.o && okT.some(x => !x.o) && !okT.some(x => !x.o && x.c === l.c))) ? 'bütün süt' : katAd([...byC.keys()].filter(c => okL.some(l => l.c === c && SRCN[l.s] === k)))), bir = turler.every(t => t === turler[0]);
    sub = (ara.cesit.length ? '“' + esc(yazildigi(ara.cesit)) + '” satırlarda yok; ' : 'İki listede bu adla yazılı değil; ') +
      (bir ? vele(kim) + ' bu markanın ' + (ortak.length ? 'yalnız <strong>' + ortak.join(', ') + '</strong> ' : '') + '<strong>' + (okL.every(l => l.z) ? 'glutensiz ' : '') + turler[0] + '</strong>' : kim[0] + ' bu markanın <strong>' + turler[0] + '</strong>, ' + kim[1] + ' <strong>' + turler[1] + '</strong>') +
      ' ürünlerini ' + (ortak.length ? '' : 'çeşit ayırmadan ') + 'onaylıyor' + (v === 'one' && kim.length === 1 ? '; ' + SRCN[okL[0].s === 'ist' ? 'ank' : 'ist'] + ' listesinde bu onay yok' : '') + '.' + (/paketi okuyarak alın/.test(sart) ? '' : ' Paketi okuyarak alın.') + (sart ? ' ' + sart : '');
  }
  else if (ozel === 'tumu'){
    const l = okL[0], o = l.s === 'ist' ? 'ank' : 'ist';
    sub = SRCN[l.s] + ' “' + esc(l.t.replace(/[\s.]+$/, '')) + '” diyerek <strong>markanın bütün ürünlerini</strong> onaylıyor; ' + SRCN[o] + ' “' + esc(yazildigi(ara.P)) + '” yazmıyor. <span class="k">Paketi inceleyerek</span> alın.';
  }
  if (v === 'one' && ilac){
    const oteki = ara ? okL0(LBY[b] || []).filter(x => x.d === 'ilac' && !okL.some(o => o.s === x.s) && okL.some(o => ayniAd(x, o) || ayniAd(o, x))) : [];
    sub = oteki.length ? SRCN[oteki[0].s] + ' listesinde yalnız şu yazıyor: <strong>' + esc(benzersiz(oteki.map(x => x.t)).slice(0, 2).join(', ')) + '</strong>. Aradığınız biçimi eczacınıza sorun.'
      : (x => x ? SRCN[x.s] + ' bu adı yalnız <strong>' + esc(CAT[x.c].n) + '</strong> arasında yazıyor.' : 'Diğer listede adı geçmiyor.')((LBY[b] || []).find(x => x.k === 'ok' && x.d !== 'ilac' && KAYNAK(x.s) && !okL.some(o => o.s === x.s))) + ' Kutudaki <strong>üretici firmayı</strong> aşağıdaki listeyle karşılaştırın.';
  }
  // "abilify": iki listede yalnız solüsyonu var, tableti de satılıyor; adıyla arayana "iki listede" demek yetmez
  let v2 = v;
  if (v === 'ok' && ilac){
    const tek = tekBicim(b, okL, toks);
    if (tek){ v2 = 'sart'; title = 'Yalnız bir biçimi iki listede'; sub = 'Onay şu biçim için: <strong>' + esc(tek) + '</strong>. Öteki biçimleri iki listede yazmıyor; eczacınıza sorun.'; }
  }
  const ekle = (a, b) => a && b ? a + (/[.:!?]$/.test(a.replace(/<[^>]+>/g, '')) ? ' ' : '. ') + b : a || b;   // "2 kategoride. Yalnız aradığınız ürün: …"
  if (['ok', 'sart'].includes(v) && !['cesit', 'miras'].includes(ozel)) sub = ekle(sub, kismen);
  if (['ok', 'sart', 'karisik', 'part', 'one'].includes(v)) sub = ekle(sub, cesSoz);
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
    ls.forEach(l => {
      if (!(ik ? ik.has(l.i) : l.st === 'both') || !KAYNAK(l.s)) return;
      const es = esleri(l).filter(e => e.b === b && e.c !== c), ekle = e => { if (!shown.has(e.i)) { shown.add(e.i); extra.push(e); } };
      // aynı başlıkta eşi olan satıra başka başlıkta yalnız markayı yazan satır eklenmez: "Mehmet Efendi" KAKAO ↔ KAHVE
      es.filter(e => (!P.length || bag(e, P)) && !(e.g === 2 && esleri(l).some(x => x.c === c))).forEach(ekle);
      if (es.length && !esleri(l).some(e => shown.has(e.i))) ekle(es[0]);   // yeşil satırın dayanağı ekranda olsun: "İçim Labne" ↔ "İçim Süt Ürünleri"
    });
    const notes = (CATL[c] || []).filter(n => n.k === 'note' && KAYNAK(n.s) && (n.nb ? n.nb === b && n.t.length > 40 : n.af || /serbest|kosulu|olmamas|okunmal|okuyunuz|kullanilmamal|haric|dikkat|gluten icer/.test(katla(n.t)))).slice(0, 3);
    const nskip = notes.map(n => norm(n.t)).filter(x => x.length > 20);  // aynı not başlıkta da geçiyorsa bir kez göster
    rows += '<div class="crow"><div class="chead"><span class="cname">' + esc(CAT[c].n) + '</span>' + chip(s) + '</div><ul class="ls">' +
      ls.map(l => lineRow(l, hrT, nskip, ik)).join('') + extra.map(l => lineRow(l, hrT, nskip, ik && new Set([l.i]))).join('') + '</ul>' +
      (chdHide.length ? '<details class="chd-more"><summary>Çölyak Hastaları listesinde ' + chdHide.length + ' satır daha</summary><ul class="ls">' + chdHide.map(l => lineRow(l, hrT, nskip)).join('') + '</ul></details>' : '') +
      (extra.length ? '<p class="xc">' + (extra.every(e => genelSoz(e, c)) ? 'Bu genel söz diğer listede başka bir başlık altında yazıyor.' : 'Diğer listede bu ürün başka bir başlık altında yer alıyor.') + '</p>' : '') +
      notes.map(n => '<div class="note' + (n.af === 1 ? ' af' : '') + '"><span class="src">' + SRC[n.s] + '</span>' + decorate(n.t) + '</div>').join('') + '</div>';
  });
  const moreBtn = cs.length > limit ? '<button class="more" data-brand="' + esc(b) + '">Tüm kategoriler (' + cs.length + ')</button>' : '';
  return '<article class="card v-' + v + '"><div class="verdict"><span class="dot">' + ic + '</span><div><p class="vt" role="heading" aria-level="2">' + esc(BN[b] || b) + '</p><p class="vs"><b class="k">' + title + '</b>' + (sartli ? '<span class="sart">Şartlı</span>' : '') + (sub ? ' · ' + sub : '') + '</p></div></div>' + repLink(b, v) + '<div class="cats">' + rows + (x => x && '<div class="crow">' + x + '</div>')((ls => markaNotu(b, ls) + cokMarka(b, ls))(cs.slice(0, limit).flatMap(([c]) => byC.get(c)))) + '</div>' + moreBtn + '</article>';
}
// kategorideki markaların durum sayıları; kategori sayfasındaki bölümlerle aynı kuraldan (groupStatus)
function catCounts(c){
  const n = {both:0, gz:0, yz:0, sart:0, mixed:0, part:0, ist:0, ank:0, cf:0, dk:0, chd:0, read:0, warn:0};
  new Set((CATL[c] || []).filter(l => l.b && l.k !== 'note').map(l => l.b)).forEach(b => n[groupStatus(b, c)]++);
  return n;
}
function meter(n){
  const iki = n.both + n.gz, sari = n.yz + n.sart + n.mixed, t = iki + sari + n.part + n.ist + n.ank || 1;
  return '<span class="meter" aria-hidden="true"><i class="a" style="width:' + (iki / t * 100) + '%"></i><i class="b" style="width:' + ((sari + n.part) / t * 100) + '%"></i><i class="c" style="width:' + ((n.ist + n.ank) / t * 100) + '%"></i></span>';
}
function catTile(c){
  const n = catCounts(c.id);
  const iki = n.both + n.gz, sari = n.yz + n.sart + n.mixed, tot = iki + sari + n.part + n.ist + n.ank + n.cf + n.dk;
  const af = (CATL[c.id] || []).find(l => l.k === 'note' && l.af && KAYNAK(l.s));
  if (!tot && af) return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span><span class="s" style="color:var(--' + (af.af === 1 ? 'ok' : 'one') + ');font-weight:700">' + SRCN[af.s] + ': ' + esc(af.t.replace(/[()]/g, '')) + '</span></button>';
  if (!tot) return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span><span class="s chd-s">' + n.chd + ' marka · yalnız Çölyak Hastaları listesinde</span></button>';
  return '<button class="cat" data-cat="' + c.id + '"><span class="n">' + esc(c.n) + '</span>' + meter(n) + '<span class="s">' + iki + ' iki listede · ' + (sari ? sari + ' şartlı ya da karışık · ' : '') + (n.part + n.ist + n.ank) + ' tek listede' + (n.cf + n.dk ? ' · <b style="color:var(--no)">' + (n.cf + n.dk) + ' uyarılı</b>' : '') + '</span></button>';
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
    if (!T.h.length || !bas.length || !tw.every((w, i) => ayni(w, son[i] || '') || (tw.length === 1 && (CESIT_TUR[cesitTuru(son[i] || '')] || [])[0] === w))) return false;   // "torku kaşar" peynirdir
    if (tur === 'kahve' && !bas.includes('cekirdek')) return false;   // Ankara: "çekirdek halde satılıp kendimizin öğüttüğü"
    const oz = bas.filter(w => !cesidi(tur, w));
    if (!oz.length || oz.some(w => (KATKI.test(w) && !LBY[w]) || (soz.has(w) && !MARKA_SOZ.has(w) && w !== 'rama'))) return false;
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
