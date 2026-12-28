"""The two boards' parts as boxes in case coordinates (mm, z up from the desk), from out/boards.json
(export.py) and the parts' own 3D models (their extents read from the STEP and VRML files, cached in
out/model_boxes.json). For case.py (the port openings) and check.py (clearances). build123d's Python.

A part's x-y extent: its model's, turned and placed as KiCad places it (or the footprint's box where it
has no model); its z extent: the model's, above the board's top (a part on the bottom: below the board's
underside). The key board's slope (4 degrees) is taken as a shear in z: a part's z is the board's at its
y (the error, h sin 5 degrees, is under 0.2 mm for these parts). REAL_H overrides a model's height where the
part's data sheet is taller than KiCad's model."""
import json, math, os, re, sys
sys.path.insert(0, HERE := os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402

OUT = os.path.join(HERE, 'out')
DEFAULT_H = {'J4': 2.9}
# heights above the board from the parts' data sheets where the model is lower: C35, C36 (Samsung
# CL32A107MPVNNNE, 1210: T 2.5 +-0.2)
REAL_H = {'rinc:C35': 2.7, 'rinc:C36': 2.7}
# M1's cable: a right-angle 1x10 2.54 header (Samtec TSW-110-08-T-S-RA; KiCad's horizontal header: the
# insulator 1.5-4.04 from the pin row, the pins to 10.04) at each end, a 10-way female-female Dupont-style
# jumper (1x1 housings 2.54 square, 14 long) between them. On the Rinc board the header sits on the
# UNDERSIDE in J2 (not fitted on rev A; through-hole, so either side), its pins pointing forward over the
# floor; on the key board under the space bar, pointing back. The housings are centred on the pins, so
# each one's face touches its board. The wires: up over the spill dam, on the floor ribs (RIBBON_Z, 0.5 over
# them) to the key board's housing
FACE, TIP = 4.04, 10.04
HOUSING, HOUSING_H = 14.0, 2.6
RIBBON_W, RIBBON_T = 13.0, 1.3
CLEAR_ = layout.CLEAR
RIBBON_Z = 2.0 + 1.5 + 0.5      # the floor (case.FLOOR), its ribs (1.5), CLEAR
DAM = (58.0, 1.5, 3.0)          # the spill dam: y, thickness, height above the floor (case.py reads it)
BEND_Y = 70.0                    # where the ribbon turns across
RISE = 4.5                       # the wires' rise into the key board's housing, behind it

def cable(boxes):
  """the M1 cable's route: ([(name, box)], length in mm between the housings): from the Rinc board's housing
  (under it, pointing forward) up over the dam, forward on the ribs, across, and up into the key board's
  housing (pointing back) from behind"""
  r = boxes['rinc:J2 cable']['box']; k = boxes['keys:J2 cable']['box']
  xr, xk = (r[0] + r[3]) / 2, (k[0] + k[3]) / 2
  h = RIBBON_W / 2
  z0, z1 = RIBBON_Z, RIBBON_Z + RIBBON_T
  dam_top = 2.0 + DAM[2]
  over = (DAM[0] - CLEAR_, DAM[0] + DAM[1] + 1.0)
  kmid = (k[2] + k[5]) / 2
  rmid = (r[2] + r[5]) / 2
  segs = [('up from the Rinc board', (xr - h, r[4], rmid - RIBBON_T / 2, xr + h, over[0], dam_top + 0.5 + RIBBON_T)),
    ('over the dam', (xr - h, over[0], dam_top + 0.5, xr + h, over[1], dam_top + 0.5 + RIBBON_T)),
    ('forward', (xr - h, over[1], z0, xr + h, BEND_Y + h, z1)),
    ('across', (min(xr, xk) - h, BEND_Y - h, z0, max(xr, xk) + h, BEND_Y + h, z1)),
    ('on to the key board', (xk - h, BEND_Y - h, z0, xk + h, k[1] - RISE, z1)),
    ('up into its housing', (xk - h, k[1] - RISE, z0, xk + h, k[1], kmid + RIBBON_T / 2))]
  rise = 2 * (dam_top + 0.5 - (r[2] + r[5]) / 2)
  length = (BEND_Y - r[4]) + abs(xr - xk) + (k[1] - BEND_Y) + rise + (kmid - z0)
  return segs, length

def model_box(path, cache):
  """(x0, y0, z0, x1, y1, z1) of a model file in its own axes (mm; KiCad's: y up the footprint's -y)"""
  if path in cache: return cache[path]
  b = None
  if path.lower().endswith('.wrl') and os.path.exists(path):
    pts = []
    for block in re.findall(r'point\s*\[([^\]]*)\]', open(path, encoding='utf-8', errors='replace').read()):
      v = [float(t) for t in block.replace(',', ' ').split()]
      pts += [tuple(x * 2.54 for x in v[i:i + 3]) for i in range(0, len(v) - 2, 3)]
    if pts: b = [min(p[i] for p in pts) for i in range(3)] + [max(p[i] for p in pts) for i in range(3)]
  elif path.lower().endswith(('.step', '.stp')) and os.path.exists(path):
    import build123d as bd
    s = bd.import_step(path)
    bb = s.bounding_box()
    b = [bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z]
  cache[path] = b
  return b

def turned(box, rot, bottom):
  """a model's box into the board's frame (x right, y toward the front), its footprint turned rot degrees"""
  x0, y0, z0, x1, y1, z1 = box
  pts = [(x, -y) for x in (x0, x1) for y in (y0, y1)]   # model y is the footprint's -y
  if bottom: pts = [(-x, y) for x, y in pts]   # KiCad mirrors a bottom part's model in x, and turns it -rot
  a = math.radians(-rot if bottom else rot)
  pts = [(x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)) for x, y in pts]
  xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
  return min(xs), min(ys), max(xs), max(ys), z0, z1

def load():
  data = json.load(open(os.path.join(OUT, 'boards.json'), encoding='utf-8'))
  cpath = os.path.join(OUT, 'model_boxes.json')
  cache = json.load(open(cpath, encoding='utf-8')) if os.path.exists(cpath) else {}
  slope = math.tan(math.radians(data['keys']['slope']))
  ref_y, ref_z = data['keys']['kb_ref']
  kb_bottom = lambda y: ref_z + (ref_y - y) * slope
  boxes = {}
  for name in ('rinc', 'keys'):
    bd_ = data[name]; t = bd_['thick']
    for p in bd_['parts']:
      parts = []
      for m in p['models']:
        mb = model_box(m['file'], cache)
        if mb: parts.append(turned(mb, p['rot'], p['bottom']))
      if not parts:
        h = DEFAULT_H.get(p['ref'], 0.0) if name == 'rinc' else 0.0
        x0, y0, x1, y1 = p['courtyard'].get('B' if p['bottom'] else 'F', p['bbox'])
        if h: parts = [(x0 - p['x'], y0 - p['y'], x1 - p['x'], y1 - p['y'], 0.0, h)]
      for k, (x0, y0, x1, y1, z0, z1) in enumerate(parts):
        X0, Y0, X1, Y1 = p['x'] + x0, p['y'] + y0, p['x'] + x1, p['y'] + y1
        if name == 'rinc':
          top = bd_['z'] + t
          Z0, Z1 = top + z0, top + z1
        else:
          # model z is from the board's top: a bottom part's model is mirrored below the underside
          zlo, zhi = (-z1 - t, -z0 - t) if p['bottom'] else (z0, z1)
          Z0 = min(kb_bottom(Y0), kb_bottom(Y1)) + t + zlo
          Z1 = max(kb_bottom(Y0), kb_bottom(Y1)) + t + zhi
        boxes['%s:%s%s' % (name, p['ref'], '' if k == 0 else '#%d' % k)] = dict(
          board=name, ref=p['ref'], value=p['value'], box=(X0, Y0, Z0, X1, Y1, Z1), bottom=p['bottom'])
  for name, h in REAL_H.items():
    b = boxes[name]['box']; boxes[name] = dict(boxes[name], box=tuple(b[:5]) + (b[2] + h,))
  # M1's cable (keyboard.md): the Rinc board's J2 (its model is the straight header on top) as the
  # right-angle header on its underside pointing forward, the jumper's housing on its pins; the key board's
  # J2 (pointing back) and its housing
  x0, y0, z0, x1, y1, z1 = boxes['rinc:J2']['box']
  under = layout.RINC_Z
  row = (y0 + y1) / 2
  boxes['rinc:J2'] = dict(boxes['rinc:J2'], box=(x0, row - 1.27, under - 2.54, x1, row + TIP, under), bottom=True,
    value='J2 M1 right-angle header, underside')
  boxes['rinc:J2 cable'] = dict(boxes['rinc:J2'], ref='J2 cable', value='M1 jumper housing',
    box=(x0, row + FACE, under - HOUSING_H, x1, row + FACE + HOUSING, under))
  kp = next(p for p in data['keys']['parts'] if p['ref'] == 'J2')
  k = boxes['keys:J2']['box']
  ka, kb_ = kp['y'] - FACE - HOUSING, kp['y'] - FACE
  boxes['keys:J2 cable'] = dict(boxes['keys:J2'], ref='J2 cable', value='M1 jumper housing',
    box=(k[0], ka, kb_bottom(kb_) - HOUSING_H, k[3], kb_, kb_bottom(ka)))
  for name, b in cable(boxes)[0]:
    boxes['cable:' + name] = dict(board='cable', ref=name, value='M1 cable', box=b, bottom=False)
  with open(cpath, 'w', encoding='utf-8', newline='\n') as f: json.dump(cache, f, indent=0)
  return data, boxes, kb_bottom

if __name__ == '__main__':
  data, boxes, _ = load()
  for k in ('rinc:J1', 'rinc:J3', 'rinc:J5', 'rinc:J8', 'rinc:J7', 'rinc:SW1', 'rinc:SW2', 'rinc:C35', 'rinc:J2', 'rinc:J2 cable', 'keys:SW1', 'keys:SW1#1', 'keys:LED1', 'keys:J2', 'keys:J2 cable'):
    if k in boxes: print(k, ['%.2f' % v for v in boxes[k]['box']])
  print('cable %.0f mm between the housings' % cable(boxes)[1])
