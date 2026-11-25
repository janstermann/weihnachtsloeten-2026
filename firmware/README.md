# Firmware

MicroPython für Raspberry Pi Pico 2 / Pico 2 W (RP2350).

| Datei | Inhalt |
|---|---|
| `main.py` | Kit-Firmware: Effekte, Tasten, Helligkeit, Display, Ton |
| `config.py` | Einstellungen der Platine: Hardware-Revision (`HW_REV`), Pins, Helligkeitsgrenzen |
| `ssd1306.py` | kleiner Treiber für das OLED (optional) |
| `logo.py` | krankikom-Logo als Pixelbild fürs OLED (erzeugt mit `../tools/logo_aus_kicad.py`) |
| `wokwi/` | Simulation auf wokwi.com (Stand Prototyp) |

Auf den Pico gehören `main.py`, `config.py`, `ssd1306.py` und `logo.py`.

## Display

- **Ruhebild:** krankikom-Logo. Auf dem 128×64-Display schlägt darunter ein kleines Herz.
- **Zweifarbige Displays** (16 Zeilen gelb, Rest blau): Weil das Display kopfüber sitzt, ist der gelbe Streifen unten (`YELLOW_Y = 48`).
  Logo und Status-Text bleiben im blauen Teil, Herz und Stromquelle stehen im gelben Streifen.
- **Status:** Nach jedem Tastendruck stehen für 3 Sekunden (`STATUS_MS` in `main.py`) Effekt, Nummer, Show-Modus, Helligkeit,
  Farbe und Stromquelle da.
- Fürs Herz wird nur der kleine Bildausschnitt neu gesendet (`show_part`), das ganze Bild bräuchte ~23 ms und würde die LEDs ruckeln lassen.
- Das Logo stammt direkt aus dem KiCad-Layout (Rückseiten-Druck). Nach einer Logo-Änderung `python3 tools/logo_aus_kicad.py`
  ausführen, das erzeugt `logo.py` neu.
- Anderes Display als die Revision vorsieht (z. B. 128×64 am Prototyp)? In `config.py` `OLED_H = 64` eintragen.

## Hardware-Revision

In `config.py` steht `HW_REV`. Die Revision ist auf die Platine gedruckt.

- `"1.1"`: Kit-Platine (Standard). Display 128×64, Stromquellen-Erkennung korrigiert.
- `"1.0"`: Prototyp. Display 128×32, Schalter SW3 vertauscht verdrahtet.

Wer einen Prototyp hat, ändert nur diese eine Zeile, alles andere stellt sich automatisch ein.
Die Wokwi-Simulation entspricht Rev 1.0, dort also `HW_REV = "1.0"` setzen und `config.py` und `logo.py` mit ins Projekt legen.

**Noch offen:** Die Rev-1.1-Werte sind aus dem Schaltplan abgeleitet und noch nicht am echten Board geprüft.
Siehe Aufgabenliste in `../CLAUDE.md`.
