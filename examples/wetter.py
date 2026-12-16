# Beispiel 4: Wetter-Herz - Daten aus dem Internet holen (open-meteo.com, kostenlos, ohne Anmeldung)
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/wetter.py
#
# Die Farbe zeigt die Temperatur: blau = kalt, gruen = mild, rot = warm.
# Bei Regen fallen blaue Tropfen, bei Schnee weisse Flocken von oben nach unten.
import json, time, random
from herz_basis import *

ORT = (51.43, 6.76)                             # Breite, Laenge - hier Duisburg. Eigenen Ort eintragen!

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
while True:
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
