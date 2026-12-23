// Rota ölçümü: sayfanın kullandığı web/rota.js ile aynı maliyetler.
// Her pilotta kuş uçuşu 400-1500 m arası rastgele (tohumlu) başlangıç-hedef çiftleri; her profil için rota ve özet.
// Kullanım: node olc.js [cift=600] [bölge ...]  -> sonuc/olcum.json (verilen bölgeler eski sonuca eklenir)
const fs = require("fs"), path = require("path");
const KOK = path.resolve(__dirname, "..");
require(path.join(KOK, "web", "rota.js"));
const R = globalThis.Rota;
const CIFT = +(process.argv[2] || 600);
const PROF = ["standart", "tekerlekli", "yasli", "bebek"];

function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const ort = x => x.length ? x.reduce((a, b) => a + b, 0) / x.length : null;
const yuzde = (x, q) => { if (!x.length) return null; const s = [...x].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; };
const r3 = x => x == null ? null : Math.round(x * 1000) / 1000;

const OLCUM = path.join(KOK, "sonuc", "olcum.json");
const SECIM = process.argv.slice(3);
const sonuc = SECIM.length && fs.existsSync(OLCUM) ? JSON.parse(fs.readFileSync(OLCUM, "utf8")) : {};
const ZOR = { tekerlekli: 0.12, yasli: 0.15, bebek: 0.15 };   // sayfadaki ile aynı: bunu aşan kısa rota yerine daha düz seçenek önerilir
const PILOTLAR = fs.readdirSync(path.join(KOK, "web", "veri")).filter(f => /^[a-z]+\.json$/.test(f)).map(f => f.slice(0, -5)).filter(p => p !== "bolgeler" && (!SECIM.length || SECIM.includes(p))).sort();
for (const p of PILOTLAR) {
  const a = R.hazirla(JSON.parse(fs.readFileSync(path.join(KOK, "web", "veri", p + ".json"), "utf8")));
  const k = a.kutu, rnd = rng(54 + p.length);
  const ic = [];
  for (let i = 0; i < a.lon.length; i++) if (a._ana[i] && a.lon[i] > k[0] && a.lon[i] < k[2] && a.lat[i] > k[1] && a.lat[i] < k[3]) ic.push(i);
  const C = {}; for (const pr of PROF) C[pr] = R.maliyetler(a, pr);
  const ciftler = [];
  while (ciftler.length < CIFT) {
    const s = ic[Math.floor(rnd() * ic.length)], t = ic[Math.floor(rnd() * ic.length)];
    const d = Math.hypot((a.lon[s] - a.lon[t]) * a._mx, (a.lat[s] - a.lat[t]) * a._my);
    if (d >= 400 && d <= 1500) ciftler.push([s, t]);
  }
  const S = {}, D = {}; for (const pr of PROF) { S[pr] = []; D[pr] = []; }
  for (const [s, t] of ciftler) {
    for (const pr of PROF) {
      const r = R.bul(a, C[pr], s, t);
      S[pr].push(r ? { ...R.ozet(a, r, pr), ke: new Set(r.ke) } : null);
      // profil rotası ZOR eşiğini aşıyorsa: eşiği aşan kesimler kapalıyken yol var mı, ne kadar uzun?
      if (r && ZOR[pr] && S[pr].at(-1).en_dik > ZOR[pr]) {
        const z = ZOR[pr], c = C[pr].map((w, i) => a.eg[i] / 1000 > z ? Infinity : w), rd = R.bul(a, c, s, t);
        D[pr].push(rd ? R.ozet(a, rd, pr).uzunluk / S[pr].at(-1).uzunluk : -1);
      }
    }
  }
  const o = { cift: CIFT, profiller: {} };
  for (const pr of PROF) {
    const v = S[pr].filter(Boolean);
    const q = {
      bulunan_pay: r3(v.length / CIFT),
      uzunluk_ortanca_m: Math.round(yuzde(v.map(x => x.uzunluk), 0.5)),
      merdivenli_rota_pay: r3(ort(v.map(x => x.merdiven > 0 ? 1 : 0))),
      dik8_iceren_rota_pay: r3(ort(v.map(x => x.dik8_m > 0 ? 1 : 0))),
      rota_dik8_pay_ort: r3(ort(v.map(x => x.dik8_m / x.uzunluk))),
      rota_veri_yok_pay_ort: r3(ort(v.map(x => x.veri_yok_m / x.uzunluk))),
      rota_kaldirim_var_pay_ort: r3(ort(v.map(x => x.kaldirim_var_m / x.uzunluk))),
      rota_kaldirim_yok_pay_ort: r3(ort(v.map(x => x.kaldirim_yok_m / x.uzunluk))),
      rota_yaya_yolu_pay_ort: r3(ort(v.map(x => x.yaya_yolu_m / x.uzunluk))),
      rota_yuzey_bilinmiyor_pay_ort: r3(ort(v.map(x => x.yuzey_bilinmiyor_m / x.uzunluk))),
      rota_puruzlu_pay_ort: r3(ort(v.map(x => x.puruzlu_m / x.uzunluk))),
      rota_osm_egim_pay_ort: r3(ort(v.map(x => x.osm_egim_m / x.uzunluk))),
      tamamen_veri_bilinen_rota_pay: r3(ort(v.map(x => x.veri_yok_m === 0 ? 1 : 0)))
    };
    if (pr !== "standart") {
      const oran = [], ek = [], ekMer = [], ayni = [];
      S[pr].forEach((x, j) => {
        const st = S.standart[j]; if (!x || !st) return;
        oran.push(x.uzunluk / st.uzunluk); ek.push(x.uzunluk - st.uzunluk);
        if (st.merdiven > 0) ekMer.push(x.uzunluk - st.uzunluk);
        let ortak = 0; for (const e of x.ke) if (st.ke.has(e)) ortak++;
        ayni.push(ortak / Math.max(x.ke.size, st.ke.size) > 0.95 ? 1 : 0);
      });
      Object.assign(q, {
        standartla_ayni_rota_pay: r3(ort(ayni)),
        standart_var_bu_profilde_yok_pay: r3(ort(S[pr].map((x, j) => S.standart[j] ? (x ? 0 : 1) : null).filter(x => x !== null))),
        uzama_oran_ortanca: r3(yuzde(oran, 0.5)), uzama_oran_p90: r3(yuzde(oran, 0.9)),
        ek_mesafe_ortalama_m: Math.round(ort(ek)),
        merdivenli_standart_cift: ekMer.length,
        merdivenden_kacinca_ek_m_ortanca: ekMer.length ? Math.round(yuzde(ekMer, 0.5)) : null,
        merdivenden_kacinca_ek_m_p90: ekMer.length ? Math.round(yuzde(ekMer, 0.9)) : null,
        zor_esik: ZOR[pr],
        rota_zor_esigi_asan_pay: r3(D[pr].length / v.length),
        zor_asanlarda_daha_duz_yol_var_pay: D[pr].length ? r3(ort(D[pr].map(x => x > 0 ? 1 : 0))) : null,
        daha_duz_yol_uzama_oran_ortanca: D[pr].filter(x => x > 0).length ? r3(yuzde(D[pr].filter(x => x > 0), 0.5)) : null,
        daha_duz_yol_uzama_oran_p90: D[pr].filter(x => x > 0).length ? r3(yuzde(D[pr].filter(x => x > 0), 0.9)) : null,
        standart_merdivenli_bu_profil_merdivensiz_pay: ekMer.length ? r3(ort(S[pr].filter((x, j) => x && S.standart[j] && S.standart[j].merdiven > 0).map(x => x.merdiven === 0 ? 1 : 0))) : null
      });
    }
    o.profiller[pr] = q;
  }
  sonuc[p] = o;
  console.log(p, JSON.stringify(o.profiller.tekerlekli));
}
fs.writeFileSync(OLCUM, JSON.stringify(sonuc, null, 1));
