"""Seeds rinc-board.kicad_pcb from Raspberry Pi's (still there, 2 layers): once, before the layout is
worked by hand in KiCad. Run with KiCad's own Python, after board.py:

  "C:/Program Files/KiCad/10.0/bin/python.exe" place.py

- 4 layers (In1 GND, In2 +3V3, both whole), the outline 137.5 x 40 mm (plans/pcb-sketch.svg), its holes.
- Raspberry Pi's RP2354A block (the chip, its crystal, core regulator, decoupling, and their tracks and
  local zones) moved whole to its place; the reference's other parts (taken off the schematic) and their
  tracks gone; its BOOT switch the side-push one, on the back edge.
- Every other part from the schematic's netlist, linked to its symbol (so Update PCB from Schematic
  works after), the connectors at their edges (the sketch), the rest packed in a region by its sheet,
  near what it serves: a start for placing by hand, not the placement.

Refuses a board already of 4 layers: the hand's work isn't to be thrown away."""
import os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kicadlib import parse, find, one

KICAD = os.path.dirname(sys.executable)
FOOTPRINTS = os.path.join(KICAD, '..', 'share', 'kicad', 'footprints')
BOARD = os.path.join(HERE, 'rinc-board.kicad_pcb')
X0, Y0 = 100.0, 80.0  # the board's back left corner, on the page (mm)
W, D = 137.5, 40.0
CORNER = 2.0
HOLES = {'MH1': (3.5, 12), 'MH2': (3.5, 36.5), 'MH3': (54, 36.5), 'MH4': (96.5, 36.5), 'MH5': (W - 12, 18.5),
  'MH6': (102.5, 7)}  # the back edge, between ports 3 and 4 (their shells' pads end 98.2 and 105.8)
# the reference's RP2354A block: what stays, by reference, and the box its tracks and zones are kept in
BLOCK = {'U1', 'L1', 'X1', 'R2', 'R3', 'R7', 'R8'} | {'C%d' % n for n in range(3, 19)}  # R6 (BOOT's) placed apart
BLOCK_BOX = (90.0, 86.0, 111.0, 113.5)  # x0, y0, x1, y1 on the reference's page
U1_AT = (30.0, 26.0)  # where U1 goes, on the board: room above its crystal for HDMI's channel
BLOCK_TURN = 180  # degrees: HSTX toward HDMI
# two of the block's decoupling caps moved, from U1 (dx, dy, rotation): their pins (IOVDD, 20 and 30) sit
# between HSTX pins, so their stubs crossed the pairs. C18 above the D0 pair's turn, fed straight up
# between XIN and D0+; C16 in a pocket inside the D2 pair (route.py's hdmi() draws both stubs)
BLOCK_MOVES = {'C16': (-3.9, -4.3, 180), 'C18': (2.2, -6.4, 0)}

# the edge parts: ref -> (x, y on the board of the point given, rotation, that point in the footprint):
# the point is where its mouth meets the board's edge (or a switch's plunger tip, inset 0.3 mm)
EDGE = {
  'SW1': (3.1, 0.3, 180, (0, 2.1)),    # BOOT, the back left corner
  # the plugs' widths, the user's own (2026-12-24, measured again): USB-C 12 mm, HDMI 20, USB-A cables
  # 15-16, thumb drives 20-22, the jack's ~8 (taken). Each gap fits its two neighbours' halves and 2 mm
  'J1': (11.5, 0, 180, (0, 3.67)),     # USB-C: its plug, and its courtyard, clear of BOOT
  'J3': (29.5, 0, 180, (0, 3.5)),        # HDMI: 18 from USB-C
  # USB-A (the user, 2026-12-24): ports 1-3 20 apart (cables, or a 20 mm drive beside a cable), port 4
  # 24 from port 3 (two 22 mm drives side by side); port 1 21 from HDMI (a drive beside the HDMI plug)
  'J5': (50.5, 0, 0, (0, -10.28)), 'J6': (70.5, 0, 0, (0, -10.28)),
  'J9': (90.5, 0, 0, (0, -10.28)), 'J10': (114.5, 0, 0, (0, -10.28)),
  'J8': (132, 0, 0, (0, -6)),        # the jack, 17.5 from port 4; its face at the edge, the nose beyond (a
                                       # 3.5 mm plug's sleeve can't enter a case's hole); its pads 5.1 mm right
  'U7': (50.5, 16.4, 0, (0, 0)), 'U8': (70.5, 16.4, 0, (0, 0)),  # ESD, each behind its port (checked below)
  'U9': (90.5, 16.4, 0, (0, 0)), 'U10': (114.5, 16.4, 0, (0, 0)),
  'SW2': (W - 0.3, 18.2, 90, (0, 2.1)),  # power, the right end, clear of the jack
  'J7': (W - 0.51, 30.2, 90, (0, 8.12)),  # microSD: its shell's pads 0.3 in from the edge
}
# placed by hand: ref -> (x, y, rotation). The HDMI path (route.py's hdmi()): RN2 (D2, D1) left of the
# chip's crystal, RN1 (D0, CK) right of it, both turned so their inputs face the chip; the fuse beside
# HDMI's pins, fed under the channel. The chips each where their sheet's parts gather round them.
SPECIAL = {'D2': (W - 5.6, 18.2, 0), 'J2': (62.0, 37.0, 90), 'J4': (42.0, 36.5, 0),
  'RN2': (26.0, 15.5, 90), 'RN1': (34.0, 15.5, 90), 'F1': (36.6, 10.0, 180),
  # the power corner after the review (2026-12-26): the fuse by the USB-C, the PWR_OFF hold cap by Q1, R12 off
  # the new feed; the 3.3 V regulator (SOT-89) on its heat pour at the board's left end (2026-12-27), its caps
  # above it, so the over-voltage switch has its old place
  'F2': (11.8, 13.6, 270), 'C48': (14.2, 24.5, 180), 'R12': (10.0, 9.9, 270),
  'U2': (3.1, 22.0, 90), 'C1': (4.3, 17.1, 90), 'C49': (1.9, 17.1, 90),
  # the over-voltage switch (discrete, 2026-12-27; route.py's ovp_power() draws its power copper): Q2 (SO-8)
  # with its sources facing F2's output and its drains under the east exit, D3 (the TVS) beside the drains;
  # the control in the old regulator's place below and left of it, in signal order: the trip divider
  # (R32, R33) under C50, the ATL431 (U14), R37 to the PNP (Q3) under Q2's gate, its base resistor R36; the
  # gate's parts (C51, R35, C52, R34) between; the zener (D4) by the PNP; the snubber (R38, C53) at the left
  'Q2': (17.0, 15.0, 0), 'D3': (21.9, 15.0, 270), 'C50': (9.15, 13.1, 180),
  'Q3': (15.55, 19.73, 90), 'D4': (18.3, 19.5, 90), 'U14': (8.525, 17.245, 180),
  'R32': (9.5, 14.85, 180), 'R33': (7.5, 14.85, 180), 'R34': (9.8, 20.1, 90), 'R35': (12.7, 18.95, 90),
  'R36': (12.7, 20.9, 270), 'R37': (11.35, 17.65, 90), 'R38': (5.75, 17.1, 270),
  'C51': (12.7, 17.0, 90), 'C52': (11.35, 20.1, 270), 'C53': (7.5, 20.1, 0),
  # the 5 V bulk caps and U6's input cap: each at its switch, clear of the ports
  'C33': (103.0, 18.75, 180), 'C35': (53.0, 23.0, 270), 'C36': (94.5, 17.78, 90),
  'D1': (11.0, 27.0, 0), 'Q1': (16.0, 27.0, 0), 'U11': (17.0, 10.5, 0),
  'U4': (64.0, 27.0, 0), 'U5': (57.0, 21.5, 0), 'U6': (102.5, 21.0, 0),
  'Y2': (64.0, 20.3, 0),  # the hub's crystal over its XI/XO pins (U4's top side)
  # the DAC by the jack, so its outputs' run is short and its ground meets the jack's sleeve there, not
  # across the board where the USB ports' currents flow; its I2S and I2C lines (digital) take the long
  # way from the chip instead. Its I2S pins (5-7) face left, toward them; its small parts hug it, as they
  # did beside the SWD header (that whole group moved together); its 1.8 V regulator beside it; the
  # headphones' blocking caps just above its HP pins (27, 30), toward the jack. A constraint (the user,
  # 2026-12-26): the DAC and its parts stay close to the jack, for a short, quiet audio ground path; shorter
  # digital lines are no reason to move it back (route.py tidies them, it moves no part)
  'U12': (106.0, 30.0, 0), 'C41': (101.75, 27.3, 0), 'C40': (101.75, 28.3, 0), 'R31': (104.25, 25.7, 0),
  'C43': (108.45, 25.7, 0), 'C44': (109.85, 28.9, 90), 'C45': (111.75, 28.7, 90), 'C42': (106.85, 34.0, 0),
  'R29': (104.0, 34.0, 0), 'R30': (104.0, 35.1, 0), 'U13': (114.85, 28.9, 90), 'C39': (114.45, 26.1, 0),
  'C47': (106.0, 22.0, 90), 'C46': (108.9, 22.0, 90),
  'C38': (117.354, 30.983, 90)}  # microSD's: hard by the regulator (placed by hand, as on the board)
# kept clear round each chip (mm past its pads) for its lines to fan out: only its own block's parts inside
KEEP_CLEAR = {'U1': 2.5, 'U4': 1.2, 'U12': 1.2}
CORRIDOR = (23.0, 6.0, 37.8, 23.0)  # HDMI's: nothing else placed in it
SUPPLIES = {'GND', '+3V3', '+1V8', '+1V1', 'VBUS', 'VBUS_A', 'VBUS_B', 'HDMI_5V'}
HUBS = {'power': 'U2', 'usb': 'U4', 'sound': 'U12', 'sd': 'J7', 'hdmi': 'J3', 'root': 'U1'}

def mm(v): return pcbnew.FromMM(v)
def at(x, y): return pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))

def netlist():
  out = os.path.join(HERE, 'place-netlist.tmp')
  subprocess.run([os.path.join(KICAD, 'kicad-cli.exe'), 'sch', 'export', 'netlist', '-o', out,
    os.path.join(HERE, 'rinc-board.kicad_sch')], check=True, capture_output=True)
  n = parse(open(out, encoding='utf-8').read())
  os.remove(out)
  comps = {}
  for c in find(one(n, 'components'), 'comp'):
    ref = one(c, 'ref')[1]
    sheet = one(one(c, 'sheetpath'), 'tstamps')[1]
    names = one(one(c, 'sheetpath'), 'names')[1]
    comps[ref] = dict(value=one(c, 'value')[1], footprint=one(c, 'footprint')[1],
      path=sheet + one(c, 'tstamps')[1], sheet=names.strip('/') or 'root',
      dnp=any(one(p, 'name')[1] == 'dnp' for p in find(c, 'property')),
      nobom=any(one(p, 'name')[1] == 'exclude_from_bom' for p in find(c, 'property')),
      fields={one(x, 'name')[1]: (x[2] if len(x) > 2 else '') for x in find(one(c, 'fields') or [], 'field')
        if one(x, 'name')[1] not in ('Footprint', 'Reference', 'Value')})
    for p in find(c, 'property'):  # the reference's own fields (part_uid, manufacturer...)
      k, v = one(p, 'name')[1], one(p, 'value')
      if v and k not in ('Sheetname', 'Sheetfile') and not k.startswith('ki_'): comps[ref]['fields'][k] = v[1]
  pads = {}
  for x in find(one(n, 'nets'), 'net'):
    for node in find(x, 'node'): pads[(one(node, 'ref')[1], one(node, 'pin')[1])] = one(x, 'name')[1]
  return comps, pads

def load(fpid):
  lib, name = fpid.split(':')
  path = os.path.join(HERE, 'rinc.pretty') if lib == 'rinc' else os.path.join(FOOTPRINTS, lib + '.pretty')
  f = pcbnew.FootprintLoad(path, name)
  assert f, fpid
  f.SetFPID(pcbnew.LIB_ID(lib, name))
  return f

def net(board, name):
  n = board.FindNet(name)
  if not n:
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
  return n

def put_edge(f, x, y, rot, point):
  """the footprint's point (px, py) to (x, y) on the board, turned rot degrees (KiCad's: counterclockwise)"""
  import math
  a = math.radians(rot)
  px, py = point
  dx, dy = px * math.cos(a) + py * math.sin(a), -px * math.sin(a) + py * math.cos(a)
  f.SetOrientationDegrees(rot)
  f.SetPosition(at(x - dx, y - dy))

def main():
  board = pcbnew.LoadBoard(BOARD)
  assert board.GetCopperLayerCount() == 2, 'already placed: this seeds the board once'
  comps, pads = netlist()

  # the reference's block: its old nets to the new (by the block's pads), the rest gone
  old = {f.GetReference(): f for f in board.GetFootprints()}
  tracks, zones, drawings = list(board.GetTracks()), list(board.Zones()), list(board.GetDrawings())
  gone = []  # removed at the end of the cut: removing as we go leaves KiCad's lists unreadable
  # a reference part stays if the schematic still has it, as it was: its J1-J3, U2 and SW1 are other parts now
  keep = {r for r, f in old.items() if r in comps and comps[r]['footprint'] == 'RPI_COMPILED:' + str(f.GetFPID().GetLibItemName())}
  rename = {}
  for ref in BLOCK:
    for p in old[ref].Pads():
      new = pads.get((ref, p.GetNumber()))
      if new: rename.setdefault(p.GetNetname(), set()).add(new)
  # a track stays if its net is a supply's, or joins only the block's own parts (the crystal, the core
  # regulator, decoupling): the chip's signal stubs led to the reference's headers, not to ours
  local = {}
  for (ref, pin), name in pads.items(): local.setdefault(name, set()).add(ref)
  rename = {k: v.pop() for k, v in rename.items() if len(v) == 1}
  rename = {k: v for k, v in rename.items()
    if v in ('GND', '+3V3', '+1V1', 'VBUS') or (local[v] <= BLOCK and not v.startswith('unconnected-'))}
  bx0, by0, bx1, by1 = (mm(v) for v in BLOCK_BOX)
  inside = lambda p: bx0 <= p.x <= bx1 and by0 <= p.y <= by1
  for z in zones:
    bb = z.GetBoundingBox()
    if z.GetNetname() in rename and inside(bb.GetOrigin()) and inside(bb.GetEnd()): z.SetNet(net(board, rename[z.GetNetname()]))
    else: gone.append(z)
  for ref, f in old.items():
    if ref not in keep: gone.append(f)
  for t in tracks:
    ends = [t.GetStart(), t.GetEnd()] if t.GetClass() != 'PCB_VIA' else [t.GetPosition()]
    if t.GetNetname() in rename and all(inside(e) for e in ends): t.SetNet(net(board, rename[t.GetNetname()]))
    else: gone.append(t)
  for d in drawings:
    if d.GetLayer() == pcbnew.Edge_Cuts or not inside(d.GetPosition()): gone.append(d)
  for x in gone: board.Remove(x)
  u1 = old['U1'].GetPosition()
  move = at(*U1_AT) - u1
  for ref in BLOCK: old[ref].Move(move)
  kept = [x for x in tracks + zones + drawings if not any(x is g for g in gone)]
  for x in kept: x.Move(move)
  # turned so the chip's HSTX side (GPIO 12-19, the reference's bottom) faces HDMI on the back edge
  turn = pcbnew.EDA_ANGLE(BLOCK_TURN, pcbnew.DEGREES_T)
  for ref in BLOCK: old[ref].Rotate(at(*U1_AT), turn)
  for x in kept: x.Rotate(at(*U1_AT), turn)

  # every part from the netlist: the block's and holes' kept, the rest new
  placed = {f.GetReference(): f for f in board.GetFootprints()}
  for ref, c in sorted(comps.items()):
    if ref in placed: f = placed[ref]
    elif ref.startswith('MH'):  # the fifth hole: as the reference's
      f = pcbnew.Cast_to_FOOTPRINT(placed['MH1'].Duplicate(False)); board.Add(f); f.SetReference(ref)
    else:
      f = load(c['footprint']); board.Add(f)
      f.SetReference(ref); f.SetValue(c['value'])
    f.SetPath(pcbnew.KIID_PATH(c['path']))
    f.SetValue(c['value'])
    for k, v in c['fields'].items(): f.SetField(k, v)
    f.SetDNP(c['dnp']); f.SetExcludedFromBOM(c['nobom']); f.SetExcludedFromPosFiles(c['dnp'])
    for p in f.Pads():
      name = pads.get((ref, p.GetNumber()))
      p.SetNet(net(board, name) if name else board.FindNet(''))
    placed[ref] = f
  for ref in [r for r in placed if r not in comps]:
    board.Remove(placed.pop(ref))

  # the block's moved caps: their old copper (each track touching their old pads, then what dangles) gone
  stale = [p for r in BLOCK_MOVES for p in placed[r].Pads()]
  doomed = [t for t in board.GetTracks() if t.GetClass() != 'PCB_VIA' and
    any(p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()) for p in stale)]
  for r, (dx, dy, rot) in BLOCK_MOVES.items():
    placed[r].SetOrientationDegrees(rot); placed[r].SetPosition(at(U1_AT[0] + dx, U1_AT[1] + dy))
  for t in doomed: board.Remove(t)
  while True:  # a track end touching nothing of its net
    things = list(board.GetTracks())
    def held(pt, t):
      return (any(o is not t and o.GetNetCode() == t.GetNetCode() and (o.HitTest(pt) if o.GetClass() == 'PCB_VIA'
        else (o.GetStart() == pt or o.GetEnd() == pt)) for o in things)
        or any(p.GetNetCode() == t.GetNetCode() and p.HitTest(pt) for f in placed.values() for p in f.Pads()))
    loose = [t for t in things if t.GetClass() != 'PCB_VIA' and not (held(t.GetStart(), t) and held(t.GetEnd(), t))]
    if not loose: break
    for t in loose: board.Remove(t)

  # the block's copper locked: Freerouting keeps it as laid (unlocked, it ripped up the core supply's)
  for t in board.GetTracks(): t.SetLocked(True)

  # the edges, the holes, the specials
  for ref, (x, y, rot, point) in EDGE.items(): put_edge(placed[ref], x, y, rot, point)
  for n, ref in enumerate(('U7', 'U8', 'U9', 'U10')):  # the ESD order is the ports'
    assert pads[(ref, '1')].startswith('P%d' % (n + 1)), (ref, pads[(ref, '1')])
  for ref, (x, y) in HOLES.items(): placed[ref].SetPosition(at(x, y))
  for ref, (x, y, rot) in SPECIAL.items():
    placed[ref].SetOrientationDegrees(rot); placed[ref].SetPosition(at(x, y))

  # the rest, each beside what it serves: a free spot searched outward from the pad it joins
  import math
  fixed = set(EDGE) | set(HOLES) | set(SPECIAL) | BLOCK
  def box(f):  # (x0, y0, x1, y1) on the board, mm
    b = f.GetBoundingBox(False)
    return (pcbnew.ToMM(b.GetLeft()) - X0, pcbnew.ToMM(b.GetTop()) - Y0, pcbnew.ToMM(b.GetRight()) - X0, pcbnew.ToMM(b.GetBottom()) - Y0)
  taken = [box(placed[r]) for r in fixed if r in placed]
  taken += [(x - 3.3, y - 3.3, x + 3.3, y + 3.3) for x, y in HOLES.values()]
  taken.append(CORRIDOR)
  for r, gap in KEEP_CLEAR.items():
    x0_, y0_, x1_, y1_ = box(placed[r]); taken.append((x0_ - gap, y0_ - gap, x1_ + gap, y1_ + gap))
  for t in board.GetTracks():  # the block's own copper
    b = t.GetBoundingBox()
    taken.append((pcbnew.ToMM(b.GetLeft()) - X0, pcbnew.ToMM(b.GetTop()) - Y0, pcbnew.ToMM(b.GetRight()) - X0, pcbnew.ToMM(b.GetBottom()) - Y0))
  free = lambda r: (0.6 <= r[0] and 0.6 <= r[1] and r[2] <= W - 0.6 and r[3] <= D - 0.6 and
    not any(r[0] < t[2] + 0.25 and t[0] < r[2] + 0.25 and r[1] < t[3] + 0.25 and t[1] < r[3] + 0.25 for t in taken))
  where = {}  # pad -> (x, y) of the placed
  def note(ref):
    for p in placed[ref].Pads():
      q = p.GetPosition(); where.setdefault(p.GetNetname(), []).append((ref, pcbnew.ToMM(q.x) - X0, pcbnew.ToMM(q.y) - Y0))
  for r in fixed:
    if r in placed: note(r)
  def anchor(ref):
    """(x, y, ref) of the placed pad it should sit by: a signal it shares first, else its supply at its sheet's chip"""
    nets = [pads.get((ref, p.GetNumber())) for p in placed[ref].Pads()]
    for n in nets:
      if n and n not in SUPPLIES and not n.startswith('unconnected') and where.get(n):
        # a chip or connector on its own sheet first (a DAC's pull-up by the DAC, not the RP2354A)
        own = lambda r2: comps.get(r2, {}).get('sheet') == comps[ref]['sheet']
        r2, x, y = min(where[n], key=lambda w: (not w[0][0] in 'UJY', not own(w[0]), w[0]))
        return x, y, r2
    hub = HUBS.get(comps[ref]['sheet'], 'U1')
    for n in nets:
      if n in SUPPLIES and n != 'GND':
        pts = [w for w in where.get(n, []) if w[0] == hub] or [w for w in where.get(n, []) if w[0][0] == 'U']
        if pts:
          used = anchor.used
          w = min(pts, key=lambda w: (used.get((w[1], w[2]), 0), w[1], w[2]))
          used[(w[1], w[2])] = used.get((w[1], w[2]), 0) + 1
          return w[1], w[2], w[0]
    return None
  anchor.used = {}
  todo = sorted(r for r in comps if r not in fixed)
  far = []
  for round_ in range(4):
    left = []
    for ref in todo:
      a = anchor(ref) if round_ < 3 else (anchor(ref) or (lambda c: (c[0], c[1], HUBS.get(comps[ref]['sheet'], 'U1')))(
        (pcbnew.ToMM(placed[HUBS.get(comps[ref]['sheet'], 'U1')].GetPosition().x) - X0, pcbnew.ToMM(placed[HUBS.get(comps[ref]['sheet'], 'U1')].GetPosition().y) - Y0)))
      if not a: left.append(ref); continue
      ax, ay, owner = a
      cx, cy = (pcbnew.ToMM(placed[owner].GetPosition().x) - X0, pcbnew.ToMM(placed[owner].GetPosition().y) - Y0)
      out = math.atan2(ay - cy, ax - cx) if (ax, ay) != (cx, cy) else 0.0
      f = placed[ref]; done = False
      shapes = {}
      for rot in (0, 90):
        f.SetOrientationDegrees(rot); f.SetPosition(at(0, 0)); shapes[rot] = box(f)
      for step in range(1, 60):
        rad = 0.3 + step * 0.35
        for k in range(24):
          ang = out + (k // 2 + 1) * (math.pi / 12) * (1 if k % 2 else -1) if k else out
          px, py = ax + rad * math.cos(ang), ay + rad * math.sin(ang)
          for rot in (0, 90):
            b0 = shapes[rot]; r = (px + b0[0], py + b0[1], px + b0[2], py + b0[3])
            if free(r):
              f.SetOrientationDegrees(rot); f.SetPosition(at(px, py)); taken.append(r); note(ref); done = True; break
          if done: break
        if done: break
      if not done: far.append(ref + ' (no room)')
      elif rad > 8: far.append('%s %.0f mm' % (ref, rad))
    todo = left
    if not todo: break
  over = far

  # 4 layers, the inner planes, the outline
  board.SetCopperLayerCount(4)
  def plane(netname, layer):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net(board, netname)); z.SetIsRuleArea(False)
    o = z.Outline(); o.NewOutline()
    for px, py in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, D - 0.3), (0.3, D - 0.3)):
      o.Append(mm(X0 + px), mm(Y0 + py))
    z.SetAssignedPriority(0)
    board.Add(z)
  plane('GND', pcbnew.In1_Cu)
  plane('+3V3', pcbnew.In2_Cu)
  def seg(a, b):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(at(*a)); s.SetEnd(at(*b)); s.SetWidth(mm(0.1)); board.Add(s)
  def arc(c, a, m, b):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetArcGeometry(at(*a), at(*m), at(*b)); s.SetWidth(mm(0.1)); board.Add(s)
  r, k = CORNER, CORNER * (1 - 0.7071)
  seg((r, 0), (W - r, 0)); seg((W, r), (W, D - r)); seg((W - r, D), (r, D)); seg((0, D - r), (0, r))
  arc(None, (W - r, 0), (W - k, k), (W, r)); arc(None, (W, D - r), (W - k, D - k), (W - r, D))
  arc(None, (r, D), (k, D - k), (0, D - r)); arc(None, (0, r), (k, k), (r, 0))
  pcbnew.ZONE_FILLER(board).Fill(board.Zones())
  board.Save(BOARD)
  print('placed %d parts; far from what they serve: %s' % (len(placed), ', '.join(over) or 'none'))

if __name__ == '__main__':
  main()
