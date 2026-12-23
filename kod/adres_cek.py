"""Pilot bölgeler için çevrimdışı arama dizini: sokak adları, yer adları, adlı yapılar ve adresler.

Arama tarayıcıda, bu dosyadan yapılır; yazılan adres hiçbir sunucuya gitmez.
Kaynaklar (hepsi © OpenStreetMap katkıcıları, ODbL 1.0):
  - yaya ağındaki yol adları (web/veri/<pilot>.json)
  - il bina GeoParquet'i (ad, addr:street + addr:housenumber), satır grubu satır grubu okunur
  - il düğüm GeoParquet'i (mahalle, semt, yer adları)
  - isteğe bağlı: PBF'teki adlı/adresli düğümler (eczane, durak, hastane...)  -> --pbf
Kullanım: python adres_cek.py [--pbf] [pilot ...]
Çıktı:    web/veri/<pilot>_ara.json  [[ad, tür, lon, lat], ...]
"""
import json, math, os, sys, time
from collections import defaultdict
from pathlib import Path

import psutil
import pyarrow.parquet as pq
import shapely

KOK = Path(__file__).resolve().parents[1]
PBF = Path(os.environ.get("ER_PBF", KOK / "veri" / "turkey-latest.osm.pbf"))
IL = Path(os.environ.get("ER_IL", KOK / "veri" / "osm_il"))      # bina/, dugum_ll/ il=<no>/ GeoParquet
from pilotlar import PILOT

TUR = {  # (anahtar, değer) -> Türkçe tür
    ("amenity", "hospital"): "hastane", ("amenity", "clinic"): "sağlık", ("amenity", "doctors"): "sağlık", ("healthcare", "*"): "sağlık",
    ("amenity", "pharmacy"): "eczane", ("amenity", "school"): "okul", ("amenity", "kindergarten"): "anaokulu", ("amenity", "university"): "üniversite",
    ("amenity", "college"): "okul", ("amenity", "place_of_worship"): "ibadet yeri", ("amenity", "townhall"): "belediye",
    ("office", "government"): "resmî kurum", ("amenity", "courthouse"): "adliye", ("amenity", "police"): "polis",
    ("amenity", "post_office"): "PTT", ("amenity", "bank"): "banka", ("amenity", "library"): "kütüphane", ("amenity", "theatre"): "tiyatro",
    ("amenity", "cinema"): "sinema", ("amenity", "marketplace"): "pazar", ("amenity", "bus_station"): "otogar",
    ("amenity", "ferry_terminal"): "iskele", ("amenity", "toilets"): "tuvalet", ("amenity", "parking"): "otopark",
    ("amenity", "restaurant"): "lokanta", ("amenity", "cafe"): "kafe", ("amenity", "fast_food"): "lokanta",
    ("highway", "bus_stop"): "durak", ("public_transport", "station"): "istasyon", ("railway", "station"): "istasyon",
    ("railway", "subway_entrance"): "metro girişi", ("railway", "tram_stop"): "tramvay durağı", ("railway", "halt"): "istasyon",
    ("tourism", "museum"): "müze", ("tourism", "hotel"): "otel", ("tourism", "attraction"): "gezilecek yer", ("historic", "*"): "tarihî yer",
    ("leisure", "park"): "park", ("shop", "mall"): "AVM", ("shop", "supermarket"): "market", ("shop", "*"): "dükkân",
    ("amenity", "*"): "yer", ("tourism", "*"): "turistik", ("building", "*"): "yapı", ("office", "*"): "ofis",
}
YER = {"suburb": "semt", "neighbourhood": "mahalle", "quarter": "mahalle", "village": "köy", "locality": "mevki", "square": "meydan", "city_block": "mahalle"}


def tur_bul(tg):
    for (k, v), ad in TUR.items():
        if k in tg and (v == "*" or tg[k] == v):
            return ad
    if tg.get("place") in YER: return YER[tg["place"]]
    return None


def icinde(k, lon, lat):
    return k[0] <= lon <= k[2] and k[1] <= lat <= k[3]


def adres_ad(tg):
    s, n = tg.get("addr:street"), tg.get("addr:housenumber")
    return f"{s} No {n}" if s and n else None


def sokaklar(p):
    a = json.loads((KOK / "web" / "veri" / f"{p}.json").read_text(encoding="utf-8"))
    bx, by = a["base"]
    grup = defaultdict(list)
    for i in range(len(a["u"])):
        ad = a["isim"][a["ad"][i]]
        if not ad or a["b"][i] & 512: continue
        g0, gn = a["g0"][i], a["gn"][i]
        m = g0 + gn // 2
        grup[ad].append((bx + a["gx"][m] / 1e6, by + a["gy"][m] / 1e6, a["L"][i]))
    out = []
    for ad, pt in grup.items():
        L = sum(x[2] for x in pt) or 1
        cx, cy = sum(x[0] * x[2] for x in pt) / L, sum(x[1] * x[2] for x in pt) / L
        en = min(pt, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)   # ağırlık merkezine en yakın kendi noktası
        out.append([ad, "sokak", round(en[0], 6), round(en[1], 6)])
    return out


def parke_bina(il, kutular):
    out = defaultdict(list)
    f = pq.ParquetFile(IL / "bina" / f"il={il}" / "data_0.parquet")
    for g in range(f.metadata.num_row_groups):
        t = f.read_row_group(g, columns=["t", "wkb"]).to_pydict()
        sec = [j for j, x in enumerate(t["t"]) if '"name"' in x or "addr:housenumber" in x]
        if not sec: continue
        geo = shapely.from_wkb([bytes.fromhex(t["wkb"][j]) if isinstance(t["wkb"][j], str) else t["wkb"][j] for j in sec])
        mer = shapely.point_on_surface(geo)
        for j, pt in zip(sec, mer):
            lon, lat = pt.x, pt.y
            for p, k in kutular.items():
                if not icinde(k, lon, lat): continue
                tg = json.loads(t["t"][j])
                if tg.get("name"): out[p].append([tg["name"], tur_bul(tg) or "yapı", round(lon, 6), round(lat, 6)])
                a = adres_ad(tg)
                if a: out[p].append([a, "adres", round(lon, 6), round(lat, 6)])
        del t, geo, mer
    return out


def parke_yer(il, kutular):
    out = defaultdict(list)
    t = pq.read_table(IL / "dugum_ll" / f"il={il}").to_pylist()
    for r in t:
        for p, k in kutular.items():
            if icinde(k, r["lon"], r["lat"]):
                tg = json.loads(r["t"])
                if tg.get("name") and (tg.get("place") or tg.get("tourism") or tg.get("historic")):
                    out[p].append([tg["name"], tur_bul(tg) or "yer", round(r["lon"], 6), round(r["lat"], 6)])
    return out


def pbf_dugum(kutular):
    import osmium
    while psutil.virtual_memory().available / 1e9 < float(os.environ.get("ER_RAM_GB", 2.0)):
        print(f"boş RAM {psutil.virtual_memory().available / 1e9:.2f} GB < 2; bekleniyor", flush=True); time.sleep(60)
    out = defaultdict(list)
    t0 = time.time()
    fp = osmium.FileProcessor(str(PBF), osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("name", "addr:housenumber"))
    hucre = defaultdict(list)                       # 0,1° hücre -> o hücreye değen kutular (çok bölgede hızlı eleme)
    for p, k in kutular.items():
        for i in range(math.floor(k[0] * 10), math.floor(k[2] * 10) + 1):
            for j in range(math.floor(k[1] * 10), math.floor(k[3] * 10) + 1):
                hucre[(i, j)].append((p, k))
    for n in fp:
        lon, lat = n.location.lon, n.location.lat
        for p, k in hucre.get((math.floor(lon * 10), math.floor(lat * 10)), ()):
            if not icinde(k, lon, lat): continue
            tg = dict(n.tags)
            tr = tur_bul(tg)
            if tg.get("name") and tr: out[p].append([tg["name"], tr, round(lon, 6), round(lat, 6)])
            a = adres_ad(tg)
            if a: out[p].append([a, "adres", round(lon, 6), round(lat, 6)])
    print("PBF düğümleri", {p: len(v) for p, v in out.items()}, f"{time.time() - t0:.0f} sn", flush=True)
    return out


def main():
    arg = sys.argv[1:]
    pbf = "--pbf" in arg
    secim = [x for x in arg if not x.startswith("--")] or list(PILOT)
    kaynak = defaultdict(list)
    for il in sorted({PILOT[p]["il"] for p in secim}):
        ku = {p: PILOT[p]["kutu"] for p in secim if PILOT[p]["il"] == il}
        for p, v in parke_bina(il, ku).items(): kaynak[p] += v
        for p, v in parke_yer(il, ku).items(): kaynak[p] += v
    if pbf:
        for p, v in pbf_dugum({p: PILOT[p]["kutu"] for p in secim}).items(): kaynak[p] += v
    for p in secim:
        v = sokaklar(p) + kaynak[p]
        gor, son = set(), []
        for x in v:                                   # aynı ad+tür ~50 m içinde tekrar etmesin
            anah = (x[0].strip(), x[1], round(x[2], 3), round(x[3], 3))
            if anah in gor: continue
            gor.add(anah); son.append([x[0].strip(), x[1], x[2], x[3]])
        (KOK / "web" / "veri" / f"{p}_ara.json").write_text(json.dumps(son, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        c = defaultdict(int)
        for x in son: c[x[1]] += 1
        print(p, len(son), dict(sorted(c.items(), key=lambda z: -z[1])[:12]), flush=True)


if __name__ == "__main__":
    main()
