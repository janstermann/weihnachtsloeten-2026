# Weihnachtsloeten 2026 - Firmware (MicroPython, RP2350 / Pico 2)
# Pinbelegung wie Platine: LED GP0 | SDA GP4 / SCL GP5 | SW1 GP15 / SW2 GP14
# Buzzer GP16 | PWR_DET GP22 | MIC GP26 | I2S GP18/19/20
#
# SW1 kurz  = naechster Effekt
# SW1 lang  = Show-Modus an/aus (Effekte wechseln alle 20 s)
# SW2 kurz  = Helligkeit (4 Stufen)
# SW2 lang  = Farbe drehen, solange gehalten (jeder Effekt merkt sich seine Farbe,
#             kurzer Piep = Originalfarbe erreicht)
import machine, neopixel, time, math, random
from machine import Pin, I2C, PWM, ADC, I2S
from array import array

N = 20
np_ = neopixel.NeoPixel(Pin(0), N)
btn1 = Pin(15, Pin.IN, Pin.PULL_UP)
btn2 = Pin(14, Pin.IN, Pin.PULL_UP)
pwr_det = Pin(22, Pin.IN, Pin.PULL_UP)
# Rev 1.0: SW3-Pol B ist verdreht verdrahtet -> GP22 LOW = USB, HIGH = Netzteil
# (Rev 1.1 korrigiert die Platine; dann USB_IS_LOW = False setzen)
USB_IS_LOW = True
def on_usb():
    return (pwr_det.value() == 0) == USB_IS_LOW
buzzer = PWM(Pin(16)); buzzer.duty_u16(0)
mic = ADC(26)
MIC_GATE = 1500                 # Grundrauschen, das ignoriert wird
MIC_FULL = 28000                # Pegel fuer "alle LEDs an" (groesser = unempfindlicher)

# ---------- Lautsprecher (MAX98357A an J3: BCLK GP18, LRC GP19, DIN GP20) ----------
RATE = 22050
VOLUME = 0.3                    # 0..1, der Verstaerker ist sehr laut
# I2S laeuft nur waehrend ein Ton spielt. Dauerhaft an wuerde es knacken/kraechzen,
# weil Flash-Speichern und LED-Ausgabe kurz die Interrupts sperren und der
# Audio-Puffer dann leerlaeuft. Ohne Takt schaltet sich der MAX98357A selbst stumm.
audio = None
for _p in (18, 19, 20):
    Pin(_p, Pin.OUT, value=0)
def audio_on():
    global audio
    if audio: return True
    try:
        audio = I2S(0, sck=Pin(18), ws=Pin(19), sd=Pin(20), mode=I2S.TX,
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
    for p in (18, 19, 20):      # Takt- und Datenleitungen fest auf LOW, nicht offen lassen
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
    # Bild um 180 Grad drehen, falls die Schrift auf dem Kopf steht
    OLED_FLIP = True
    oled = ssd1306.SSD1306_I2C(128, 32, I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), flip=OLED_FLIP)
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
LEVELS = (0.08, 0.2, 0.45, 1.0)
USB_LIMIT = 0.35                # max. Anteil im USB-Betrieb (~450 mA)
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

def status():
    if not oled: return
    oled.fill(0)
    oled.text(EFFECTS[mode][0] + (" (Show)" if auto else ""), 0, 0)
    oled.text("Hell: " + "#"*(level+1) + ("  Farbe %d" % hues[mode] if hues[mode] else ""), 0, 12)
    oled.text("USB (begrenzt)" if on_usb() else "Netzteil", 0, 24)
    oled.show()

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
status(); beep(1000, 80)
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
    t += 1
    time.sleep_ms(20)
