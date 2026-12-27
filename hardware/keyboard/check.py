"""Interference and clearance checks of the assembly: the case shells (case.py's out/*.step), the plate, both
boards and their parts (boxes.py: the parts' model boxes). build123d's Python, after export.py and case.py:

  <venv>/Scripts/python.exe check.py

Reports, and exits 1 on any interference:
- every part box, both boards and the plate that cuts into either shell (volume)
- the Rinc board's parts under the key board: the least vertical gap to the key board's underside and to
  its bottom-side parts (the sockets, the logic), where they overlap in plan
- each screw's tube and spigot against the parts of both boards (plan distance)
- the Rinc board's edges against the walls' insides (drafted) and the ports against their openings
- the keycaps (18 x 18 on the switch's top) against the key opening's edge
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
K = math.tan(math.radians(layout.SLOPE))

def overlap(a, b):
  """the plan overlap of two boxes (x0, y0, z0, x1, y1, z1), or None"""
  if a[0] < b[3] and b[0] < a[3] and a[1] < b[4] and b[1] < a[4]: return True
  return None

def plan_gap(a, b):
  dx = max(b[0] - a[3], a[0] - b[3], 0); dy = max(b[1] - a[4], a[1] - b[4], 0)
  return math.hypot(dx, dy)

def kb_slab():
  """the key board as a solid: its outline's box, sloped, less the screws' notches and the peg holes"""
  t = layout.KB_T
  w, d = layout.KB_X1 - layout.KB_X0, layout.KB_Y1 - layout.KB_Y0
  cy = (layout.KB_Y0 + layout.KB_Y1) / 2
  slab = bd.Pos((layout.KB_X0 + layout.KB_X1) / 2, cy, layout.kb_bottom_z(cy) + t / 2) * bd.Rot(-layout.SLOPE, 0, 0) * bd.Box(w, d, t)
  for x, y in layout.SCREWS: slab -= case.cyl(x, y, 0, 40, 2 * layout.KB_NOTCH)
  for x, y in layout.PEGS: slab -= case.cyl(x, y, 0, 40, 3.2)
  return slab

def plate_slab():
  t = SWITCH['plate_thickness']
  x0, y0, x1, y1 = layout.PLATE_X0, layout.PLATE_Y0, layout.PLATE_X1, layout.PLATE_Y1
  cy = (y0 + y1) / 2
  slab = bd.Pos((x0 + x1) / 2, cy, layout.plate_top_z(cy) - t / 2) * bd.Rot(-layout.SLOPE, 0, 0) * bd.Box(x1 - x0, y1 - y0, t)
  for x, y in layout.SCREWS: slab -= case.cyl(x, y, 0, 40, layout.PLATE_HOLE)
  for x, y in layout.PEGS: slab -= case.cyl(x, y, 0, 40, layout.PEG + 0.2)
  return slab

def main():
  data, parts, kb_bottom = boxes.load()
  top = bd.import_step(os.path.join(OUT, 'case_top.step'))
  bottom = bd.import_step(os.path.join(OUT, 'case_bottom.step'))
  bad = 0
  print('walls %.1f, split z %.1f' % (case.WALL, case.SPLIT_Z))
  # 1. solids into the shells
  rinc = case.box(layout.RINC_X0, layout.RINC_Y0, layout.RINC_Z, layout.RINC_X0 + layout.RINC_W, layout.RINC_Y0 + layout.RINC_D, layout.RINC_Z + layout.RINC_T)
  for p in data['rinc']['parts']:
    if p['ref'].startswith('MH'): rinc -= case.cyl(p['x'], p['y'], 0, 40, 2.75)
  solids = [('Rinc board', rinc), ('key board', kb_slab()), ('plate', plate_slab())]
  skip = {'J1', 'J3', 'J5', 'J6', 'J9', 'J10', 'J8', 'J7', 'SW1', 'SW2'}   # the ports: checked against their openings below
  for name, p in parts.items():
    x0, y0, z0, x1, y1, z1 = p['box']
    if p['board'] == 'rinc' and p['ref'] in skip: continue
    if p['board'] == 'keys' and p['ref'].startswith(('ST', 'PEG')): continue   # cut-outs and holes, not parts
    if p['board'] == 'keys' and '#' in name: continue   # the switches: the keycaps check below
    if z1 - z0 < 1e-3 or x1 - x0 < 1e-3: continue
    solids.append((name, case.box(x0, y0, z0, x1, y1, z1)))
  hits = []
  for name, s in solids:
    for sname, shell in (('top', top), ('bottom', bottom)):
      v = (s & shell).volume
      if v > 0.01: hits.append((name, sname, v))
  print('1. into the shells: %d solids checked, %d interfering' % (len(solids), len(hits)))
  for h in hits: print('   %s into the %s shell: %.2f mm3' % h)
  bad += len(hits)
  # 2. the Rinc board's parts under the key board
  rparts = [p for p in parts.values() if p['board'] == 'rinc' and not p['bottom']]
  kparts = [p for p in parts.values() if p['board'] == 'keys' and p['bottom'] and not p['ref'].startswith(('ST', 'PEG'))]
  best_plane, best_part = (99, None), (99, None, None)
  for r in rparts:
    rb = r['box']
    if rb[5] - rb[2] < 1e-3: continue
    under = kb_bottom(max(rb[4], layout.KB_Y0)) if rb[1] < layout.KB_Y1 else 99
    under = min(kb_bottom(rb[1]), kb_bottom(rb[4]))
    g = under - rb[5]
    if g < best_plane[0]: best_plane = (g, r['ref'])
    for k in kparts:
      kb = k['box']
      if overlap(rb, kb):
        g = kb[2] - rb[5]
        if g < best_part[0]: best_part = (g, r['ref'], k['ref'])
  print('2. Rinc parts under the key board: least gap to its underside %.2f (%s); to its bottom-side parts %.2f (%s under %s)' % (
    best_plane[0], best_plane[1], best_part[0], best_part[1], best_part[2]))
  if best_plane[0] < 0 or best_part[0] < 0: bad += 1
  # 3. screws: tubes (bottom shell) and spigots (top) against the parts in plan
  worst = (99, None, None)
  for x, y in layout.SCREWS:
    tube = (x - layout.TUBE / 2, y - layout.TUBE / 2, 0, x + layout.TUBE / 2, y + layout.TUBE / 2, 0)
    for name, p in parts.items():
      if p['ref'].startswith(('ST', 'PEG')) or '#' in name: continue
      b = p['box']
      zt = layout.plate_top_z(y)
      if b[2] > zt: continue   # above the plate: the boss's business, below
      g = plan_gap(tube, b)
      if g < worst[0]: worst = (g, '(%g, %g)' % (x, y), '%s:%s' % (p['board'], p['ref']))
    half = SWITCH['housing_body'] / 2   # the switches' housings, under the plate
    for k in layout.keys():
      g = plan_gap(tube, (k['cx'] - half, k['cy'] - half, 0, k['cx'] + half, k['cy'] + half, 0))
      if g < worst[0]: worst = (g, '(%g, %g)' % (x, y), 'switch %s' % k['legend'])
  print('3. screw tubes (%.1f) to the nearest part below the plate: %.2f (%s to %s)' % ((layout.TUBE,) + worst))
  if worst[0] <= 0: bad += 1
  # 4. the Rinc board's edges and the walls; ports and their openings
  # the bottom shell's inside is W x D at the Rinc board's underside, wider above (case.inner)
  print('4. Rinc board to the walls (at its underside; the draft widens it above): back %.2f, right %.2f' % (
    layout.RINC_Y0, layout.INNER_W - layout.RINC_X0 - layout.RINC_W))
  for ref in ('J1', 'J3', 'J5', 'J6', 'J9', 'J10', 'J8', 'J7', 'SW1', 'SW2'):
    b = parts['rinc:' + ref]['box']
    v = sum((case.box(*b) & s).volume for s in (top, bottom))
    print('   %-4s %-6s %5.1f x %4.1f, z %.2f..%.2f: %s' % (ref, parts['rinc:' + ref]['value'][:6], b[3] - b[0], b[5] - b[2], b[2], b[5],
      'clear (%.1f opening clearance)' % case.PORT_CLR if v < 0.01 else 'HITS %.2f mm3' % v))
    if v >= 0.01: bad += 1
  # 5. keycaps against the key opening's edge
  cap = SWITCH['keycap_size'] / 2
  ox0, oy0 = layout.KEYS_X0 - 0.5, layout.KEYS_Y0 - 0.5
  ox1, oy1 = layout.KEYS_X0 + 16 * SWITCH['pitch'] + 0.5, layout.KEYS_Y0 + 5 * SWITCH['pitch'] + 0.5
  g = min(min(k['cx'] - k['w'] * SWITCH['pitch'] / 2 + (SWITCH['pitch'] / 2 - cap) - ox0, ox1 - (k['cx'] + k['w'] * SWITCH['pitch'] / 2 - (SWITCH['pitch'] / 2 - cap)),
              k['cy'] - cap - oy0, oy1 - k['cy'] - cap) for k in layout.keys())
  bosses = min(min(math.hypot(max(abs(x - k['cx']) - (k['w'] * SWITCH['pitch'] / 2 - (SWITCH['pitch'] / 2 - cap)), 0),
                              max(abs(y - k['cy']) - cap, 0)) - layout.SCREW_BOSS / 2 for x, y in layout.SCREWS) for k in layout.keys())
  print('5. keycaps: to the key opening\'s edge %.2f (plan); to the screw bosses %.2f (plan)' % (g, bosses))
  if g < 0: bad += 1
  print('%s' % ('OK: no interference' if not bad else '%d problem(s)' % bad))
  return 1 if bad else 0

if __name__ == '__main__':
  sys.exit(main())
