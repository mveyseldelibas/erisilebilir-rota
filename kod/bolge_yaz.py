"""Sayfanın bölge listesi: web/veri/bolgeler.json (ağ dosyası hazır olan bölgeler). Örnekler ornek_uret.js ile eklenir."""
import json
from pathlib import Path

from pilotlar import PILOT, ELLE

KOK = Path(__file__).resolve().parents[1]
f = KOK / "web" / "veri" / "bolgeler.json"
eski = {b["id"]: b for b in json.loads(f.read_text(encoding="utf-8"))} if f.exists() else {}
son = []
for p, v in PILOT.items():
    if not (KOK / "web" / "veri" / f"{p}.json").exists():
        continue
    b = {"id": p, "ad": v["ad"], "il": v["il"], "grup": "buyuk" if p in ELLE or p == "fatih" else "il",
         "kutu": list(v["kutu"]), "merkez": list(v["merkez"]), "zoom": v["zoom"]}
    if p in eski and eski[p].get("ornek"):
        b["ornek"] = eski[p]["ornek"]
    son.append(b)
f.write_text(json.dumps(son, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(son), "bölge")
