"""The two boards' parts as boxes in case coordinates (mm, z up from the desk), from out/boards.json
(export.py) and the parts' own 3D models (their extents read from the STEP and VRML files, cached in
out/model_boxes.json). For case.py (the port openings) and check.py (clearances). build123d's Python.

A part's x-y extent: its model's, turned and placed as KiCad places it (or the footprint's box where it
has no model); its z extent: the model's, above the board's top (a part on the bottom: below the board's
underside). The key board's slope (4 degrees) is taken as a shear in z: a part's z is the board's at its
y (the error, h sin 4 degrees, is under 0.15 mm for these parts)."""
import json, math, os, re, sys
sys.path.insert(0, HERE := os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402

OUT = os.path.join(HERE, 'out')
DEFAULT_H = {'J4': 2.9}
# M1's cable: Samtec TSW-110-08-T-S-RA headers (the mating pins 5.84 long, ~3.0 from the pin row to the
# insulator's face), 1x1 Dupont-style female housings (2.54 square, 14 long) on 0.1 inch jumper wires laid as a
# flat ribbon (10 x 1.3 wide) on the foam pockets, under the key board's parts
RA_REACH = 3.0 + 5.84
HOUSING, HOUSING_H = 14.0, 2.6
RIBBON_W, RIBBON_T, RIBBON_Z = 13.0, 1.3, 5.2

def cable(boxes):
  """the M1 cable's route: ([(name, box)], length in mm between the housings): from the Rinc board's J2
  housings forward, across to the key board's J2 housings' line, back to them; the wires drop from each
  housing's middle to the ribbon"""
  r = boxes['rinc:J2']['box']; k = boxes['keys:J2 cable']['box']
  xr, xk = (r[0] + r[3]) / 2, (k[0] + k[3]) / 2
  ya, yd = r[4], k[1]
  yb = (ya + yd) / 2
  z0, z1 = RIBBON_Z, RIBBON_Z + RIBBON_T
  h = RIBBON_W / 2
  segs = [('rise', (xr - h, ya, z0, xr + h, yb + h, (r[2] + r[5]) / 2)),
    ('across', (min(xr, xk) - h, yb - h, z0, max(xr, xk) + h, yb + h, z1)),
    ('drop', (xk - h, yb - h, z0, xk + h, yd, (k[2] + k[5]) / 2))]
  length = abs(yb - ya) + abs(xr - xk) + abs(yd - yb) + ((r[2] + r[5]) / 2 - z0) + ((k[2] + k[5]) / 2 - z0)
  return segs, length
  # parts whose model can't be read (an embedded STEP): the JST SH 3-pin's height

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
  # M1's cable (keyboard.md): a right-angle 1x10 header in the Rinc board's J2 (its model is the straight
  # one) pointing forward, and a Dupont jumper's housings on it and on the key board's J2 (pointing back)
  x0, y0, z0, x1, y1, z1 = boxes['rinc:J2']['box']
  top = layout.RINC_Z + layout.RINC_T
  row = (y0 + y1) / 2
  boxes['rinc:J2'] = dict(boxes['rinc:J2'], box=(x0, y0, top - 0.1, x1, row + RA_REACH + HOUSING, top + HOUSING_H),
    value='J2 M1 right-angle + housings')
  k = boxes['keys:J2']['box']
  boxes['keys:J2 cable'] = dict(boxes['keys:J2'], ref='J2 cable', box=(k[0], k[1] - HOUSING, k[2], k[3], k[1], k[2] + HOUSING_H))
  for name, b in cable(boxes)[0]:
    boxes['cable:' + name] = dict(board='cable', ref=name, value='M1 cable', box=b, bottom=False)
  with open(cpath, 'w', encoding='utf-8', newline='\n') as f: json.dump(cache, f, indent=0)
  return data, boxes, kb_bottom

if __name__ == '__main__':
  data, boxes, _ = load()
  for k in ('rinc:J1', 'rinc:J3', 'rinc:J5', 'rinc:J8', 'rinc:J7', 'rinc:SW1', 'rinc:SW2', 'keys:SW1', 'keys:SW1#1', 'keys:LED1', 'keys:U1'):
    if k in boxes: print(k, ['%.2f' % v for v in boxes[k]['box']])
