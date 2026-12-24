// Glutensiz Kontrol — Çevrimdışı kullanım: service worker kaydı, "son kontrol" satırı, arka planda yenilenen liste.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- çevrimdışı kullanım
let NET_DOWN = false, PENDING = false;  // NET_DOWN: service worker yeni listeyi arka planda alamadı
let ekranAc = null, EKRAN = null;       // bildirime dokununca service worker'ın istediği ekran; baslat.js yüklenmeden gelirse EKRAN'da bekler
// ---- son kontrol: listelere her gün bakılır ama değişmedilerse data.json yeniden yayınlanmaz; son kontrolün tarihi sunucudan
// gelir (GET /durum, şifresiz). Yalnız telefondaki listeyi doğruluyorsa kullanılır: eski liste dururken "bugün kontrol edildi" denmez.
const DURUM_SIK = 30 * 60000;
let DURUM = null, durumSon = 0, durumSoruluyor = false;
const durumOku = j => j && typeof j.liste === 'string' && typeof j.kontrol === 'string' && !isNaN(Date.parse(j.kontrol)) ? {kontrol: j.kontrol, liste: j.liste} : null;
try { DURUM = durumOku(JSON.parse(localStorage.getItem('gk-durum') || 'null')); } catch (e) {}  // internetsiz açılışta son yanıt
function kontrolTarihi(){
  const t = D.checked || D.generated;
  return DURUM && DURUM.liste === D.generated && Date.parse(DURUM.kontrol) > Date.parse(t) ? DURUM.kontrol : t;
}
const yeniListeVar = () => !!(D && DURUM && Date.parse(DURUM.liste) > Date.parse(D.generated));  // yayında telefondakinden yeni liste var
async function durumAl(){
  // yerelde ?api= verilmediyse hiç sorulmaz: testler canlı sunucuya gitmesin
  if (!API || durumSoruluyor || (API === API_URL && /^(localhost|127\.0\.0\.1)$/.test(location.hostname))) return;
  durumSoruluyor = true;
  const ctl = typeof AbortController === 'function' ? new AbortController() : null;
  const tm = setTimeout(() => { if (ctl) ctl.abort(); }, 6000);
  try {
    const r = await fetch(API + '/durum', {cache: 'no-store', signal: ctl ? ctl.signal : undefined});
    durumSon = Date.now();
    const j = r.ok ? durumOku(await r.json()) : null;
    if (j){
      DURUM = j; lsSet('gk-durum', JSON.stringify(j)); j.okundu = durumSon;
      showUpd();
      if (D && j.liste !== D.generated) listeyiTazele();  // başka bir liste doğrulanmış: yenisi istenir
    }
  } catch (e) {}  // sessiz: satır elindeki tarihle kalır
  clearTimeout(tm);
  durumSoruluyor = false;
}
const durumTazele = () => { if (D && Date.now() - durumSon > DURUM_SIK) durumAl(); };
// Listeler her gün kontrol edilir; tarih eskiyse belirgin uyarı. Sunucu az önce bu listeyi doğruladıysa yaşı kesindir: 3 gün dolunca
// ("Listeler kontrol edilemiyor" bildirimiyle aynı sınır). Sunucuya sorulamadıysa sayfanın kendi tarihi bilinir, o haftada bir
// yenilenir: bir haftayı geçince. Yazılan sayı, Türkiye saatiyle takvim günüdür (15'inde öğlen yapılan kontrol, 24'ü sabahı "9 gün önce"dir).
function kontrolYasi(){
  const t = Date.parse(kontrolTarihi()), gecen = (Date.now() - t) / 864e5, gunNo = x => Math.floor((x + 3 * 36e5) / 864e5);
  const kesin = !!(DURUM && DURUM.okundu && DURUM.liste === D.generated && Date.now() - DURUM.okundu < 864e5);
  return {gun: gunNo(Date.now()) - gunNo(t), eski: gecen >= (kesin ? 3 : 8)};
}
const cevrimdisi = () => NET_DOWN || !navigator.onLine;
function showUpd(){
  if (!D) return;
  const g = fmtDate(kontrolTarihi()), {gun, eski} = kontrolYasi(), off = cevrimdisi();
  const el = $('#upd');
  // eskiyse yıl yazılmaz (satır dar ekranda da tek satıra sığsın), kaç gün olduğu yazılır
  el.textContent = (g ? 'Son kontrol: ' + (eski ? g.replace(/ \d{4}$/, '') + ' · ' + gun + ' gün önce' : g) : '') + (off ? ' · çevrimdışı' : '');
  el.title = eski ? 'Liste ' + gun + ' gündür kontrol edilemedi; değişmiş olabilir: paketi okuyun.'
    : off ? 'İnternet yok: telefona kaydedilmiş son liste gösteriliyor.' : '';
  el.classList.toggle('off', off);
  el.classList.toggle('eski', eski);
  dgUstCiz();
}
addEventListener('online', () => { NET_DOWN = false; showUpd(); durumTazele(); });
addEventListener('offline', showUpd);
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
  addEventListener('load', () => navigator.serviceWorker.register('sw.js', {updateViaCache: 'none'}).catch(() => {}));
}
// liste telefondaki kopyadan hemen açılır; service worker yenisini arka planda alıp haber verir
if ('serviceWorker' in navigator){
  navigator.serviceWorker.addEventListener('message', e => {
    const m = e.data || {};
    if (m.type === 'ag-yok'){ NET_DOWN = true; showUpd(); }
    else if (m.type === 'ag-var'){ NET_DOWN = false; showUpd(); }
    else if (m.type === 'veri-yenilendi'){ NET_DOWN = false; if (D) reloadData(); else PENDING = true; }
    else if (m.type === 'ac'){ if (ekranAc) ekranAc(m.hash); else EKRAN = {hash: m.hash}; }  // bildirime dokunuldu
  });
  if (navigator.serviceWorker.startMessages) navigator.serviceWorker.startMessages();
}
const STANDALONE = (typeof matchMedia === 'function' && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
