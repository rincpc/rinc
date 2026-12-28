"""Writes the key board's own footprints (keyboard.pretty) and their placeholder 3D models (keyboard.3dshapes),
drawn from the makers' drawings through switch.py (CC0). None are copied from keyboard repositories
(keyboard.md, "Tools and licences").

  python footprints.py

- MX_HotSwap_PTH: the switch's holes (centre 4.0, the 5-pin switches' pegs 1.75), the CPG151101S11-pattern
  socket's two 3.0 mm holes (plated, so a switch can also be soldered: switch.py) and its two pads on the
  bottom. Its models: the socket under the board, the centre post, the switch with a 1u cap (placeholders).
- LED_LiteOn_C230_ReverseMount_1206: the backlight's and indicators' reverse-mount LED and its cut-out.
- Stab_MX_<w>u: the key board's standard holes for a plate-mount stabilizer's housings (MX spacing).
KiCad reads VRML in 0.1 inch: the models' coordinates are scaled here (as the Rinc board's models.py)."""
import os
from switch import SWITCH

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, 'keyboard.pretty')
MODELS = os.path.join(HERE, 'keyboard.3dshapes')

def fmt(v): return ('%.4f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else str(v)

def text(kind, value, x, y, layer, hide=False):
  return ('  (property "%s" "%s" (at %s %s 0) (layer "%s")%s (effects (font (size 1 1) (thickness 0.15))))\n'
    % (kind, value, fmt(x), fmt(y), layer, ' (hide yes)' if hide else ''))

def line(x0, y0, x1, y1, layer, w=0.1):
  return '  (fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s"))\n' % (
    fmt(x0), fmt(y0), fmt(x1), fmt(y1), fmt(w), layer)

def rect(x0, y0, x1, y1, layer, w=0.1):
  return '  (fp_rect (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill no) (layer "%s"))\n' % (
    fmt(x0), fmt(y0), fmt(x1), fmt(y1), fmt(w), layer)

def circle(x, y, r, layer, w=0.1):
  return '  (fp_circle (center %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill no) (layer "%s"))\n' % (
    fmt(x), fmt(y), fmt(x + r), fmt(y), fmt(w), layer)

def npth(x, y, d):
  return '  (pad "" np_thru_hole circle (at %s %s) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))\n' % (
    fmt(x), fmt(y), fmt(d), fmt(d), fmt(d))

def pth(num, x, y, d, ring):
  s = d + 2 * ring
  return '  (pad "%s" thru_hole circle (at %s %s) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))\n' % (
    num, fmt(x), fmt(y), fmt(s), fmt(s), fmt(d))

def smd(num, x, y, w, h, layer='B'):
  return ('  (pad "%s" smd roundrect (at %s %s) (size %s %s) (layers "%s.Cu" "%s.Paste" "%s.Mask") (roundrect_rratio 0.1))\n'
    % (num, fmt(x), fmt(y), fmt(w), fmt(h), layer, layer, layer))

def footprint(name, descr, body, models=()):
  out = '(footprint "%s"\n  (version 20260206)\n  (generator "keyboard_footprints_py")\n  (layer "F.Cu")\n' % name
  out += '  (descr "%s")\n  (tags "keyboard")\n' % descr.replace('"', "'")
  out += body
  for m in models:
    out += '  (model "${KIPRJMOD}/keyboard.3dshapes/%s" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n' % m
  return out + ')\n'

def mx():
  s = SWITCH; k = s['socket']
  b = text('Reference', 'SW**', 0, -9.0, 'F.SilkS', hide=True) + text('Value', 'MX', 0, 9.0, 'F.Fab')
  b += npth(0.0, 0.0, s['center_hole'])
  (px0, py0), (px1, py1), pd = s['pegs']
  b += npth(px0, py0, pd) + npth(px1, py1, pd)
  pw, ph = k['pad']
  for n, ((hx, hy), (qx, qy)) in enumerate(zip(k['holes'], k['pads']), start=1):
    b += pth(str(n), hx, hy, k['hole'], k['ring'])
    b += smd(str(n), qx, qy, pw, ph)
  h = s['housing_top'] / 2
  b += rect(-h, -h, h, h, 'F.Fab')                      # the switch's top housing
  c = s['plate_cutout'] / 2
  b += rect(-c, -c, c, c, 'Dwgs.User', 0.05)            # the plate's cut-out
  lx, ly = s['led_window']; ww, wh = s['led_window_size']
  b += rect(lx - ww / 2, ly - wh / 2, lx + ww / 2, ly + wh / 2, 'F.Fab', 0.05)  # the switch's LED window
  b += rect(-h - 0.25, -h - 0.25, h + 0.25, h + 0.25, 'F.CrtYd', 0.05)
  (x0, y0), (x1, y1) = k['body']
  (ax, ay), (bx, by) = k['pads']
  b += rect(min(x0, ax - pw / 2) - 0.25, min(y0, by - ph / 2) - 0.25, max(x1, bx + pw / 2) + 0.25, max(y1, ay + ph / 2) + 0.25, 'B.CrtYd', 0.05)
  b += rect(x0, y0, x1, y1, 'B.Fab')                    # the socket's body
  b += line(-h, -h - 0.4, h, -h - 0.4, 'F.SilkS', 0.12)  # the pins' side
  return footprint('MX_HotSwap_PTH',
    'MX-style switch with a CPG151101S11-pattern hot-swap socket on the bottom; the socket holes plated so a '
    'switch can be soldered instead; holes for 5-pin switches\' pegs. From HanElectricity CPG151101D06 and '
    'CPG151101S11-16 (switch.py). CC0',
    b, ['MX_Socket.wrl', 'MX_Switch.wrl'])

# the backlight and indicator LEDs: Lite-On's C230 series, 1206 reverse-mount (LTW-C230DS white, LTST-C230KGKT
# yellow-green), from Lite-On's data sheet DS22-2007-0232 rev B (LTW-C230DS): body 3.2 x 1.6, its terminals
# 0.5 at each end, a 0.28 substrate, the lens 1.50 long rising 0.82 into the board's cut-out; Lite-On's
# suggested pads 1.5 x 1.6, 5.1 over both, against a 2.1 x 2.3 cut-out. Here the cut-out is 2.0 x 2.0 (the
# lens 1.50 and 0.25 each way; the package's 1.6 width), routed with 0.5 corners, and the pads keep 0.2 from it
# (keyboard.kicad_dru) instead of touching it, so the copper isn't cut by the router: pads 1.2-2.6 from the
# centre, over the terminals' inner 0.4 and 1.0 beyond for the end fillet.
LED = dict(name='LED_LiteOn_C230_ReverseMount_1206', body=(3.2, 1.6), substrate=0.28, lens=(1.5, 1.2, 0.82),
  cut=(2.0, 2.0, 0.5), pad=(1.2, 2.6, 1.6), edge_clear=0.2)

def led_reverse():
  """the C230 footprint (on top; place.py flips it to the bottom, so the lens faces up through the cut-out)"""
  L = LED
  b = text('Reference', 'LED**', 0, -2.0, 'F.SilkS', hide=True) + text('Value', 'LED_rev', 0, 2.0, 'F.Fab', hide=True)
  cw, ch, cr = L['cut']
  b += ('  (fp_rect (start %s %s) (end %s %s) (stroke (width 0.05) (type solid)) (fill no) (layer "Edge.Cuts"))\n'
    % (fmt(-cw / 2), fmt(-ch / 2), fmt(cw / 2), fmt(ch / 2)))
  # (corner radius: KiCad's fp_rect has none; the fab's router leaves its own ~0.5 radius, as L['cut'] says)
  p0, p1, ph = L['pad']
  pw, pc = p1 - p0, (p0 + p1) / 2
  b += smd('1', -pc, 0.0, pw, ph, 'F') + smd('2', pc, 0.0, pw, ph, 'F')   # 1 cathode, 2 anode (Device:LED)
  bw, bh = L['body']
  b += rect(-bw / 2, -bh / 2, bw / 2, bh / 2, 'F.Fab') + line(-bw / 2 + 0.25, -bh / 2, -bw / 2 + 0.25, bh / 2, 'F.Fab', 0.3)
  b += rect(-p1 - 0.25, -ch / 2 - 0.25, p1 + 0.25, ch / 2 + 0.25, 'F.CrtYd', 0.05)
  return footprint(L['name'],
    'Lite-On C230 series 1206 reverse-mount LED (LTW-C230DS, LTST-C230KGKT), lit up through a 2.0 x 2.0 cut-out; '
    'from Lite-On DS22-2007-0232. CC0', b, [L['name'] + '.wrl'])

def stab(width):
  half = SWITCH['stab_spacing'][width]
  b = text('Reference', 'ST**', 0, -9.0, 'F.SilkS', hide=True) + text('Value', 'Stab_%gu' % width, 0, 9.0, 'F.Fab', hide=True)
  for sx in (-half, half):
    for y, d in SWITCH['stab_holes']:
      b += npth(sx, y, d)
      b += circle(sx, y, d / 2 + 0.25, 'F.CrtYd', 0.05) + circle(sx, y, d / 2 + 0.25, 'B.CrtYd', 0.05)
  b += line(-half, SWITCH['stab_holes'][1][0], half, SWITCH['stab_holes'][1][0], 'Dwgs.User', 0.3)  # the wire, roughly
  return footprint('Stab_MX_%gu' % width,
    'Key board holes for a %gu MX plate-mount (clip-in) stabilizer\'s housings, MX spacing +-%.3f mm '
    '(3.05 and 3.988 holes; switch.py). CC0' % (width, half), b)

# ---- models: boxes, mm in, scaled to KiCad's 0.1 inch here; x right, y = -footprint y, z up from the board top
U = 1 / 2.54
def box(lo, hi, rgb, shiny=0.2):
  (x0, y0, z0), (x1, y1, z1) = lo, hi
  pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
  faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
  return ('Shape {\n appearance Appearance { material Material { diffuseColor %.2f %.2f %.2f ambientIntensity 0.3 '
    'shininess %.2f } }\n geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [ %s ] }\n  coordIndex [ %s ] } }\n') % (
    *rgb, shiny, ', '.join('%.4f %.4f %.4f' % tuple(v * U for v in p) for p in pts),
    ', '.join('%d, %d, %d, %d, -1' % f for f in faces))

def write_model(name, shapes, note):
  with open(os.path.join(MODELS, name), 'w', encoding='utf-8', newline='\n') as f:
    f.write('#VRML V2.0 utf8\n# %s\n# Placeholder drawn for the Rinc keyboard, CC0.\n' % note)
    f.write('Group { children [\n' + ''.join(shapes) + '] }\n')

def models():
  s = SWITCH; k = s['socket']; t = 1.6
  # the socket under the board: its body and terminals (CPG151101S11-16: 10.9 x 5.89 body, 1.85 tall), and
  # the switch's centre post through the board (2.25 below it)
  (bx0, by0), (bx1, by1) = k['body']
  zb = -t - k['height']
  pw, ph = k['pad']
  (ax, ay), (cx, cy) = k['pads']
  sock = [box((bx0, -by1, zb), (bx1, -by0, -t), (0.45, 0.2, 0.55)),
          box((ax - pw / 2, -(ay + 0.8), zb + 0.2), (bx0, -(ay - 0.8), -t), (0.8, 0.7, 0.4), 0.8),
          box((bx1, -(cy + 0.8), zb + 0.2), (cx + pw / 2, -(cy - 0.8), -t), (0.8, 0.7, 0.4), 0.8),
          box((-1.9, -1.9, -t - s['post_below']), (1.9, 1.9, -t), (0.15, 0.15, 0.17))]
  write_model('MX_Socket.wrl', sock, 'CPG151101S11-pattern hot-swap socket under the board, and the switch\'s centre post')
  hb, ht = s['housing_body'] / 2, s['housing_top'] / 2
  clip = s['board_to_plate_top']; top = s['housing_height']; stem = s['stem_height']
  cap = s['keycap_size'] / 2
  sw = [box((-hb, -hb, 0), (hb, hb, clip), (0.15, 0.15, 0.17)),
        box((-ht, -ht, clip), (ht, ht, top), (0.15, 0.15, 0.17)),
        box((-2.0, -2.0, top), (2.0, 2.0, top + stem), (0.85, 0.2, 0.2)),
        box((-cap, -cap, s['keycap_bottom']), (cap, cap, s['keycap_bottom'] + s['keycap_height']), (0.92, 0.92, 0.9), 0.1)]
  L = LED; (bw, bh), (lw, lh, lz) = L['body'], L['lens']
  # model z up from the board's top before place.py flips it: the substrate on the pads, the lens in the board
  write_model(L['name'] + '.wrl', [box((-bw / 2, -bh / 2, 0), (bw / 2, bh / 2, L['substrate']), (0.95, 0.95, 0.85), 0.5),
    box((-lw / 2, -lh / 2, -lz), (lw / 2, lh / 2, 0), (0.95, 0.9, 0.5), 0.5)],
    'Lite-On C230 1206 reverse-mount LED: substrate 0.28 on the pads, lens 0.82 into the board (DS22-2007-0232)')
  write_model('MX_Switch.wrl', sw, 'MX-style switch with a 1u OEM R3 cap above the board (approximate)')

def main():
  os.makedirs(LIB, exist_ok=True); os.makedirs(MODELS, exist_ok=True)
  fps = {'MX_HotSwap_PTH': mx(), LED['name']: led_reverse()}
  for w in sorted(SWITCH['stab_spacing']):
    if w in (2.0, 2.25, 6.25): fps['Stab_MX_%gu' % w] = stab(w)
  for name, body in fps.items():
    with open(os.path.join(LIB, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f: f.write(body)
  models()
  print('wrote', ', '.join(sorted(fps)), 'and 3 models')

if __name__ == '__main__':
  main()
