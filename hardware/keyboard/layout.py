"""The keyboard's one source of key positions and sizes (keyboard.md section 2), the matrix, and the case
geometry the key board, the plate and the case share. Plain Python (no KiCad, no build123d), so every
script can import it. Run it to write layout.kle.json (keyboard-layout-editor.com's format):

  python layout.py

Coordinates: mm, "case coordinates" (keyboard.md section 4): x from the inside of the left wall, y from the
inside of the back wall toward the front, z up from the desk. The key board's KiCad page puts this origin
at PAGE_ORIGIN.
"""
import json, math, os
from switch import SWITCH

HERE = os.path.dirname(os.path.abspath(__file__))
U = SWITCH['pitch']

# (legend, width in units, Fn legend on the front face)
ROWS = [
  [('Esc', 1, '`~'), ('1', 1, 'F1'), ('2', 1, 'F2'), ('3', 1, 'F3'), ('4', 1, 'F4'), ('5', 1, 'F5'), ('6', 1, 'F6'),
   ('7', 1, 'F7'), ('8', 1, 'F8'), ('9', 1, 'F9'), ('0', 1, 'F10'), ('-', 1, 'F11'), ('=', 1, 'F12'),
   ('Backspace', 2, 'Ins'), ('Del', 1, 'Home')],
  [('Tab', 1.5, ''), ('Q', 1, ''), ('W', 1, ''), ('E', 1, ''), ('R', 1, ''), ('T', 1, ''), ('Y', 1, ''), ('U', 1, ''),
   ('I', 1, ''), ('O', 1, ''), ('P', 1, ''), ('[', 1, ''), (']', 1, ''), ('\\', 1.5, ''), ('PgUp', 1, 'Light+')],
  [('Caps', 1.75, ''), ('A', 1, ''), ('S', 1, ''), ('D', 1, ''), ('F', 1, ''), ('G', 1, ''), ('H', 1, ''), ('J', 1, ''),
   ('K', 1, ''), ('L', 1, ''), (';', 1, ''), ("'", 1, ''), ('Enter', 2.25, ''), ('PgDn', 1, 'Light-')],
  [('Shift', 2.25, ''), ('Z', 1, ''), ('X', 1, ''), ('C', 1, ''), ('V', 1, ''), ('B', 1, ''), ('N', 1, ''), ('M', 1, ''),
   (',', 1, ''), ('.', 1, ''), ('/', 1, ''), ('Shift', 1.75, ''), ('Up', 1, 'Vol+'), ('End', 1, '')],
  [('Ctrl', 1.25, ''), ('Rinc', 1.25, ''), ('Alt', 1.25, ''), ('Space', 6.25, ''), ('Alt', 1, ''), ('Fn', 1, ''),
   ('Ctrl', 1, ''), ('Left', 1, 'Mute'), ('Down', 1, 'Vol-'), ('Right', 1, 'Light')],
]
COLS = 15

# ---- the case (keyboard.md section 4; printed walls 2.5, moulded 2.0: case.py's parameter)
# The Rinc board tucked partly under the keys (the user, 2026-12-27): its back strip (USB-A 6.9 tall, HDMI,
# the jack) under the key board's bare back edge and the low part (chips, caps up to 2.7) under rows 0-1;
# the key board at SLOPE, set as low as the Rinc board's parts allow (KB_REF_Z), the case as shallow as the
# first row's switches allow (KEYS_Y0)
CLEAR = 0.5                       # the least gap between a part and the case (README: what is checked)
INNER_W = 316.0                   # inside the walls (the screw bosses clear the keycaps, see SCREWS)
SLOPE = 5.0                       # degrees: the key board and plate, front down (the most allowed)
# the Rinc board (hardware/board): CLEAR (0.5) from the back wall's inside and the right wall's inside, for a
# printed case's tolerance (+-0.2) and a moulded one's; flat on its standoffs, its underside at z 5.0 (its
# through-hole tails over the floor)
RINC_W, RINC_D, RINC_T = 137.5, 40.0, 1.6
RINC_X0, RINC_Y0 = INNER_W - CLEAR - RINC_W, CLEAR
RINC_Z = 5.0
USB_A_D, USB_A_H = 13.85, 6.9     # the USB-A ports: from the Rinc board's back edge, above its top
USB_A_FRONT = RINC_Y0 + USB_A_D   # 14.35
# the first row: its switches' centre posts (2.25 below the key board) CLEAR in front of the USB-A ports, so
# only the bare key board and the row's LEDs (0.28) pass over them
KEYS_X0 = (INNER_W - 16 * U) / 2  # 5.6
KEYS_Y0 = round(USB_A_FRONT + CLEAR + SWITCH['center_hole'] / 2 - U / 2, 3)   # the key field's back edge: 7.325
FRONT_MARGIN = 6.25               # in front of the keys: the front screws' bosses clear the keycaps
INNER_D = math.ceil((KEYS_Y0 + 5 * U + FRONT_MARGIN) * 10) / 10   # 108.9
# the split between the shells: at the side buttons' axis (Panasonic EVQ-P7A, 1.35 tall on the Rinc board),
# so the POWER plunger's hole and flange recess are halved by it and the plunger drops into the bottom shell
SIDE_BUTTON_H = 1.35
SPLIT_Z = RINC_Z + RINC_T + SIDE_BUTTON_H / 2
DRAFT = 1.0                       # degrees, the shells' walls (case.py)
# the key board's underside: KB_REF_Z at the Rinc board's front edge, rising toward the back. Set by
# check.py's least gaps: over the USB-A ports the bare board 0.5 above them (z >= 14.0 at y 14.35) and the
# first row's LEDs 0.5; over the low part each key board part 0.5 above the Rinc's parts (J4, 2.9) and 2.0
# above the warm ones (U2, U4, U5, U6, Q2)
KB_T = 1.6
KB_REF_Y = RINC_Y0 + RINC_D       # 40.5
KB_REF_Z = 11.85

def kb_bottom_z(y):
  """the key board's underside at case y (it falls toward the front)"""
  return KB_REF_Z + (KB_REF_Y - y) * math.tan(math.radians(SLOPE))

def kb_top_z(y): return kb_bottom_z(y) + KB_T
def plate_top_z(y): return kb_top_z(y) + SWITCH['board_to_plate_top']

# the key board's outline: the inside of the case less OUTLINE_GAP a side (the walls lean in (DRAFT) above
# the split: the key board's and the plate's edges are CLEAR from them at the plate's top at the back, its
# highest), its back edge KB_BACK from the back wall: in front of the port panel's shelf over the ports
OUTLINE_GAP = math.ceil((CLEAR + math.tan(math.radians(DRAFT)) * (plate_top_z(0) - SPLIT_Z)) * 20) / 20
KB_BACK = 2.5
KB_X0, KB_Y0, KB_X1, KB_Y1 = OUTLINE_GAP, KB_BACK, INNER_W - OUTLINE_GAP, INNER_D - OUTLINE_GAP
# the 8 case screws (M2.5 x 8, from underneath; keyboard.md: the left corners, two along the front, two
# along the back left of the Rinc board, the front right corner, the right side in front of the Rinc
# board). Each clear of the keycaps (cap edge 0.525 inside the key's cell) by CLEAR or more (check.py).
FRONT_Y = INNER_D - 3.0
SCREWS = [(3.0, 4.0), (90.0, 4.0), (172.0, 4.0), (313.5, 45.5), (313.0, FRONT_Y), (200.0, FRONT_Y), (95.0, FRONT_Y),
  (3.0, FRONT_Y)]
SCREW_BOSS = 6.0      # the top shell's boss above the plate
SPIGOT = 5.0          # the top shell's spigot through the plate and key board, the screw's thread in it
TUBE = 7.3            # the bottom shell's tube round the spigot, up to the plate's underside
KB_NOTCH = TUBE / 2 + CLEAR  # the key board's notch radius round each screw
PLATE_HOLE = SPIGOT + 2 * CLEAR  # the plate's hole for the spigot
PEGS = [(40.0, 4.0), (250.0, FRONT_Y)]   # top shell pegs (3.0) through the plate, into the bottom shell
PEG = 3.0
PEG_FIT = 0.3        # the pegs locate the plate and key board: a printed sliding fit (radial), not a clearance
PEG_HOLE = PEG + 2 * PEG_FIT
# the plate: the key field and a margin, its back edge in front of the indicators' light tubes, lobes round
# the back screws (keyboard.md: plate tabs with foam washers)
PLATE_X0, PLATE_Y0, PLATE_X1, PLATE_Y1 = OUTLINE_GAP, KEYS_Y0 - 0.5, INNER_W - OUTLINE_GAP, INNER_D - OUTLINE_GAP
# indicator LEDs (keyboard.md: three, behind the plate's back edge above the Del column): power, Caps, SD,
# over the Rinc's jack
INDICATORS = [(299.5, 4.0), (305.5, 4.0), (311.5, 4.0)]
PAGE_ORIGIN = (20.0, 20.0)   # where case (0, 0) sits on the KiCad page

def keys():
  """[dict(name, legend, fn, row, x_u, w, cx, cy, col, stab, rot)] in reading order"""
  out = []
  for r, row in enumerate(ROWS):
    x = 0.0
    for legend, w, fn in row:
      cx = KEYS_X0 + (x + w / 2) * U
      cy = KEYS_Y0 + (r + 0.5) * U
      stab = SWITCH['stab_spacing'].get(w) if w >= 2 else None
      rot = 180   # the switch turned so its LED window is north (under a north legend), its socket south
      out.append(dict(legend=legend, fn=fn, row=r, x_u=x, w=w, cx=round(cx, 4), cy=round(cy, 4), stab=stab, rot=rot))
      x += w
    assert abs(x - 16) < 1e-9, (r, x)
  assign_columns(out)
  for k in out: k['name'] = 'K%d%02d' % (k['row'], k['col'])
  return out

def assign_columns(ks):
  """each key a column (0-14): row 0's keys in order; the other rows' keys to the nearest of row 0's
  column centres, in order, no two the same"""
  ref = [k['cx'] for k in ks if k['row'] == 0]
  assert len(ref) == COLS
  for r in range(len(ROWS)):
    row = [k for k in ks if k['row'] == r]
    prev = -1
    for i, k in enumerate(row):
      left = len(row) - i - 1
      best = min(range(prev + 1, COLS - left), key=lambda c: abs(ref[c] - k['cx']))
      k['col'] = best; prev = best

def kle():
  """KLE's JSON: a row a list, {"w": ...} before a key that isn't 1u; the Fn legend on the front face"""
  rows = [{'name': 'Rinc keyboard, 65% (68 keys)', 'author': 'Context Free LLC (CC0)', 'notes': 'written by layout.py'}]
  for row in ROWS:
    out = []
    for legend, w, fn in row:
      if w != 1: out.append({'w': w})
      out.append(legend + ('\n' * 4 + fn if fn else ''))
    rows.append(out)
  return rows

if __name__ == '__main__':
  ks = keys()
  assert len(ks) == 68 and len({(k['row'], k['col']) for k in ks}) == 68
  path = os.path.join(HERE, 'layout.kle.json')
  with open(path, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(kle(), f, indent=1); f.write('\n')
  print('wrote layout.kle.json: %d keys, %.2f x %.2f mm of keys' % (len(ks), 16 * U, 5 * U))
  for r in range(5):
    print(' row %d: ' % r + ' '.join('%s@%d' % (k['legend'], k['col']) for k in ks if k['row'] == r))
  print(' key field from y %.3f; inside %.1f x %.1f; key board underside z: back %.2f, front %.2f' % (
    KEYS_Y0, INNER_W, INNER_D, kb_bottom_z(0), kb_bottom_z(INNER_D)))
