# Erzeugt firmware/logo.py: das krankikom-Logo (Rueckseiten-Bestueckungsdruck der Platine)
# als 1-Bit-Bild fuers OLED. Laeuft am Computer, nicht auf dem Pico. Nur Python 3, keine Pakete.
#
#   python3 tools/logo_aus_kicad.py            (Standard: 120 Pixel breit)
#   python3 tools/logo_aus_kicad.py 100        (andere Breite)
import re, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, "hardware", "kicad", "Weihnachtsloeten2026.kicad_pcb")
OUT = os.path.join(ROOT, "firmware", "logo.py")
LAYER = "B.SilkS"               # Logo liegt als Grafik auf dem Rueckseiten-Druck
SS = 4                          # 4x4 Abtastpunkte pro Pixel -> glattere Kanten

def board_polys(src, layer):
    polys = []
    for m in re.finditer(r'\n\t\(gr_poly(.*?)\n\t\)', src, re.S):
        b = m.group(1)
        if '(layer "%s")' % layer not in b:
            continue
        pts = [(float(x), float(y)) for x, y in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', b)]
        polys.append(pts)
    return polys

def inside(polys, x, y):        # gerade/ungerade Regel, damit Loecher (z. B. im "o") frei bleiben
    c = 0
    for p in polys:
        j = len(p) - 1
        for i in range(len(p)):
            xi, yi = p[i]; xj, yj = p[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                c ^= 1
            j = i
    return c

def main(width):
    polys = board_polys(open(PCB).read(), LAYER)
    xs = [x for p in polys for x, _ in p]; ys = [y for p in polys for _, y in p]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    s = width / (x1 - x0)                       # Pixel pro mm
    height = int((y1 - y0) * s + 0.999)
    rows = []
    for py in range(height):
        row = []
        for px in range(width):
            hits = 0
            for sy in range(SS):
                for sx in range(SS):
                    x = x1 - (px + (sx + 0.5) / SS) / s   # gespiegelt: Rueckseite von vorn gelesen
                    y = y0 + (py + (sy + 0.5) / SS) / s
                    hits += inside(polys, x, y)
            row.append(hits * 2 > SS * SS)
        rows.append(row)
    bpr = (width + 7) // 8                      # MONO_HLSB: Bytes pro Zeile
    data = bytearray(bpr * height)
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v:
                data[y * bpr + x // 8] |= 0x80 >> (x % 8)
    with open(OUT, "w") as f:
        f.write("# krankikom-Logo fuers OLED (%d x %d Pixel, framebuf.MONO_HLSB)\n" % (width, height))
        f.write("# Automatisch erzeugt mit tools/logo_aus_kicad.py - nicht von Hand aendern.\n")
        f.write("W = %d\nH = %d\nDATA = (\n" % (width, height))
        for i in range(0, len(data), 24):
            f.write("    %r\n" % bytes(data[i:i + 24]))
        f.write(")\n")
    for row in rows:
        print("".join("#" if v else "." for v in row))
    print("->", OUT, "(%d x %d)" % (width, height))

main(int(sys.argv[1]) if len(sys.argv) > 1 else 120)
