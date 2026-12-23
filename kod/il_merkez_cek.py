"""81 il merkezinin konumu: OSM il sınırı ilişkilerindeki (admin_level=4, ISO3166-2 TR-xx) admin_centre düğümü.

Kaynak: Geofabrik turkey-latest.osm.pbf (© OpenStreetMap katkıcıları, ODbL 1.0). Hafif: yalnız ilişki ve 81 düğüm okunur.
Kullanım: python il_merkez_cek.py   -> kod/il_merkezleri.json  {"01": {"ad": "Adana", "lon": .., "lat": ..}, ...}
"""
import json, os
from pathlib import Path

import osmium

KOK = Path(__file__).resolve().parents[1]
PBF = Path(os.environ.get("ER_PBF", KOK / "veri" / "turkey-latest.osm.pbf"))

ilce = {}
for r in osmium.FileProcessor(str(PBF), osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter("ISO3166-2")):
    t = dict(r.tags)
    if t.get("admin_level") == "4" and t.get("ISO3166-2", "").startswith("TR-"):
        for m in r.members:
            if m.role == "admin_centre" and m.type == "n":
                ilce[m.ref] = t["ISO3166-2"][3:]
son = {}
for n in osmium.FileProcessor(str(PBF), osmium.osm.NODE).with_filter(osmium.filter.IdFilter(set(ilce))):
    son[ilce[n.id]] = {"ad": n.tags.get("name"), "lon": round(n.location.lon, 5), "lat": round(n.location.lat, 5)}
son = dict(sorted(son.items()))
(KOK / "kod" / "il_merkezleri.json").write_text(json.dumps(son, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(son), "il merkezi")
