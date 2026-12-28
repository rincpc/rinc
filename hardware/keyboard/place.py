"""Makes keyboard.kicad_pcb from the schematic (after board.py): a 2-layer FR4 board, 1.6 mm, every part
placed by layout.py's numbers. Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" place.py

- The outline: the case's inside less 0.5 mm a side (layout.py), notched round the 8 case screws (the
  bottom shell's tubes pass up to the plate), holes for the 2 alignment pegs.
- Each key: its switch (top) at the key's centre, turned as layout.py says; its diode, LED and resistor on
  the bottom, placed in the switch's own frame so they turn with it; its stabilizer's cut-outs.
- The logic (74HC595, 74HC165s, pull-downs) in the back strip behind the first row, left of the Rinc board;
  the connectors, the series resistors and the backlight's MOSFET under the space bar (the only open
  stretch of the bottom among the keys: M1's Dupont housing hangs there, the bottom bare above it); the
  indicators in the back strip at the right, over the Rinc's jack.
- The Rinc board's outline and tall parts drawn on User.1 for reference (the key board's bare back edge
  passes over its ports: check.py measures the real clearances).
- Net classes: 0.2 mm signals and 0.2 mm spaces (8 mil: any US fab), power 0.4-0.5 mm; vias 0.6 / 0.3.

Rewrites the board each run (it holds no hand work yet); refuses one marked routed (route.py)."""
import math, os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'board'))
from kicadlib import parse, find, one  # noqa: E402
import layout  # noqa: E402
from switch import SWITCH  # noqa: E402
from footprints import LED  # noqa: E402

KICAD = os.path.dirname(sys.executable)
FOOTPRINTS = os.path.join(KICAD, '..', 'share', 'kicad', 'footprints')
BOARD = os.path.join(HERE, 'keyboard.kicad_pcb')
RINC = os.path.join(HERE, '..', 'board', 'rinc-board.kicad_pcb')
X0, Y0 = layout.PAGE_ORIGIN
MARK = 8  # the title block's ninth comment marks a routed board (as route.py does on the Rinc board)

# a key's bottom parts in the switch's native frame (pins north, LED window south): (x, y, turn). The diode
# beside the right peg and the resistor beside the centre post, so in the first row (turned 180) only the
# LED (0.28) passes over the Rinc's USB-A ports
LOCAL = {'D': (8.55, 0.3, 90), 'LED': (SWITCH['led_window'][0], SWITCH['led_window'][1], 180), 'R': (-3.0, 1.9, 90)}
# the logic in the back strip, left of the Rinc board: ref -> (x, y, rotation), bottom side
LY = 6.4
LOGIC = {'U1': (24.0, LY, 90), 'U2': (62.0, LY, 90), 'U3': (128.0, LY, 90),
  'C1': (16.5, LY, 90), 'C2': (54.5, LY, 90), 'C3': (120.5, LY, 90)}
PACKS = [(46.0, 4.6), (46.0, 8.2), (112.0, 4.6), (112.0, 8.2)]  # the 4 pull-down arrays (R101-R104)
# under the space bar, left of its switch: the production connector, the MOSFET, the bulk caps
SPACE = {'J1': (108.0, 101.0, 0), 'Q1': (118.0, 92.0, 0), 'C4': (100.0, 92.5, 0), 'C5': (124.0, 97.0, 90)}
# M1's J2: a right-angle header on the bottom right of the space bar's switch, its pins pointing back, its
# row at J2_ROW; the jumper's housing hangs back from it, the board's bottom bare above it (check.py)
J2_X0, J2_ROW = 158.0, 104.0   # (its pins' tails clear of the space bar's stabilizer wire at y 101.3)
SERIES = (147.5, 92.0)   # the 6 series resistors: 2 columns of 3 between the space bar's switch and J2

def mm(v): return pcbnew.FromMM(v)
def at(x, y): return pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
def back(p): return pcbnew.ToMM(p.x) - X0, pcbnew.ToMM(p.y) - Y0

def netlist():
  out = os.path.join(HERE, 'place-netlist.tmp')
  subprocess.run([os.path.join(KICAD, 'kicad-cli.exe'), 'sch', 'export', 'netlist', '-o', out,
    os.path.join(HERE, 'keyboard.kicad_sch')], check=True, capture_output=True)
  n = parse(open(out, encoding='utf-8').read())
  os.remove(out)
  comps = {}
  for c in find(one(n, 'components'), 'comp'):
    ref = one(c, 'ref')[1]
    fields = {one(x, 'name')[1]: (x[2] if len(x) > 2 else '') for x in find(one(c, 'fields') or [], 'field')
      if one(x, 'name')[1] not in ('Footprint', 'Reference', 'Value', 'Datasheet')}
    comps[ref] = dict(value=one(c, 'value')[1], footprint=one(c, 'footprint')[1], fields=fields,
      path=one(one(c, 'sheetpath'), 'tstamps')[1] + one(c, 'tstamps')[1])
  pads = {}
  for x in find(one(n, 'nets'), 'net'):
    for node in find(x, 'node'): pads[(one(node, 'ref')[1], one(node, 'pin')[1])] = one(x, 'name')[1]
  return comps, pads

def load(fpid):
  lib, name = fpid.split(':')
  path = os.path.join(HERE, 'keyboard.pretty') if lib == 'keyboard' else os.path.join(FOOTPRINTS, lib + '.pretty')
  f = pcbnew.FootprintLoad(path, name)
  assert f, fpid
  f.SetFPID(pcbnew.LIB_ID(lib, name))
  return f

def turn(x, y, deg):
  """a point of the switch's frame turned as KiCad turns a footprint (counterclockwise on screen, y down)"""
  a = math.radians(deg)
  return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)

def put(f, x, y, rot, bottom=False):
  if bottom and not f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
  f.SetPosition(at(x, y)); f.SetOrientationDegrees(rot % 360)

def pad_at(f, number):
  return back(next(p for p in f.Pads() if p.GetNumber() == number).GetPosition())

def orient(f, x, y, want, bottom=True, turns=(0, 90, 180, 270)):
  """placed at (x, y) on the bottom, turned whichever of turns puts its pads nearest where wanted"""
  best = None
  for rot in turns:
    put(f, x, y, rot, bottom)
    d = sum(math.dist(pad_at(f, n), w) for n, w in want.items())
    if best is None or d < best[0]: best = (d, rot)
  put(f, x, y, best[1], bottom)

def outline_poly():
  """the board's outline: the inside of the case less 0.5, with a notch at each screw, open to the nearest
  edge (corner screws to both): rectangles, so the bottom shell's tube (layout.TUBE) passes"""
  ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
  for x, y in ((layout.KB_X0, layout.KB_Y0), (layout.KB_X1, layout.KB_Y0), (layout.KB_X1, layout.KB_Y1), (layout.KB_X0, layout.KB_Y1)):
    ps.Append(mm(X0 + x), mm(Y0 + y))
  cut = pcbnew.SHAPE_POLY_SET()
  r = layout.KB_NOTCH
  for sx, sy in layout.SCREWS:
    x0, x1, y0, y1 = sx - r, sx + r, sy - r, sy + r
    if sx - layout.KB_X0 < 10: x0 = layout.KB_X0 - 1
    if layout.KB_X1 - sx < 10: x1 = layout.KB_X1 + 1
    if sy - layout.KB_Y0 < 10: y0 = layout.KB_Y0 - 1
    if layout.KB_Y1 - sy < 10: y1 = layout.KB_Y1 + 1
    cut.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): cut.Append(mm(X0 + x), mm(Y0 + y))
  ps.BooleanSubtract(cut)
  return ps

def draw_poly(board, ps, layer, width=0.05):
  for i in range(ps.OutlineCount()):
    ol = ps.Outline(i)
    n = ol.PointCount()
    for k in range(n):
      a, b = ol.CPoint(k), ol.CPoint((k + 1) % n)
      s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
      s.SetStart(pcbnew.VECTOR2I(a.x, a.y)); s.SetEnd(pcbnew.VECTOR2I(b.x, b.y)); s.SetWidth(mm(width)); board.Add(s)

def rect(board, x0, y0, x1, y1, layer, width=0.1):
  s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetLayer(layer)
  s.SetStart(at(x0, y0)); s.SetEnd(at(x1, y1)); s.SetWidth(mm(width)); board.Add(s)

def keepout(board, name, x0, y0, x1, y1):
  k = pcbnew.ZONE(board)
  k.SetIsRuleArea(True); k.SetZoneName(name); k.SetLayer(pcbnew.B_Cu)
  k.SetDoNotAllowFootprints(True); k.SetDoNotAllowTracks(False); k.SetDoNotAllowVias(False)
  k.SetDoNotAllowPads(False); k.SetDoNotAllowZoneFills(False)
  o = k.Outline(); o.NewOutline()
  for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(mm(X0 + x), mm(Y0 + y))
  board.Add(k)

def rinc_parts():
  """the Rinc board's footprints' boxes (case coordinates) by reference, from its own board file"""
  b = pcbnew.LoadBoard(RINC)
  out = {}
  for f in b.GetFootprints():
    bb = f.GetBoundingBox(False)
    out[f.GetReference()] = (pcbnew.ToMM(bb.GetLeft()) - 100 + layout.RINC_X0, pcbnew.ToMM(bb.GetTop()) - 80 + layout.RINC_Y0,
      pcbnew.ToMM(bb.GetRight()) - 100 + layout.RINC_X0, pcbnew.ToMM(bb.GetBottom()) - 80 + layout.RINC_Y0)
  return out

def classes(board):
  ds = board.GetDesignSettings()
  ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15); ds.m_ViasMinSize = mm(0.6); ds.m_MinThroughDrill = mm(0.3)
  ds.m_CopperEdgeClearance = mm(0.3); ds.m_HoleClearance = mm(0.25); ds.m_HoleToHoleMin = mm(0.25)
  ns = ds.m_NetSettings
  d = ns.GetDefaultNetclass()
  d.SetTrackWidth(mm(0.2)); d.SetClearance(mm(0.2)); d.SetViaDiameter(mm(0.6)); d.SetViaDrill(mm(0.3))
  for name, width, nets in (('Power', 0.5, ('VBUS', 'GND', 'BL_K')), ('Logic', 0.3, ('+3V3',))):
    nc = pcbnew.NETCLASS(name)
    nc.SetTrackWidth(mm(width)); nc.SetClearance(mm(0.2)); nc.SetViaDiameter(mm(0.7)); nc.SetViaDrill(mm(0.35))
    ns.SetNetclass(name, nc)
    for n in nets: ns.SetNetclassPatternAssignment(n, name)
  board.SynchronizeNetsAndNetClasses(True)

def project():
  """the .kicad_pro's rules (Trouting and kicad-cli read them there; pcbnew's Save writes only some): the fab's
  minimums (6 mil track and space at least, 0.3 mm drills; ordering.md), and one check eased: a reverse-mount
  LED's hole lies inside its switch's courtyard by design (the light goes up through it)"""
  import json
  path = BOARD.replace('.kicad_pcb', '.kicad_pro')
  p = json.load(open(path, encoding='utf-8'))
  ds = p['board']['design_settings']
  ds['rules'].update(min_clearance=0.15, min_track_width=0.15, min_via_diameter=0.6, min_through_hole_diameter=0.3,
    min_hole_clearance=0.25, min_hole_to_hole=0.25, min_copper_edge_clearance=0.3, min_via_annular_width=0.13)
  ds['rule_severities']['npth_inside_courtyard'] = 'ignore'
  with open(path, 'w', encoding='utf-8', newline='\n') as f: json.dump(p, f, indent=2); f.write('\n')
  # an LED's light hole is drilled (a 1.5 x 2.4 slot), not the routed outline: copper keeps the hole clearance
  # (0.25, 10 mil at the fab) from it, as from any hole, not the outline's 0.3 (Trouting routes to 0.25)
  with open(BOARD.replace('.kicad_pcb', '.kicad_dru'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('(version 1)\n\n'
      '# written by place.py\n'
      '(rule "npth hole to copper"\n'
      '  (condition "A.Type == \'Pad\' && A.Pad_Type == \'NPTH, mechanical\'")\n'
      '  (constraint edge_clearance (min 0.25mm)))\n\n'
      '# the LEDs\' pads keep %smm from their own light cut-out (routed), as footprints.py draws them\n'
      '(rule "LED pads to their cut-out"\n'
      '  (condition "A.Type == \'Pad\' && A.memberOfFootprint(\'LED*\')")\n'
      '  (constraint edge_clearance (min %smm)))\n' % (LED['edge_clear'], LED['edge_clear']))

def tidy_refs(board, margin=0.2):
  """each visible reference on the silkscreen clear of every pad's mask, every cut-out and edge, and the other
  references: kept where the footprint puts it, else moved beside its courtyard, else hidden (DRC's silk checks)"""
  pads = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
  edges = []
  for f in board.GetFootprints():
    for p in f.Pads():
      b = p.GetBoundingBox(); b.Inflate(mm(margin))
      for layer, cu in ((pcbnew.F_SilkS, pcbnew.F_Cu), (pcbnew.B_SilkS, pcbnew.B_Cu)):
        if p.IsOnLayer(cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: pads[layer].append(b)
    for g in f.GraphicalItems():
      if g.GetLayer() == pcbnew.Edge_Cuts:
        b = g.GetBoundingBox(); b.Inflate(mm(margin)); edges.append(b)
  for d in board.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
      b = d.GetBoundingBox(); b.Inflate(mm(margin)); edges.append(b)
  taken = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
  moved = hidden = 0
  for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    r = f.Reference()
    if not r.IsVisible(): continue
    layer = r.GetLayer()
    if layer not in pads: continue
    c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    cb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    home = r.GetPosition()
    h = r.GetBoundingBox().GetHeight(); w = r.GetBoundingBox().GetWidth()
    cands = [home] + [pcbnew.VECTOR2I(int(x), int(y)) for x, y in (
      (cb.GetCenter().x, cb.GetTop() - h / 2 - mm(0.2)), (cb.GetCenter().x, cb.GetBottom() + h / 2 + mm(0.2)),
      (cb.GetLeft() - w / 2 - mm(0.2), cb.GetCenter().y), (cb.GetRight() + w / 2 + mm(0.2), cb.GetCenter().y))]
    for i, pos in enumerate(cands):
      r.SetPosition(pos)
      bb = r.GetBoundingBox()
      if not any(bb.Intersects(b) for b in pads[layer] + edges + taken[layer]):
        taken[layer].append(bb); moved += i > 0; break
    else:
      r.SetPosition(home); r.SetVisible(False); hidden += 1
  return moved, hidden

def free_spot(board, t, margin=0.4):
  """puts a bottom-side text where it covers no bottom pad, courtyard or cut-out: the first free place on a
  1 mm grid from the front left (so the silkscreen is never clipped by the mask)"""
  def grow(b):
    b = pcbnew.BOX2I(b.GetOrigin(), b.GetSize()); b.Inflate(mm(margin)); return b
  blocks = []
  for f in board.GetFootprints():
    for p in f.Pads():
      if p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH): blocks.append(grow(p.GetBoundingBox()))
    c = f.GetCourtyard(pcbnew.B_CrtYd)
    if c.OutlineCount(): blocks.append(grow(c.BBox()))
    for g in f.GraphicalItems():
      if g.GetLayer() == pcbnew.Edge_Cuts: blocks.append(grow(g.GetBoundingBox()))
  for d in board.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts: blocks.append(grow(d.GetBoundingBox()))
  for y in range(int(layout.KB_Y1) - 3, int(layout.KB_Y0) + 3, -1):
    for x in range(int(layout.KB_X0) + 3, int(layout.KB_X1) - 3):
      t.SetPosition(at(x, y))
      bb = t.GetBoundingBox()
      if not any(bb.Intersects(b) for b in blocks): return x, y
  raise AssertionError('no free place for the title on the bottom')

def main():
  if os.path.exists(BOARD):
    old = pcbnew.LoadBoard(BOARD)
    assert not old.GetTitleBlock().GetComment(MARK).startswith('routed'), 'routed: place.py would throw the routing away'
  comps, pads = netlist()
  board = pcbnew.NewBoard(BOARD)
  board.SetCopperLayerCount(2)
  ds = board.GetDesignSettings(); ds.SetBoardThickness(mm(1.6))
  tb = board.GetTitleBlock()
  tb.SetTitle('Rinc keyboard: key board'); tb.SetRevision('A'); tb.SetDate('2026-12-27'); tb.SetCompany('Context Free LLC')
  tb.SetComment(0, 'CC0. Written by place.py from layout.py and switch.py (hardware/keyboard)')
  nets = {}
  def net(name):
    if name not in nets:
      n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]
  placed = {}
  for ref, c in sorted(comps.items()):
    f = load(c['footprint']); board.Add(f)
    f.SetReference(ref); f.SetValue(c['value']); f.SetPath(pcbnew.KIID_PATH(c['path']))
    for k, v in c['fields'].items(): f.SetField(k, v)
    for p in f.Pads():
      name = pads.get((ref, p.GetNumber()))
      if name: p.SetNet(net(name))
    placed[ref] = f
  classes(board)

  # the keys
  ks = layout.keys()
  for n, k in enumerate(ks, start=1):
    rot = k['rot']
    put(placed['SW%d' % n], k['cx'], k['cy'], rot)
    for kind, ref in (('D', 'D%d' % n), ('LED', 'LED%d' % n), ('R', 'R%d' % n)):
      lx, ly, lrot = LOCAL[kind]
      dx, dy = turn(lx, ly, rot)
      put(placed[ref], k['cx'] + dx, k['cy'] + dy, rot + lrot, bottom=True)
    # the diode's anode toward the socket's pin-2 pad, the LED's cathode toward its resistor
    sw = placed['SW%d' % n]
    pin2 = [back(p.GetPosition()) for p in sw.Pads() if p.GetNumber() == '2' and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD][0]
    orient(placed['D%d' % n], *back(placed['D%d' % n].GetPosition()), {'2': pin2})
    rpos = back(placed['R%d' % n].GetPosition())
    lrot = (rot + LOCAL['LED'][2]) % 360   # along the switch's LED window (9.4 x 2.7): the two turns that keep it so
    orient(placed['LED%d' % n], *back(placed['LED%d' % n].GetPosition()), {'1': rpos}, turns=(lrot, (lrot + 180) % 360))
    lk = pad_at(placed['LED%d' % n], '1')
    orient(placed['R%d' % n], *rpos, {'1': lk})
    if k['stab']: put(placed['ST%d' % n], k['cx'], k['cy'], 0)

  # the logic, the pull-downs, the indicators
  for ref, (x, y, rot) in LOGIC.items(): put(placed[ref], x, y, rot, bottom=True)
  packs = sorted((r for r, c in comps.items() if c['footprint'].endswith('R_Array_Convex_4x0603')), key=lambda r: int(r[1:]))
  for ref, (x, y) in zip(packs, PACKS): put(placed[ref], x, y, 90, bottom=True)
  ind = sorted((r for r, c in comps.items() if r.startswith('LED1') and len(r) == 6), key=lambda r: int(r[3:]))
  for ref, (x, y) in zip(ind, layout.INDICATORS):
    put(placed[ref], x, y, 0, bottom=True)
    rr = next(r for r in placed if r.startswith('R') and any(p.GetNetname() == pads[(ref, '2')] for p in placed[r].Pads()))
    put(placed[rr], x, y + 3.8, 0, bottom=True)
  # the connectors and their parts under the space bar
  for ref, (x, y, rot) in SPACE.items(): put(placed[ref], x, y, rot, bottom=True)
  # J2 (M1): its pins along x at J2_ROW, the pins (and the jumper cable's housing) pointing back
  j2 = placed['J2']
  for rot in (0, 90, 180, 270):
    put(j2, J2_X0, J2_ROW, rot, bottom=True)
    p10 = pad_at(j2, '10'); c = back(j2.GetCourtyard(pcbnew.B_CrtYd).BBox().GetCenter())
    if abs(p10[1] - J2_ROW) < 0.01 and c[1] < J2_ROW:
      if p10[0] < J2_X0: put(j2, J2_X0 + 22.86, J2_ROW, rot, bottom=True)  # its pins from J2_X0 to J2_X0 + 22.86
      break
  else: raise AssertionError('J2: no turn points its pins back')
  series = sorted((r for r in comps if r.startswith('R1') and comps[r]['value'] in ('100', '100k')), key=lambda r: int(r[1:]))
  for i, ref in enumerate(series): put(placed[ref], SERIES[0] + 3.0 * (i // 3), SERIES[1] + 2.5 * (i % 3), 0, bottom=True)

  # pegs: NPTH holes for the top shell's alignment pegs
  for i, (x, y) in enumerate(layout.PEGS):
    f = pcbnew.FootprintLoad(os.path.join(FOOTPRINTS, 'MountingHole.pretty'), 'MountingHole_3.2mm_M3')
    f.SetReference('PEG%d' % (i + 1)); f.SetValue('peg'); board.Add(f); put(f, x, y, 0)
    f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True); f.SetBoardOnly(True)
    f.Reference().SetVisible(False)
    for pad in f.Pads():   # the peg's sliding fit (layout.PEG_HOLE), not the M3 hole's 3.2
      pad.SetDrillSize(pcbnew.VECTOR2I(mm(layout.PEG_HOLE), mm(layout.PEG_HOLE))); pad.SetSize(pcbnew.VECTOR2I(mm(layout.PEG_HOLE), mm(layout.PEG_HOLE)))

  # outline, the Rinc board drawn below
  draw_poly(board, outline_poly(), pcbnew.Edge_Cuts)
  rp = rinc_parts()
  rx0, ry0 = layout.RINC_X0, layout.RINC_Y0
  rect(board, rx0, ry0, rx0 + layout.RINC_W, ry0 + layout.RINC_D, pcbnew.User_1, 0.15)
  for ref in ('J1', 'J3', 'J5', 'J6', 'J9', 'J10', 'J8', 'J7', 'J2', 'SW1', 'SW2'):
    x0, y0, x1, y1 = rp[ref]; rect(board, x0, y0, x1, y1, pcbnew.User_1, 0.1)

  # silkscreen: a title on the bottom, in the back strip
  t = pcbnew.PCB_TEXT(board); t.SetText('Rinc keyboard key board rev A  CC0'); t.SetLayer(pcbnew.B_SilkS)
  t.SetTextSize(pcbnew.VECTOR2I(mm(1.5), mm(1.5))); t.SetTextThickness(mm(0.2)); t.SetMirrored(True)
  board.Add(t)
  free_spot(board, t)
  moved, hidden = tidy_refs(board)
  board.Save(BOARD)
  project()
  print('placed %d parts on %s; references moved %d, hidden %d (silk clear of pads and edges)' % (
    len(placed), os.path.basename(BOARD), moved, hidden))

if __name__ == '__main__':
  main()
