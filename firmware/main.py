# Weihnachtsloeten 2026 - Firmware (MicroPython, RP2350 / Pico 2)
# Pinbelegung und Hardware-Revision: siehe config.py
# Pinbelegung wie Platine: LED GP0 | SDA GP4 / SCL GP5 | SW1 GP15 / SW2 GP14
# Buzzer GP16 | PWR_DET GP22 | MIC GP26 | I2S GP18/19/20
#
# SW1 kurz  = naechster Effekt
# SW1 lang  = Show-Modus an/aus (Effekte wechseln alle 20 s)
# SW2 kurz  = Helligkeit (4 Stufen)
# SW2 lang  = Farbe drehen, solange gehalten (jeder Effekt merkt sich seine Farbe,
#             kurzer Piep = Originalfarbe erreicht)
import machine, neopixel, time, math, random, framebuf
from machine import Pin, I2C, PWM, ADC, I2S
from array import array
try:
    from config import *        # Pins, Hardware-Revision, Grenzwerte
except ImportError:
    print("config.py fehlt! Bitte config.py mit auf den Pico kopieren.")
    raise
print("Herz Rev", HW_REV)

np_ = neopixel.NeoPixel(Pin(LED_PIN), N)
btn1 = Pin(BTN1_PIN, Pin.IN, Pin.PULL_UP)
btn2 = Pin(BTN2_PIN, Pin.IN, Pin.PULL_UP)
pwr_det = Pin(PWR_DET_PIN, Pin.IN, Pin.PULL_UP)
def on_usb():                   # USB_IS_LOW haengt von der Platinen-Revision ab (config.py)
    return (pwr_det.value() == 0) == USB_IS_LOW
buzzer = PWM(Pin(BUZZER_PIN)); buzzer.duty_u16(0)
mic = ADC(MIC_PIN)

# ---------- Lautsprecher (MAX98357A an J3: BCLK GP18, LRC GP19, DIN GP20) ----------
RATE = 22050
# I2S laeuft nur waehrend ein Ton spielt. Dauerhaft an wuerde es knacken/kraechzen,
# weil Flash-Speichern und LED-Ausgabe kurz die Interrupts sperren und der
# Audio-Puffer dann leerlaeuft. Ohne Takt schaltet sich der MAX98357A selbst stumm.
audio = None
I2S_PINS = (I2S_BCLK_PIN, I2S_LRC_PIN, I2S_DIN_PIN)
for _p in I2S_PINS:
    Pin(_p, Pin.OUT, value=0)
def audio_on():
    global audio
    if audio: return True
    try:
        audio = I2S(0, sck=Pin(I2S_BCLK_PIN), ws=Pin(I2S_LRC_PIN), sd=Pin(I2S_DIN_PIN), mode=I2S.TX,
                    bits=16, format=I2S.STEREO, rate=RATE, ibuf=8000)
    except Exception as e:      # Lautsprecher-Modul ist optional
        print("Lautsprecher:", e)
        audio = None
    return audio is not None

def audio_off():
    global audio
    if audio:
        audio.write(bytearray(4 * RATE // 20))   # 50 ms Stille, damit nichts abreisst
        time.sleep_ms(250)                        # Puffer leer spielen lassen
        audio.deinit()
        audio = None
    for p in I2S_PINS:          # Takt- und Datenleitungen fest auf LOW, nicht offen lassen
        Pin(p, Pin.OUT, value=0)

def play(freq, ms):
    if not audio: return
    if freq == 0:               # Pause
        audio.write(bytearray(4 * (RATE * ms // 1000))); return
    n = max(2, int(RATE / freq))            # Samples fuer eine Schwingung
    amp = int(32767 * VOLUME)
    period = []
    for j in range(n):          # Stereo: gleicher Wert links und rechts
        v = int(amp * math.sin(2*math.pi*j/n))
        period.append(v); period.append(v)
    k = max(1, 400 // n)                    # einige Schwingungen am Stueck schreiben
    chunk = array("h", period * k)
    for _ in range(max(1, RATE * ms // 1000 // (n * k))):
        audio.write(chunk)
    audio.write(bytearray(1200))             # kurze Luecke zwischen den Toenen

JINGLE = ((659, 180), (659, 180), (659, 360), (659, 180), (659, 180), (659, 360),
          (659, 180), (784, 180), (523, 270), (587, 90), (659, 540))
def jingle():
    if not audio_on(): return
    try:
        for f, ms in JINGLE:
            play(f, ms)
    finally:
        audio_off()

try:
    import ssd1306
    i2c = I2C(0, sda=Pin(I2C_SDA_PIN), scl=Pin(I2C_SCL_PIN), freq=400000)
    oled = ssd1306.SSD1306_I2C(OLED_W, OLED_H, i2c, addr=OLED_ADDR, flip=OLED_FLIP)
except Exception as e:          # Display ist optional
    print("Display:", e)
    oled = None

# ---------- Geometrie: LED-Positionen auf dem Herz (mm, aus dem Layout) ----------
POS = [(186.7, 132.9), (164.1, 154.6), (141.6, 176.4), (119.0, 176.9), (96.4, 155.2),
       (73.7, 133.5), (82.1, 111.4), (104.4, 92.2), (127.5, 113.4), (150.2, 96.5),
       (110.2, 132.0), (132.3, 147.8), (154.7, 126.4), (177.2, 104.9), (187.1, 83.3),
       (165.1, 61.4), (142.1, 65.9), (118.4, 66.6), (95.2, 61.5), (73.2, 83.4)]
CX, CY = 130.0, 115.0
X = [(p[0] - CX) / 60 for p in POS]                 # -1 (links) .. +1 (rechts)
Y = [(p[1] - 60) / 118 for p in POS]                # 0 (oben) .. 1 (Herzspitze)
R = [math.sqrt((p[0]-CX)**2 + (p[1]-CY)**2) / 70 for p in POS]   # 0 Mitte .. ~1 Rand
A = [math.atan2(p[1]-CY, p[0]-CX) for p in POS]     # Winkel um die Mitte

# ---------- Farb-Helfer ----------
def wheel(p):
    p = int(p) % 255
    if p < 85:  return (255 - p*3, p*3, 0)
    if p < 170: p -= 85; return (0, 255 - p*3, p*3)
    p -= 170;  return (p*3, 0, 255 - p*3)

def scale(c, f):
    return (c[0]*f, c[1]*f, c[2]*f)

def mix(a, b, f):
    return (a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f, a[2] + (b[2]-a[2])*f)

buf = [(0, 0, 0)] * N           # Zustand fuer Effekte mit Nachleuchten
def fade(f):
    for i in range(N):
        buf[i] = scale(buf[i], f)

# ---------- Effekte: jede Funktion bekommt den Takt t und liefert 20 Farben ----------
def fx_regenbogen(t):
    return [wheel(t*3 + i*255//N) for i in range(N)]

def fx_welle(t):                # Regenbogen steigt von der Spitze nach oben
    return [wheel(t*4 + Y[i]*200) for i in range(N)]

def fx_komet(t):                # Komet mit Schweif entlang der Kette
    fade(0.75)
    buf[(t//3) % N] = (255, 140, 20)
    return buf

def fx_funkeln(t):
    return [(255, 255, 255) if random.random() < 0.08 else (0, 0, 30) for i in range(N)]

def fx_herzschlag(t):           # Doppelschlag "ba-bumm", laeuft von der Mitte nach aussen
    p = t % 60
    out = []
    for i in range(N):
        q = p - R[i]*8
        v = math.exp(-q*q/6) + 0.6*math.exp(-(q-12)**2/6)
        out.append((255*v, 0, 40*v))
    return out

def fx_krankikom(t):
    return [(230, 180, 40) if i < 10 else (40, 40, 40) for i in range(N)]

def fx_kerzen(t):               # warmes, unruhiges Kerzenlicht
    out = []
    for i in range(N):
        f = 0.55 + 0.45*random.random()
        out.append((255*f, 95*f*f, 12*f))
    for i in range(N):          # etwas glaetten, damit es nicht hektisch wirkt
        buf[i] = mix(buf[i], out[i], 0.35)
    return buf

flakes = [[random.random()*2-1, random.random(), 0.004 + random.random()*0.006] for _ in range(4)]
def fx_schnee(t):               # Flocken fallen von oben ueber das Herz
    out = []
    for f in flakes:
        f[1] += f[2]
        if f[1] > 1.2:
            f[0], f[1], f[2] = random.random()*2-1, -0.2, 0.004 + random.random()*0.006
    for i in range(N):
        v = 0
        for fx, fy, _ in flakes:
            d = math.sqrt(((X[i]-fx)*0.6)**2 + (Y[i]-fy)**2)
            v += max(0, 1 - d/0.16)
        v = min(1, v)
        out.append(mix((0, 4, 25), (255, 255, 255), v))
    return out

def fx_feuer(t):                # Glut unten, Flammen zuengeln nach oben
    out = []
    for i in range(N):
        h = Y[i]*1.1 * (0.6 + 0.4*random.random()) + 0.15*math.sin(t/7 + X[i]*3)
        h = max(0, min(1, h))
        out.append((255*h, 200*h*h*h, 30*h**6))
    for i in range(N):
        buf[i] = mix(buf[i], out[i], 0.4)
    return buf

def fx_radar(t):                # Lichtfinger kreist um die Mitte, Farbe wandert
    out = []
    w = t*0.07
    col = wheel(t)
    for i in range(N):
        d = (A[i] - w) % (2*math.pi) / (2*math.pi)
        out.append(scale(col, (1-d)**4))
    return out

KETTE = ((255, 0, 0), (0, 200, 0), (255, 150, 0), (0, 40, 255))
def fx_lichterkette(t):         # bunte Weihnachts-Lichterkette, sanft pulsierend
    out = []
    for i in range(N):
        v = 0.55 + 0.45*math.sin(t/15 + i*1.7)
        out.append(scale(KETTE[i % 4], v))
    return out

def fx_polarlicht(t):           # Gruen-tuerkis-violette Schleier wandern quer
    out = []
    for i in range(N):
        a = 0.5 + 0.5*math.sin(X[i]*2.5 + t/25)
        b = 0.5 + 0.5*math.sin(Y[i]*3.0 - t/37 + X[i])
        g = a*b
        out.append((90*(1-a)*b, 255*g, 120*b))
    return out

def fx_konfetti(t):             # bunte Punkte ploppen auf und verglimmen
    fade(0.93)
    if random.random() < 0.3:
        buf[random.randrange(N)] = wheel(random.randrange(255))
    return buf

mic_avg = 32768; mic_peak = 0
def fx_mikrofon(t):             # Pegelanzeige von der Spitze aufwaerts (Mikrofon-Modul J2)
    global mic_avg, mic_peak
    amp = 0
    for _ in range(40):
        v = mic.read_u16()
        mic_avg += (v - mic_avg) >> 6
        amp = max(amp, abs(v - mic_avg))
    mic_peak = max(amp, int(mic_peak*0.9))
    lvl = min(1, max(0, mic_peak - MIC_GATE) / MIC_FULL)
    out = []
    for i in range(N):
        h = 1 - Y[i]            # 0 an der Spitze, 1 oben
        if h <= lvl: out.append(mix((0, 255, 0), (255, 0, 0), h))
        else:        out.append((0, 0, 0))
    return out

EFFECTS = [("Regenbogen", fx_regenbogen), ("Welle", fx_welle), ("Komet", fx_komet),
           ("Funkeln", fx_funkeln), ("Herzschlag", fx_herzschlag), ("Kerzen", fx_kerzen),
           ("Schnee", fx_schnee), ("Feuer", fx_feuer), ("Radar", fx_radar),
           ("Lichterkette", fx_lichterkette), ("Polarlicht", fx_polarlicht),
           ("Konfetti", fx_konfetti), ("Krankikom", fx_krankikom), ("Mikrofon", fx_mikrofon)]

# ---------- Helligkeit, Anzeige, Bedienung ----------
mode, auto = 0, False
hues = [0] * len(EFFECTS)       # Farbverschiebung pro Effekt in Grad (0 = Original)
level = 2 if on_usb() else 3    # Start: USB Stufe 3/4, Netzteil volle Helligkeit

def load():                     # letzten Effekt merken (ueberlebt Ausschalten)
    global mode, auto, level
    try:
        parts = open("state.txt").read().split(",")
        mode, auto = int(parts[0]) % len(EFFECTS), parts[1] == "1"
        if len(parts) > 3:
            level = int(parts[3]) % len(LEVELS)
        for i, h in enumerate(parts[2].split(";")[:len(EFFECTS)]):
            hues[i] = int(h) % 360
    except Exception:
        pass

def save():
    try:
        open("state.txt", "w").write("%d,%d,%s,%d" % (mode, auto, ";".join(str(h) for h in hues), level))
    except Exception:
        pass

def beep(f=2000, ms=40):
    buzzer.freq(f); buzzer.duty_u16(20000); time.sleep_ms(ms); buzzer.duty_u16(0)

def brightness():
    b = LEVELS[level]
    if on_usb():
        b = min(b, USB_LIMIT)
    return b

HM = None; HM_for = None
def hue_matrix(deg):            # Farbdrehung um die Grauachse (Helligkeit bleibt etwa gleich)
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    k = (1 - c) / 3; q = s * 0.57735
    return ((c+k, k-q, k+q), (k+q, c+k, k-q), (k-q, k+q, c+k))

def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else int(v))

def show(cols):
    global HM, HM_for
    b = brightness()
    h = hues[mode]
    if h != HM_for:
        HM, HM_for = hue_matrix(h), h
    for i in range(N):
        r, g, bl = cols[i]
        if h:
            m = HM
            r, g, bl = (m[0][0]*r + m[0][1]*g + m[0][2]*bl,
                        m[1][0]*r + m[1][1]*g + m[1][2]*bl,
                        m[2][0]*r + m[2][1]*g + m[2][2]*bl)
        np_[i] = (clamp(r*b), clamp(g*b), clamp(bl*b))
    np_.write()

# ---------- Display: kurz den Status zeigen, sonst Logo und schlagendes Herz ----------
STATUS_MS = 3000                # so lange bleibt der Text nach einer Aenderung stehen
BIG = OLED_H >= 64              # 128x64: mehr Platz fuer Status und Herz
# Viele 0,96"-Displays sind zweifarbig: 16 Pixelzeilen gelb, der Rest blau. Weil das Display
# kopfueber sitzt, liegt der gelbe Streifen bei uns unten (y 48..63). Das Layout haelt sich
# an diese Grenze, auf einfarbigen Displays sieht es genauso aus.
YELLOW_Y = 48

def bitmap(rows):               # kleines Bild aus Text-Zeilen ("#" = Pixel an)
    fb = framebuf.FrameBuffer(bytearray(2 * len(rows)), 16, len(rows), framebuf.MONO_HLSB)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == "#": fb.pixel(x, y, 1)
    return fb

HEART_BIG = bitmap(("..###.....###..", ".#####...#####.", "###############",
                    "###############", "###############", "###############",
                    ".#############.", "..###########..", "...#########...",
                    "....#######....", ".....#####.....", "......###......",
                    ".......#......."))
HEART_SMALL = bitmap(("", "", "...###...###...", "..###########..", "..###########..",
                      "..###########..", "...#########...", "....#######....",
                      ".....#####.....", "......###......", ".......#......."))
HX, HY = (OLED_W - 16) // 2, YELLOW_Y  # Herz im gelben Streifen (HY durch 8 teilbar -> schnelles Senden)
try:
    import logo                 # krankikom-Logo, erzeugt mit tools/logo_aus_kicad.py
    LOGO = framebuf.FrameBuffer(bytearray(logo.DATA), logo.W, logo.H, framebuf.MONO_HLSB)
    LOGO_W, LOGO_H = logo.W, logo.H
except Exception as e:          # ohne logo.py steht dort einfach Text
    print("Logo:", e)
    LOGO = None
# Optional: partner.py mit einem zweiten Logo (W, H, DATA wie logo.py, dazu TEXT, z. B. "loves").
# Liegt die Datei auf dem Pico, wechselt das Ruhebild: krankikom-Logo -> TEXT -> Partner-Logo.
try:
    import partner
    PARTNER = framebuf.FrameBuffer(bytearray(partner.DATA), partner.W, partner.H, framebuf.MONO_HLSB)
    PARTNER_W, PARTNER_H = partner.W, partner.H
    PARTNER_TEXT = getattr(partner, "TEXT", "loves")
except ImportError:
    PARTNER = None
except Exception as e:
    print("Partner-Logo:", e)
    PARTNER = None
IDLE = ((0, 4000), (1, 1500), (2, 4000))    # (Bild, Dauer in ms): 0 = krankikom, 1 = Text, 2 = Partner
idle_i = 0; idle_until = None
text_until = None               # bis wann der Status-Text stehen bleibt (None = Logo wird gezeigt)
heart_big = None                # welches Herz gerade zu sehen ist

def status():                   # nach jeder Aenderung aufrufen
    global text_until
    if not oled: return
    oled.fill(0)
    name = EFFECTS[mode][0]
    if BIG:
        oled.fill_rect(0, 0, OLED_W, 11, 1)                 # Kopfzeile hell, Effektname dunkel
        oled.text(name, (OLED_W - 8 * len(name)) // 2, 2, 0)
        oled.text("Nr %d/%d" % (mode + 1, len(EFFECTS)) + ("  Show" if auto else ""), 0, 16)
        oled.text("Hell", 0, 28)
        for i in range(len(LEVELS)):                        # ein Kaestchen pro Helligkeitsstufe
            x = 48 + i * 20
            oled.rect(x, 27, 16, 9, 1)
            if i <= level: oled.fill_rect(x + 2, 29, 12, 5, 1)
        oled.text("Farbe " + ("+%d" % hues[mode] if hues[mode] else "original"), 0, 40)
        src_txt = "USB (begrenzt)" if on_usb() else "Netzteil"     # im gelben Streifen
        oled.text(src_txt, (OLED_W - 8 * len(src_txt)) // 2, YELLOW_Y + 4)
    else:                       # 128x32: drei Zeilen
        oled.text(name + (" (Show)" if auto else ""), 0, 0)
        oled.text("Hell: " + "#"*(level+1) + ("  Farbe %d" % hues[mode] if hues[mode] else ""), 0, 12)
        oled.text("USB (begrenzt)" if on_usb() else "Netzteil", 0, 24)
    oled.show()
    text_until = time.ticks_add(time.ticks_ms(), STATUS_MS)

def big_text(t, y):             # Text in doppelter Groesse, waagerecht mittig
    fb = framebuf.FrameBuffer(bytearray(8 * len(t)), 8 * len(t), 8, framebuf.MONO_VLSB)
    fb.text(t, 0, 0, 1)
    x0 = (OLED_W - 16 * len(t)) // 2
    for yy in range(8):
        for xx in range(8 * len(t)):
            if fb.pixel(xx, yy): oled.fill_rect(x0 + 2 * xx, y + 2 * yy, 2, 2, 1)

def logo_screen(which=0):       # 0 = krankikom-Logo, 1 = Partner-Text, 2 = Partner-Logo
    global heart_big
    area = YELLOW_Y if BIG else OLED_H                  # Hoehe des blauen Teils
    oled.fill(0)
    if which == 1:
        big_text(PARTNER_TEXT, (area - 16) // 2)
    elif which == 2:
        oled.blit(PARTNER, (OLED_W - PARTNER_W) // 2, (area - PARTNER_H) // 2)
    elif LOGO:
        oled.blit(LOGO, (OLED_W - LOGO_W) // 2, (area - LOGO_H) // 2)
    else:
        oled.text("krankikom", 28, 12)
    oled.show()
    heart_big = None

def idle_start():               # Ruhebild von vorn beginnen
    global idle_i, idle_until
    idle_i = 0
    logo_screen(0)
    idle_until = time.ticks_add(time.ticks_ms(), IDLE[0][1])

def display_tick():             # einmal pro Frame aufrufen
    global text_until, heart_big, idle_i, idle_until
    if not oled: return
    now = time.ticks_ms()
    if text_until is not None:
        if time.ticks_diff(now, text_until) < 0: return     # Status-Text steht noch
        text_until = None
        idle_start()
    if PARTNER and idle_until is not None and time.ticks_diff(now, idle_until) >= 0:
        idle_i = (idle_i + 1) % len(IDLE)               # naechstes Bild der Partner-Animation
        logo_screen(IDLE[idle_i][0])
        idle_until = time.ticks_add(now, IDLE[idle_i][1])
    if not BIG: return
    p = now % 1200              # Herzschlag "ba-bumm" etwa alle 1,2 s
    big = p < 120 or 240 <= p < 360
    if big != heart_big:        # nur bei Aenderung senden, und nur den Herz-Ausschnitt
        heart_big = big
        oled.fill_rect(HX, HY, 16, 16, 0)
        oled.blit(HEART_BIG if big else HEART_SMALL, HX, HY + 1)
        oled.show_part(HX, HX + 15, HY, HY + 15)

def next_mode(store=True):
    global mode, buf
    mode = (mode + 1) % len(EFFECTS)
    buf = [(0, 0, 0)] * N
    status()
    if store: save()            # im Show-Modus nicht alle 20 s in den Flash schreiben

src = on_usb()
def check_source():             # Schalter SW3 umgelegt -> passende Helligkeit
    global src, level
    v = on_usb()
    if v != src:
        src = v
        level = 2 if v else 3
        status(); save()

press1 = None; long_done = False
press2 = None; turning = False
def buttons():
    global press1, long_done, press2, turning, level, auto
    now = time.ticks_ms()
    if btn1.value() == 0:
        if press1 is None:
            press1, long_done = now, False
        elif not long_done and time.ticks_diff(now, press1) > 800:
            auto, long_done = not auto, True
            beep(2000); beep(3000) if auto else beep(1000)
            status(); save()
    elif press1 is not None:
        if not long_done:
            beep(1500); next_mode()
        press1 = None
    if btn2.value() == 0:
        if press2 is None:
            press2, turning = now, False
        elif time.ticks_diff(now, press2) > 800:
            turning = True      # gehalten: Farbe weiterdrehen
            old = hues[mode]
            hues[mode] = (old + 2) % 360
            if hues[mode] < old:
                beep(3000, 15)  # Originalfarbe wieder erreicht
    elif press2 is not None:
        if turning:
            status(); save()
        else:
            level = (level + 1) % len(LEVELS)
            beep(2500); status(); save()
        press2 = None

load()
if oled: idle_start()
beep(1000, 80)
try:
    jingle()                    # Lautsprecher-Test beim Start
except Exception as e:
    print("Jingle:", e)
print("Start ok, Display:", oled is not None)
t = 0; switched = time.ticks_ms()
while True:
    check_source()
    buttons()
    if auto and time.ticks_diff(time.ticks_ms(), switched) > 20000:
        next_mode(False); switched = time.ticks_ms()
    show(EFFECTS[mode][1](t))
    display_tick()
    t += 1
    time.sleep_ms(20)
