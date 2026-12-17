# Weihnachtslöten 2026 – Das leuchtende Herz ❤️

Lötbausatz von **krankikom** für unser Weihnachtslöten: ein Herz aus Platine mit 20 bunten LEDs, einem Raspberry Pi Pico 2 (W)
und MicroPython-Firmware mit 14 Lichteffekten.

| Vorderseite | Rückseite |
|---|---|
| ![Vorderseite](docs/img/herz-vorne.jpg) | ![Rückseite](docs/img/herz-hinten.jpg) |

## Was ist wo?

- **Aufbauanleitung:** [`docs/index.html`](docs/index.html) – Schritt für Schritt, mit Löt-Grundlagen und Sicherheitstipps
- **Firmware:** [`firmware/`](firmware/) – MicroPython für den Pico
- **WLAN-Beispiele:** [`examples/`](examples/) – Web-App fürs Handy, Home Assistant per MQTT, Adventskalender, Wetter-Herz (Pico 2 W)
- **Hardware:** [`hardware/`](hardware/) – KiCad-Projekt (Rev 1.1), Fertigungsdaten, Einkaufslisten

## Firmware aufspielen (Kurzfassung)

1. Pico mit gedrückter **BOOTSEL**-Taste per USB anschließen und die MicroPython-UF2-Datei für den Pico 2 W
   (oder Pico 2) von micropython.org auf das Laufwerk ziehen.
2. Mit [Thonny](https://thonny.org) oder `mpremote` die Dateien aus `firmware/` auf den Pico kopieren:
   ```
   mpremote cp firmware/main.py firmware/config.py firmware/ssd1306.py firmware/logo.py :
   mpremote reset
   ```

## Weiter basteln

Eigene Effekte, Steuerung per Browser, Home Assistant über MQTT … – Ideen und offene Baustellen stehen in [`CLAUDE.md`](CLAUDE.md).
Die Datei ist auch eine gute Startlektüre für deinen KI-Assistenten.

## Mitmachen

Eigene Effekte, Beispiele oder Verbesserungen sind willkommen – per Pull Request. Wie das geht, steht in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Lizenz

Code (`firmware/`): MIT, siehe [`LICENSE`](LICENSE). Hardware und Doku: CC BY-SA 4.0, siehe [`LICENSE-HARDWARE-DOCS.md`](LICENSE-HARDWARE-DOCS.md).

---
handmade with ❤ by krankikom
