// Glutensiz Kontrol — Yönlendirme, gezinti (geri hareketi, ana sayfaya dönüş), dokunma ve klavye olayları, açılış.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- yönlendirme
let rotaHash = null;  // son çizilen ekranın adresi: bir geçişte ekran iki kez çizilmesin
function route(){
  if (!D) return;  // liste daha gelmedi
  rotaHash = location.hash;
  const hsh = rotaHash.slice(1);
  if (rotaHash === DGS){
    st.view = 'dgs';
    if (st.dom !== st.pick){ st.dom = st.pick; drawTabs(); }
    out.innerHTML = degisenler();
  } else if (hsh === 'k-dogal'){   // liste kategorisi değil, onun gibi açılır (dogal.js)
    st.view = 'cat'; st.cat = null;
    if (st.dom !== 'gida'){ st.dom = 'gida'; drawTabs(); }
    out.innerHTML = dogalSayfa();
  } else if (hsh.startsWith('k-') && CAT[hsh.slice(2)]){
    st.view = 'cat'; st.cat = hsh.slice(2);
    const d = CAT[st.cat].d; if (d !== st.dom){ st.dom = d; drawTabs(); }
    out.innerHTML = catView(st.cat, false);
  } else {
    st.view = st.q ? 'search' : 'home';
    if (st.q) results(st.q);
    else { if (st.dom !== st.pick){ st.dom = st.pick; drawTabs(); } home(); }
  }
  document.body.classList.toggle('icerde', st.view !== 'home');  // arama kutusunda ← ve altta "Yeni arama"
}

// ---- gezinti
// Her ekran geçmişte bir adımdır: ana sayfa → arama {gk:'ara', q} → kategori #k-… {gk:'kat', q}; Değişenler #degisenler {gk:'dgs'}.
// Sonuçlardan açılan marka da (yeni arama) ve satırına dokunulup açılan marka da ({…, ac: açık satırlar}) adımdır: geri hareketi
// ana sayfaya değil, bir önceki sonuçlara ya da kategoriye, dokunulan yere döner.
// d: ana sayfanın kaç adım üstünde olunduğu; y: o adımdan ayrılırken sayfanın kaydırma yeri (geri gelince aynı yer).
// Böylece iPhone'da ekranın sol kenarından sağa kaydırınca (Android'de geri tuşuyla) bir önceki ekrana dönülür.
// ←, başlık ve "Yeni arama" doğrudan ana sayfaya götürür; geride boşa giden adım bırakmaz.
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
const DGS = '#degisenler';
const YOL = () => location.pathname + location.search;
const derin = () => (history.state && history.state.d) || 0;
let tmr, geriT, simdiki = null, bizGeri = false, donusY = 0, sekmeDonus = false, yIlk = null, yOdak = 0;
const kaydir = y => window.scrollTo(0, y);
function adimYaz(yeni, s, url){
  history[yeni ? 'pushState' : 'replaceState'](s, '', url);
  simdiki = {s: history.state, u: location.href};  // açık pencere varken gelen geri hareketini geri almak için
}
function adimAc(s, url){
  const o = history.state || {};
  adimYaz(false, Object.assign({}, history.state, {y: Math.round(yIlk === null ? window.scrollY : yIlk)}), location.href);
  yIlk = null;
  adimYaz(true, Object.assign({d: derin() + 1}, o.onceDom ? {onceDom: o.onceDom} : {}, s), url);
}
const sekmeSec = d => { st.pick = st.dom = d; lsSet('gk-dom', d); drawTabs(); };
// ürün aramasından "Mekânlar sekmesinde gör" ile gelindiyse ana sayfaya dönerken ürünlerin sekmesi geri gelir
const sekmeGeri = () => { const o = (history.state || {}).onceDom; if (o && o !== st.pick) sekmeSec(o); };
function geriGit(n, y = 0){  // sayfanın kendi istediği geri adımı; ekranı popstate çizer, y: varınca durulacak yer
  bizGeri = true; donusY = y; clearTimeout(geriT); geriT = setTimeout(() => { bizGeri = false; if (dgsBekle){ dgsBekle = false; if (location.hash !== DGS) dgsAc(); } }, 1500);
  history.go(-n);
}
function aramaYaz(q){
  qi.value = q; st.q = q; st.noAuto = false; st.open.clear();
  clearB.classList.toggle('on', !!q); document.body.classList.toggle('searching', !!q.trim());
}
// arama kutusu değişince: ilk harfte yeni adım açılır, yazdıkça aynı adım güncellenir
function aramaAdimi(){
  const s = history.state || {}, d = s.d || 0, q = st.q;
  if (q.trim()){
    if (s.gk === 'ara' || location.hash) adimYaz(false, {gk: 'ara', q, d}, YOL());
    else adimAc({gk: 'ara', q}, YOL());
  } else if (s.gk === 'ara' || location.hash){
    if (s.gk === 'ara' && d > 0 && history.length > d) geriGit(d);  // arama silindi: ana sayfaya dönülür, geride boşa giden adım kalmaz
    else adimYaz(false, d ? {gk: 'ara', q: '', d} : null, YOL());
  }
}
// sonuçlardaki bir markaya, öneriye ya da son aramalardan birine dokunuldu: yeni adım, sayfanın başından.
// Boş ya da hiç sonucu olmayan arama (yazım hatası) geri dönülecek yer değildir: üstüne yazılır
function aramaAc(q){
  clearTimeout(tmr);
  const s = history.state || {};
  if (s.gk === 'ara' && (!st.q.trim() || st.sonucsuz)) adimYaz(false, {gk: 'ara', q, d: s.d || 0}, YOL());
  else adimAc({gk: 'ara', q}, YOL());
  aramaYaz(q); route(); kaydir(0);
}
const satirBul = k => document.querySelector('[data-ob="' + CSS.escape(k) + '"], [data-brand="' + CSS.escape(k) + '"]');
const yeri = e => { let y = 0; for (; e; e = e.offsetParent) y += e.offsetTop; return y; };   // sayfadaki yeri; belirme hareketi (transform) yanıltmasın
// marka satırını aç ya da kapat. İlk açılan satır bir adım ekler, sonrakiler aynı adıma yazılır: geri hareketi hepsini kapatır.
// Açık satır elle kapatılıp hiç açık kalmazsa o adım da geri alınır, sayfa yerinde kalır.
// son, ust: en son dokunulan satır ve ekranda durduğu yer; geri gelince o satır yine orada durur (üstündekiler kapanınca yeri kayar)
function satirAc(k){
  const s = history.state || {}, y = window.scrollY, b0 = satirBul(k), kapandi = st.open.delete(k);
  if (!kapandi) st.open.add(k);
  const ac = [...st.open], iz = {ac, son: k, ust: b0 ? Math.round(yeri(b0) - y) : 0};
  if (kapandi && !ac.length && s.ac) return geriGit(1, y);
  if (s.ac) adimYaz(false, Object.assign({}, s, iz), location.href);
  else if (s.gk && !kapandi) adimAc(Object.assign({}, s, iz, {d: derin() + 1}), location.href);   // adresle açılmış kategoride (adım yok) yalnız açılır
  route(); kaydir(y);
  const b = satirBul(k);
  if (b) b.focus({preventScroll: true});   // ekran okuyucu dokunulan satırda kalsın
}
// ana sayfa: arama temizlenir, sayfanın başına gidilir
function eveDon(){
  if (bizGeri) return;  // dönüş zaten yolda
  clearTimeout(tmr);
  if (st.q.trim()) recentSave(st.q);
  sekmeGeri(); aramaYaz('');
  const d = derin();
  if (d > 0 && history.length > d) return geriGit(d);
  if (location.hash || history.state) adimYaz(false, null, YOL());
  route(); kaydir(0);
}
// ---- Değişenler: ana sayfadaki "Tamamını gör" ya da bildirime dokunmak açar; o anki ekranın üstüne bir adım olarak gelir, geri hareketi oraya döner
let dgsT = 0, dgsBekle = false;  // en son ne zaman istendi · ana sayfaya dönüş yoldayken istendiyse dönüş bitince açılır
function dgsAc(){
  dgsT = Date.now();
  if (bizGeri){ dgsBekle = true; return; }
  clearTimeout(tmr);
  if (st.q.trim()) recentSave(st.q);
  temizPencereler();
  if (location.hash !== DGS){ adimAc({gk: 'dgs'}, DGS); aramaYaz(''); }  // önce adım: arama temizlenince sayfanın boyu, kaydırma yeri değişir
  route(); kaydir(0);
}
// bildirimden gelindi: liste yeni değişmiş olmalı, elimizdeki eskiyse hemen tazele (30 dakikalık arayı bekleme)
const dgsTazele = () => { if (D){ durumAl(); listeyiTazele(); } };
// iPhone bildirimi service worker'a sormadan kendisi açabilir: uygulama açıkken adres dışarıdan #degisenler olur. O adım da bizim
// yazdığımız gibi işaretlenir; yoksa geri hareketi ve ← nereye döneceğini bilemez.
function dgsDisaridan(){
  if (location.hash !== DGS || (history.state && history.state.gk)) return false;
  const o = simdiki || {}, d = (o.s && o.s.d) || 0;
  adimYaz(false, {gk: 'dgs', d: o.u === location.href ? d : d + 1}, location.href);
  dgsT = Date.now(); if (bizGeri) dgsBekle = true;
  clearTimeout(tmr);
  if (st.q.trim()) recentSave(st.q);
  temizPencereler(); aramaYaz('');
  route(); kaydir(0); dgsTazele();
  return true;
}
// açık pencereler: içinde bir şey değiştirildiyse (yazı, seçim, düğme) kendiliğinden kapanmaz
const pencereler = () => [...document.querySelectorAll('dialog[open]')];
const kirli = () => pencereler().some(p => p.dataset.kirli);
const temizPencereler = () => { if (!kirli()) pencereler().forEach(p => p.close()); };  // yazılmış bir şey varsa pencere açık kalır, ekran arkasında değişir
function kirlet(e){
  const p = e.target.closest && e.target.closest('dialog');
  if (p && (e.type !== 'click' || e.target.closest('button:not([data-kapat]), input, select, textarea, label, [role=option], [data-kat]'))) p.dataset.kirli = '1';
}
['input', 'change', 'click'].forEach(t => document.addEventListener(t, kirlet, true));
document.addEventListener('close', e => { if (e.target.dataset) delete e.target.dataset.kirli; }, true);
// pencere kapanınca odak onu açan yere döner: ekran okuyucu kaldığı yerden devam eder (dokunmatikte iz bırakmaz)
let sonDokunulan = null;
document.addEventListener('pointerdown', e => { if (!e.target.closest('dialog')) sonDokunulan = e.target; }, true);
document.addEventListener('close', e => {
  if (e.target.tagName !== 'DIALOG') return;
  setTimeout(() => {  // tarayıcının kendi odak dönüşünden sonra; o zaten bir yere koyduysa dokunulmaz
    const a = document.activeElement, t = sonDokunulan;
    if ((a && a !== document.body) || !t || document.querySelector('dialog[open]')) return;
    const satir = t.closest && t.closest('.li[data-ln], .us-it[data-us]'), mn = !satir && t.closest && t.closest('[data-mn]');
    const hedef = satir ? document.querySelector(satir.dataset.ln ? '.li[data-ln="' + satir.dataset.ln + '"] .tpk' : '.us-it[data-us="' + satir.dataset.us + '"] .tpk')
      : mn && !document.contains(t) ? document.querySelector('button.vn-b[data-mn="' + (+mn.dataset.mn) + '"]')   // kart yeniden çizildi: aynı mekânın "Gittik" düğmesi
      : (document.contains(t) && t.closest ? t.closest('button, a[href], input, summary') : null);
    if (hedef) hedef.focus({preventScroll: true});
  }, 0);
}, true);
window.addEventListener('popstate', () => {
  if (dgsDisaridan()) return;
  clearTimeout(tmr); clearTimeout(geriT);
  const biz = bizGeri; bizGeri = false;
  if (!biz && pencereler().length){
    // açık pencere varken geri hareketi (iPhone'da kenardan kaydırma) yalnızca pencereyi kapatır, ekran yerinde kalır;
    // pencerede yazılmış bir şey varsa pencere de açık kalır
    adimYaz(true, simdiki.s, simdiki.u);
    if (!kirli()) pencereler().forEach(p => p.close());
    return;
  }
  const s = history.state || {}, cikan = (simdiki && simdiki.s) || {};
  simdiki = {s: history.state, u: location.href};
  if (s.dom && s.dom !== st.pick) sekmeSec(s.dom);   // Mekânlar'dan ürün sonuçlarına dönüş
  if (biz && !s.gk && qi.value.trim()){ st.q = qi.value; aramaAdimi(); route(); return; }  // silip hemen yeniden yazmaya başladıysa
  aramaYaz(s.gk ? s.q || '' : '');
  if (biz && sekmeDonus) st.noAuto = !!st.q;
  sekmeDonus = false;
  (s.ac || []).forEach(k => st.open.add(k));
  route();
  // açılan markalar kapandıysa (geri) ya da yeniden açıldıysa (ileri) son dokunulan satır ekranda durduğu yere gelir
  const iz = biz ? {} : cikan.son && !s.ac && (cikan.d || 0) - (s.d || 0) === 1 ? cikan : s.son && s.y === undefined ? s : {}, sat = iz.son && satirBul(iz.son);
  kaydir(biz ? donusY : sat ? yeri(sat) - iz.ust : s.y || 0);
  if (dgsBekle){ dgsBekle = false; dgsAc(); }
});
window.addEventListener('hashchange', () => { if (location.hash !== rotaHash && !dgsDisaridan()) route(); });
// uygulamaya dönünce: 2 dakikadan uzun arka planda kaldıysa temiz ana sayfa (markette sıradaki ürüne hazır).
// Kısa geçişlerde (mesaja bakıp dönmek) ekran olduğu gibi kalır. Bildirime dokunup dönüldüyse açılan "Değişenler" silinmez
// (bildirimin isteği ile uygulamanın öne gelmesi hangi sırayla gelirse gelsin). 30 dakikadan uzun aradan sonra son kontrol yeniden sorulur.
const TAZE_MS = 120000;
let gizlendi = 0;
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'hidden'){ gizlendi = Date.now(); lsSet('gk-gizli', String(gizlendi)); return; }
  const ara = gizlendi ? Date.now() - gizlendi : 0;
  gizlendi = 0;
  showUpd();   // sunucuya ulaşılamasa da "kaç gün önce" doğru olsun
  if (ara > DURUM_SIK && D) durumAl(); else durumTazele();
  if (ara <= TAZE_MS || !D || kirli() || Date.now() - dgsT < 5000) return;
  pencereler().forEach(p => p.close());
  eveDon();
});
$('#geri').addEventListener('click', eveDon);
$('#ana').addEventListener('click', e => { e.preventDefault(); eveDon(); });
$('#yeni').addEventListener('click', () => { eveDon(); qi.focus(); });  // başparmağın ulaştığı yerde: aramayı temizle, klavyeyi aç

// ---- arama kutusu
qi.addEventListener('input', () => {
  if (qi.value === st.q) return;   // yazı değişmeden gelen haber (klavye kapanırken olabiliyor) sayfayı oynatmasın
  // üst bölüm küçülmeden önceki yer: geri gelince oraya dönülür (kutuya dokununca tarayıcı sayfayı biraz kaydırabilir, o sayılmaz)
  if (!document.body.classList.contains('searching')) yIlk = Math.abs(window.scrollY - yOdak) < 200 ? yOdak : window.scrollY;
  st.q = qi.value; st.noAuto = false; clearB.classList.toggle('on', !!st.q); st.open.clear();
  document.body.classList.toggle('searching', !!st.q.trim());
  clearTimeout(tmr); tmr = setTimeout(() => { aramaAdimi(); yIlk = null; route(); kaydir(0); }, 90);   // cevap en üstteki karttır
});
qi.addEventListener('keydown', e => { if (e.key === 'Enter'){ recentSave(qi.value); qi.blur(); } });
// yazarken alttaki "Yeni arama" gizlenir (klavyenin üstünde boşuna durmasın)
qi.addEventListener('focus', () => { yOdak = window.scrollY; document.body.classList.add('yaziyor'); });
qi.addEventListener('blur', () => {
  setTimeout(() => { if (document.activeElement !== qi) document.body.classList.remove('yaziyor'); }, 200);  // × düğmesinde göz kırpmasın
  if (st.q.trim()) recentSave(st.q);
});
clearB.addEventListener('click', () => { recentSave(st.q); aramaYaz(''); aramaAdimi(); route(); qi.focus(); });
// sekme seçimi: kullanıcının tercihi (kalıcı); o anki aramada otomatik geçiş yapılmaz
function pickDom(d){
  st.open.clear();
  st.pick = st.dom = d; st.noAuto = !!st.q; lsSet('gk-dom', d);
  drawTabs();
  const s = history.state || {};
  if (s.dom || s.onceDom) adimYaz(false, Object.assign({}, s, {dom: d, onceDom: undefined}), location.href);   // sekmeyi kendi seçti
  if (s.ac && !location.hash){ sekmeDonus = true; return geriGit(1); }   // sonuçlarda açık marka vardı: adımı da kapanır
  if (location.hash){ const n = derin(); adimYaz(false, st.q.trim() || n ? {gk: 'ara', q: st.q, d: n} : null, YOL()); }  // kategori kapanır
  route();
}
$('#tabs').addEventListener('click', e => {
  const b = e.target.closest('[data-dom]'); if (!b || !D) return;
  pickDom(b.dataset.dom);
});
out.addEventListener('click', e => {
  // ürün satırına dokununca tepki penceresi (düğme ve bağlantılar hariç)
  const rxEl = e.target.closest('.li[data-ln], .us-it[data-us]');
  if (rxEl && (!e.target.closest('button, a, summary') || e.target.closest('.tpk'))){
    if (st.q.trim()) recentSave(st.q);
    if (rxEl.dataset.ln) openTp('l', +rxEl.dataset.ln); else openTp('b', +rxEl.dataset.us);
    return;
  }
  const t = e.target.closest('button,[data-cat]'); if (!t) return;
  if (t.dataset.bld){ bildirimTikla(t.dataset.bld); return; }  // en başta: iPhone bildirim iznini yalnız dokunuşun içinde sorar
  if (st.q.trim()) recentSave(st.q);  // sonuçla ilgilenildi: aramayı son aramalara ekle
  if (usClick(t)) return;
  if (t.dataset.dgs){ dgsAc(); return; }                                                 // "Tamamını gör" → Değişenler
  if (t.dataset.dgq){                                                                    // Değişenler'de satır: markası, kendi sekmesinde aranır; geri hareketi listeye döner
    const d = t.dataset.dgd; if (d && d !== st.pick){ st.pick = st.dom = d; lsSet('gk-dom', d); drawTabs(); }
    aramaAc(t.dataset.dgq); return;
  }
  if (t.dataset.sonsil){ lsSet(sonKey(), null); route(); return; }
  if (t.dataset.il){ st.il = t.dataset.il; lsSet('gk-il', st.il); route(); return; }   // mekânlar: şehir
  if (t.dataset.mq){                                                                    // ürün aramasından mekânlar sekmesine; geri hareketi ürün sonuçlarına döner
    const once = st.pick;
    adimYaz(false, Object.assign({}, history.state, {dom: once}), location.href);
    adimAc({gk: 'ara', q: st.q}, YOL()); pickDom('mekan');
    adimYaz(false, Object.assign({}, history.state, {dom: 'mekan', onceDom: once}), location.href);
    kaydir(0); return;
  }
  if (t.dataset.mn){ openMn(+t.dataset.mn); return; }                                    // mekân notu: gittik, güvenliydi / bize dokundu
  if (t.dataset.cat){ st.open.clear(); adimAc({gk: 'kat', q: st.q}, '#k-' + t.dataset.cat); route(); kaydir(0); return; }
  if (t.dataset.back){ const n = (history.state || {}).ac ? 2 : 1; if (derin() >= n) history.go(-n); else eveDon(); return; }  // "Tüm kategoriler" / "Aramaya dön": açık satırın adımı da geçilir
  if (t.dataset.q){ aramaAc(t.dataset.q); return; }
  if (t.dataset.dom){ pickDom(t.dataset.dom); return; }
  if (t.dataset.brand || t.dataset.ob){ satirAc(t.dataset.brand || t.dataset.ob); return; }   // "Tüm kategoriler (9)" · kategorideki marka satırı
});
out.addEventListener('toggle', e => { if (e.target.classList && e.target.classList.contains('key')) st.keyOpen = e.target.open; }, true);
const bar = $('#bar');
// Sayfa hızla sıçrarsa tarayıcı birkaç haberi birlikte verir: geçerli olan sonuncusudur.
function ustKenar(haber){
  const kaydi = !haber[haber.length - 1].isIntersecting;
  bar.classList.toggle('stuck', kaydi);
  document.body.classList.toggle('asagi', kaydi);  // sayfa kaydırıldı: altta "Yeni arama"
}
const io = new IntersectionObserver(ustKenar, {rootMargin:'-1px 0px 0px 0px'});
io.observe(document.querySelector('header.top'));
// üstteki çubuğun yüksekliği: sayfanın kendisi bir yeri gösterirken o yer çubuğun altında kalmasın (html scroll-padding)
if (window.ResizeObserver) new ResizeObserver(() => document.documentElement.style.setProperty('--bar', bar.offsetHeight + 'px')).observe(bar);
// iPhone uzun süre arka planda kalan uygulamayı kapatıp yeniden açabilir: o zaman da 2 dakikadan uzun aradan sonra
// son ekran değil ana sayfa açılır. Tarayıcıda açılan kategori adresi (paylaşılan bağlantı) olduğu gibi kalır.
// İşaretsiz #degisenler'e dokunulmaz: uygulamayı bildirim açmıştır.
if (STANDALONE && ((history.state && history.state.gk) || (location.hash && location.hash !== DGS)) && Date.now() - (+lsGet('gk-gizli') || 0) > TAZE_MS) history.replaceState(null, '', YOL());
if (location.hash === DGS && !(history.state && history.state.gk)){  // altına ana sayfa adımı konur: geri hareketi ve ← ana sayfaya döner
  history.replaceState(null, '', YOL()); history.pushState({gk: 'dgs', d: 1}, '', DGS);
}
simdiki = {s: history.state, u: location.href};
{ // sayfa yenilendiyse arama ve açık markalar yerinde kalır
  const s = history.state || {};
  if (s.gk && s.q) aramaYaz(s.q);
  (s.ac || []).forEach(k => st.open.add(k));
}
// uygulama açıkken bildirime dokunuldu (service worker'ın iletisi)
ekranAc = h => { if (h === DGS){ dgsAc(); dgsTazele(); } else { temizPencereler(); eveDon(); } };
if (EKRAN){ ekranAc(EKRAN.hash); EKRAN = null; }
// liste gelmeden önce sekmeleri ve üst bölümü çiz: liste gelince sayfa kaymasın
drawTabs();
out.innerHTML = recentRow() + legend() + '<div class="loading">Listeler yükleniyor…</div>';
load();
