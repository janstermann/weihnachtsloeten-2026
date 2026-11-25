# Einstellungen fuer das leuchtende Herz
# Hier stehen alle Werte, die zur Platine gehoeren. Effekte und Bedienung stehen in main.py.

# ---------- Hardware-Revision ----------
# "1.1" = Kit-Platine (Weihnachtsloeten 2026)
# "1.0" = Prototyp
# Die Revision steht auf der Platine neben dem Logo.
HW_REV = "1.1"

# Was sich zwischen den Revisionen unterscheidet:
#   usb_is_low: Pegel an GP22 (PWR_DET), wenn der Schalter SW3 auf USB steht.
#               Rev 1.0 ist verdreht verdrahtet (LOW = USB), Rev 1.1 korrigiert (HIGH = USB).
#   oled_h:     Hoehe des Displays in Pixeln (Rev 1.0: 0,91" 128x32, Rev 1.1: 0,96" 128x64)
_REVS = {
    "1.0": {"usb_is_low": True,  "oled_h": 32},
    "1.1": {"usb_is_low": False, "oled_h": 64},
}
if HW_REV not in _REVS:
    print("config.py: unbekannte HW_REV", HW_REV, "- nehme 1.1")
    HW_REV = "1.1"
_rev = _REVS[HW_REV]

USB_IS_LOW = _rev["usb_is_low"]

# ---------- Pins (GPIO-Nummern) ----------
LED_PIN = 0                     # Daten zu D1 (ueber 74HCT125 auf 5 V gehoben)
N = 20                          # Anzahl LEDs (D1..D20)
BTN1_PIN = 15                   # SW1 "Modus", gegen GND
BTN2_PIN = 14                   # SW2 "Helligkeit/Farbe", gegen GND
BUZZER_PIN = 16                 # passiver Piezo (optional)
PWR_DET_PIN = 22                # Stromquelle (Schalter SW3)
MIC_PIN = 26                    # Mikrofon-Modul an J2 (optional, ADC0)
I2C_SDA_PIN, I2C_SCL_PIN = 4, 5 # OLED an J1
I2S_BCLK_PIN, I2S_LRC_PIN, I2S_DIN_PIN = 18, 19, 20   # Verstaerker MAX98357A an J3

# ---------- Display (optional) ----------
OLED_W = 128
OLED_H = _rev["oled_h"]         # anderes Display? Hier fest 32 oder 64 eintragen
OLED_ADDR = 0x3C
OLED_FLIP = True                # Display sitzt kopfueber auf der Platine -> Bild um 180 Grad drehen

# ---------- Helligkeit und Strom ----------
LEVELS = (0.08, 0.2, 0.45, 1.0) # 4 Helligkeitsstufen (Taste SW2)
# Im USB-Betrieb maximal 35 % Helligkeit (ca. 450 mA). Viele USB-Ports liefern nur 500 mA,
# also bitte nicht erhoehen! Mit 5-V-Netzteil gibt es volle Helligkeit.
USB_LIMIT = 0.35

# ---------- Mikrofon und Ton (optional) ----------
MIC_GATE = 1500                 # Grundrauschen, das ignoriert wird
MIC_FULL = 28000                # Pegel fuer "alle LEDs an" (groesser = unempfindlicher)
VOLUME = 0.3                    # 0..1, der Verstaerker ist sehr laut
