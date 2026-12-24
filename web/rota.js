/* Erişilebilir Rota: profil maliyetleri, Dijkstra ve rota özeti.
   Tarayıcıda window.Rota, Node'da globalThis.Rota olarak yüklenir (ölçüm betiği aynı kodu kullanır).
   Ağ biçimi kod/ag_kur.py başlığında. Bit alanı b:
   1 merdiven, 2 tekerlekli rampası, 4 bebek arabası rampası, 8 tırabzan, 16 yüksek kaldırım taşı, 32 alçak kaldırım taşı,
   64 geçilmez engel, 128 wheelchair=no, 256 wheelchair=yes, 512 yayaya kapalı, 1024 incline (büyüklüğü bilinmiyor), 2048 ana yol */
(function (g) {
  "use strict";
  const INF = Infinity;

  // Her profil kenar uzunluğunu çarpanlarla "algılanan mesafeye" çevirir. Sayılar sezgisel; README'de yazılı.
  const PROFIL = {
    standart: {
      ad: "Standart (en kısa)", hiz: 1.3,
      m(a, i) { return a.L[i]; }
    },
    tekerlekli: {
      ad: "Tekerlekli sandalye", hiz: 0.9,
      m(a, i) {
        const b = a.b[i], L = a.L[i], e = a.eg[i] / 1000;
        if ((b & 1) && !(b & 2)) return INF;           // rampasız merdiven
        if (b & (64 | 128)) return INF;                // turnike/kollu kapı, wheelchair=no
        let k = 1;
        if (e > 0.12) k *= 20; else if (e > 0.08) k *= 8; else if (e > 0.05) k *= 2.5;
        if (b & 1024) k *= 1.5;
        const yz = a.yz[i]; if (yz === 2) k *= 2.5; else if (yz === 3) k *= 4;
        k *= kaldirimK(a, i, [1, 1.6, 1.5, 4, 1.1, 1.1]);
        if (a.yt[i] === 1) k *= 0.95;
        if (b & 256) k *= 0.9;
        return L * k + ((b & 16) ? 150 : 0);
      }
    },
    yasli: {
      ad: "Yaşlı / yavaş yürüyen", hiz: 0.8,
      m(a, i) {
        const b = a.b[i], L = a.L[i], e = a.eg[i] / 1000;
        let k = 1, ek = 0;
        if (b & 1) { k *= (b & 8) ? 5 : 8; ek += 60; }
        if (e > 0.10) k *= 3.5; else if (e > 0.06) k *= 1.8;
        if (b & 1024) k *= 1.3;
        const yz = a.yz[i]; if (yz === 2) k *= 1.4; else if (yz === 3) k *= 2;
        k *= kaldirimK(a, i, [1, 1.3, 1.3, 3, 1.05, 1.05]);
        if (b & 16) ek += 30;
        return L * k + ek;
      }
    },
    bebek: {
      ad: "Bebek arabası", hiz: 1.0,
      m(a, i) {
        const b = a.b[i], L = a.L[i], e = a.eg[i] / 1000;
        if (b & 64) return INF;
        let k = 1, ek = 0;
        if (b & 1) { if (b & 4) k *= 1.5; else { k *= 25; ek += 200; } }
        if (e > 0.10) k *= 3; else if (e > 0.06) k *= 1.6;
        const yz = a.yz[i]; if (yz === 2) k *= 2.2; else if (yz === 3) k *= 3;
        k *= kaldirimK(a, i, [1, 1.5, 1.4, 3.5, 1.1, 1.1]);
        if (b & 16) ek += 80;
        return L * k + ek;
      }
    }
  };

  // araç yolunda kaldırım bilgisine göre çarpan: [var, ayrı çizilmiş, yok(ara sokak), yok(ana yol), veri yok(ara), veri yok(ana)]
  function kaldirimK(a, i, t) {
    if (a.yt[i] !== 0) return 1;
    const ana = (a.b[i] & 2048) > 0, kd = a.kd[i];
    if (kd === 1) return t[0];
    if (kd === 2) return t[1];
    if (kd === 3) return ana ? t[3] : t[2];
    if (kd === 4) return ana ? t[5] : t[4];
    return 1;
  }

  function hazirla(a) {
    const n = a.nx.length, m = a.u.length;
    const der = new Int32Array(n + 1);
    for (let i = 0; i < m; i++) { der[a.u[i] + 1]++; der[a.v[i] + 1]++; }
    for (let i = 0; i < n; i++) der[i + 1] += der[i];
    const kn = new Int32Array(2 * m), dol = der.slice(0, n);
    for (let i = 0; i < m; i++) { kn[dol[a.u[i]]++] = i; kn[dol[a.v[i]]++] = i; }
    a._der = der; a._kn = kn;
    a.lon = Float64Array.from(a.nx, x => a.base[0] + x / 1e6);
    a.lat = Float64Array.from(a.ny, y => a.base[1] + y / 1e6);
    a._mx = 111320 * Math.cos(a.merkez[1] * Math.PI / 180); a._my = 110574;
    a._acik = new Uint8Array(n);
    for (let i = 0; i < m; i++) if (!(a.b[i] & 512)) { a._acik[a.u[i]] = 1; a._acik[a.v[i]] = 1; }
    // en büyük bağlı parça: nokta oraya bağlanır (kopuk küçük yol parçalarına değil)
    const par = new Int32Array(n).fill(-1); let enB = -1, enS = 0, no = 0;
    for (let k = 0; k < n; k++) {
      if (par[k] >= 0 || !a._acik[k]) continue;
      const yig = [k]; par[k] = no; let say = 0;
      while (yig.length) { const x = yig.pop(); say++;
        for (let j = der[x]; j < der[x + 1]; j++) { const e = kn[j]; if (a.b[e] & 512) continue; const y = a.u[e] === x ? a.v[e] : a.u[e]; if (par[y] < 0) { par[y] = no; yig.push(y); } } }
      if (say > enS) { enS = say; enB = no; } no++;
    }
    a._ana = new Uint8Array(n); for (let k = 0; k < n; k++) if (par[k] === enB) a._ana[k] = 1;
    return a;
  }

  function maliyetler(a, p) {
    const P = PROFIL[p], m = a.u.length, c = new Float64Array(m);
    for (let i = 0; i < m; i++) c[i] = (a.b[i] & 512) ? INF : P.m(a, i);
    return c;
  }

  // ikili yığınlı Dijkstra; s -> t
  function bul(a, c, s, t) {
    const n = a.nx.length, d = new Float64Array(n).fill(INF), onc = new Int32Array(n).fill(-1);
    const hk = [], hd = [];
    const it = (x, y) => { hk.push(x); hd.push(y); let j = hk.length - 1; while (j > 0) { const p = (j - 1) >> 1; if (hd[p] <= hd[j]) break; [hk[p], hk[j]] = [hk[j], hk[p]]; [hd[p], hd[j]] = [hd[j], hd[p]]; j = p; } };
    const al = () => { const x = hk[0], y = hd[0], lk = hk.pop(), ld = hd.pop(); if (hk.length) { hk[0] = lk; hd[0] = ld; let j = 0; for (;;) { const l = 2 * j + 1, r = l + 1; let e = j; if (l < hk.length && hd[l] < hd[e]) e = l; if (r < hk.length && hd[r] < hd[e]) e = r; if (e === j) break; [hk[e], hk[j]] = [hk[j], hk[e]]; [hd[e], hd[j]] = [hd[j], hd[e]]; j = e; } } return [x, y]; };
    d[s] = 0; it(s, 0);
    while (hk.length) {
      const [x, dx] = al();
      if (dx > d[x]) continue;
      if (x === t) break;
      for (let k = a._der[x]; k < a._der[x + 1]; k++) {
        const e = a._kn[k], w = c[e]; if (w === INF) continue;
        const y = a.u[e] === x ? a.v[e] : a.u[e], nd = dx + w;
        if (nd < d[y]) { d[y] = nd; onc[y] = e; it(y, nd); }
      }
    }
    if (d[t] === INF) return null;
    const ke = [], yon = []; let x = t;
    while (x !== s) { const e = onc[x]; ke.push(e); const y = a.u[e] === x ? a.v[e] : a.u[e]; yon.push(a.u[e] === y ? 1 : -1); x = y; }
    ke.reverse(); yon.reverse();
    return { ke, yon, maliyet: d[t] };
  }

  // Rota seçenekleri. Profil rotası eğimi cezalandırır ama yasaklamaz; dik bir kesim kısa bir yoldaysa onu seçebilir.
  // Burada aynı profil maliyetiyle, eğimi E'den dik kesimler kapatılarak rotalar aranır (E küçükten büyüğe):
  //   en düz   = yol bulunan en küçük E (iki nokta arasında kaçınılamayan en dik eğim; DEM tahmini)
  //   dengeli  = profil rotasından en çok %40 uzun olan rotalar içinde en küçük E'li olan
  // Sonuçlar aynıysa tekrar edilmez. Her öğe: { ad, r, esik }.
  const ESIK = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.12, 0.14, 0.17, 0.20, 0.25, 0.30];
  function esikliBul(a, c, s, t, E, k) {
    for (let i = 0; i < c.length; i++) k[i] = a.eg[i] / 1000 > E ? INF : c[i];
    return bul(a, k, s, t);
  }
  function uzun(a, r) { let L = 0; for (const e of r.ke) L += a.L[e]; return L; }
  function enDik(a, r) { let m = 0; for (const e of r.ke) if (a.eg[e] > m) m = a.eg[e]; return m / 1000; }
  function secenekler(a, c, s, t, oran = 1.4) {
    const r0 = bul(a, c, s, t); if (!r0) return [];
    const L0 = uzun(a, r0), d0 = enDik(a, r0), k = new Float64Array(c.length);
    const liste = [{ ad: "kisa", r: r0, esik: null, L: L0, dik: d0 }];
    if (d0 <= 0.05) return liste;                           // zaten düz: seçenek aramaya gerek yok
    let duz = null, deng = null;
    for (const E of ESIK) {
      if (E > d0 - 0.02) break;                             // en az 2 puan daha düz olmayan seçenek gösterilmez
      const r = esikliBul(a, c, s, t, E, k); if (!r) continue;
      const L = uzun(a, r), o = { r, esik: E, L, dik: enDik(a, r) };
      if (!duz) duz = o;
      if (!deng && L <= L0 * oran) { deng = o; break; }
    }
    const ayni = (x, y) => x && y && Math.abs(x.L - y.L) < 5 && Math.abs(x.dik - y.dik) < 0.001;
    if (deng && !ayni(deng, liste[0])) liste.push({ ad: "dengeli", ...deng });
    if (duz && !ayni(duz, liste[0]) && !ayni(duz, deng)) liste.push({ ad: "duz", ...duz });
    return liste;
  }

  // Bir maliyet dizisine göre (o profille geçilebilen kenarlar) en büyük bağlı parçanın düğüm maskesi.
  // Profil noktası buna bağlanır: tekerlekli için yalnız merdivenle ulaşılan bir köşeye bağlanmasın.
  const _maske = new WeakMap();
  function anaMaske(a, c) {
    if (_maske.has(c)) return _maske.get(c);
    const n = a.nx.length, par = new Int32Array(n).fill(-1); let enB = -1, enS = 0, no = 0;
    for (let k = 0; k < n; k++) {
      if (par[k] >= 0 || !a._ana[k]) continue;
      const yig = [k]; par[k] = no; let say = 0;
      while (yig.length) { const x = yig.pop(); say++;
        for (let j = a._der[x]; j < a._der[x + 1]; j++) { const e = a._kn[j]; if (c[e] === INF) continue; const y = a.u[e] === x ? a.v[e] : a.u[e]; if (par[y] < 0) { par[y] = no; yig.push(y); } } }
      if (say > enS) { enS = say; enB = no; } no++;
    }
    const m = new Uint8Array(n); for (let k = 0; k < n; k++) if (par[k] === enB) m[k] = 1;
    _maske.set(c, m); return m;
  }

  function enYakin(a, lon, lat, maske) {
    const M = maske || a._ana;
    let en = -1, ed = INF;
    for (let i = 0; i < a.lon.length; i++) {
      if (!M[i]) continue;
      const dx = (a.lon[i] - lon) * a._mx, dy = (a.lat[i] - lat) * a._my, d = dx * dx + dy * dy;
      if (d < ed) { ed = d; en = i; }
    }
    return { dugum: en, m: Math.sqrt(ed) };
  }

  // Rotanın uç düğümleri. En yakın düğüm bir alt geçitte ya da merdiven ucundaysa rota gereksiz dolanabilir (Kayseri meydanı:
  // 2,8 km yerine 1,2 km). Bu yüzden merdivensiz ağdaki en yakın düğüm de denenir; o düğüm en çok 30 m daha uzaktaysa ve
  // toplam yol en az 50 m kısalıyorsa o kullanılır.
  function uclar(a, c, A, B, maske, duz) {
    const s = enYakin(a, A[0], A[1], maske), t = enYakin(a, B[0], B[1], maske);
    const s2 = enYakin(a, A[0], A[1], duz), t2 = enYakin(a, B[0], B[1], duz);
    const top = (x, y) => { const r = bul(a, c, x.dugum, y.dugum); return r ? uzun(a, r) + x.m + y.m : INF; };
    let en = [s, t], L = null;
    for (const [x, y] of [[s2, t], [s, t2], [s2, t2]]) {
      if ((x.dugum === s.dugum && y.dugum === t.dugum) || x.m > s.m + 30 || y.m > t.m + 30) continue;
      if (L === null) L = top(s, t) - 50;
      const l = top(x, y); if (l < L) { L = l; en = [x, y]; }
    }
    return en;
  }

  function ozet(a, r, p) {
    const o = { uzunluk: 0, sure_dk: 0, merdiven: 0, merdiven_m: 0, en_dik: 0, dik5_m: 0, dik8_m: 0, veri_yok_m: 0, kaldirim_yok_m: 0,
                kaldirim_var_m: 0, yaya_yolu_m: 0, puruzlu_m: 0, toprak_m: 0, yuzey_bilinmiyor_m: 0, yuksek_kerb: 0, osm_egim_m: 0 };
    for (const i of r.ke) {
      const L = a.L[i], b = a.b[i], e = a.eg[i] / 1000;
      o.uzunluk += L;
      if (b & 1) { o.merdiven++; o.merdiven_m += L; }
      if (e > o.en_dik) o.en_dik = e;
      if (e > 0.05) o.dik5_m += L; if (e > 0.08) o.dik8_m += L;
      if (a.ek[i]) o.osm_egim_m += L;
      if (a.yt[i] === 0) { if (a.kd[i] === 4) o.veri_yok_m += L; else if (a.kd[i] === 3) o.kaldirim_yok_m += L; else o.kaldirim_var_m += L; }
      else o.yaya_yolu_m += L;
      if (a.yz[i] === 2) o.puruzlu_m += L; else if (a.yz[i] === 3) o.toprak_m += L; else if (a.yz[i] === 0) o.yuzey_bilinmiyor_m += L;
      if (b & 16) o.yuksek_kerb++;
    }
    o.sure_dk = (o.uzunluk / PROFIL[p].hiz + o.merdiven_m * 1.5) / 60;
    return o;
  }

  // Rotanın ana caddeyi (primary/secondary/trunk) karşıdan karşıya geçtiği kavşaklar (ana cadde düğümün iki yanında sürüyor, rota ona girmeden geçiyor). gecitli: o kavşakta OSM'de yaya geçidi çizgisi var.
  // Geçidi işaretlenmemiş kavşakta rampa, ışık ya da çizgi olup olmadığı bilinmez (çoğu zaman yalnız veri eksik).
  const _kav = new WeakMap();
  function gecisler(a, r) {
    if (!_kav.has(a)) {
      const n = a.lon.length, anaD = new Uint8Array(n), gecD = new Uint8Array(n);
      for (let e = 0; e < a.u.length; e++) {
        if ((a.b[e] & 2048) && a.yt[e] === 0) { anaD[a.u[e]]++; anaD[a.v[e]]++; }
        if (a.yt[e] === 2) { gecD[a.u[e]] = 1; gecD[a.v[e]] = 1; }
      }
      _kav.set(a, { anaD, gecD });
    }
    const { anaD, gecD } = _kav.get(a), ana = e => (a.b[e] & 2048) && a.yt[e] === 0, out = [];
    for (let j = 1; j < r.ke.length; j++) {
      const e0 = r.ke[j - 1], e = r.ke[j], x = (a.u[e0] === a.u[e] || a.u[e0] === a.v[e]) ? a.u[e0] : a.v[e0];
      if (anaD[x] >= 2 && !ana(e0) && !ana(e)) out.push({ dugum: x, ll: [a.lon[x], a.lat[x]], gecitli: !!(gecD[x] || a.yt[e0] === 2 || a.yt[e] === 2) });
    }
    return out;
  }

  // rota çizgisi: kenar geometrilerini yönüne göre birleştirir; her kenar için ayrı parça da döner
  function geometri(a, r) {
    const parca = [];
    r.ke.forEach((e, j) => {
      const g0 = a.g0[e], gn = a.gn[e], c = [];
      for (let k = 0; k < gn; k++) c.push([a.base[0] + a.gx[g0 + k] / 1e6, a.base[1] + a.gy[g0 + k] / 1e6]);
      if (r.yon[j] < 0) c.reverse();
      parca.push({ e, c });
    });
    return parca;
  }

  const Rota = { PROFIL, hazirla, maliyetler, bul, secenekler, anaMaske, enYakin, uclar, uzun, ozet, geometri, gecisler };
  g.Rota = Rota;
  if (typeof module !== "undefined") module.exports = Rota;
})(typeof window !== "undefined" ? window : globalThis);
