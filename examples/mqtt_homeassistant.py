# Beispiel 2: Das Herz in Home Assistant (MQTT mit automatischer Erkennung)
#
# Voraussetzung: Home Assistant mit MQTT-Integration und Broker (z. B. Mosquitto-Add-on).
# In secrets.py MQTT_BROKER (und ggf. MQTT_USER / MQTT_PASSWORT) eintragen.
#
# Starten:   mpremote cp examples/herz_basis.py secrets.py :   (einmal)
#            mpremote run examples/mqtt_homeassistant.py
#
# Das Herz erscheint dann von selbst in Home Assistant als Licht "Leuchtendes Herz herz-XXXX":
# an/aus, Helligkeit, Farbe und Effekte. Taste SW2 meldet sich als Ereignis "gedrueckt" -
# damit kannst du in Home Assistant eine Automation ausloesen (z. B. Licht im Flur an).
import json, math, random, time
from herz_basis import *

ip = wlan_verbinden(ap_erlaubt=False)
umqtt = modul_laden("umqtt.simple", "umqtt.simple")
from umqtt.simple import MQTTClient

ID = name()
BASIS = "weihnachtsherz/" + ID
GERAET = {"ids": [ID], "name": "Leuchtendes Herz " + ID, "mf": "krankikom Weihnachtsloeten 2026",
          "mdl": "LED-Herz Rev " + config.HW_REV}

zustand = {"state": "ON", "brightness": 80, "color": {"r": 255, "g": 40, "b": 0}, "effect": "Regenbogen"}


# ---------- Effekte ----------
def rgb():
    c = zustand["color"]
    return (c["r"], c["g"], c["b"])

EFFEKTE = {
    "Farbe":      lambda t: [rgb()] * N,
    "Regenbogen": lambda t: [hsv(t * 2 + i * 18) for i in range(N)],
    "Atmen":      lambda t: [tuple(x * (0.55 + 0.45 * math.sin(t / 25)) for x in rgb())] * N,
    "Kerzen":     lambda t: [(255, 90 + random.getrandbits(5), 10) if random.random() < 0.9 else (180, 50, 0) for _ in range(N)],
    "Funkeln":    lambda t: [(255, 255, 255) if random.random() < 0.08 else (20, 10, 0) for _ in range(N)],
}


# ---------- MQTT ----------
def melde_stand(c):
    s = dict(zustand)
    s["color_mode"] = "rgb"
    c.publish(BASIS + "/state", json.dumps(s), retain=True)

def befehl(topic, msg):
    try:
        b = json.loads(msg)
    except ValueError:
        return
    for k in ("state", "brightness", "color", "effect"):
        if k in b:
            zustand[k] = b[k]
    if zustand["effect"] not in EFFEKTE:
        zustand["effect"] = "Farbe"
    if "color" in b and "effect" not in b:     # Farbe gewaehlt -> Effekt "Farbe"
        zustand["effect"] = "Farbe"
    melde_stand(client)

def verbinden():
    c = MQTTClient(ID, geheim("MQTT_BROKER"), port=geheim("MQTT_PORT", 1883),
                   user=geheim("MQTT_USER") or None, password=geheim("MQTT_PASSWORT") or None, keepalive=60)
    c.set_last_will(BASIS + "/status", "offline", retain=True)
    c.set_callback(befehl)
    c.connect()
    # Home Assistant MQTT-Discovery: Licht ...
    licht = {"name": None, "uniq_id": ID + "_licht", "schema": "json",
             "cmd_t": BASIS + "/set", "stat_t": BASIS + "/state", "avty_t": BASIS + "/status",
             "brightness": True, "supported_color_modes": ["rgb"],
             "effect": True, "effect_list": list(EFFEKTE), "dev": GERAET}
    c.publish("homeassistant/light/%s/config" % ID, json.dumps(licht), retain=True)
    # ... und Taste SW2 als Ereignis
    taste = {"name": "Taste 2", "uniq_id": ID + "_taste2", "stat_t": BASIS + "/taste2",
             "event_types": ["gedrueckt"], "avty_t": BASIS + "/status", "dev": GERAET}
    c.publish("homeassistant/event/%s_taste2/config" % ID, json.dumps(taste), retain=True)
    c.publish(BASIS + "/status", "online", retain=True)
    c.subscribe(BASIS + "/set")
    melde_stand(c)
    print("MQTT verbunden mit", geheim("MQTT_BROKER"), "- Geraet", ID)
    return c


client = verbinden()
t, vorher, letzter_ping = 0, 1, time.ticks_ms()
while True:
    try:
        client.check_msg()                      # neue Befehle abholen (wartet nicht)
        if time.ticks_diff(time.ticks_ms(), letzter_ping) > 30000:
            client.ping()
            letzter_ping = time.ticks_ms()
        jetzt = taste2.value()
        if vorher == 1 and jetzt == 0:
            client.publish(BASIS + "/taste2", json.dumps({"event_type": "gedrueckt"}))
        vorher = jetzt
    except OSError as e:                        # Verbindung weg -> neu verbinden
        print("MQTT-Fehler:", e, "- verbinde neu")
        time.sleep(2)
        try:
            client = verbinden()
        except OSError:
            pass
    if zustand["state"] == "ON":
        zeige(EFFEKTE[zustand["effect"]](t), zustand["brightness"] / 255)
    else:
        alle((0, 0, 0))
    t += 1
    time.sleep_ms(20)
