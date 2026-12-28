"""Everything switch-specific, in one place (keyboard.md, "The switch in one place"): the footprint's holes
and pads, the hot-swap socket, the LED window, the plate cut-out and thickness, the heights, the
stabilizers. layout.py, footprints.py, place.py, plate.py, case.py and check.py all read SWITCH.

Coordinates: mm, the switch's centre at 0, 0, seen from the top (the keycap's side), x right, y toward the
front (KiCad's y down), the switch in its native turn: its two pins north (-y), the LED window south (+y).
layout.py turns each switch 180 degrees (the LED north, under a north legend).

MX-style switches (the user's decision, 2026-12-27; keyboard.md "Decided"). Numbers read 2026-12-27 from:
- HanElectricity CPG151101D06 (a 3-pin plate-mount MX-style switch, JLC/LCSC C49234237), its drawing:
  housing 13.95 square through the plate, 15.6 x 13.96 above it; 5.00 from the board to the plate's top
  (the clip); 11.0 from the board to the housing's top; the stem 4.0 above that (15.0 from the board);
  pins 2.85 below the housing (1.25 below a 1.6 board) at (-3.8, -2.54) and (2.54, -5.08); the centre
  post 3.85 below the housing (2.25 below a 1.6 board); travel 4.0. The LED window (bottom view) 9.40 x
  2.70, centred 5.08 from the centre on the side away from the pins.
  https://datasheet.lcsc.com/datasheet/pdf/a5ee5f580b2116d08be4dcff1f669967.pdf?productCode=C49234237
- HanElectricity CPG151101S11-16 hot-swap socket (the Kailh CPG151101S11 pattern; C41430893), its drawing:
  two 3.00 holes 6.35 apart in x and 2.54 in y, pads 2.55 x 2.5 outboard; 1.85 tall; body 10.90 x 5.89,
  14.50 over its terminals; the body's edge 1.68 from each hole's centre.
  https://datasheet.lcsc.com/datasheet/pdf/d953a8b0b623247f3341ebcfbaa2e88f.pdf?productCode=C41430893
  The pads' centres (-7.085, -2.54) and (5.842, -5.08) are the common Kailh land pattern's.
- The 5-pin (PCB-mount) switches' two plastic pegs, 1.7 at (+-5.08, 0): holes 1.75, so a named 5-pin switch
  (Gateron G Pro and others) fits the same board.
- Cherry-style plate-mount clip-in stabilizers: MX spacing (+-11.938 for 2u-2.75u, +-50.0 for 6.25u), the
  plate cut-out of the usual MX plate (6.75 x 12.3), and the board's standard stabilizer holes (3.05 at
  y -6.985, 3.988 at y +8.255 from the key's centre) for the housings' feet. The clips are for a 1.5 mm
  plate (Durock's plate-mount V3 says 1.2-1.6). TO MEASURE at M0: the feet below the board's underside
  (taken as none), the cut-outs on a sample.

Both mountings on one footprint (keyboard.md, "Hot-swap or soldered"): the socket's 3.0 mm holes are
plated and joined to its pads, so a switch can also be soldered into them (the switch's pins are flat,
~1.5 x 0.3: a 3.0 hole is far looser than a soldered pin wants, so selective or hand soldering only, to try
on 5 switches at M0 before an order relies on it).

Keycaps (shine-through, OEM profile assumed): the home row's (R3) 9.4 tall above its skirt, the skirt
0.6 above the housing's top at rest (est.): the cap's top 21.0 above the board's top. To measure at M0.
"""

MX = dict(
  name='MX-style (HanElectricity CPG151101D06 drawing; Gateron G Pro for premium)',
  maker_pn='CPG151101D06 (JLC C49234237) / Gateron G Pro 3.0',
  pitch=19.05,
  center_hole=4.0,             # NPTH, the centre post (3.85 below the housing)
  pegs=((-5.08, 0.0), (5.08, 0.0), 1.75),   # NPTH: 5-pin switches' plastic pegs (x, y, x, y, diameter)
  pins=((-3.81, -2.54), (2.54, -5.08)),     # the switch's own pins (1, 2)
  socket=dict(
    name='Kailh CPG151101S11 pattern (HanElectricity CPG151101S11-16, JLC C41430893; Kailh via Adafruit 4958)',
    holes=((-3.81, -2.54), (2.54, -5.08)),  # 3.0 mm, plated here (both mountings)
    hole=3.0, ring=0.15,       # (0.15: the 5-pin pegs' holes keep 0.25 from the ring)
    pads=((-7.085, -2.54), (5.842, -5.08)),  # B.Cu, 2.55 x 2.5
    pad=(2.55, 2.5),
    height=1.85,               # below the key board
    body=((-6.7, -6.76), (4.2, -0.86)),    # x0, y0, x1, y1: the nylon body (10.9 x 5.89), terminals beyond it
  ),
  post_below=2.25,             # the centre post below the key board's underside (3.85 - 1.6)
  led_window=(0.0, 5.08),      # the reverse-mount LED's hole centred here (the window 9.4 x 2.7)
  led_window_size=(9.4, 2.7),
  housing_top=15.6,            # above the plate (15.6 x 13.96: taken square)
  housing_body=13.95,          # square, through the plate
  plate_cutout=14.0,           # square, the MX standard
  plate_thickness=1.5,         # FR4; the clips are for 1.5
  board_to_plate_top=5.0,      # from the key board's top to the plate's top (the clip)
  housing_height=11.0,         # above the board
  stem_height=4.0,             # above the housing (15.0 from the board)
  pin_length=2.85,             # below the housing: 1.25 below a 1.6 mm board
  travel=4.0,
  keycap_bottom=11.6,          # the cap's skirt above the board's top, at rest (est.)
  keycap_height=9.4,           # OEM R3 (the home row), est.: to measure at M0
  keycap_size=18.0,            # 1u cap, est.
  stab_spacing={2.0: 11.938, 2.25: 11.938, 2.75: 11.938, 6.25: 50.0, 7.0: 57.15},  # half the wire's span
  stab_plate_cut=(6.75, 12.3, 0.4),   # w, h, its centre's y (plate)
  stab_holes=((-6.985, 3.05), (8.255, 3.988)),   # (y, diameter) at each housing's x (key board, NPTH)
)

SWITCH = MX
