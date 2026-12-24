// Glutensiz Kontrol — Bildirimler: liste değişince telefona haber (Web Push); sorma kartı, açma, kapatma, deneme, sessiz bakım.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- bildirimler: yalnız şifresi girilmiş telefonda ve sunucu açık anahtarını (VAPID) gönderiyorsa görünür (US.bildirim)
// Aboneliği tarayıcı tutar. 'gk-bildirim' onun özetidir: {adres, anahtar, gun: sunucuya en son bildirildiği gün, dustu?}; kayıt yoksa
// bildirim kapalıdır. iPhone'da yalnız ana ekrana eklenmiş uygulamada çalışır (iOS 16.4 ve sonrası).
const BLD_SURUYOR = {ac: 'Açılıyor…', kapat: 'Kapatılıyor…', dene: 'Gönderiliyor…'};
let bldIs = '', bldHata = '', bldSira = Promise.resolve();   // süren iş ('ac', 'kapat', 'dene') · son hata · abonelik işlerinin sırası
function bldKayit(){ try { const k = JSON.parse(lsGet('gk-bildirim') || 'null'); return k && k.adres ? k : null; } catch (e) { return null; } }
const bldDustu = () => { const k = bldKayit(); if (k) lsSet('gk-bildirim', JSON.stringify(Object.assign(k, {dustu: 1}))); };   // artık bildirim gelmiyor: "açık" görünmesin
const bldDestek = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
// bu telefonda: '' görünmez · 'acik' · 'kapali' açılabilir · 'red' izin verilmemiş · 'ekle' iPhone'da ana ekrana eklenmemiş · 'yok' desteklenmiyor
function bldDurum(){
  if (!KIS() || !US.bildirim) return '';
  if (IOS && !STANDALONE) return 'ekle';
  if (!bldDestek()) return 'yok';
  if (Notification.permission === 'denied') return 'red';
  const k = bldKayit();
  return k && !k.dustu && Notification.permission === 'granted' ? 'acik' : 'kapali';
}
const bldAyar = () => IOS ? 'Ayarlar → Bildirimler → Glutensiz' : 'tarayıcının site ayarları';

// ---- görünüm
const bldDugme = (is, ad, sinif) => '<button type="button" class="' + sinif + '" data-bld="' + is + '"' + (bldIs ? ' aria-disabled="true"' : '') + '>' + (bldIs === is ? BLD_SURUYOR[is] : ad) + '</button>';
const bldAlt = (...d) => '<p class="err" role="alert">' + esc(bldHata) + '</p><div class="acts">' + d.join('') + '</div>';
// ana sayfada bir kez sorulan kart: yalnız bildirim bu telefonda gerçekten açılabilecekse
function bildirimKart(){
  if (bldDurum() !== 'kapali' || lsGet('gk-bildirim-sor') === 'hayir') return '';
  return '<article class="card bld"><div class="verdict"><span class="dot" aria-hidden="true">' + ICON.zil + '</span><div><p class="vt" role="heading" aria-level="2">Liste değişince haber verelim mi?</p>' +
    '<p class="vs">Bir ürün çıkarılınca, eklenince ya da değişince bu telefona bildirim gelir.</p></div></div>' +
    bldAlt(bldDugme('ac', 'Bildirimleri aç', 'btn'), bldDugme('sonra', 'Şimdi değil', 'btn2')) + '</article>';
}
// "Kaynaklar ve diğer bölümler" içindeki "Bildirimler" bölümü: duruma göre metin ve düğmeler
function bildirimIci(){
  const d = bldDurum();
  if (d === 'acik') return '<p><b>Bu telefonda açık.</b> Liste değişince bildirim gelir; bildirime dokununca değişenler açılır.</p>' + bldAlt(bldDugme('dene', 'Deneme gönder', 'btn2'), bldDugme('kapat', 'Kapat', 'btn2'));
  if (d === 'kapali') return '<p><b>Bu telefonda kapalı.</b> Açarsanız listelerde bir ürün çıkarılınca, eklenince ya da değişince bildirim gelir.</p>' + bldAlt(bldDugme('ac', 'Bildirimleri aç', 'btn'));
  if (d === 'red') return '<p><b>Bu telefonda kapalı:</b> bildirim izni verilmemiş.</p><p>Açmak için ' + (IOS ? 'iPhone’da <b>' + bldAyar() + '</b> yolundan “Bildirimlere İzin Ver”i açın' : bldAyar() + 'ndan bildirimlere izin verin') + ', sonra buraya dönün.</p>';
  if (d === 'ekle') return '<p>iPhone’da bildirimler yalnız ana ekrana eklenmiş uygulamada çalışır.</p><p>Safari’de Paylaş düğmesi → <b>Ana Ekrana Ekle</b>. Sonra uygulamayı ana ekrandan açıp şifrenizi girin; bildirimleri oradan açabilirsiniz.</p>';
  if (d === 'yok') return IOS ? '<p>Bildirimler için <b>iOS 16.4</b> ya da daha yenisi gerekir.</p><p>Güncellemek için: Ayarlar → Genel → Yazılım Güncelleme.</p>' : '<p>Bu tarayıcı bildirimleri desteklemiyor.</p>';
  return '';
}
const bildirimBolum = () => bldDurum() ? '<details class="fold"><summary>Bildirimler</summary><div class="fbody bld" id="bldB">' + bildirimIci() + '</div></details>' : '';
// kart ve bölüm yerinde yeniden çizilir (bütün sayfa çizilseydi açık bölümler kapanırdı); odak düğmede kalır
function bildirimCiz(){
  const a = document.activeElement, is = (a && a.dataset && a.dataset.bld) || '';
  [['#bldK', bildirimKart], ['#bldB', bildirimIci]].forEach(([s, ciz]) => {
    const el = $(s); if (!el) return;
    const odak = is && el.contains(a);
    el.innerHTML = ciz();
    if (odak){ const d = el.querySelector('[data-bld="' + is + '"]') || el.querySelector('button'); if (d) d.focus({preventScroll: true}); }
  });
}

// ---- abonelik
const bldSorun = (metin, durum) => Object.assign(new Error(metin), {metin, durum});
const bldSirala = fn => (bldSira = bldSira.then(fn, fn));   // abonelik işleri sırayla: bakım ile "Kapat" birbirine karışmasın
function bldSureli(p, ms, metin){
  let t;
  return Promise.race([p, new Promise((_, ret) => { t = setTimeout(() => ret(bldSorun(metin)), ms); })]).finally(() => clearTimeout(t));
}
async function bldIstek(yol, govde){
  const ctl = typeof AbortController === 'function' ? new AbortController() : null;
  const tm = setTimeout(() => { if (ctl) ctl.abort(); }, 10000);
  try {
    const r = await fetch(API + yol, {method: 'POST', headers: jsonH(), body: JSON.stringify(govde), signal: ctl ? ctl.signal : undefined});
    return {ok: r.ok, durum: r.status, j: await r.json().catch(() => ({}))};
  } catch (e) {
    throw bldSorun(e && e.name === 'AbortError' ? 'Sunucu yanıt vermedi; biraz sonra yeniden deneyin.' : netErr(e));
  } finally { clearTimeout(tm); }
}
const bldPush = async () => (await bldSureli(navigator.serviceWorker.ready, 10000, 'Bildirimler şu an açılamadı. Uygulamayı kapatıp açın, sonra yeniden deneyin.')).pushManager;
const bldBayt = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
// aboneliğin yapıldığı açık anahtar (tarayıcı söylemiyorsa bizim kayıttaki)
function bldAnahtar(ab){
  const b = ab.options && ab.options.applicationServerKey;
  return b ? btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') : (bldKayit() || {}).anahtar;
}
const bldCihaz = () => IOS ? (/iPhone|iPod/.test(navigator.userAgent) ? 'iPhone' : 'iPad') : /Android/.test(navigator.userAgent) ? 'Android' : 'Bilgisayar';
// telefonu abone yap (abonelik varsa onu kullan), sunucuya bildir, kaydet; anahtar değiştiyse ya da yenile istendiyse eskisi bırakılır
async function bldAbone(yenile){
  const anahtar = US.bildirim.anahtar, sifre = USKEY, eski = bldKayit(), pm = await bldPush();
  let ab = await pm.getSubscription();
  try {
    if (ab && (yenile || bldAnahtar(ab) !== anahtar)){ await ab.unsubscribe(); ab = null; }
    if (!ab) ab = await bldSureli(pm.subscribe({userVisibleOnly: true, applicationServerKey: bldBayt(anahtar)}), 20000, '')
      .catch(() => { throw bldSorun(navigator.onLine === false ? netErr() : 'Bildirim servisine ulaşılamadı; biraz sonra yeniden deneyin.'); });
    const k = ab.toJSON().keys, s = await bldIstek('/abone', {adres: ab.endpoint, p256dh: k.p256dh, auth: k.auth, cihaz: bldCihaz()});
    if (!s.ok) throw bldSorun(s.j.hata || 'Bildirimler açılamadı (hata ' + s.durum + '). Biraz sonra yeniden deneyin.', s.durum);
    if (USKEY !== sifre) throw bldSorun('Bu arada çıkış yapıldı.');
  } catch (e) {
    // yarım kalmasın: sunucunun bilmediği abonelik telefonda durmaz; kayıttaki abonelik artık yoksa kayıt "düştü" diye işaretlenir
    if (!eski || USKEY !== sifre){ if (ab) await ab.unsubscribe().catch(() => {}); }
    else if (!ab || ab.endpoint !== eski.adres) bldDustu();
    throw e;
  }
  lsSet('gk-bildirim', JSON.stringify({adres: ab.endpoint, anahtar, gun: bugun()}));
  if (eski && eski.adres !== ab.endpoint) bldIstek('/abone-sil', {adres: eski.adres}).catch(() => {});
}
// kayıt yokken telefonda kalmış abonelik (ör. internetsiz çıkış) bırakılır: "kapalı" yazıyorsa bildirim de gelmez
async function bldTemizle(){
  if (bldKayit() || !bldDestek() || Notification.permission !== 'granted') return;
  const reg = await navigator.serviceWorker.getRegistration(), ab = reg && await reg.pushManager.getSubscription();
  if (ab) await ab.unsubscribe();
}
// çıkışta ve izin kaldırılınca: kayıt silinir, abonelik hem telefondan hem sunucudan bırakılır; sonucu beklenmez (ağ yoksa çıkışı durdurmaz)
function bildirimBirak(){
  const k = bldKayit(); if (!k) return;
  lsSet('gk-bildirim', null);
  bldIstek('/abone-sil', {adres: k.adres}).catch(() => {});   // istek hemen, eldeki şifreyle kurulur; yanıtı 401 olsa da yeniden denenmez
  bldSirala(bldTemizle).catch(() => {});
}

// ---- düğmeler
// aynı anda tek iş; bitince kart ve bölüm yeniden çizilir, hata düğmenin üstünde yazar
async function bldYap(is, fn){
  bldIs = is; bldHata = ''; bildirimCiz();
  let kilit = false;
  try { await fn(); } catch (e) { kilit = e.durum === 401; bldHata = e.metin || netErr(e); }
  bldIs = '';
  if (kilit || !KIS()) bldHata = '';   // çıkış yapıldıysa eski hata yazısı sonraki girişe kalmasın
  if (kilit) return kilitle('Şifre tanınmadı; Giriş’ten yeniden girin.');
  bildirimCiz();
}
// Aç: iPhone izni yalnız dokunuşun içinde, hiçbir şey beklenmeden istenirse sorar; bu yüzden ilk iş izindir
function bildirimAc(){
  if (navigator.onLine === false){ bldHata = netErr(); return bildirimCiz(); }
  const izin = Notification.requestPermission();
  bldYap('ac', async () => {
    const i = await izin || Notification.permission;
    if (i === 'denied') return toast('İzin verilmedi. Açmak için: ' + bldAyar());
    if (i !== 'granted') throw bldSorun('İzin verilmedi; yeniden deneyebilirsiniz.');
    await bldSirala(() => bldAbone());
    lsSet('gk-bildirim-sor', null);
    toast('Bildirimler açıldı');
  });
}
// Kapat: abonelik telefondan ve sunucudan bırakılır; biri bile olduysa bildirim gelmez (sunucu, biten aboneliği ilk gönderimde siler)
const bildirimKapat = () => bldYap('kapat', () => bldSirala(async () => {
  const k = bldKayit();
  let telefon = false, sunucu = false;
  try { const ab = await (await bldPush()).getSubscription(); telefon = !ab || await ab.unsubscribe(); } catch (e) {}
  if (telefon) lsSet('gk-bildirim', null);
  try {
    const s = k ? await bldIstek('/abone-sil', {adres: k.adres}) : {ok: true};
    if (s.durum === 401) throw bldSorun('', 401);
    sunucu = s.ok;
  } catch (e) { if (e.durum === 401) throw e; }
  if (!telefon && !sunucu) throw bldSorun('Kapatılamadı; internete bağlanınca yeniden deneyin.');
  lsSet('gk-bildirim', null); lsSet('gk-bildirim-sor', 'hayir');
  toast('Bildirimler kapatıldı');
}));
// Deneme: sunucu bu telefona gerçek bir bildirim yollar. Abonelik bitmişse (410) ya da sunucuda yoksa (404) bir kez yenilenip yeniden denenir
const bildirimDene = () => bldYap('dene', async () => {
  try {
    for (let i = 0; ; i++){
      const s = await bldIstek('/bildirim-dene', {adres: (bldKayit() || {}).adres});
      if (s.ok) return toast('Deneme gönderildi; birazdan telefonunuza gelir');
      if (s.durum === 401) throw bldSorun('', 401);
      const bitmis = s.durum === 410 || s.durum === 404;
      if (i && bitmis) bldDustu();
      if (i || !bitmis) throw bldSorun(s.j.hata || 'Deneme gönderilemedi (hata ' + s.durum + ').');
      await bldSirala(() => bldAbone(s.durum === 410));
    }
  } catch (e) { if (e.durum === 401) throw e; toast(e.metin || netErr(e)); }
});
function bildirimTikla(is){
  if (bldIs) return;
  if (is === 'ac') bildirimAc();
  else if (is === 'kapat') bildirimKapat();
  else if (is === 'dene') bildirimDene();
  else if (is === 'sonra'){ lsSet('gk-bildirim-sor', 'hayir'); bildirimCiz(); toast('Sonra açmak isterseniz: sayfanın altında, Bildirimler'); }
}

// ---- sessiz bakım: her açılışta bakılır, sunucuya günde bir kez tazelenir. iPhone aboneliği kendiliğinden düşürebiliyor ve haber vermiyor:
// düşen abonelik izin duruyorsa hemen yenilenir, anahtar değiştiyse yeniden abone olunur; olmuyorsa "kapalı" görünür, kart yeniden sorar
async function bildirimBakim(){
  if (!bldDestek() || !US.bildirim) return;
  const once = bldDurum();
  try {
    await bldSirala(async () => {
      const k = bldKayit(); if (!k) return bldTemizle();
      if (Notification.permission === 'denied') return bildirimBirak();   // izin telefonun ayarlarından kaldırılmış
      const ab = await (await bldPush()).getSubscription();
      if (Notification.permission !== 'granted') return ab ? null : bildirimBirak();   // izin sıfırlanmış; abonelik duruyorsa dokunulmaz
      if (ab && ab.endpoint === k.adres && !k.dustu && bldAnahtar(ab) === US.bildirim.anahtar && k.gun === bugun()) return;
      await bldAbone();
    });
  } catch (e) {}
  if (bldDurum() !== once) bildirimCiz();
}
if (!KIS() && bldDestek()) addEventListener('load', () => { bldSirala(bldTemizle).catch(() => {}); });
// telefonun ayarlarından izin verilip dönülünce bölüm güncellensin; eski hata yazısı kalmasın
const bldYenile = () => { if (!bldIs){ bldHata = ''; bildirimCiz(); } };
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') bldYenile(); });
addEventListener('online', bldYenile);
