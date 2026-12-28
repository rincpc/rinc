"""Pictures of the assembly, for review (not a substitute for opening the STEP files): build123d's Python,
after case.py (and export.py). Writes PNGs to the folder given (default ../../../tmp/keyboard/renders):

  <venv>/Scripts/python.exe render.py [OUTDIR]

- assembly.png: the case, the plate, both boards, their parts' boxes and the keycaps, from the front left
- exploded.png: the same, the top shell lifted 45, the plate 22, the key board 11
- top.png: straight down on the case and keycaps
- inside.png: the bottom shell, the Rinc board and the M1 cable's route (blue) to the key board's J2 and its
  housing (orange; the key board itself hidden), the top shell lifted
- back.png, back-ports.png, right.png: the back and right walls' outsides (orthographic): the openings, the
  ports in them; back-ports.png the port bay, closer
- section.png: a cut through the tuck at a USB-A port (J5), seen from the left: the shells, both boards, the
  plate, the part boxes, the switches and caps; the heights marked
The pictures are views of the real geometry (none mirrored): from above the back is up and the left wall
left; from behind the right end is on the left, as it is to someone standing there.
A small z-buffer renderer (numpy; flat shading) rather than matplotlib's 3D, which can't sort these depths.
Parts are their model boxes (boxes.py), so they look blockier than they are. The boards' own pictures:
kicad-cli pcb render (README)."""
import math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import build123d as bd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
import boxes   # noqa: E402
import case    # noqa: E402
from switch import SWITCH  # noqa: E402

OUT = os.path.join(HERE, 'out')
DEST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', '..', 'tmp', 'keyboard', 'renders')
COLORS = dict(top='#5d6470', bottom='#9aa0a8', plate='#c9b56b', kb='#2a5a3a', rinc='#2f6b3a', rpart='#d0d0d0',
  kpart='#e0a040', cap='#f2f2ee', cable='#3060c0')

def tris(shape, tol=0.15):
  v, t = shape.tessellate(tol, 0.4)
  v = np.array([(p.X, p.Y, p.Z) for p in v])
  return v[np.array(t)]

def box_tris(b):
  x0, y0, z0, x1, y1, z1 = b
  c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], dtype=float)
  quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
  return np.array([c[[q[0], q[1], q[2]]] for q in quads] + [c[[q[0], q[2], q[3]]] for q in quads])

def sloped_tris(x0, y0, x1, y1, zb, t):
  b = box_tris((x0, y0, 0, x1, y1, t))
  b[:, :, 2] += np.vectorize(zb)(b[:, :, 1])
  return b

def scene(top, bottom, parts, lift_top=0.0, lift_plate=0.0, which=('top', 'bottom', 'plate', 'kb', 'rinc', 'parts')):
  """[(triangles (n, 3, 3), colour)]"""
  out = []
  if 'bottom' in which: out.append((tris(bottom), COLORS['bottom']))
  if 'rinc' in which:
    out.append((box_tris((layout.RINC_X0, layout.RINC_Y0, layout.RINC_Z, layout.RINC_X0 + layout.RINC_W, layout.RINC_Y0 + layout.RINC_D, layout.RINC_Z + layout.RINC_T)), COLORS['rinc']))
  kb_lift = lift_plate / 2
  if 'kb' in which:
    out.append((sloped_tris(layout.KB_X0, layout.KB_Y0, layout.KB_X1, layout.KB_Y1, lambda y: layout.kb_bottom_z(y) + kb_lift, layout.KB_T), COLORS['kb']))
  if 'plate' in which:
    t = SWITCH['plate_thickness']
    out.append((sloped_tris(layout.PLATE_X0, layout.PLATE_Y0, layout.PLATE_X1, layout.PLATE_Y1, lambda y: layout.plate_top_z(y) - t + lift_plate, t), COLORS['plate']))
  if 'parts' in which:
    for name, p in parts.items():
      if p['ref'].startswith(('ST', 'PEG')) or ('#' in name and p['board'] == 'keys'): continue
      if p['board'] == 'keys' and 'kb' not in which and p['ref'] not in ('J2', 'J2 cable'): continue
      if p['board'] == 'cable' and 'kb' in which and lift_plate == 0: continue   # hidden anyway
      b = list(p['box'])
      if p['board'] == 'keys': b[2] += kb_lift; b[5] += kb_lift
      out.append((box_tris(b), {'rinc': COLORS['rpart'], 'cable': COLORS['cable']}.get(p['board'], COLORS['kpart'])))
    if 'plate' in which:
      for k in layout.keys():   # the keycaps: 18 deep, the key's width less 1.05, on the switch's top (est.)
        half_w = k['w'] * SWITCH['pitch'] / 2 - (SWITCH['pitch'] - SWITCH['keycap_size']) / 2
        half = SWITCH['keycap_size'] / 2
        z0 = layout.kb_top_z(k['cy']) + SWITCH['keycap_bottom'] + lift_plate
        out.append((box_tris((k['cx'] - half_w, k['cy'] - half, z0, k['cx'] + half_w, k['cy'] + half, z0 + SWITCH['keycap_height'])), COLORS['cap']))
  if 'top' in which:
    t = tris(top); t[:, :, 2] += lift_top
    out.append((t, COLORS['top']))
  return out

def render(items, view, up, px_per_mm, path, title):
  """orthographic: view the direction looked along, up the picture's up; flat shading, a z-buffer"""
  v = np.array(view, float); v /= np.linalg.norm(v)
  # the case's axes are left-handed (x right, y from the back to the front, z up): up x view is the right
  r = np.cross(up, v); r /= np.linalg.norm(r)
  u = np.cross(v, r)
  allt = np.concatenate([t for t, _ in items])
  cols = np.concatenate([np.tile(matplotlib.colors.to_rgb(c), (len(t), 1)) for t, c in items])
  P = np.stack([allt @ r, allt @ u, allt @ v], axis=-1)   # screen x, y, depth
  mn, mx = P[:, :, :2].reshape(-1, 2).min(0), P[:, :, :2].reshape(-1, 2).max(0)
  W_, H_ = (np.ceil((mx - mn) * px_per_mm).astype(int) + 4)
  S = (P[:, :, :2] - mn) * px_per_mm + 2
  S[:, :, 1] = H_ - S[:, :, 1]
  n = np.cross(allt[:, 1] - allt[:, 0], allt[:, 2] - allt[:, 0])
  ln = np.linalg.norm(n, axis=1); ok = ln > 1e-12
  n[ok] /= ln[ok][:, None]
  light = -v + 0.6 * u + 0.3 * r; light /= np.linalg.norm(light)
  shade = 0.35 + 0.65 * np.abs(n @ light)
  img = np.ones((H_, W_, 3)); zb = np.full((H_, W_), np.inf)
  for i in np.flatnonzero(ok):
    (x0, y0), (x1, y1), (x2, y2) = S[i]
    d0, d1, d2 = P[i, :, 2]
    xa, xb = int(max(min(x0, x1, x2), 0)), int(min(max(x0, x1, x2), W_ - 1)) + 1
    ya, yb = int(max(min(y0, y1, y2), 0)), int(min(max(y0, y1, y2), H_ - 1)) + 1
    if xb <= xa or yb <= ya: continue
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(den) < 1e-9: continue
    X, Y = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
    a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
    b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
    c = 1 - a - b
    m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
    if not m.any(): continue
    d = a * d0 + b * d1 + c * d2
    zz = zb[ya:yb, xa:xb]
    m &= d < zz
    zz[m] = d[m]
    img[ya:yb, xa:xb][m] = cols[i] * shade[i]
  fig = plt.figure(figsize=(W_ / 110, H_ / 110 + 0.4), dpi=110)
  ax = fig.add_axes([0, 0, 1, H_ / (H_ + 44)]); ax.imshow(img); ax.set_axis_off()
  fig.suptitle(title, fontsize=10)
  fig.savefig(path); plt.close(fig)

def section(top, bottom, parts, path):
  x = (parts['rinc:J5']['box'][0] + parts['rinc:J5']['box'][3]) / 2
  D = layout.INNER_D
  fig, ax = plt.subplots(figsize=(14, 4), dpi=110)
  for shape, color in ((top, COLORS['top']), (bottom, COLORS['bottom'])):
    cut = shape & case.box(x - 0.05, -10, -1, x + 0.05, D + 10, 40)
    for f in cut.faces():
      if abs(f.normal_at().X) > 0.99:
        for tri in tris(f, 0.05): ax.fill(tri[:, 1], tri[:, 2], color=color, lw=0)
  ys = np.array([layout.KB_Y0, layout.KB_Y1])
  ax.fill_between(ys, [layout.kb_bottom_z(y) for y in ys], [layout.kb_top_z(y) for y in ys], color=COLORS['kb'], label='key board')
  py = np.array([layout.PLATE_Y0, layout.PLATE_Y1])
  ax.fill_between(py, [layout.plate_top_z(y) - SWITCH['plate_thickness'] for y in py], [layout.plate_top_z(y) for y in py], color=COLORS['plate'], label='plate')
  ax.fill_between([layout.RINC_Y0, layout.RINC_Y0 + layout.RINC_D], layout.RINC_Z, layout.RINC_Z + layout.RINC_T, color=COLORS['rinc'], label='Rinc board')
  for name, p in parts.items():
    b = p['box']
    if b[0] <= x <= b[3] and not p['ref'].startswith(('ST', 'PEG')):
      sw = '#' in name and p['board'] == 'keys'
      ax.add_patch(plt.Rectangle((b[1], b[2]), b[4] - b[1], b[5] - b[2], fill=False, lw=0.6 if sw else 0.8,
        edgecolor='#8080a0' if sw else '#d07020' if p['board'] == 'keys' else '#3060c0' if p['board'] == 'cable' else '#202020'))
  W = case.WALL
  P = SWITCH['pitch']; home = layout.KEYS_Y0 + 2.5 * P
  cap = layout.kb_top_z(home) + SWITCH['keycap_bottom'] + SWITCH['keycap_height']
  for (yy, zz, label) in ((D + W, case.deck_top(D + W), 'front edge %.1f' % case.deck_top(D + W)),
                          (-W, case.deck_top(-W), 'back %.1f' % case.deck_top(-W)), (home, cap, 'home row %.1f' % cap)):
    ax.plot([yy], [zz], 'v', color='#c03030', ms=5); ax.annotate(label, (yy, zz), (yy, zz + 2.0), fontsize=8, ha='center', color='#c03030')
  ax.set_aspect('equal'); ax.set_xlim(-5, D + 5); ax.set_ylim(-1, 40); ax.legend(loc='upper right', fontsize=8)
  ax.set_title('section at x = %.1f through the tuck (USB-A J5), seen from the left, the back left; part boxes outlined '
    '(Rinc black, key board orange, switches and caps grey; slope %g degrees)' % (x, layout.SLOPE), fontsize=9)
  ax.set_xlabel("y (mm, from the back wall's inside)"); ax.set_ylabel('z (mm)')
  fig.savefig(path, bbox_inches='tight'); plt.close(fig)

def bay(top, bottom, parts, path):
  """the back's port bay and the BOOT hole, closer: the shells and the Rinc board's parts only"""
  x0, x1, _, _, _ = case.bay(parts)
  keep = lambda b: b[3] > x0 - 12 and b[0] < layout.INNER_W + 5 and b[1] < 25
  near = {n: p for n, p in parts.items() if p['board'] == 'rinc' and keep(p['box'])}
  clip = case.box(x0 - 12, -10, -1, layout.INNER_W + 10, 30, 30)
  render(scene(top & clip, bottom & clip, near, which=('top', 'bottom', 'rinc', 'parts')), (0, 1, 0), (0, 0, 1), 14, path,
    'the back, the ports (left to right as seen: the jack, 4 USB-A, HDMI, USB-C, BOOT\'s pin hole): outside, from behind')

def main():
  os.makedirs(DEST, exist_ok=True)
  top = bd.import_step(os.path.join(OUT, 'case_top.step'))
  bottom = bd.import_step(os.path.join(OUT, 'case_bottom.step'))
  _, parts, _ = boxes.load()
  iso = (0.5, -0.78, -0.45)
  render(scene(top, bottom, parts), iso, (0, 0, 1), 6, os.path.join(DEST, 'assembly.png'),
    'Rinc keyboard M1: assembly (case walls %.1f; parts as boxes; keycaps estimated)' % case.WALL)
  render(scene(top, bottom, parts, 45.0, 22.0), iso, (0, 0, 1), 6, os.path.join(DEST, 'exploded.png'),
    'exploded: top shell +45, plate +22, key board +11')
  render(scene(top, bottom, parts, 60.0, 0.0, which=('top', 'bottom', 'rinc', 'parts')), iso, (0, 0, 1), 6,
    os.path.join(DEST, 'inside.png'), 'the bottom shell, the Rinc board and the M1 cable (blue) to the key board\'s J2 (orange; no key board or plate; top shell +60)')
  render(scene(top, bottom, parts), (0, 0, -1), (0, -1, 0), 6, os.path.join(DEST, 'top.png'), 'from straight above (the back up)')
  render(scene(top, bottom, parts), (0, 1, 0), (0, 0, 1), 8, os.path.join(DEST, 'back.png'), 'the back, outside (looking at the case from behind)')
  bay(top, bottom, parts, os.path.join(DEST, 'back-ports.png'))
  render(scene(top, bottom, parts), (-1, 0, 0), (0, 0, 1), 10, os.path.join(DEST, 'right.png'), 'the right side, outside')
  section(top, bottom, parts, os.path.join(DEST, 'section.png'))
  print('wrote assembly, exploded, top, inside, back, back-ports, right, section .png to %s' % os.path.normpath(DEST))

if __name__ == '__main__':
  main()
