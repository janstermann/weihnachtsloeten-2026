# Beispiel 3: Countdown bis Heiligabend (Uhrzeit aus dem Internet per NTP)
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/adventskalender.py
#
# Fuer jeden Tag bis Heiligabend brennt eine "Kerze" (max. 20). An Heiligabend und
# am 1. und 2. Weihnachtstag laeuft ein Regenbogen. Taste SW1 zeigt kurz die Tage als Lauflicht.
import ntptime, time, random
from herz_basis import *

wlan_verbinden(ap_erlaubt=False)

def uhr_stellen():
    for _ in range(5):
        try:
            ntptime.settime()                  # Pico-Uhr auf UTC stellen
            return True
        except Exception as e:
            print("NTP:", e)
            time.sleep(2)
    return False

def tage_bis_heiligabend():
    jahr, monat, tag = time.localtime(time.time() + 3600)[:3]   # +1 h = Winterzeit in Deutschland
    if monat == 12 and tag >= 24:
        return 0 if tag <= 26 else None
    heute = time.mktime((jahr, monat, tag, 0, 0, 0, 0, 0))
    ziel = time.mktime((jahr, 12, 24, 0, 0, 0, 0, 0))
    return (ziel - heute) // 86400

uhr_stellen()
t, gestellt = 0, time.time()
while True:
    if time.time() - gestellt > 6 * 3600:      # alle 6 Stunden neu stellen
        uhr_stellen()
        gestellt = time.time()
    tage = tage_bis_heiligabend()
    if tage == 0:
        zeige([hsv(t * 2 + i * 18) for i in range(N)], 0.4)
    elif tage is None:
        alle((40, 10, 0), 0.2)                  # nach Weihnachten: sanftes Gluehen
    else:
        if taste1.value() == 0:                 # SW1: Tage nacheinander aufleuchten lassen
            for k in range(min(tage, N)):
                zeige([(255, 200, 80) if i <= k else (0, 0, 0) for i in range(N)], 0.4)
                time.sleep_ms(120)
            time.sleep(1)
        kerzen = min(tage, N)
        zeige([(255, 80 + random.getrandbits(6), 8) if i < kerzen else (0, 6, 0) for i in range(N)], 0.35)
    t += 1
    time.sleep_ms(60)
