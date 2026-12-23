// Güvenlik denetimi: tekerlekli sandalye rotaları gerçekten kurallara uyuyor mu, kullanıcıyı nereye götürüyor?
// Her bölgede kuş uçuşu 400-1500 m arası 300 rastgele (tohumlu) çift, sayfadaki kodla (web/rota.js).
//  - rampasız merdiven ya da turnike/engel kenarı rotada var mı (olmamalı)
//  - ana caddeyi (primary/secondary/trunk) işaretli yaya geçidi olmayan bir kavşakta karşıdan karşıya geçme sayısı
//  - ana cadde boyunca, kaldırımı OSM'de bilinmeden ya da "kaldırım yok" diye yürünen uzunluk
//  - rota uzunluğunun ne kadarında kaldırım bilgisi yok
// Kullanım: node denetim.js [cift=300]  -> sonuc/denetim.json
const fs = require("fs"), path = require("path");
const KOK = path.resolve(__dirname, "..");
require(path.join(KOK, "web", "rota.js"));
const R = globalThis.Rota;
const CIFT = +(process.argv[2] || 300);
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const B = JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", "bolgeler.json"), "utf8"));
const out = {};
for (const bo of B) {
  const a = R.hazirla(JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", bo.id + ".json"), "utf8")));
  const c = R.maliyetler(a, "tekerlekli"), M = R.anaMaske(a, c), k = a.kutu, rnd = rng(77 + bo.id.length);
  const ic = []; for (let i = 0; i < a.lon.length; i++) if (M[i] && a.lon[i] > k[0] && a.lon[i] < k[2] && a.lat[i] > k[1] && a.lat[i] < k[3]) ic.push(i);
  const ana = e => (a.b[e] & 2048) && a.yt[e] === 0;
  // düğüm -> ana yol kenarı var mı; düğümde işaretli yaya geçidi kenarı var mı
  const n = a.lon.length, anaD = new Uint8Array(n), gecD = new Uint8Array(n);
  for (let e = 0; e < a.u.length; e++) { if (ana(e)) { anaD[a.u[e]]++; anaD[a.v[e]]++; } if (a.yt[e] === 2) { gecD[a.u[e]] = 1; gecD[a.v[e]] = 1; } }
  let say = 0, bulunan = 0, mer = 0, engel = 0, gecitsiz = 0, gecitli = 0, L = 0, anaBilinmez = 0, anaYok = 0, veriYok = 0, rotaGecitsiz = 0;
  let deneme = 0;
  while (say < CIFT && deneme < CIFT * 50) {
    deneme++;
    const s = ic[Math.floor(rnd() * ic.length)], t = ic[Math.floor(rnd() * ic.length)];
    const d = Math.hypot((a.lon[s] - a.lon[t]) * a._mx, (a.lat[s] - a.lat[t]) * a._my);
    if (d < 400 || d > 1500) continue;
    say++;
    const r = R.bul(a, c, s, t); if (!r) continue;
    bulunan++;
    let bu = 0;
    for (let j = 0; j < r.ke.length; j++) {
      const e = r.ke[j], b = a.b[e];
      if ((b & 1) && !(b & 2)) mer++;
      if (b & (64 | 128 | 512)) engel++;
      L += a.L[e];
      if (a.yt[e] === 0 && a.kd[e] === 4) veriYok += a.L[e];
      if (ana(e)) { if (a.kd[e] === 4) anaBilinmez += a.L[e]; else if (a.kd[e] === 3) anaYok += a.L[e]; }
      if (j > 0) {                                   // iki kenar arasındaki düğüm: ana yolu kesip geçiyor mu?
        const e0 = r.ke[j - 1], x = (a.u[e0] === a.u[e] || a.u[e0] === a.v[e]) ? a.u[e0] : a.v[e0];
        if (anaD[x] >= 2 && !ana(e0) && !ana(e)) {
          if (a.yt[e0] === 2 || a.yt[e] === 2 || gecD[x]) gecitli++; else { gecitsiz++; bu++; }
        }
      }
    }
    if (bu) rotaGecitsiz++;
  }
  const km = L / 1000;
  out[bo.id] = { ad: bo.ad, cift: say, bulunan, rampasiz_merdiven_kenar: mer, engel_kenar: engel,
    ana_cadde_gecitsiz_gecis_km_basina: +(gecitsiz / km).toFixed(3), ana_cadde_gecitli_gecis_km_basina: +(gecitli / km).toFixed(3),
    gecitsiz_ana_cadde_gecisi_olan_rota_pay: +(rotaGecitsiz / Math.max(bulunan, 1)).toFixed(3),
    ana_caddede_kaldirimi_bilinmeden_yurunen_pay: +(anaBilinmez / L).toFixed(4), ana_caddede_kaldirim_yok_etiketli_pay: +(anaYok / L).toFixed(4),
    kaldirim_bilgisi_olmayan_arac_yolu_pay: +(veriYok / L).toFixed(3) };
}
fs.writeFileSync(path.join(KOK, "sonuc", "denetim.json"), JSON.stringify(out, null, 1));
const v = Object.values(out), med = x => { const s = [...x].sort((p, q) => p - q); return s[Math.floor(s.length / 2)]; };
console.log("bölge", v.length, "| rampasız merdiven toplam", v.reduce((p, x) => p + x.rampasiz_merdiven_kenar, 0), "| engel toplam", v.reduce((p, x) => p + x.engel_kenar, 0));
console.log("geçitsiz ana cadde geçişi olan rota payı: ortanca", med(v.map(x => x.gecitsiz_ana_cadde_gecisi_olan_rota_pay)), "| en yüksek", v.sort((p, q) => q.gecitsiz_ana_cadde_gecisi_olan_rota_pay - p.gecitsiz_ana_cadde_gecisi_olan_rota_pay).slice(0, 6).map(x => x.ad + " " + x.gecitsiz_ana_cadde_gecisi_olan_rota_pay).join(", "));
console.log("ana caddede kaldırımı bilinmeden yürünen pay: ortanca", med(v.map(x => x.ana_caddede_kaldirimi_bilinmeden_yurunen_pay)));
console.log("kaldırım bilgisi olmayan araç yolu payı: ortanca", med(v.map(x => x.kaldirim_bilgisi_olmayan_arac_yolu_pay)));
for (const id of ["beyoglu", "kadikoy", "kizilay", "fatih", "bursa", "trabzon", "kayseri", "bolu"]) console.log(id, JSON.stringify(out[id]));
