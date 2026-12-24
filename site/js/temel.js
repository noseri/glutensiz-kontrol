// Glutensiz Kontrol — Ortak yardımcılar, simgeler, sabitler ve sayfanın durumu (liste verisi, seçili sekme).
// Sayfanın betikleri ortak bir kapsamda, şu sırayla çalışır: temel → cevrimdisi → kisisel → ekle → veri → liste → dogal → tepki → bildirim → gorunum → baslat.
const $ = s => document.querySelector(s);
const out = $('#out'), qi = $('#q'), clearB = $('#clear');
const ICON = {
  ok2: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 12.5l4 4L13 9"/><path d="M10.5 15.5l1 1L21.5 7"/></svg>',
  ok: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  half: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 12h12"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  no: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/></svg>',
  warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17h.01"/></svg>',
  back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"/></svg>',
  lab: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6M10 3v6.5l-5.2 8.7A2 2 0 0 0 6.5 21h11a2 2 0 0 0 1.7-2.8L14 9.5V3"/><path d="M7.4 15h9.2"/></svg>',
  ext: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M9 7h8v8"/></svg>'
};
ICON.us = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 3.5h11v17l-5.5-3.8-5.5 3.8z"/></svg>';
ICON.plus = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>';
ICON.x = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M7 7l10 10M17 7 7 17"/></svg>';
ICON.down = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';
ICON.heart = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>';
ICON.up = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/></svg>';
ICON.dn = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"/></svg>';
ICON.iki = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>';
const DOMAINS = [['gida','Gıda'],['ilac','İlaç'],['kozmetik','Bakım & kozmetik'],['takviye','Takviye']];
const TABS = [['gida','Gıda'],['ilac','İlaç'],['kozmetik','Bakım'],['takviye','Takviye'],['mekan','Mekânlar']];  // sekme çubuğu (kısa adlar)
ICON.info = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6h.01"/></svg>';
ICON.pin = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg>';
ICON.tel = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>';
ICON.zil = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8.5a6 6 0 0 0-12 0c0 6.5-3 8.5-3 8.5h18s-3-2-3-8.5"/><path d="M13.7 20.5a2 2 0 0 1-3.4 0"/></svg>';
ICON.degis = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8.5h14M15.5 5 19 8.5 15.5 12"/><path d="M19 15.5H5M8.5 12 5 15.5 8.5 19"/></svg>';
// İstanbul (Çölyakla Yaşam) ve Ankara listeleri karar verir; Çölyak Hastaları Derneği (ÇHD) listesi bilgi amaçlıdır
const SRC = {ist:'İST', ank:'ANK', chd:'ÇHD'};
const SRCN = {ist:'İstanbul', ank:'Ankara', chd:'Çölyak Hastaları'};
const KAYNAK = s => s === 'ist' || s === 'ank';   // rengi belirleyen kaynak mı?
const MONTHS = ['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık'];
let REP = {}, D, CAT = {}, BN = {}, LBY = {}, GRP = {}, GBY = {}, CATL = {}, BNORM = {}, LN = [], PB = new Set();
// pick: kullanıcının seçtiği sekme (kalıcı); dom: o an gösterilen. Aramadaki otomatik geçiş yalnızca dom'u değiştirir.
const st = {q:'', dom:'gida', pick:'gida', view:'home', cat:null, open:new Set(), noAuto:false, keyOpen:false, il:'İstanbul'};
try { const s = localStorage.getItem('gk-dom'); if (s && TABS.some(d => d[0] === s)){ st.dom = s; st.pick = s; } st.il = localStorage.getItem('gk-il') || st.il; } catch (e) {}

function esc(s){return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function norm(s){
  s = String(s || '').normalize('NFC').replace(/[​‍﻿]/g, '').replace(/ /g, ' ');
  s = s.replace(/I/g, 'ı').replace(/İ/g, 'i').toLowerCase();
  s = s.replace(/[’'`´‘ʼ](nın|nin|nun|nün|ın|in|un|ün|ı|i|u|ü|a|e|da|de|ta|te|dan|den|tan|ten|yla|yle|la|le)(?![a-zçğıöşü])/g, '');
  s = s.replace(/[’'`´‘ʼ]/g, '');
  s = s.replace(/[çğıöşüâîû]/g, c => ({'ç':'c','ğ':'g','ı':'i','ö':'o','ş':'s','ü':'u','â':'a','î':'i','û':'u'}[c]));
  s = s.normalize('NFKD').replace(/[̀-ͯ]/g, '');
  s = s.replace(/&/g, ' & ').replace(/[^a-z0-9%&+]+/g, ' ').replace(/\s+/g, ' ').trim();
  s = s.replace(/\b(?:[a-z0-9] ){2,}[a-z0-9]\b/g, m => m.replace(/ /g, ''));
  return s;
}
function fmtMonth(ym){ const [y, m] = String(ym).split('-').map(Number); return m ? MONTHS[m-1] + ' ' + y : String(y); }
function fmtDate(iso){ if(!iso) return ''; const [y,m,d] = iso.slice(0,10).split('-').map(Number); return d + ' ' + MONTHS[m-1] + ' ' + y; }
function lev(a, b){
  if (Math.abs(a.length - b.length) > 2) return 9;
  const m = a.length, n = b.length; let prev = Array.from({length:n+1}, (_, j) => j);
  for (let i = 1; i <= m; i++){ const cur = [i]; for (let j = 1; j <= n; j++){ cur[j] = Math.min(prev[j]+1, cur[j-1]+1, prev[j-1] + (a[i-1] === b[j-1] ? 0 : 1)); } prev = cur; }
  return prev[n];
}
const KAT_DIS = new Set(['etiket-oku', 'kozmetik-oku', 'ilac-firma']);  // ürün kategorisi olmayan dernek başlıkları
// bildirim ve yeniden çizim (her bölüm kullanır)
let toastT;
function toast(msg, eylem){
  const el = $('#toast'), kapat = () => el.classList.remove('on', 'eylem');
  el.textContent = msg;
  if (eylem){
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'tst-e'; b.textContent = eylem.ad;
    b.addEventListener('click', () => { clearTimeout(toastT); kapat(); eylem.fn(); });
    el.append(' ', b);
  }
  el.classList.toggle('eylem', !!eylem); el.classList.add('on');
  const sure = eylem ? 6000 : 3400;
  clearTimeout(toastT); toastT = setTimeout(kapat, sure);
  // eylemli bildirimin üstüne gelinince ya da düğmesine odaklanınca süre durur
  el.onpointerenter = el.onfocusin = eylem ? () => clearTimeout(toastT) : null;
  el.onpointerleave = el.onfocusout = eylem ? () => { clearTimeout(toastT); toastT = setTimeout(kapat, 2500); } : null;
}
function rerender(){ if (D) route(); }
