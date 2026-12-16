# Beispiel 1: Das Herz per Handy steuern (Web-App direkt auf dem Pico 2 W)
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/wlan_web.py
# Dann die Adresse oeffnen, die im Terminal steht (z. B. http://192.168.1.42).
# Ohne passendes WLAN macht das Herz ein eigenes auf (herz-XXXX, Passwort "weihnachten"),
# dann ist die Adresse http://192.168.4.1
#
# Taste SW1 wechselt weiterhin den Effekt. Die Seite zeigt den aktuellen Stand.
#
# Unter /editor gibt es einen Effekt-Editor: LEDs anmalen, mehrere Bilder zu einer Animation
# verbinden, live aufs Herz schicken und als MicroPython-Code fuer main.py exportieren.
# Die Animation wird in anim.json auf dem Pico gespeichert (Effekt "eigen").
import asyncio, json, random, math, time
from herz_basis import *

zustand = {"effekt": "regenbogen", "farbe": "ff2a00", "hell": 30}

# Eigene Animation aus dem Editor: Liste von Bildern, jedes Bild = 20 Farben als "rrggbb"
anim = {"bilder": [["ff0000"] * 10 + ["ffffff"] * 10, ["ffffff"] * 10 + ["ff0000"] * 10],
        "ms": 400, "blenden": True}
vorschau = [None]                                   # Bildnummer, die der Editor gerade zeigt (None = abspielen)
try:
    import json as _j
    with open("anim.json") as f:
        anim.update(_j.load(f))
except (OSError, ValueError):
    pass


# ---------- Effekte: bekommen den Takt t und liefern 20 Farben ----------
def farbe_rgb():
    f = zustand["farbe"]
    return (int(f[0:2], 16), int(f[2:4], 16), int(f[4:6], 16))

def fx_regenbogen(t):
    return [hsv(t * 2 + i * 18) for i in range(N)]

def fx_farbe(t):
    return [farbe_rgb()] * N

def fx_atmen(t):                       # gewaehlte Farbe "atmet" langsam
    k = 0.55 + 0.45 * math.sin(t / 25)
    r, g, b = farbe_rgb()
    return [(r * k, g * k, b * k)] * N

def fx_welle(t):                       # Farbe laeuft von der Spitze nach oben
    r, g, b = farbe_rgb()
    out = []
    for i in range(N):
        k = 0.5 + 0.5 * math.sin(t / 8 - Y[i] * 6)
        out.append((r * k, g * k, b * k))
    return out

def fx_funkeln(t):
    return [(255, 255, 255) if random.random() < 0.08 else (20, 10, 0) for _ in range(N)]

def fx_aus(t):
    return [(0, 0, 0)] * N

def _rgb(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def fx_eigen(t):                       # die Animation aus dem Editor
    bilder = anim["bilder"]
    if vorschau[0] is not None:
        return [_rgb(h) for h in bilder[min(vorschau[0], len(bilder) - 1)]]
    pos = t * 20 / max(20, anim["ms"])  # eine Bildnummer pro anim["ms"] Millisekunden
    i, f = int(pos) % len(bilder), pos - int(pos)
    a = bilder[i]
    if not anim["blenden"] or len(bilder) == 1:
        return [_rgb(h) for h in a]
    b = bilder[(i + 1) % len(bilder)]
    out = []
    for k in range(N):
        x, y = _rgb(a[k]), _rgb(b[k])
        out.append((x[0] + (y[0] - x[0]) * f, x[1] + (y[1] - x[1]) * f, x[2] + (y[2] - x[2]) * f))
    return out

EFFEKTE = {"regenbogen": fx_regenbogen, "farbe": fx_farbe, "atmen": fx_atmen,
           "welle": fx_welle, "funkeln": fx_funkeln, "eigen": fx_eigen, "aus": fx_aus}
NAMEN = list(EFFEKTE)


# ---------- LEDs: laufen im Hintergrund, 50 Bilder pro Sekunde ----------
async def leds():
    t, vorher = 0, 1
    while True:
        jetzt = taste1.value()
        if vorher == 1 and jetzt == 0:          # SW1 gedrueckt -> naechster Effekt
            zustand["effekt"] = NAMEN[(NAMEN.index(zustand["effekt"]) + 1) % len(NAMEN)]
        vorher = jetzt
        zeige(EFFEKTE[zustand["effekt"]](t), zustand["hell"] / 100)
        t += 1
        await asyncio.sleep_ms(20)


# ---------- Webseite ----------
SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Herz</title>
<style>body{font-family:sans-serif;background:#15171b;color:#eee;max-width:420px;margin:auto;padding:1em}
h1{color:#e0b44a}button{font-size:1.05em;margin:.25em;padding:.6em .9em;border-radius:10px;border:0;background:#333;color:#eee}
button.an{background:#e0b44a;color:#111}input{width:100%}label{display:block;margin-top:1em}</style></head><body>
<h1>&#10084; NAME</h1><div id="fx"></div>
<label>Farbe <input type="color" id="farbe"></label>
<label>Helligkeit <input type="range" id="hell" min="1" max="100"></label>
<p id="info"></p><p><a href="/editor" style="color:#e0b44a">&#127912; Eigenen Effekt basteln</a></p>
<script>
const EFF=EFFEKTE;
let laeuft=false,naechste=null;
function set(q){if(laeuft){naechste=q;return}laeuft=true;fetch('/api/set?'+q).then(r=>r.json()).then(zeig).finally(()=>{laeuft=false;if(naechste){const n=naechste;naechste=null;set(n)}})}
function zeig(s){document.getElementById('fx').innerHTML=EFF.map(e=>'<button class="'+(e==s.effekt?'an':'')+'" onclick="set(\\'effekt='+e+'\\')">'+e+'</button>').join('');
 farbe.value='#'+s.farbe;hell.value=s.hell;info.textContent=s.usb?'USB: Helligkeit begrenzt':'Netzteil'}
farbe.oninput=e=>set('farbe='+e.target.value.slice(1));hell.onchange=e=>set('hell='+e.target.value);
function lade(){if(!laeuft&&!document.hidden)fetch('/api/state').then(r=>r.json()).then(zeig)}lade();setInterval(lade,5000);
</script></body></html>"""

# Umriss der Platine und Goldflaeche der Vorderseite (in mm, wie POS - aus den Fertigungsdaten erzeugt)
PLATINE = "M159.5 39.5 154.4 39.5 129.7 64.4 105.5 40.0 100.4 40.0 53.7 88.2 53.7 128.3 127.5 201.5 132.5 201.5 206.2 128.2 206.2 86.4Z"
GOLD = "M158.4 83.6 155.4 83.6 153.2 84.8 132.2 105.9 130.2 106.7 128.8 106.6 127.2 105.8 122.8 101.6 121.7 99.6 120.6 98.5 119.0 97.6 106.5 85.1 104.3 83.9 102.0 83.7 101.0 84.0 99.7 84.7 98.2 85.9 75.6 108.7 74.1 109.7 73.0 110.8 72.1 112.2 67.5 116.8 66.7 117.4 63.7 120.5 62.9 121.9 61.2 123.7 60.3 125.4 60.3 128.5 61.5 130.7 124.7 193.9 126.3 195.0 127.9 195.6 129.5 195.9 132.0 195.6 133.8 194.9 135.0 194.0 198.7 130.3 199.8 128.5 200.0 127.5 199.9 125.1 199.1 123.4 196.9 121.0 194.7 119.8 191.7 119.8 189.5 121.0 181.2 129.3 179.9 130.3 178.8 131.8 175.8 134.7 172.8 136.4 171.3 138.3 170.0 139.5 168.4 142.2 132.4 178.1 130.9 179.0 129.1 179.0 127.4 178.1 77.3 128.0 76.8 127.1 76.8 126.3 77.3 125.4 100.5 102.2 101.3 101.8 102.4 102.0 104.1 103.3 105.4 103.9 106.8 104.2 107.6 104.7 120.6 117.6 121.8 119.8 122.9 120.9 128.4 124.0 130.7 124.1 132.7 123.4 133.8 122.5 162.4 94.1 163.0 93.3 163.7 91.3 163.7 89.5 163.5 88.5 162.8 87.2 161.2 85.3 159.7 84.2ZM158.5 46.6 155.4 46.6 153.2 47.8 132.7 68.3 131.5 69.2 130.2 69.6 128.8 69.4 127.2 68.6 106.7 48.2 104.8 47.1 103.8 46.8 102.0 46.8 101.0 47.1 99.2 48.2 61.4 85.9 60.2 88.1 60.1 90.6 60.3 91.6 61.2 93.2 62.9 95.0 64.1 95.9 66.1 96.6 67.8 96.6 69.7 95.9 70.6 95.2 79.5 86.3 81.3 85.1 82.9 82.9 88.2 77.6 89.8 76.5 91.0 74.9 101.9 64.1 102.6 63.7 103.5 63.7 104.3 64.2 114.8 74.7 115.9 76.3 118.0 77.9 124.7 84.6 126.0 85.5 127.7 86.2 128.8 86.4 131.5 86.3 133.2 85.7 134.9 84.6 155.7 63.8 156.5 63.3 157.4 63.3 158.1 63.7 182.8 88.4 183.2 89.1 183.2 89.9 182.8 90.6 149.2 124.2 147.6 125.3 146.0 127.4 132.4 141.0 131.2 141.7 129.0 141.8 127.1 140.7 122.9 136.6 121.6 134.2 120.5 133.1 118.1 131.8 107.6 121.3 106.8 120.7 104.8 119.9 102.2 120.1 99.8 121.4 98.5 122.7 97.2 124.8 97.0 125.8 97.1 128.1 98.3 130.3 102.7 134.7 104.1 137.2 105.2 138.3 107.6 139.6 125.1 157.1 127.7 158.4 129.1 158.7 131.7 158.6 133.3 158.1 134.8 157.1 143.8 148.1 145.8 146.7 147.4 144.3 148.9 142.9 161.2 130.7 163.1 129.6 164.2 128.5 165.5 126.3 168.8 123.1 171.1 121.8 172.2 120.7 173.4 118.5 175.8 116.4 176.9 114.9 198.7 93.2 199.9 91.0 199.9 88.0 198.7 85.8 160.7 47.8Z"

EDITOR = r"""<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Effekt-Editor</title>
<style>
body{font-family:sans-serif;background:#15171b;color:#eee;max-width:560px;margin:auto;padding:.8em}
h1{color:#e0b44a;font-size:1.3em;margin:.2em 0}a{color:#e0b44a}
svg{width:100%;touch-action:none;user-select:none}
.led{stroke:#8a877f;stroke-width:.5;pointer-events:none}.treffer{fill:transparent;cursor:pointer}
.reihe{display:flex;flex-wrap:wrap;gap:.35em;align-items:center;margin:.5em 0}
button{font-size:1em;padding:.5em .75em;border-radius:9px;border:0;background:#333;color:#eee}
button.an{background:#e0b44a;color:#111}
.farbe{width:2.1em;height:2.1em;border-radius:50%;border:3px solid transparent;cursor:pointer}
.farbe.an{border-color:#fff}
#bilder{display:flex;gap:.4em;overflow-x:auto;padding:.3em 0}
#bilder svg{width:64px;flex:none;border:2px solid #333;border-radius:8px;background:#0c0d10}
#bilder svg.an{border-color:#e0b44a}
textarea{width:100%;height:9em;background:#0c0d10;color:#9fe39f;font-family:monospace;font-size:.8em;border-radius:8px}
label{font-size:.95em}
</style></head><body>
<p><a href="/">&larr; zur&uuml;ck</a></p>
<h1>&#127912; Effekt-Editor &middot; NAME</h1>
<svg id="herz" viewBox="51 37 158 168"></svg>
<div class="reihe" id="palette"></div>
<div class="reihe">
 <label>eigene Farbe <input type="color" id="eigene" value="#ff8800"></label>
 <button onclick="fuellen()">alle f&uuml;llen</button>
</div>
<div class="reihe"><b>Bilder</b>
 <button onclick="neuesBild()">+ Bild</button>
 <button onclick="loeschen()">&minus; l&ouml;schen</button>
</div>
<div id="bilder"></div>
<div class="reihe">
 <label>Tempo <input type="range" id="ms" min="40" max="1500" value="400"> <span id="msw"></span></label>
 <label><input type="checkbox" id="blenden" checked> weich &uuml;berblenden</label>
</div>
<div class="reihe">
 <button id="play" onclick="abspielen()">&#9654; Abspielen</button>
 <button onclick="senden(null,true)">&#128190; Speichern</button>
 <button onclick="codeZeigen()">&lt;/&gt; Code</button>
</div>
<textarea id="code" style="display:none" readonly></textarea>
<script>
const POS=POSITIONEN, N=20, BOARD='BOARDPFAD', GOLD='GOLDPFAD';
const FARBEN=['#ff0000','#ff6a00','#ffd000','#00ff40','#00d0ff','#0040ff','#a000ff','#ff00a0','#ffffff','#000000'];
let pinsel='#ff0000', bilder=[], akt=0, malt=false, timer=null;
const herz=document.getElementById('herz');
herz.innerHTML='<defs><linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3d77e"/><stop offset=".5" stop-color="#c99a2e"/><stop offset="1" stop-color="#e9c35e"/></linearGradient>'
 +'<g id="pcb"><path d="'+BOARD+'" fill="#0d0e10" stroke="#2a2c31" stroke-width=".6"/><path d="'+GOLD+'" fill="url(#gold)" fill-rule="evenodd"/></g></defs>'
 +'<use href="#pcb"/>'
 +POS.map((p,i)=>'<circle class="led" cx="'+p[0]+'" cy="'+p[1]+'" r="4.2"/><circle class="treffer" data-i="'+i+'" cx="'+p[0]+'" cy="'+p[1]+'" r="8.5"/>').join('');
const leds=[...herz.querySelectorAll('.led')];
function hex(c){return c.replace('#','')}
function malen(i){bilder[akt][i]=hex(pinsel);zeichnen();vorschauSenden()}
herz.addEventListener('pointerdown',e=>{if(e.target.dataset.i){malt=true;malen(+e.target.dataset.i)}});
herz.addEventListener('pointermove',e=>{if(!malt)return;const el=document.elementFromPoint(e.clientX,e.clientY);if(el&&el.dataset&&el.dataset.i)if(bilder[akt][+el.dataset.i]!=hex(pinsel))malen(+el.dataset.i)});
addEventListener('pointerup',()=>malt=false);
function palette(){document.getElementById('palette').innerHTML=FARBEN.map(f=>'<div class="farbe'+(f==pinsel?' an':'')+'" style="background:'+f+'" onclick="pinsel=\''+f+'\';palette()"></div>').join('')}
eigene.oninput=e=>{pinsel=e.target.value;palette()};
function mini(b,i){return '<svg viewBox="51 37 158 168" class="'+(i==akt?'an':'')+'" onclick="akt='+i+';stop();zeichnen();vorschauSenden()"><use href="#pcb"/>'+POS.map((p,k)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="6" fill="#'+(b[k]=='000000'?'d9d5cc':b[k])+'"/>').join('')+'</svg>'}
function zeichnen(nr){const b=bilder[nr===undefined?akt:nr];leds.forEach((l,i)=>{const aus=b[i]=='000000';l.setAttribute('fill',aus?'#d9d5cc':'#'+b[i]);l.style.filter=aus?'':'drop-shadow(0 0 3px #'+b[i]+') drop-shadow(0 0 7px #'+b[i]+')'});
 if(nr===undefined)document.getElementById('bilder').innerHTML=bilder.map(mini).join('');msw.textContent=ms.value+' ms'}
function fuellen(){bilder[akt]=Array(N).fill(hex(pinsel));zeichnen();vorschauSenden()}
function neuesBild(){bilder.splice(akt+1,0,bilder[akt].slice());akt++;zeichnen();vorschauSenden()}
function loeschen(){if(bilder.length>1){bilder.splice(akt,1);akt=Math.max(0,akt-1);zeichnen();vorschauSenden()}}
let wartet=null;
function senden(vorschau,speichern){return fetch('/api/anim',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({bilder:bilder,ms:+ms.value,blenden:blenden.checked,vorschau:vorschau,speichern:!!speichern})})}
let unterwegs=false,nochmal=false;
function vorschauSenden(){clearTimeout(wartet);wartet=setTimeout(schicke,60)}
function schicke(){if(unterwegs){nochmal=true;return}unterwegs=true;senden(timer?null:akt).finally(()=>{unterwegs=false;if(nochmal){nochmal=false;schicke()}})}
function stop(){if(timer){clearInterval(timer);timer=null;play.classList.remove('an');play.innerHTML='&#9654; Abspielen'}}
function abspielen(){if(timer){stop();zeichnen();senden(akt);return}
 let k=0;timer=setInterval(()=>{zeichnen(k%bilder.length);k++},+ms.value);play.classList.add('an');play.innerHTML='&#9632; Stopp';senden(null)}
ms.oninput=()=>{msw.textContent=ms.value+' ms'};ms.onchange=()=>{if(timer){stop();abspielen()}else vorschauSenden()};
blenden.onchange=()=>vorschauSenden();
function codeZeigen(){const c=document.getElementById('code');c.style.display='block';
 c.value='# Eigener Effekt aus dem Editor - in main.py einfuegen und in EFFECTS eintragen:\n'
 +'#   ("Mein Effekt", fx_mein_effekt),\n'
 +'MEIN_EFFEKT = [\n'+bilder.map(b=>'    ['+b.map(h=>'('+parseInt(h.slice(0,2),16)+','+parseInt(h.slice(2,4),16)+','+parseInt(h.slice(4,6),16)+')').join(', ')+'],').join('\n')+'\n]\n\n'
 +'def fx_mein_effekt(t):\n    # t zaehlt alle 20 ms um 1 hoch\n    return MEIN_EFFEKT[(t * 20 // '+ms.value+') % len(MEIN_EFFEKT)]\n';c.select()}
fetch('/api/anim').then(r=>r.json()).then(a=>{bilder=a.bilder;ms.value=a.ms;blenden.checked=a.blenden;palette();zeichnen();senden(0)});
</script></body></html>"""

def stand():
    s = dict(zustand)
    s["usb"] = usb()
    return s

def parameter(pfad):
    p = {}
    if "?" in pfad:
        for teil in pfad.split("?", 1)[1].split("&"):
            if "=" in teil:
                k, v = teil.split("=", 1)
                p[k] = v
    return p

async def anfrage(reader, writer):
    try:
        zeile = (await reader.readline()).decode()
        laenge = 0
        while True:                                     # Kopfzeilen lesen
            h = await reader.readline()
            if h in (b"\r\n", b""):
                break
            if h.lower().startswith(b"content-length:"):
                laenge = int(h[15:].strip())
        body = (await reader.readexactly(laenge)) if 0 < laenge < 16000 else b""
        pfad = zeile.split(" ")[1] if " " in zeile else "/"
        if pfad.startswith("/api/anim") and body:      # Editor schickt eine Animation
            neu = json.loads(body.decode())
            bilder = [[str(h)[:6] for h in b[:N]] for b in neu.get("bilder", [])[:60] if len(b) >= N]
            if bilder:
                anim["bilder"] = bilder
            anim["ms"] = max(20, min(5000, int(neu.get("ms", anim["ms"]))))
            anim["blenden"] = bool(neu.get("blenden", anim["blenden"]))
            vorschau[0] = neu.get("vorschau")       # Zahl = dieses Bild zeigen, None = abspielen
            zustand["effekt"] = "eigen"
            if neu.get("speichern"):
                with open("anim.json", "w") as f:
                    json.dump(anim, f)
            typ, body = "application/json", json.dumps({"ok": True})
        elif pfad.startswith("/api/anim"):
            typ, body = "application/json", json.dumps(anim)
        elif pfad.startswith("/editor"):
            typ, body = "text/html; charset=utf-8", EDITOR.replace("POSITIONEN", json.dumps(POS)).replace("BOARDPFAD", PLATINE).replace("GOLDPFAD", GOLD).replace("NAME", name())
        elif pfad.startswith("/api/set"):
            p = parameter(pfad)
            if p.get("effekt") in EFFEKTE:
                zustand["effekt"] = p["effekt"]
                vorschau[0] = None
            if len(p.get("farbe", "")) == 6:
                zustand["farbe"] = p["farbe"].lower()
            if "hell" in p:
                zustand["hell"] = max(1, min(100, int(p["hell"])))
            typ, body = "application/json", json.dumps(stand())
        elif pfad.startswith("/api/state"):
            typ, body = "application/json", json.dumps(stand())
        elif pfad == "/" or pfad.startswith("/?"):
            typ, body = "text/html; charset=utf-8", SEITE.replace("NAME", name()).replace("EFFEKTE", json.dumps(NAMEN))
        else:
            writer.write(b"HTTP/1.0 404 Not Found\r\n\r\n")
            await writer.drain()
            return
        data = body.encode()
        writer.write(("HTTP/1.0 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\n\r\n" % (typ, len(data))).encode())
        writer.write(data)
        await writer.drain()
    except Exception as e:
        print("Fehler:", e)
    finally:
        writer.close()
        await writer.wait_closed()


async def haupt():
    ip = wlan_verbinden()
    print("Oeffne im Browser:  http://" + ip)
    await asyncio.start_server(anfrage, "0.0.0.0", 80)
    await leds()

asyncio.run(haupt())
