"""Everything switch-specific, in one place (keyboard.md, "The switch in one place"): the footprint's holes
and pads, the hot-swap socket, the LED window, the plate cut-out and thickness, the heights, the
stabilizers. layout.py, footprints.py, place.py, plate.py and case.py all read SWITCH.

Coordinates: mm, the switch's centre at 0, 0, seen from the top (the keycap's side), x right, y toward the
front (KiCad's y down), the switch in its native turn: its two pins north (-y), the LED window south (+y).
layout.py turns each switch (180 degrees for most keys: the LED north, under a north legend).

Choc v2 numbers from Kailh's drawings (read 2026-12-27):
- PG1353 (Choc v2) spec CPG135301D03, "Recommended PCB Layout (Pattern Side)": centre hole 5.00, two pin
  holes 1.20 at 5.90 / 3.80 and 5.00 across, a 1.60 post hole, the LED window 4.93 from the centre on the
  side away from the pins; housing 15.00 square on top, 13.95 below the plate clip; 2.20 from the board
  to the clip (the plate's top); pins 3.00 long; travel 3.2.
  https://p.globalsources.com/IMAGES/PDT/SPEC/792/K1189041792.pdf
  The drawing is of the pattern (bottom) side and turned; read back to the top view, the pins are at
  (0, -5.9) and (5.0, -3.8), the post at (-5.0, 5.15), the LED window at (0, 4.93). So the window is on
  the side AWAY from the pins (keyboard.md guessed north, as on Choc v1, beside them): to see on the M0
  samples.
- CPG135001S30 socket, KH-PS-1702-35 rev B, "Recommended PCB Layout": two 3.00 holes 5.00 apart in x and
  2.20 in y, two 2.60 x 2.60 pads outboard of them; 1.85 tall; 9.95 x 6.85 body, 13.15 over its terminals.
  https://atta.szlcsc.com/upload/public/pdf/source/20230221/F2596BFC1F80598C5A1E4E2C86A4AB5C.pdf
  The socket's holes are put on the switch's pins split evenly (its 2.20 against the pins' 2.10): 0.05 each.
  Its pads' centres are 3.275 outboard of the holes: the pad's inner edge 0.475 past the hole's edge, its
  outer edge 0.5 past the terminal's tip (13.15 / 2 from the holes' middle).

Both mountings on one footprint (keyboard.md, "Hot-swap or soldered"): the socket's 3.0 mm holes are
plated and joined to its pads, so a switch can also be soldered into them. A 3.0 hole round a ~1 mm pin
is far looser than a soldered pin wants (0.2-0.5 mm over the pin): selective or hand soldering only, to
try on 5 switches at M0 before the order relies on it.
"""

CHOC_V2 = dict(
  name='Kailh Choc v2 (PG1353)',
  maker_pn='CPG1353xxxxx (per colour/type)',
  pitch=19.05,                 # keyboard.md: 19.05 mm, LP MX-stem caps
  center_hole=5.0,             # NPTH
  post=(-5.0, 5.15, 1.6),      # NPTH (x, y, diameter)
  pins=((0.0, -5.9), (5.0, -3.8)),  # the switch's own pins (1, 2), 1.20 holes for a plain soldered board
  pin_hole_solder=1.2,
  socket=dict(
    name='Kailh CPG135001S30',
    holes=((0.0, -5.95), (5.0, -3.75)),  # 3.0 mm, plated here (both mountings)
    hole=3.0, ring=0.25,
    pads=((-3.275, -5.95), (8.275, -3.75)),  # B.Cu, 2.6 x 2.6
    pad=2.6,
    height=1.85,               # below the key board
    body=((-4.575, -8.3), (9.575, -1.4)),  # x0, y0, x1, y1: the pads and the body (4.65 round each hole)
  ),
  led_window=(0.0, 4.93),      # the reverse-mount LED's hole centred here
  housing_top=15.0,            # square, above the plate
  housing_body=13.95,          # square, through the plate
  plate_cutout=14.0,           # square; 13.95 body + 0.05 (Kailh gives no plate figure: to fit at M0)
  plate_thickness=1.2,
  board_to_plate_top=2.2,      # from the key board's top to the plate's top (the clip)
  housing_height=3.3,          # above the board (6.40 with the stem, 3.10 of stem): datasheet side view
  stem_height=3.1,
  pin_length=3.0,              # below the housing: 1.4 below a 1.6 mm board
  travel=3.2,
  keycap_height=4.0,           # a low-profile MX-stem cap above the stem's top, est. (to measure at M0)
  keycap_size=18.0,            # 1u cap, est.
  # stabilizers: Choc v2 takes MX-spacing low-profile plate-mount stabilizers (Keebio's Choc v2 stabs, or
  # Gateron's low-profile plate-mounted ones, which Gateron sells in 2u, 6.25u and 7u). Their cut-outs are
  # not on any drawing found: the MX plate-stabilizer cut-out below, and a rectangle through the key board
  # for each housing (Keebio: "plate-mount, PCB cut-out"). TO MEASURE at M0 before ordering.
  stab_spacing={2.0: 11.938, 2.25: 11.938, 2.75: 11.938, 6.25: 50.0, 7.0: 57.15},  # half the wire's span
  stab_plate_cut=(6.75, 12.3, 0.4),   # w, h, its centre's y (plate)
  stab_pcb_cut=(6.6, 14.0, 0.5),      # w, h, its centre's y (key board): the housing hangs through it
)

# Gateron KS-33 Low Profile 2.0: kept so the swap is one name here. NOT MEASURED: every number below is a
# placeholder to replace from Gateron's drawing and the M0 samples (its pins, socket and LED differ).
KS33 = dict(CHOC_V2, name='Gateron KS-33 LP 2.0 (placeholder, unmeasured)', maker_pn='KS-33')

SWITCH = CHOC_V2
