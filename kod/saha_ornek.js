// Sokak fotoğrafıyla denetim için örneklem: tekerlekli rotaların geçtiği yerler ve geçidi işaretlenmemiş ana cadde geçişleri.
// Her kentte 300 rastgele (tohumlu) çiftin tekerlekli rotası çıkarılır; rotadaki kenarlardan
//   "rota":  kaldırımı bilinmeyen araç yolu ya da yaya yolu/patika kenarı (asıl soru: orada merdiven, engel, kaldırım var mı)
//   "gecit": ana caddeyi geçitsiz kavşakta geçme noktası (asıl soru: çizgi, ışık, bordür rampası var mı)
// seçilir; noktalar birbirinden en az 150 m uzak. Kullanım: node saha_ornek.js -> sonuc/saha_ornek.json
const fs = require("fs"), path = require("path");
const KOK = path.resolve(__dirname, "..");
require(path.join(KOK, "web", "rota.js"));
const R = globalThis.Rota;
const KENT = { beyoglu: [10, 4], kizilay: [10, 4], trabzon: [10, 4], bolu: [10, 4], kayseri: [8, 4] };
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const out = [];
for (const [id, [nR, nG]] of Object.entries(KENT)) {
  const a = R.hazirla(JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", id + ".json"), "utf8")));
  const c = R.maliyetler(a, "tekerlekli"), M = R.anaMaske(a, c), k = a.kutu, rnd = rng(2312 + id.length);
  const ic = []; for (let i = 0; i < a.lon.length; i++) if (M[i] && a.lon[i] > k[0] && a.lon[i] < k[2] && a.lat[i] > k[1] && a.lat[i] < k[3]) ic.push(i);
  const kenar = new Map(), gecit = new Map();
  let n = 0;
  while (n < 300) {
    const s = ic[Math.floor(rnd() * ic.length)], t = ic[Math.floor(rnd() * ic.length)];
    const d = Math.hypot((a.lon[s] - a.lon[t]) * a._mx, (a.lat[s] - a.lat[t]) * a._my);
    if (d < 400 || d > 1500) continue;
    n++;
    const r = R.bul(a, c, s, t); if (!r) continue;
    for (const e of r.ke) if (a.L[e] >= 20 && ((a.yt[e] === 0 && a.kd[e] === 4) || a.yt[e] === 3)) kenar.set(e, (kenar.get(e) || 0) + 1);
    for (const g of R.gecisler(a, r)) if (!g.gecitli) gecit.set(g.dugum, (gecit.get(g.dugum) || 0) + 1);
  }
  const uzak = (ll, liste) => liste.every(p => Math.hypot((p.ll[0] - ll[0]) * a._mx, (p.ll[1] - ll[1]) * a._my) >= 150);
  const secK = [], secG = [];
  // çok kullanılan kenarlar önce (rotaların sık geçtiği yer), ama yarısı rastgele: yalnız ana arterlere yığılmasın
  const kl = [...kenar].sort((p, q) => q[1] - p[1]), karis = [...kl.slice(0, 40), ...kl.slice(40).sort(() => rnd() - 0.5)];
  for (const [e, kac] of karis) {
    if (secK.length >= nR) break;
    const P = R.geometri(a, { ke: [e], yon: [1] })[0].c, m = P[Math.floor(P.length / 2)], m0 = P[Math.max(0, Math.floor(P.length / 2) - 1)];
    const ll = [ +m[0].toFixed(6), +m[1].toFixed(6) ];
    if (!uzak(ll, [...secK, ...secG])) continue;
    const yon = (Math.atan2((m[0] - m0[0]) * a._mx, (m[1] - m0[1]) * a._my) * 180 / Math.PI + 360) % 360;
    secK.push({ id: `${id}-r${secK.length + 1}`, kent: id, tur: "rota", ll, yon: Math.round(yon), rota_sayisi: kac,
      yol: a.isim[a.ad[e]] || "", yt: a.yt[e], kd: a.kd[e], egim: a.eg[e] / 1000, ana: !!(a.b[e] & 2048), uzunluk: Math.round(a.L[e]) });
  }
  for (const [x, kac] of [...gecit].sort((p, q) => q[1] - p[1])) {
    if (secG.length >= nG) break;
    const ll = [ +a.lon[x].toFixed(6), +a.lat[x].toFixed(6) ];
    if (!uzak(ll, [...secK, ...secG])) continue;
    secG.push({ id: `${id}-g${secG.length + 1}`, kent: id, tur: "gecit", ll, rota_sayisi: kac });
  }
  out.push(...secK, ...secG);
  console.log(id, "rota noktası", secK.length, "geçit", secG.length);
}
// Kayseri: merdivensiz yol çıkmayan çiftlerin %94'ünü kesen alt geçit merdiveni ve meydan çevresi
out.push({ id: "kayseri-alt-gecit", kent: "kayseri", tur: "ozel", ll: [35.48771, 38.72166], not: "Cumhuriyet Meydanı alt geçit merdiveni; yer üstü geçiş var mı?" });
fs.writeFileSync(path.join(KOK, "sonuc", "saha_ornek.json"), JSON.stringify(out, null, 1));
console.log("toplam", out.length);
