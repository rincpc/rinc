# Rinc keyboard: key board, plate and case (milestone 1)

The design for M1 of `plans/keyboard.md`: a 65% key board (68 keys, MX-style switches in hot-swap sockets), its FR4
switch plate and a printed two-shell case holding the Rinc board. Everything here is written by scripts.
Licence: CC0 (as the rest of Rinc's hardware). Context Free LLC.

## Scripts, in order

| Script | Python | Makes |
| --- | --- | --- |
| `layout.py` | any | `layout.kle.json` (keyboard-layout-editor). The one source of key positions and the case geometry the other scripts share |
| `switch.py` | (module) | switch numbers: MX (HanElectricity/Kailh drawings: switch, socket, stabilizers, keycap estimate) |
| `footprints.py` | any | `keyboard.pretty` (the MX hot-swap + solder footprint, the reverse-mount LED, the plate-mount stabilizers' board holes) and `keyboard.3dshapes` (simple VRML placeholders) |
| `board.py` | any | the schematic: `keyboard.kicad_sch`, `logic`, `row0`..`row4` sheets, `fp-lib-table`. Uses `../board/sheetgen.py` and `kicadlib.py` |
| `place.py` | KiCad's | `keyboard.kicad_pcb` placed, unrouted; the net classes and fab rules in `keyboard.kicad_pro`, `keyboard.kicad_dru`. Refuses a routed board |
| `route.py` | KiCad's | routes with Trouting, pours GND on both layers, runs DRC to `route-drc.json`, marks the board routed. `--pour-only` re-pours |
| `plate.py` | KiCad's | `plate.kicad_pcb` (FR4 1.5, no copper) and `plate.dxf` |
| `export.py` | KiCad's | `out/boards.json`: both boards' parts in case coordinates (the Rinc board's from `../board/rinc-board.kicad_pcb`, read only) |
| `fab.py` | KiCad's | `out/fab/`: the key board's and plate's order package (Gerbers zipped, BOM and placement files for JLCPCB, PCBWay, MacroFab and others, a BOM with Digi-Key links) by `../board/fab.py`; how to order: `../board/ORDERING.md` |
| `boxes.py` | build123d's | (module) every part as a box from its 3D model; M1's cable as boxes |
| `case.py` | build123d's | `out/case_top`, `out/case_bottom`, `out/plunger` `.step` and `.stl`. `--moulded` (2.0 walls; default 2.5 printed), `--inserts` (heat-set M2.5; default thread-forming) |
| `check.py` | build123d's | the interference, clearance and fit report (exit 1 on any interference or clearance under 0.5) |
| `render.py` | build123d's | PNGs of the assembly, top, inside, back and port bay, right side, a section (default `../../../tmp/keyboard/renders`) |
| `parts.csv` | (data) | the parts: MPNs, Digi-Key and LCSC numbers, stock and prices as checked (dated) |

KiCad's Python: `"C:/Program Files/KiCad/10.0/bin/python.exe"`. build123d's: a venv with
`pip install build123d matplotlib` (build123d 0.15.0, matplotlib 3.11.2, numpy 2.5.5; ~630 MB). Trouting
(MIT, v0.5.2) as for the Rinc board: `TROUTING` (a checkout) and `TROUTING_PY` (numpy, scipy, shapely,
Pillow). Run Trouting under pcbtool's `bakeoff/scripts/watch.py` to cap its memory: one job needs ~2.6 GB
on this 314 x 106 board, so `--jobs=1` (the default).

```
python layout.py && python footprints.py && python board.py
"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe" sch erc keyboard.kicad_sch
"C:/Program Files/KiCad/10.0/bin/python.exe" place.py
"C:/Program Files/KiCad/10.0/bin/python.exe" route.py          # ~35 min, peak 2.5 GB
"C:/Program Files/KiCad/10.0/bin/python.exe" plate.py
"C:/Program Files/KiCad/10.0/bin/python.exe" export.py
<venv>/Scripts/python.exe case.py && <venv>/Scripts/python.exe check.py && <venv>/Scripts/python.exe render.py
kicad-cli pcb render --side bottom -o keyboard_bottom.png keyboard.kicad_pcb    # the boards' own pictures
```

`out/`, `route-drc.json` and KiCad's local files are kept out of git (`.gitignore`); re-run the scripts to
make them.

## What's in it

- **Layout**: standard 65%, 19.05 mm pitch; 5 x 15 matrix; Fn legends in `layout.py`. Case inside
  316 x 108.9: the first row's switches 0.5 in front of the Rinc board's USB-A ports, the key board over
  the Rinc board's back strip (its tall ports under the key board's bare back edge, 0.6 below it), the
  rest of the Rinc board under the back rows.
- **Clearances** (`layout.CLEAR`, 0.5): every part, board and the plate at least 0.5 from the case, for a
  print's +-0.2 and room to mould. The Rinc board 0.5 from the back and right walls; the key board's and
  plate's outlines 0.75 inside the walls at the split (`OUTLINE_GAP`: 0.5 at their tops after the walls'
  draft); spigot holes and tube notches 0.5 a side; light tubes 0.5 over the key board. Pegs are locating
  fits, 0.3 a side (`PEG_FIT`; the Rinc board's 0.25).
- **Key board** (2-layer FR4 1.6, 314.4 x 105.6): a socket footprint per key carrying both the
  CPG151101S11 (Kailh pattern) hot-swap pads and plated holes for soldering a 5-pin MX switch; MMSD4148 a key; a white reverse-mount LED
  (Lite-On LTW-C230DS) and 560 ohm a key on the BL_K line (3.75 mA at 5 V: Vf ~2.9 at 4 mA), switched
  by Q1 (AO3400A, BL_PWM); 74HC595 (rows, Caps and SD indicators) and two
  74HC165 (TI; columns) in the back strip left of the Rinc board; 10k pull-down arrays; 100 ohm series
  resistors on the cable's signals; 3 yellow-green indicators (Lite-On LTST-C230KGKT, 560 ohm, 2.6 mA from
  3.3 V: power, Caps, microSD) above the Rinc's jack; GND poured both sides. The LEDs sit in 2.0 x 2.0 cut-outs (the C230's lens 1.5 x 1.2; the
  data sheet suggests 2.1 x 2.3 for its own pads), pads 1.4 x 1.6 at 3.8 centres, 0.2 from the cut-out
  (`keyboard.kicad_dru`). Reference texts that would overlap pads, the outline or each other are moved or
  hidden by `place.py`.
- **Cable**: production J1 is JST SH 12-pin (keyboard.md's pinout). M1 uses J2, a right-angle 1x10 2.54
  header (Samtec TSW-110-08-T-S-RA) under the space bar, its pins pointing back, in the Rinc board's J2
  order, and 10 female-female jumpers (150 mm, Adafruit 1950) to the same header hand-fitted in the Rinc
  board's J2 on its UNDERSIDE, pointing forward (a pocket in the floor takes it). The route
  (`boxes.cable`, checked by `check.py`): forward under the Rinc board, up over the spill dam, on the
  floor ribs and up into the key board's housings: ~118 mm between the housings, 0.78 from the nearest
  part. Unplug one end to open the case. No soldering on the cable, no Rinc board change beyond the
  header. A direct board-to-board joint was rejected (the key board tilts 5 degrees, 6-12 mm up).
- **Plate**: FR4 1.5 (JLC offers 1.2 or 1.6: Durock V3 plate-mount stabilizers fit 1.2-1.6), 14.0
  cut-outs, Cherry plate-mount stabilizer cut-outs, holes for the case's spigots and
  pegs, tabs at the back screws.
- **Case**: two shells split flat at z 7.275 (`layout.SPLIT_Z`, the side buttons' axis), so every opening
  is a notch; outside 321 x 113.9 with 2.5 walls (the POWER pad 1.3 more), 5 degree slope (back 25.7,
  front 15.7; moulded 2.0 walls: 320 x 112.9, back 25.2, front 15.3; the home row's key tops ~33.2, OEM R3
  caps est.); 1 degree draft; 8 M2.5 x 8 screws from below into top-shell spigots that pass through the plate
  and key board, the plate clamped between the boss and the bottom shell's tube with 0.5 foam washers; 2
  pegs; the Rinc board on 3 standoffs (MH1, MH5, MH6) and 3 pegs (MH2-4); a floor pocket under the
  Rinc board's J2 header; a spill dam in front of it, 12 drain holes, floor ribs whose cells are the foam
  pockets (none under the Rinc board: its warm parts U2, U4, U5, U6, Q2 have 4.2-5.4 of air above them);
  light tubes over the indicators.
  - The back's **port bay**: the USB-C, HDMI and USB-A faces are flush with the board's edge, 0.5 inside
    the wall, so the wall is cut away in front of them as far as the largest plugs' overmolds need (USB-C
    12.35 x 6.5 and USB-A 16 x 8 from the specifications, HDMI 21 x 11 est.) and a 1.5 port panel in the
    top shell stands 0.2 in front of the faces, its openings each face and 0.4. HDMI's face reaches 0.8
    through the panel (1.6 inside the case's outside). The jack's nose reaches the wall's outside: a
    plain opening, 0.4 in. Below the split the bottom shell is cut only for each plug's overmold (and
    0.5), so the wall closes up to the board between and under them: no open slot.
  - **BOOT**: a 1.6 pin hole for a paper clip on SW1's actuator, 3.3 deep (no room for a plunger's flange
    beside the USB-C plug's overmold).
  - **POWER**: a plunger (`out/plunger`): a 3.0 pin in a 3.5 hole through a raised pad (9 across, 1.3
    proud), its 5.0 x 1.0 flange in a 5.8 cavity inside the wall, both halved by the split, so it drops in
    before the shells close. 0.25 from the actuator at rest; the switch clicks at 0.45 (EVQ-P7A, 0.2
    travel), the flange stops it at 0.6; the pin 0.8 proud of the pad, 0.2 at the stop.
  - **microSD** (Hirose DM3AT push-push): a 12 x 7 slot through the wall on the card, flared to 14.8 x 11
    at the outside. From Hirose's drawing, the card's end from the wall's outside: latched 1.7 in, pushed
    to the over-stroke 2.5 in (a nail reaches it through the slot; a fingertip, R 8, reaches 2.2 and its
    pad gives the rest), ejected 2.3 out to grab (moulded: 1.2 in, 2.0, 2.8 out).

## Checks (2026-12-27)

- ERC: 0. DRC (routed, `--schematic-parity --severity-all`): 0 errors, 0 warnings (silk included), 0 unconnected, parity 0; 4938 tracks, 516 vias (Trouting, ~35 min, peak 2.5 GB). Rules: 0.15 mm track and space
  minimum (signals 0.2/0.2), vias 0.6/0.3, holes 0.3+, 0.3 to the outline, 0.2 from the LEDs' pads to
  their cut-outs (`keyboard.kicad_dru`).
- Plate DRC: 0 errors.
- `check.py` (printed and `--moulded`): no interference; every part, board, the plate and the cable at
  least 0.5 from the case; the Rinc parts 0.64 under the key board (J5), 0.51 under its parts (J5 under
  LED12); the warm parts' air 4.17-5.35 (rule 2.0); the port faces in their openings, the overmolds free;
  the bottom shell open under the bay only for the overmolds; the plunger's fits, travel, stops and
  drop-in; BOOT's hole 1.17 from the bay; the microSD's slot and the card's travel (above); the cable
  0.78 from the nearest part; the heights and depth printed (section 7).

## Verified vs still to measure (M0)

Verified from HanElectricity's CPG151101D06 and CPG151101S11-16 drawings: the MX footprint (4.0 centre,
1.75 pegs, pins), the LED window at (0, +5.08) (away from the pins: the switches are turned 180 so it
faces the back), the socket's holes and pads (1.85 tall), 5.0 board-to-plate-top, 11.0 housing, 4.0
travel; Cherry's stabilizer spacing. To measure at M0: the keycap height (OEM R3 ~9.4 assumed, its skirt
11.6 above the board), the plated 3.0 holes' fit for a soldered switch, the LED window's light through
the LTW-C230DS, the 6.25u stabilizer in a 1.5 plate, and the Rinc parts' real heights (the boxes come from KiCad placeholder models), the plugs' overmolds (the bay's
sizes), the printer's real tolerance on the 0.5 clearances and the plunger's fits, and pushing and pulling
the microSD card on a print.
