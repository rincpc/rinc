"""The keyboard's case (keyboard.md section 4): a top shell and a bottom shell, from layout.py, switch.py and
the two boards (out/boards.json from export.py, the port openings from the parts' models via boxes.py).
Writes out/case_top.step, out/case_bottom.step, out/plunger.step and their .stl. build123d (Apache-2.0)
in its own venv:

  <venv>/Scripts/python.exe case.py [--moulded] [--inserts]

  --moulded   2.0 mm walls (an injection-moulded case); default 2.5 (printed)
  --inserts   M2.5 heat-set inserts in the spigots; default thread-forming screws straight into them

Case coordinates (layout.py): x from the left wall's inside, y from the back wall's inside toward the front,
z up from the desk. What it makes:
- The split: flat at SPLIT_Z, through every port, so each opening is a notch in one or both shells and
  both shells pull straight off their moulds. Walls drafted DRAFT degrees (outside and in).
- The top shell: a deck parallel to the plate (4 degrees, front down), DECK_GAP above the plate's top; the
  key opening (the key field and 0.5); the 8 screw bosses: a boss down to the plate's top (a foam washer
  between), a spigot through the plate and the key board into the bottom shell's tube, the screw's hole in
  its end; 2 pegs through the plate and key board into sockets in the floor; light tubes over the 3
  indicator LEDs, down to the key board; ribs under the back strip of the deck.
- The bottom shell: a floor (FLOOR), under each screw a pad with a counterbore; tubes round the spigots up
  to the plate's underside (a foam washer between), so the plate is clamped and the key board hangs from
  the switches in it; the Rinc board's 3 standoffs (MH1, MH5, MH6: thread-forming M2.5 from above) and 3
  pegs (MH2-MH4), its underside at layout.RINC_Z; a spill dam in front of the Rinc board; drain holes in
  front of it; floor ribs, the cells between them the foam pockets (foam under the key board's sockets).
- Port openings: each Rinc port's model box and PORT_CLR, through the back wall (USB-C, HDMI, 4 USB-A, the
  jack) and right wall (microSD); holes for the POWER (right) and BOOT (back) plungers; out/plunger.step:
  the plunger (a pin with a flange inside the wall, so it can't fall out once the shells close)."""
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
DRAFT = 1.0            # degrees
CORNER = 3.0           # outside corner radius (plan view)
FLOOR = 2.0
SPLIT_Z = 8.6          # the top of the microSD's and the POWER button's openings: the ports all cross it
DECK_GAP = 1.0         # the deck's underside above the plate's top (the screws' foam washers: FOAM)
FOAM = 0.5
PORT_CLR = 0.3
PLUNGER = 3.0          # the plungers' pin; the wall's hole PLUNGER + 0.3
PLUNGER_FLANGE = 5.0   # its flange, 0.8 thick, in a recess 1.2 deep in the wall's inside (the switches sit
PLUNGER_RECESS = 1.2   # 0.4 from the wall: no room for a flange in front of it)
PLUNGER_PROUD = 0.5
PAD_TOP = FLOOR + 1.5  # the floor's pad under each screw: the screw's head in a counterbore
CBORE, CBORE_D = 5.4, 2.0
SCREW_CLR = 2.9
SPIGOT_END = PAD_TOP + 0.5
HOLE = (3.6, 5.0) if INSERTS else (2.2, 7.0)   # (diameter, depth) in the spigot's end: insert or thread-forming
STANDOFF, STANDOFF_HOLE, STANDOFF_PEG = 5.5, 2.2, 2.5
DAM_Y, DAM_H = 44.0, 3.0
W, D = layout.INNER_W, layout.INNER_D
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

def openings(parts):
  """the port openings and plunger holes, as solids to cut from both shells"""
  cuts = []
  back = [('J1', 'USB-C'), ('J3', 'HDMI'), ('J5', 'USB-A'), ('J6', 'USB-A'), ('J9', 'USB-A'), ('J10', 'USB-A'), ('J8', 'jack')]
  for ref, _ in back:
    x0, y0, z0, x1, y1, z1 = parts['rinc:' + ref]['box']
    cuts.append(box(x0 - PORT_CLR, -WALL - 5, z0 - PORT_CLR, x1 + PORT_CLR, 1.0, z1 + PORT_CLR))
  x0, y0, z0, x1, y1, z1 = parts['rinc:J7']['box']             # microSD: the right wall
  cuts.append(box(W - 1.0, y0 - PORT_CLR, z0 - PORT_CLR, W + WALL + 5, y1 + PORT_CLR, z1 + PORT_CLR))
  plungers = {}
  x0, y0, z0, x1, y1, z1 = parts['rinc:SW2']['box']            # POWER: pressed from the right
  plungers['POWER'] = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1)
  cuts.append(xcyl(W - 1.0, W + WALL + 5, (y0 + y1) / 2, (z0 + z1) / 2, PLUNGER + 0.3))
  cuts.append(xcyl(W - 1.0, W + PLUNGER_RECESS, (y0 + y1) / 2, (z0 + z1) / 2, PLUNGER_FLANGE + 0.4))
  x0, y0, z0, x1, y1, z1 = parts['rinc:SW1']['box']            # BOOT: pressed from the back
  plungers['BOOT'] = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, y0)
  cuts.append(ycyl((x0 + x1) / 2, -WALL - 5, 1.0, (z0 + z1) / 2, PLUNGER + 0.3))
  cuts.append(ycyl((x0 + x1) / 2, -PLUNGER_RECESS, 1.0, (z0 + z1) / 2, PLUNGER_FLANGE + 0.4))
  return cuts, plungers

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

def top_shell(cuts):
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
    shell += cyl(x, y, layout.kb_top_z(y) + 0.3, deck_under(y) + 0.5, 3.6)
    shell -= cyl(x, y, layout.kb_top_z(y), deck_top(y) + 1, 2.0)
  # ribs under the deck's back strip (between the key opening and the back wall), clear of the tubes
  for x in (60.0, 130.0, 200.0, 260.0):
    rib = box(x - 0.6, 0.0, layout.kb_top_z(0) + 0.6, x + 0.6, layout.PLATE_Y0 - 0.5, deck_under(0) + 1)
    shell += rib
  for c in cuts: shell -= c
  return shell

def bottom_shell(cuts):
  shell = outer(0.0, SPLIT_Z, False) - inner(FLOOR, SPLIT_Z + 1, False)
  feats = []
  for x, y in layout.SCREWS:
    tube_top = plate_top(y) - SWITCH['plate_thickness'] - FOAM
    feats.append(cyl(x, y, FLOOR - 0.1, tube_top, layout.TUBE))
    feats.append(cyl(x, y, FLOOR - 0.1, PAD_TOP, layout.TUBE + 1.5))
  for x, y in layout.PEGS:   # sockets for the top shell's pegs
    feats.append(cyl(x, y, FLOOR - 0.1, FLOOR + 6.0, layout.PEG + 3.0))
  rx, ry = layout.RINC_X0, layout.RINC_Y0
  standoffs = {'MH1': (3.5, 12.0), 'MH5': (125.5, 18.5), 'MH6': (102.5, 7.0)}
  pegs = {'MH2': (3.5, 36.5), 'MH3': (54.0, 36.5), 'MH4': (96.5, 36.5)}
  for mx, my in list(standoffs.values()) + list(pegs.values()):
    feats.append(cyl(rx + mx, ry + my, FLOOR - 0.1, layout.RINC_Z, STANDOFF))
  for mx, my in pegs.values():
    feats.append(cyl(rx + mx, ry + my, FLOOR, layout.RINC_Z + layout.RINC_T + 0.8, STANDOFF_PEG))
  feats.append(box(0.0, DAM_Y, FLOOR - 0.1, W, DAM_Y + 1.5, FLOOR + DAM_H))   # the spill dam
  # floor ribs: the cells between them the foam pockets; gaps of 4 at the ends so water reaches the drains
  for y in (62.0, 84.0):
    feats.append(box(4.0, y - 0.6, FLOOR - 0.1, W - 4.0, y + 0.6, FLOOR + 1.5))
  for x in (50.0, 105.0, 160.0, 215.0, 270.0):
    feats.append(box(x - 0.6, DAM_Y + 6, FLOOR - 0.1, x + 0.6, D - 4.0, FLOOR + 1.5))
  for f in feats: shell += f
  for x, y in layout.SCREWS:   # the screw from underneath: counterbore, clearance hole, the spigot's room
    shell -= cyl(x, y, -1, CBORE_D, CBORE)
    shell -= cyl(x, y, -1, PAD_TOP + 0.1, SCREW_CLR)
    shell -= cyl(x, y, PAD_TOP, 40, layout.SPIGOT + 0.4)
  for x, y in layout.PEGS:
    shell -= cyl(x, y, FLOOR, 40, layout.PEG + 0.2)
  for mx, my in standoffs.values():
    shell -= cyl(rx + mx, ry + my, FLOOR - 1.0, 40, STANDOFF_HOLE)
  # drain holes: in front of the dam and along the front, clear of the ribs, screws and pegs
  drains = [(x, DAM_Y + 4.0) for x in (25.0, 78.0, 132.0, 188.0, 242.0, 295.0)] + [(x, D - 2.5) for x in (25.0, 78.0, 132.0, 160.0 + 27, 242.0, 295.0)]
  for x, y in drains: shell -= cyl(x, y, -1, FLOOR + 2, 3.0)
  for c in cuts: shell -= c
  return shell, drains

def plunger(gap):
  """a pin PLUNGER across from 0.2 off the switch's actuator (gap from the wall's inside) to PLUNGER_PROUD
  outside the wall; its flange resting on the recess's floor. z 0: the pin's inner end"""
  length = gap - 0.2 + WALL + PLUNGER_PROUD
  pin = bd.Pos(0, 0, length / 2) * bd.Cylinder(PLUNGER / 2, length)
  f1 = gap - 0.2 + PLUNGER_RECESS
  flange = bd.Pos(0, 0, f1 - 0.4) * bd.Cylinder(PLUNGER_FLANGE / 2, 0.8)
  return pin + flange, length

def main():
  os.makedirs(OUT, exist_ok=True)
  data, parts, _ = boxes.load()
  cuts, plungers = openings(parts)
  top = top_shell(cuts)
  bottom, drains = bottom_shell(cuts)
  # POWER's actuator is at the switch's +x end, BOOT's at its -y end: the plunger from the wall's outside
  # face to 0.3 short of the actuator, so a press of 0.3+ clicks it
  gp, gb = W - plungers['POWER'][3], plungers['BOOT'][3]
  assert abs(gp - gb) < 0.15, (gp, gb)   # one plunger part for both
  plg, lp = plunger((gp + gb) / 2); lb = lp
  for name, shape in (('case_top', top), ('case_bottom', bottom), ('plunger', plg)):
    bd.export_step(shape, os.path.join(OUT, name + '.step'))
    bd.export_stl(shape, os.path.join(OUT, name + '.stl'), tolerance=0.02, angular_tolerance=0.2)
  bt, bb = top.bounding_box(), bottom.bounding_box()
  print('walls %.1f (%s), screws: %s' % (WALL, 'moulded' if WALL == 2.0 else 'printed', 'heat-set inserts' if INSERTS else 'thread-forming'))
  print('top shell: %.1f x %.1f x %.1f, z %.2f..%.2f, %.0f cm3' % (bt.size.X, bt.size.Y, bt.size.Z, bt.min.Z, bt.max.Z, top.volume / 1000))
  print('bottom shell: %.1f x %.1f x %.1f, %.0f cm3' % (bb.size.X, bb.size.Y, bb.size.Z, bottom.volume / 1000))
  print('outside height: back %.2f, front %.2f; plunger %.2f long (switch gaps: POWER %.2f, BOOT %.2f)' % (
    deck_top(-WALL), deck_top(D + WALL), lp, gp, gb))
  print('drain holes: %d' % len(drains))

if __name__ == '__main__':
  main()
