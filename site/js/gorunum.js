// Glutensiz Kontrol — Görünümler: son aramalar, sekmeler, ana sayfa, renk anahtarı, Değişenler, arama sonuçları, kategori sayfası.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- son aramalar (telefonda saklanır; markette aynı ürüne tekrar bakmak tek dokunuş)
const sonKey = () => st.pick === 'mekan' ? 'gk-son-m' : 'gk-son';
function recentGet(){
  try { const a = JSON.parse(lsGet(sonKey()) || '[]'); return Array.isArray(a) ? a.filter(x => typeof x === 'string').slice(0, 6) : []; } catch (e) { return []; }
}
function recentSave(q){
  q = String(q || '').trim().replace(/\s+/g, ' ');
  const n = norm(q);
  if (q.length < 2 || q.length > 40 || !n || n === st.sonucsuz) return;
  lsSet(sonKey(), JSON.stringify([q].concat(recentGet().filter(x => norm(x) !== n)).slice(0, 6)));
}
function recentRow(){
  const a = recentGet();
  if (!a.length) return '';
  return '<div class="recent"><span class="rl">Son aramalar</span>' + a.map(x => '<button class="sg" data-q="' + esc(x) + '">' + esc(x) + '</button>').join('') +
    '<button class="lnk" data-sonsil="1">temizle</button></div>';
}

// ---- görünümler
function drawTabs(){
  $('#tabs').innerHTML = TABS.map(([id, n]) => '<button class="tab" aria-pressed="' + (st.dom === id) + '" data-dom="' + id + '">' + n + '</button>').join('');
  const ph = st.pick === 'mekan' ? 'Semt, mekân ya da yemek ara…' : 'Marka veya ürün ara…';
  if (qi.placeholder !== ph){ qi.placeholder = ph; qi.setAttribute('aria-label', ph.replace('…', '')); }
}
function legend(){
  const rows = [
    ['v-ok', ICON.ok2, 'İki listede', 'Yeşil — iki listede de', 'Önceliğiniz: hem İstanbul hem Ankara onaylı.'],
    ['v-one', ICON.ok, 'Tek listede', 'Sarı — tek listede, şartlı ya da karışık', 'Yalnızca bir dernek onaylı, onayın şartı var (ör. yalnız “glutensiz” yazan çeşidi) ya da markanın bazı ürünleri tek listede: satırı okuyun, paketi inceleyerek alın.'],
    ['v-no', ICON.no, 'Listede yok', 'Kırmızı — listede yok ya da uyarı var', 'Hiçbir listede yok, açıkça hariç tutulmuş ya da gluten uyarısı var: kuralınıza göre almıyorsunuz.'],
    ['v-bilgi', ICON.info, 'Bilgi', 'Gri — yalnız Çölyak Hastaları listesinde', 'Üçüncü dernek bilgi içindir, rengi değiştirmez. Bu dernek bir ürüne “gluten içerir” diyorsa o ürün yeşil görünmez.']
  ];
  if (KIS()) rows.push(['v-us', ICON.us, 'Bizim listemiz', 'Mavi — bizim listemiz', 'Sizin eklediğiniz ürünler; dernek onayı değil. Kimin, ne zaman eklediği yazılı.']);
  return '<details class="key"' + (st.keyOpen ? ' open' : '') + '><summary><span class="kg">' +
    rows.map(r => '<span class="kc ' + r[0] + '"><span class="dot" aria-hidden="true">' + r[1] + '</span>' + r[2] + '</span>').join('') +
    '</span><span class="kq">Renkler ne anlama geliyor?' + ICON.down + '</span></summary>' +
    '<div class="legend">' + rows.map(r => '<div class="lg ' + r[0] + '"><span class="dot" aria-hidden="true">' + r[1] + '</span><div><b>' + r[3] + '</b><span>' + r[4] + '</span></div></div>').join('') + '</div></details>';
}
// ---- değişiklikler: her gün için {date, added, removed, changed?}; changed: metni (e eski, t yeni), kategorisi (ec eski, c yeni) ya da
// türü (ek eski, k yeni) değişen satır. k yalnız onay olmayan satırda yazılıdır: read, warn, note.
// Her yerde aynı sıra: önce karar veren listeler (İstanbul ve Ankara), sonra bilgi (Çölyak Hastaları); içinde çıkarılan, değişen, eklenen.
const DG_TUR = [{k: 'removed', ad: 'Çıkarıldı', im: '−', ic: ICON.half}, {k: 'changed', ad: 'Değişti', im: '±', ic: ICON.degis}, {k: 'added', ad: 'Eklendi', im: '+', ic: ICON.plus}];
const dgAl = (es, k) => es.flatMap(e => Array.isArray(e[k]) ? e[k] : []).filter(x => x && x.s && x.t);
const dgListe = (es, karar) => DG_TUR.flatMap(tur => dgAl(es, tur.k).filter(x => KAYNAK(x.s) === karar).map(x => ({x, tur})));
const dgHepsi = es => dgListe(es, true).concat(dgListe(es, false));
const dgGunler = () => (D.changes || []).filter(e => e && e.date && DG_TUR.some(tur => dgAl([e], tur.k).length));
const dgSayi = es => [['added', 'eklendi'], ['removed', 'çıkarıldı'], ['changed', 'değişti']].map(([k, ad]) => [dgAl(es, k).length, ad]).filter(x => x[0]).map(([n, ad]) => '<b>' + n + '</b> ' + ad).join(' · ');
// değişen satırda öteki metinde olmayan sözcükler kalın: uzun satırda farkı aramak gerekmesin (html: esc ya da decorate çıktısı)
function dgFark(html, oteki){
  const sozcuk = s => s.split(/\s+/).flatMap(w => norm(w).split(' ')).filter(Boolean), var_ = new Set(sozcuk(esc(oteki)));
  let kalin = false;
  return html.split(/(<[^>]+>|\s+)/).map(p => {
    if (!p || p[0] === '<') return p;
    const w = sozcuk(p); kalin = w.length ? w.some(x => !var_.has(x)) : kalin && !!p.trim();   // yalnız noktalama: önündeki sözcüğe uyar
    return kalin ? '<b>' + p + '</b>' : p;
  }).join('');
}
// geçerli metin kartlardaki işaretleriyle: şart altı çizili, gluten uyarısı kırmızı (eklenen satır onay değil uyarı da olabilir)
const dgAyni = x => !x.e || norm(x.e) === norm(x.t);   // metin aynı; kategorisi ya da türü değişmiş
const dgMetin = ({x, tur}) => tur.k === 'changed' && !dgAyni(x) ? '<s>' + dgFark(esc(x.e), x.t) + '</s> → ' + dgFark(decorate(x.t), x.e) : tur.k === 'removed' ? '<s>' + esc(x.t) + '</s>' : decorate(x.t);
const dgKaynak = x => '<span class="src' + (x.s === 'chd' ? ' s-chd' : '') + '">' + esc(SRC[x.s] || x.s) + '</span>';
// satırın yeri ve düz bir onay değilse ne olduğu: "Peynir", "Peynir → Yoğurt", "Çikolata · artık onaylı değil, etiketi okunacak"
const DG_K = {read: 'etiketi okunacak', warn: 'uyarı', note: 'not'};
const DG_KALKTI = {read: '“etiketi okunacak” bölümünden çıktı', warn: 'uyarısı kalktı'};   // "artık onaylı" denmez: karar, ürünün kendi satırındadır
const dgNe = x => !x.ek ? DG_K[x.k] || '' : !x.k ? DG_KALKTI[x.ek] || '' : [x.ek === 'ok' && 'artık onaylı değil', x.k !== 'note' && DG_K[x.k]].filter(Boolean).join(', ');
const dgKat = x => { const ad = c => (CAT[c] || {}).n || ''; return esc([!x.ec ? ad(x.c) : ad(x.ec) + (x.c === 'etiket-oku' ? '' : ' → ' + ad(x.c)), dgNe(x)].filter(Boolean).join(' · ')); };
// kısa liste (ana sayfadaki kart, "Son değişiklikler"); uzun satırda eski metin yazılmaz, tamamı "Değişenler"de
const dgKisaMetin = o => o.tur.k === 'changed' && !dgAyni(o.x) && (o.x.e + o.x.t).length > 160 ? dgFark(decorate(o.x.t), o.x.e) : dgMetin(o);
const dgKisa = o => '<li>' + o.tur.im + ' ' + dgKaynak(o.x) + ' ' + dgKisaMetin(o) + (dgKat(o.x) ? ' <span class="cn">· ' + dgKat(o.x) + '</span>' : '') + '</li>';
// "22 Aralık 2026"; aynı kartta birden çok gün varsa "16 – 22 Aralık 2026"
function dgTarih(es){
  const son = fmtDate(es[0].date), ilk = fmtDate(es[es.length - 1].date).split(' ');
  if (son === ilk.join(' ')) return son;
  return (son.endsWith(ilk.slice(1).join(' ')) ? ilk[0] : ilk.slice(0, 2).join(' ')) + ' – ' + son;
}
// son 8 gün içinde liste değiştiyse ana sayfanın tepesinde kısa özet; tamamı "Değişenler" ekranında
function weekChanges(){
  const es = dgGunler().filter(e => (Date.now() - Date.parse(e.date + 'T12:00:00+03:00')) / 864e5 <= 8), hep = dgHepsi(es);
  if (!hep.length) return '';
  return '<div class="sec" role="heading" aria-level="2"><span>Bu hafta değişenler</span><span>' + dgTarih(es) + '</span></div>' +
    '<div class="card"><div class="wk"><p class="wk-h">' + dgSayi(es) + '</p><ul class="chg">' + hep.slice(0, 6).map(dgKisa).join('') + '</ul></div>' +
    '<button class="more" data-dgs="1">Tamamını gör' + (hep.length > 6 ? ' (' + hep.length + ')' : '') + '</button></div>';
}
// ---- "Değişenler" ekranı (#degisenler): kayıtlı bütün değişiklikler, gün gün
// markanın adı: listelerde hiç ürünü kalmayan markanınki satırın kendisinden çıkarılır ("Ahmet ipek sucukları", ahmetipek → "Ahmet ipek")
function dgMarka(x){
  if (!x.b) return '';
  if (BN[x.b]) return BN[x.b];
  const w = x.t.split(/\s+/);
  for (let i = 0; i < w.length; i++) for (let j = i + 1; j <= Math.min(w.length, i + 6); j++){ const s = w.slice(i, j).join(' '); if (norm(s).replace(/ /g, '') === x.b) return s.replace(/[,;:]+$/, ''); }
  return w.slice(0, 2).join(' ');
}
function dgSatir(o){
  const {x, tur} = o, m = dgMarka(x), ic = '<span class="mk m-rd" aria-hidden="true">' + tur.ic + '</span><span class="dg-m"><span class="tx">' + dgMetin(o) + '</span><span class="dg-a">' +
    dgKaynak(x) + '<span>' + tur.ad + (dgKat(x) ? ' · ' + dgKat(x) : '') + '</span></span></span>';
  return '<li>' + (m ? '<button type="button" class="dg" data-dgq="' + esc(m) + '" data-dgd="' + esc((CAT[x.c] || {}).d || '') + '">' + ic + '</button>' : '<div class="dg">' + ic + '</div>') + '</li>';
}
// üst satırlar: listelerin ne kadar yeni olduğu ve (varsa) ekranda neyin eksik olduğu; durum değişince yalnız burası yenilenir
let dgUstSon = '';
function dgUst(){
  const {gun, eski} = kontrolYasi(), dokun = dgHepsi(dgGunler()).some(o => o.x.b) ? ' Bir satıra dokununca o marka aranır.' : '';
  const ek = cevrimdisi() ? 'İnternet yok; yeni değişiklikler bağlanınca görünür.' : yeniListeVar() ? 'Daha yeni bir liste var; alınınca burada görünecek.' : '';
  return '<p class="small">' + (eski ? '<b class="dg-y">Bu listeler ' + gun + ' gündür kontrol edilemedi; paketi okuyarak alın.</b>' : 'Dernek listeleri her gün kontrol edilir.') + dokun + '</p>' +
    (ek ? '<p class="small dg-y">' + ek + '</p>' : '');
}
function dgUstCiz(){
  const el = $('#dgU'), h = el ? dgUst() : '';
  if (el && h !== dgUstSon) el.innerHTML = dgUstSon = h;
}
function degisenler(){
  const es = dgGunler(), grup = (ad, l) => l.length ? '<div class="dg-g" role="heading" aria-level="4">' + ad + '</div><ul class="ls">' + l.map(dgSatir).join('') + '</ul>' : '';
  return '<button class="back" data-back="1">' + ICON.back + (derin() > 1 ? 'Geri' : 'Ana sayfa') + '</button><h2>Değişenler</h2>' +
    '<div id="dgU" role="status">' + (dgUstSon = dgUst()) + '</div>' +
    (es.length ? es.map(e => '<div class="sec" role="heading" aria-level="3"><span>' + fmtDate(e.date) + '</span><span class="dg-n">' + dgSayi([e]) + '</span></div><div class="card">' +
      grup('İstanbul ve Ankara', dgListe([e], true)) + grup('Çölyak Hastaları (bilgi)', dgListe([e], false)) + '</div>').join('')
      : '<div class="card"><div class="empty">Henüz değişiklik yok. Bir ürün çıkarılınca, değişince ya da eklenince burada gün gün görünür.</div></div>');
}
// sekmenin dayandığı iki listenin tarihi: bir yıldan eski liste kararı zayıflatır, sayfanın dibinde saklı kalmasın
const LISTE_ADI = {gida:'Glutensiz Gıdalar', ilac:'Glutensiz İlaçlar', kozmetik:'Makyaj ve Bakım', takviye:'Tıbbi Gıda Destekleri'};
function listeTarihi(dom, yalnizEski){
  const s = D.sources || {}, sf = [['İstanbul', ((s.ist || {}).pages || []).find(p => p.title === LISTE_ADI[dom])], ['Ankara', ((s.ank || {}).pages || [])[0]]].filter(x => x[1]);
  const eski = p => (new Date(kontrolTarihi()) - new Date(p.modified)) / 864e5 > 365;
  const e = sf.filter(x => eski(x[1]));
  if (!sf.length || (yalnizEski && !e.length)) return '';
  return '<p class="small yas">Liste tarihi: ' + sf.map(([ad, p]) => '<span' + (eski(p) ? ' class="eski"' : '') + '>' + ad + ' ' + fmtDate(p.modified) + '</span>').join(' · ') +
    (e.length ? '. Eski listede ürünün içeriği değişmiş olabilir; paketi okuyun.' : '') + '</p>';
}
function home(){
  if (st.dom === 'mekan'){ out.innerHTML = venueHome(); return; }
  const cats = D.cats.filter(c => c.d === st.dom && (CATL[c.id] || []).some(l => l.k === 'ok' || (l.k === 'note' && l.af)));
  cats.sort((a, b) => a.n.localeCompare(b.n, 'tr'));
  let h = recentRow() + legend() + listeTarihi(st.dom) + weekChanges() + (KIS() ? '<div id="bldK">' + bildirimKart() + '</div>' : '') + tpHome() + usHome();
  const af = afNotes(st.dom);
  if (st.dom === 'ilac') h += ilacFirms();
  h += '<div class="sec" role="heading" aria-level="2"><span>Kategoriler</span><span>' + cats.length + '</span></div><div class="grid">' + (st.dom === 'gida' ? dogalKutu() : '') + cats.map(catTile).join('') + '</div>';
  if (af.length) h += '<details class="fold"><summary>Ankara’nın “tüm markalar serbest” dediği kategoriler</summary><div class="fbody">' + af.map(n => afSatir(n)).join('') + '<p class="small">Bu kategorilerde listede adı geçmeyen markalar da Ankara listesine göre serbest sayılıyor. “Şartlı” yazanlarda önce şartı okuyun.</p></div></details>';
  h += infoBlocks();
  out.innerHTML = h;
}
const afSatir = n => '<p><b>' + esc(CAT[n.c].n) + ':</b> ' + esc(n.t) + (n.af === 2 ? ' <span class="sart">Şartlı</span>' : '') + '</p>';
function ilacFirms(){
  const fs = LN.filter(l => l.c === 'ilac-firma' && l.k === 'ok');
  const by = new Map();
  fs.forEach(l => { const k = l.b; if (!by.has(k)) by.set(k, []); by.get(k).push(l); });
  const rows = [...by.entries()].sort((a, b) => (BN[a[0]] || a[0]).localeCompare(BN[b[0]] || b[0], 'tr')).map(([b, ls]) => {
    const s = groupStatus(b, 'ilac-firma');
    return '<div class="crow"><div class="chead"><span class="cname">' + esc(BN[b] || b) + '</span>' + chip(s) + '</div><ul class="ls">' + ls.map(l => lineRow(l, [])).join('') + '</ul></div>';
  }).join('');
  return '<div class="sec" role="heading" aria-level="2"><span>Tüm ilaçları glutensiz sayılan firmalar</span></div><article class="card v-rd"><div class="verdict"><span class="dot">' + ICON.eye + '</span><div><p class="vt" role="heading" aria-level="2">Kutudaki üretici firmaya bakın</p><p class="vs">İlaç adı listede yoksa bile üreticisi bu firmalardansa dernek(ler) glutensiz sayıyor.</p></div></div><div class="cats">' + rows + '</div></article>';
}
// ---- mekânlar (iki derneğin mekân bölümleri ve Glutensiz Nokta; karşılaştırma yapılmaz, birden çok listede geçen birleşik)
const okUrl = u => /^https?:\/\//i.test(u || '');
const cumle = t => /[a-zçğıöşü]/.test(t) ? t : t.toLocaleLowerCase('tr').replace(/^./, c => c.toLocaleUpperCase('tr'));   // "GLUTENSİZ TOST" → "Glutensiz tost"
const VSRC = {chd: ['ÇHD', 'Çölyak Hastaları Derneği'], ank: ['ANK', 'Ankara Çölyak Derneği'], gn: ['GN', 'Glutensiz Nokta']};
const BUYUK = ['İstanbul', 'Ankara', 'İzmir'];
const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
function venues(){
  if (D._vn) return D._vn;
  return (D._vn = ((D.extras || {}).mekanlar || []).map(v => Object.assign({_w: norm([v.ad, v.sube, v.il, v.ilce, v.semt, v.adres, v.kurum,
    {kafe: 'belediye kafe', otel: 'otel', zincir: 'şube'}[v.tur] || '', (v.ye || {}).y].concat(v.not || [], v.adlar || []).filter(Boolean).join(' ')).split(' ')}, v)));
}
function venueHits(qt){ return venues().filter(v => qt.every(t => v._w.some(x => x.startsWith(t)))); }
// yol tarifi: kaynağın harita bağlantısı; yoksa konum ya da ad ve adresle arama (iPhone'da Apple Haritalar)
function mapUrl(v){
  if (okUrl(v.harita)) return v.harita;
  if (v.tur === 'zincir') return '';
  if (v.ll) return IOS ? 'https://maps.apple.com/?ll=' + v.ll.join(',') + '&q=' + encodeURIComponent(v.ad) : 'https://www.google.com/maps/search/?api=1&query=' + v.ll.join(',');
  const q = [v.ad, v.sube, v.adres || [v.semt, v.ilce].filter(Boolean).join(' '), v.il].filter(Boolean).join(', ');
  return IOS ? 'https://maps.apple.com/?q=' + encodeURIComponent(q) : 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(q);
}
// "Ne yenir" satırı (derle/yemek.py): elle araştırılmış kayıtsa kimin ne zaman söylediği de yazılır; bilgi yoksa açıkça "yazmıyor" denir
const ayYil = t => { const m = /^(\d{4})-(\d{2})/.exec(t || ''); return m ? new Date(+m[1], +m[2] - 1, 1).toLocaleDateString('tr-TR', {month: 'long', year: 'numeric'}) : ''; };
const ayOnce = t => { const m = /^(\d{4})-(\d{2})/.exec(t || ''), k = new Date(kontrolTarihi()); return m ? (k.getFullYear() - m[1]) * 12 + k.getMonth() + 1 - m[2] : 0; };
function venueYe(v){
  const y = v.ye || {}, tam = v.tam || y.tam, ks = y.k || [];
  if (!y.y && !y.u && !tam) return '<p class="vn-ye yok">' + (v.tur === 'otel' ? 'Menüsü yazmıyor; rezervasyondan önce sorun' : 'Ne yenebileceği yazmıyor; arayıp sorun') + '</p>';
  const kay = ks.map(([kim, url, t]) => (okUrl(url) ? '<a href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(kim) + '</a>' : esc(kim)) + (t ? ', ' + ayYil(t) : '')).join(' · ');
  return (y.y ? '<p class="vn-ye"><b>' + (y.s ? 'Ne satılır:' : 'Ne yenir:') + '</b> ' + esc(y.y) + '</p>' : '') +
    (y.u ? '<p class="vn-u">' + ICON.info + '<span>' + esc(y.u) + '</span></p>' : '') +
    (kay ? '<p class="vn-k">Kaynak: ' + kay + (ks.every(k => ayOnce(k[2]) > 24) ? ' <b>(eski bilgi)</b>' : '') + '</p>' : '');
}
// by: kartın durduğu başlık ('ilce': ilçe başlığı altında, 'il': şehir başlığı altında, boş: başlıksız, ör. ürün aramasında)
function venueCard(v, by){
  const yer = [v.semt && v.semt !== v.ilce ? v.semt : '', by === 'ilce' ? '' : v.ilce, by ? '' : v.il].filter(Boolean).join(' · ');
  const tur = {kafe: v.kurum || 'Belediye kafesi', otel: 'Otel', zincir: 'Tüm şubeleri'}[v.tur] || (v.kurum || '');
  const meta = [yer ? '<span>' + esc(yer) + '</span>' : '', tur ? '<span>' + esc(tur) + '</span>' : '', v.tam || (v.ye || {}).tam ? '<span class="vn-tam">Bütün ürünleri glutensiz</span>' : '',
    (v.adlar || []).length ? '<span>Diğer listedeki adı: ' + esc(v.adlar.join(', ')) + '</span>' : ''].filter(Boolean).join('');
  const tel = (v.tel || []).slice(0, 2).map(t => '<a class="vn-b" href="tel:' + esc(String(t[1]).replace(/[^\d+]/g, '')) + '">' + ICON.tel + esc(t[0]) + '</a>').join('');
  const map = mapUrl(v);
  const src = '<span class="vn-src">' + v.k.map(k => '<span class="src" title="' + VSRC[k][1] + ' listesinde">' + VSRC[k][0] + '</span>').join('') + '</span>';
  return '<div class="vn"><div class="vn-h"><b>' + esc(v.ad) + '</b>' + (v.sube ? '<span class="vn-s">' + esc(v.sube) + '</span>' : '') + '</div>' +
    (meta ? '<div class="vn-m">' + meta + '</div>' : '') + mnStatus(v) + venueYe(v) +
    // kısa notlar tek satırda: "Glutensiz tost · Tavuk ızgara · Köfte ızgara"
    ((v.not || []).every(n => n.length <= 40) ? [(v.not || []).map(cumle).join(' · ')].filter(Boolean) : v.not.slice(0, 3).map(cumle))
      .map(n => '<p class="vn-n">' + esc(n) + '</p>').join('') +
    (v.adres ? '<p class="vn-ad">' + esc(v.adres) + '</p>' : '') +
    '<div class="vn-x">' + tel + (map ? '<a class="vn-b" href="' + esc(map) + '" target="_blank" rel="noopener">' + ICON.pin + 'Yol tarifi</a>' : '') + mnBtn(v) + src + '</div></div>';
}
// mekânları başlıklara böl: büyük şehirde ilçe, diğer şehirlerde il; "tüm şubeleri" ve ilçesi yazmayanlar sonda
function venueGroups(list, by){
  const m = new Map();
  list.forEach(v => { const k = v.tur === 'zincir' ? '~z' : (by === 'il' ? v.il : (v.ilce || '~y')) || '~y'; if (!m.has(k)) m.set(k, []); m.get(k).push(v); });
  const ad = k => k === '~z' ? 'Tüm şubelerinde' : k === '~y' ? (by === 'il' ? 'Şehri yazmayanlar' : 'İlçesi yazmayanlar') : k;
  const once = BUYUK.includes(st.il) ? st.il : BUYUK[0];   // birden çok şehirde sonuç varsa seçili şehir (yoksa İstanbul) önce
  return [...m.entries()].sort((a, b) => (a[0][0] === '~') - (b[0][0] === '~') || (b[0] === once) - (a[0] === once) || a[0].localeCompare(b[0], 'tr'))
    .map(([k, vs]) => '<div class="sec" role="heading" aria-level="2"><span>' + esc(ad(k)) + '</span><span>' + vs.length + '</span></div><div class="card vn-list">' +
      vs.map(v => venueCard(v, by)).join('') + '</div>').join('');
}
const IL_SEC = [['İstanbul', 'İstanbul'], ['Ankara', 'Ankara'], ['İzmir', 'İzmir'], ['diger', 'Diğer şehirler'], ['otel', 'Oteller']];
const ilSec = () => KIS() && MN.rows.length ? [['gittik', 'Gittiklerimiz']].concat(IL_SEC) : IL_SEC;
// gittiğimiz mekânlar: notu olanlar, en son gidilen önce; listeden çıkmış mekânın notu da kaybolmaz
function gittiklerimiz(){
  const by = new Map(venues().filter(v => v.n).map(v => [venueKey(v), v])), out = [];
  MN.byKey.forEach((rs, k) => {
    const n = +k.slice(2), v = by.get(k) || {n, ad: rs[0].mekan, il: '', adres: '', k: [], _yok: rs[0].yer || ''};
    out.push(Object.assign({_son: rs[0].tarih, _dk: rs.some(r => r.tur === 'dokundu')}, v));
  });
  return out.sort((a, b) => (b._son > a._son) - (b._son < a._son));
}
function ilListe(k){
  const vs = venues();
  if (k === 'gittik') return gittiklerimiz();
  if (k === 'otel') return vs.filter(v => v.tur === 'otel');
  if (k === 'diger') return vs.filter(v => v.tur !== 'otel' && !BUYUK.includes(v.il));
  return vs.filter(v => v.tur !== 'otel' && v.il === k);
}
// listede olmayan ya da menüsü yazmayan lokanta için: Ankara Çölyak Derneği'nin "Güvenli yemek türleri", "Yasaklar" ve hazırlık bölümü
const REHBER = [
  ['İsteyin', 'iste', ['Mercimek, sebze ya da pirinçli yayla çorbası (unsuz, hazır salçasız)', 'Una bulanmadan pişmiş et, tavuk, balık', 'Ekmeksiz, unsuz köfte', 'Sebze ve kuru baklagil yemekleri (unsuz; hazır salçanın içi bilinmiyorsa salçasız)', 'Şehriyesiz pirinç pilavı, salata, yoğurt', 'Meyve, komposto, hoşaf']],
  ['Sorun', 'sor', ['İçinde un, bulgur, yarma, ekmek içi, galeta unu ya da şehriye var mı?', 'Hazır salça, hazır çorba ya da bulyon koyuyor musunuz?', 'Kızartma yağında unlu bir şey kızarıyor mu?', 'Izgara, tahta ve bıçak ayrı mı? Tencere, tava iyice yıkanıyor mu?']],
  ['Yemeyin', 'yeme', ['Ekmek, pide, simit, börek, bisküvi, pasta', 'Bulgur, makarna, erişte, şehriye, irmik', 'Tarhana, hazır çorba, içi bilinmeyen hazır salça', 'Una ya da galetaya bulanmış kızartma']]];
const venueRehber = () => '<details class="fold rh"><summary>Lokantada ne istenir, ne sorulur?</summary><div class="fbody">' +
  REHBER.map(([ad, c, ls]) => '<p class="rh-b ' + c + '" role="heading" aria-level="2">' + ad + '</p><ul>' + ls.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>').join('') +
  '<p class="small">Glutensiz listelerde olmayan her lokanta için. Kaynak: <a href="' + esc(DG_SAYFA.ank) + '" target="_blank" rel="noopener">Ankara Çölyak Derneği</a>, güvenli yemek türleri ve yasaklar.</p></div></details>';
function venueHome(){
  const k = ilSec().some(x => x[0] === st.il) ? st.il : 'İstanbul';
  const list = ilListe(k);
  const ex = D.extras || {};
  const chips = '<div class="il-row" role="group" aria-label="Şehir">' + ilSec().map(([id, n]) => '<button class="il" data-il="' + esc(id) + '" aria-pressed="' + (id === k) + '">' + esc(n) + '<span>' + ilListe(id).length + '</span></button>').join('') + '</div>';
  let h = recentRow() + chips + '<p class="vn-tip">Gitmeden arayın, çölyak olduğunuzu söyleyin; ürünü ve çapraz bulaşmayı her seferinde sorun.</p>' + venueRehber();
  if (k === 'gittik'){
    const dk = list.filter(v => v._dk), ok = list.filter(v => !v._dk);
    const grup = (ad, vs) => vs.length ? '<div class="sec" role="heading" aria-level="2"><span>' + ad + '</span><span>' + vs.length + '</span></div><div class="card vn-list">' +
      vs.map(v => v._yok != null ? venueOrphan(v) : venueCard(v, '')).join('') + '</div>' : '';
    return h + grup('Bize dokunanlar', dk) + grup('Güvenli bulduklarımız', ok) + venueFoot();
  }
  h += venueGroups(list, k === 'diger' || k === 'otel' ? 'il' : 'ilce');
  if (k === 'otel' && ex.otel_note) h += '<p class="small">' + esc(cumle(ex.otel_note)) + '</p>';
  if (k === 'Ankara' && (ex.universite || []).length) h += '<details class="fold"><summary>Glutensiz menüsü olan üniversiteler</summary><div class="fbody"><p>' + esc(ex.universite.join(', ')) + '</p><p class="small">Ankara Çölyak Derneği listesinden.</p></div></details>';
  return h + venueFoot();
}
// notu olan ama listelerde artık bulunmayan mekân: kayıttaki ad ve yer
function venueOrphan(v){
  return '<div class="vn"><div class="vn-h"><b>' + esc(v.ad) + '</b></div><div class="vn-m">' + (v._yok ? '<span>' + esc(v._yok) + '</span>' : '') + '<span>Listelerde artık yok</span></div>' +
    mnStatus(v) + '<div class="vn-x">' + mnBtn(v) + '</div></div>';
}
function venueFoot(){
  const gn = (D.sources || {}).gn;
  return '<p class="foot">Mekânlar Çölyak Hastaları Derneği, Ankara Çölyak Derneği' + (gn ? ' ve Glutensiz Nokta (' + fmtDate(gn.pages[0].modified) + ' tarihli liste)' : '') +
    ' listelerinden; kartın altındaki kısaltma hangi listede geçtiğini gösterir. Mekânlar el değiştirebilir, menüler değişebilir.</p>' +
    '<p class="foot">Haritalı ve kullanıcı yorumlu uygulamalar: <a href="https://www.neredeglutensiz.com/tr" target="_blank" rel="noopener">Nerede Glutensiz</a> · <a href="https://gluguard.com/tr/" target="_blank" rel="noopener">GluGuard</a>. Bilgileri kullanıcılar ekliyor; gitmeden doğrulayın.</p>';
}
function venueResults(q){
  const qt = norm(q).split(' ').filter(Boolean);
  const hits = qt.length ? venueHits(qt) : [];
  st.sonucsuz = hits.length ? null : norm(q);
  if (!hits.length){
    out.innerHTML = '<article class="card"><div class="verdict"><span class="dot" style="background:var(--soft);color:var(--mut)">' + ICON.pin + '</span><div><p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” ile eşleşen mekân yok</p><p class="vs">Semt, ilçe, şehir, mekân adı ya da yemek yazabilirsiniz: “Kadıköy”, “mantı”, “pastane”.</p></div></div></article>' + venueRehber() + venueFoot();
    return;
  }
  const hep = new Set(hits.map(v => v.il)).size > 1;
  out.innerHTML = '<div class="sec" role="heading" aria-level="2"><span><b>' + hits.length + '</b> mekân</span><span>' + (hep ? new Set(hits.map(v => v.il)).size + ' şehir' : esc(hits[0].il)) + '</span></div>' +
    (hep ? venueGroups(hits, 'il') : venueGroups(hits, 'ilce')) + venueFoot();
}
function infoBlocks(){
  const s = D.sources;
  const src = ['ist', 'ank', 'chd', 'gn'].filter(k => s[k]).map(k => s[k].pages.map(p => '<a href="' + esc(p.url) + '" target="_blank" rel="noopener"><span><b>' + esc(k === 'chd' ? 'Çölyak Hastaları' : k === 'gn' ? 'Glutensiz Nokta' : s[k].city) + '</b> · ' + esc(p.title) + '</span><span>' + fmtDate(p.modified) + '</span></a>').join('')).join('');
  const ch = dgGunler();
  const chHtml = ch.length ? ch.slice(0, 3).map(e => '<p><b>' + fmtDate(e.date) + '</b> · ' + dgSayi([e]) + '</p><ul class="chg">' + dgHepsi([e]).slice(0, 10).map(dgKisa).join('') + '</ul>').join('') +
      '<p><button class="lnk" data-dgs="1">Tamamını gör</button></p>'
    : '<p>Henüz değişiklik yok. Listeler her gün kontrol edilir; çıkarılan, değişen ve eklenen ürünler burada görünür.</p>';
  const inst = STANDALONE ? '' : '<details class="fold"><summary>Telefona uygulama gibi ekleyin</summary><div class="fbody">' +
      '<p><b>iPhone:</b> Safari’de açın → Paylaş düğmesi → <b>Ana Ekrana Ekle</b>.</p>' +
      '<p><b>Android:</b> Chrome’da açın → sağ üstteki menü → <b>Ana ekrana ekle</b> (ya da <b>Uygulamayı yükle</b>).</p>' +
      '<p class="small">Bir kez açtıktan sonra liste telefona kaydedilir; markette internet çekmese de arama çalışır. İnternet varken her açılışta güncel liste alınır.</p></div></details>';
  return '<div class="sec" role="heading" aria-level="2"><span>Kaynaklar ve diğer bölümler</span></div>' + inst + bildirimBolum() +
    '<details class="fold"><summary>Son değişiklikler</summary><div class="fbody">' + chHtml + '</div></details>' +
    '<details class="fold"><summary>Kaynak listeler ve son güncelleme tarihleri</summary><div class="fbody"><div class="src-l">' + src + '</div><p class="small">Tarihler derneklerin sitesindeki sayfanın son düzenlenme tarihidir; Çölyak Hastaları Derneği sitesi tarih vermediği için onda değişikliğin görüldüğü gündür. İstanbul: Çölyakla Yaşam Derneği · Ankara: Çölyak Derneği · Çölyak Hastaları: Çölyak Hastaları Yardımlaşma ve Dayanışma Derneği (İstanbul).</p></div></details>' +
    '<details class="fold"><summary>Ek kaynaklar (bilgi amaçlı, onay yerine geçmez)</summary><div class="fbody">' +
      '<p><a href="https://www.dogaevinizde.com/gluten-analiz-raporlari" target="_blank" rel="noopener"><b>Gluten analiz raporları</b></a> · Doğa Evinizde. 18 markanın laboratuvar raporları (PDF). Listelerde de geçen markaların kartında “Analiz raporu var” bağlantısı görünür. Raporların çoğu parti bazlı değil; elinizdeki paketin raporu olmayabilir.</p>' +
      '<p><a href="https://guvenilirgida.tarimorman.gov.tr/gkd" target="_blank" rel="noopener"><b>Taklit veya tağşiş yapılan gıdalar</b></a> · Tarım ve Orman Bakanlığı. Site otomatik taramaya kapalı olduğu için burada izlenmiyor; marka adıyla elle aranabilir ya da Bakanlığın Güvenilir Gıda uygulamasından bakılabilir.</p>' +
      '</div></details>' +
    '<details class="fold"><summary>Nasıl çalışır?</summary><div class="fbody">' +
      '<p>Sayfa iki derneğin listesini satır satır okur, her satırın markasını ve kategorisini bulur, sonra diğer listede aynı markanın aynı ürününü arar.</p>' +
      '<p><span class="kbd">ÇHD</span>: üçüncü liste, Çölyak Hastaları Derneği (İstanbul). Bilgi içindir: satırları kartlarda gri “bilgi” işaretiyle, iki derneğin satırlarının altında görünür ve yeşil/sarı kararı değiştirmez; yalnızca bu listede olan ürün gri “bilgi” kartıyla gösterilir. Tek istisna: bu dernek bir ürün için açıkça “gluten içerir” diyorsa, iki listedeki aynı ürünün yanında kırmızı üçgen çıkar ve kart “Dernekler çelişiyor” der.</p>' +
      '<p><b>Kartın rengi aradığınız ürüne göre çıkar.</b> Kart, yalnızca aradığınız ürünü iki liste de onaylıyorsa ve onayın şartı yoksa yeşildir. Dernek ürünün adını yazabilir, o başlıkta markanın tümünü sayabilir ya da o türde bütün markalara izin verebilir. Markanın başka bir ürününün onaylı olması yetmez. Onay başka başlıktaki genel bir sözden geliyorsa (“Dost Süt ürünleri” yazıyor, tereyağı ayrıca yazmıyor) kart sarıdır: “İki listede, şartlı”. Bir dernek aradığınız ürünü açıkça hariç tutuyorsa (“krem peynir hariç”) ya da gluten uyarısı veriyorsa kart kırmızıdır.</p>' +
      '<p><b>Buğdaylı olabilen türlerde daha sıkıdır.</b> Un, ekmek, bisküvi, makarna, bira gibi ürünlerde liste yalnız “glutensiz” yazan çeşidi onaylıyorsa kart sarıdır: “Yalnız paketinde glutensiz yazan çeşidi”. Liste tek bir ürünü adıyla onaylıyorsa markanın öteki ürünleri onaylı sayılmaz.</p>' +
      '<p><b>Çeşidin adı listede yoksa</b> (“eker süzme yoğurt”) ama dernekler markanın o türdeki bütün ürünlerini onaylıyorsa kart sarıdır: “Çeşidin adı listede yazmıyor”, paketi okuyarak alın. Listedeki ürün aradığınızdan darsa (“barilla sos” aradınız, listede yalnız üç sosu yazıyor) kart yine sarıdır: “yalnız adı yazan ürün”. Dernek o türde bütün markalara izin veriyorsa (maden suyu, tereyağı) o not gösterilir.</p>' +
      '<p><b>Doğal ürünler</b> (biftek, ıspanak, mercimek …) marka taşımadığı için listelerde aranmaz. Cevap yine derneklerindir: beslenme sayfalarında neyi serbest, neyi yasak saydıkları, kendi sözleriyle kartta yazar. “Dikkatle” diyen ürünün kendisi glutensizdir; ama un, kaplama ya da harç katılmış ya da tarlada, değirmende buğday karışmış olabilir.</p>' +
      '<p><b>Mekânda “Ne yenir” satırı</b> mekânın menüsünden, belediyeden, derneğin listesinden ya da haberden gelir; altında kimin, ne zaman söylediği yazar. İki yıldan eskiyse “eski bilgi” der, hiçbir yerde yazmıyorsa “arayıp sorun” der.</p>' +
      '<p><span class="kbd">Yeşil çift tik</span>: aynı ürün (ya da markanın o kategorideki tüm ürünleri) diğer listede de var; dernek o türde bütün markalara izin veriyorsa da çıkar. <span class="kbd">Sarı çizgi</span>: diğer liste bu türde markanın yalnız başka ürününü yazıyor. <span class="kbd">Sarı tik</span>: yalnızca bu listede. <span class="kbd">Göz</span>: onay değil, “etiketi okunarak alınacak” firmalar. <span class="kbd">Kırmızı üçgen</span>: listede gluten uyarısı. <span class="kbd">Kırmızı daire</span>: satır aradığınız ürünü hariç tutuyor.</p>' +
      '<p>Eşleştirme temkinlidir: emin olamadığında “tek listede” der. Her satır listedeki orijinal metindir; altı çizili ifadeler koşul (hariç, sadece, etiketi okuyun), kırmızı ifadeler gluten uyarısıdır. Listeler her gün kontrol edilir; son kontrol bir haftadan eskiyse (ör. uzun süre internetsiz kalındıysa) başlıktaki tarih sarı görünür ve kaç gün olduğu yazar.</p>' +
      (KIS() ? '<p><span class="kbd">Mavi yer imi</span>: “Bizim listemiz”, yani sizin eklediğiniz ürünler. Dernek onayı değildir ve yeşil/sarı/kırmızı kararı değiştirmez. Kimin eklediğini telefondaki ekleme şifresi, tarihi sunucunun saati belirler; kayıt sonradan değiştirilemez. Listeden çıkarılan ürünler “Geçmiş” bölümünde kimin, ne zaman çıkardığıyla birlikte kalır. Elle eklenen ürün 6 aydır kontrol edilmediyse yanında sarı “paketi yeniden okuyun” uyarısı çıkar; paketi okuyup “Kontrol ettim”e dokunduğunuzda kimin, ne zaman kontrol ettiği yazılır.</p>' : '') +
      (KIS() ? '<p><span class="kbd">Tepkiler</span>: bir ürün satırına dokunarak beğendim, beğenmedim ya da favori diyebilirsiniz; satırda baş harflerle görünür, ana sayfada “Tepkilerimiz” altında toplanır; “İkimiz de” ikinizin de beğendiklerini gösterir. Tat bilgisi güvenlik kararını değiştirmez.</p><p><span class="kbd">Bize dokundu</span>: listede olsa bile rahatsızlık yapan ürün için tarih, ne olduğu, olası neden (çapraz bulaşma mı, gluten dışı bir şey mi ağır geldi) ve paket bilgisiyle (parti no, son kullanma tarihi, üretici) kayıt tutulur; ürünün ve markanın yanında ikinizde de uyarı olarak görünür. Kendi kaydınızı silebilirsiniz.</p><p>Bu bölümler yalnızca şifresi girilmiş telefonlarda görünür; herkese açık sayfada ve depoda yer almaz.</p>' : '') +
      '</div></details>' +
    '<p class="foot">Dernekler, üreticilerin üretim koşullarını haber vermeden değiştirebildiğini ve listede olsa bile ambalajdaki alerjen bilgisinin okunması gerektiğini belirtiyor. Bu sayfa listeleri birleştirir; onay vermez.</p>' +
    (API && !KIS() ? '<p class="giris"><button class="lnk" data-giris="1">Bizim listemiz · giriş</button></p>' : '');
}
function results(q){
  const q0 = q;
  // her arama kullanıcının seçtiği sekmeden başlar; aşağıdaki otomatik geçiş yalnızca bu arama içindir
  if (st.dom !== st.pick){ st.dom = st.pick; drawTabs(); }
  if (st.dom === 'mekan') return venueResults(q);
  st.sonucsuz = null;   // hiçbir yerde sonucu olmayan arama (en altta işaretlenir) son aramalara yazılmaz
  if (st.dom === 'gida') q = DOGAL_ADI[norm(q)] || q;
  if (st.dom !== 'ilac') q = asilAdla(q, true) || q;
  let r = search(q);
  if (!r) return home();
  let h = '', dg = dogalBul(q);   // doğal ürün mü: "biftek", "mercimek"
  // bu sekmede hiç sonuç yoksa diğer sekmelere bak (ör. Gıda'da "Parol" → İlaç, İlaç'ta "biftek" → Gıda); sekme elle seçildiyse bakma
  if (!r.brands.length && !r.cats.length && !st.noAuto && !(dg && st.dom === 'gida')){
    const from = st.dom;
    let moved = null;
    for (const [d, n] of DOMAINS){
      if (d === from) continue;
      st.dom = d;
      const r2 = search(q);
      if (r2 && (r2.brands.length || r2.cats.length || (dg && d === 'gida'))){ r = r2; moved = n; break; }
    }
    if (moved){
      drawTabs();
      h += '<p class="small moved">“' + esc(q.trim()) + '” ' + DOMAINS.find(d => d[0] === from)[1] + ' sekmesinde yok; <b>' + moved + '</b> listesinde gösteriliyor.</p>';
    } else st.dom = from;
  }
  if (st.dom !== 'gida') dg = null;
  if (dg){
    if (dg.g.v === 'sart' && !r.brands.length && !r.cats.length) r = search(dg.ad) || r;   // "kara buğday": markalar listede "karabuğday" diye yazıyor
    h += dogalKart(dg, r.brands.length + r.cats.length > 0);
  }
  // hiçbir satır aramanın bütününü yazmıyorsa: marka listedeyse onun kartı ("eker süzme yoğurt"); bu tür için "bütün markalar
  // serbest" notu varsa ve marka bu türde hiç geçmiyorsa not gösterilir ("doğuş çay")
  if (!r.brands.length && !r.cats.length && st.dom !== 'ilac' && r.qt.some(t => MIKTAR.test(t)) && r.qt.some(t => !MIKTAR.test(t))){
    q = r.qt.filter(t => !MIKTAR.test(t)).map(t => yazildigi([t])).join(' ');   // "pınar süt 1 lt": ambalajın boyu listede yazmaz
    r = search(q);
  }
  if (!r.brands.length && !r.cats.length && !dg){   // "seyitoğlu tereyağı": listede öteki yazılışıyla
    const a = asilAdla(q); if (a) r = search(a) || r;
    if (a && !r.brands.length && !r.cats.length){ q = a; r = search(q) || r; }
    const m = !r.brands.length && !r.cats.length && bitisikMarka(q); if (m){ q = m; r = search(q) || r; }   // "murat bey tereyağı"
  }
  if (!r.brands.length && !r.cats.length && st.dom !== 'ilac' && !dg){   // doğal üründe marka aranmaz: "kuzu eti" Eti değildir
    const g = search(q, true);
    // "karides eti", "düve eti": sondaki "eti" marka değildir ("burçak eti"nde markadır)
    if (/ eti$/.test(r.qn) && (dogalIcinde(r.qn.slice(0, -4)).length || /^(?:duve|tavsan|domuz|geyik|deve ?kusu|kurban)/.test(r.qn))) g.brands = g.brands.filter(b => b !== 'eti');
    if (g.brands.length && !(serbestNotu(r.qt) && g.brands.every(b => karar(b, g.res.get(b), g.qt).v === 'yok'))) r = g;
  }
  // "arpacı süt": İstanbul'daki "Arpacı Süt Ürünleri … Beyaz Peynir" süt değildir; Ankara'nın bütün sütler için notu gösterilir
  if (r.brands.length && !r.cats.length && !dg && serbestNotu(r.qt) && r.brands.every(b => karar(b, r.res.get(b), r.qt).v === 'yok')) r.brands = [];
  // yazılan marka sonuçlarda yoksa eklenir ve başa gelir: "tat helva" (listedeki helva Tatlıcı'nın), "danone sade yoğurt" (listedeki Activia).
  // Ama yazılan ad bulunan ürünün kendi adındaysa aranan odur, o markada bu tür yoksa eklenmez: "stevia çikolata" → "Aroha Stevia Sütlü Çikolata"
  const yazili = b => markaAdlari(b).filter(ad => (' ' + r.qn + ' ').includes(' ' + ad.join(' ') + ' '));
  if (st.dom === 'gida' && !dg && r.brands.length && !r.brands.some(b => yazili(b).length)){
    const g = search(q, true), aday = g.brands.filter(b => !r.brands.includes(b) && yazili(b).length);
    const adinda = b => { const ls = r.res.get(b).filter(l => KAYNAK(l.s)), sz = markaSoz(b).concat(ls.flatMap(l => norm(l.t.replace(/\([^)]*\)/g, ' ')).split(' ')));
      return ls.length > 0 && aday.some(y => yazili(y).some(ad => ad.every(w => sz.includes(w)))); };
    const one = r.brands.filter(adinda), yeni = aday.filter(y => !one.length || karar(y, g.res.get(y), r.qt).v !== 'yok');
    yeni.forEach(b => r.res.set(b, g.res.get(b))); r.brands = one.concat(yeni, r.brands.filter(b => !one.includes(b)));
  }
  // bizim listemizdeki eşleşmeler (tüm sekmelerde)
  const us = searchUs(q);
  const usBlock = us.length ? '<div class="sec" role="heading" aria-level="2"><span>Bizim listemiz</span><span>' + us.length + '</span></div>' + usCard(us.slice(0, 30)) : '';
  const addLine = KIS() ? '<p class="addline"><button class="lnk us" data-ekle="' + esc(q.trim()) + '">＋ Aradığınız ürün yoksa listemize ekleyin</button></p>' : '';
  // mekânlar: ilçe, mekân adı ya da açıklama ("maltepe", "kirpi", "döner")
  const vh = r.qn.replace(/ /g, '').length >= 3 ? venueHits(r.qt) : [];
  const vBlock = vh.length ? '<div class="sec" role="heading" aria-level="2"><span>Mekânlar</span><span>' + vh.length + '</span></div><div class="card vn-list">' +
    vh.slice(0, 3).map(v => venueCard(v, '')).join('') + '</div>' + '<p class="addline"><button class="lnk" data-mq="1">Mekânlar sekmesinde ' + (vh.length > 3 ? 'tümünü (' + vh.length + ') ' : '') + 'gör</button></p>' : '';
  const yerAra = vh.some(v => r.qt.every(t => norm([v.ad, v.il, v.ilce, v.semt, v.sube].join(' ')).split(' ').some(x => x.startsWith(t))));
  // kategori adıyla eşleşme
  // türün adı tam yazıldıysa ("süt", "un") o adla başlayan marka olsa da ("Sütaş", "Unilever") kategori açılır; markalar altında düğme olur
  const uyum = r.cats.length ? turUyum(r.cats[0], r.qt) : 9, basi = r.brands.filter(b => r.score(b) <= 1);
  const catOnly = !r.brands.some(b => r.score(b) === 0) && (uyum === 0 || (!basi.length && (uyum === 1 || (uyum === 2 && r.cats.length === 1))) || (uyum < 9 && !r.brands.length));
  if (catOnly){
    const best = r.cats.slice().sort((a, b) => turUyum(a, r.qt) - turUyum(b, r.qt) || (a.nn.split(' ')[0] === r.qt[0] ? 0 : 1) - (b.nn.split(' ')[0] === r.qt[0] ? 0 : 1) || a.nn.length - b.nn.length)[0];
    const others = r.cats.filter(c => c !== best);
    if (basi.length) h += '<div class="recent mrk"><span class="rl">Marka mı arıyordunuz?</span>' + basi.slice(0, 8).map(b => '<button class="sg" data-q="' + esc(BN[b] || b) + '">' + esc(BN[b] || b) + '</button>').join('') + '</div>';
    st.cat = best.id;
    out.innerHTML = h + usBlock + catView(best.id, true, r.qt) + (others.length ? '<div class="sec" role="heading" aria-level="2"><span>İlgili kategoriler</span></div><div class="grid">' + others.slice(0, 6).map(catTile).join('') + '</div>' : '') + vBlock + addLine;
    return;
  }
  const exact = r.brands.filter(b => r.score(b) === 0);
  const strong = r.brands.filter(b => r.score(b) < 3);
  const weak = r.brands.filter(b => r.score(b) === 3);
  const catHtml = r.cats.length ? '<div class="sec" role="heading" aria-level="2"><span>Kategori</span></div><div class="grid">' + r.cats.slice(0, 6).map(catTile).join('') + '</div>' : '';
  if (!exact.length) h += catHtml;
  if (r.brands.length){
    const cards = strong.length ? strong : weak;
    const rest = strong.length ? weak : [];
    h += '<div class="sec" role="heading" aria-level="2"><span><b>' + cards.length + '</b> marka</span><span>' + DOMAINS.find(d => d[0] === st.dom)[1] + '</span></div>' + listeTarihi(st.dom, true);
    cards.slice(0, 30).forEach(b => { h += brandCard(b, r.res.get(b), r.qt, st.open.has(b)); });
    if (cards.length > 30) h += '<p class="small">İlk 30 marka gösteriliyor; aramayı daraltın.</p>';
    if (rest.length){
      h += '<div class="sec" role="heading" aria-level="2"><span>Ürün adında geçenler</span><span>' + rest.length + '</span></div><div class="card">' +
        rest.slice(0, 40).map(b => {
          const ls = r.res.get(b), s0 = markaDurumu(b, ls, r.qt);
          return '<button class="brow" data-q="' + esc(BN[b] || b) + '"><span class="lft"><span class="bn">' + esc(BN[b] || b) + '</span>' + onizle(b, ls) + '</span>' + chip(s0) + '</button>';
        }).join('') + '</div>';
    }
  }
  const none = !r.brands.length && !r.cats.length && !dg;
  if (!none) h += usBlock;
  if (exact.length) h += catHtml;
  if (st.dom === 'ilac' && r.brands.length) h += ilacFirms();
  if (r.loose.length){
    h += '<div class="sec" role="heading" aria-level="2"><span>Notlarda geçiyor</span></div><div class="card"><div class="cats">' + r.loose.slice(0, 8).map(l => '<div class="crow"><div class="chead"><span class="cname">' + esc(CAT[l.c].n) + '</span></div><ul class="ls">' + lineRow(l, r.qt) + '</ul></div>').join('') + '</div></div>';
  }
  let other = [];
  if (none){
    // doğal ürün önerisi: yazılmakta olan ("bift"), yanlış yazılmış ("domatez") ya da başka sözcükle birlikte yazılmış ("yafa portakal") ad
    const dgO = st.dom === 'ilac' ? [] : dogalOneri(q), yarimDg = dgO.length > 0 && norm(dgO[0]).startsWith(r.qn), dgI = st.dom === 'ilac' || dgO.length ? [] : dogalIcinde(q);
    const sg = [...new Set(dgO.concat(dgI, suggestions(r.qn)))].slice(0, 6), dgGri = yarimDg || dgI.length || (dgO.length && dogalBul(dgO[0]).g.v !== 'no');   // "arppa": yakını glutenli, kırmızı kalır
    other = DOMAINS.filter(d => d[0] !== st.dom).map(d => [d, LN.filter(l => l.d === d[0] && r.qt.every(t => tokMatch(t, wordsOf(l)))).length]).filter(x => x[1]);
    if (st.dom !== 'gida' && dogalBul(q)) other = [[DOMAINS.find(d => d[0] === 'gida'), 0]].concat(other.filter(x => x[0][0] !== 'gida'));   // Takviye'de "biftek": cevabı Gıda'da
    if (!other.length && !us.length && !vh.length) st.sonucsuz = norm(q0);  // başka sekmede de, bizim listede de, mekânlarda da yok
    h += usBlock;
    if (yerAra && !other.length && !us.length){
      // ilçe ya da mekân adı arandı: ürün kararı vermeden mekânları göster
      h += '<p class="small moved">“' + esc(q.trim()) + '” ürün listelerinde geçmiyor; aşağıda mekânlar var.</p>';
    } else if (other.length){
      // sekme elle seçildi; burada yok ama başka listelerde var: kırmızı karar verme
      h += '<article class="card"><div class="verdict"><span class="dot" style="background:var(--soft);color:var(--mut)">' + ICON.eye + '</span><div><p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” ' + DOMAINS.find(d => d[0] === st.dom)[1] + ' listesinde yok</p><p class="vs">Başka listelerde sonuç var:</p></div></div>' +
        '<div class="sugg">' + other.map(([d, n]) => '<button class="sg" data-dom="' + d[0] + '">' + (n ? d[1] + ' listesinde ' + n + ' sonuç' : d[1] + ' sekmesinde cevabı var') + '</button>').join('') + '</div></article>';
    } else if (st.dom === 'ilac'){
      // ilacın listede olmaması "almayın" demek değildir; doktorun verdiği ilaç bu yüzden bırakılmaz
      h += '<article class="card v-rd ilac-yok"><div class="verdict"><span class="dot">' + ICON.eye + '</span><div><p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” ilaç listelerinde yok</p>' +
        '<p class="vs"><b class="k">Bu, glutenli demek değildir</b> · Kutudaki üretici firmayı aşağıdaki listeyle karşılaştırın ve eczacınıza sorun. Doktorunuzun verdiği ilacı kendiliğinizden bırakmayın.</p></div></div>' +
        (sg.length ? '<div class="empty" style="padding-top:0">Yazım farkı olabilir — bunu mu demek istediniz?</div><div class="sugg">' + sg.map(s => '<button class="sg" data-q="' + esc(s) + '">' + esc(s) + '</button>').join('') + '</div>' : '') +
        (KIS() && !us.length ? addBtn(q.trim(), '“' + q.trim() + '” ürününü listemize ekle') : '') + '</article>' + ilacFirms();
    } else if (dgGri && !us.length && (yarimDg || !serbestNotu(r.qt))){
      // kırmızı değil: "yafa portakal" da olabilir, "köytür tavuk göğsü" de. İkisinin de cevabı yazar
      h += '<article class="card dg-oneri"><div class="verdict"><span class="dot" style="background:var(--soft);color:var(--mut)">' + ICON.yaprak + '</span><div><p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” listelerde yok</p>' +
        '<p class="vs">' + (yarimDg ? '' : 'İşlenmiş ya da paketli bir ürünse kuralınıza göre almıyorsunuz. ') + 'Doğal bir ürün mü arıyorsunuz?</p></div></div>' +
        '<div class="sugg">' + (yarimDg ? dgO : sg).map(s => '<button class="sg" data-q="' + esc(s) + '">' + esc(s) + '</button>').join('') + '</div></article>';
    } else if (serbestNotu(r.qt)){
      // markası listede olmayan ama dernek "bu türde bütün markalar serbest" dediği ürün: "beypazarı maden suyu"
      const n = serbestNotu(r.qt);
      h += '<article class="card v-' + (n.af === 1 ? 'one' : 'rd') + '"><div class="verdict"><span class="dot">' + (n.af === 1 ? ICON.ok : ICON.eye) + '</span><div><p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '”</p>' +
        '<p class="vs"><b class="k">' + (n.af === 1 ? 'Yalnızca ' + SRCN[n.s] + ' listesine göre serbest' : 'Etiketi okunacak') + '</b> · Bu ürün adıyla listelerde yok; ' + SRCN[n.s] + ' bu tür için bütün markalara izin veriyor. Notu okuyun, paketi inceleyerek alın.</p></div></div>' +
        '<div class="cats"><div class="crow"><div class="chead"><span class="cname">' + esc(CAT[n.c].n) + '</span></div><div class="note' + (n.af === 1 ? ' af' : '') + '"><span class="src">' + SRC[n.s] + '</span>' + decorate(n.t) + '</div></div></div>' +
        (KIS() && !us.length ? addBtn(q.trim(), '“' + q.trim() + '” ürününü listemize ekle') : '') + '</article>';
    } else {
    h += '<article class="card v-no"><div class="verdict"><span class="dot">' + ICON.no + '</span><div>' +
      (us.length ? '<p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” dernek listelerinde yok</p><p class="vs"><b class="k">Derneklerde bulunamadı</b> · Yalnızca bizim listemizde var (yukarıda).</p>'
        : '<p class="vt" role="heading" aria-level="2">“' + esc(q.trim()) + '” hiçbir listede yok</p><p class="vs"><b class="k">Hiçbir listede bulunamadı</b> · Kuralınıza göre almıyorsunuz. İlaç arıyorsanız eczacınıza sorun.</p>') + '</div></div>' +
      (sg.length ? '<div class="empty" style="padding-top:0">Yazım farkı olabilir — bunu mu demek istediniz?</div><div class="sugg">' + sg.map(s => '<button class="sg" data-q="' + esc(s) + '">' + esc(s) + '</button>').join('') + '</div>' : '') +
      (other.length ? '<div class="sugg">' + other.map(([d, n]) => '<button class="sg" data-dom="' + d[0] + '">' + d[1] + ' listesinde ' + n + ' sonuç</button>').join('') + '</div>' : '') +
      (KIS() && !us.length ? addBtn(q.trim(), '“' + q.trim() + '” ürününü listemize ekle') : '') +
      '</article>';
    if (st.dom === 'gida'){
      const af = afNotes('gida');
      if (af.length) h += '<details class="fold"><summary>Ama şu kategorilerde Ankara tüm markaları serbest sayıyor</summary><div class="fbody">' + af.map(afSatir).join('') + '</div></details>';
    }
    }
  }
  h += vBlock;
  if (!(none && !us.length && !other.length)) h += addLine;  // boş sonuçta ekleme düğmesi zaten kırmızı kartın içinde (mekân aramasında hiç gerekmez)
  out.innerHTML = h;
}
// kapalı satırda aynı ürün bir kez yazar: "Kaanlar Tereyaği · Kaanlar Tereyağı" → "Kaanlar Tereyağı"; yalnız marka adını yineleyen satır gösterilmez
function onizle(b, ls){
  const tr = t => (t.match(/[çğıöşüÇĞİÖŞÜ]/g) || []).length, m = new Map();
  ls.forEach(l => { const k = norm(l.t), t = l.t.trim().replace(/[\s.,;:]+$/, ''); if (!m.has(k) || tr(t) > tr(m.get(k))) m.set(k, t); });
  const a = [...m].filter(([k]) => k !== BNORM[b]).map(x => x[1]);
  return a.length ? '<span class="pv">' + esc(a.join(' · ')) + '</span>' : '';
}
// açılan markanın altında: öteki liste ne diyor? Eşi başka başlıktaysa o satır, onay "tüm markalar serbesttir" notundan geliyorsa not,
// öteki listede hiç yoksa markanın orada hangi türleriyle geçtiği yazar; böylece kararın dayanağı hep ekrandadır
function otekiListe(b, id, lst){
  const ok = okL0(lst), gor = new Set(lst.map(l => l.i)), es = [];
  ok.filter(l => l.st === 'both').forEach(l => { if (!esleri(l).some(e => gor.has(e.i))) esleri(l).slice(0, 3).forEach(e => { gor.add(e.i); es.push(e); }); });
  const nt = benzersiz(ok.filter(l => l.f && l.st === 'both').map(l => l.f)).map(i => LN[i]).filter(Boolean), kim = benzersiz(ok.map(l => l.s));
  if (es.length) return '<ul class="ls">' + es.map(l => lineRow(l, [])).join('') + '</ul><p class="xc">' + (es.every(e => genelSoz(e, id)) ? 'Öteki liste bu ürünü adıyla yazmıyor; onay bu genel sözden geliyor: paketi okuyarak alın.' : 'Öteki listede başka bir başlık altında yazıyor.') + '</p>';
  if (nt.length) return nt.map(n => '<div class="note af"><span class="src">' + SRC[n.s] + '</span>' + decorate(n.t) + '</div>').join('') + '<p class="xc">' + SRCN[nt[0].s] + ' markanın adını yazmıyor ama bu türde bütün markaları ' + (nt[0].af === 1 ? '' : 'bu şartla ') + 'serbest sayıyor.' + (nt[0].af === 1 && ok.some(l => l.f && l.w) ? ' Ama bu marka için ayrıca “etiketini okuyun” diyor.' : '') + '</p>';
  // satırın bir kısmı öteki listede başka başlıkta: "Kale Pestil Köme, Cevizli … Pestil Tatlısı" ↔ PESTİL VE KÖME başlığındaki "Kale"
  const kis = benzersiz(ok.filter(l => l.st === 'part' && PB.has(l.i)).flatMap(l => esleri(l).filter(e => e.st === 'both' && (e.p || []).includes(l.i) && !gor.has(e.i))));
  if (kis.length) return '<ul class="ls">' + kis.slice(0, 3).map(l => lineRow(l, [])).join('') + '</ul><p class="xc">Öteki liste bu satırın yalnız <b>bir kısmını</b> ya da benzerini, başka bir başlıkta yazıyor: iki satırı karşılaştırın.</p>';
  if (kim.length !== 1 || CAT[id].d === 'ilac' || ok.some(l => l.st === 'both')) return '';   // ilaçta "marka" ilacın adıdır: öteki listede benzer adla geçebilir
  const o = kim[0] === 'ist' ? 'ank' : 'ist', ne = otekindeNe(b, o, [id]), ote = (LBY[b] || []).filter(l => l.s === o);
  // öteki liste bu türde markayı yazıyor ama onaylamıyor (Elit çikolata: Ankara "etiketine dikkat edin"): "kaydı yok" yanlış olur
  if (ote.some(l => l.c === id && l.k === 'warn')) return '';   // uyarı satırı zaten yukarıda
  if (ote.some(l => l.c === id && (l.k === 'ok' || l.k === 'read'))) return '<p class="xc">' + ne.trim() + '</p>';   // aramayla süzülen kategori: öteki listede bu türün başka ürünü var
  // ürün öteki listede başka başlıktaki bir satırın içinde ya da başka bir markanın satırında geçiyor: "kaydı yok" yanlış olur
  const tw = CAT[id].tur.q.concat(CAT[id].tur.h), ic = tw.length ? ote.find(l => l.k === 'ok' && tw.every(t => kendi(l).some(w => ayni(w, t)))) : null, ad = BNORM[b] || '',
    bas = !ote.length && ad.length > 4 ? LN.find(l => l.s === o && l.c === id && l.k === 'ok' && l.b && l.b !== b && (' ' + norm(l.t) + ' ').includes(' ' + ad + ' ')) : null, gec = ic || bas;   // aynı türde: "Nefes" makarnası Mentos "Nefes Tazeleyici" değildir
  if (gec) return '<ul class="ls">' + lineRow(gec, []) + '</ul><p class="xc">' + SRCN[o] + (bas ? ' bu markayı ayrıca yazmıyor; adı ' + esc(BN[bas.b] || bas.b) + ' markasının bu satırında geçiyor.' : ' bu türü ayrı bir başlıkta yazmıyor; yalnız bu satırda geçiyor.') + ' Ürün aynı mı, paketten bakın.</p>';
  return '<p class="xc">' + SRCN[o] + ' listesinde bu markanın ' + (ote.length ? esc(CAT[id].n.split(' (')[0]) + ' kaydı yok.' : 'hiç kaydı yok.') + ne +
    (!ne && ote.some(l => l.k === 'read') ? ' ' + SRCN[o] + ' bu marka için “etiketini okuyun” diyor.' : '') + '</p>';
}
// toks: kategoriye aramadan gelindiyse aranan sözcükler. Birden çok türü toplayan kategoride ("Soslar (soya sosu dahil)",
// "Jambon, kavurma, füme et") yalnız aranan türü yazan markalar gösterilir; kalanı "Tümünü göster" ile açılır.
function catView(id, fromSearch, toks){
  const c = CAT[id]; if (!c) return '';
  const ls = CATL[id] || [], P = (toks || []).filter(t => !BOS.test(t));
  // tek türlü kategoride süzmeye gerek yok: "mısır unu" araması MISIR UNU başlığının tamamıdır
  const tw = c.tur.q.concat(c.tur.h, c.tur.a), suz = P.length > 0 && c.d !== 'ilac' && !(c.tur.h.length && P.every(t => tokMatch(t, tw)));
  const bs = new Map(), hepsi = new Set();
  ls.forEach(l => { if (!l.b || l.k === 'note') return; hepsi.add(l.b); if (suz && !bag(l, P)) return; if (!bs.has(l.b)) bs.set(l.b, []); bs.get(l.b).push(l); });
  const sec = {cf:[], dk:[], both:[], gz:[], yz:[], sart:[], mixed:[], part:[], ist:[], ank:[], read:[], chd:[], warn:[]};
  bs.forEach((lst, b) => sec[lst.length === (LBY[b] || []).filter(l => l.c === id && l.k !== 'note').length ? groupStatus(b, id) : durum(lst)].push(b));   // süzülmemişse ana sayfadaki sayılarla aynı kural
  for (const k in sec) sec[k].sort((a, b) => (BN[a] || a).localeCompare(BN[b] || b, 'tr'));
  const notes = ls.filter(l => l.k === 'note');
  const n = Object.fromEntries(Object.entries(sec).map(([k, a]) => [k, a.length]));
  let h = (fromSearch ? '' : '<button class="back" data-back="1">' + ICON.back + (history.state && history.state.gk === 'kat' && history.state.q ? 'Aramaya dön' : 'Tüm kategoriler') + '</button>') +
    '<h2>' + esc(c.n) + '</h2>' + (() => { const ps = [[n.cf, 'marka çelişkili'], [n.dk, 'markanın bazı ürünleri glutenli'], [n.both, 'marka iki listede'], [n.gz, 'marka iki listede, yalnız “glutensiz” çeşidi'], [n.yz, 'marka iki listede, yalnız adı yazan ürünleri'], [n.sart, 'marka iki listede, şartlı'], [n.mixed, 'marka karışık'], [n.part, 'marka iki listede ama ürünler farklı'], [n.ist, 'sadece İstanbul'], [n.ank, 'sadece Ankara'], [n.chd, 'yalnız Çölyak Hastaları (bilgi)']].filter(x => x[0]).map(x => x[0] + ' ' + x[1]); return ps.length ? '<p class="small">' + ps.join(' · ') + '</p>' : ''; })();
  if (notes.length) h += notes.filter(nn => KAYNAK(nn.s)).concat(notes.filter(nn => !KAYNAK(nn.s))).map(nn => '<div class="note' + (nn.af === 1 && KAYNAK(nn.s) ? ' af' : '') + (KAYNAK(nn.s) ? '' : ' bilgi') + '"><span class="src">' + SRC[nn.s] + '</span>' + decorate(nn.t) + '</div>').join('');
  if (!fromSearch) h += usCatBlock(c);  // aramadan gelindiyse eşleşmeler zaten yukarıda
  const block = (key, title) => {
    if (!sec[key].length) return '';
    return '<div class="sec" role="heading" aria-level="2"><span>' + title + '</span><span>' + sec[key].length + '</span></div><div class="card">' +
      sec[key].map(b => {
        const lst = bs.get(b).slice().sort(lineOrder);
        const open = st.open.has(id + '|' + b);
        return '<button class="brow" data-ob="' + esc(id + '|' + b) + '" aria-expanded="' + open + '"><span class="lft"><span class="bn">' + esc(BN[b] || b) + '</span>' + onizle(b, lst) + '</span>' + chip(key) + '</button>' +
          (open ? '<div class="bdet"><ul class="ls">' + lst.map(l => lineRow(l, [])).join('') + '</ul>' + otekiListe(b, id, lst) + markaNotu(b, lst) + cokMarka(b, lst) + '</div>' : '');
      }).join('') + '</div>';
  };
  h += block('cf', 'Dernekler çelişiyor') + block('dk', 'Dikkat: bazı ürünleri glutenli') + block('both', 'İki listede de') + block('gz', 'İki listede: paketinde “glutensiz” yazan çeşidi') + block('yz', 'İki listede: yalnız adı yazan ürünler') + block('sart', 'İki listede, şartlı') + block('mixed', 'Karışık: bazı ürünleri tek listede') + block('part', 'Marka iki listede, ürünler farklı') + block('ist', 'Sadece İstanbul') + block('ank', 'Sadece Ankara') + block('read', 'Etiketi okunarak alınacak') + block('chd', 'Yalnız Çölyak Hastaları listesinde (bilgi)') + block('warn', 'Uyarılar');
  if (bs.size < hepsi.size) h += '<p class="addline"><button class="lnk" data-cat="' + id + '">' + esc(c.n) + ': tümünü göster (' + hepsi.size + ' marka)</button></p>';
  return h;
}
