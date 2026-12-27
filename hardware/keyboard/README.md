# Rinc keyboard: key board, plate and case (milestone 1)

The design for M1 of `plans/keyboard.md`: a 65% key board (68 keys, Kailh Choc v2 hot-swap), its FR4
switch plate and a printed two-shell case holding the Rinc board. Everything here is written by scripts.
Licence: CC0 (as the rest of Rinc's hardware). Context Free LLC.

## Scripts, in order

| Script | Python | Makes |
| --- | --- | --- |
| `layout.py` | any | `layout.kle.json` (keyboard-layout-editor). The one source of key positions and the case geometry the other scripts share |
| `switch.py` | (module) | switch numbers: Choc v2 now (from Kailh's drawings), a KS-33 placeholder |
| `footprints.py` | any | `keyboard.pretty` (the Choc v2 hot-swap + solder footprint, the reverse-mount LED, stabilizer cut-outs) and `keyboard.3dshapes` (simple VRML placeholders) |
| `board.py` | any | the schematic: `keyboard.kicad_sch`, `logic`, `row0`..`row4` sheets, `fp-lib-table`. Uses `../board/sheetgen.py` and `kicadlib.py` |
| `place.py` | KiCad's | `keyboard.kicad_pcb` placed, unrouted; the net classes and fab rules in `keyboard.kicad_pro`, `keyboard.kicad_dru`. Refuses a routed board |
| `route.py` | KiCad's | routes with Trouting, pours GND on both layers, runs DRC to `route-drc.json`, marks the board routed. `--pour-only` re-pours |
| `plate.py` | KiCad's | `plate.kicad_pcb` (FR4 1.2, no copper) and `plate.dxf` |
| `export.py` | KiCad's | `out/boards.json`: both boards' parts in case coordinates (the Rinc board's from `../board/rinc-board.kicad_pcb`, read only) |
| `boxes.py` | build123d's | (module) every part as a box from its 3D model; M1's cable as boxes |
| `case.py` | build123d's | `out/case_top`, `out/case_bottom`, `out/plunger` `.step` and `.stl`. `--moulded` (2.0 walls; default 2.5 printed), `--inserts` (heat-set M2.5; default thread-forming) |
| `check.py` | build123d's | the interference, clearance and fit report (exit 1 on any interference or clearance under 0.5) |
| `render.py` | build123d's | PNGs of the assembly, top, inside, back and port bay, right side, a section (default `../../../tmp/keyboard/renders`) |
| `parts.csv` | (data) | the parts: MPNs, Digi-Key and LCSC numbers, stock and prices as checked (dated) |

KiCad's Python: `"C:/Program Files/KiCad/10.0/bin/python.exe"`. build123d's: a venv with
`pip install build123d matplotlib` (build123d 0.15.0, matplotlib 3.11.2, numpy 2.5.5; ~630 MB). Trouting
(MIT, v0.5.2) as for the Rinc board: `TROUTING` (a checkout) and `TROUTING_PY` (numpy, scipy, shapely,
Pillow). Run Trouting under pcbtool's `bakeoff/scripts/watch.py` to cap its memory: one job needs ~2.6 GB
on this 316 x 111 board, so `--jobs=1` (the default).

```
python layout.py && python footprints.py && python board.py
"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe" sch erc keyboard.kicad_sch
"C:/Program Files/KiCad/10.0/bin/python.exe" place.py
"C:/Program Files/KiCad/10.0/bin/python.exe" route.py          # ~21 min, peak 2.6 GB
"C:/Program Files/KiCad/10.0/bin/python.exe" plate.py
"C:/Program Files/KiCad/10.0/bin/python.exe" export.py
<venv>/Scripts/python.exe case.py && <venv>/Scripts/python.exe check.py && <venv>/Scripts/python.exe render.py
kicad-cli pcb render --side bottom -o keyboard_bottom.png keyboard.kicad_pcb    # the boards' own pictures
```

`out/`, `route-drc.json` and KiCad's local files are kept out of git (`.gitignore`); re-run the scripts to
make them.

## What's in it

- **Layout**: standard 65%, 19.05 mm pitch; 5 x 15 matrix; Fn legends in `layout.py`. Case inside
  316 x 111 (1 mm more each way than the plan, so the screw bosses clear the keycaps).
- **Clearances** (`layout.CLEAR`, 0.5): every part, board and the plate at least 0.5 from the case, for a
  print's +-0.2 and room to mould. The Rinc board 0.5 from the back and right walls; the key board's and
  plate's outlines 0.75 inside the walls at the split (`OUTLINE_GAP`: 0.5 at their tops after the walls'
  draft); spigot holes and tube notches 0.5 a side; light tubes 0.5 over the key board. Pegs are locating
  fits, 0.3 a side (`PEG_FIT`; the Rinc board's 0.25).
- **Key board** (2-layer FR4 1.6, 314.5 x 109.5): a socket footprint per key carrying both the CPG135001S30
  hot-swap pads and plated holes for soldering a switch; MMSD4148 a key; a white reverse-mount LED
  (Lite-On LTW-C230DS) and 560 ohm a key on the BL_K line (3.75 mA at 5 V: Vf ~2.9 at 4 mA), switched
  by Q1 (AO3400A, BL_PWM); 74HC595 (rows, Caps and SD indicators) and two
  74HC165 (columns) in the back strip left of the Rinc board; 10k pull-down arrays; 100 ohm series
  resistors on the cable's signals; 3 yellow-green indicators (Lite-On LTST-C230KGKT, 560 ohm, 2.6 mA from
  3.3 V: power, Caps, microSD) above the Rinc's jack; GND poured both sides. Keep-outs over the Rinc
  board's ports in the back strip. The LEDs sit in 2.0 x 2.0 cut-outs (the C230's lens 1.5 x 1.2; the
  data sheet suggests 2.1 x 2.3 for its own pads), pads 1.4 x 1.6 at 3.8 centres, 0.2 from the cut-out
  (`keyboard.kicad_dru`). Reference texts that would overlap pads, the outline or each other are moved or
  hidden by `place.py`.
- **Cable**: production J1 is JST SH 12-pin (keyboard.md's pinout). M1 uses J2, a right-angle 1x10 2.54
  header (Samtec TSW-110-08-T-S-RA) under the space bar, its pins pointing back, in the Rinc board's J2
  order, and a 10-way female-female Dupont jumper (20 cm; 1x1 housings, 14 x 2.5 x 2.5) to the same
  header hand-fitted in the Rinc board's J2 pointing forward over the board's front edge. The route
  (`boxes.cable`, checked by `check.py`): forward off the Rinc board's housings (z 6.5-9.2, over the spill
  dam), across the foam pockets as a flat ribbon (z 5.2-6.5) and back up to the key board's housings:
  ~163 mm between the housings, nothing crossed (0.7 under the nearest switch). Unplug one end to open
  the case. No soldering on the cable, no Rinc board change beyond the header.
- **Plate**: FR4 1.2, 14.0 cut-outs, MX-spacing plate-stabilizer cut-outs, holes for the case's spigots and
  pegs, tabs at the back screws.
- **Case**: two shells split flat at z 7.275 (`layout.SPLIT_Z`, the side buttons' axis), so every opening
  is a notch; outside 321 x 116 with 2.5 walls (the POWER pad 1.3 more), 4 degree slope (back 24.7, front
  16.6); 1 degree draft; 8 M2.5 x 8 screws from below into top-shell spigots that pass through the plate
  and key board, the plate clamped between the boss and the bottom shell's tube with 0.5 foam washers; 2
  pegs; the Rinc board on 3 standoffs (MH1, MH5, MH6) and 3 pegs (MH2-4); a spill dam in front of the
  Rinc board, 12 drain holes, floor ribs whose cells are the foam pockets; light tubes over the indicators.
  - The back's **port bay**: the USB-C, HDMI and USB-A faces are flush with the board's edge, 0.5 inside
    the wall, so the wall is cut away in front of them as far as the largest plugs' overmolds need (USB-C
    12.35 x 6.5 and USB-A 16 x 8 from the specifications, HDMI 21 x 11 est.) and a 1.5 port panel in the
    top shell stands 0.2 in front of the faces, its openings each face and 0.4. HDMI's face reaches 0.8
    through the panel (1.6 inside the case's outside). The jack's nose reaches the wall's outside: a
    plain opening, 0.4 in. The board's edge shows in a slot under the panel.
  - **BOOT**: a 1.6 pin hole for a paper clip on SW1's actuator, 3.3 deep (no room for a plunger's flange
    beside the USB-C plug's overmold).
  - **POWER**: a plunger (`out/plunger`): a 3.0 pin in a 3.5 hole through a raised pad (9 across, 1.3
    proud), its 5.0 x 1.0 flange in a 5.8 cavity inside the wall, both halved by the split, so it drops in
    before the shells close. 0.25 from the actuator at rest; the switch clicks at 0.45 (EVQ-P7A, 0.2
    travel), the flange stops it at 0.6; the pin 0.8 proud of the pad, 0.2 at the stop.
  - **microSD**: the slot (face and 0.4) and a notch round it through the wall (a R 8 cylinder, 11.6 wide
    at the outside, 6.5 tall): the card's end is 0.8 inside the wall's inside, reached with a fingernail.

## Checks (2026-12-27)

- ERC: 0. DRC (routed, `--schematic-parity --severity-all`): 0 errors, 0 warnings (silk included), 0 unconnected, parity 0; 4398 tracks, 418 vias (Trouting, ~23 min, peak 2.6 GB). Rules: 0.15 mm track and space
  minimum (signals 0.2/0.2), vias 0.6/0.3, holes 0.3+, 0.3 to the outline, 0.2 from the LEDs' pads to
  their cut-outs (`keyboard.kicad_dru`).
- Plate DRC: 0 errors.
- `check.py`: no interference; every part, board, the plate and the cable at least 0.5 from the
  case (least: the key board's top edge 0.55 at the back, the plate's 0.51, keycaps to a screw boss 0.62,
  key board parts 0.88); the port faces 0.4 inside their openings and at most 0.4 inside the outside where
  their plugs meet it (USB 0.2, HDMI through the panel, the jack 0.4); the overmolds free; the plunger's
  fits, gap, travel, stops and drop-in at the split; BOOT's hole 1.17 from the bay; the microSD notch 11.6
  wide; Rinc parts 2.75 under the key board (1.69 to its parts); the cable route 0.71 from the nearest part.

## Verified vs still to measure (M0)

Verified from Kailh's drawings: the Choc v2 footprint (5.0 centre, 1.6 post, pins), the LED window at
(0, +4.93) (on the side away from the pins: the switches are turned 180 so it faces the back), the
CPG135001S30 socket's holes and pads, 2.2 board-to-plate-top, 3.3/3.1 housing and stem. To measure at M0:
the keycap height (4.0 assumed), the plated 3.0 holes' fit for a soldered switch, the LED window's light
through the LTW-C230DS in its 2.0 cut-out, every stabilizer (no Choc v2 stabilizer drawing found; the
cut-outs are MX-spacing placeholders in `switch.py`, plate-mount low-profile stabilizers assumed), and the
Rinc parts' real heights (the boxes come from KiCad placeholder models), the plugs' overmolds (the bay's
sizes), the printer's real tolerance on the 0.5 clearances and the plunger's fits, and reaching the
microSD card with a fingernail.
