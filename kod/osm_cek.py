"""Pilot bölgeler için OSM yaya ağı: yollar (tüm etiketleriyle) ve köşe düğümleri (konum + erişilebilirlik etiketleri).

Kaynak: Geofabrik turkey-latest.osm.pbf (© OpenStreetMap katkıcıları, ODbL 1.0).
Yol kimlikleri, il yol parke dosyalarından kutuya göre seçilir (yalnız kimlik için; etiketler ve geometri PBF'ten okunur).
Bellek: iki akış geçişi (önce yollar, sonra yalnız gereken düğümler), ~300 MB. Boş RAM 2 GB altındaysa bekler.

Kullanım: python osm_cek.py [pilot ...]   (varsayılan: hepsi)
Çıktı:    veri/osm_<pilot>.json
"""
import json, os, sys, time
from pathlib import Path

import osmium
import psutil
import pyarrow.parquet as pq
import shapely

KOK = Path(__file__).resolve().parents[1]
PBF = Path(os.environ.get("ER_PBF", KOK / "veri" / "turkey-latest.osm.pbf"))          # Geofabrik turkey-latest.osm.pbf
IL_YOL = Path(os.environ.get("ER_IL_YOL", KOK / "veri" / "osm_il" / "yol"))          # il=<no>/ GeoParquet (osm_id, wkb), yalnız kutu seçimi için
from pilotlar import PILOT

DUGUM_ANAHTAR = ("kerb", "barrier", "crossing", "wheelchair", "highway", "tactile_paving", "crossing:markings", "traffic_signals:sound")
YOL_HARIC = {"construction", "proposed", "raceway", "services", "rest_area", "bus_guideway", "abandoned", "platform"}


def bekle_ram(gb=2.0):
    while psutil.virtual_memory().available / 1e9 < gb:
        print(f"boş RAM {psutil.virtual_memory().available / 1e9:.2f} GB < {gb}; bekleniyor", flush=True)
        time.sleep(60)


def yol_kimlikleri(il, kutu):
    t = pq.read_table(IL_YOL / f"il={il}", columns=["osm_id", "wkb"]).to_pydict()
    g = shapely.from_wkb([bytes.fromhex(w) if isinstance(w, str) else w for w in t["wkb"]])
    b = shapely.box(*kutu)
    ic = shapely.intersects(g, b)
    return {int(i) for i, k in zip(t["osm_id"], ic) if k and i > 0}


def main():
    secim = sys.argv[1:] or list(PILOT)
    bekle_ram(float(os.environ.get("ER_RAM_GB", 2.0)))
    hedef = {}
    for p in secim:
        hedef[p] = yol_kimlikleri(PILOT[p]["il"], PILOT[p]["kutu"])
        print(p, "aday yol", len(hedef[p]), flush=True)
    tum = set().union(*hedef.values())
    t0 = time.time()
    yollar = {}
    for w in osmium.FileProcessor(str(PBF), osmium.osm.WAY).with_filter(osmium.filter.IdFilter(tum)):
        tg = dict(w.tags)
        if tg.get("highway") is None or tg["highway"] in YOL_HARIC or tg.get("area") == "yes":
            continue
        yollar[w.id] = {"t": tg, "n": [r.ref for r in w.nodes]}
    print("yollar okundu", len(yollar), f"{time.time() - t0:.0f} sn", flush=True)
    gerek = {r for y in yollar.values() for r in y["n"]}
    dugum = {}
    for n in osmium.FileProcessor(str(PBF), osmium.osm.NODE).with_filter(osmium.filter.IdFilter(gerek)):
        tg = {k: v for k, v in n.tags if k in DUGUM_ANAHTAR or k.startswith("kerb")}
        dugum[n.id] = [round(n.location.lon, 7), round(n.location.lat, 7), tg] if tg else [round(n.location.lon, 7), round(n.location.lat, 7)]
    print("düğümler okundu", len(dugum), f"{time.time() - t0:.0f} sn", flush=True)
    (KOK / "veri").mkdir(exist_ok=True)
    for p in secim:
        yy = {i: yollar[i] for i in hedef[p] if i in yollar}
        dd = {r: dugum[r] for y in yy.values() for r in y["n"] if r in dugum}
        (KOK / "veri" / f"osm_{p}.json").write_text(json.dumps({"pilot": p, "kaynak": f"Geofabrik turkey-latest.osm.pbf ({time.strftime('%Y-%m-%d', time.localtime(PBF.stat().st_mtime))})",
                                                             "yol": yy, "dugum": dd}, ensure_ascii=False), encoding="utf-8")
        print(p, "yol", len(yy), "düğüm", len(dd), flush=True)


if __name__ == "__main__":
    main()
