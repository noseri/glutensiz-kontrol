// Glutensiz Kontrol — Liste verisini (data.json) yükleme ve dizinleme.
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
// ---- veri
function useData(d){
  D = d; CAT = {}; BNORM = {}; LBY = {}; GRP = {}; GBY = {}; CATL = {}; PB = new Set(); delete D._ms; delete D._hb;
  SOZLUK = new Map(); TURC = new Map(); GOVDE = new Map();
  D.cats.forEach(c => {
    CAT[c.id] = c; c.nn = norm(c.n);
    c.ana = norm(c.n.split(/[(,]| ve /)[0]).replace(/^ekmek ustu /, '').split(' ').concat(c.s ? c.s.split(' ') : []);
    // kategorinin ürün türü (derleyicide TUR): "niteleyen>tür|eş adı!"; eski veride kategori adından çıkarılır
    const t = c.t || (D.tur ? '' : c.ana.slice(0, -1).join(' ') + '>' + c.ana[c.ana.length - 1]), [q, h] = t.includes('>') ? t.split('>') : ['', t];
    const [bas, ...es] = h.replace('!', '').split('|');
    // q niteleyen · h tür · a eş adlar · n tek başına kategoriyi açmayan eş ad ("~") · y ayrı ayrı saydığı türler · k niteleyensiz sayılmaz
    c.tur = {q: q.split(' ').filter(Boolean), h: bas ? [bas] : [], a: es.map(w => w.replace('~', '')), n: es.filter(w => w[0] === '~').map(w => w.slice(1)),
      y: (c.y || '').split(' ').filter(Boolean), k: h.endsWith('!')};
  });
  if (!D.unlu) D.unlu = [];
  D._ana = new Set(D.cats.flatMap(c => c.tur.h));   // kendi kategorisi olan türler; "kaşar", "penne" gibi çeşit adları değil
  // kendi kategorisi olan ürün türleri ("süt", "peynir", "kahve"); hammadde sayılanlar dışında
  D._saf = [...new Set(D.cats.filter(c => !c.tur.q.length).flatMap(c => c.tur.h))].filter(w => !(D.ham || []).includes(w));
  if (!D.tur) D.tur = [...new Set(D.cats.flatMap(c => c.nn.split(' ')))].filter(w => w.length > 1 && w !== 've');
  BN = D.brands;
  for (const k in BN) BNORM[k] = norm(BN[k]);
  LN = D.lines;
  const HN = D.heads.map(h => norm(h || ''));   // başlıklar çok kez tekrarlanır: bir kez sadeleştir
  LN.forEach(l => { if (l.st === 'both') (l.p || []).forEach(pid => PB.add(pid)); });
  LN.forEach(l => {
    l.d = (CAT[l.c] || {}).d || 'gida';
    l.hn = HN[l.h] || '';   // satır metninin sadeleştirilmiş hâli aramada, ilk gerektiğinde hesaplanır (wordsOf)
    if (l.b) (LBY[l.b] = LBY[l.b] || []).push(l);
    (CATL[l.c] = CATL[l.c] || []).push(l);
  });
  D.groups.forEach(g => { GBY[g.b + '|' + g.c] = g; (GRP[g.b] = GRP[g.b] || []).push(g); });
}
async function load(){
  const repP = fetch('reports.json', {cache:'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  try {
    const r = await fetch('data.json', {cache:'no-cache'});
    useData(await r.json());
  } catch (e) {
    out.innerHTML = '<div class="card"><div class="empty">Liste verisi yüklenemedi. Sayfayı yenileyin.</div></div>';
    return;
  }
  showUpd();
  const rj = await repP;
  if (rj && rj.brands) REP = rj.brands;
  drawTabs();
  route();
  loadUs(true);
  durumAl();
  if (PENDING){ PENDING = false; reloadData(); }
}
// gelen listeyi kullan: sessizce yenile, içerik değiştiyse kısaca haber ver; yeni değişiklik kaydı varsa tek dokunuşla görülsün
// (iPhone, uzun süre arkada kalmış uygulamada bildirimin açacağı ekranı kaybedebiliyor)
const sonDegisim = d => JSON.stringify((d.changes || [])[0] || null);
function listeKur(d){
  const changed = d.generated !== D.generated, kayit = sonDegisim(d) !== 'null' && sonDegisim(d) !== sonDegisim(D);
  useData(d); showUpd(); drawTabs(); route();
  if (changed) toast('Listeler güncellendi · ' + fmtDate(d.generated), kayit && st.view !== 'dgs' ? {ad: 'Gör', fn: dgsAc} : null);
}
// service worker yeni listeyi aldığında
async function reloadData(){
  try {
    const d = await fetch('data.json?onbellek=1', {cache:'no-cache'}).then(r => r.json());
    if (d && Array.isArray(d.lines)) listeKur(d);
  } catch (e) {}
}
// yayında başka bir liste var: yeniden istenir. Service worker telefondaki kopyayı hemen verir, yenisini alınca "veri-yenilendi" der;
// service worker yoksa gelen liste doğrudan kullanılır
let listeSon = 0;
async function listeyiTazele(){
  if (Date.now() - listeSon < 5000) return;  // az önce istendi
  listeSon = Date.now();
  try {
    const d = await fetch('data.json', {cache:'no-cache'}).then(r => r.json());
    if (d && Array.isArray(d.lines) && d.generated !== D.generated) listeKur(d);
  } catch (e) {}
}
