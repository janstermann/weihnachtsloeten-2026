# Gemeinsame Helfer fuer die WLAN-Beispiele
# Braucht config.py auf dem Pico (ist nach dem Flashen schon drauf) und fuer WLAN eine secrets.py.
import machine, neopixel, time, math, binascii
try:
    import network                              # gibt es nur beim Pico 2 W
except ImportError:
    network = None
from machine import Pin
import config

try:
    import secrets
except ImportError:
    secrets = None

N = config.N                                    # 20 LEDs, D1..D20
np = neopixel.NeoPixel(Pin(config.LED_PIN), N)
_pwr = Pin(config.PWR_DET_PIN, Pin.IN, Pin.PULL_UP)
taste1 = Pin(config.BTN1_PIN, Pin.IN, Pin.PULL_UP)   # gedrueckt = 0
taste2 = Pin(config.BTN2_PIN, Pin.IN, Pin.PULL_UP)

# LED-Positionen auf dem Herz in mm (aus dem Layout), wie in main.py
POS = [(186.7, 132.9), (164.1, 154.6), (141.6, 176.4), (119.0, 176.9), (96.4, 155.2),
       (73.7, 133.5), (82.1, 111.4), (104.4, 92.2), (127.5, 113.4), (150.2, 96.5),
       (110.2, 132.0), (132.3, 147.8), (154.7, 126.4), (177.2, 104.9), (187.1, 83.3),
       (165.1, 61.4), (142.1, 65.9), (118.4, 66.6), (95.2, 61.5), (73.2, 83.4)]
Y = [(p[1] - 60) / 118 for p in POS]            # 0 = oben, 1 = Herzspitze


def geheim(name, standard=""):
    """Wert aus secrets.py lesen (leer, wenn es die Datei oder den Eintrag nicht gibt)."""
    return getattr(secrets, name, standard) if secrets else standard


def usb():
    """True, wenn das Herz ueber USB laeuft (Schalter "Quelle")."""
    return (_pwr.value() == 0) == config.USB_IS_LOW


def zeige(farben, hell=0.3):
    """farben: Liste mit 20 Farben (r, g, b) von 0 bis 255. hell: 0..1.
    Ueber USB wird die Helligkeit automatisch begrenzt - bitte so lassen!"""
    if usb():
        hell = min(hell, config.USB_LIMIT)
    for i in range(N):
        r, g, b = farben[i]
        np[i] = (int(r * hell), int(g * hell), int(b * hell))
    np.write()


def alle(farbe, hell=0.3):
    zeige([farbe] * N, hell)


def hsv(h, s=1.0, v=1.0):
    """Farbton h (0..360 Grad) -> (r, g, b)."""
    h = (h % 360) / 60
    i = int(h)
    f = h - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))[i % 6]
    return (int(r * 255), int(g * 255), int(b * 255))


def name():
    """Name dieses Herzens, z. B. herz-3a4c (letzte 4 Stellen der Pico-ID, wie im Flash-Protokoll)."""
    return "herz-" + binascii.hexlify(machine.unique_id()).decode()[-4:]


def _schnell(w):
    """WLAN-Stromsparen aus: Sonst schlaeft der Funkchip zwischen den Paketen
    und jede Antwort braucht spuerbar laenger (die Web-App wirkt dann zaeh)."""
    try:
        w.config(pm=0xa11140)                   # = WLAN.PM_NONE
    except Exception:
        pass


def _ip(w):
    try:
        return w.ipconfig("addr4")[0]
    except Exception:
        return w.ifconfig()[0]


def wlan_verbinden(timeout=20, ap_erlaubt=True):
    """Mit dem WLAN aus secrets.py verbinden. Klappt das nicht, macht das Herz (wenn erlaubt)
    ein eigenes WLAN auf: Name herz-XXXX, Passwort aus secrets.py oder "weihnachten".
    Rueckgabe: IP-Adresse."""
    if network is None:
        raise RuntimeError("Dieses Beispiel braucht einen Pico 2 W (mit WLAN).")
    try:
        network.hostname(name())                # im Router als herz-XXXX sichtbar
    except Exception:
        pass
    ssid = geheim("WLAN_SSID")
    if ssid:
        w = network.WLAN(network.STA_IF)
        w.active(True)
        _schnell(w)
        w.connect(ssid, geheim("WLAN_PASSWORT"))
        print("Verbinde mit", ssid, "...")
        t0, k = time.ticks_ms(), 0
        while not w.isconnected() and time.ticks_diff(time.ticks_ms(), t0) < timeout * 1000:
            zeige([(0, 60, 255) if i == k % N else (0, 0, 0) for i in range(N)], 0.3)   # blaues Lauflicht
            k += 1
            time.sleep_ms(80)
        if w.isconnected():
            ip = _ip(w)
            print("WLAN ok:", ip, "- Name:", name())
            alle((0, 255, 0), 0.15)
            time.sleep_ms(400)
            return ip
        print("WLAN-Verbindung hat nicht geklappt.")
        w.active(False)
    if not ap_erlaubt:
        raise RuntimeError("kein WLAN - secrets.py pruefen")
    ap = network.WLAN(network.AP_IF)
    ap.config(essid=name(), password=geheim("AP_PASSWORT", "weihnachten"))
    ap.active(True)
    _schnell(ap)
    while not ap.active():
        time.sleep_ms(100)
    ip = _ip(ap)
    print("Eigenes WLAN:", name(), "Passwort:", geheim("AP_PASSWORT", "weihnachten"), "- Adresse: http://" + ip)
    alle((255, 120, 0), 0.15)
    time.sleep_ms(400)
    return ip


def modul_laden(modul, paket=None):
    """Bibliothek importieren, notfalls einmalig aus dem Internet nachladen (braucht WLAN)."""
    try:
        return __import__(modul)
    except ImportError:
        import mip
        print("Lade", paket or modul, "nach ...")
        mip.install(paket or modul)
        return __import__(modul)
