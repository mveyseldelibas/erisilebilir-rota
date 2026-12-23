// Örnek rotalar: her bölge için arama dizinindeki adlı yerlerden (hastane, eczane, belediye, park, cami, okul...)
// gerçek başlangıç-hedef çiftleri seçer. Elle seçilmiş 5 pilotun örnekleri kod/ornek_elle.json'dan gelir.
// Öncelik: standart rotada merdiven ya da dik yokuş olup tekerlekli rotanın ayrıldığı çiftler (sayfanın asıl işi),
// sonra sıradan çiftler. Dört profilde de rota bulunmalı. Tohumlu, her çalıştırmada aynı sonuç.
// Kullanım: node ornek_uret.js [--hepsi]   (varsayılan: örneği olmayan bölgeler)  -> web/veri/bolgeler.json
const fs = require("fs"), path = require("path");
const KOK = path.resolve(__dirname, "..");
require(path.join(KOK, "web", "rota.js"));
const R = globalThis.Rota;
const HEPSI = process.argv.includes("--hepsi");
const PROF = ["standart", "tekerlekli", "yasli", "bebek"];
const ADET = 6;
const TUR = new Set(["hastane", "sağlık", "eczane", "belediye", "resmî kurum", "adliye", "PTT", "okul", "üniversite", "ibadet yeri", "park",
  "AVM", "müze", "istasyon", "otogar", "meydan", "tarihî yer", "gezilecek yer", "kütüphane", "pazar", "iskele", "metro girişi",
  "tramvay durağı", "polis", "tiyatro", "sinema", "anaokulu"]);
const ONCE = { hastane: 3, "sağlık": 2, belediye: 3, eczane: 0.3, "resmî kurum": 2, adliye: 2, PTT: 2, istasyon: 3, otogar: 3, iskele: 3,
  "metro girişi": 2, meydan: 2, park: 2, "müze": 2, "ibadet yeri": 1, okul: 1, "üniversite": 2, AVM: 2, "tarihî yer": 1, "gezilecek yer": 1 };

function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const r6 = x => Math.round(x * 1e6) / 1e6;
const GUCLU = { "sağlık": /hastane|sağlık|asm|merkez|klinik|poliklinik/i, "resmî kurum": /müdürlüğü|valilik|valiliği|belediye|başkanlığı|kaymakamlığı|adliye|sgk|vergi dairesi|nüfus/i };
const kotu = (ad, tur) => (GUCLU[tur] && !GUCLU[tur].test(ad)) || ad.length < 4 || ad.length > 48 || /^\d|^(cami|camii|park|eczane|okul|durak|mescit|mescidi)$/i.test(ad.trim());

function ornekler(id, gevsek = false) {
  const a = R.hazirla(JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", id + ".json"), "utf8")));
  let dizin = [];
  try { dizin = JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", id + "_ara.json"), "utf8")); } catch (e) { return []; }
  const C = {}; for (const p of PROF) C[p] = R.maliyetler(a, p);
  const M = R.anaMaske(a, C.tekerlekli);
  const k = a.kutu, gor = new Set(), yer = [];
  for (const [ad, tur, lon, lat] of dizin) {
    if (!gevsek && (!TUR.has(tur) || kotu(ad, tur))) continue;
    if (gevsek && (tur === "sokak" || tur === "adres" || ad.length < 4)) continue;
    if (lon < k[0] || lon > k[2] || lat < k[1] || lat > k[3]) continue;
    const anah = ad.toLocaleLowerCase("tr").replace(/\s+/g, " ").trim();
    if (gor.has(anah)) continue;                                 // aynı adlı birden çok yer: ilkini al
    const s = R.enYakin(a, lon, lat, M);
    if (s.dugum < 0 || s.m > 60) continue;
    gor.add(anah); yer.push({ ad: ad.trim(), tur: /eczane/i.test(ad) ? "eczane" : tur, ll: [r6(lon), r6(lat)], d: s.dugum, w: ONCE[tur] || 1 });
  }
  if (yer.length < 4) return [];
  const rnd = rng(1000 + id.length * 7 + id.charCodeAt(0));
  const aday = [];
  for (let n = 0; n < 900 && aday.length < 160; n++) {
    const x = yer[Math.floor(rnd() * yer.length)], y = yer[Math.floor(rnd() * yer.length)];
    if (x === y || x.d === y.d || (x.tur === "eczane" && y.tur === "eczane")) continue;
    const d = Math.hypot((x.ll[0] - y.ll[0]) * a._mx, (x.ll[1] - y.ll[1]) * a._my);
    if (d < (gevsek ? 300 : 450) || d > 1700) continue;
    const r = {}; let tam = true;
    for (const p of PROF) { const q = R.bul(a, C[p], x.d, y.d); if (!q) { tam = false; break; } r[p] = R.ozet(a, q, p); }
    if (!tam) continue;
    const st = r.standart, tk = r.tekerlekli;
    const ilginc = (st.merdiven > 0 && tk.merdiven === 0 ? 3 : 0) + (st.en_dik > 0.08 && tk.uzunluk > st.uzunluk * 1.03 ? 2 : 0) + (Math.abs(tk.uzunluk - st.uzunluk) > 60 ? 1 : 0);
    const dolambac = tk.uzunluk > Math.max(2.3 * d, d + 900) || tk.uzunluk > 3200;   // örnek olarak kafa karıştırır: en sona
    aday.push({ x, y, ilginc, puan: ilginc * 3 + x.w + y.w + rnd() - (dolambac ? 100 : 0) });
  }
  aday.sort((p, q) => q.puan - p.puan);
  const sec = [], kul = new Map();
  const eczFazla = c => [c.x, c.y].some(z => z.tur === "eczane") && sec.filter(s => s.x.tur === "eczane" || s.y.tur === "eczane").length >= 2;
  for (const c of aday) {
    if (sec.length >= ADET) break;
    if ((kul.get(c.x.ad) || 0) >= 1 || (kul.get(c.y.ad) || 0) >= 1 || eczFazla(c)) continue;
    if (sec.filter(s => s.ilginc > 0).length >= 3 && c.ilginc > 0 && aday.some(z => z.ilginc === 0)) continue;   // sıradan örnek de olsun
    sec.push(c); kul.set(c.x.ad, 1); kul.set(c.y.ad, 1);
  }
  for (const c of aday) {                                         // yetmezse sıradanlarla doldur
    if (sec.length >= ADET) break;
    if (sec.includes(c) || kul.has(c.x.ad) || kul.has(c.y.ad)) continue;
    sec.push(c); kul.set(c.x.ad, 1); kul.set(c.y.ad, 1);
  }
  return sec.map(c => ({ ad: `${c.x.ad} → ${c.y.ad}`, a: c.x.ll, b: c.y.ll, oto: 1 }));
}

const f = path.join(KOK, "web", "veri", "bolgeler.json");
const B = JSON.parse(fs.readFileSync(f, "utf8"));
const ELLE = JSON.parse(fs.readFileSync(path.join(__dirname, "ornek_elle.json"), "utf8"));
const ozet = {};
for (const b of B) {
  if (ELLE[b.id]) { b.ornek = ELLE[b.id]; continue; }
  if (b.ornek && b.ornek.length && !HEPSI) continue;
  const t0 = Date.now();
  b.ornek = ornekler(b.id);
  if (b.ornek.length < 3) b.ornek = ornekler(b.id, true);
  ozet[b.id] = b.ornek.length;
  console.log(b.id, b.ornek.length, `${Date.now() - t0} ms`, b.ornek.map(o => o.ad).join(" | "));
}
fs.writeFileSync(f, JSON.stringify(B, null, 0));
const az = Object.entries(ozet).filter(([, n]) => n < 3);
console.log("bölge", B.length, "örneği 3'ten az:", az.map(x => x.join(":")).join(", ") || "yok");
