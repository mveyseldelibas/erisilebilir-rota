"""Sokak fotoğrafı denetimi: sonuc/saha_ornek.json'daki her nokta için en uygun Mapillary görüntüsünü bulup küçük resmini indirir.

Seçim: noktaya en çok 25 m; düz (panorama olmayan) görüntü, rota noktalarında bakış yönü yolun doğrultusuna yakın, yeni tarihli olan önce.
Mapillary görüntüleri CC BY-SA 4.0; burada yalnız denetim için kullanılır, yeniden yayımlanmaz (yalnız sayılar ve görüntü kimlikleri yazılır).
Erişim anahtarı ER_MAPILLARY klasöründeki mapillary.py istemcisiyle okunur; hiçbir dosyaya yazılmaz.
Kullanım: python saha_foto.py [girdi.json] [çıktı.json]   -> veri/saha_foto/<id>.jpg, sonuc/saha_foto.json
"""
import json, math, os, sys, time
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
# mapillary.py istemcisinin klasörü (env_oku, Istemci, kucuk_resim); depoya dahil değil.
sys.path.insert(0, os.environ["ER_MAPILLARY"])
import mapillary as M  # noqa: E402

M.env_oku()
ist = M.Istemci(KOK / "veri" / "mapillary_onbellek")
OUT = KOK / "veri" / "saha_foto"
OUT.mkdir(parents=True, exist_ok=True)
GIRDI = sys.argv[1] if len(sys.argv) > 1 else "saha_ornek.json"
CIKTI = sys.argv[2] if len(sys.argv) > 2 else "saha_foto.json"
noktalar = json.loads((KOK / "sonuc" / GIRDI).read_text(encoding="utf-8"))
YARI = 0.00028


def mesafe(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110574)


son = []
for p in noktalar:
    x, y = p["ll"]
    try:
        j = ist.get("images", bbox=f"{x - YARI},{y - YARI},{x + YARI},{y + YARI}", fields="id,geometry,captured_at,compass_angle,is_pano", limit=200)
    except M.MapillaryHatasi as h:
        print(p["id"], "HATA", h, flush=True); son.append({**p, "foto": None, "neden": "api hatası"}); continue
    aday = []
    for g in j.get("data", []):
        d = mesafe(g["geometry"]["coordinates"], p["ll"])
        if d > 25: continue
        yil = time.gmtime(g["captured_at"] / 1000).tm_year
        puan = d + (40 if g.get("is_pano") else 0) + max(0, 2021 - yil) * 4
        if p["tur"] == "rota" and g.get("compass_angle") is not None:
            fark = abs((g["compass_angle"] - p["yon"] + 90) % 180 - 90)     # yolun iki yönü de olur
            puan += fark / 3
        aday.append((puan, d, yil, g))
    if not aday:
        print(p["id"], "fotoğraf yok", flush=True); son.append({**p, "foto": None, "neden": "25 m içinde görüntü yok"}); continue
    aday.sort(key=lambda z: z[0])
    _, d, yil, g = aday[0]
    hedef = OUT / f"{p['id']}.jpg"
    try:
        ist.kucuk_resim(g["id"], hedef, genislik=1024)
    except M.MapillaryHatasi as h:
        print(p["id"], "indirme HATA", h, flush=True); son.append({**p, "foto": None, "neden": "indirme hatası"}); continue
    son.append({**p, "foto": {"goruntu_id": g["id"], "yil": yil, "mesafe_m": round(d, 1), "panorama": bool(g.get("is_pano")),
                              "aday_sayisi": len(aday), "dosya": hedef.name}})
    print(p["id"], g["id"], yil, f"{d:.0f} m", "pano" if g.get("is_pano") else "", flush=True)
(KOK / "sonuc" / CIKTI).write_text(json.dumps(son, ensure_ascii=False, indent=1), encoding="utf-8")
print("fotoğraflı", sum(1 for s in son if s["foto"]), "/", len(son), "| indirilen", round(sum(f.stat().st_size for f in OUT.glob("*.jpg")) / 1e6, 1), "MB")
