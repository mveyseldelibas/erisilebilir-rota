"""OSM yaya ağı + DEM eğimi -> sayfanın okuduğu sıkıştırılmış ağ dosyası (web/veri/<pilot>.json).

Kenar başına:
  yt  yürüme türü   0 araç yolu, 1 ayrı çizilmiş kaldırım (footway=sidewalk), 2 yaya geçidi, 3 yaya yolu/meydan/patika, 4 merdiven
  kd  kaldırım bilgisi (yalnız araç yolunda anlamlı)
        0 uygulanmaz (yaya yolu), 1 kaldırım var, 2 kaldırım ayrı çizilmiş (sidewalk=separate), 3 kaldırım yok, 4 VERİ YOK
  yz  yüzey  0 bilinmiyor, 1 düzgün (asfalt, beton, karo), 2 pürüzlü (Arnavut kaldırımı, parke taşı, taş), 3 toprak/çakıl
  eg  eğim (binde, mutlak), ek eğim kaynağı 0 DEM, 1 OSM incline (sayısal)
  b   bit alanı: 1 merdiven, 2 tekerlekli rampası, 4 bebek arabası rampası, 8 tırabzan, 16 yüksek kaldırım taşı,
      32 alçaltılmış/düz kaldırım taşı, 64 geçilmez engel (turnike, kollu kapı vb.), 128 wheelchair=no, 256 wheelchair=yes,
      512 yayaya kapalı, 1024 incline=up/down (büyüklüğü bilinmiyor), 2048 ana yol (primary/secondary/trunk)

Eğim: Copernicus GLO-30 bir YÜZEY modelidir (bina ve ağaç dahil, 1 m düşey çözünürlük). Bina tepelerini atmak için
gri açma (morfolojik opening, 5x5 piksel ≈ 150 m) ve hafif yumuşatma (sigma 1 piksel) uygulanır; kenar boyunca 30 m pencerede
en dik eğim alınır, 30 m'den kısa kenarlarda pencere kenarın doğrultusunda 30 m'ye uzatılır. OSM'de sayısal incline varsa o kullanılır.

Kullanım: python ag_kur.py [pilot ...]
"""
import json, math, os, re, sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds
from scipy import ndimage

from pilotlar import PILOT

KOK = Path(__file__).resolve().parents[1]
ZEMIN = Path(os.environ.get("ER_ZEMIN", KOK / "veri" / "zemin"))   # il=<no>/yukseklik.tif (Copernicus GLO-30 kırpıntısı)
ACMA_PX, SIGMA_PX = 5, 1.0

ARAC = {"primary", "secondary", "tertiary", "unclassified", "residential", "service", "primary_link", "secondary_link",
        "tertiary_link", "road", "trunk", "trunk_link", "track"}
ANA = {"primary", "secondary", "primary_link", "secondary_link", "trunk", "trunk_link"}
YAYA = {"footway", "pedestrian", "path", "living_street", "corridor", "cycleway", "bridleway"}
DUZ = {"asphalt", "concrete", "paved", "paving_stones", "concrete:plates", "concrete:lanes", "metal", "tartan", "rubber", "chipseal"}
PURUZ = {"sett", "cobblestone", "unhewn_cobblestone", "stone", "pebblestone", "wood", "grass_paver", "rock", "bricks", "cobblestone:flattened"}
TOPRAK = {"unpaved", "gravel", "dirt", "ground", "grass", "sand", "mud", "earth", "fine_gravel", "compacted", "woodchips"}
ENGEL = {"turnstile", "kissing_gate", "stile", "full-height_turnstile", "cycle_barrier", "swing_gate", "log", "fence", "wall", "chain"}
SW_VAR = {"both", "left", "right", "yes"}


def yuzey(tg):
    s = (tg.get("sidewalk:surface") or tg.get("sidewalk:both:surface") or tg.get("surface") or "").split(";")[0]
    sm = tg.get("smoothness", "")
    if s in TOPRAK: return 3
    if s in PURUZ or sm in ("bad", "very_bad", "horrible", "very_horrible", "impassable"): return 2
    if s in DUZ: return 1
    return 0


def kaldirim(tg, hw):
    if hw not in ARAC: return 0
    d = [tg.get(k) for k in ("sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right")]
    d = [x for x in d if x]
    if not d: return 4
    if any(x in SW_VAR for x in d): return 1
    if any(x == "separate" for x in d): return 2
    if any(x in ("no", "none") for x in d): return 3
    return 4


def egim_sayi(v):
    """incline -> (oran, belirsiz_mi)"""
    if not v: return None, False
    v = v.strip().lower()
    if v in ("up", "down", "yes"): return None, True
    m = re.match(r"^([-+]?\d+(?:[.,]\d+)?)\s*(%|°)?$", v)
    if not m: return None, False
    x = float(m.group(1).replace(",", "."))
    if m.group(2) == "°": x = math.tan(math.radians(abs(x))) * 100
    return abs(x) / 100, False


def yaya_kapali(tg, hw, yol_m=0.0):
    foot = tg.get("foot", "")
    if foot in ("yes", "designated", "permissive"): return False
    if foot in ("no", "private", "use_sidepath"): return True
    if tg.get("access") in ("no", "private") and foot == "": return True
    if hw in ("motorway", "motorway_link", "busway", "bus_guideway"): return True
    # uzun araç tüneli (yaya kaldırımı etiketlenmemiş): yayaya kapalı sayılır
    if tg.get("tunnel") in ("yes", "culvert") and hw in ARAC and yol_m > 150 and kaldirim(tg, hw) != 1: return True
    if hw in ("trunk", "trunk_link") and kaldirim(tg, hw) != 1: return True
    return False


class Dem:
    def __init__(self, il, kutu):
        pay = 0.02
        with rasterio.open(ZEMIN / f"il={il}" / "yukseklik.tif") as r:
            w = from_bounds(kutu[0] - pay, kutu[1] - pay, kutu[2] + pay, kutu[3] + pay, r.transform).round_offsets().round_lengths()
            self.ham = r.read(1, window=w).astype(np.float32)
            self.tr = r.window_transform(w)
        self.ham[self.ham < -50] = np.nan
        a = np.nan_to_num(self.ham, nan=float(np.nanmedian(self.ham)))
        self.suz = ndimage.gaussian_filter(ndimage.grey_opening(a, size=(ACMA_PX, ACMA_PX)), SIGMA_PX)
        self.yum = ndimage.gaussian_filter(a, SIGMA_PX)

    def ornek(self, lon, lat, katman="suz"):
        inv = ~self.tr
        c, r = inv * (np.asarray(lon), np.asarray(lat))
        return ndimage.map_coordinates(getattr(self, katman), [np.asarray(r) - 0.5, np.asarray(c) - 0.5], order=1, mode="nearest")


def metre(lat):
    return 111320 * math.cos(math.radians(lat)), 110574


def kur(p):
    P = PILOT[p]
    osm = json.loads((KOK / "veri" / f"osm_{p}.json").read_text(encoding="utf-8"))
    Y, D = osm["yol"], {int(k): v for k, v in osm["dugum"].items()}
    mx, my = metre(P["merkez"][1])
    # köşe: birden çok yolda geçen ya da uç olan düğümler; etiketli engel düğümleri iç düğüm kalır (kenara yazılır)
    say = {}
    for y in Y.values():
        n = y["n"]
        for i, r in enumerate(n):
            say[r] = say.get(r, 0) + (2 if i in (0, len(n) - 1) else 1)
    kose = {r for r, c in say.items() if c > 1}
    vid = {}
    def vno(r):
        if r not in vid: vid[r] = len(vid)
        return vid[r]
    E = []
    for wid, y in Y.items():
        tg, n = y["t"], [r for r in y["n"] if r in D]
        if len(n) < 2: continue
        hw = tg["highway"]
        lo = [D[r][0] for r in n]; la = [D[r][1] for r in n]
        yol_m = sum(math.hypot((lo[i + 1] - lo[i]) * mx, (la[i + 1] - la[i]) * my) for i in range(len(n) - 1))
        ortak = {"hw": hw, "tg": tg, "wid": int(wid), "yol_m": yol_m}
        bas = 0
        for i in range(1, len(n)):
            if n[i] in kose or i == len(n) - 1:
                E.append((n[bas:i + 1], ortak)); bas = i
    # kutu kırpma (en az bir ucu kutunun 150 m dışına taşmayan kenarlar)
    k = P["kutu"]; pd = 0.0015
    def icerde(r):
        x, yy = D[r][0], D[r][1]
        return k[0] - pd <= x <= k[2] + pd and k[1] - pd <= yy <= k[3] + pd
    E = [e for e in E if icerde(e[0][0]) or icerde(e[0][-1])]
    dem = Dem(P["il"], k)
    isimler, isim_no = [""], {"": 0}
    out = {x: [] for x in ("u", "v", "L", "yt", "kd", "yz", "eg", "ek", "b", "ad", "w", "g0", "gn")}
    G = []
    egim_ham, egim_yum = [], []
    for ns, o in E:
        tg, hw = o["tg"], o["hw"]
        lon = np.array([D[r][0] for r in ns]); lat = np.array([D[r][1] for r in ns])
        dx = np.diff(lon) * mx; dy = np.diff(lat) * my
        seg = np.hypot(dx, dy); L = float(seg.sum())
        if L < 0.05: continue
        # eğim
        def egim(katman):
            if L < 30:
                cx, cy = (lon[0] + lon[-1]) / 2, (lat[0] + lat[-1]) / 2
                ux, uy = (lon[-1] - lon[0]) * mx, (lat[-1] - lat[0]) * my
                nn = math.hypot(ux, uy) or 1.0
                ux, uy = ux / nn * 15 / mx, uy / nn * 15 / my
                z = dem.ornek([cx - ux, cx + ux], [cy - uy, cy + uy], katman)
                return abs(float(z[1] - z[0])) / 30
            cum = np.r_[0, np.cumsum(seg)]
            t = np.arange(0, L + 0.01, 10.0)
            zx = np.interp(t, cum, lon); zy = np.interp(t, cum, lat)
            z = dem.ornek(zx, zy, katman)
            w = 3  # 30 m
            if len(z) <= w: return abs(float(z[-1] - z[0])) / max(L, 1)
            return float(np.max(np.abs(z[w:] - z[:-w]))) / 30
        eg_dem = egim("suz"); egim_ham.append(egim("ham")); egim_yum.append(egim("yum"))
        inc, inc_belirsiz = egim_sayi(tg.get("incline"))
        b = 0
        if hw == "steps":
            b |= 1
            rw, rs, rr = tg.get("ramp:wheelchair"), tg.get("ramp:stroller"), tg.get("ramp")
            if rw == "yes": b |= 2 | 4
            if rs == "yes" or rr == "yes": b |= 4
            if tg.get("handrail") in ("yes",) or any(tg.get(x) == "yes" for x in ("handrail:left", "handrail:right", "handrail:center")): b |= 8
        ic = ns if o["tg"].get("footway") == "crossing" or hw in ("footway", "path") else ns[1:-1]
        for r in ic:
            t2 = D[r][2] if len(D[r]) > 2 else {}
            kb = t2.get("kerb") or (t2.get("barrier") == "kerb" and t2.get("kerb", "raised"))
            if kb in ("raised", "rolled", "yes"): b |= 16
            elif kb in ("lowered", "flush", "no"): b |= 32
            if t2.get("barrier") in ENGEL: b |= 64
        if tg.get("barrier") in ENGEL: b |= 64
        wc = tg.get("wheelchair")
        if wc == "no": b |= 128
        if wc in ("yes", "designated"): b |= 256
        if yaya_kapali(tg, hw, o["yol_m"]): b |= 512
        if inc_belirsiz: b |= 1024
        if hw in ANA: b |= 2048
        if hw == "steps": yt = 4
        elif tg.get("footway") == "sidewalk": yt = 1
        elif tg.get("footway") == "crossing" or tg.get("highway") == "crossing": yt = 2
        elif hw in YAYA or hw not in ARAC: yt = 3
        else: yt = 0
        ad = tg.get("name", "")
        if ad not in isim_no: isim_no[ad] = len(isimler); isimler.append(ad)
        out["u"].append(vno(ns[0])); out["v"].append(vno(ns[-1])); out["L"].append(round(L, 1))
        out["yt"].append(yt); out["kd"].append(kaldirim(tg, hw)); out["yz"].append(yuzey(tg))
        out["eg"].append(int(round(1000 * (inc if inc is not None else eg_dem)))); out["ek"].append(1 if inc is not None else 0)
        out["b"].append(b); out["ad"].append(isim_no[ad])
        try: out["w"].append(round(float(tg.get("width", "").split()[0].replace(",", ".")), 1))
        except Exception: out["w"].append(0)
        out["g0"].append(len(G) // 2); out["gn"].append(len(ns))
        for x, yy in zip(lon, lat): G += [x, yy]
        o.setdefault("_eg_dem", []).append((eg_dem, inc))
    # düğüm koordinatları ve yükselti
    nod = np.zeros((len(vid), 2))
    for r, i in vid.items(): nod[i] = D[r][:2]
    z = dem.ornek(nod[:, 0], nod[:, 1])
    base = [round(k[0], 3), round(k[1], 3)]
    q = lambda a, b0: [int(round((x - b0) * 1e6)) for x in a]
    Ga = np.array(G).reshape(-1, 2)
    web = {"pilot": p, "ad": P["ad"], "kutu": k, "merkez": P["merkez"], "zoom": P["zoom"], "kaynak": osm["kaynak"],
           "base": base, "nx": q(nod[:, 0], base[0]), "ny": q(nod[:, 1], base[1]), "nz": [int(round(v * 10)) for v in z],
           "gx": q(Ga[:, 0], base[0]), "gy": q(Ga[:, 1], base[1]), "isim": isimler, **out}
    # kapsam özeti (uzunlukça)
    L = np.array(out["L"]); kd = np.array(out["kd"]); yt = np.array(out["yt"]); yz = np.array(out["yz"]); b = np.array(out["b"])
    eg = np.array(out["eg"]) / 1000; ek = np.array(out["ek"])
    arac = (yt == 0) & ((b & 512) == 0)
    yurunur = (b & 512) == 0
    ham = np.array(egim_ham); yum = np.array(egim_yum); suz = np.where(ek == 1, np.nan, eg)
    kap = {
        "kenar": int(len(L)), "yurunur_km": round(float(L[yurunur].sum()) / 1000, 1),
        "arac_yolu_km": round(float(L[arac].sum()) / 1000, 1),
        "arac_yolu_kaldirim_bilgisi_var_pay": round(float(L[arac & (kd != 4)].sum() / L[arac].sum()), 4),
        "arac_yolu_kaldirim_var_pay": round(float(L[arac & np.isin(kd, [1, 2])].sum() / L[arac].sum()), 4),
        "arac_yolu_kaldirim_yok_pay": round(float(L[arac & (kd == 3)].sum() / L[arac].sum()), 4),
        "ana_yol_kaldirim_bilgisi_var_pay": round(float(L[arac & ((b & 2048) > 0) & (kd != 4)].sum() / max(L[arac & ((b & 2048) > 0)].sum(), 1)), 4),
        "ayri_kaldirim_cizgisi_km": round(float(L[yt == 1].sum()) / 1000, 2),
        "yaya_gecidi_sayi": int((yt == 2).sum()),
        "yaya_yolu_km": round(float(L[yt == 3].sum()) / 1000, 2),
        "merdiven_kenar": int((yt == 4).sum()), "merdiven_m": round(float(L[yt == 4].sum()), 0),
        "merdiven_rampali_tekerlekli": int(((b & 2) > 0).sum()), "merdiven_tirabzanli": int(((b & 8) > 0).sum()),
        "yurunur_yuzey_bilgisi_var_pay": round(float(L[yurunur & (yz > 0)].sum() / L[yurunur].sum()), 4),
        "yurunur_puruzlu_km": round(float(L[yurunur & (yz == 2)].sum()) / 1000, 2),
        "yurunur_toprak_km": round(float(L[yurunur & (yz == 3)].sum()) / 1000, 2),
        "osm_sayisal_egim_kenar": int(ek.sum()), "osm_egim_belirsiz_kenar": int(((b & 1024) > 0).sum()),
        "kaldirim_tasi_yuksek_kenar": int(((b & 16) > 0).sum()), "kaldirim_tasi_alcak_kenar": int(((b & 32) > 0).sum()),
        "gecilmez_engel_kenar": int(((b & 64) > 0).sum()),
        "dem": {
            "yontem": f"GLO-30, gri açma {ACMA_PX}x{ACMA_PX} px + gauss {SIGMA_PX} px, 30 m pencerede en dik",
            "egim_5_ustu_pay_ham": round(float(L[yurunur & (ham > 0.05)].sum() / L[yurunur].sum()), 4),
            "egim_5_ustu_pay_yumusak": round(float(L[yurunur & (yum > 0.05)].sum() / L[yurunur].sum()), 4),
            "egim_5_ustu_pay_suzulmus": round(float(np.nansum(L[yurunur & (suz > 0.05)]) / L[yurunur].sum()), 4),
            "egim_8_ustu_pay_suzulmus": round(float(np.nansum(L[yurunur & (suz > 0.08)]) / L[yurunur].sum()), 4),
            "merdivende_egim_ortanca_suzulmus": round(float(np.median(eg[(yt == 4) & (ek == 0)])) if ((yt == 4) & (ek == 0)).any() else -1, 4),
            "araç_yolunda_egim_ortanca_suzulmus": round(float(np.median(eg[arac & (ek == 0)])), 4),
        },
    }
    # OSM sayısal incline ile DEM karşılaştırması (aynı kenarlar)
    cift = [(e[0], e[1]) for o in [x[1] for x in E] for e in o.get("_eg_dem", []) if e[1] is not None]
    cift = list({id(o): o for o in [x[1] for x in E]}.values())
    pairs = []
    for o in cift:
        for de, inc in o.get("_eg_dem", []):
            if inc is not None: pairs.append((de, inc))
    if pairs:
        a = np.array(pairs)
        kap["dem_osm_incline_karsilastirma"] = {"kenar": len(a), "ortalama_fark_puan_dem_eksi_osm": round(float(np.mean(a[:, 0] - a[:, 1])) * 100, 2), "dem_ortanca": round(float(np.median(a[:, 0])) * 100, 1), "osm_ortanca": round(float(np.median(a[:, 1])) * 100, 1), "ortalama_mutlak_fark_puan": round(float(np.mean(np.abs(a[:, 0] - a[:, 1]))) * 100, 2),
                                                "spearman": round(float(_spearman(a[:, 0], a[:, 1])), 3) if len(a) > 4 else None}
    web["kapsam"] = kap
    (KOK / "web" / "veri").mkdir(parents=True, exist_ok=True)
    (KOK / "web" / "veri" / f"{p}.json").write_text(json.dumps(web, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (KOK / "sonuc").mkdir(exist_ok=True)
    (KOK / "sonuc" / f"kapsam_{p}.json").write_text(json.dumps(kap, ensure_ascii=False, indent=1), encoding="utf-8")
    print(p, json.dumps(kap, ensure_ascii=False, indent=1))


def _spearman(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]


if __name__ == "__main__":
    for p in sys.argv[1:] or list(PILOT):
        kur(p)
