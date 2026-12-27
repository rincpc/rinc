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
| `check.py` | build123d's | the interference and clearance report (exit 1 on any interference) |
| `render.py` | build123d's | PNGs of the assembly (default `../../../tmp/keyboard/renders`) |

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
- **Key board** (2-layer FR4 1.6, 316 x 111): a socket footprint per key carrying both the CPG135001S30
  hot-swap pads and plated holes for soldering a switch; 1N4148W a key; a white reverse-mount LED and 470
  ohm a key on the BL_K line, switched by Q1 (BL_PWM); 74HC595 (rows, Caps and SD indicators) and two
  74HC165 (columns) in the back strip left of the Rinc board; 10k pull-down arrays; 100 ohm series
  resistors on the cable's signals; 3 green indicators (power, Caps, microSD) above the Rinc's jack; GND
  poured both sides. Keep-outs over the Rinc board's ports in the back strip.
- **Cable**: production J1 is JST SH 12-pin (keyboard.md's pinout). M1 uses J2, a right-angle 1x10 2.54
  header in the Rinc board's J2 order, and a 10-way female-female Dupont jumper (~20 cm) to a right-angle
  header fitted in the Rinc board's J2: no soldering on the cable, no Rinc board change.
- **Plate**: FR4 1.2, 14.0 cut-outs, MX-spacing plate-stabilizer cut-outs, holes for the case's spigots and
  pegs, tabs at the back screws.
- **Case**: two shells split flat at z 8.6, so every port opening is a notch; 4 degree slope (outside back
  24.7, front 16.6 with 2.5 walls); 1 degree draft; 8 M2.5 x 8 screws from below into top-shell spigots
  that pass through the plate and key board, the plate clamped between the boss and the bottom shell's tube
  with 0.5 foam washers; 2 pegs; the Rinc board on 3 standoffs (MH1, MH5, MH6) and 3 pegs (MH2-4); back
  openings for USB-C, HDMI, 4 USB-A, the jack and the BOOT plunger, right openings for microSD and the
  POWER plunger (one plunger part for both, its flange in a recess in the wall); a spill dam in front of the
  Rinc board, 12 drain holes, floor ribs whose cells are the foam pockets; light tubes over the indicators.

## Checks (2026-12-27)

- ERC: 0. DRC (routed, `--schematic-parity --severity-all`): 0 errors, 0 unconnected, parity 0; 8 silk
  warnings. Rules: 0.15 mm track and space minimum (signals 0.2/0.2), vias 0.6/0.3, holes 0.3+, 0.3 to the
  outline, 0.25 from copper to the LEDs' drilled light slots (`keyboard.kicad_dru`).
- Plate DRC: 0 errors.
- `check.py`: no part, board or the plate cuts into either shell; port boxes clear their openings by 0.3.

## Verified vs still to measure (M0)

Verified from Kailh's drawings: the Choc v2 footprint (5.0 centre, 1.6 post, pins), the LED window at
(0, +4.93) (on the side away from the pins: the switches are turned 180 so it faces the back), the
CPG135001S30 socket's holes and pads, 2.2 board-to-plate-top, 3.3/3.1 housing and stem. To measure at M0:
the keycap height (4.0 assumed), the plated 3.0 holes' fit for a soldered switch, the LED window's light
through a reverse-mount LED's 1.5 x 2.4 slot, every stabilizer (no Choc v2 stabilizer drawing found; the
cut-outs are MX-spacing placeholders in `switch.py`, plate-mount low-profile stabilizers assumed), and the
Rinc parts' real heights (the boxes come from KiCad placeholder models).
