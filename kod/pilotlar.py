"""Pilot bölgeler (lon0, lat0, lon1, lat1)."""
PILOT = {
    "adapazari": {"ad": "Adapazarı merkez (Sakarya)", "il": "54", "kutu": (30.370, 40.752, 30.430, 40.796),
                  "merkez": (30.402, 40.778), "zoom": 14.2},
    "beyoglu": {"ad": "Beyoğlu–Karaköy (İstanbul)", "il": "34", "kutu": (28.962, 41.022, 29.000, 41.046),
                "merkez": (28.981, 41.032), "zoom": 15.0},
    "kadikoy": {"ad": "Kadıköy–Moda (İstanbul)", "il": "34", "kutu": (29.015, 40.978, 29.045, 41.000),
                "merkez": (29.028, 40.989), "zoom": 14.8},
    "kizilay": {"ad": "Kızılay–Ulus (Ankara)", "il": "06", "kutu": (32.840, 39.905, 32.875, 39.945),
                "merkez": (32.856, 39.925), "zoom": 14.3},
    "konak": {"ad": "Konak–Alsancak (İzmir)", "il": "35", "kutu": (27.120, 38.410, 27.150, 38.445),
              "merkez": (27.135, 38.427), "zoom": 14.3},
}

# İl merkezleri (22.12): OSM admin_centre düğümü çevresinde ~4,2 × 4,2 km kutu. kod/il_merkezleri.json (il_merkez_cek.py).
# Elle seçilmiş büyük pilotların zaten kapsadığı il merkezleri (Ankara, İzmir, Sakarya) atlanır; İstanbul'un merkezi Fatih'tir.
import json as _json, unicodedata as _ud
from pathlib import Path as _P

_YARI = (0.025, 0.019)        # boylam, enlem yarı genişlik (derece)
_ATLA = {"06", "35", "54"}
_OZEL = {"34": ("fatih", "Fatih–Sultanahmet (İstanbul)")}


def _kisa(s):
    s = s.replace("ı", "i").replace("İ", "i").replace("â", "a").replace("Â", "a")
    return "".join(c for c in _ud.normalize("NFD", s.lower()) if c.isascii() and c.isalpha())


_IL = _json.loads((_P(__file__).with_name("il_merkezleri.json")).read_text(encoding="utf-8"))
ELLE = list(PILOT)
for _k, _v in _IL.items():
    if _k in _ATLA:
        continue
    _id, _ad = _OZEL.get(_k, (_kisa(_v["ad"]), f"{_v['ad']} merkez"))
    _x, _y = _v["lon"], _v["lat"]
    PILOT[_id] = {"ad": _ad, "il": _k, "il_ad": _v["ad"], "kutu": (round(_x - _YARI[0], 4), round(_y - _YARI[1], 4), round(_x + _YARI[0], 4), round(_y + _YARI[1], 4)),
                  "merkez": (_x, _y), "zoom": 14.6}
