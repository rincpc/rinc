# /// script
# dependencies = ["pyserial"]
# ///
r"""The board draws what the desktop draws: uv run tools/boardmatch.py COM3 RINC_EXE APP.rio [frames]
APP.rio (one file, drawing a fixed scene: tests/boardblits.rio) is drawn on the desktop (rinc -o) and on the
board (installed as its own app, run, its screen shot), and the two compared pixel by pixel. The board's
colours aren't the desktop's exactly (its screen's format), so each desktop colour is paired with the board
colour it has most; a pixel off that pairing, or a board colour paired with two, is a difference. For what
only the board does (the interpolators' transformed blits) and drawing speed's work. The app is deleted
from the board after. On Git Bash, set MSYS_NO_PATHCONV=1."""
import os, shutil, struct, subprocess, sys, tempfile, zlib
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
port, rinc, app = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3]
frames = sys.argv[4] if len(sys.argv) > 4 else '3'
name = os.path.splitext(os.path.basename(app))[0]

def png(path): # (its pixels, rows of (r, g, b): 8-bit RGB, RGBA, grey or palette)
    d = open(path, 'rb').read()
    pos, w, h, idat, ct, pal = 8, 0, 0, b'', 0, None
    while pos < len(d):
        n = struct.unpack('>I', d[pos:pos + 4])[0]; t = d[pos + 4:pos + 8]; b = d[pos + 8:pos + 8 + n]
        if t == b'IHDR': w, h, _, ct = struct.unpack('>IIBB', b[:10])
        elif t == b'PLTE': pal = b
        elif t == b'IDAT': idat += b
        pos += 12 + n
    raw, bpp = zlib.decompress(idat), {2: 3, 6: 4, 3: 1, 0: 1}[ct]
    stride, rows, prev, i = w * bpp, [], bytearray(w * bpp), 0
    for _ in range(h):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        rows.append([tuple(pal[v * 3:v * 3 + 3]) for v in line] if ct == 3 else [tuple(line[x * bpp:x * bpp + 3]) for x in range(w)])
    return w, h, rows

import serial, time
for _ in range(30): # (the board just flashed: its port back first)
    try:
        serial.Serial(port).close()
        break
    except serial.SerialException:
        time.sleep(1)
work = tempfile.mkdtemp(prefix='boardmatch-')
try:
    folder = os.path.join(work, name)
    os.makedirs(folder)
    shutil.copy(app, folder)
    desk, board = os.path.join(work, 'desk.ppm'), os.path.join(work, 'board.png')
    subprocess.run([rinc, app, '-frames', frames, '-o', desk], capture_output=True, timeout=120)
    subprocess.run([sys.executable, os.path.join(HERE, 'install.py'), port, folder], capture_output=True, timeout=600)
    subprocess.run([sys.executable, os.path.join(HERE, 'boardplay.py'), port, 'con:run ' + name, 'wait', '3', 'shot', board], capture_output=True, timeout=600)
    subprocess.run([sys.executable, os.path.join(HERE, 'boardplay.py'), port, 'con:delete ' + name], capture_output=True, timeout=600)
    w, h, b = png(board)
    d = open(desk, 'rb').read()[-320 * 240 * 3:]
    k = w // 320
    pairs, seen = defaultdict(Counter), []
    for y in range(240):
        for x in range(320):
            dc, bc = tuple(d[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]), b[y * k][x * k]
            pairs[dc][bc] += 1
            seen.append((x, y, dc, bc))
    best = {dc: c.most_common(1)[0][0] for dc, c in pairs.items()}
    shared = len(best) - len(set(best.values()))
    off = [(x, y) for x, y, dc, bc in seen if bc != best[dc]]
    print('%s: %d colours, %d board colours paired with two, %d pixels off%s' % (name, len(best), shared, len(off), ' ' + str(off[:10]) if off else ''))
    print('the board draws what the desktop draws' if not off and not shared else 'they differ')
finally:
    shutil.rmtree(work, ignore_errors=True)
