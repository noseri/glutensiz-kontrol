// Telefon bildirimlerini imzalayan anahtarı (VAPID, P-256) üretir ve "<açık anahtar>.<özel anahtar>" olarak yazar.
// Yayın iş akışı (worker.yml) ilk yayında bir kez kullanır, testler her çalıştırmada: node scripts/vapid.mjs
// Yayındaki anahtar değişirse kayıtlı bütün telefonların bildirimi kesilir; elle çalıştırıp yüklemeyin.
const { publicKey, privateKey } = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
const acik = Buffer.from(await crypto.subtle.exportKey('raw', publicKey)).toString('base64url');
const { d: ozel } = await crypto.subtle.exportKey('jwk', privateKey);
process.stdout.write(acik + '.' + ozel);
