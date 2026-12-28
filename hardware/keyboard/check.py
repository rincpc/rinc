"""Interference, clearance and fit checks of the assembly: the case shells (case.py's out/*.step), the plate,
both boards and their parts (boxes.py: the parts' model boxes), the M1 cable, the POWER plunger, BOOT's pin
hole and the microSD's notch. build123d's Python, after export.py and case.py:

  <venv>/Scripts/python.exe check.py

Exits 1 on any interference or any clearance under its rule:
- layout.CLEAR (0.5) between every part and the case (a print's +-0.2 tolerance and room for moulding):
  the parts' boxes, both boards' edges, the plate's edges, the cable; the keycaps to the key opening and the
  screw bosses (plan); the plate and key board round the spigots and tubes; the light tubes over the key
  board. Contacts by design are left out: the Rinc board on its standoffs, the plate between the bosses and
  tubes (foam), the pegs' locating fits (layout.PEG_FIT, case.STANDOFF_PEG: reported, not CLEAR).
- the ports: their faces case.PORT_CLR from every opening's edge; how far each face is inside the case's
  outside where its plug meets it; each plug's overmold free in front of it.
- the POWER plunger: its fits, gap, travel and stops, its drop-in at the split; BOOT's pin hole on its
  actuator; the microSD: a fingernail reaches the card's over-stroke through the slot, the ejected card
  stands out of the wall (Hirose's travel, case.SD_TRAVEL); the back wall closed under the plugs.
- the Rinc board's parts under the key board (CLEAR), its warm parts 2.0 under the key board and its parts
  (HEAT_GAP: air, no foam); the screw tubes against the parts; the cable's route (CLEAR from every part).
- the numbers: the front edge's, home row's and back's heights, the depth, the slope.
Boxes are conservative: a part's box is bigger than the part, so a reported gap is the least there is."""
import math, os, sys
import build123d as bd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
import boxes   # noqa: E402
import case    # noqa: E402
from switch import SWITCH  # noqa: E402

OUT = os.path.join(HERE, 'out')
CLEAR = layout.CLEAR
EPS = 0.02          # a grown solid touching a shell within this counts as clear (the boxes' rounding)
PORTS = ('J1', 'J3', 'J5', 'J6', 'J9', 'J10', 'J8', 'J7', 'SW1', 'SW2')
WARM = ('U2', 'U4', 'U5', 'U6', 'Q2')   # the 3.3 V regulator, the hub, the port switches, the over-voltage FET
HEAT_GAP = 2.0
SD_EJECT_MIN = 1.5   # the ejected card past the wall's outside (mm), to pull with a nail or pinch in the mouth
problems = []

def bad(msg):
  problems.append(msg); print('   PROBLEM: ' + msg)

def overlap(a, b):
  return a[0] < b[3] and b[0] < a[3] and a[1] < b[4] and b[1] < a[4]

def plan_gap(a, b):
  dx = max(b[0] - a[3], a[0] - b[3], 0); dy = max(b[1] - a[4], a[1] - b[4], 0)
  return math.hypot(dx, dy)

def grow(b, d, dz=None):
  dz = d if dz is None else dz
  return (b[0] - d, b[1] - d, b[2] - dz, b[3] + d, b[4] + d, b[5] + dz)

def sloped(x0, y0, x1, y1, zb, t, r=0.0):
  """a slab along the key board's slope: zb(y) its underside, t thick; its corners rounded r in plan (a grown
  outline's corners are round: its points all the same distance from the outline)"""
  cy = (y0 + y1) / 2
  w, d = x1 - x0, (y1 - y0) / math.cos(math.radians(layout.SLOPE))
  shape = bd.extrude(bd.RectangleRounded(w, d, r), amount=t / 2, both=True) if r > 0.01 else bd.Box(w, d, t)
  return bd.Pos((x0 + x1) / 2, cy, zb(cy) + t / 2) * bd.Rot(-layout.SLOPE, 0, 0) * shape

def kb_slab(g=0.0, fit=0.0):
  """the key board, its outline grown g (in plan), its notches shrunk g and peg holes shrunk fit"""
  s = sloped(layout.KB_X0 - g, layout.KB_Y0 - g, layout.KB_X1 + g, layout.KB_Y1 + g, layout.kb_bottom_z, layout.KB_T, g)
  for x, y in layout.SCREWS: s -= case.cyl(x, y, 0, 40, 2 * (layout.KB_NOTCH - g))
  for x, y in layout.PEGS: s -= case.cyl(x, y, 0, 40, layout.PEG_HOLE - 2 * fit)
  return s

def plate_slab(g=0.0, fit=0.0):
  t = SWITCH['plate_thickness']
  s = sloped(layout.PLATE_X0 - g, layout.PLATE_Y0 - g, layout.PLATE_X1 + g, layout.PLATE_Y1 + g, lambda y: layout.plate_top_z(y) - t, t, g)
  for x, y in layout.SCREWS:   # the lobes round the back screws (plate.py)
    if y < layout.PLATE_Y0:
      s += sloped(x - 4.5 - g if x > 5 else layout.PLATE_X0 - g, layout.KB_Y0 - g, x + 4.5 + g, layout.PLATE_Y0 + 1, lambda y: layout.plate_top_z(y) - t, t, g)
  for x, y in layout.SCREWS: s -= case.cyl(x, y, 0, 40, layout.PLATE_HOLE - 2 * g)
  for x, y in layout.PEGS: s -= case.cyl(x, y, 0, 40, layout.PEG_HOLE - 2 * fit)
  return s

def hits(solid, shells, tol=EPS):
  return sum((solid & s).volume for s in shells) > tol

def main():
  data, parts, kb_bottom = boxes.load()
  top = bd.import_step(os.path.join(OUT, 'case_top.step'))
  bottom = bd.import_step(os.path.join(OUT, 'case_bottom.step'))
  shells = (top, bottom)
  W, D, WALL = layout.INNER_W, layout.INNER_D, case.WALL
  print('walls %.1f, split z %.3f, the rule: %.2f from every part to the case' % (WALL, layout.SPLIT_Z, CLEAR))
  table = []

  # 1. parts (boxes) and the cable: none into the shells, each CLEAR from them; the least gaps measured
  near = []
  for name, p in parts.items():
    if p['board'] == 'rinc' and p['ref'] in PORTS: continue
    if p['board'] == 'keys' and (p['ref'].startswith(('ST', 'PEG')) or '#' in name): continue
    b = p['box']
    if b[5] - b[2] < 1e-3 or b[3] - b[0] < 1e-3: continue
    if hits(case.box(*grow(b, CLEAR)), shells): near.append(name)
  worst = {}
  for name, p in parts.items():
    if p['board'] == 'rinc' and p['ref'] in PORTS: continue
    if p['board'] == 'keys' and (p['ref'].startswith(('ST', 'PEG')) or '#' in name): continue
    b = p['box']
    if b[5] - b[2] < 1e-3 or b[3] - b[0] < 1e-3: continue
    if not hits(case.box(*grow(b, CLEAR + 1.0)), shells, 0): continue
    d = min(case.box(*b).distance_to(s) for s in shells)
    g = p['board']
    if d < worst.get(g, (99,))[0]: worst[g] = (d, p['ref'])
  print('1. parts to the case: %d boxes within %.2f' % (len(near), CLEAR))
  for n in near: bad('%s is within %.2f of the case' % (n, CLEAR))
  for g in ('rinc', 'keys', 'cable'):
    if g not in worst: worst[g] = (1.5, 'none nearer than')
  for g, (d, ref) in sorted(worst.items()):
    print('   least, %s: %.2f (%s)' % (g, d, ref)); table.append(('%s parts to the case (least)' % g, d, ref))

  # 2. the boards' and the plate's edges, CLEAR in plan (contacts by design left out)
  gr = CLEAR - EPS
  rinc = bd.Pos(layout.RINC_X0 + layout.RINC_W / 2, layout.RINC_Y0 + layout.RINC_D / 2, layout.RINC_Z) * bd.extrude(
    bd.RectangleRounded(layout.RINC_W + 2 * gr, layout.RINC_D + 2 * gr, gr), amount=layout.RINC_T)
  for p in data['rinc']['parts']:
    if p['ref'].startswith('MH'): rinc -= case.cyl(p['x'], p['y'], 0, 40, 6.0)   # the standoffs and pegs: fits
  for name, s in (('Rinc board', rinc), ('key board', kb_slab(CLEAR - EPS, layout.PEG_FIT - EPS)),
                  ('plate', plate_slab(CLEAR - EPS, layout.PEG_FIT - EPS))):
    v = sum((s & sh).volume for sh in shells)
    print('2. %s grown %.2f (plan): %s' % (name, CLEAR, 'clear' if v < 0.01 else 'HITS %.2f mm3' % v))
    if v >= 0.01: bad('%s within %.2f of the case' % (name, CLEAR))
  bx0, bx1, bz0, bz1, py = case.bay(parts)
  tan = math.tan(math.radians(layout.DRAFT))
  table += [('Rinc board edge to the back wall (outside the bay)', layout.RINC_Y0, 'y'),
    ('Rinc board top to the port panel above it (in the bay)', layout.SPLIT_Z - layout.RINC_Z - layout.RINC_T, 'z'),
    ('Rinc board end to the right wall', W - layout.RINC_X0 - layout.RINC_W, 'x'),
    ('plate edge to the walls (back, its top: the draft)', layout.OUTLINE_GAP - tan * (layout.plate_top_z(0) - layout.SPLIT_Z), 'plan'),
    ('key board edge to the walls (back, its top)', layout.OUTLINE_GAP - tan * (layout.kb_top_z(0) - layout.SPLIT_Z), 'plan'),
    ('spigot to the plate\'s hole / tube to the key board\'s notch', min((layout.PLATE_HOLE - layout.SPIGOT) / 2, layout.KB_NOTCH - layout.TUBE / 2), 'radial'),
    ('light tubes to the key board / the deck to the plate', min(layout.CLEAR, case.DECK_GAP), 'z')]
  print('   pegs (locating fits, radial): plate and key board %.2f, Rinc board %.2f' % (layout.PEG_FIT, (2.7 - case.STANDOFF_PEG) / 2))

  # 3. keycaps: the key opening's edge and the screw bosses (plan)
  cap = SWITCH['keycap_size'] / 2; P = SWITCH['pitch']
  ox0, oy0 = layout.KEYS_X0 - 0.5, layout.KEYS_Y0 - 0.5
  ox1, oy1 = layout.KEYS_X0 + 16 * P + 0.5, layout.KEYS_Y0 + 5 * P + 0.5
  half_w = lambda k: k['w'] * P / 2 - (P / 2 - cap)
  g = min(min(k['cx'] - half_w(k) - ox0, ox1 - k['cx'] - half_w(k), k['cy'] - cap - oy0, oy1 - k['cy'] - cap) for k in layout.keys())
  bosses = min((math.hypot(max(abs(x - k['cx']) - half_w(k), 0), max(abs(y - k['cy']) - cap, 0)) - layout.SCREW_BOSS / 2, x, y, k['legend'])
    for x, y in layout.SCREWS for k in layout.keys())
  print('3. keycaps: to the key opening %.2f; to the screw bosses %.2f (boss %g, %g by %s)' % ((g,) + bosses))
  table += [('keycaps to the key opening (plan)', g, ''), ('keycaps to the screw bosses (plan)', bosses[0], 'boss (%g, %g)' % bosses[1:3])]
  if g < CLEAR: bad('keycaps %.2f from the key opening' % g)
  if bosses[0] < CLEAR: bad('keycaps %.2f from a screw boss' % bosses[0])

  # 4. the ports
  print('4. ports: faces in their openings (%.2f round), the face to the outside where the plug meets it' % case.PORT_CLR)
  for ref, kind in case.BAY + [(case.JACK, 'jack'), ('J7', 'microSD')]:
    x0, y0, z0, x1, y1, z1 = case.face(parts, ref)
    if ref == 'J7':
      v = hits(case.box(x1 - 3, y0 - case.PORT_CLR + EPS, z0 - case.PORT_CLR + EPS, W - EPS, y1 + case.PORT_CLR - EPS, z1 + case.PORT_CLR - EPS), shells)
      depth = W + WALL - x1
      print('   %-4s %-7s face %s inside the wall; the connector\'s face %.2f inside the wall\'s outside, %.2f inside its inside (the card\'s path: 5.)' % (
        ref, kind, 'clear' if not v else 'HITS', depth, W - x1))
      if v: bad('%s slot' % ref)
      continue
    clear_ = not hits(case.box(x0 - case.PORT_CLR + EPS, -WALL - 6, z0 - case.PORT_CLR + EPS, x1 + case.PORT_CLR - EPS, y1, z1 + case.PORT_CLR - EPS), shells)
    if kind == 'jack':
      inside = y0 + WALL
      env = 'its plug meets the wall\'s outside'
    else:
      w, h = case.OVERMOLD[kind]; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
      free = not hits(case.box(cx - w / 2 + EPS, -WALL - 6, cz - h / 2 + EPS, cx + w / 2 - EPS, min(py, y0) - EPS, cz + h / 2 - EPS), shells)
      inside = max(y0 - py, 0.0)
      env = 'overmold %gx%g %s, %s the panel' % (w, h, 'free' if free else 'BLOCKED', 'stops %.2f short of the face at' % inside if y0 > py else 'face %.2f proud of' % (py - y0))
      if not free: bad('%s overmold blocked' % ref)
    print('   %-4s %-7s %s; face %.2f inside the outside; %s' % (ref, kind, 'clear' if clear_ else 'HITS', inside, env))
    table.append(('%s %s face inside the outside where the plug meets it' % (ref, kind), inside, ''))
    if not clear_: bad('%s opening' % ref)
    if inside > 0.5: bad('%s face %.2f inside' % (ref, inside))

  # 5. POWER plunger, BOOT, microSD notch
  print('5. buttons and the card')
  cuts, panel, pad, plg, _ = case.openings(parts)
  rad_pin, rad_fl = (case.PLG_HOLE - case.PLG_PIN) / 2, (case.PLG_CAVITY - case.PLG_FLANGE) / 2
  press = case.PLG_GAP + case.SWITCH_TRAVEL
  over = case.PLG_STOP - press
  webs = (plg['cavity'][0] - W, plg['pad_face'] - plg['cavity'][1])
  yc, zc = plg['axis']
  def chord(d): return 2 * math.sqrt(max((d / 2) ** 2 - (zc - layout.SPLIT_Z) ** 2, 0))
  print('   POWER plunger: pin %.1f in %.1f (%.2f a side), flange %.1f x %.1f in %.1f (%.2f a side); gap to the actuator %.2f, '
    'clicks at %.2f, stop at %.2f (overtravel %.2f), %.2f proud at rest, %.2f at the stop; webs %.1f in, %.1f out; '
    'axis %.3f from the split (chords %.2f, %.2f: drops in)' % (case.PLG_PIN, case.PLG_HOLE, rad_pin, case.PLG_FLANGE, case.PLG_FLANGE_T,
    case.PLG_CAVITY, rad_fl, case.PLG_GAP, press, case.PLG_STOP, over, case.PLG_PROUD, case.PLG_PROUD - case.PLG_STOP, webs[0], webs[1],
    zc - layout.SPLIT_Z, chord(case.PLG_HOLE), chord(case.PLG_CAVITY)))
  for ok, msg in ((rad_pin >= 0.2, 'pin fit'), (rad_fl >= 0.3, 'flange fit'), (over >= 0.1, 'stop before the click'),
                  (case.PLG_PROUD - case.PLG_STOP >= 0, 'pin sinks below the pad at the stop'), (min(webs) >= 1.0, 'webs under 1.0'),
                  (chord(case.PLG_HOLE) > case.PLG_PIN and chord(case.PLG_CAVITY) > case.PLG_FLANGE, 'no drop-in at the split')):
    if not ok: bad('POWER plunger: ' + msg)
  plunger, _ = case.plunger(plg)
  rest = bd.Pos(plg['inner_end'], yc, zc) * bd.Rot(0, 90, 0) * plunger
  pressed = bd.Pos(-case.PLG_STOP, 0, 0) * rest
  v_rest, v_pressed = sum((rest & s).volume for s in shells), sum((pressed & s).volume for s in shells)
  sw2 = case.box(*parts['rinc:SW2']['box'])
  print('   the plunger in the case: at rest %.3f mm3 in the shells, %.2f from SW2; at the stop %.3f mm3' % (v_rest, rest.distance_to(sw2), v_pressed))
  if v_rest > 0.01 or v_pressed > 0.01: bad('POWER plunger hits the case')
  x0, y0, z0, x1, y1, z1 = parts['rinc:SW1']['box']
  web = bx0 - ((x0 + x1) / 2 + case.BOOT_HOLE / 2)
  print('   BOOT: a %.1f hole on the actuator, %.2f deep to it from the outside (a paper clip); %.2f of wall to the bay' % (case.BOOT_HOLE, y0 + WALL, web))
  if web < 0.8: bad('BOOT hole too near the bay')
  # the back wall in the bottom shell, under the port bay: open only where the plugs' overmolds need
  slab = case.box(bx0, -WALL + 0.2, case.FLOOR, bx1, -0.2, layout.SPLIT_Z - 0.01)
  open_ = (slab.volume - (slab & bottom).volume) / (WALL - 0.4)
  om = None
  for _, ox0, oz0, ox1, oz1 in case.overmolds(parts):
    b = case.box(ox0, -WALL + 0.2, oz0, ox1, -0.2, oz1)
    om = b if om is None else om + b
  need = (om & slab).volume / (WALL - 0.4)
  print('   the back wall under the port bay (bottom shell): %.0f mm2 open, the plugs\' overmolds %.0f mm2: %s' % (
    open_, need, 'closed elsewhere' if open_ <= need + 1 else 'MORE OPEN'))
  if open_ > need + 1: bad('the bottom shell is open under the port panel')
  # the microSD (Hirose DM3AT-SF-PEJM5 push-push): the card's end from the connector's face
  yc, zc, fx = case.sd(parts)
  out_x = W + WALL
  t = case.SD_TRAVEL
  xo, xl, xe = fx + t['overstroke'], fx + t['latched'], fx + t['ejected']
  hw = case.SD_CARD_W / 2
  nail = case.box(xo, yc - hw, zc - 0.5, out_x + 15, yc + hw, zc + 0.5)
  card = case.box(fx, yc - hw, zc - 0.4, xe, yc + hw, zc + 0.4)
  v_nail, v_card = sum((nail & sh).volume for sh in shells), sum((card & sh).volume for sh in shells)
  # a fingertip: a sphere of 8 mm radius coming in along the card's axis, how far its front gets
  reach = None
  for i in range(0, 120):
    x = out_x + 8 - i * 0.1
    ball = bd.Pos(x, yc, zc) * bd.Sphere(8.0)
    if sum((ball & sh).volume for sh in shells) > 0.01: reach = x - 8 + 0.1; break
  print('   microSD: the card\'s end, from the wall\'s outside: over-stroke %.2f in (a nail through the %.1f x %.1f slot: %s), '
    'latched %.2f in, ejected %.2f out (%.2f past the mouth\'s throat); the card\'s path %s; a fingertip (R 8) reaches %.2f in, '
    '%s' % (out_x - xo, case.SD_SLOT[0], case.SD_SLOT[1], 'clear' if v_nail < 0.01 else 'BLOCKED',
    out_x - xl, xe - out_x, xe - (out_x - case.SD_FLARE[2]), 'clear' if v_card < 0.01 else 'BLOCKED',
    out_x - reach, 'its pad must give %.2f more' % (reach - xo) if reach > xo else 'to the over-stroke'))
  table.append(('microSD: the ejected card past the wall\'s outside', xe - out_x, 'a nail pushes %.2f in to release' % (out_x - xo)))
  if v_nail > 0.01: bad('a fingernail cannot reach the microSD card\'s over-stroke')
  if v_card > 0.01: bad('the microSD card\'s path is blocked')
  if xe - out_x < SD_EJECT_MIN: bad('the ejected microSD card stands out only %.2f' % (xe - out_x))
  if xl > out_x: bad('the latched microSD card stands proud of the wall')

  # 6. the Rinc board's parts under the key board; screw tubes; the cable
  rparts = [p for p in parts.values() if p['board'] == 'rinc' and not p['bottom'] and p['ref'] != 'J2']
  kparts = [p for p in parts.values() if p['board'] == 'keys' and p['bottom'] and not p['ref'].startswith(('ST', 'PEG'))]
  best_plane, best_part = (99, None), (99, None, None)
  for r in rparts:
    rb = r['box']
    if rb[5] - rb[2] < 1e-3: continue
    gp = min(kb_bottom(rb[1]), kb_bottom(rb[4])) - rb[5]
    if gp < best_plane[0]: best_plane = (gp, r['ref'])
    for k in kparts:
      if overlap(rb, k['box']) and k['box'][2] - rb[5] < best_part[0]: best_part = (k['box'][2] - rb[5], r['ref'], k['ref'])
  print('6. Rinc parts under the key board: %.2f to its underside (%s), %.2f to its parts (%s under %s)' % (
    best_plane[0], best_plane[1], best_part[0], best_part[1], best_part[2]))
  table += [('Rinc parts to the key board\'s underside (least)', best_plane[0], best_plane[1]),
    ('Rinc parts to the key board\'s parts above them (least)', best_part[0], '%s under %s' % best_part[1:])]
  if best_plane[0] < CLEAR or best_part[0] < CLEAR: bad('Rinc parts within %.2f of the key board' % CLEAR)
  # heat: the warm parts' air gap to whatever is above them (the key board or its parts); the foam pockets
  # are in front of the dam, so nothing is pressed on them
  for ref in WARM:
    rb = parts['rinc:' + ref]['box']
    g = min(kb_bottom(rb[1]), kb_bottom(rb[4])) - rb[5]; what = 'the key board'
    for k in kparts:
      if overlap(rb, k['box']) and k['box'][2] - rb[5] < g: g, what = k['box'][2] - rb[5], k['ref']
    print('   warm %-3s (top z %.2f, case x %.0f y %.0f): %.2f of air to %s' % (ref, rb[5], (rb[0] + rb[3]) / 2, (rb[1] + rb[4]) / 2, g, what))
    table.append(('heat: %s to what is above it (air)' % ref, g, what))
    if g < HEAT_GAP: bad('%s has %.2f of air above it' % (ref, g))
  if case.DAM_Y < layout.RINC_Y0 + layout.RINC_D: bad('the foam pockets reach under the Rinc board')
  worst = (99, None, None)
  for x, y in layout.SCREWS:
    tube = (x - layout.TUBE / 2, y - layout.TUBE / 2, 0, x + layout.TUBE / 2, y + layout.TUBE / 2, 0)
    for name, p in parts.items():
      if p['ref'].startswith(('ST', 'PEG')) or '#' in name: continue
      if p['box'][2] > layout.plate_top_z(y): continue
      gp = plan_gap(tube, p['box'])
      if gp < worst[0]: worst = (gp, '(%g, %g)' % (x, y), '%s:%s' % (p['board'], p['ref']))
    half = SWITCH['housing_body'] / 2
    for k in layout.keys():
      gp = plan_gap(tube, (k['cx'] - half, k['cy'] - half, 0, k['cx'] + half, k['cy'] + half, 0))
      if gp < worst[0]: worst = (gp, '(%g, %g)' % (x, y), 'switch %s' % k['legend'])
  print('   screw tubes (%.1f) to the nearest part below the plate: %.2f (%s to %s)' % ((layout.TUBE,) + worst))
  table.append(('screw tubes to parts (plan)', worst[0], worst[2]))
  if worst[0] < CLEAR: bad('screw tube %.2f from a part' % worst[0])
  segs, length = boxes.cable(parts)
  cw = (99, None)
  for name, b in segs:
    for p in parts.values():
      if p['board'] == 'cable' or p['ref'] in ('J2', 'J2 cable') or (p['board'] == 'keys' and (p['ref'].startswith(('ST', 'PEG')))): continue
      pb = p['box']
      if pb[5] - pb[2] < 1e-3: continue
      if overlap(b, pb) and pb[2] >= b[5] - 1e-6: gz = pb[2] - b[5]
      elif overlap(b, pb) and pb[5] <= b[2] + 1e-6: gz = b[2] - pb[5]
      elif overlap(b, pb): gz = -1
      else: continue
      if gz < cw[0]: cw = (gz, '%s over the %s' % (p['ref'], name))
  print('   M1 cable: %.0f mm between the housings (from the Rinc board\'s J2 under it, over the dam, on the floor ribs, up '
    'into the key board\'s J2 under the space bar); least gap to a part above or below it %.2f (%s)' % (length, cw[0], cw[1]))
  table.append(('M1 cable to parts above or below it (least)', cw[0], cw[1]))
  if cw[0] < CLEAR: bad('the cable is within %.2f of a part' % CLEAR)

  # 7. the numbers: heights from the desk (no feet), the depth, the slope
  P = SWITCH['pitch']
  home = layout.KEYS_Y0 + 2.5 * P
  cap_top = layout.kb_top_z(home) + SWITCH['keycap_bottom'] + SWITCH['keycap_height']
  front, back_ = case.deck_top(layout.INNER_D + WALL), case.deck_top(-WALL)
  print('7. the case: outside %.1f wide x %.1f deep (the POWER pad %.1f more), slope %.1f degrees; front edge %.2f high, back %.2f; '
    'the home row\'s key tops %.2f (OEM R3 caps, est.; add the feet); the key board %.2f..%.2f (underside, back..front)' % (
    layout.INNER_W + 2 * WALL, layout.INNER_D + 2 * WALL, case.PLG_PAD_H, layout.SLOPE, front, back_, cap_top,
    layout.kb_bottom_z(layout.KB_Y0), layout.kb_bottom_z(layout.KB_Y1)))

  print('\nclearances (the rule %.2f):' % CLEAR)
  for name, v, note in table: print('  %-62s %6.2f  %s' % (name, v, note))
  print('%s' % ('OK: no interference, every clearance kept' if not problems else '%d problem(s)' % len(problems)))
  return 1 if problems else 0

if __name__ == '__main__':
  sys.exit(main())
