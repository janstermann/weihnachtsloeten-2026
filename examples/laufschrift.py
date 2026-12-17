# Beispiel 5: Laufschrift auf dem Display, dazu ein warmes Licht-Lauflicht auf dem Herz
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/laufschrift.py
#
# Braucht das Display an J1 (ssd1306.py und logo.py sind nach dem Flashen schon auf dem Pico).
# Den Text oben bei TEXT eintragen - oder per Handy aendern: Mit WLAN (Pico 2 W + secrets.py)
# steht im Terminal eine Adresse, dort gibt es ein Eingabefeld. Ohne WLAN laeuft alles genauso,
# nur ohne Web-Seite.
#
# Taste SW1: Laufschrift anhalten / weiter      Taste SW2: Helligkeit der LEDs
import asyncio, json, math, random, time, framebuf
from machine import I2C
from herz_basis import *

# ---------- Hier anpassen ----------
TEXT = "Weihnachtslöten geht in die zweite Runde: im Januar! ♥ Wer im Dezember nicht dabei sein konnte, ist herzlich eingeladen ♥"
UNTEN = "loeten.krankikom.de"       # feste Zeile unten (nur beim 128x64-Display), "" = keine
SKALA = 3                           # Schriftgroesse: 2, 3 oder 4 (x 8 Pixel hoch)
TEMPO = 2                           # Pixel pro Bild (1 = gemuetlich, 4 = schnell)
WLAN = True                         # False = gar kein WLAN versuchen

# ---------- Display ----------
try:
    import ssd1306
    oled = ssd1306.SSD1306_I2C(config.OLED_W, config.OLED_H,
                               I2C(0, sda=Pin(config.I2C_SDA_PIN), scl=Pin(config.I2C_SCL_PIN), freq=400000),
                               addr=config.OLED_ADDR, flip=config.OLED_FLIP)
except Exception as e:
    print("Kein Display gefunden:", e, "- es leuchten nur die LEDs.")
    oled = None
W, H = config.OLED_W, config.OLED_H

# Gespeicherter Text (von der Web-Seite) hat Vorrang vor TEXT oben
try:
    with open("laufschrift.json") as f:
        _s = json.load(f)
        TEXT, UNTEN, TEMPO = _s["text"], _s["unten"], _s["tempo"]
except (OSError, ValueError, KeyError):
    pass


# ---------- Text in Pixel-Spalten umwandeln ----------
# Die eingebaute Schrift (8x8 Pixel) kennt keine Umlaute. Bei a, o, u malen wir die Punkte selbst,
# bei Grossbuchstaben ist oben kein Platz, da wird daraus Ae, Oe, Ue.
ERSATZ = {"Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "€": "EUR", "–": "-", "„": '"', "“": '"'}
PUNKTE = {"ä": "a", "ö": "o", "ü": "u"}
HERZ = ("        ",             # eigenes Zeichen fuer ♥ (8x8, X = Pixel an)
        " XX XX  ",
        "XXXXXXX ",
        "XXXXXXX ",
        " XXXXX  ",
        "  XXX   ",
        "   X    ",
        "        ")

def spalten(text):
    """Text -> bytearray, ein Byte pro Pixelspalte (Bit 0 = oberste Zeile), 8 Spalten pro Zeichen."""
    text = "".join(ERSATZ.get(c, c) for c in text)
    fb_buf = bytearray(8)
    fb = framebuf.FrameBuffer(fb_buf, 8, 8, framebuf.MONO_VLSB)
    aus = bytearray()
    for c in text:
        fb.fill(0)
        if c == "♥":
            for y, zeile in enumerate(HERZ):
                for x, p in enumerate(zeile):
                    if p == "X":
                        fb.pixel(x, y, 1)
        elif c in PUNKTE:
            fb.text(PUNKTE[c], 0, 0, 1)
            benutzt = [x for x in range(8) if fb_buf[x]]
            fb.pixel(benutzt[0] + 1, 0, 1)       # zwei Punkte ueber dem Buchstaben
            fb.pixel(benutzt[-1] - 1, 0, 1)
        else:
            fb.text(c if " " <= c <= "~" else "?", 0, 0, 1)
        aus += fb_buf
    return aus

def strecken(b, s):
    """Eine Pixelspalte (8 Bit) s-fach in die Hoehe ziehen -> Zahl mit 8*s Bit."""
    v = 0
    for i in range(8):
        if b >> i & 1:
            v |= ((1 << s) - 1) << (i * s)
    return v

band = []                            # pro Display-"Page" (8 Pixelzeilen) eine lange Pixelreihe
breite = 0

def text_bauen():
    """Text vergroessert vorberechnen. Danach ist jedes Bild nur noch Kopieren (schnell)."""
    global band, breite
    sp = spalten("    " + TEXT + "     ")
    breite = len(sp) * SKALA
    band = [bytearray(breite + W) for _ in range(SKALA)]
    cache = {}
    for x, b in enumerate(sp):
        if b not in cache:
            cache[b] = strecken(b, SKALA)
        v = cache[b]
        for p in range(SKALA):
            byte = (v >> (8 * p)) & 0xFF
            for k in range(SKALA):
                band[p][x * SKALA + k] = byte
    for p in range(SKALA):           # Anfang hinten nochmal anhaengen -> nahtlose Schleife
        band[p][breite:] = band[p][:W]

# Wo auf dem Display die Schrift steht (in Pages zu 8 Zeilen)
SEITEN = H // 8
OBEN_SEITEN = SEITEN - 2 if (H == 64 and UNTEN) else SEITEN     # unten 16 Zeilen fuer UNTEN
SKALA = max(1, min(SKALA, 4, OBEN_SEITEN))
P0 = (OBEN_SEITEN - SKALA) // 2

def display_start():
    if not oled:
        return
    oled.fill(0)
    try:                                         # zuerst kurz das Logo
        import logo
        oled.blit(framebuf.FrameBuffer(bytearray(logo.DATA), logo.W, logo.H, framebuf.MONO_HLSB),
                  (W - logo.W) // 2, (H - logo.H) // 2)
        oled.show()
        time.sleep_ms(1500)
    except ImportError:
        pass
    unten_zeichnen()

def unten_zeichnen():
    if not oled:
        return
    oled.fill(0)
    if H == 64 and UNTEN:
        t = UNTEN[:16]
        oled.text(t, (W - len(t) * 8) // 2, 52)
    oled.show()

def display_bild(x):
    for p in range(SKALA):
        s = (P0 + p) * W
        oled.buf[s:s + W] = band[p][x:x + W]
    oled.show_part(0, W - 1, P0 * 8, (P0 + SKALA) * 8 - 1)


# ---------- LEDs: warmes Rot-Gold, das in Leserichtung mitlaeuft, dazu Herzschlag ----------
X = [(p[0] - 73) / 114 for p in POS]             # 0 = links, 1 = rechts
ROT, GOLD = (255, 10, 0), (255, 140, 10)
helligkeit = [2]                                 # Index in config.LEVELS
funken = [0.0] * N

def leds(t):
    ms = t * 30
    schlag = ms % 1200                           # "ba-bumm" alle 1,2 s
    puls = math.exp(-schlag / 90) + 0.6 * math.exp(-max(0, schlag - 220) / 90) * (schlag > 220)
    farben = []
    for i in range(N):
        m = 0.5 + 0.5 * math.sin(2 * math.pi * (X[i] + ms / 2500))
        f = 0.55 + 0.45 * min(1, puls)
        c = [(ROT[k] * (1 - m) + GOLD[k] * m) * f for k in range(3)]
        if random.random() < 0.004:
            funken[i] = 1.0
        if funken[i] > 0.02:                     # ab und zu glitzert eine LED weiss auf
            c = [c[k] + (255 - c[k]) * funken[i] for k in range(3)]
            funken[i] *= 0.85
        farben.append((int(c[0]), int(c[1]), int(c[2])))
    zeige(farben, config.LEVELS[helligkeit[0]])


async def anzeigen():
    display_start()
    text_bauen()
    x, t, pause = 0, 0, False
    vorher1 = vorher2 = 1
    while True:
        t0 = time.ticks_ms()
        a, b = taste1.value(), taste2.value()
        if vorher1 and not a:
            pause = not pause
        if vorher2 and not b:
            helligkeit[0] = (helligkeit[0] + 1) % len(config.LEVELS)
        vorher1, vorher2 = a, b
        if oled:
            display_bild(x)
            if not pause:
                x = (x + TEMPO) % breite
        leds(t)
        t += 1
        await asyncio.sleep_ms(max(1, 30 - time.ticks_diff(time.ticks_ms(), t0)))   # ~33 Bilder/s


# ---------- Web-Seite zum Aendern des Textes ----------
SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Laufschrift</title>
<style>body{font-family:sans-serif;background:#15171b;color:#eee;max-width:420px;margin:auto;padding:1em}
h1{color:#e0b44a}input,textarea{width:100%;font-size:1.1em;box-sizing:border-box}label{display:block;margin-top:1em}
button{font-size:1.1em;margin-top:1em;padding:.6em 1.2em;border-radius:10px;border:0;background:#e0b44a;color:#111}</style></head><body>
<h1>&#10084; Laufschrift</h1><form method="get" action="/">
<label>Text<textarea name="text" rows="4" maxlength="200">TEXT</textarea></label>
<label>Zeile unten<input name="unten" maxlength="16" value="UNTEN"></label>
<label>Tempo<input type="range" name="tempo" min="1" max="5" value="TEMPO"></label>
<button>Aufs Herz</button></form><p>INFO</p></body></html>"""

def url_text(s):
    """%C3%B6 usw. zurueck in Text (Formular-Kodierung)."""
    s = s.replace("+", " ")
    b, i = bytearray(), 0
    while i < len(s):
        if s[i] == "%" and i + 3 <= len(s):
            b.append(int(s[i + 1:i + 3], 16))
            i += 3
        else:
            b += s[i].encode()
            i += 1
    return b.decode()

def html(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")

async def anfrage(reader, writer):
    global TEXT, UNTEN, TEMPO
    try:
        zeile = (await reader.readline()).decode()
        while (await reader.readline()) not in (b"\r\n", b""):
            pass
        pfad = zeile.split(" ")[1] if " " in zeile else "/"
        info = ""
        if "?" in pfad:
            p = {}
            for teil in pfad.split("?", 1)[1].split("&"):
                if "=" in teil:
                    k, v = teil.split("=", 1)
                    p[k] = url_text(v)
            if p.get("text", "").strip():
                TEXT = p["text"].replace("\r", "").replace("\n", " ")[:200]
                UNTEN = p.get("unten", UNTEN)[:16]
                TEMPO = max(1, min(5, int(p.get("tempo", TEMPO))))
                text_bauen()
                unten_zeichnen()
                with open("laufschrift.json", "w") as f:   # merken (nur bei Aenderung, Flash schonen)
                    json.dump({"text": TEXT, "unten": UNTEN, "tempo": TEMPO}, f)
                info = "&#10003; Laeuft!"
                print("Neuer Text:", TEXT)
        if pfad.startswith("/favicon"):
            writer.write(b"HTTP/1.0 404 Not Found\r\n\r\n")
        else:
            body = SEITE.replace("TEXT", html(TEXT)).replace("UNTEN", html(UNTEN)) \
                        .replace("TEMPO", str(TEMPO)).replace("INFO", info).encode()
            writer.write(("HTTP/1.0 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: %d\r\n\r\n" % len(body)).encode())
            writer.write(body)
        await writer.drain()
    except Exception as e:
        print("Fehler:", e)
    finally:
        writer.close()
        await writer.wait_closed()


def wlan_info():
    """Ein paar Werte zur Verbindung ausgeben - hilft, wenn das WLAN zickt."""
    try:
        w = network.WLAN(network.STA_IF)
        if w.isconnected():
            rssi = w.status("rssi")
            print("Signal: %d dBm (%s), Kanal %s" % (rssi, "gut" if rssi > -60 else "ok" if rssi > -72 else "schwach",
                                                      w.config("channel")))
    except Exception:
        pass


async def haupt():
    if WLAN and network and geheim("WLAN_SSID"):
        ip = wlan_verbinden()
        wlan_info()
        print("Text aendern im Browser:  http://" + ip)
        if oled:                                    # Adresse kurz aufs Display
            oled.fill(0)
            oled.text("Text aendern:", 0, 8)
            oled.text("http://", 0, 24)
            oled.text(ip, 0, 36)
            oled.show()
            time.sleep_ms(3000)
        await asyncio.start_server(anfrage, "0.0.0.0", 80)
    else:
        print("Ohne WLAN - Text steht oben in laufschrift.py (TEXT).")
    await anzeigen()

asyncio.run(haupt())
