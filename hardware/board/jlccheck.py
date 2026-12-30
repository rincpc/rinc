"""Checks fab.py's JLCPCB placement file against the parts JLCPCB will place: for each LCSC number in the JLC BOM,
the part's own EasyEDA footprint (what JLCPCB's preview and machines use), laid on the board as the CPL says (x, y,
rotation counter-clockwise, seen from the top), must sit on the board's pads, pin 1 on pin 1. Run after fab.py, with
KiCad's Python (as fab.py):

  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/board/jlccheck.py [rinc|keyboard] [REF ...]

Fetches each footprint once from EasyEDA's public parts API (the one easyeda2kicad uses) into out/easyeda/ beside
the board (delete a file to fetch it again). Prints one line a part: the turn that fits the pads, the pin numbers that
agree at each turn, the shift left over; marks the parts whose CPL row is wrong, and exits 1 if any is.

A part whose pads fit two or four turns (2-pin parts, crystals, switches) is decided by its pin numbers when they
agree at one turn only; otherwise any fitting turn passes, so check those by eye in the preview (the switches' plunger
side, a diode's band). Top side only (the key board's bottom-side parts are not checked)."""
import csv, json, math, os, sys, time, urllib.request
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARDS = {'rinc': os.path.join(HERE, 'rinc-board.kicad_pcb'), 'keyboard': os.path.join(HERE, '..', 'keyboard', 'keyboard.kicad_pcb')}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
MIL10 = 0.254  # EasyEDA's unit: 10 mil
SHIFT_OK = 0.1  # mm

def footprint(cache, code):
  """the EasyEDA footprint of an LCSC part: (title, [(pin, x, y)] in mm from its origin, y up), or None"""
  path = os.path.join(cache, code + '.json')
  if not os.path.exists(path):
    for wait in (0, 20, 60):  # EasyEDA refuses bursts for a while
      time.sleep(wait)
      try: data = urllib.request.urlopen(urllib.request.Request(
        'https://easyeda.com/api/products/%s/components?version=6.4.19.5' % code, headers=UA), timeout=60).read()
      except OSError: continue
      if data.startswith(b'{"success":true'):
        open(path, 'wb').write(data); break
    else: return None
  ds = json.load(open(path, encoding='utf-8'))['result']['packageDetail']
  head = ds['dataStr']['head']; ox, oy = float(head['x']), float(head['y'])
  pads = [(f[8], (float(f[2]) - ox) * MIL10, -(float(f[3]) - oy) * MIL10)
    for f in (s.split('~') for s in ds['dataStr']['shape']) if f[0] == 'PAD']
  return ds['title'], pads

def turn(p, a):
  c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
  return p[0] * c - p[1] * s, p[0] * s + p[1] * c

def fit(board_pads, eda_pads, x, y, a):
  """laid at (x, y) turned a: (the worst pad's miss after the shift, the shift, pins that agree). The shift: between
  the middles of the two sets of pad centres (so a pad drawn bigger or a lead row set wider doesn't move it)"""
  laid = [(n,) + tuple(v + w for v, w in zip(turn((px, py), a), (x, y))) for n, px, py in eda_pads]
  near = lambda bx, by, dx=0, dy=0: min(laid, key=lambda q: (q[1] + dx - bx) ** 2 + (q[2] + dy - by) ** 2)
  mid = lambda v: (min(v) + max(v)) / 2
  dx = mid([p[1] for p in board_pads]) - mid([q[1] for q in laid])
  dy = mid([p[2] for p in board_pads]) - mid([q[2] for q in laid])
  worst, same = 0, 0
  for n, bx, by in board_pads:
    m = near(bx, by, dx, dy)
    worst = max(worst, math.hypot(m[1] + dx - bx, m[2] + dy - by)); same += m[0] == n
  return worst, (dx, dy), same

def main():
  args = sys.argv[1:]
  name = args.pop(0) if args and args[0] in BOARDS else 'rinc'
  only = set(args)
  pcb = BOARDS[name]; out = os.path.join(os.path.dirname(pcb), 'out')
  cache = os.path.join(out, 'easyeda'); os.makedirs(cache, exist_ok=True)
  cpl = {r['Designator']: r for r in csv.DictReader(open(os.path.join(out, 'fab', name + '-cpl-jlc.csv'), encoding='utf-8'))}
  lcsc = {d: r['LCSC Part #'] for r in csv.DictReader(open(os.path.join(out, 'fab', name + '-bom-jlc.csv'), encoding='utf-8'))
    for d in r['Designator'].split(',')}
  fps = {f.GetReference(): f for f in pcbnew.LoadBoard(pcb).GetFootprints()}
  bad = unknown = 0
  for ref in sorted(cpl, key=lambda r: (r.rstrip('0123456789'), int('0' + r[len(r.rstrip('0123456789')):]))):
    if only and ref not in only: continue
    row = cpl[ref]
    if row['Layer'] != 'Top': continue
    got = footprint(cache, lcsc[ref])
    if not got: print('%-5s %-10s no EasyEDA footprint fetched: check it in the preview' % (ref, lcsc[ref])); unknown += 1; continue
    title, eda = got
    f = fps[ref]
    pads = [(p.GetNumber(), pcbnew.ToMM(p.GetPosition().x), -pcbnew.ToMM(p.GetPosition().y))
      for p in f.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    x, y, r = float(row['Mid X'][:-2]), float(row['Mid Y'][:-2]), float(row['Rotation']) % 360
    fits = {a: fit(pads, eda, x, y, a) for a in (0, 90, 180, 270)}
    best = min(v[0] for v in fits.values())
    geometric = [a for a, v in fits.items() if v[0] < best + 0.05]
    most = max(fits[a][2] for a in geometric)
    by_pins = [a for a in geometric if fits[a][2] == most]
    right = by_pins if most * 2 >= len(pads) and len(by_pins) == 1 else geometric
    rot_ok = any(abs((r - a + 180) % 360 - 180) < 0.5 for a in right)
    worst, (dx, dy), same = fits[min(right, key=lambda a: abs((r - a + 180) % 360 - 180))]
    shift_ok = math.hypot(dx, dy) < SHIFT_OK
    note = '' if rot_ok and shift_ok else '  <-- WRONG: ' + ', '.join(
      (['turn %g, should be %s' % (r, ' or '.join('%d' % a for a in right))] if not rot_ok else []) +
      (['centre off by %+.3f %+.3f mm' % (dx, dy)] if not shift_ok else []))
    bad += bool(note)
    print('%-5s %-10s %-38s CPL %3g fits %-15s pins %s/%d  miss %.2f%s' % (ref, lcsc[ref], title[:38], r,
      '/'.join('%d' % a for a in right), ' '.join('%d@%d' % (fits[a][2], a) for a in (0, 90, 180, 270)), len(pads), worst, note))
  print('%s: %d parts checked, %d wrong, %d not checked' % (name, len(only or cpl), bad, unknown))
  sys.exit(1 if bad else 0)

if __name__ == '__main__':
  main()
