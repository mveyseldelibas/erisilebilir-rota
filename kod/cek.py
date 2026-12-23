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
if URL.startswith("yerel"):          # "yerel" ya da "yerel?bolge=..": web/ klasörünü bu süreç içinde, yalnız 127.0.0.1'de sun
    import functools, http.server, threading
    WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=WEB))
    srv.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    URL = f"http://127.0.0.1:{srv.server_address[1]}/" + URL[5:]
W, H = (1280, 720) if KIP not in ("mobil", "telefon") else (390, 800)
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
            await cmd("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=KIP in ("mobil", "telefon"))
            if KIP == "telefon":
                await cmd("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
                await cmd("Network.enable")
                await cmd("Network.setCacheDisabled", cacheDisabled=True)
                # yavaş 4G'ye yakın: 1,6 Mbit/sn iniş, 150 ms gecikme
                await cmd("Network.emulateNetworkConditions", offline=False, latency=150, downloadThroughput=200000, uploadThroughput=90000)
                await cmd("Browser.grantPermissions", permissions=["geolocation"])
                await cmd("Emulation.setGeolocationOverride", latitude=float(os.environ.get("KONUM_LAT", 41.0050)), longitude=float(os.environ.get("KONUM_LON", 39.7178)), accuracy=25)
                t0 = time.time()
            await cmd("Page.navigate", url=URL); await asyncio.sleep(3)
            await ev("new Promise(r=>{const f=()=>window.hazir?r(1):setTimeout(f,300);f()})"); await asyncio.sleep(3)
            if KIP == "telefon":
                print(f"açılış (yavaş ağ): {time.time() - t0:.1f} sn", flush=True)
                await telefon_dene(ev, kare, cmd)
            elif KIP == "ara":
                await ara_dene(ev, kare, cmd)
            elif KIP == "bolgeler":
                await bolge_dene(ev, kare, cmd)
            elif KIP in ("dene", "mobil"):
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


async def telefon_dene(ev, kare, cmd):
    """Telefondaki gerçek akış: aç -> 📍 konum -> hedef yaz -> öneriye dokun -> rota; dokunma hedefi ve yazı boyutu ölçümü."""
    print("aktarılan:", await ev("Math.round(performance.getEntriesByType('resource').reduce((a,r)=>a+(r.transferSize||0),0)/1024)+' KB, '+performance.getEntriesByType('resource').length+' istek'"))
    print("küçük dokunma hedefleri (<44 px):", await ev("""[...document.querySelectorAll('#panel button, #panel select, #panel input, #panel label.k')].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect();return [(e.id||e.dataset.p||e.dataset.sec||e.textContent.trim().slice(0,14)),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[2]<44).slice(0,30)"""))
    print("en küçük yazı boyutları:", await ev("""(()=>{const c={};document.querySelectorAll('#panel *').forEach(e=>{if(!e.offsetParent||!e.childNodes.length||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;const f=parseFloat(getComputedStyle(e).fontSize);c[f]=(c[f]||0)+1});return c})()"""))
    await kare(1, ad="t1_acilis.png")
    print("panel yüksekliği / ekran:", await ev("document.getElementById('panel').getBoundingClientRect().height+' / '+innerHeight"))
    r = await ev("(()=>{const b=document.getElementById('konum').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()")
    await cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": r[0], "y": r[1]}]); await cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    await asyncio.sleep(4)
    print("konum sonrası:", await ev("AG.pilot+' | A='+document.getElementById('qA').value+' | '+document.getElementById('bilgi').innerText"))
    await kare(1, ad="t2_konum.png")
    q = os.environ.get("HEDEF", "hastane")
    await ev(f"(()=>{{const i=document.getElementById('qB');i.focus();i.value={json.dumps(q)};i.dispatchEvent(new Event('input'))}})()"); await asyncio.sleep(0.5)
    print("öneriler:", (await ev("document.getElementById('lB').innerText")).replace(chr(10), " | ")[:300])
    await kare(0.5, ad="t3_oneri.png")
    r = await ev("(()=>{const b=document.querySelector('#lB li[data-j]').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()")
    tp = [{"x": r[0], "y": r[1]}]
    await cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=tp); await cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    await asyncio.sleep(2.5)
    print("dokunma sonrası B:", await ev("document.getElementById('qB').value"))
    await kare(1, ad="t4_rota.png")
    print("panel kaydırma:", await ev("document.getElementById('panel').scrollTop"))
    print("rota görünür alanda mı:", await ev("""(()=>{const p=document.getElementById('panel').getBoundingClientRect();const f=harita.getSource('rota')._data;const c=(f.features||[]).flatMap(x=>x.geometry.coordinates);if(!c.length)return 'rota yok';const ys=c.map(k=>harita.project(k).y),xs=c.map(k=>harita.project(k).x);const gor=ys.filter((y,i)=>y>0&&y<p.top&&xs[i]>0&&xs[i]<innerWidth).length;return Math.round(100*gor/ys.length)+'% nokta panelin üstünde görünür alanda'})()"""))
    print("panel:", (await ev("['bilgi','secenek','secNot','sonuc'].map(i=>document.getElementById(i).innerText.slice(0,400)).join(' /// ')")).replace(chr(10), " | ")[:700])
    await ev("document.getElementById('panel').scrollTop=400"); await kare(0.5, ad="t5_panel_kaydir.png")
    await ev("document.getElementById('ac').click()"); await kare(1, ad="t6_panel_kapali.png")


async def bolge_dene(ev, kare, cmd):
    """83 bölge: her bölgeyi yükle, her örneği üç profille çöz; rota yoksa ya da hata varsa yaz. Birkaç bölgeden kare."""
    ids = await ev("PILOTLAR.map(p=>p.id)")
    print("bölge sayısı", len(ids), "| liste:", (await ev("[...document.querySelectorAll('#pilot optgroup')].map(g=>g.label+':'+g.children.length).join(', ')")))
    sorun, say = [], 0
    for pid in ids:
        r = await ev(f"""(async()=>{{await pilotYukle('{pid}');const o=ORNEK['{pid}'],out=[];
          for(const pr of ['tekerlekli','yasli','bebek']){{profilSec(pr);
            for(let j=0;j<o.length;j++){{const s=document.getElementById('ornekler');s.value=String(j);s.dispatchEvent(new Event('change'));
              await new Promise(r=>setTimeout(r,30));
              out.push([pr,j,!document.getElementById('sonuc').hidden && SEC.length>0, SEC.length]);}}}}
          return out}})()""")
        say += len(r or [])
        kotu = [x for x in (r or []) if not x[2]]
        if not r or kotu: sorun.append((pid, kotu[:4] if r else "boş"))
    print("denenen rota", say, "| sorunlu bölge", len(sorun), sorun[:12])
    for pid, j, ad in [("trabzon", 0, "b1_trabzon.png"), ("mardin", 0, "b2_mardin.png"), ("fatih", 1, "b3_fatih.png"), ("artvin", 0, "b4_artvin.png")]:
        await ev(f"profilSec('tekerlekli'); pilotYukle('{pid}').then(()=>{{const s=document.getElementById('ornekler');s.value='{j}';s.dispatchEvent(new Event('change'))}})")
        await kare(2.5, ad=ad)
        print("PANEL", pid, ":", (await ev("['bilgi','secenek','secNot','sonuc'].map(i=>document.getElementById(i).innerText.slice(0,500)).join(' /// ')")).replace(chr(10), " | ")[:600])
    # konum: Trabzon meydan -> trabzon bölgesi kendiliğinden yüklenmeli; bölge dışı (Kapadokya kırsalı) -> en yakın
    await ev("temizle(); konumKullan([39.7178,41.0050],20)"); await asyncio.sleep(2)
    print("KONUM trabzon:", await ev("AG.pilot+' / '+document.getElementById('qA').value"))
    await ev("konumKullan([34.83,38.64],20)"); await asyncio.sleep(1)
    print("BÖLGE DIŞI:", await ev("document.getElementById('bilgi').innerText"))
    # Türkiye geneli: çerçeveler, sonra Bolu çerçevesine tık
    await ev("harita.jumpTo({center:[35.2,39.0],zoom:5.3})"); await kare(2, ad="b5_turkiye.png")
    await ev("harita.jumpTo({center:[31.0,40.6],zoom:8.5})"); await asyncio.sleep(1.5)
    await ev("(()=>{const p=harita.project([31.611,40.733]);harita.fire('click',{lngLat:{lng:31.611,lat:40.733},point:p,originalEvent:{}})})()"); await asyncio.sleep(3)
    print("ÇERÇEVEYE TIK:", await ev("AG.pilot+' url='+location.search"))
    await kare(1, ad="b6_bolu_tik.png")


async def ara_dene(ev, kare, cmd):
    """Adres arama, konum, haritadan seçme ve rota seçenekleri denemesi."""
    yaz = lambda h, q: ev(f"(()=>{{const i=document.getElementById('q{h}');i.focus();i.value={json.dumps(q)};i.dispatchEvent(new Event('input'));return document.getElementById('l{h}').innerText}})()")
    sec = lambda h: ev(f"document.getElementById('q{h}').dispatchEvent(new KeyboardEvent('keydown',{{key:'Enter'}}))")
    panel = lambda: ev("['bilgi','secenek','secNot','sonuc'].map(i=>document.getElementById(i).innerText.slice(0,700)).join(' /// ')")
    await kare(1, ad="a1_acilis.png")
    for q in ["galata kul", "kabatas iskele", "taksim cami", "istiklal cd", "pera müze", "cihangir", "eczane", "yok böyle bir yer"]:
        print(f"ARA {q!r} ->", (await yaz("A", q)).replace(chr(10), " | ")[:300])
    await yaz("A", "kabatas iskele"); await sec("A")
    await yaz("B", "taksim cami"); await sec("B"); await kare(1.5, ad="a2_kabatas_taksim_tekerlekli.png")
    print("PANEL tekerlekli:", await panel())
    await ev("profilSec('yasli')"); await kare(1, ad="a3_yasli.png"); print("PANEL yasli:", await panel())
    await ev("document.querySelector('#secenek button:last-child').click()"); await kare(1, ad="a4_en_duz.png"); print("PANEL en düz:", await panel())
    # konum: Tophane, sonra Ankara (bölge dışı)
    await cmd("Browser.grantPermissions", permissions=["geolocation"])
    await cmd("Emulation.setGeolocationOverride", latitude=41.0267, longitude=28.9829, accuracy=25)
    await ev("temizle(); document.getElementById('konum').click()"); await asyncio.sleep(2)
    print("KONUM A:", await ev("document.getElementById('qA').value"))
    await yaz("B", "cihangir cami"); await sec("B"); await kare(1.5, ad="a5_konum_cihangir.png"); print("PANEL konum:", await panel())
    await cmd("Emulation.setGeolocationOverride", latitude=39.9208, longitude=32.8541, accuracy=30)
    await ev("konumKullan([32.8541,39.9208],30)"); await asyncio.sleep(1)
    print("BÖLGE DIŞI:", await ev("document.getElementById('bilgi').innerText"))
    # haritadan seç
    await ev("temizle(); document.querySelector('[data-sec=B]').click()")
    await ev("harita.fire('click',{lngLat:{lng:28.9858,lat:41.0369},point:harita.project([28.9858,41.0369])})")
    await ev("document.querySelector('[data-sec=A]').click(); harita.fire('click',{lngLat:{lng:28.9746,lat:41.0290},point:harita.project([28.9746,41.0290])})")
    await kare(1.5, ad="a6_haritadan.png")
    for pil, j, ad in [("konak", 1, "a7_konak_kadifekale.png"), ("kizilay", 1, "a8_kizilay_sihhiye.png"), ("kadikoy", 2, "a9_kadikoy_moda.png")]:
        await ev(f"profilSec('tekerlekli'); pilotYukle('{pil}').then(()=>{{const s=document.getElementById('ornekler');s.value='{j}';s.dispatchEvent(new Event('change'))}})")
        await kare(2.5, ad=ad); print("PİLOT", pil, ":", (await panel()).replace(chr(10), " | ")[:700])
    print("ARA eczane (kadikoy):", (await yaz("A", "eczane")).replace(chr(10), " | ")[:300])
    print("ARA no (kadikoy):", (await yaz("A", "moda cd 12")).replace(chr(10), " | ")[:300])
    print("HARİTADAN:", await ev("document.getElementById('qA').value+' / '+document.getElementById('qB').value")); print(await panel())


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
