"""83 bölgenin özet tablosu: sonuc/bolgeler_ozet.csv ve .md (kapsam_<id>.json + olcum.json)."""
import csv, json, statistics as st, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kod"))
from pilotlar import PILOT, ELLE

O = json.loads((KOK / "sonuc" / "olcum.json").read_text(encoding="utf-8"))
rows = []
for p, v in PILOT.items():
    f = KOK / "sonuc" / f"kapsam_{p}.json"
    if not f.exists() or p not in O: continue
    k = json.loads(f.read_text(encoding="utf-8")); s, t = O[p]["profiller"]["standart"], O[p]["profiller"]["tekerlekli"]
    rows.append({"id": p, "bolge": v["ad"], "il": v["il"], "yurunur_km": k["yurunur_km"],
                 "kaldirim_bilgisi_pay": k["arac_yolu_kaldirim_bilgisi_var_pay"], "merdiven_kenar": k["merdiven_kenar"],
                 "egim8_ustu_pay": k["dem"]["egim_8_ustu_pay_suzulmus"],
                 "standart_merdivenli_pay": s["merdivenli_rota_pay"], "tekerlekli_yol_yok_pay": t["standart_var_bu_profilde_yok_pay"],
                 "tekerlekli_zor_asan_pay": t["rota_zor_esigi_asan_pay"], "tekerlekli_uzama_ortanca": t["uzama_oran_ortanca"]})
rows.sort(key=lambda r: (r["id"] not in ELLE, r["bolge"]))
with open(KOK / "sonuc" / "bolgeler_ozet.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
y = lambda x: "–" if x is None else f"%{100 * x:.1f}".replace(".", ",")
md = ["| Bölge | Kaldırım bilgisi (araç yolu) | Merdiven kesimi | %8+ eğimli yol | En kısa rotada merdiven | Tekerlekliye yol yok | Tekerlekli rotası %12'yi aşıyor |", "|---|---:|---:|---:|---:|---:|---:|"]
for r in rows:
    md.append(f"| {r['bolge']} | {y(r['kaldirim_bilgisi_pay'])} | {r['merdiven_kenar']} | {y(r['egim8_ustu_pay'])} | {y(r['standart_merdivenli_pay'])} | {y(r['tekerlekli_yol_yok_pay'])} | {y(r['tekerlekli_zor_asan_pay'])} |")
(KOK / "sonuc" / "bolgeler_ozet.md").write_text("\n".join(md) + "\n", encoding="utf-8")
il = [r for r in rows if r["id"] not in ELLE]
print("bölge", len(rows), "il merkezi", len(il))
print("kaldırım bilgisi sıfır:", sum(r["kaldirim_bilgisi_pay"] == 0 for r in il), "| %1 altı:", sum(r["kaldirim_bilgisi_pay"] < 0.01 for r in il), "| ortanca", st.median(r["kaldirim_bilgisi_pay"] for r in il))
print("en iyi kaldırım:", [(r["bolge"], r["kaldirim_bilgisi_pay"]) for r in sorted(rows, key=lambda r: -r["kaldirim_bilgisi_pay"])[:8]])
print("en dik:", [(r["bolge"], r["egim8_ustu_pay"], r["tekerlekli_zor_asan_pay"]) for r in sorted(il, key=lambda r: -r["egim8_ustu_pay"])[:8]])
print("en düz:", [(r["bolge"], r["egim8_ustu_pay"]) for r in sorted(il, key=lambda r: r["egim8_ustu_pay"])[:6]])
print("merdivenli rota en çok:", [(r["bolge"], r["standart_merdivenli_pay"], r["tekerlekli_yol_yok_pay"]) for r in sorted(rows, key=lambda r: -r["standart_merdivenli_pay"])[:8]])
print("zor aşan ortanca (il):", st.median(r["tekerlekli_zor_asan_pay"] for r in il), "| %25 üstü:", sum(r["tekerlekli_zor_asan_pay"] > 0.25 for r in il))
