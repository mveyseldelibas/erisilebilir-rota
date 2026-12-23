"""İl merkezlerini sırayla üretir: OSM yaya ağı (osm_cek) -> ağ + DEM eğimi (ag_kur). Yarıda kalırsa aynı komutla sürer.

Hafif adımlar: 6 il bir PBF geçişinde (~200 MB), sonra il il ağ kurma. Arama dizini ayrıca: python adres_cek.py --pbf <il...>
Kullanım: python hepsi.py [il_id ...]   (varsayılan: elle seçilmiş 5 pilot dışındaki hepsi)
Ortam:    ER_PBF, ER_IL_YOL, ER_ZEMIN, ER_RAM_GB (boş RAM eşiği, varsayılan 2)
"""
import os, subprocess, sys, time
from pathlib import Path

from pilotlar import PILOT, ELLE

KOD = Path(__file__).resolve().parent
KOK = KOD.parent
PARTI = 6


def calis(*arg):
    r = subprocess.run([sys.executable, *arg], cwd=KOD, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-3000:], flush=True)
    return r.returncode == 0


def main():
    secim = sys.argv[1:] or [p for p in PILOT if p not in ELLE]
    t0 = time.time()
    osm_eksik = [p for p in secim if not (KOK / "veri" / f"osm_{p}.json").exists()]
    for i in range(0, len(osm_eksik), PARTI):
        parca = osm_eksik[i:i + PARTI]
        ok = calis("osm_cek.py", *parca)
        print(f"osm {i + len(parca)}/{len(osm_eksik)} {'tamam' if ok else 'HATA'} {parca} {time.time() - t0:.0f} sn", flush=True)
    hata = []
    for j, p in enumerate(secim):
        if (KOK / "web" / "veri" / f"{p}.json").exists():
            continue
        if not (KOK / "veri" / f"osm_{p}.json").exists():
            hata.append(p); continue
        ok = calis("ag_kur.py", p)
        if not ok: hata.append(p)
        print(f"ag {j + 1}/{len(secim)} {p} {'tamam' if ok else 'HATA'} {time.time() - t0:.0f} sn", flush=True)
    print("BİTTİ", "hata:", hata, f"{time.time() - t0:.0f} sn", flush=True)


if __name__ == "__main__":
    main()
