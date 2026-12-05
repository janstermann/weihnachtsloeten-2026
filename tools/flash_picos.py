#!/usr/bin/env python3
# Viele Picos hintereinander fuers Weihnachtsloeten bespielen:
# MicroPython aufspielen (falls noetig), Firmware-Dateien kopieren, pruefen, neu starten.
#
# Voraussetzung: Python 3.8+ und mpremote  (pip install mpremote)
#
#   python3 tools/flash_picos.py --board pico2w        alle Pico 2 W
#   python3 tools/flash_picos.py --board pico2         alle Pico 2 (ohne WLAN)
#   python3 tools/flash_picos.py --board pico2 --rev 1.0 --oled-h 64 --once    (Prototyp)
#
# Dann einfach einen Pico nach dem anderen einstecken. Ein neuer Pico (noch ohne MicroPython)
# erscheint als Laufwerk "RP2350" - auch dann, wenn man beim Einstecken BOOTSEL gedrueckt haelt.
# Laeuft schon MicroPython, wird es bei falscher Version oder falschem Typ automatisch ersetzt.
# Achtung: Wechsel zwischen pico2 und pico2w legt das Dateisystem neu an (gespeicherte Einstellungen weg).
#
# Pico 2 und Pico 2 W lassen sich per Software nicht sicher unterscheiden, deshalb vorher nach Typ
# sortieren: Der W hat einen silbernen Blechdeckel (Funkchip) und "Pico 2 W" aufgedruckt.
# Bei --board pico2w prueft das Skript, ob der Funkchip antwortet.
import argparse, csv, datetime, glob, hashlib, os, re, shutil, string, subprocess, sys, tempfile, time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW_DIR = os.path.join(ROOT, "firmware")
CACHE = os.path.join(ROOT, "tools", ".cache")
LOG = os.path.join(ROOT, "tools", "flash-log.csv")
FILES = ["main.py", "config.py", "ssd1306.py", "logo.py"]   # das kommt auf jeden Pico

MP_VERSION = "1.29.0"            # fuer alle Kits dieselbe MicroPython-Version
MP_DATE = "20260824"
BOARDS = {                       # --board -> MicroPython-Build
    "pico2": "RPI_PICO2",
    "pico2w": "RPI_PICO2_W",
}

def say(*a):
    print(*a, flush=True)

# ---------- mpremote ----------
def mpremote_cmd():
    exe = shutil.which("mpremote")
    if exe:
        return [exe]
    try:
        import mpremote  # noqa: F401
        return [sys.executable, "-m", "mpremote"]
    except ImportError:
        sys.exit("mpremote fehlt. Bitte installieren:  pip install mpremote")
MP = None

def mp(port, *args, timeout=60, check=True):
    cmd = MP + ["connect", port] + list(args)
    for _ in range(6):          # direkt nach einem Neustart ist der Port manchmal kurz belegt
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if r.returncode == 0 or "failed to access" not in (r.stderr + r.stdout):
            break
        time.sleep(1.5)
    if check and r.returncode != 0:
        raise RuntimeError("mpremote %s: %s" % (" ".join(args[:1]), (r.stderr or r.stdout).strip()))
    return r.stdout

def mp_exec(port, code, timeout=30):
    return mp(port, "exec", code, timeout=timeout).strip()

def pico_ports(micropython=True):
    """Angeschlossene Picos (USB-Hersteller 2e8a). micropython=True: nur MicroPython (Produkt 0005),
    False: Picos mit anderem Programm, z. B. dem WLAN-Demo ab Werk (meist Produkt 0009)."""
    r = subprocess.run(MP + ["connect", "list"], capture_output=True, text=True, timeout=20)
    ports = []
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[2].lower().startswith("2e8a:"):
            if (parts[2].lower() == "2e8a:0005") == micropython:
                ports.append(parts[0])
    return ports

def serial_ports():
    return pico_ports(True)

def touch_1200(port):
    """Programme mit Pico-SDK starten in den BOOTSEL-Modus, wenn man den Port mit 1200 Baud oeffnet."""
    import serial               # kommt mit mpremote (pyserial)
    try:
        serial.Serial(port, 1200).close()
    except Exception:
        pass                    # der Pico meldet sich dabei sofort ab, Fehler sind normal

# ---------- BOOTSEL-Laufwerk ----------
def bootsel_drives():
    cands = []
    if sys.platform == "darwin":
        cands = glob.glob("/Volumes/*")
    elif sys.platform.startswith("win"):
        cands = ["%s:\\" % d for d in string.ascii_uppercase[3:]]
    else:
        cands = glob.glob("/media/*/*") + glob.glob("/run/media/*/*") + glob.glob("/media/*")
    found = []
    for d in cands:
        info = os.path.join(d, "INFO_UF2.TXT")
        try:
            if os.path.isfile(info) and "RP2350" in open(info, errors="ignore").read():
                found.append(d)
        except OSError:
            pass
    return found

def uf2_path(build):
    name = "%s-%s-v%s.uf2" % (build, MP_DATE, MP_VERSION)
    path = os.path.join(CACHE, name)
    if not os.path.isfile(path):
        os.makedirs(CACHE, exist_ok=True)
        url = "https://micropython.org/resources/firmware/" + name
        say("Lade", url)
        tmp = path + ".part"
        urllib.request.urlretrieve(url, tmp)
        with open(tmp, "rb") as f:
            if f.read(4) != b"UF2\n":
                os.remove(tmp)
                sys.exit("Download ist keine UF2-Datei: " + url)
        os.replace(tmp, path)
    return path

def flash_uf2(drive, uf2):
    say("  MicroPython aufspielen (%s) ..." % os.path.basename(uf2))
    data = open(uf2, "rb").read()
    try:
        with open(os.path.join(drive, os.path.basename(uf2)), "wb") as f:
            f.write(data)
            f.flush()
    except OSError:
        pass                    # der Pico startet sofort neu, das Laufwerk verschwindet manchmal mitten im Schliessen

def wait_for(fn, timeout, what):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = fn()
        if r:
            return r
        time.sleep(0.5)
    raise RuntimeError("%s nach %d s nicht gefunden" % (what, timeout))

# ---------- Firmware vorbereiten ----------
def prepare_files(rev, oled_h):
    tmp = tempfile.mkdtemp(prefix="herz-fw-")
    for f in FILES:
        shutil.copy(os.path.join(FW_DIR, f), tmp)
    cfg = os.path.join(tmp, "config.py")
    s = open(cfg, encoding="utf-8").read()
    s, n = re.subn(r'(?m)^HW_REV = ".*"', 'HW_REV = "%s"' % rev, s)
    if n != 1:
        sys.exit("config.py: Zeile HW_REV nicht gefunden")
    if oled_h:
        s, n = re.subn(r"(?m)^OLED_H = .*$", "OLED_H = %d" % oled_h, s)
        if n != 1:
            sys.exit("config.py: Zeile OLED_H nicht gefunden")
    open(cfg, "w", encoding="utf-8").write(s)
    hashes = {f: hashlib.sha256(open(os.path.join(tmp, f), "rb").read()).hexdigest() for f in FILES}
    return tmp, hashes

HASH_CODE = """
import hashlib, binascii
for f in %r:
    try:
        h = hashlib.sha256(open(f, 'rb').read()).digest()
        print(f, binascii.hexlify(h).decode())
    except OSError:
        print(f, '-')
"""

CLEAN_CODE = """
import os
for f in os.listdir():
    if os.stat(f)[0] & 0x8000:
        os.remove(f)
"""

WLAN_CODE = """
import machine
chip = 'RP2350' + ('A' if machine.mem32[0x40000004] & 1 else 'B')   # SYSINFO PACKAGE_SEL
try:
    import network
    w = network.WLAN(network.STA_IF); w.active(True); mac = w.config('mac').hex()
except Exception as e:
    mac = '000000000000'
print('CHECK', chip, mac)
"""

# ---------- ein Pico ----------
def do_pico(port, args, build, fw_dir, hashes):
    wlan_note = [""]
    info = mp_exec(port, "import sys, machine, binascii; v = sys.implementation.version; "
                         "print(getattr(sys.implementation, '_build', '?'), '%d.%d.%d' % v[:3], "
                         "binascii.hexlify(machine.unique_id()).decode())").split()
    have_build, have_ver, uid = info[0], info[1], info[2]
    say("  gefunden: Pico-ID %s, installiert: MicroPython %s (%s)" % (uid, have_ver, have_build))

    if (have_build, have_ver) != (build, MP_VERSION):
        if args.no_update:
            say("  ! MicroPython passt nicht (%s %s), --no-update gesetzt: lasse es so" % (have_build, have_ver))
        else:
            say("  MicroPython ersetzen: %s %s -> %s %s" % (have_build, have_ver, build, MP_VERSION))
            mp(port, "bootloader", check=False, timeout=10)
            drive = wait_for(lambda: (bootsel_drives() or [None])[0], 20, "BOOTSEL-Laufwerk")
            flash_uf2(drive, uf2_path(build))
            port = wait_for(lambda: (serial_ports() or [None])[0], 40, "Pico mit MicroPython")
            time.sleep(1)

    if args.clean:
        say("  alte Dateien loeschen (--clean)")
        mp_exec(port, CLEAN_CODE)
    say("  Dateien kopieren:", ", ".join(FILES))
    mp(port, "cp", *[os.path.join(fw_dir, f) for f in FILES], ":", timeout=120)

    out = mp_exec(port, HASH_CODE % FILES)
    got = dict(line.split() for line in out.splitlines() if line.strip())
    bad = [f for f in FILES if got.get(f) != hashes[f]]
    if bad:
        raise RuntimeError("Pruefsumme falsch: " + ", ".join(bad))
    rev = mp_exec(port, "import config; print(config.HW_REV, config.OLED_H)")
    say("  geprueft: alle Dateien ok, config: HW_REV/OLED_H =", rev)

    if build == "RPI_PICO2_W":
        line = [l for l in mp_exec(port, WLAN_CODE).splitlines() if l.startswith("CHECK")][-1]
        _, chip, mac = line.split()
        if mac != "000000000000":
            say("  WLAN ok, MAC", mac)
        elif chip == "RP2350B":
            # Nachbauten mit dem groesseren RP2350B (z. B. Waveshare RP2350-Plus) haben den Funkchip an
            # anderen Pins. Die Kit-Firmware laeuft trotzdem, nur WLAN geht mit Standard-MicroPython nicht.
            say("  ! WLAN antwortet nicht - Board mit RP2350B (z. B. Waveshare RP2350-Plus). Kit-Firmware laeuft,")
            say("    WLAN-Funktionen spaeter aber nicht. Pico bitte markieren.")
            wlan_note[0] = "kein WLAN (RP2350B)"
        else:
            raise RuntimeError("Kein WLAN-Chip gefunden - ist das ein Pico 2 ohne W? Dann mit --board pico2 flashen.")

    mp(port, "reset", check=False, timeout=10)
    herz = "herz-" + uid[-4:]
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if f.tell() == 0:
            w.writerow(["zeit", "id", "name", "board", "micropython", "hw_rev", "hinweis"])
        w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), uid, herz, build, MP_VERSION, args.rev,
                    wlan_note[0]])
    return herz, port

def main():
    global MP
    ap = argparse.ArgumentParser(description="Picos fuers Weihnachtsloeten bespielen")
    ap.add_argument("--board", choices=sorted(BOARDS), help="pico2 oder pico2w (ohne Angabe wird gefragt)")
    ap.add_argument("--rev", default="1.1", help="Hardware-Revision fuer config.py (Standard 1.1)")
    ap.add_argument("--oled-h", type=int, choices=(32, 64), help="Display-Hoehe fest eintragen (sonst je nach Revision)")
    ap.add_argument("--clean", action="store_true", help="vorher alle Dateien auf dem Pico loeschen (auch gespeicherte Einstellungen)")
    ap.add_argument("--no-update", action="store_true", help="vorhandenes MicroPython nie ersetzen")
    ap.add_argument("--once", action="store_true", help="nur einen Pico bespielen und dann aufhoeren")
    args = ap.parse_args()

    if not args.board:
        while args.board not in BOARDS:
            args.board = input("Welche Picos? pico2 oder pico2w: ").strip().lower().replace(" ", "")
    build = BOARDS[args.board]
    MP = mpremote_cmd()
    uf2 = uf2_path(build)                        # vorab laden, damit es am Event nicht am WLAN haengt
    fw_dir, hashes = prepare_files(args.rev, args.oled_h)
    say("Bereit: %s, MicroPython %s, Rev %s. Abbrechen mit Strg+C." % (build, MP_VERSION, args.rev))

    count = 0
    try:
        while True:
            say("\n>> Pico einstecken ...")
            kind, dev = wait_for(lambda: (("bootsel", bootsel_drives()[0]) if bootsel_drives() else
                                          ("serial", serial_ports()[0]) if serial_ports() else
                                          ("other", pico_ports(False)[0]) if pico_ports(False) else None),
                                 24 * 3600, "Pico")
            try:
                if kind == "other":
                    say("  Pico mit anderem Programm (kein MicroPython) - schicke ihn in den BOOTSEL-Modus")
                    touch_1200(dev)
                    try:
                        dev = wait_for(lambda: (bootsel_drives() or [None])[0], 15, "BOOTSEL-Laufwerk")
                    except RuntimeError:
                        raise RuntimeError("Pico reagiert nicht. Abziehen, BOOTSEL gedrueckt halten und wieder einstecken.")
                    kind = "bootsel"
                if kind == "bootsel":
                    say("  neuer Pico (BOOTSEL-Laufwerk %s)" % dev)
                    flash_uf2(dev, uf2)
                    dev = wait_for(lambda: (serial_ports() or [None])[0], 40, "Pico mit MicroPython")
                    time.sleep(1)
                herz, _ = do_pico(dev, args, build, fw_dir, hashes)
                count += 1
                say("  FERTIG #%d: %s - die LEDs sollten jetzt leuchten." % (count, herz))
            except Exception as e:
                say("  FEHLER:", e)
                say("  Pico abziehen und noch mal versuchen.")
            if args.once:
                break
            say(">> Pico abziehen ...")
            wait_for(lambda: not pico_ports(True) and not pico_ports(False) and not bootsel_drives(),
                     24 * 3600, "leerer USB-Port")
    except KeyboardInterrupt:
        pass
    say("\n%d Pico(s) fertig. Protokoll: %s" % (count, LOG))

if __name__ == "__main__":
    main()
