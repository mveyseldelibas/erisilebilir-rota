# Erişilebilir Rota

Kime göre yürüme rotası: tekerlekli sandalye, yaşlı ya da yavaş yürüyen biri, bebek arabası. Rota merdivenden kaçınır,
eğimi açık bir yükseklik modelinden, kaldırım ve zemin bilgisini OpenStreetMap'ten alır. Kaldırım verisi olmayan yerleri
gizlemez; haritada ve rota üzerinde **kesikli çizgiyle "veri yok"** diye gösterir.

Beş pilot bölge var: **İstanbul Beyoğlu–Karaköy** ve **Kadıköy–Moda**, **Ankara Kızılay–Ulus**, **İzmir Konak–Alsancak** ve
**Adapazarı merkez**. Hem yokuşlu, merdivenli yerler hem düz yerler var; OSM'de kaldırım bilgisinin iyi işlendiği yerler de neredeyse hiç
olmadığı yerler de var. Rotanın işe yaradığı yeri de, verinin yetmediği yeri de göstermek için böyle seçildi.

- Harita: https://huggingface.co/spaces/mvdelibas/erisilebilir-rota
- Kod: https://github.com/mveyseldelibas/erisilebilir-rota

![Erişilebilir Rota](medya/erisilebilir-rota.gif)

## Ne yapar

1. **Nereden:** adres yazarsınız (sokak, cadde, cami, okul, eczane, durak, semt; OSM'de varsa kapı numarası), **📍 Konumum** ile
   bulunduğunuz yeri kullanırsınız ya da haritaya tıklarsınız. **Nereye:** aynı şekilde yazarsınız ya da 🗺️ ile haritadan seçersiniz.
   İşaretler sürüklenebilir. Her bölgede 6–7 hazır örnek rota da var.
2. Seçtiğiniz profile göre rota çizilir; karşılaştırma için standart (en kısa) rota gri kesikli görünür.
3. **Yokuşta seçenekler.** Profil rotası dik kesimi cezalandırır ama yasaklamaz. Rotada tekerlekli için %12'den, yaşlı ve bebek arabası
   için %15'ten dik bir kesim varsa sayfa daha düz yolları da arar ve yan yana gösterir: **en kısa**, **dengeli** (en çok %40 uzun),
   **en düz** (iki nokta arasında kaçınılamayan en dik eğimi en aza indiren yol). Kısa yol bu sınırı aşıyorsa sınırın altında kalan
   yol (en çok 3,5 kat uzunsa) kendiliğinden seçilir ve nedeni yazılır; öbürleri açık mor çizgiyle haritada kalır. En düz yolda bile
   dik bir kesim varsa bu açıkça söylenir.
4. Panelde mesafe, tahmini süre, merdiven sayısı, en dik kesim, %8'den dik kesimlerin uzunluğu, başlangıç–varış yükseklik farkı,
   pürüzlü zemin ve **rotanın ne kadarında kaldırım verisi olmadığı** yazar. Yükselti profili de çizilir.
5. Nokta, seçilen profille ulaşılabilen en yakın yola bağlanır. Noktanın hemen yanındaki yol yalnız merdivenle ya da turnikeyle
   ulaşılan bir yerse bu yazılır ve aradaki kısım noktalı çizgiyle gösterilir.
6. "Kaldırım bilgisi" katmanı bölgedeki her yolu renklendirir: yaya yolu, kaldırım var, kaldırım yok, veri yok, merdiven.
   "Eğim" katmanı uydu modelinden tahmin edilen eğimi gösterir. Bir yola tıklayınca OSM etiketleri ve eğim kaynağı görünür.

Sayfa tamamen statiktir; rota tarayıcıda hesaplanır (Dijkstra, `web/rota.js`). **Adres araması da tarayıcıda**, bölge dosyasındaki
dizinde yapılır (`web/veri/<bölge>_ara.json`); yazdığınız adres ve konumunuz hiçbir sunucuya gitmez. Konum yalnız 📍'ye basınca,
tarayıcının izniyle alınır. Konumunuz bu beş bölgenin dışındaysa sayfa bunu ve en yakın bölgeyi söyler.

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

OSM: Geofabrik `turkey-latest.osm.pbf`, 9 Kasım 2026. Uzunluklar pilot kutusu ve 150 m çevresindeki ağ için. Kutular `kod/pilotlar.py`'de.

| | Beyoğlu–Karaköy | Kadıköy–Moda | Kızılay–Ulus | Konak–Alsancak | Adapazarı merkez |
|---|--:|--:|--:|--:|--:|
| Araç yolu | 181 km | 118 km | 280 km | 160 km | 653 km |
| **Kaldırım var/yok bilgisi olan araç yolu** (`sidewalk*`) | **%25,6** | **%19,9** | **%13,6** | **%3,4** | **%0** |
| aynısı, ana caddelerde (primary/secondary/trunk) | %50,4 | %36,8 | %10,5 | %2,4 | %0 |
| Ayrı çizilmiş kaldırım (`footway=sidewalk`) | 9,3 km | 28,3 km | 7,0 km | 32,7 km | 1,3 km |
| Yaya geçidi (çizgi) | 194 | 228 | 214 | 330 | 258 |
| Merdiven (parça, uzunluk) | 338, 7,3 km | 106, 1,6 km | 259, 4,6 km | 155, 3,0 km | 1, 4 m |
| Tekerlekli rampalı merdiven | 4 | 1 | 0 | 0 | 0 |
| Zemin bilgisi olan yürüme yolu | %57,3 | %50,9 | %47,3 | %34,4 | %4,2 |
| Bordür (kaldırım taşı) etiketi: alçak / yüksek | 27 / 4 | 4 / 4 | 12 / 0 | 28 / 0 | 16 / 8 |
| OSM'de sayısal eğim (`incline`) olan yol | 89 | 23 | 8 | 0 | 0 |
| Arama dizini (sokak, yer, yapı, adres) | 4.870 | 3.750 | 2.534 | 2.536 | 2.964 |

Adapazarı'nın bu kutusunda tek bir araç yolunda bile kaldırım etiketi yok; Konak–Alsancak'ta da %3,4. Oralarda rota çoğunlukla yalnız yol
ağına ve eğime bakarak seçiliyor. Sayfa bunu rota üzerinde kesikli çizgiyle gösteriyor. Konak–Alsancak'ta ayrı çizilmiş kaldırım çok
(32,7 km), yani kaldırım bilgisi bir kısmı için araç yoluna değil ayrı çizgiye yazılmış; sayfa ayrı çizilmiş kaldırımı yaya yolu sayıyor.

## Rota ölçümü

Her bölgede kuş uçuşu 400–1500 m arası 600 rastgele (tohumlu) başlangıç–varış çifti; sayfanın kullandığı aynı kod (`kod/olc.js`).
Çiftler yaya ağının ana parçasından seçilir (ağdan kopuk küçük yol parçaları dışarıda).

| | Beyoğlu–Karaköy | Kadıköy–Moda | Kızılay–Ulus | Konak–Alsancak | Adapazarı |
|---|--:|--:|--:|--:|--:|
| Standart (en kısa) rotada merdiven olan çift | **%53,7** | %36,5 | %44,5 | %30,3 | %0,7 |
| Standart rotada %8'den dik kesim olan çift (tahmin) | %97,2 | %80,7 | %68,7 | %58,5 | %3,0 |
| Tekerlekli rotada kaldırım verisi olmayan uzunluk payı, ortalama | %36,0 | %35,0 | %73,9 | %59,1 | %84,6 |
| Tekerlekli: merdivenden kaçınınca ek yol, ortanca / 90. yüzdelik | **+597 m** / +1.538 m | +314 m / +970 m | +526 m / +1.358 m | +583 m / +1.286 m | +11 m / +24 m |
| **Tekerlekli: standart rota var ama ağda merdivensiz yol yok** | **%9,2** | %4,7 | **%22,2** | %7,5 | %0 |
| Tekerlekli: rotada %12'den dik kesim var (tahmin) | %67,7 | %7,0 | %15,0 | %49,7 | %1,2 |
| … bunlarda %12'yi aşmayan bir yol var / uzama oranı, ortanca | %37,1 / ×1,64 | %47,5 / ×1,21 | %32,9 / ×1,60 | %2,9 / ×1,26 | %42,9 / ×1,53 |
| Yaşlı: rotada %15'ten dik kesim var (tahmin) | %77,0 | %11,2 | %12,7 | %48,0 | %1,5 |
| … bunlarda %15'i aşmayan bir yol var / uzama oranı, ortanca | %65,2 / ×1,23 | %88,1 / ×1,07 | %85,5 / ×1,07 | %29,2 / ×1,17 | %66,7 / ×1,13 |

- **Merdivensiz yol olmayan çiftler.** Kızılay–Ulus'ta oran %22,2. Bu çiftlerde neyin yolu kestiğine ayrıca bakıldı: 133 çiftin 84'ünde
  yalnız merdiven, 12'sinde yalnız turnike ya da kapı benzeri engel, 39'unda ikisi birden. Beyoğlu'nda 55 çiftin 34'ü, Konak'ta 45'in 29'u,
  Kadıköy'de 28'in 23'ü yalnız merdiven yüzünden. Kızılay'da yayaları alt geçide indiren kavşaklar var; OSM'de asansörü ya da rampası
  çizilmemiş bir alt geçit bu sonucu verir. Hangisinin gerçek, hangisinin eksik veri olduğunu ayırt edemiyoruz.
- **Yokuş.** Beyoğlu'nda tekerlekli rotaların üçte ikisinde %12'den dik bir kesim kalıyor; bunların ancak üçte birinde bu sınırı aşmayan
  bir yol var ve o yol ortanca 1,6 kat uzun. Konak–Alsancak'ta (Kadifekale yamacı) %12'yi aşmayan yol neredeyse hiç yok. Kadıköy'de ise
  dik kesim az ve daha düz yol çoğu zaman kısa bir dolambaçla bulunuyor. Bu sayılar uydu modelinin eğim tahminine dayanıyor (aşağıda).
- Bu ölçüm 8 Aralık'ta yeniden yapıldı. 4 Aralık'taki ilk ölçümde çiftler ağdan kopuk küçük parçalardan da seçiliyordu; Beyoğlu için
  "merdivensiz yol yok" oranı o yüzden %10,7, ek yol ortancası +583 m çıkmıştı.
- Adapazarı'nda profiller arasında neredeyse fark yok: düz bir şehirde rotayı değiştirecek bilgi kaldırım ve zemin verisi olurdu, o da yok.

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

Bilinen yerlerde yükseklik tutarlı: Karaköy rıhtımı 5 m, Galata Kulesi 48 m, Kabataş 3 m, Taksim Meydanı 78 m, Cihangir 82 m.
Yani iki nokta arasındaki toplam tırmanış güvenilir; tek tek kesimlerin eğimi gürültülü (Beyoğlu'nda en yüksek değer %38).

Okuma: model yokuşla düzlüğü ayırt ediyor ama tek bir sokağın eğimini puanı puanına vermiyor. 30 m'den kısa bir rampa ya da tek bir
basamak modelde görünmez. Daha iyi bir yer modeli (açık lidar ya da belediye DTM'si) çıkarsa eğim oradan alınmalı.

## Sınırlar

- **Saha doğrulaması yok.** Rotalar bir kişiyle, sandalyeyle ya da arabayla yürünmedi.
- Kaldırım genişliği, park etmiş araç, kaldırımdaki direk ve ağaç, rampaların ve asansörlerin çalışıp çalışmadığı bilinmiyor.
- "Veri yok" çizgileri, kaldırımın olmadığı anlamına gelmez; yalnız OSM'de yazmadığı anlamına gelir.
- Yaya geçitlerinde bordürün alçak olup olmadığı çoğu yerde bilinmiyor (beş bölgede toplam 103 etiket).
- Adres araması OSM'deki adlarla sınırlı. Kapı numarası çoğu sokakta yok; sokak seçilince sokağın ortası alınır. Bölge dışındaki bir adres bulunmaz.
- Toplu taşıma, füniküler, asansör ve rampa bağlantıları rotaya katılmadı.
- Profil çarpanları sezgisel; engelli bireylerle ya da derneklerle birlikte ayarlanmadı. Geri bildirim bu yüzden önemli.

## Klasörler ve yeniden üretme

- `kod/osm_cek.py`: PBF'ten pilot yollarının bütün etiketleri ve köşe düğümleri (bordür, engel, geçit). Yol kimlikleri il yol dosyalarından kutuya göre seçilir.
- `kod/ag_kur.py`: yaya ağı, kenar başına kaldırım durumu, zemin, merdiven, bordür ve DEM eğimi → `web/veri/<bölge>.json`, `sonuc/kapsam_<bölge>.json`.
- `kod/adres_cek.py`: çevrimdışı arama dizini → `web/veri/<bölge>_ara.json` (yol adları; il bina ve yer GeoParquet'inden ad ve adres; `--pbf` ile PBF'teki adlı ve adresli düğümler: eczane, durak, hastane…).
- `kod/olc.js`: rota ölçümü → `sonuc/olcum.json` (`node kod/olc.js 600`).
- `kod/cek.py`: başsız Chrome ile ekran görüntüsü ve tanıtım kareleri; `python kod/cek.py ara yerel medya/dene` arama, konum, haritadan seçme ve rota seçeneklerini dener (sayfayı kendi içinde 127.0.0.1'de sunar).
- `web/`: statik sayfa (MapLibre GL, OpenFreeMap altlığı). `python -m http.server -d web` ile açılır.

Girdi yolları ortam değişkenleriyle verilir: `ER_PBF` (Geofabrik `turkey-latest.osm.pbf`), `ER_IL_YOL` (il başına yol GeoParquet'i; yalnız kutudaki yol kimliklerini seçmek için), `ER_IL` (il başına `bina/` ve `dugum_ll/` GeoParquet'i, arama dizini için), `ER_ZEMIN` (il başına `yukseklik.tif`, Copernicus GLO-30). Varsayılanlar `veri/` altında.

Yeni bir bölge eklemek için `kod/pilotlar.py`'ye kutu yazıp `osm_cek.py`, `ag_kur.py`, `adres_cek.py --pbf` ve `olc.js`'yi sırayla çalıştırmak, sonra bölgeyi `web/index.html`'deki `PILOTLAR` listesine eklemek yeterli.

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

Five pilot areas: **Beyoğlu–Karaköy** and **Kadıköy–Moda** in Istanbul, **Kızılay–Ulus** in Ankara, **Konak–Alsancak** in Izmir and
**central Adapazarı**. You can type a start and destination (street, mosque, school, pharmacy, stop, neighbourhood; house numbers where OSM has them),
use your current location, or click the map. Search runs in the browser against a small per-area index, so neither the address nor the location
leaves the page. Routing also runs in the browser (Dijkstra over a compact edge list); there is no server.

**Hills.** The profile cost penalises steep segments but does not forbid them. If the route still has a segment steeper than 12% (wheelchair)
or 15% (older walker, stroller), the page also searches with steeper segments closed and shows the alternatives side by side: shortest,
balanced (at most 40% longer) and flattest (the path that minimises the steepest unavoidable grade). If the short route breaks the limit,
the flatter one is selected automatically (up to 3.5× the length) and the reason is stated; if even the flattest path has a steep segment, the page says so.

**What the data looks like.** Share of road length with any `sidewalk*` tag: 25.6% Beyoğlu, 19.9% Kadıköy, 13.6% Kızılay, 3.4% Konak,
**0% Adapazarı**. Beyoğlu has 338 mapped stairway segments (7.3 km); only 4 carry `ramp:wheelchair=yes`.

**What routing shows** (600 random origin–destination pairs per area, 400–1500 m apart, same code as the page, re-run on 8 December):
- Shortest walking routes include stairs in 53.7% of pairs in Beyoğlu, 44.5% in Kızılay, 36.5% in Kadıköy, 30.3% in Konak. Avoiding them costs
  a wheelchair route a median of +597 m in Beyoğlu (90th percentile +1.5 km).
- For 9.2% of pairs in Beyoğlu and 22.2% in Kızılay there is no step-free path in the network at all. In Kızılay 84 of those 133 pairs are blocked
  by stairs alone (pedestrian underpasses are a likely cause), 12 by barriers alone. Whether that is real or a missing lift or ramp in OSM, we can't tell.
- In Beyoğlu two thirds of wheelchair routes still contain a segment steeper than 12%; only a third of those have an alternative under 12%,
  at a median 1.6× the length. In Adapazarı the profiles barely change the route, because sidewalk and surface data are missing.

**How good is the slope?** GLO-30 is a surface model (it includes rooftops) with 1 m vertical resolution. A grey opening (≈150 m) plus light smoothing
cuts the share of flat Adapazarı streets that look steeper than 5% from 39.9% (raw) to 4.4%. On 89 Beyoğlu ways with a numeric `incline` tag
the mean absolute difference is 3.4 percentage points and the rank agreement is weak (Spearman 0.33). It separates hills from flat ground; it does
not give you the exact grade of one street, and it can't see a single kerb or a 10 m ramp.

**Limits.** Not validated on the ground. Sidewalk width, parked cars, obstacles and whether lifts or ramps work are unknown. "No data" does not mean
"no sidewalk". Address search only knows names that are in OSM; most streets have no house numbers. Profile weights are heuristics,
not tuned with disabled users; feedback is welcome.

Data © OpenStreetMap contributors (ODbL 1.0); elevation: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018,
provided under COPERNICUS by the European Union and ESA. Basemap: OpenFreeMap. Code: MIT.
