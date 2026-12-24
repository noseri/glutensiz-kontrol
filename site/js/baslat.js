// Glutensiz Kontrol — Yönlendirme, gezinti (geri hareketi, ana sayfaya dönüş), dokunma ve klavye olayları, açılış.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → tepki → bildirim → gorunum → baslat.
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
// d: ana sayfanın kaç adım üstünde olunduğu; y: o adımdan ayrılırken sayfanın kaydırma yeri (geri gelince aynı yer).
// Böylece iPhone'da ekranın sol kenarından sağa kaydırınca (Android'de geri tuşuyla) bir önceki ekrana dönülür.
// ←, başlık ve "Yeni arama" doğrudan ana sayfaya götürür; geride boşa giden adım bırakmaz.
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
const DGS = '#degisenler';
const YOL = () => location.pathname + location.search;
const derin = () => (history.state && history.state.d) || 0;
let tmr, geriT, simdiki = null, bizGeri = false, atla = false;
function kaydir(y){ if (Math.round(window.scrollY) !== Math.round(y)) atla = true; window.scrollTo(0, y); }  // sayfanın kendi kaydırması
function adimYaz(yeni, s, url){
  history[yeni ? 'pushState' : 'replaceState'](s, '', url);
  simdiki = {s: history.state, u: location.href};  // açık pencere varken gelen geri hareketini geri almak için
}
function adimAc(s, url){
  adimYaz(false, Object.assign({}, history.state, {y: Math.round(window.scrollY)}), location.href);
  adimYaz(true, Object.assign({d: derin() + 1}, s), url);
}
function geriGit(n){  // sayfanın kendi istediği geri adımı; ekranı popstate çizer
  bizGeri = true; clearTimeout(geriT); geriT = setTimeout(() => { bizGeri = false; if (dgsBekle){ dgsBekle = false; if (location.hash !== DGS) dgsAc(); } }, 1500);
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
    if (s.gk === 'ara' && d === 1) geriGit(1);  // arama silindi: ana sayfaya dönülür, geride boş adım kalmaz
    else adimYaz(false, d ? {gk: 'ara', q: '', d} : null, YOL());
  }
}
// ana sayfa: arama temizlenir, sayfanın başına gidilir
function eveDon(){
  if (bizGeri) return;  // dönüş zaten yolda
  clearTimeout(tmr);
  if (st.q.trim()) recentSave(st.q);
  aramaYaz('');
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
  const s = history.state || {};
  simdiki = {s: history.state, u: location.href};
  if (biz && !s.gk && qi.value.trim()){ st.q = qi.value; aramaAdimi(); route(); return; }  // silip hemen yeniden yazmaya başladıysa
  aramaYaz(s.gk ? s.q || '' : '');
  route();
  kaydir(biz ? 0 : s.y || 0);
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
// "Yeni arama" esner: kaydırırken yalnızca simge kalır (içeriği daha az kapatır); yavaşlayınca, durunca ya da
// yavaşça yukarı çıkınca yazısı geri gelir. Hızlar px/ms; aradaki hızlarda olduğu gibi kalır (titremesin).
// Hareketin azaltılmasını isteyen telefonda hep açık durur.
const yeniB = $('#yeni'), azHareket = matchMedia('(prefers-reduced-motion: reduce)');
let ySon = window.scrollY, tSon = 0, hiz = 0, durT;
function esnet(dar){ if (yeniB.classList.contains('dar') !== dar) yeniB.classList.toggle('dar', dar); }
window.addEventListener('scroll', () => {
  const t = performance.now(), y = window.scrollY, dy = y - ySon, dt = t - tSon;
  ySon = y; tSon = t;
  clearTimeout(durT); durT = setTimeout(() => { hiz = 0; esnet(false); }, 200);  // durdu
  if (atla || azHareket.matches || dt > 120 || Math.abs(dy) > 500){ atla = false; hiz = 0; return; }  // sayfanın kendi kaydırması ya da ilk hareket
  hiz = hiz * 0.55 + dy / Math.max(dt, 8) * 0.45;  // yumuşatılmış hız: + aşağı, − yukarı
  if (hiz > 0.45 || hiz < -0.9) esnet(true);
  else if (hiz < 0.2 && hiz > -0.5) esnet(false);
}, {passive: true});

// ---- arama kutusu
qi.addEventListener('input', () => {
  st.q = qi.value; st.noAuto = false; clearB.classList.toggle('on', !!st.q); st.open.clear();
  document.body.classList.toggle('searching', !!st.q.trim());
  clearTimeout(tmr); tmr = setTimeout(() => { aramaAdimi(); route(); }, 90);
});
qi.addEventListener('keydown', e => { if (e.key === 'Enter'){ recentSave(qi.value); qi.blur(); } });
// yazarken alttaki "Yeni arama" gizlenir (klavyenin üstünde boşuna durmasın)
qi.addEventListener('focus', () => document.body.classList.add('yaziyor'));
qi.addEventListener('blur', () => {
  setTimeout(() => { if (document.activeElement !== qi) document.body.classList.remove('yaziyor'); }, 200);  // × düğmesinde göz kırpmasın
  if (st.q.trim()) recentSave(st.q);
});
clearB.addEventListener('click', () => { recentSave(st.q); aramaYaz(''); aramaAdimi(); route(); qi.focus(); });
// sekme seçimi: kullanıcının tercihi (kalıcı); o anki aramada otomatik geçiş yapılmaz
function pickDom(d){
  st.pick = st.dom = d; st.noAuto = !!st.q; lsSet('gk-dom', d);
  drawTabs();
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
    adimAc({gk: 'ara', q: t.dataset.dgq}, YOL()); aramaYaz(t.dataset.dgq); route(); kaydir(0); return;
  }
  if (t.dataset.sonsil){ lsSet(sonKey(), null); route(); return; }
  if (t.dataset.il){ st.il = t.dataset.il; lsSet('gk-il', st.il); route(); return; }   // mekânlar: şehir
  if (t.dataset.mq){ pickDom('mekan'); kaydir(0); return; }                             // ürün aramasından mekânlar sekmesine
  if (t.dataset.mn){ openMn(+t.dataset.mn); return; }                                    // mekân notu: gittik, güvenliydi / bize dokundu
  if (t.dataset.cat){ adimAc({gk: 'kat', q: st.q}, '#k-' + t.dataset.cat); route(); kaydir(0); return; }
  if (t.dataset.back){ if (derin() > 0) history.back(); else eveDon(); return; }  // "Tüm kategoriler" / "Aramaya dön"
  if (t.dataset.q){ qi.value = t.dataset.q; qi.dispatchEvent(new Event('input')); return; }
  if (t.dataset.dom){ pickDom(t.dataset.dom); return; }
  if (t.dataset.brand){ st.open.add(t.dataset.brand); route(); return; }
  if (t.dataset.ob){ const k = t.dataset.ob; st.open.has(k) ? st.open.delete(k) : st.open.add(k); out.innerHTML = catView(st.cat || k.split('|')[0], st.view !== 'cat'); return; }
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
// uygulama açıkken bildirime dokunuldu (service worker'ın iletisi)
ekranAc = h => { if (h === DGS){ dgsAc(); dgsTazele(); } else { temizPencereler(); eveDon(); } };
if (EKRAN){ ekranAc(EKRAN.hash); EKRAN = null; }
// liste gelmeden önce sekmeleri ve üst bölümü çiz: liste gelince sayfa kaymasın
drawTabs();
out.innerHTML = recentRow() + legend() + '<div class="loading">Listeler yükleniyor…</div>';
load();
