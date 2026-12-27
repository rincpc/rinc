"""Writes the key board's own footprints (keyboard.pretty) and their placeholder 3D models (keyboard.3dshapes),
drawn from the makers' drawings through switch.py (CC0). KiCad's library has no Kailh Choc footprints, and
none are copied from keyboard repositories (keyboard.md, "Tools and licences").

  python footprints.py

- Kailh_Choc_V2_HotSwap_PTH: the switch's holes (centre 5.0, post 1.6), the CPG135001S30 socket's two
  3.0 mm holes (plated, so a switch can also be soldered: switch.py) and its two pads on the bottom.
  Its models: the socket under the board and the switch with a 1u cap above (placeholders).
- LED_LiteOn_C230_ReverseMount_1206: the backlight's and indicators' reverse-mount LED and its cut-out.
- Stab_Cutout_<w>u: a key board cut-out for each stabilizer housing (Edge.Cuts), MX spacing.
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

def choc():
  s = SWITCH; k = s['socket']
  b = text('Reference', 'SW**', 0, -8.6, 'F.SilkS', hide=True) + text('Value', 'Choc_V2', 0, 8.6, 'F.Fab')
  b += npth(0.0, 0.0, s['center_hole'])
  px, py, pd = s['post']; b += npth(px, py, pd)
  for n, ((hx, hy), (qx, qy)) in enumerate(zip(k['holes'], k['pads']), start=1):
    b += pth(str(n), hx, hy, k['hole'], k['ring'])
    b += smd(str(n), qx, qy, k['pad'], k['pad'])
  h = s['housing_top'] / 2
  b += rect(-h, -h, h, h, 'F.Fab')                      # the switch's top housing
  c = s['plate_cutout'] / 2
  b += rect(-c, -c, c, c, 'Dwgs.User', 0.05)            # the plate's cut-out
  lx, ly = s['led_window']; b += rect(lx - 1.0, ly - 0.6, lx + 1.0, ly + 0.6, 'F.Fab', 0.05)  # LED window
  b += rect(-h - 0.25, -h - 0.25, h + 0.25, h + 0.25, 'F.CrtYd', 0.05)
  (x0, y0), (x1, y1) = k['body']
  b += rect(x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, 'B.CrtYd', 0.05)
  b += rect(x0 + 2.0, y0, x1 - 2.0, y1, 'B.Fab')        # the socket, roughly
  b += line(-h, -h - 0.4, h, -h - 0.4, 'F.SilkS', 0.12)  # the pins' side
  return footprint('Kailh_Choc_V2_HotSwap_PTH',
    'Kailh Choc v2 (PG1353) with a CPG135001S30 hot-swap socket on the bottom; the socket holes plated so a '
    'switch can be soldered instead. From Kailh CPG135301D03 and KH-PS-1702-35 (switch.py). CC0',
    b, ['Choc_V2_Socket.wrl', 'Choc_V2_Switch.wrl'])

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
  w, h, cy = SWITCH['stab_pcb_cut']
  b = text('Reference', 'ST**', 0, -9.0, 'F.SilkS', hide=True) + text('Value', 'Stab_%gu' % width, 0, 9.0, 'F.Fab', hide=True)
  for sx in (-half, half):
    b += rect(sx - w / 2, cy - h / 2, sx + w / 2, cy + h / 2, 'Edge.Cuts', 0.05)
    b += rect(sx - w / 2, cy - h / 2, sx + w / 2, cy + h / 2, 'F.CrtYd', 0.05)
    b += rect(sx - w / 2, cy - h / 2, sx + w / 2, cy + h / 2, 'B.CrtYd', 0.05)
  b += line(-half, cy + h / 2 - 1.0, half, cy + h / 2 - 1.0, 'Dwgs.User', 0.3)  # the wire, roughly
  return footprint('Stab_Cutout_%gu' % width,
    'Key board cut-outs for a %gu low-profile plate-mount stabilizer (Choc v2 / Gateron LP), MX spacing '
    '+-%.3f mm. Cut-out size a placeholder (switch.py): to measure at M0. CC0' % (width, half), b)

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
  # the socket under the board: its two barrels' body and terminals (KH-PS-1702-35: 9.95 x 4.65/6.85, 1.85 tall)
  (hx0, hy0), (hx1, hy1) = k['holes']
  zb = -t - k['height']
  sock = [box((hx0 - 2.5, -(hy0 + 2.3), zb), (hx0 + 2.5, -(hy0 - 2.3), -t), (0.12, 0.12, 0.12)),
          box((hx1 - 2.5, -(hy1 + 2.3), zb), (hx1 + 2.5, -(hy1 - 2.3), -t), (0.12, 0.12, 0.12)),
          box((hx0 - 4.075, -(hy0 + 0.8), zb + 0.2), (hx0 - 2.5, -(hy0 - 0.8), -t), (0.8, 0.7, 0.4), 0.8),
          box((hx1 + 2.5, -(hy1 + 0.8), zb + 0.2), (hx1 + 4.075, -(hy1 - 0.8), -t), (0.8, 0.7, 0.4), 0.8)]
  write_model('Choc_V2_Socket.wrl', sock, 'Kailh CPG135001S30 hot-swap socket, under the board')
  hb, ht = s['housing_body'] / 2, s['housing_top'] / 2
  clip = s['board_to_plate_top']; top = s['housing_height']; stem = s['stem_height']
  cap = s['keycap_size'] / 2
  sw = [box((-hb, -hb, 0), (hb, hb, clip), (0.15, 0.15, 0.17)),
        box((-ht, -ht, clip), (ht, ht, top), (0.15, 0.15, 0.17)),
        box((-2.0, -2.0, top), (2.0, 2.0, top + 1.0), (0.85, 0.2, 0.2)),  # the stem (pressed-down caps: render)
        box((-cap, -cap, top + stem - 1.5), (cap, cap, top + stem - 1.5 + s['keycap_height']), (0.92, 0.92, 0.9), 0.1)]
  L = LED; (bw, bh), (lw, lh, lz) = L['body'], L['lens']
  # model z up from the board's top before place.py flips it: the substrate on the pads, the lens in the board
  write_model(L['name'] + '.wrl', [box((-bw / 2, -bh / 2, 0), (bw / 2, bh / 2, L['substrate']), (0.95, 0.95, 0.85), 0.5),
    box((-lw / 2, -lh / 2, -lz), (lw / 2, lh / 2, 0), (0.95, 0.9, 0.5), 0.5)],
    'Lite-On C230 1206 reverse-mount LED: substrate 0.28 on the pads, lens 0.82 into the board (DS22-2007-0232)')
  write_model('Choc_V2_Switch.wrl', sw, 'Kailh Choc v2 with a 1u low-profile cap above the board (approximate)')

def main():
  os.makedirs(LIB, exist_ok=True); os.makedirs(MODELS, exist_ok=True)
  fps = {'Kailh_Choc_V2_HotSwap_PTH': choc(), LED['name']: led_reverse()}
  for w in sorted(SWITCH['stab_spacing']):
    if w in (2.0, 2.25, 6.25): fps['Stab_Cutout_%gu' % w] = stab(w)
  for name, body in fps.items():
    with open(os.path.join(LIB, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f: f.write(body)
  models()
  print('wrote', ', '.join(sorted(fps)), 'and 3 models')

if __name__ == '__main__':
  main()
