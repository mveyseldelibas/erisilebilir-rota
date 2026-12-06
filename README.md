# Erişilebilir Rota

Kime göre yürüme rotası: tekerlekli sandalye, yaşlı ya da yavaş yürüyen biri, bebek arabası. Rota merdivenden kaçınır,
eğimi açık bir yükseklik modelinden, kaldırım ve zemin bilgisini OpenStreetMap'ten alır. Kaldırım verisi olmayan yerleri
gizlemez; haritada ve rota üzerinde **kesikli çizgiyle "veri yok"** diye gösterir.

Şimdilik iki pilot bölge var: **İstanbul Beyoğlu–Karaköy** (merdivenli, yokuşlu, OSM'de görece iyi işlenmiş) ve
**Adapazarı merkez** (düz, ama kaldırım verisi neredeyse hiç yok). İkisi bilerek seçildi: biri rotanın işe yaradığı,
öbürü verinin yetmediği yeri gösteriyor.

- Harita: https://huggingface.co/spaces/mvdelibas/erisilebilir-rota
- Kod: https://github.com/mveyseldelibas/erisilebilir-rota

![Erişilebilir Rota](medya/erisilebilir-rota.gif)

## Ne yapar

1. Haritaya iki nokta koyarsınız (ya da örnek rotalardan birini seçersiniz).
2. Seçtiğiniz profile göre rota çizilir; karşılaştırma için standart (en kısa) rota gri kesikli görünür.
3. Panelde mesafe, tahmini süre, merdiven sayısı, en dik kesim, %8'den dik kesimlerin uzunluğu, Arnavut kaldırımı gibi
   pürüzlü zemin ve **rotanın ne kadarında kaldırım verisi olmadığı** yazar. Yükselti profili de çizilir.
4. "Kaldırım bilgisi" katmanı bölgedeki her yolu renklendirir: yaya yolu, kaldırım var, kaldırım yok, veri yok, merdiven.
   "Eğim" katmanı uydu modelinden tahmin edilen eğimi gösterir. Bir yola tıklayınca OSM etiketleri ve eğim kaynağı görünür.

Sayfa tamamen statiktir; rota tarayıcıda hesaplanır (Dijkstra, `web/rota.js`). Sunucu, hesap ya da konum izni gerekmez.

## Profiller

Her profil yol uzunluğunu çarpanlarla "algılanan mesafeye" çevirir. Çarpanlar sezgiseldir, bir kullanıcı çalışmasıyla ayarlanmadı.

| | Tekerlekli sandalye | Yaşlı / yavaş yürüyen | Bebek arabası |
|---|---|---|---|
| Merdiven (`highway=steps`) | kapalı; yalnız `ramp:wheelchair=yes` ise geçer | ×8 (tırabzanlıysa ×5) + 60 m | ×25 + 200 m (rampalıysa ×1,5) |
| Eğim (30 m pencerede) | %5–8 ×2,5 · %8–12 ×8 · >%12 ×20 | %6–10 ×1,8 · >%10 ×3,5 | %6–10 ×1,6 · >%10 ×3 |
| Zemin (`surface`, `smoothness`) | pürüzlü ×2,5 · toprak ×4 | pürüzlü ×1,4 · toprak ×2 | pürüzlü ×2,2 · toprak ×3 |
| Kaldırım yok (etiketli), ana cadde | ×4 | ×3 | ×3,5 |
| Kaldırım bilgisi yok | ×1,1 | ×1,05 | ×1,1 |
| Yüksek bordür (`kerb=raised`) | +150 m | +30 m | +80 m |
| Turnike, kollu kapı vb. | kapalı | — | kapalı |
| Yürüme hızı (süre için) | 0,9 m/sn | 0,8 m/sn | 1,0 m/sn |

Her profilde otoyol, metrobüs/otobüs yolu, `foot=no` ya da `access=private` yollar ve kaldırımı etiketlenmemiş 150 m'den uzun araç tünelleri kapalıdır.
"Kaldırım bilgisi yok" için ceza bilerek küçük tutuldu: bilinmeyen bir kaldırımı yok saymak rotayı gereksiz yere uzatıyordu
(ilk sürümde ana caddelerde ×2 idi; Adapazarı'nda rotalar ortanca %2 uzuyor ve çoğu ara sokağa kaçıyordu).

## Veri ne durumda: sayılar

OSM: Geofabrik `turkey-latest.osm.pbf`, 9 Kasım 2026. Uzunluklar pilot kutusu ve 150 m çevresindeki ağ için.

| | Adapazarı merkez | Beyoğlu–Karaköy |
|---|--:|--:|
| Kutu | 30.370–30.430 D, 40.752–40.796 K | 28.962–29.000 D, 41.022–41.046 K |
| Araç yolu | 653 km | 181 km |
| **Kaldırım var/yok bilgisi olan araç yolu** (`sidewalk*`) | **%0** | **%25,6** |
| aynısı, ana caddelerde (primary/secondary/trunk) | %0 | %50,4 |
| Ayrı çizilmiş kaldırım (`footway=sidewalk`) | 1,3 km | 9,3 km |
| Yaya geçidi (çizgi) | 258 | 194 |
| Merdiven | 1 parça, 4 m | 338 parça, 7,3 km |
| Tekerlekli rampalı merdiven | 0 | 4 |
| Zemin bilgisi olan yürüme yolu | %4,2 | %57,3 |
| Bordür (kaldırım taşı) etiketi: alçak / yüksek | 16 / 8 | 27 / 4 |
| OSM'de sayısal eğim (`incline`) olan yol | 0 | 89 |

Adapazarı'nın bu kutusunda tek bir araç yolunda bile kaldırım etiketi yok. Yani oradaki rota yalnız yol ağına ve eğime bakarak seçiliyor;
kaldırımın varlığı, genişliği, rampası hakkında hiçbir şey bilmiyor. Sayfa bunu rota üzerinde kesikli çizgiyle gösteriyor.

## Rota ölçümü

Her bölgede kuş uçuşu 400–1500 m arası 600 rastgele (tohumlu) başlangıç–varış çifti; sayfanın kullandığı aynı kod (`kod/olc.js`).

| | Adapazarı | Beyoğlu–Karaköy |
|---|--:|--:|
| Standart (en kısa) rotada merdiven olan çift | %0,5 | **%54,7** |
| Standart rotada %8'den dik kesim olan çift (tahmin) | %4,9 | %95,9 |
| Rota uzunluğunun ortalama ne kadarında kaldırım verisi yok, standart | %92,3 | %44,2 |
| aynısı, tekerlekli sandalye rotası | %85,3 | %36,3 |
| Rotanın tamamında kaldırım bilgisi olan çift (tekerlekli) | %0 | %1,0 |

**Merdivenden kaçınmanın bedeli (Beyoğlu–Karaköy, standart rotası merdivenli çiftler):**

| Profil | Ek mesafe, ortanca | Ek mesafe, 90. yüzdelik | Merdivensiz rota bulunan | Rota uzunluğu, ortanca oran |
|---|--:|--:|--:|--:|
| Tekerlekli sandalye | **+583 m** | +1.420 m | %100 (bulunan çiftlerde) | ×1,35 |
| Bebek arabası | +142 m | +433 m | %82,9 | ×1,07 |
| Yaşlı / yavaş yürüyen | +147 m | +444 m | %71,4 | ×1,08 |

- Beyoğlu'nda standart rotası bulunan çiftlerin **%10,7'sinde tekerlekli sandalye için merdivensiz bir yol yok** (ağda). Bunun bir kısmı gerçek,
  bir kısmı OSM'de eksik rampa, asansör ya da bağlantıdan kaynaklanıyor olabilir; ayırt edemiyoruz.
- Tekerlekli sandalye rotaları bile Beyoğlu'nda çiftlerin %93,7'sinde %8'den dik bir kesim içeriyor (rota uzunluğunun ortalama %15,5'i).
  Bölge bir yamaç; ama eğim tahmini de yukarı yönlü hatalı olabilir (aşağıda).
- Adapazarı'nda profiller arasında neredeyse fark yok (ortanca uzama %0, tekerlekli rotaların %67'si standartla aynı): düz bir şehirde
  rotayı değiştirecek bilgi kaldırım ve zemin verisi olurdu, o da yok.

## Eğim nereden geliyor, ne kadar güvenilir

Eğim **Copernicus GLO-30**'dan (30 m, açık lisans) hesaplanıyor. GLO-30 bir yüzey modelidir: bina ve ağaç tepelerini de içerir,
düşey çözünürlüğü 1 m'dir. Bina tepelerini atmak için 5×5 piksel (≈150 m) gri açma ve hafif yumuşatma uygulanıyor; eğim kenar
boyunca 30 m pencerede en dik değer olarak alınıyor. OSM'de sayısal `incline` varsa o kullanılıyor (rotaların %1'inden azında).

| Sınama | Sonuç |
|---|---|
| Düz Adapazarı'nda %5'ten dik görünen yol payı: ham model | %39,9 |
| aynısı: yumuşatılmış | %6,6 |
| aynısı: **açma + yumuşatma (kullanılan)** | **%4,4** (gerçekte ~%0 olmalı; kalan kısım gürültü) |
| Beyoğlu'nda merdivenlerin ortanca eğimi / araç yollarınınki | %10,4 / %5,9 (merdivenler daha dik görünüyor, beklenen yönde) |
| Beyoğlu'nda OSM'de sayısal eğimi olan 89 yol ile karşılaştırma | ortalama mutlak fark 3,4 puan; sıra uyumu zayıf (Spearman 0,33). Bu yolların çoğu OSM'de %0; model onlara ortanca %1,5 veriyor |

Okuma: model yokuşla düzlüğü ayırt ediyor ama tek bir sokağın eğimini puanı puanına vermiyor. 30 m'den kısa bir rampa ya da tek bir
basamak modelde görünmez. Daha iyi bir yer modeli (açık lidar ya da belediye DTM'si) çıkarsa eğim oradan alınmalı.

## Sınırlar

- **Saha doğrulaması yok.** Rotalar bir kişiyle, sandalyeyle ya da arabayla yürünmedi.
- Kaldırım genişliği, park etmiş araç, kaldırımdaki direk ve ağaç, rampaların ve asansörlerin çalışıp çalışmadığı bilinmiyor.
- "Veri yok" çizgileri, kaldırımın olmadığı anlamına gelmez; yalnız OSM'de yazmadığı anlamına gelir.
- Yaya geçitlerinde bordürün alçak olup olmadığı çoğu yerde bilinmiyor (iki bölgede toplam 55 etiket).
- Toplu taşıma, füniküler, asansör ve rampa bağlantıları rotaya katılmadı.
- Profil çarpanları sezgisel; engelli bireylerle ya da derneklerle birlikte ayarlanmadı. Geri bildirim bu yüzden önemli.

## Klasörler ve yeniden üretme

- `kod/osm_cek.py`: PBF'ten pilot yollarının bütün etiketleri ve köşe düğümleri (bordür, engel, geçit). Yol kimlikleri il yol dosyalarından kutuya göre seçilir.
- `kod/ag_kur.py`: yaya ağı, kenar başına kaldırım durumu, zemin, merdiven, bordür ve DEM eğimi → `web/veri/<bölge>.json`, `sonuc/kapsam_<bölge>.json`.
- `kod/olc.js`: rota ölçümü → `sonuc/olcum.json` (`node kod/olc.js 600`).
- `kod/cek.py`: başsız Chrome ile ekran görüntüsü ve tanıtım kareleri.
- `web/`: statik sayfa (MapLibre GL, OpenFreeMap altlığı). `python -m http.server -d web` ile açılır.

Girdi yolları ortam değişkenleriyle verilir: `ER_PBF` (Geofabrik `turkey-latest.osm.pbf`), `ER_IL_YOL` (il başına yol GeoParquet'i; yalnız kutudaki yol kimliklerini seçmek için), `ER_ZEMIN` (il başına `yukseklik.tif`, Copernicus GLO-30). Varsayılanlar `veri/` altında.

Yeni bir bölge eklemek için `kod/pilotlar.py`'ye kutu yazıp `osm_cek.py`, `ag_kur.py` ve `olc.js`'yi sırayla çalıştırmak yeterli.

## Kaynaklar ve lisans

Yollar ve erişilebilirlik etiketleri © [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright), ODbL 1.0 (`web/veri/` dosyaları da ODbL).
Yükselti: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS
by the European Union and ESA; all rights reserved. Altlık harita: [OpenFreeMap](https://openfreemap.org) (OpenMapTiles, OSM). Kod MIT lisanslı.

---

## English

**Erişilebilir Rota** ("accessible route") is a small static web map that finds walking routes for a specific person: a wheelchair user,
an older or slow walker, or someone pushing a stroller. It avoids `highway=steps`, takes slope from an open elevation model (Copernicus GLO-30)
and reads sidewalk, surface, kerb and incline tags from OpenStreetMap. Where OSM has no sidewalk information, the map and the route
say so with a dashed line instead of pretending the street is fine.

Two pilot areas: **Beyoğlu–Karaköy in Istanbul** (hilly, full of stairways, relatively well mapped) and **central Adapazarı** (flat, and
almost no sidewalk data). Routing runs in the browser (Dijkstra over a compact edge list); there is no server.

**What the data looks like.** Share of road length with any `sidewalk*` tag: **0% in Adapazarı, 25.6% in Beyoğlu** (50.4% on primary/secondary roads).
Surface is known for 4.2% vs 57.3% of walkable length. Beyoğlu has 338 mapped stairway segments (7.3 km); only 4 carry `ramp:wheelchair=yes`.

**What routing shows** (600 random origin–destination pairs per area, 400–1500 m apart, same code as the page):
- In Beyoğlu, 54.7% of shortest walking routes include stairs. Avoiding them costs a wheelchair route a median of **+583 m** (90th percentile +1.4 km);
  for 10.7% of pairs there is no step-free path in the network at all (real, or missing ramps/lifts in OSM — we can't tell which).
- In Adapazarı the profiles barely change the route (median detour 0%), because the only thing that could change it, sidewalk and surface data, is missing.
  On average 85–92% of a route there runs along roads with unknown sidewalks.

**How good is the slope?** GLO-30 is a surface model (it includes rooftops) with 1 m vertical resolution. A grey opening (≈150 m) plus light smoothing
cuts the share of flat Adapazarı streets that look steeper than 5% from 39.9% (raw) to 4.4%. On 89 Beyoğlu ways with a numeric `incline` tag
the mean absolute difference is 3.4 percentage points and the rank agreement is weak (Spearman 0.33). It separates hills from flat ground; it does
not give you the exact grade of one street, and it can't see a single kerb or a 10 m ramp.

**Limits.** Not validated on the ground. Sidewalk width, parked cars, obstacles and whether lifts or ramps work are unknown. "No data" does not mean
"no sidewalk". Profile weights are heuristics, not tuned with disabled users; feedback is welcome.

Data © OpenStreetMap contributors (ODbL 1.0); elevation: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018,
provided under COPERNICUS by the European Union and ESA. Basemap: OpenFreeMap. Code: MIT.
