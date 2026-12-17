# WLAN-Beispiele

Kleine, eigenständige Programme, die zeigen, was mit dem **Pico 2 W** (mit WLAN) möglich ist.
Sie ersetzen die Kit-Firmware nicht, sondern laufen zum Ausprobieren neben ihr: Nach dem Abziehen
oder einem Reset startet wieder die normale Firmware.

> Nur für **Pico 2 W**. Der Pico 2 ohne W und Nachbauten mit RP2350B (z. B. Waveshare RP2350-Plus) haben kein nutzbares WLAN.

| Datei | Was es macht |
|---|---|
| `wlan_web.py` | **Web-App:** Das Herz per Handy steuern – Effekt, Farbe, Helligkeit. Mit **Effekt-Editor** (`/editor`): LEDs auf dem Herz anmalen, mehrere Bilder zu einer Animation verbinden, live aufs Herz schicken, speichern und als Python-Code für `main.py` exportieren. Ohne WLAN macht das Herz ein eigenes auf. |
| `mqtt_homeassistant.py` | **Home Assistant:** Das Herz erscheint automatisch als Licht (an/aus, Farbe, Helligkeit, Effekte), Taste SW2 als Ereignis für Automationen. |
| `adventskalender.py` | **Countdown bis Heiligabend:** Uhrzeit per Internet (NTP), pro Tag eine flackernde Kerze. |
| `wetter.py` | **Wetter-Herz:** Holt das aktuelle Wetter von open-meteo.com. Farbe = Temperatur, dazu fallen Regentropfen oder Schneeflocken. |
| `laufschrift.py` | **Laufschrift:** Großer Text läuft übers Display, das Herz leuchtet rot-gold im Herzschlag. Text per Handy änderbar (mit WLAN) oder oben in der Datei. Ä/Ö/Ü und ♥ gehen auch. |
| `herz_basis.py` | Gemeinsame Helfer: WLAN verbinden, LEDs anzeigen (mit USB-Strombegrenzung), Farben, Tasten. |
| `secrets_beispiel.py` | Vorlage für deine WLAN- und MQTT-Zugangsdaten. |

## So geht's

Du brauchst [`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html) (`pip install mpremote`)
oder [Thonny](https://thonny.org). Auf dem Pico ist die Kit-Firmware schon drauf (inkl. `config.py`).

1. `secrets_beispiel.py` als `secrets.py` speichern und dein WLAN eintragen.
   **`secrets.py` nie ins Repo hochladen** (steht in `.gitignore`).
2. Hilfsdatei und Zugangsdaten einmal auf den Pico kopieren:
   ```
   mpremote cp examples/herz_basis.py secrets.py :
   ```
3. Ein Beispiel starten – es läuft, solange der Pico am Rechner hängt:
   ```
   mpremote run examples/wlan_web.py
   ```
   Im Terminal steht dann z. B. `Oeffne im Browser: http://192.168.1.42`.

**Dauerhaft** statt der Kit-Firmware: das Beispiel als `main.py` auf den Pico kopieren
(`mpremote cp examples/wlan_web.py :main.py`). Zurück zur Kit-Firmware: `mpremote cp firmware/main.py :`.

Fehlt eine Bibliothek (`umqtt.simple`, `requests`), lädt das Beispiel sie beim ersten Start selbst aus dem Internet nach.

## Was die LEDs beim Start zeigen

- **Blaues Lauflicht:** verbindet sich mit dem WLAN
- **Kurz grün:** verbunden
- **Kurz orange:** kein WLAN gefunden, das Herz hat ein eigenes aufgemacht (`herz-XXXX`, Passwort `weihnachten`,
  Adresse `http://192.168.4.1`) – nur bei `wlan_web.py`

## Eigene Ideen

Alle Beispiele benutzen `zeige(farben, hell)` aus `herz_basis.py`: eine Liste mit 20 Farben `(r, g, b)`, eine pro LED (D1–D20).
`Y[i]` sagt, wie weit oben (0) oder unten an der Spitze (1) LED `i` sitzt – damit lassen sich Effekte bauen, die „fallen“ oder „steigen“.
Ideen: Anzeige für Pollen, Strompreis oder Sonnenaufgang, mehrere Herzen per MQTT synchron blinken lassen,
eine Benachrichtigung, wenn die Pizza kommt …

**Bitte die Helligkeitsgrenze im USB-Betrieb nicht ausbauen** – viele USB-Anschlüsse liefern nur 500 mA.

*Stand: Diese Beispiele sind in einer Simulation getestet, noch nicht alle am echten Herz. Rückmeldungen sind willkommen!*
