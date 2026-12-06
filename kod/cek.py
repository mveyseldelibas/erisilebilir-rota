"""Başsız Chrome ile sayfa denemesi ve tanıtım kareleri (WebGL için GPU açık).
Kullanım:
  python cek.py dene  URL KLASOR      -> birkaç ekran görüntüsü + konsol hataları
  python cek.py video URL KLASOR      -> video kareleri (k0000.png ...), sonra ffmpeg ile birleştirilir
Uyarlandığı betik: Trafik Nabzı tanıtım kareleri (tn_kare2.py).
"""
import asyncio, base64, json, os, subprocess, sys
import aiohttp

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9352
KIP, URL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
W, H = (1280, 720) if KIP != "mobil" else (390, 800)
import psutil, time
while psutil.virtual_memory().available / 1e9 < float(os.environ.get("RAM_GB", "2")):
    print("boş RAM az, bekleniyor", flush=True); time.sleep(30)
ud = os.path.join(os.environ.get("TEMP", "."), "erisilebilir_rota_chrome2")
p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={ud}", f"--window-size={W},{H}",
                      "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--no-first-run", "about:blank"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

ORNEK_B = [[28.9757, 41.0222], [28.97413, 41.02565]]   # Karaköy -> Galata Kulesi
ORNEK_K = [[28.9925, 41.0335], [28.9858, 41.0369]]     # Kabataş -> Taksim


async def ana():
    async with aiohttp.ClientSession() as s:
        for _ in range(60):
            try:
                h = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
            except Exception:
                await asyncio.sleep(0.3)
        ws_url = [x for x in h if x["type"] == "page"][0]["webSocketDebuggerUrl"]
        async with s.ws_connect(ws_url, max_msg_size=0) as ws:
            n = [0]; konsol = []

            async def cmd(m, **pr):
                n[0] += 1; i = n[0]; await ws.send_str(json.dumps({"id": i, "method": m, "params": pr}))
                async for msg in ws:
                    d = json.loads(msg.data)
                    if d.get("method") == "Runtime.consoleAPICalled" and d["params"]["type"] in ("error", "warning"):
                        konsol.append(" ".join(str(a.get("value", a.get("description", ""))) for a in d["params"]["args"]))
                    if d.get("method") == "Runtime.exceptionThrown":
                        konsol.append("HATA " + json.dumps(d["params"]["exceptionDetails"])[:400])
                    if d.get("id") == i: return d

            async def ev(js):
                d = await cmd("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
                return d.get("result", {}).get("result", {}).get("value")
            k = [0]

            async def kare(bekle=0.5, tekrar=1, ad=None):
                await asyncio.sleep(bekle)
                await ev("new Promise(r=>{const f=()=>harita.loaded()&&!harita.isMoving()?r(1):setTimeout(f,100);f()})")
                d = await cmd("Page.captureScreenshot", format="png")
                if ad:
                    open(os.path.join(OUT, ad), "wb").write(base64.b64decode(d["result"]["data"])); return
                for _ in range(tekrar):
                    open(os.path.join(OUT, f"k{k[0]:04d}.png"), "wb").write(base64.b64decode(d["result"]["data"])); k[0] += 1

            await cmd("Page.enable"); await cmd("Runtime.enable")
            await cmd("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=KIP == "mobil")
            await cmd("Page.navigate", url=URL); await asyncio.sleep(3)
            await ev("new Promise(r=>{const f=()=>window.hazir?r(1):setTimeout(f,300);f()})"); await asyncio.sleep(3)
            if KIP in ("dene", "mobil"):
                await kare(1, ad="1_acilis.png")
                await ev(f"rotaKur({ORNEK_B[0]},{ORNEK_B[1]})"); await kare(1.5, ad="2_tekerlekli_karakoy.png")
                print("panel:", (await ev("document.getElementById('sonuc').innerText"))[:600])
                await ev("profilSec('yasli')"); await kare(1, ad="3_yasli.png")
                await ev(f"profilSec('tekerlekli');rotaKur({ORNEK_K[0]},{ORNEK_K[1]})"); await kare(1.5, ad="4_kabatas.png")
                print("panel:", (await ev("document.getElementById('sonuc').innerText"))[:600])
                await ev("document.getElementById('kEgim').click();document.getElementById('kKapsam').click()"); await kare(1, ad="5_egim.png")
                await ev("document.getElementById('kEgim').click();document.getElementById('kKapsam').click()")
                await ev("pilotYukle('adapazari').then(()=>rotaKur([30.40249,40.77481],[30.40111,40.76396]))"); await kare(2.5, ad="6_adapazari.png")
                print("panel:", (await ev("document.getElementById('sonuc').innerText"))[:600])
            else:
                await video(ev, kare)
            print("konsol:", konsol[:20])
            print("kare", k[0])


ALT_JS = """(t=>{let d=document.getElementById('altyazi');if(!d){d=document.createElement('div');d.id='altyazi';
d.style.cssText='position:fixed;right:16px;bottom:40px;max-width:560px;background:rgba(20,24,30,.86);color:#fff;font:600 19px/1.35 system-ui,Segoe UI,sans-serif;padding:10px 14px;border-radius:8px;z-index:9';
document.body.appendChild(d)}d.innerHTML=t;d.style.display=t?'block':'none'})"""


async def video(ev, kare):
    # ~26 sn, 10 kare/sn; harita üstünde kısa alt yazılar (sessiz oynatma için)
    alt = lambda t: ev(f"{ALT_JS}({json.dumps(t)})")
    await alt("Erişilebilir Rota: kime göre yürüme rotası<br><span style='font-weight:400;font-size:16px'>Beyoğlu–Karaköy · OSM kaldırım bilgisi: yeşil var, kesikli veri yok, kırmızı merdiven</span>")
    await kare(0.6, 34)
    await ev("profilSec('tekerlekli');document.getElementById('kStandart').checked=true")
    await alt("Karaköy → Galata Kulesi")
    await ev(f"noktaKoy('A',{ORNEK_B[0]})"); await kare(0.3, 8)
    await ev(f"noktaKoy('B',{ORNEK_B[1]});hesapla(true)")
    await alt("En kısa yol (gri kesikli) merdivenden geçiyor.<br>Tekerlekli sandalye rotası merdivensiz, ~1 km daha uzun.")
    await kare(1.2, 42)
    await ev("profilSec('yasli')"); await alt("Yaşlı / yavaş yürüyen: merdivenden kaçınır, gerekirse tırabzanlıyı seçer")
    await kare(0.6, 24)
    await ev("profilSec('bebek')"); await alt("Bebek arabası: merdiven, Arnavut kaldırımı ve dik yokuş pahalı")
    await kare(0.6, 24)
    await ev(f"profilSec('tekerlekli');rotaKur({ORNEK_K[0]},{ORNEK_K[1]})")
    await alt("Kabataş → Taksim: yokuş<br><span style='font-weight:400;font-size:16px'>Eğim açık uydu yükseklik modelinden (Copernicus GLO-30), tahmin</span>")
    await kare(1.4, 32)
    await ev("document.getElementById('kKapsam').click();document.getElementById('kEgim').click()"); await kare(0.8, 26)
    await ev("document.getElementById('kKapsam').click();document.getElementById('kEgim').click()")
    await ev("pilotYukle('adapazari').then(()=>rotaKur([30.40249,40.77481],[30.40111,40.76396]))")
    await alt("Adapazarı: araç yollarının %0'ında kaldırım etiketi var.<br>Rota çizilir ama kesikli kısımlar bilinmiyor; sayfa bunu saklamaz.")
    await kare(2.5, 44)
    await alt("Açık veri: OpenStreetMap + Copernicus GLO-30 · statik sayfa · kod MIT<br><span style='font-weight:400;font-size:16px'>Rota önerisidir, sahada doğrulanmadı</span>")
    await ev("harita.easeTo({zoom:harita.getZoom()-1.0,duration:1500})"); await kare(1.8, 30)


try:
    asyncio.run(ana())
finally:
    p.terminate()
