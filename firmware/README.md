# Firmware

MicroPython für Raspberry Pi Pico 2 / Pico 2 W (RP2350).

| Datei | Inhalt |
|---|---|
| `main.py` | Kit-Firmware: Effekte, Tasten, Helligkeit, Display, Ton |
| `config.py` | Einstellungen der Platine: Hardware-Revision (`HW_REV`), Pins, Helligkeitsgrenzen |
| `ssd1306.py` | kleiner Treiber für das OLED (optional) |
| `wokwi/` | Simulation auf wokwi.com (Stand Prototyp) |

Auf den Pico gehören `main.py`, `config.py` und `ssd1306.py`.

## Hardware-Revision

In `config.py` steht `HW_REV`. Die Revision ist auf die Platine gedruckt.

- `"1.1"`: Kit-Platine (Standard). Display 128×64, Stromquellen-Erkennung korrigiert.
- `"1.0"`: Prototyp. Display 128×32, Schalter SW3 vertauscht verdrahtet.

Wer einen Prototyp hat, ändert nur diese eine Zeile, alles andere stellt sich automatisch ein.
Die Wokwi-Simulation entspricht Rev 1.0, dort also `HW_REV = "1.0"` setzen.

**Noch offen:** Die Rev-1.1-Werte sind aus dem Schaltplan abgeleitet und noch nicht am echten Board geprüft.
Siehe Aufgabenliste in `../CLAUDE.md`.
