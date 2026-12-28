"""The keyboard's case (keyboard.md section 4): a top shell and a bottom shell, from layout.py, switch.py and
the two boards (out/boards.json from export.py, the port openings from the parts' models via boxes.py).
Writes out/case_top.step, out/case_bottom.step, out/plunger.step and their .stl. build123d (Apache-2.0)
in its own venv:

  <venv>/Scripts/python.exe case.py [--moulded] [--inserts]

  --moulded   2.0 mm walls (an injection-moulded case); default 2.5 (printed)
  --inserts   M2.5 heat-set inserts in the spigots; default thread-forming screws straight into them

Case coordinates (layout.py): x from the left wall's inside, y from the back wall's inside toward the front,
z up from the desk. What it makes:
- The split: flat at layout.SPLIT_Z (the side buttons' axis, 1.15 above the Rinc board's top), so each
  opening is a notch in one or both shells and both shells pull straight off their moulds. Walls drafted
  layout.DRAFT degrees (outside and in).
- Clearances: every part at least layout.CLEAR (0.5) from the case, for a print's +-0.2 (check.py checks it).
- The top shell: a deck parallel to the plate (5 degrees, front down), DECK_GAP above the plate's top; the
  key opening (the key field and 0.5); the 8 screw bosses: a boss down to the plate's top (a foam washer
  between), a spigot through the plate and the key board into the bottom shell's tube, the screw's hole in
  its end; 2 pegs through the plate and key board into sockets in the floor; light tubes over the 3
  indicator LEDs, down to the key board; ribs under the back strip of the deck.
- The bottom shell: a floor (FLOOR), under each screw a pad with a counterbore; tubes round the spigots up
  to the plate's underside (a foam washer between), so the plate is clamped and the key board hangs from
  the switches in it; the Rinc board's 3 standoffs (MH1, MH5, MH6: thread-forming M2.5 from above) and 3
  pegs (MH2-MH4), its underside at layout.RINC_Z; a pocket in the floor under the Rinc board's J2 (M1's
  right-angle header on its underside and the jumper's housing); a spill dam in front of them; drain holes
  in front of it; floor ribs, the cells between them the foam pockets (foam under the key board's sockets,
  none under the Rinc board: nothing pressed on its warm parts).
- The port bay (back): the USB-C, HDMI and USB-A faces are flush with the Rinc board's edge, 0.5 inside the
  wall, so the wall in front of them is cut away as far as their plugs' overmolds need (OVERMOLD): in the
  top shell one bay over them all, a thin port panel standing FLUSH in front of the faces, its openings
  each face and PORT_CLR; in the bottom shell only each plug's overmold and BAY_MARGIN, so the wall closes
  up under and between the plugs (no open slot under the panel). The jack's nose reaches the wall's
  outside: a plain opening. BOOT: a pin hole (BOOT_HOLE) for a paper clip beside the bay.
- The right wall: the microSD's slot (SD_SLOT) through the wall and a flared mouth (SD_FLARE) round it, so
  a fingernail pushes the card to its over-stroke and the ejected card stands out to be pulled (check.py:
  the card's travel from Hirose's drawing); the POWER plunger (out/plunger.step) in a raised pad: a pin
  through the wall, its flange in a cavity inside the wall (split by the split plane) that stops it both
  ways."""
import math, os, sys
import build123d as bd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
import boxes   # noqa: E402
from switch import SWITCH  # noqa: E402

OUT = os.path.join(HERE, 'out')
WALL = 2.0 if '--moulded' in sys.argv else 2.5
INSERTS = '--inserts' in sys.argv
DRAFT = layout.DRAFT   # degrees
CORNER = 3.0           # outside corner radius (plan view)
FLOOR = 2.0
SPLIT_Z = layout.SPLIT_Z
CLEAR = layout.CLEAR
DECK_GAP = 1.0         # the deck's underside above the plate's top (the screws' foam washers: FOAM)
FOAM = 0.5
PORT_CLR = 0.4         # round each connector's face in its opening
# the port bay: what a plug's body (overmold) needs in front of its port, W x H centred on the port's face.
# USB-C and USB-A: the largest overmolds the USB specifications allow (Type-C 12.35 x 6.5; A plug 16 x 8);
# HDMI: no limit in its specification, 21 x 11 is a common cable's (est.)
OVERMOLD = {'USB-C': (12.35, 6.5), 'HDMI': (21.0, 11.0), 'USB-A': (16.0, 8.0)}
BAY = [('J1', 'USB-C'), ('J3', 'HDMI'), ('J5', 'USB-A'), ('J6', 'USB-A'), ('J9', 'USB-A'), ('J10', 'USB-A')]
BAY_MARGIN = 0.25      # the bay round the overmolds
FLUSH = 0.2            # the port panel's outside in front of the USB faces: the faces just inside it
PANEL = 1.5            # the port panel (top shell), and the shelf above the bay that holds it
SHELF = 1.2
JACK = 'J8'
BOOT_HOLE = 1.6        # BOOT (SW1): a hole for a paper clip, its axis on the actuator
# the POWER plunger (SW2, Panasonic EVQ-P7A: 0.2 travel, 2.2 N): a pin through the right wall and a raised
# pad on it; its flange in a cavity inside the wall, resting on the cavity's outer face (the switch pushes it
# out), PLG_STOP of travel to the cavity's inner face. Printed fits: 0.25 a side on the pin, 0.4 on the flange
PLG_PIN, PLG_HOLE = 3.0, 3.5
PLG_FLANGE, PLG_FLANGE_T, PLG_CAVITY = 5.0, 1.0, 5.8
PLG_GAP = 0.25         # the pin's end to the actuator at rest
PLG_STOP = 0.6         # the press to the hard stop: the gap and the switch's travel (0.45) and 0.15 more
PLG_PROUD = 0.8        # the pin's end proud of the pad, at rest (0.2 still proud at the stop)
PLG_WEB_IN, PLG_WEB_OUT = 1.0, 1.2
PLG_PAD = 9.0          # the pad's diameter: also a finger's guide to the button
PLG_PAD_H = round(PLG_WEB_IN + PLG_FLANGE_T + PLG_STOP + PLG_WEB_OUT - WALL, 2)   # 1.3 printed, 1.8 moulded
SWITCH_TRAVEL = 0.2
# the microSD (J7, Hirose DM3AT-SF-PEJM5 push-push; drawing EDC-325165-00-00): the card (11 wide) centred
# 0.425 off the connector's middle toward pin 8 (6.5 / 7.35 from its sides); from the connector's face the
# card's end at the over-stroke 0.8 (16.75 - 15.95), latched 1.6 (17.55), ejected 5.6 (21.55). A slot
# through the wall, the card and 0.5 a side wide and SD_SLOT[1] tall, and a flared mouth: SD_FLARE wide x
# tall at the wall's outside, narrowing to the slot SD_FLARE[2] in (the wall less 0.5)
SD_CARD_W, SD_CARD_OFF = 11.0, 0.425
SD_TRAVEL = dict(overstroke=0.8, latched=1.6, ejected=5.6)
SD_SLOT = (SD_CARD_W + 1.0, 7.0)
SD_FLARE = (14.8, 11.0, WALL - 0.5)
PAD_TOP = FLOOR + 1.5  # the floor's pad under each screw: the screw's head in a counterbore
CBORE, CBORE_D = 5.4, 2.0
SCREW_CLR = 2.9
SPIGOT_END = PAD_TOP + 0.5
HOLE = (3.6, 5.0) if INSERTS else (2.2, 7.0)   # (diameter, depth) in the spigot's end: insert or thread-forming
STANDOFF, STANDOFF_HOLE, STANDOFF_PEG = 5.5, 2.2, 2.2   # the pegs in the Rinc board's 2.7 holes: 0.25 a side
DAM_Y, DAM_T, DAM_H = boxes.DAM   # in front of M1's housing under the Rinc board
W, D = layout.INNER_W, layout.INNER_D
POCKET = 0.5           # the floor's pocket under M1's header (the floor 1.5 there)
RIBS_Y, RIBS_X = (80.0,), (50.0, 90.0, 150.0, 215.0, 270.0)
K = math.tan(math.radians(layout.SLOPE))

def plate_top(y): return layout.plate_top_z(y)
def deck_under(y): return plate_top(y) + DECK_GAP
def deck_top(y): return deck_under(y) + WALL

def slope_plane(z_at_0):
  """the plane z = z_at_0 - y K (y the case's: the board falls toward the front, +y), its normal up"""
  return bd.Plane(origin=(W / 2, 0, z_at_0), x_dir=(1, 0, 0), z_dir=(0, K, 1))

def rrect(w, d, r, z, cx=W / 2, cy=D / 2):
  return bd.Pos(cx, cy, z) * bd.RectangleRounded(w, d, r)

def box(x0, y0, z0, x1, y1, z1):
  return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)

def cyl(x, y, z0, z1, d):
  return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(d / 2, z1 - z0)

def ycyl(x, y0, y1, z, d):
  """a cylinder along y (a plunger's hole in the back wall)"""
  return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, y1 - y0)

def xcyl(x0, x1, y, z, d):
  return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(d / 2, x1 - x0)

def face(parts, ref):
  """a back or right port's face: its box, z from the Rinc board's top (the box below it is legs in the board)"""
  x0, y0, z0, x1, y1, z1 = parts['rinc:' + ref]['box']
  return x0, y0, max(z0, layout.RINC_Z + layout.RINC_T), x1, y1, z1

def overmolds(parts):
  """each bay port's overmold and BAY_MARGIN in front of its face: [(ref, x0, z0, x1, z1)]"""
  out = []
  for ref, kind in BAY:
    x0, y0, z0, x1, y1, z1 = face(parts, ref)
    w, h = OVERMOLD[kind]
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    out.append((ref, cx - w / 2 - BAY_MARGIN, cz - h / 2 - BAY_MARGIN, cx + w / 2 + BAY_MARGIN, cz + h / 2 + BAY_MARGIN))
  return out

def bay(parts):
  """the port bay: x0, x1, z0, z1 (the overmolds' union and BAY_MARGIN), the panel's outside y"""
  ys = [face(parts, ref)[1] for ref, kind in BAY if kind != 'HDMI']   # HDMI's face stands 1.0 proud of the
  om = overmolds(parts)                                                 # board's edge: through the panel
  return min(o[1] for o in om), max(o[3] for o in om), min(o[2] for o in om), max(o[4] for o in om), min(ys) - FLUSH

def sd(parts):
  """the microSD: the card's centre (y, z), the connector's face x"""
  x0, y0, z0, x1, y1, z1 = face(parts, 'J7')
  return (y0 + y1) / 2 + SD_CARD_OFF, (z0 + z1) / 2, x1

def keep_clear(parts, skip):
  """the Rinc board's parts (not the ports) grown by CLEAR: what the panel and its cheeks keep out of"""
  out = []
  for p in parts.values():
    if p['board'] != 'rinc' or p['ref'] in skip or p['bottom']: continue
    x0, y0, z0, x1, y1, z1 = p['box']
    if z1 - z0 < 1e-3: continue
    out.append(box(x0 - CLEAR, y0 - CLEAR, z0 - CLEAR, x1 + CLEAR, y1 + CLEAR, z1 + CLEAR))
  return out

def openings(parts):
  """(cuts from both shells, the port panel and its shelf and cheeks for the top shell, the POWER pad as
  (top half, bottom half), the plunger's numbers, cuts from the top shell only)"""
  cuts = []
  bx0, bx1, bz0, bz1, py = bay(parts)
  top_cuts = [box(bx0, -WALL - 5, SPLIT_Z - 0.01, bx1, py, bz1)]       # the bay (the top shell)
  for _, x0, z0, x1, z1 in overmolds(parts):                           # each plug (both shells)
    cuts.append(box(x0, -WALL - 5, z0, x1, py, z1))
  panel = box(bx0, py, SPLIT_Z, bx1, py + PANEL, bz1 + SHELF)
  panel += box(bx0, -WALL - 0.01, bz1, bx1, py + PANEL, bz1 + SHELF)   # the shelf, into the wall above
  for x in (bx0 - 1.0, bx1):                                          # cheeks: the panel's ends into the wall
    panel += box(x, -0.01, SPLIT_Z, x + 1.0, py + PANEL, bz1 + SHELF)
  ports = [r for r, _ in BAY] + [JACK, 'J7', 'SW1', 'SW2']
  for k in keep_clear(parts, ports): panel -= k
  for ref, _ in BAY + [(JACK, 'jack')]:
    x0, y0, z0, x1, y1, z1 = face(parts, ref)
    cuts.append(box(x0 - PORT_CLR, -WALL - 5, z0 - PORT_CLR, x1 + PORT_CLR, py + PANEL + 1, z1 + PORT_CLR))
  # BOOT: a pin hole on the actuator (SW1 turned 180: its actuator on the back edge's side)
  x0, y0, z0, x1, y1, z1 = parts['rinc:SW1']['box']
  cuts.append(ycyl((x0 + x1) / 2, -WALL - 5, 1.0, (z0 + z1) / 2, BOOT_HOLE))
  # microSD: the connector's face and PORT_CLR, the card's slot and its flared mouth
  x0, y0, z0, x1, y1, z1 = face(parts, 'J7')
  cuts.append(box(W - 1.0, y0 - PORT_CLR, z0 - PORT_CLR, W + 0.01, y1 + PORT_CLR, z1 + PORT_CLR))
  yc, zc, _ = sd(parts)
  sw, sh = SD_SLOT
  cuts.append(box(W - 1.0, yc - sw / 2, zc - sh / 2, W + WALL + 5, yc + sw / 2, zc + sh / 2))
  fw, fh, fd = SD_FLARE
  x_in, x_out = W + WALL - fd, W + WALL
  cuts.append(bd.loft([bd.Plane.YZ.offset(x_in) * bd.Pos(yc, zc) * bd.Rectangle(sw, sh),
    bd.Plane.YZ.offset(x_out) * bd.Pos(yc, zc) * bd.Rectangle(fw, fh),
    bd.Plane.YZ.offset(x_out + 3) * bd.Pos(yc, zc) * bd.Rectangle(fw + 6, fh + 6)]))
  # POWER: pad, hole, cavity
  x0, y0, z0, x1, y1, z1 = parts['rinc:SW2']['box']
  yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
  out = W + WALL + PLG_PAD_H
  pad = xcyl(W + WALL - 1.0, out, yc, zc, PLG_PAD)
  halves = (pad & box(W, -50, zc, W + 20, D + 50, zc + 20), pad & box(W, -50, zc - 20, W + 20, D + 50, zc))
  cuts.append(xcyl(W - 1.0, out + 1, yc, zc, PLG_HOLE))
  cav0 = W + PLG_WEB_IN
  cuts.append(xcyl(cav0, cav0 + PLG_FLANGE_T + PLG_STOP, yc, zc, PLG_CAVITY))
  plg = dict(axis=(yc, zc), actuator=x1, inner_end=x1 + PLG_GAP, flange=(cav0 + PLG_STOP, cav0 + PLG_STOP + PLG_FLANGE_T),
    outer_end=out + PLG_PROUD, pad_face=out, cavity=(cav0, cav0 + PLG_FLANGE_T + PLG_STOP))
  return cuts, panel, halves, plg, top_cuts

def outer(z0, z1, grow_up):
  """the shell's outside from z0 to z1, drafted: narrower away from the split"""
  h = z1 - z0
  if grow_up:   # the top shell: its outline at SPLIT_Z, narrowing upward
    return bd.extrude(rrect(W + 2 * WALL, D + 2 * WALL, CORNER, z0), amount=h, taper=DRAFT)
  return bd.extrude(rrect(W + 2 * WALL, D + 2 * WALL, CORNER, z1), amount=h, dir=(0, 0, -1), taper=DRAFT)

def inner(z0, z1, grow_up):
  """the inside: W x D at the split (the top shell) or at the Rinc board's underside (the bottom shell, so
  the board keeps its 0.1 from the walls), drafted"""
  h = z1 - z0
  r = 0.5   # tight inside corners: the Rinc board's corner is 0.1 from both walls
  if grow_up:
    return bd.extrude(rrect(W, D, r, z0), amount=h, taper=DRAFT)
  g = math.tan(math.radians(DRAFT)) * (z1 - layout.RINC_Z)
  return bd.extrude(rrect(W + 2 * g, D + 2 * g, r + g, z1), amount=h, dir=(0, 0, -1), taper=DRAFT)

def top_shell(cuts, panel, pad, top_cuts):
  zmax = deck_top(-WALL) + 2
  shell = outer(SPLIT_Z, zmax, True) - inner(SPLIT_Z, zmax, True)
  shell = bd.split(shell, bisect_by=slope_plane(deck_top(0) + 0.0 * 0), keep=bd.Keep.BOTTOM)
  # the deck: between the cavity's top and the outside's top (the cavity's cut leaves it open: fill it)
  deck = inner(SPLIT_Z, zmax, True)
  deck = bd.split(deck, bisect_by=slope_plane(deck_top(0)), keep=bd.Keep.BOTTOM)
  deck = bd.split(deck, bisect_by=slope_plane(deck_under(0)), keep=bd.Keep.TOP)
  shell = shell + deck
  # the key opening: the key field and 0.5
  U = SWITCH['pitch']
  shell -= box(layout.KEYS_X0 - 0.5, layout.KEYS_Y0 - 0.5, SPLIT_Z, layout.KEYS_X0 + 16 * U + 0.5, layout.KEYS_Y0 + 5 * U + 0.5, zmax + 5)
  # bosses and spigots
  for x, y in layout.SCREWS:
    boss = cyl(x, y, plate_top(y) + FOAM, deck_under(y) + 0.5, layout.SCREW_BOSS)
    spig = cyl(x, y, SPIGOT_END, plate_top(y) + FOAM + 0.1, layout.SPIGOT)
    shell = shell + boss + spig
    shell -= cyl(x, y, SPIGOT_END - 1, SPIGOT_END + HOLE[1], HOLE[0])
  for x, y in layout.PEGS:
    shell += cyl(x, y, FLOOR + 1.0, deck_under(y) + 0.5, layout.PEG)
  # light tubes over the indicators: a 2.0 hole through the deck, a tube down to the key board
  for x, y in layout.INDICATORS:
    shell += cyl(x, y, layout.kb_top_z(y) + CLEAR, deck_under(y) + 0.5, 3.6)
    shell -= cyl(x, y, layout.kb_top_z(y), deck_top(y) + 1, 2.0)
  # ribs under the deck's back strip (between the key opening and the back wall), clear of the tubes
  for x in (60.0, 130.0, 200.0, 260.0):
    rib = box(x - 0.6, 0.0, layout.kb_top_z(0) + 0.6, x + 0.6, layout.PLATE_Y0 - CLEAR - 0.1, deck_under(0) + 1)
    shell += rib
  shell += panel
  shell += pad
  for c in cuts + top_cuts: shell -= c
  return shell

def bottom_shell(cuts, pad, parts):
  shell = outer(0.0, SPLIT_Z, False) - inner(FLOOR, SPLIT_Z + 1, False)
  feats = []
  for x, y in layout.SCREWS:
    tube_top = plate_top(y) - SWITCH['plate_thickness'] - FOAM
    feats.append(cyl(x, y, FLOOR - 0.1, tube_top, layout.TUBE))
    feats.append(cyl(x, y, FLOOR - 0.1, PAD_TOP, layout.TUBE + 1.5))
  for x, y in layout.PEGS:   # sockets for the top shell's pegs, CLEAR under the key board
    feats.append(cyl(x, y, FLOOR - 0.1, min(FLOOR + 6.0, layout.kb_bottom_z(y + (layout.PEG + 3.0) / 2) - CLEAR), layout.PEG + 3.0))
  rx, ry = layout.RINC_X0, layout.RINC_Y0
  standoffs = {'MH1': (3.5, 12.0), 'MH5': (125.5, 18.5), 'MH6': (102.5, 7.0)}
  pegs = {'MH2': (3.5, 36.5), 'MH3': (54.0, 36.5), 'MH4': (96.5, 36.5)}
  for mx, my in list(standoffs.values()) + list(pegs.values()):
    feats.append(cyl(rx + mx, ry + my, FLOOR - 0.1, layout.RINC_Z, STANDOFF))
  for mx, my in pegs.values():
    feats.append(cyl(rx + mx, ry + my, FLOOR, layout.RINC_Z + layout.RINC_T + 0.8, STANDOFF_PEG))
  feats.append(box(0.0, DAM_Y, FLOOR - 0.1, W, DAM_Y + DAM_T, FLOOR + DAM_H))   # the spill dam
  # floor ribs: the cells between them the foam pockets; gaps of 4 at the ends so water reaches the drains;
  # clear of M1's cable on the ribs and of its housing under the key board (x 157-182, y 86-100)
  for y in RIBS_Y:
    feats.append(box(4.0, y - 0.6, FLOOR - 0.1, W - 4.0, y + 0.6, FLOOR + 1.5))
  for x in RIBS_X:
    feats.append(box(x - 0.6, DAM_Y + 6, FLOOR - 0.1, x + 0.6, D - 4.0, FLOOR + 1.5))
  for f in feats: shell += f
  # the floor's pocket under the Rinc board's J2: M1's right-angle header on its underside and the housing
  j = parts['rinc:J2']['box']; h = parts['rinc:J2 cable']['box']
  shell -= box(j[0] - 1.0, j[1] - 1.0, FLOOR - POCKET, j[3] + 1.0, h[4] + 0.5, FLOOR + 0.01)
  for x, y in layout.SCREWS:   # the screw from underneath: counterbore, clearance hole, the spigot's room
    shell -= cyl(x, y, -1, CBORE_D, CBORE)
    shell -= cyl(x, y, -1, PAD_TOP + 0.1, SCREW_CLR)
    shell -= cyl(x, y, PAD_TOP, 40, layout.SPIGOT + 0.4)
  for x, y in layout.PEGS:
    shell -= cyl(x, y, FLOOR, 40, layout.PEG_HOLE)
  for mx, my in standoffs.values():
    shell -= cyl(rx + mx, ry + my, FLOOR - 1.0, 40, STANDOFF_HOLE)
  # drain holes: in front of the dam and along the front, clear of the ribs, screws and pegs
  drains = [(x, DAM_Y + 4.0) for x in (25.0, 78.0, 132.0, 188.0, 230.0, 295.0)] + [(x, D - 2.5) for x in (25.0, 78.0, 132.0, 160.0 + 27, 242.0, 295.0)]
  for x, y in drains: shell -= cyl(x, y, -1, FLOOR + 2, 3.0)
  shell += pad
  for c in cuts: shell -= c
  return shell, drains

def plunger(plg):
  """the POWER plunger, along z from its inner end (z 0) out: the pin and its flange"""
  length = plg['outer_end'] - plg['inner_end']
  pin = bd.Pos(0, 0, length / 2) * bd.Cylinder(PLG_PIN / 2, length)
  f0, f1 = plg['flange'][0] - plg['inner_end'], plg['flange'][1] - plg['inner_end']
  return pin + bd.Pos(0, 0, (f0 + f1) / 2) * bd.Cylinder(PLG_FLANGE / 2, f1 - f0), length

def main():
  os.makedirs(OUT, exist_ok=True)
  data, parts, _ = boxes.load()
  cuts, panel, (pad_top, pad_bottom), plg, top_cuts = openings(parts)
  top = top_shell(cuts, panel, pad_top, top_cuts)
  bottom, drains = bottom_shell(cuts, pad_bottom, parts)
  plgshape, lp = plunger(plg)
  for name, shape in (('case_top', top), ('case_bottom', bottom), ('plunger', plgshape)):
    bd.export_step(shape, os.path.join(OUT, name + '.step'))
    bd.export_stl(shape, os.path.join(OUT, name + '.stl'), tolerance=0.02, angular_tolerance=0.2)
  bt, bb = top.bounding_box(), bottom.bounding_box()
  print('walls %.1f (%s), screws: %s' % (WALL, 'moulded' if WALL == 2.0 else 'printed', 'heat-set inserts' if INSERTS else 'thread-forming'))
  print('top shell: %.1f x %.1f x %.1f, z %.2f..%.2f, %.0f cm3' % (bt.size.X, bt.size.Y, bt.size.Z, bt.min.Z, bt.max.Z, top.volume / 1000))
  print('bottom shell: %.1f x %.1f x %.1f, %.0f cm3' % (bb.size.X, bb.size.Y, bb.size.Z, bottom.volume / 1000))
  print('outside: %.1f x %.1f (walls), the POWER pad %.1f more on the right; height back %.2f, front %.2f; split z %.3f' % (
    W + 2 * WALL, D + 2 * WALL, PLG_PAD_H, deck_top(-WALL), deck_top(D + WALL), SPLIT_Z))
  bx0, bx1, bz0, bz1, py = bay(parts)
  print('port bay x %.2f..%.2f, z %.2f..%.2f, panel y %.2f..%.2f; plunger %.2f long' % (bx0, bx1, bz0, bz1, py, py + PANEL, lp))
  print('drain holes: %d' % len(drains))

if __name__ == '__main__':
  main()
