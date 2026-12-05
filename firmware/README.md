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
- **Partner-Logo (optional):** Liegt eine `partner.py` auf dem Pico (Aufbau wie `logo.py`: `W`, `H`, `DATA`, dazu `TEXT`,
  z. B. `"loves"`), wechselt das Ruhebild: krankikom-Logo (4 s) → `TEXT` groß (1,5 s) → Partner-Logo (4 s). Fremde Logos
  nicht ins Repo legen (`partner.py` steht in `.gitignore`), nur auf den jeweiligen Pico kopieren.
- Anderes Display als die Revision vorsieht (z. B. 128×64 am Prototyp)? In `config.py` `OLED_H = 64` eintragen.

## Hardware-Revision

In `config.py` steht `HW_REV`. Die Revision ist auf die Platine gedruckt.

- `"1.1"`: Kit-Platine (Standard). Display 128×64, Stromquellen-Erkennung korrigiert.
- `"1.0"`: Prototyp. Display 128×32, Schalter SW3 vertauscht verdrahtet.

Wer einen Prototyp hat, ändert nur diese eine Zeile, alles andere stellt sich automatisch ein.
Die Wokwi-Simulation entspricht Rev 1.0, dort also `HW_REV = "1.0"` setzen und `config.py` und `logo.py` mit ins Projekt legen.

**Noch offen:** Die Rev-1.1-Werte sind aus dem Schaltplan abgeleitet und noch nicht am echten Board geprüft.
Siehe Aufgabenliste in `../CLAUDE.md`.

## Viele Picos auf einmal bespielen (fürs Event)

Das Skript `tools/flash_picos.py` macht alles in einem Rutsch: MicroPython aufspielen (falls nötig), die vier Dateien
kopieren, per Prüfsumme kontrollieren, neu starten. Danach einfach den nächsten Pico einstecken.

**Vorbereitung (einmal, mit Internet):**

```
pip install mpremote
python3 tools/flash_picos.py --board pico2w      # lädt MicroPython vorab in tools/.cache/, dann Strg+C
```

**Picos nach Typ sortieren.** Pico 2 und Pico 2 W brauchen unterschiedliches MicroPython, und das Skript kann sie nicht
sicher auseinanderhalten. Der **Pico 2 W** hat einen silbernen Blechdeckel (Funkchip) und „Pico 2 W“ aufgedruckt.
Pro Stapel ein Durchgang:

```
python3 tools/flash_picos.py --board pico2w      # alle Pico 2 W
python3 tools/flash_picos.py --board pico2       # alle Pico 2 ohne W
```

Bei `--board pico2w` prüft das Skript, ob der Funkchip antwortet, und meldet einen Fehler, wenn ein Pico ohne W dazwischen war.

**Nachbauten wie der Waveshare RP2350-Plus:** Die Kit-Firmware läuft darauf, WLAN aber nicht (Funkchip an anderen Pins).
Das Skript erkennt solche Boards am größeren RP2350B-Chip, gibt nur eine Warnung aus und vermerkt „kein WLAN“ im Protokoll.
Ab Werk läuft auf diesen Boards ein anderes Programm. Das Skript schickt es von selbst in den BOOTSEL-Modus.
Klappt das nicht: Pico abziehen, BOOTSEL gedrückt halten und wieder einstecken.

**Ablauf pro Pico:** einstecken → warten bis „FERTIG“ → abziehen. Neue Picos erscheinen von selbst als Laufwerk „RP2350“,
BOOTSEL drücken ist nicht nötig. Ein Pico braucht etwa 20–40 Sekunden.

| Option | Wirkung |
|---|---|
| `--rev 1.0` | `HW_REV` für Prototypen (Standard `1.1`) |
| `--oled-h 64` | Display-Höhe fest eintragen |
| `--clean` | vorher alle Dateien löschen, auch gespeicherte Einstellungen |
| `--no-update` | vorhandenes MicroPython nie ersetzen |
| `--once` | nur einen Pico, dann Ende |

Jeder Pico landet mit seiner ID und seinem Namen (`herz-XXXX`, die letzten 4 Stellen der ID) in `tools/flash-log.csv`.
Der Name ist später für WLAN gedacht.

**Hinweis:** Ein Wechsel zwischen `pico2` und `pico2w` legt das Dateisystem auf dem Pico neu an. Gespeicherte Einstellungen sind dann weg.
