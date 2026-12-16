# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Weihnachtslöten 2026 – „Das leuchtende Herz“.** Kontext für Claude (und andere KI-Assistenten), die an diesem Repo arbeiten. Menschen lesen besser zuerst die README.md.

## Was ist das?

Ein Lötbausatz von **krankikom** für das jährliche Weihnachtslöten (Mitarbeitende, Freunde, Familie; 50 Kits, Einsteiger, viele Kinder).
Herzförmige Platine (ca. 152 × 162 mm, schwarz, ENIG-Gold-Logo) mit **20 bedrahteten adressierbaren RGB-LEDs (WS2812D-F8)**, gesteuert von einem
**Raspberry Pi Pico 2 / Pico 2 W (RP2350)** in **MicroPython**. Optional: 0,96"-OLED, Mikrofon, I2S-Verstärker, Piezo, Erweiterungsleiste.

Ziel dieses Repos: die Kit-Firmware pflegen **und** ein „Dev-Kit“ bieten, das Lust auf mehr macht – eigene Effekte, Web-Steuerung, Home Assistant.
Zielgruppe der Doku: Bastler*innen ohne Embedded-Erfahrung. Sprache der Doku und Kommentare: **Deutsch**, einfach und freundlich.

## Repo-Struktur

```
firmware/        MicroPython-Firmware (läuft auf dem Pico)
  main.py        Kit-Firmware (Effekte, Bedienung, Hauptschleife)
  config.py      HW_REV ("1.1" Kit / "1.0" Prototyp), Pins, Grenzwerte – revisionsabhängige Werte werden dort abgeleitet
  ssd1306.py     minimaler OLED-Treiber (mit flip-Option, show_part für Teil-Updates)
  logo.py        krankikom-Logo als Bitmap (generiert von tools/logo_aus_kicad.py, nicht von Hand ändern)
  wokwi/         Simulation (wokwi.com) – Stand Rev 1.0
hardware/        KiCad 10 Projekt Rev 1.1 (Schaltplan, Layout, eigene Footprints), Fertigungsdaten, Einkaufslisten
tools/           Hilfsskripte für den Computer (nicht auf den Pico), z. B. Logo aus KiCad erzeugen
docs/            Aufbauanleitung als statische Website (index.html) – kann per GitHub Pages veröffentlicht werden
```

## Befehle

Es gibt keinen Build, keine Tests und keinen Linter. `firmware/*.py` importiert `machine`, `neopixel` usw. und läuft nur auf dem Pico
(oder in der Wokwi-Simulation), nicht unter CPython.

```
python3 -m py_compile firmware/*.py tools/*.py                      # Syntax prüfen (einzige lokale Prüfung)
mpremote connect auto run firmware/main.py                          # einmal ausführen, ohne zu kopieren (config.py etc. müssen schon drauf sein)
mpremote cp firmware/main.py firmware/config.py firmware/ssd1306.py firmware/logo.py : && mpremote reset
python3 tools/flash_picos.py --board pico2w [--rev 1.0] [--oled-h 64] [--once] [--clean]   # Massen-Flashen fürs Event
python3 tools/logo_aus_kicad.py [breite]                            # firmware/logo.py aus B.SilkS im .kicad_pcb neu erzeugen
```

## Kopplungen, die man leicht übersieht

- **Dateiliste auf dem Pico** steht an drei Stellen: `FILES` in `tools/flash_picos.py`, der `mpremote cp`-Befehl in `README.md`
  und die Tabelle in `firmware/README.md`. Neue Firmware-Dateien (z. B. beim Aufteilen von `main.py`, Aufgabe 2) überall eintragen.
- `flash_picos.py` schreibt `HW_REV` und `OLED_H` per Regex in eine Kopie von `config.py` (`^HW_REV = "…"`, `^OLED_H = …`).
  Diese Zeilen-Formate in `config.py` nicht ändern.
- `main.py` holt alles per `from config import *` – Konstanten aus `config.py` sind dort globale Namen.
- **Effekt-Schnittstelle:** `fx_name(t)` bekommt den Frame-Zähler `t` (+1 alle 20 ms) und liefert eine Liste mit `N` RGB-Tupeln
  (0–255, Floats ok). Helligkeit, USB-Limit und Farbdrehung macht `show()` danach – Effekte rechnen immer mit voller Helligkeit.
  Registrieren durch Eintrag in `EFFECTS` (Name, Funktion); der Name erscheint auf dem OLED.
- `state.txt` speichert Effekt und Farbdrehung **per Index** in `EFFECTS`. Effekte umsortieren oder dazwischen einfügen verschiebt
  gespeicherte Einstellungen auf den Picos – neue Effekte möglichst hinten anhängen.

## Hardware (Rev 1.1 – die Version in den Kits)

| Funktion | GPIO | Details |
|---|---|---|
| LED-Daten | **GP0** | über 74HCT125 (U2) auf 5 V gehoben, dann R1 330 Ω → D1 DIN. Kette D1 → D20, `neopixel`, N = 20 |
| SDA / SCL (I2C0) | **GP4 / GP5** | OLED an J1 (Pin1 GND, 2 3V3, 3 SCL, 4 SDA), Adresse 0x3C |
| Taster SW1 „Modus“ | **GP15** | gegen GND, interner Pull-up |
| Taster SW2 | **GP14** | gegen GND, interner Pull-up |
| Piezo / Buzzer | **GP16** | PWM, über R2 100 Ω an BZ1 (passiver Piezo, optional) |
| Stromquelle erkennen | **GP22** (PWR_DET) | SW3 Pol B, interner Pull-up. **Rev 1.1:** LOW = Netzteil (DC), HIGH = USB → `USB_IS_LOW = False`. Rev 1.0 (Prototyp) war vertauscht. |
| Mikrofon | **GP26 / ADC0** | Analog-Modul (z. B. MAX4466) an J2 (3V3, GND, OUT) |
| I2S → MAX98357A (J3) | **GP18 BCLK, GP19 LRCLK, GP20 DIN** | J3: LRC, BCK, DIN, GAIN (offen), SD, GND, VIN(5V). SD per R3 1 MΩ an +5V |
| Erweiterung J6 (frei) | **GP1, GP2, GP3, GP6, GP7, GP27/ADC1, GP28/ADC2** | J6-Pins: 5V, 3V3, GND, GP1, GP2, GP3, GP6, GP7, GP27, GP28 |
| LED OUT (J4) | – | 5V, Daten-Ausgang von D20, GND → weitere WS2812 anhängen |

**Stromversorgung:** USB (VBUS) oder Hohlbuchse 5 V (J5 → PTC F1 1,6 A → SW3). SW3 „Quelle“ wählt, D21 (1N5817) speist VSYS.
Im **USB-Betrieb** begrenzt die Firmware die Helligkeit (`USB_LIMIT = 0.35`, ca. 450 mA) – nicht entfernen, viele USB-Ports liefern nur 500 mA.
Mit Netzteil volle Helligkeit (20 LEDs × max. 60 mA ≈ 1,2 A).

**LED-Geometrie:** `POS` in `main.py` enthält die echten Koordinaten (mm, aus dem Layout) von D1–D20, daraus werden `X`, `Y`, `R`, `A`
(links/rechts, oben/Spitze, Radius, Winkel) berechnet. Neue Effekte sollen diese Geometrie nutzen, nicht den Index.

## Firmware-Stand und Eigenheiten

- `main.py` ist eine einzige Datei: Hardware-Init, Audio, 14 Effekte (`EFFECTS`-Liste), Bedienung, Hauptschleife (20 ms / Frame).
- Bedienung: SW1 kurz = nächster Effekt, SW1 lang = Show-Modus (Wechsel alle 20 s); SW2 kurz = Helligkeit (4 Stufen `LEVELS`),
  SW2 lang = Farbe drehen (Hue-Rotation pro Effekt, kurzer Piep = Originalfarbe).
- Zustand wird in `state.txt` im Flash gespeichert (Effekt, Show, Farben, Helligkeit). **Flash-Schreiben sperrt kurz die Interrupts** –
  nicht in jedem Frame speichern, nur bei Benutzeraktionen.
- **Audio/I2S:** I2S läuft nur während ein Ton spielt (`audio_on`/`audio_off`). Dauerhaft aktives I2S knackt, weil Flash-Zugriffe und
  `np.write()` den Puffer leerlaufen lassen. Pins 18–20 im Ruhezustand fest auf LOW. `VOLUME` klein halten (der Verstärker ist laut).
- **OLED:** sitzt auf der Platine „kopfüber“ → `OLED_FLIP = True`. Treiber unterstützt 128×32 und 128×64 (`0xDA` wird passend gesetzt).
  Ein volles `oled.show()` dauert ~23 ms (1 KB über I2C) – nie in jedem Frame, laufende Animationen nur per `show_part()`.
- Mikrofon: `MIC_GATE` (Rauschschwelle) und `MIC_FULL` (Vollausschlag) sind empirisch eingestellt.
- **Pico-Nachbauten:** In den Kits stecken auch **Waveshare RP2350-Plus** (RP2350B, 16 MB, Funkchip an anderen Pins). Kit-Firmware läuft,
  aber WLAN geht mit dem Standard-MicroPython `RPI_PICO2_W` dort nicht („Failed to start CYW43“). Ab Werk läuft darauf ein C-Demo
  (USB `2e8a:0009`), das Flash-Skript schickt es per 1200-Baud-Trick in den BOOTSEL-Modus. Für Aufgabe 3 klären.
- **RP2350 Rev. A2, Erratum E9:** Interne **Pull-downs** sind unzuverlässig (offener Pin bleibt bei ~2 V hängen und liest HIGH).
  Firmware nutzt nur Pull-ups – so lassen. Für Erweiterungen an J6 externe Pull-downs (z. B. 10 kΩ) verwenden.
  Original-Pico-2-W in den Kits haben A2 (gemessen 2026-12-05).
- Alle Extras sind optional – die Firmware muss ohne Display, Mikro, Verstärker und ohne WLAN-Chip (Pico 2 ohne W) fehlerfrei laufen.

## Offene Aufgaben (Priorität von oben nach unten)

### 1. Rev 1.1 anpassen (vor dem Event, muss auf allen 50 Picos laufen)
- [ ] `USB_IS_LOW`: Rev 1.0 hatte SW3 falsch verdrahtet (`USB_IS_LOW = True`). In Rev 1.1 ist das korrigiert → `USB_IS_LOW = False`.
      **Am echten Rev-1.1-Board prüfen** (Schalter auf USB/DC, `pwr_det.value()` ausgeben).
      2026-12-05 (Board im Herz, SW3 auf USB): GP22 mit Pull-up HIGH, mit Pull-down LOW → Pin offen, wie erwartet (USB = HIGH ✓).
      **Noch offen:** Stellung Netzteil mit 5-V-Netzteil – dort muss SW3 GP22 auf GND ziehen (LOW). Erst das bestätigt `False` sicher.
- [ ] OLED ist jetzt **128×64** (0,96", SSD1315, kompatibel zu SSD1306) statt 128×32. Layout fertig (Logo + Herz, Status 3 s,
      nur in Simulation getestet) → **am echten Display prüfen** (Flip, Kontrast, Lesbarkeit).
- [x] Hardware-Revision als Konstante (`HW_REV = "1.1"`) in eine `config.py`, damit Rev 1.0 (Prototypen) weiter funktioniert.
      `USB_IS_LOW` und `OLED_H` hängen davon ab (Tabelle `_REVS`).
- [x] Skript zum **Massen-Flashen** der Picos fürs Event: `tools/flash_picos.py` (MicroPython v1.29.0 fest, Dateien per `mpremote`,
      SHA-256-Prüfung, WLAN-Check bei `--board pico2w`, Protokoll `tools/flash-log.csv`). Anleitung in `firmware/README.md`.
      Pico 2 vs. 2 W ist per Software nicht unterscheidbar → vorher nach Typ sortieren. Build-Wechsel formatiert das Dateisystem.

### 2. Struktur fürs Basteln
- [ ] `main.py` aufteilen: `config.py` (Pins, Grenzen – erledigt), `hw.py` (Init, optionale Module), `effects.py` (Registry), `audio.py`, `ui.py`, `main.py` (Loop).
- [ ] **Eigene Effekte ohne Kernel-Änderung:** z. B. `effects_user.py` oder Ordner `effects/`, der automatisch geladen wird. Eine Effekt-Funktion bekommt `t`
      (und Geometrie) und liefert 20 RGB-Tupel – diese Schnittstelle beibehalten.
- [ ] Doku „Deinen ersten Effekt schreiben“ (Schritt für Schritt mit Thonny und mit `mpremote`).

### 3. WLAN-Features (nur Pico 2 W, sauber abschaltbar)
- [ ] Auf `uasyncio` umstellen, LED-Takt ~50 fps beibehalten, Tasten weiter reaktionsschnell.
- [ ] WLAN-Zugang über `secrets.py` (**in .gitignore**), Fallback: Access-Point-Modus mit Einrichtungsseite. Hostname/mDNS z. B. `herz-XXXX`.
- [ ] **Web-App** auf dem Pico: Effekt wählen, Helligkeit, Farbe (Hue), Show-Modus, Status; schlankes HTML/JS aus dem Flash. Kleine REST-API
      (`GET /api/state`, `POST /api/state`, `GET /api/effects`). Möglichst ohne große Abhängigkeiten (Microdot ist ok, liegt dann im Repo).
- [ ] **MQTT + Home Assistant:** MQTT-Discovery als `light` (JSON-Schema) mit Effektliste, Helligkeit, Farbe; Verfügbarkeit (LWT); Tastendrücke als Events.
      Broker/Zugang in `secrets.py`.
- [ ] Ideen für später: Uhrzeit per NTP + Adventskalender-Modus, „Claude-Usage-Stats“ oder andere Web-APIs anzeigen, mehrere Herzen synchronisieren.

### 4. Repo-Pflege
- [ ] `README.md` mit Foto, Kurzanleitung „Firmware aufspielen“, Links zu Aufbauanleitung (`docs/`) und Hardware.
- [x] Lizenzen: Code MIT (`LICENSE`), Hardware + Doku CC BY-SA 4.0 (`LICENSE-HARDWARE-DOCS.md`). Neue Code-Dateien ohne extra Header, gilt repo-weit.
- [x] Link in der Website (`id="github-link"`) eingetragen. Repo ist öffentlich: https://github.com/janstermann/weihnachtsloeten-2026
- [ ] Optional: GitHub Pages für `docs/` aktivieren (Website läuft bereits unter loeten.krankikom.de).
- [ ] Optional: GitHub Action, die alle `.py` mit `python -m py_compile` (bzw. `mpy-cross`) prüft.

## Arbeitsweise

- Testen am echten Board: Pico per USB, `mpremote connect auto run firmware/main.py` bzw. `mpremote cp … :` und `mpremote reset`.
  MicroPython-Firmware: offizielles UF2 für **RPI_PICO2_W** (bzw. RPI_PICO2 für Boards ohne WLAN).
- Kein Löten-Wissen voraussetzen, aber Elektronik korrekt beschreiben. Sicherheitsgrenzen (USB-Strom, 5-V-Netzteil) nie aufweichen.
- Hardware-Änderungen nur in `hardware/` und nur in Absprache – die Kits sind bestellt (bei JLCPCB, Rev 1.1).
- Sobald die Rev-1.1-Platinen da sind, baut Jan selbst eines auf: dabei Firmware (Aufgabe 1) und Aufbauanleitung (`docs/`) am echten Board abgleichen.
