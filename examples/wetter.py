# Beispiel 4: Wetter-Herz - Daten aus dem Internet holen (open-meteo.com, kostenlos, ohne Anmeldung)
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/wetter.py
#
# Die Farbe zeigt die Temperatur: blau = kalt, gruen = mild, rot = warm.
# Bei Regen fallen blaue Tropfen, bei Schnee weisse Flocken von oben nach unten.
# Mit Display (J1) wechselt das Bild alle paar Sekunden zwischen krankikom-Logo und Wetter.
# Dafuer muessen ssd1306.py und logo.py auf dem Pico sein (sind sie nach dem Flashen).
import json, time, random, framebuf
from machine import I2C
from herz_basis import *

ORT = (51.43, 6.76)                             # Breite, Laenge - hier Duisburg. Eigenen Ort eintragen!
ORT_NAME = "Duisburg"
WECHSEL_MS = 5000                               # so lange bleibt Logo bzw. Wetter stehen

# ---------- Display (optional) ----------
try:
    import ssd1306
    oled = ssd1306.SSD1306_I2C(config.OLED_W, config.OLED_H,
                               I2C(0, sda=Pin(config.I2C_SDA_PIN), scl=Pin(config.I2C_SCL_PIN), freq=400000),
                               addr=config.OLED_ADDR, flip=config.OLED_FLIP)
except Exception as e:
    print("Display:", e)
    oled = None
try:
    import logo
    LOGO = framebuf.FrameBuffer(bytearray(logo.DATA), logo.W, logo.H, framebuf.MONO_HLSB)
except Exception:
    LOGO = None
W, H = config.OLED_W, config.OLED_H
OBEN = 48 if H == 64 else H                     # 128x64: unten 16 Zeilen (bei zweifarbigen Displays gelb)

def wetter_text(code):                          # WMO-Wettercode -> kurzer Text (Display kann keine Umlaute)
    for bis, text in ((0, "klar"), (1, "heiter"), (2, "wolkig"), (3, "bedeckt"), (48, "Nebel"),
                      (57, "Niesel"), (67, "Regen"), (77, "Schnee"), (82, "Schauer"),
                      (86, "Schneeschauer"), (99, "Gewitter")):
        if code <= bis:
            return text
    return "?"

def gross(text, x, y, k):                      # Text k-fach vergroessert (eingebaute Schrift ist nur 8x8)
    fb = framebuf.FrameBuffer(bytearray(len(text) * 8), len(text) * 8, 8, framebuf.MONO_VLSB)
    fb.fill(0)
    fb.text(text, 0, 0, 1)
    for px in range(len(text) * 8):
        for py in range(8):
            if fb.pixel(px, py):
                oled.fill_rect(x + px * k, y + py * k, k, k, 1)

def bild_logo():
    oled.fill(0)
    if LOGO:
        oled.blit(LOGO, (W - logo.W) // 2, (OBEN - logo.H) // 2)
    else:
        oled.text("krankikom", 28, OBEN // 2 - 4)
    if H == 64:
        oled.text("Wetter-Herz", (W - 88) // 2, OBEN + 4)
    oled.show()

def bild_wetter(temp, code):
    oled.fill(0)
    t = "%.1f" % temp if temp is not None else "--"
    k = 3 if H == 64 else 2
    if len(t) * 8 * k + 14 > W:                 # z. B. "-12.5" ist zu breit -> kleiner
        k -= 1
    breite = len(t) * 8 * k + 14                # Zahl + Grad-Zeichen + "C"
    x = max(0, (W - breite) // 2)
    y = 12 if H == 64 else 0
    gross(t, x, y, k)
    gx = x + len(t) * 8 * k + 3                 # Grad-Kreis und C
    oled.ellipse(gx + 2, y + 2, 2, 2, 1) if hasattr(oled, "ellipse") else oled.rect(gx, y, 4, 4, 1)
    oled.text("C", gx + 6, y)
    if H == 64:
        oled.text(ORT_NAME, (W - 8 * len(ORT_NAME)) // 2, 1)
        txt = wetter_text(code)
        oled.text(txt, (W - 8 * len(txt)) // 2, OBEN + 4)
    else:
        txt = ORT_NAME + " " + wetter_text(code)
        oled.text(txt[:16], 0, 24)
    oled.show()

if oled:
    bild_logo()

wlan_verbinden(ap_erlaubt=False)
requests = modul_laden("requests")

def wetter_holen():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f"
           "&current=temperature_2m,weather_code" % ORT)
    r = requests.get(url)
    d = r.json()["current"]
    r.close()
    return d["temperature_2m"], d["weather_code"]

def temperatur_farbe(grad):                     # -5 Grad blau ... 10 gruen ... 25 rot
    g = max(-5, min(25, grad))
    return hsv(240 - (g + 5) * 8)

temp, code, geholt = None, 0, None
t = 0
zeigt_wetter, umschalten = False, time.ticks_add(time.ticks_ms(), WECHSEL_MS)
while True:
    if oled and temp is not None and time.ticks_diff(time.ticks_ms(), umschalten) >= 0:
        zeigt_wetter = not zeigt_wetter
        bild_wetter(temp, code) if zeigt_wetter else bild_logo()
        umschalten = time.ticks_add(time.ticks_ms(), WECHSEL_MS)
    if geholt is None or time.ticks_diff(time.ticks_ms(), geholt) > 10 * 60 * 1000:   # alle 10 Minuten
        try:
            temp, code = wetter_holen()
            print("Temperatur %.1f Grad, Wetter-Code %d" % (temp, code))
        except Exception as e:
            print("Wetter:", e)
        geholt = time.ticks_ms()
    if temp is None:
        alle((40, 40, 40), 0.2)
    else:
        basis = temperatur_farbe(temp)
        out = [tuple(int(x * 0.5) for x in basis)] * N
        schnee = 71 <= code <= 77 or code in (85, 86)
        regen = 51 <= code <= 67 or 80 <= code <= 82 or code >= 95
        if schnee or regen:                     # Tropfen/Flocken fallen nach unten
            hoehe = (t % 40) / 40
            out = [(255, 255, 255) if schnee and abs(Y[i] - hoehe) < 0.07 else
                   (0, 80, 255) if regen and abs(Y[i] - hoehe) < 0.07 else out[i] for i in range(N)]
        zeige(out, 0.35)
    t += 1
    time.sleep_ms(50)
