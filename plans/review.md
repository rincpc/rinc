# The Rinc board: a reviewer's checklist before ordering

The board in hardware/board (rev A, 137.5 x 40 mm, 4 layers), reviewed 2026-12-26 against the parts'
datasheets. Each item has a status:

- **OK**: checked, and right.
- **Fixed**: wrong, and fixed today (how it was checked is given).
- **Issue**: wrong or risky; a fix is recommended, for the user to decide.
- **To do**: not yet checked.

Datasheets were read from the makers' sites (links at the end). Board positions are in mm from the
board's top left corner (the back edge, with the connectors, is y = 0).

## Summary

### Fixed today

| What | Fix | Checked by |
|---|---|---|
| J1's 4 hole_clearance errors (USB-C pads 0.19 mm from its pegs) | rinc-board.kicad_dru: 0.19 mm for J1's own pegs against J1's own pads only | GCT's land pattern matches; DRC: 0 errors |
| 3 dangling GND stubs from the reference block (a 0.72 mm track off C4, two vias to In1 only) | unlocked, then removed, in separate runs | DRC, ring one island, HDMI copper unchanged (hash) |
| The hub crystal's load caps: 18 pF gave ~12 pF, but the ABM8-24.000MHZ-B2-T is 18 pF | C21, C22 to 27 pF (board.py, the schematic, the board's values) | ERC, DRC parity clean |
| The hub's exposed pad (its only ground) had one via | three more 0.6/0.3 GND vias in it, clear of the B.Cu lines | DRC |
| VBUS had 0.15-0.2 mm necks between the USB-C and the port switches | 38 segments widened where clear (most to 0.5 mm; one by J1's peg to 0.4) | DRC |
| The board's title block was still Raspberry Pi's | set as the schematic's (Rinc board, rev A, the MIT attribution) | |
| Risky 1: VBUS to U6 at 0.15 mm (40 mm), to U5 at 0.15 mm | a new 1.0 mm run to U6 along the back edge (B.Cu, 0.8/0.4 vias in pairs); 84 5 V segments widened to 0.6-1.0 where clear; the old 0.15 mm feed to U6 removed | DRC; the path resistances below |
| Risky 2: U2 (AP2112K, SOT-23-5) ran hot | AP7361C-33Y5-13 (1 A, SOT-89-5) on a GND pour with vias (10 x 7 mm, 11 vias; since 2026-12-27 at the board's left end, 5 x 14 mm, 60 mm2 filled, 20 vias); C49 10 uF at its output | ERC, DRC, parity |
| Risky 3: the power-off could restart | C48 4.7 uF from PWR_OFF to GND | timing below |
| Risky 4: bulk caps 100 uF 1206 (likely 6.3 V) | C35, C36: 100 uF 10 V 1210 (CL32A107MPVNNNE); C33, C34 10 V | parity |
| Risky 5: no input protection | F2 4 A fuse (0466004.NRHF) and D3 SMF5.0A TVS at J1; then an over-voltage switch between F2 and VBUS: first U14 an AW32901FCR (2026-12-26), now discrete (2026-12-27: Q2 AO4485 P-FET, U14 ATL431LIBQ, Q3, D4; trips at 5.49-5.73 V, 28 V in) | ERC, DRC, parity; HDMI hash, ring, audio unchanged; ngspice (tmp/ovp3) |
| Minor 3: 12 uF on USB-C VBUS | C1 4.7 uF: 6.7 uF in all | |
| Licence: wording, THIRD_PARTY.md, the button's footprint | see section 4 | |

### Issues, by severity

**Would not work**: none found. Every footprint checked matches its datasheet, and the pinouts match.

**Risky**

1. **VBUS to U6 (ports 3, 4) still runs 40 mm at 0.15 mm, and 5 mm to U5** (B.Cu, between the hub's
   lines: no room to widen in place). At 1.5 A that is about 0.2 V lost and the track hot. Fix: reroute
   the 5 V trunk at 0.5 mm or more (or a 5 V pour on B.Cu along the back edge).
   **Fixed.** J1 to F2 is 0.6-1.0 mm. F2 to U6 is a new 1.0 mm run along the back edge. The narrowest
   part of any switch's feed is 0.5 mm (21 mm of B.Cu to U5, hemmed in by vias). Copper resistance from J1
   (1 oz, the fuse 14 mohm included): U2 20 mohm, U5 60 mohm, U6 74 mohm (it was 207). At 1.5 A per
   switch that is 90 mV to U5 and 110 mV to U6; at 3 A all through one path, 180 and 220 mV. Only J2 pin 9
   (a test header, not fitted) still has a 0.15 mm feed.
2. **The 3.3 V LDO (U2, AP2112K, SOT-23-5) runs hot.** 5 V to 3.3 V at 0.25 to 0.35 A is 0.4 to 0.6 W;
   at 184 C/W that is 75 to 110 C above the air (shutdown at 160 C). Fix: a 1 A LDO in SOT-89 or SOT-223
   with an EN pin (AP7361C class), or a small buck. At least measure it on the first boards, all ports loaded.
   **Fixed.** U2 is the Diodes AP7361C-33Y5-13: 1 A, SOT-89-5, EN, stable with ceramic caps (1 uF in,
   2.2 uF out at least), dropout 90-140 mV at 300 mA (fine from 4.5 V), 6.5 V absolute max, 100 ohm
   output discharge when off. About $0.47 at JLC (C460397), in stock. Its GND tab sits on a 10 x 7 mm F.Cu
   GND pour with 11 vias to the GND plane: an estimated 70-90 C/W, so 0.43-0.6 W gives a 30-55 C rise
   (it was 75-110 C). Measure it on the first boards. Since 2026-12-27 U2 sits at the board's left end
   (its place went to the over-voltage switch), with C1 and C49 above it. Its pour there runs down the
   empty strip to MH2: 5 x 14 mm, 60 mm2 filled (the old one 49), with 20 vias. The TI TPS73733 was cheaper but has no discharge
   and a 6 V absolute max.
3. **The power-off can fail to stay off.** The hold path (3.3 V, 10k, the BAT54C) keeps EN above 1.5 V
   while the 3.3 V is above about 1.9 V; Q1's gate is the falling 3.3 V itself (GPIO 9), and a 2N7002's
   threshold is up to 2.5 V. If Q1 lets go first, the LDO turns on again and the board restarts. The
   AP2112's 60 ohm discharge helps. Fix (cheap): 1 to 4.7 uF from PWR_OFF to GND, so Q1 stays on for tens of
   ms after GPIO 9 lets go. At least test 50 or more power-offs on the first boards.
   **Fixed.** C48 4.7 uF on PWR_OFF. It drains through R16 100k and the pin's pull-down (worst case about
   33k): a time constant of 90-155 ms. Q1 stays on (gate above 2.5 V) for 26 ms or more. The AP7361C's
   100 ohm discharge takes the 3.3 V (about 50 uF) under 0.5 V in about 10 ms, so the margin is 2.5 to 4
   times. EN's high level is 1.0 V and its low level 0.3 V. A new start is locked out for about 0.5 s.
   Still test 50 power-offs on the first boards.
4. **The ports' bulk caps (C35, C36: 100 uF 1206) are likely 6.3 V parts on 5 V**, where a ceramic keeps
   only 20-30% of its value. USB asks 120 uF a port. Plugging a device in may dip the other ports. Fix:
   100 uF 10 V in 1210, or a 150 uF polymer cap.
   **Fixed.** C35, C36: Samsung CL32A107MPVNNNE (100 uF, 10 V, X5R, 1210; about 40-50 uF left at 5 V;
   Murata GRM32ER61A107ME20L the alternate). C35 now sits beside U5, C36 beside U6. C33, C34 (the
   switches' 1 uF inputs) are 10 V X5R (GRM155R61A105KE15D), C33 now at U6.
5. **The USB-C input has no protection** past the ESD array: no fuse, no TVS. A faulty supply over 6 V
   kills U2 (6.5 V max) and the switches (6 V). Fix: a 5 V TVS (SMF5.0A class) on VBUS, if room.
   **Fixed.** F2, a Littelfuse 0466004.NRHF (4 A very fast, 32 V, 1206, about 14 mohm) between J1's VBUS
   (now the net VBUS_IN) and VBUS, then D3, an SMF5.0A TVS (SOD-123F) to GND. Both sit by J1 on 0.6-1.0 mm
   copper. Note: the SMF5.0A breaks down at 6.4 V or more and clamps at 9.2 V, above the switches' 6 V
   absolute max. It stops spikes and makes F2 open on a supply that stays high, but a slow overvoltage
   between 6 and 6.4 V can still reach U5 and U6.
   **Fixed (2026-12-26, the user's choice: an over-voltage switch), then made discrete (2026-12-27, the
   user's choice: every part stocked at Digi-Key and at LCSC).** The first fix was U14, an Awinic AW32901FCR
   (FCQFN-12, sold only at LCSC; its footprint stays in rinc.pretty). It is now a discrete switch between
   F2 and VBUS (tmp/ovp3/review.md has the worst case, the ngspice runs and the plots):
   - Q2, a P-FET in SO-8 (AOS AO4485, 40 V; alternate onsemi FDS6679AZ, 30 V, the same pinout), sources on
     VBUS_F, drains on VBUS.
   - U14, an ATL431LIBQ (TI, 0.5 %, SOT-23), with the trip divider R32 33k and R33 27k (0.1 %, 25 ppm).
   - Q3 (MMBT3906LT1G) ties Q2's gate to its source above the trip; R36 3.3k and R37 4.7k (0.25 W) are its
     base resistors.
   - R35 470k and C51 33n turn Q2 on about 10 ms after plug-in, ramping VBUS in about 2.5 ms; C52 1n
     (gate to drain) slows the ramp.
   - R34 1.2M gives about 120 mV of hysteresis.
   - D4 (MM3Z12VT1G, 12 V) holds Q2's gate under its 20 V.
   - R38 1 ohm and C53 1 uF 50 V damp the cable's ring at a hot plug (45 V from 28 V without them, 36.5 V
     with).

   The trip is 5.49-5.73 V rising, guaranteed over -40 to 125 C (typical 5.60), and the release
   5.37-5.60 V. That clears USB's 5.25 V and stays under the TPS2069C's 6 V. The AW32901's window was
   5.35-5.95 V. A wrong supply up to 20 V (working) or 28 V (surviving) is only cut off; F2 stays whole.

   It turns off in microseconds, not the AW32901's 50 ns: a 5 to 9 V step under 3 A reaches 5.51-5.60
   V at VBUS. D3 stays at the output (VBUS), as before, for faster edges.

   The design drawn first in tmp/ovp2 stayed off at 5 V. Its 47k base resistor turned the ATL431's 65 uA
   below the trip into 3 V, so the PNP was always on. That was found in simulation and fixed with
   R36 = 3.3k.

   Q2's on-resistance at 4.75 V in, 3 A, is about 19 mohm typical (the AW32901 27); at a high corner,
   about 42 (the AW32901 37 max).

   Copper and switch from J1 (tmp/silk/drop3.py, Q2 at 19 mohm): U2 42 mohm, U5 69, U6 80. With the
   AW32901 they were 43, 80 and 91 by the same count.

   Off, the board draws about 0.1 mA from the USB-C (the divider 93 uA, U14's sub-threshold current).

   Test on the first boards (tmp/ovp3/review.md section 7):
   - 5.0 V in: VBUS on about 10 ms later.
   - A slow ramp: off between 5.49 and 5.73 V, back on 0.1 V lower.
   - 9-20 V: VBUS off.
   - A 20 V hot plug through a cable: VBUS_F under 30 V.
   - 3 A at 4.75 V in.
   - Plugging devices in and out: no false trips.
6. **The microSD footprint (J7, KiCad's): checked, matches** Hirose's drawing CL0609-0031-0-00
   (DM3AT-SF-PEJM5, sheet 1, recommended PCB layout; the user fetched it 2026-12-26): signal pads 0.7 x 1.2
   on a 1.1 pitch, pin 1 (DAT2) at the row's right end, 7.7 from pin 8 to pin 1 and 8.65 to the end pad;
   shell and detect pads 1.0 x 1.2, 1.0 x 2.8, 1.3 x 1.9 and 0.8 at the drawing's places (15.1 and 14.65
   below the row). The drawing's no-copper areas are keep-outs in the footprint, and DRC is clean. The
   drawing asks for a 0.12 mm stencil: note it in the fab order.

**Minor or cosmetic**

1. **HDMI J3 is 10029449-111RLF; KiCad's footprint is for -x01xLF.** Amphenol's drawing: the same pads,
   the rear legs 4.95 mm behind the front ones instead of 4.90 (1.30 mm holes: fits). Order -101RLF (or
   -001RLF), which match the footprint exactly, or keep -111RLF.
2. **Both side buttons' plates sit 0.3 mm inside the board edge** (SW1 at the back edge, SW2 at the
   right end). A finger can't press them through a case wall: the case needs plungers.
3. **USB-C VBUS has 12 uF** (C1 10 uF, C33, C34): USB allows 10 uF at attach. Harmless in practice.
   **Fixed**: C1 is 4.7 uF 25 V (CL21A475KAQNNNE), so 6.7 uF in all. Since the over-voltage switch (Risky 5),
   the USB-C sees only C50's 0.1 uF and the damper's 1 uF (R38, C53) at plug-in; the rest is behind Q2, which
   turns on about 10 ms later.
4. **HDMI's +5 V has no backdrive diode.** A TV could feed 5 V back through F1 while the board is unplugged.
5. **No ESD at the jack or the microSD.** The DAC's outputs are behind the 100 uF caps; its pins are 2 kV HBM.
6. **The headphone caps have no bleed resistors** (10k to 47k from the jack side to GND): a click on plugging in.
7. **The board can't tell what the USB-C source offers** (Rd only). CC1 and CC2 could go to GPIO 28 and 29
   (free, ADC) to read it.
8. **Silkscreen** (fixed 2026-12-27): was 143 silk-over-copper, 100 overlaps, 9 near the edge (DRC
   warnings) and no board name, revision or licence; now 2 warnings left (KiCad's own jack footprint's
   lines past the back edge, where the jack stands out).
9. **re-runs**: route.py's unhang() skips locked items, so stubs cut off from the locked block stay;
   route.py now adds vias to the chips' exposed pads before routing (pad_vias).

## Pre-order checks (2026-12-27)

Details, scripts and plots: tmp/sim/report.md, tmp/sim/plots.

- **Impedance** (field solver js-2d-fields, cross-checked by Hammerstad-Jensen and IPC-2141 within 2 %).
  HDMI pairs (0.20 mm, gaps 0.25-0.30, F.Cu over In1) on JLC04161H-7628 (0.2104 mm 7628, Er 4.4, with
  mask): 108-112 ohm differential, +8 to +12 %; on OSH Park's 4-layer (0.1999 mm FR408HR, Er 3.61):
  115-119. 100 ohm at JLC would need 0.24 mm at 0.25 gap (or 0.26 at 0.30). Left as drawn (locked): 6-12
  mm behind 220 ohm series resistors at 252 Mbit/s, shorter than the edges' critical length. USB: every
  pair runs at full speed (12 Mbit/s), mostly routed apart (65-72 ohm each): no change needed.
- **Power latch and start-up** (ngspice, the OVP's netlist and models from tmp/ovp3): on by a press, short
  press while on, reset/reboot/BOOTSEL, unplug and re-plug (stays off), plug-in with no press (stays off):
  all as meant. The power-off stays off in all corners (Q1 Vth 1.0-2.5 V, EN threshold 0.3-1.0 V, C48 2.5
  uF, loads 20-300 mA): the 3.3 V is under 0.5 V in 6 ms, and Q1 holds 21 ms or more (3.4-6x margin). That
  relies on the RP2350's pads not conducting back into the falling 3.3 V (5 V-tolerant, failsafe:
  datasheet); scope PWR_OFF at bring-up step 5.
- **Fixed: C25, the hub's RESET_N cap, 100 nF to 1 uF.** With the button held while plugging in, or JP1,
  the 3.3 V follows the OVP's 2.5 ms VBUS ramp (1.2 ms 10-90 %), over the USB2514B's 400 us; the hub then
  needs RESET_N low until the supply is up, but 10k/100 nF had it at 1.4 V. With 1 uF it is 0.2 V, and
  released 9 ms after a normal start. Same part as C33 (no new BOM line). DRC, ERC, parity, HDMI hash, the
  ring, audio_check and drop3 unchanged.
- **Order package**: hardware/board/fab.py (Gerbers zipped, JLC CPL and BOM, a BOM with Digi-Key links; the key board and plate
  through hardware/keyboard/fab.py). JLC estimate, 5 boards: parts ~$88, fees ~$103 (38 extended parts),
  ~$191 assembled before bare boards and shipping. The key board's parts are all on the bottom (its
  sockets sit under the switch footprints): one side of assembly.

## 1. DRC, ERC and the routing state

| Check | Status | Evidence |
|---|---|---|
| DRC errors | OK | 0 after the J1 rule (was 4 hole_clearance) |
| Unconnected | OK | 0 |
| Schematic parity | OK | 0 |
| Dangling tracks and vias | Fixed | 3 removed (were warnings) |
| ERC | OK | 0 errors; 97 library warnings (lib_symbol_issues, footprint_link_issues: RPI_COMPILED not in the table) |
| +1V1 ring under U1 | OK | one island after each refill |
| HDMI copper (45 items) | OK | unchanged: same hash before and after |
| DRC's remaining warnings | OK | 33 lib_footprint_issues (RPI_COMPILED not in the table: expected); 2 silk_edge_clearance (J8's stock footprint, its lines past the edge where the jack stands out) |

The custom rule (rinc-board.kicad_dru) only eases hole_clearance to 0.19 mm where both items are J1's
and one is an NPTH hole. It was tested: with a wrong condition the 4 errors stayed.

## 2. Footprints against the datasheets

Pin 1 and orientation were checked from each footprint's pads on the board, not just its name.

| Part | Footprint | Checked | Status |
|---|---|---|---|
| U1 RP2354A | Raspberry Pi's own (RPI_COMPILED:rpi_rp2350a_vias), locked | the reference design; RP2354A is pin for pin the RP2350A (datasheet 14.3) | OK |
| U12 TLV320DAC3100IRHBR | QFN-32 5x5, 0.5, EP 3.45 | TI RHB0032E: 5x5, 0.5 pitch, EP 3.45; all 32 pins as TI's table; EP to GND, 4 vias | OK |
| U4 USB2514B-AEZC | QFN-36 6x6, 0.5, EP 3.7 | Microchip fig. 9-2 (36-QFN legacy): EP 3.70; pins 1-37 as table 3-2 | OK (EP vias fixed) |
| U7-U11 USBLC6-2SC6 | SOT-23-6 | ST: 1, 6 I/O1; 3, 4 I/O2; 2 GND; 5 VBUS; each port's pair through its own | OK |
| U2 AP7361C-33Y5 | SOT-89-5 | Diodes DS37274: 1 EN, 2 GND (the tab), 3 NC, 4 IN, 5 OUT; the board's pads follow it | OK |
| U13 AP2112K | SOT-23-5 | Diodes: 1 VIN, 2 GND, 3 EN, 4 NC, 5 VOUT | OK |
| F2 0466004.NRHF | 1206 | Littelfuse: 3.2 x 1.6 | OK |
| D3 SMF5.0A | SOD-123F | pin 1 the cathode (VBUS), 2 the anode (GND) | OK |
| Q2 AO4485 (alt. FDS6679AZ) | KiCad's SOIC-8_3.9x4.9mm_P1.27mm | AOS and onsemi: S 1-3, G 4, D 5-8 (both the same); the symbol is KiCad's FDS9435A (the same pins) | OK |
| U14 ATL431LIBQDBZR | KiCad's SOT-23 | TI SLVSD20, DBZ: 1 cathode, 2 REF, 3 anode (KiCad's TL431DBZ symbol, the same); not the ATL432's order | OK |
| Q3 MMBT3906LT1G | KiCad's SOT-23 | onsemi: 1 B, 2 E, 3 C | OK |
| D4 MM3Z12VT1G | KiCad's D_SOD-323 | onsemi: the cathode band at pin 1 (VBUS_F) | OK |
| U14 AW32901FCR (the former switch, 2026-12-26) | rinc's own, FCQFN-12 1.3x1.8 (kept in rinc.pretty) | Awinic datasheet V1.0: lands 0.23 round (A1 a 0.23 square, chamfered toward the centre) on a 0.4 grid, 4 x 3, mask 0.33 (non-solder-mask-defined); top view A1 EN, B1 ACOK, C1 OVLO, C2 C3 B3 IN, A2 A3 B2 OUT, column 4 GND | not used |
| U5, U6 TPS2069C | SOT-23-5 (DBV) | TI table 5-2: 1 OUT, 2 GND, 3 FLT, 4 EN (high on), 5 IN | OK |
| D1 BAT54C | SOT-23 | 1, 2 anodes, 3 common cathode (Diodes' drawing; Nexperia the same) | OK |
| Q1 2N7002 | SOT-23 | 1 G, 2 S, 3 D | OK |
| J1 USB4105-GF-A | KiCad's GCT USB4105 | GCT's recommended layout: pegs 0.65 at 5.78, pads 0.60 x 1.15 at 6.40 / 3.68; edge line at the board edge | OK |
| J3 HDMI 10029449-111RLF | KiCad's -x01xLF | Amphenol 10029449 rev Y sheet 4: pads the same (pin 1 right, seen from above, mouth down); rear legs 4.95 not 4.90 | Issue (minor) |
| J5, J6, J9, J10 UE27AC54100 | rinc's own | Amphenol P-UE27-ACX4-X0X rev H: pins 2.5/2.0/2.5, 0.92 holes, 2.71 behind the 2.30 shell holes at 13.14; pin 1 (VBUS) on the right seen from above, mouth up: right | OK |
| J8 SJ-3523-SMT | KiCad's CUI | Same Sky 04/2025: sleeve, ring, tip pads and the 1.7 pegs 7 mm apart match with the mouth at the back edge | OK |
| J7 DM3AT-SF-PEJM5 | KiCad's Hirose | pins 1-8 as the SD standard (DAT2, CD/DAT3, CMD, VDD, CLK, VSS, DAT0, DAT1); pads, pitch, pin 1 and keep-outs match Hirose's CL0609-0031-0-00 | OK |
| J4 SM03B-SRSS-TB | Raspberry Pi's | the reference: 1 SWCLK, 2 GND, 3 SWDIO | OK |
| J2 1x10 header (DNP) | KiCad's | 3V3, GPIO 0, 3, 23, 25, 28, 29, RUN, VBUS, GND | OK (note: a test header, not the keyboard's) |
| SW1, SW2 EVQ-P7A01P | KiCad's EVQP7A (SW1 renumbered 1-4) | Panasonic: 1 and 1' joined (one row), 2 and 2' the other; land 5.0 x 2.5, gaps 2.2 / 0.4; plate on the 2 side | OK |
| X1 ABM8-272-T3 | the reference's | Raspberry Pi's own choice | OK |
| Y2 ABM8-24.000MHZ-B2-T | KiCad's 3225 4-pin | pads 1, 3 crystal, 2, 4 GND (Abracon) | OK |
| RN1, RN2, RN3 YC124 | KiCad's 4x0402 convex | resistor i joins pins i and 9-i; HDMI order as the chip's pins | OK |
| L1, C, R (reference) | the reference's | Raspberry Pi's | OK |
| F1 0603L010YR | 0603 | | OK |
| D2 LED 0603 | KiCad's | pad 1 cathode to GND | OK (MPN to choose) |
| MH1-6 | NPTH 2.75 | M2.5, not grounded | OK |

## 3. The schematic, as an engineer would check it

### Power

| Item | Status | Finding |
|---|---|---|
| Tree | OK | USB-C VBUS: U2 (3.3 V, EN = latch), U5/U6 (ports), F1 (HDMI 5 V). 3.3 V: RP2354A, its core regulator (1.1 V), hub, DAC, U13 (1.8 V), SD |
| 3.3 V budget | Issue | hub 60-85 mA (full speed, datasheet table 6-5), RP2354A 30-60, SD up to 100, DAC 10-40, LED 1: 0.2-0.3 A, peaks 0.35 |
| U2 thermal | Fixed | see Risky 2 |
| Sequencing | OK | DAC: all 3.3 V rails together, DVDD after (U13 from 3.3 V), RESET held low by R31: TI says this is tolerated ("extremely tolerant") and RESET low while DVDD rises |
| Power latch | Fixed | see Risky 3; the rest checked: EN up to 4.7 V (AP7361C VIH 1.0 V, up to 6.5 V), GPIO 10 sees 3.0 V (RP2350: 3.3 V failsafe unpowered), JP1 for always on |
| Port power | OK | TPS2069C: 1.55 A (1.2-1.9) per two ports, EN high, faults to the hub's OCS inputs (pulled up), off while the chip starts (R26) |
| USB-C current | Issue (minor) | Rd only: 500 mA from a computer; ports can ask 3 A. Documented in pcb.md |
| 5 V traces | Fixed | see Risky 1 |

### USB

| Item | Status | Finding |
|---|---|---|
| USB-C CC | OK | 5.1k each to GND: a sink |
| USB-C data | OK | both rows joined, 27 ohm (R7, R8) to the RP2354A, USBLC6 |
| Hub straps | OK | CFG_SEL 00 (default: self-powered, ports switched and sensed one by one), NON_REM 00 (100k), VBUS_DET to 3.3 V (permanently attached host, as table 3-2 says), PRTPWR left open (internal pull-downs: no battery charging) |
| Hub parts | OK | RBIAS 12k 1%, CRFILT and PLLFILT 100 nF (0.1 uF max), RESET RC 10k/1 uF (1 us min; 1 uF since 2026-12-27, see Pre-order checks), TEST to GND |
| Hub crystal | Fixed | 27 pF caps for the 18 pF crystal |
| PIO-USB pins | OK | D+ GPIO 1, D- GPIO 2 (D- = D+ + 1, as PIO-USB needs) |
| Port ESD | OK | a USBLC6 at each port, VBUS pin to the port's switched 5 V |

### HDMI, sound, SD, the chip

| Item | Status | Finding |
|---|---|---|
| HSTX | OK | GPIO 12-19 (the only HSTX pins), 220 ohm each, pairs P/N together |
| HDMI 5 V | OK | through F1 (100 mA hold; 55 mA needed) |
| HDMI DDC, HPD, CEC | OK | unused (no EDID read); pin 17 to GND |
| DAC I2C | OK | address 0x18 (fixed), GPIO 20/21 (I2C0), 4.7k pull-ups |
| DAC clock | OK | MCLK to GND, the PLL from BCLK (BCLK 1.5 MHz is inside the PLL's input range) |
| DAC supplies | OK | SPKVDD = AVDD (TI: not below AVDD), speaker outputs open, decoupling at each pin |
| Headphones | OK / minor | 100 uF caps: 100 Hz corner at 16 ohm, 50 Hz at 32; no bleed resistors |
| I2S pins | OK | BCLK 26, WS 27 consecutive (PIO side-set), DIN 24 |
| SD | OK | SPI0 on GPIO 4-7 as the SPI0 pins; pull-ups on CS, DAT0-2; card detect to GPIO 8 |
| RP2354A flash | OK | internal; QSPI SD0-3 and SCLK open; QSPI_IOVDD 3.3 V (required); QSPI_SS to BOOT through R6 1k (the design guide: keep the button) |
| RUN | OK | internal pull-up; on J2 only. BOOTSEL: hold BOOT and power on (or picotool) |
| Debug | OK | SWD on J4 (Raspberry Pi's 3-pin JST) |
| Crystal X1 | OK | the reference's (ABM8-272-T3, 15 pF) |
| Test points | Issue (minor) | none but J2 (DNP); 1.1 V and 1.8 V only at caps |

## 4. Licence

| Item | Status | Finding |
|---|---|---|
| Raspberry Pi's block | OK | MIT; LICENSE-raspberrypi.txt in hardware/board; credited in the schematic's title block and now the board's |
| THIRD_PARTY.md | Fixed | a Hardware section: Raspberry Pi's RP2350A Minimal design (MIT) and the button's footprint (CC BY-SA 4.0) |
| Fruit Jam files | OK | Adafruit's Fruit Jam PCB files are CC BY-SA 3.0 (github.com/adafruit/Adafruit-Fruit-Jam-PCB, README and license.txt). Nothing here is copied from them: the schematic is written by board.py from its netlists on KiCad's and Raspberry Pi's symbols; no footprint, symbol, drawing or layout of theirs. eaglenets.py only reads an EAGLE file's nets |
| Choices that follow the Fruit Jam | OK | the same parts (TLV320DAC3100, USBLC6), the same GPIO for firmware compatibility, common values (220 ohm on HSTX): functional choices, not their drawings |
| Wording | Fixed | board.py now says "the Fruit Jam's GPIO 12-19, so the firmware runs on both", "the same DAC and pins as the Fruit Jam, so its driver works as it is" and, for the 220 ohm pack, "a common value; the Fruit Jam uses it too" |
| KiCad libraries | OK | CC BY-SA 4.0 with an exception: designs made with them may be under any licence. Shipping the board and its embedded footprints is fine |
| rinc.pretty/SW_SPST_EVQP7A_4pad | Fixed (noted) | its licence is noted in THIRD_PARTY.md (CC BY-SA 4.0 with KiCad's exception). Not redrawn: the datasheet's text gives the land sizes without their labels, and a guessed redraw is riskier than the note |
| rinc.pretty/USB_A_Amphenol_UE27AC54100 | OK | drawn here from Amphenol's drawing |

## 5. Still to do before ordering

| Item | Status | What to do |
|---|---|---|
| VBUS reroute to U6 | Fixed | Risky 1 |
| U2 choice | Fixed | Risky 2 |
| Power-off cap | Fixed | Risky 3 |
| microSD footprint | OK | matches Hirose's DM3AT-SF-PEJM5 drawing (CL0609-0031-0-00); 0.12 mm stencil to note in the fab order |
| Silkscreen | Done (2026-12-27) | (the over-voltage corner's references re-placed the same way by tmp/ovp3/silk3.py after its change, 2026-12-27: U14 C1 C49 C51-C53 R32-R38 C20 hidden for want of room) DRC's silk warnings 252 to 2 (J8's stock lines past the edge). References placed by script (tmp silk.py) clear of pads (0.15 mm), the edge (0.4), other silk and other parts' bodies, upright (0 or 90 degrees), 1.0 mm for the main parts, 0.8 for passives; the connectors' and switches' under their own bodies; 15 small passives hidden for want of room (C3 C4 C6 C7 C20 C21 C23 C25 C26 R2 R11 R13 R19 R32 R33). SW1's nine part-data fields (Raspberry Pi's library), printing on the silk over the corner, hidden. The USB-A footprint's side lines no longer cross its shell legs' pads (rinc.pretty and the board alike). Pin-1 marks: the libraries' for U1, U2, U4, U5-U14, D1, Q1, the LED's cathode bar and D3's; dots added by pin 1 of RN1-3. Labels (1 mm, 0.15 lines) beside each connector at the edge: 5V, 1-4 (each port's left), audio, BOOT; HDMI behind its connector, SD above the slot, POWER on the back behind SW2 (no room on top). On the back: "Rinc^TM board rev A  2026-12" and "CC0. RP2350 block MIT (Raspberry Pi)" (the stroke font has no trademark sign: a superscript TM). Check the render once more before ordering |
| Fab DFM | To do | fab.py's Gerbers re-read clean (gerbonara: outline, 4 copper layers, drills; Pre-order checks); still upload them to the fab's checker. Rules used: 0.15 track/clearance, 0.25 drill, 0.5 via, 0.25 hole clearance: within JLCPCB's 4-layer standard. Vias in pads (2026-12-30): all 118 fixed, viacheck.py passes (no via in or touching a small pad; only U1's, U4's and U12's centre pads hold vias): 112 moved out as dog-bones (some 0.6 vias made 0.5/0.25), one redundant removed (R27), J4.4's locked reference-block GND via and its 0.03 mm stub unlocked and removed (intended locked-items change 204 -> 202, hash 3357a07bcb70002c; the free GND via at 139.7, 117.05 ties the tab); by hand: U4.35 HUB_RBIAS via moved to the gap inside the pin (P2_D- corner lowered 0.22 mm, +0.07 mm), C14.1 via beside the pad on its locked +3V3 track (I2S_DIN re-routed; nothing unlocked), R18.1 via left of the pad (/SWD re-routed round it), U12.2 via moved and C40's GND via nudged. Neighbour tracks re-routed: DAC_RST, HUB_PLLFILT, P2_D+, I2S_DIN, /SWD. DRC 0/0/parity 0, ERC 0, HDMI copper unchanged. viacheck.py also keeps every via ring 0.05 mm or more from a pad's solder-mask opening (5 were nearer: C43, C44 and two by U1 nudged 0.01-0.05 mm; U4.35's via, 0.02 mm from its pin and boxed by the centre pad, keeps its place with that pin's mask opening shrunk 0.035 mm a side, a pad-local margin, for a 0.055 mm web). Order with plain via covering (tented, the default); no filling |
| Stackup | Checked (2026-12-27) | HDMI 0.20/0.25-0.30 is 108-112 ohm on JLC04161H-7628 (+8-12 %), 115-119 on OSH Park's; USB is full speed only (impedance not critical). See Pre-order checks |
| BOM | Done (2026-12-27) | parts.csv: all 62 lines with MPN, maker and LCSC number; fab.py writes JLC's BOM and CPL and a BOM with Digi-Key links (rinc-bom-us.csv) |
| JLC placement | Checked (2026-12-30) | jlccheck.py lays each LCSC part's EasyEDA footprint (what JLC places) on the CPL: the old CPL had 16 parts wrong: 14 turns (the four USB-A 180, the jack 270, the six SOT-23 and SOT-23-5 parts whose EasyEDA footprints are -BR 180, U4's and U12's pin 1, RN3) and the centres of J1 and J7 (and the USB-A and jack: 0.15-0.42 mm); fab.py's JLC_FIX (by LCSC number) fixes them: 0 wrong. Check the switches' plunger side and diode bands by eye (their pads fit two turns) |
| Stock | Partly | LCSC: all in stock for 5 (JLC's API, 2026-12-27); other distributors: 39 of 62 seen at Mouser/Newark/Arrow/TME, R33 (RT0402BRD0727KL) at none of them; parts-links.md: check Digi-Key by hand; USB2514B-AEZC is Microchip's legacy QFN (the SQFN /M2 is "preferred for new designs": same pinout, check its pad) |
| Assembly side | OK | all parts on the top. Through-hole: four USB-A, HDMI's and USB-C's shell legs (hand or selective soldering at the fab; JLC charges for THT) |
| Fiducials | To do | none on the board; the fab adds them on the panel rails (check) |
| 3D and case | To do | STEP export with the case: connector mouths flush with the back edge (J1, J3, J5-J10, J8 checked from the footprints' edge marks), microSD 0.5 mm in from the right edge with the card standing out, both button plates 0.3 mm in (plungers) |
| Thermal | To do | measure U2, U5, U6 and the hub on the first boards (all ports loaded) |
| ESD | To do | decide on the jack and SD (minor 5); HDMI relies on 220 ohm |
| Sourcing beyond LCSC | Done (2026-12-27) | the AW32901FCR (LCSC only) replaced by the discrete switch (Risky 5): every part of it at Digi-Key and LCSC (tmp/ovp3/review.md section 5; the ATL431LIBQDBZR is ATL431LIBQDBZRQ1 at Digi-Key, the same die). TI's TPD1S514 was rejected (a fixed 5.90-5.99 V trip, a 0.4 mm WCSP). parts.csv pins LCSC numbers (a new lcsc column): SMF5.0A C151296, USBLC6-2SC6 C7519, 0603L010YR C207010, TPS2069CDBVR C181752, AP2112K-1.8TRG1 C176944; BAT54C and 2N7002 are onsemi's BAT54CLT1G (C14308) and 2N7002LT1G (C16338), Nexperia the alternate (an alt column) |

## 6. First boards: bring-up

Five boards, one at a time; stop at the first fault.

1. **Look**: QFN joints (U1, U4, U12) under a microscope; no bridges on the USB-C pins.
2. **Unpowered**: VBUS, 3.3 V, 1.8 V and 1.1 V to GND are not shorts.
3. **First power**: 5 V at 200 mA limit into J2 pin 9 (fit J2 on one board) or a USB-C meter. Off,
   the board draws microamps. Press SW2: 3.3 V, then 1.8 V and 1.1 V come up; about 30-60 mA.
4. **USB**: to a computer, a blank RP2354A shows the RP2350 boot drive. Copy the firmware's UF2.
   SWD (J4, a Debug Probe) is the way in if USB fails.
5. **Power latch**: off by a long press, 50 times; it must stay off. Scope EN, 3.3 V and PWR_OFF (C48 must hold Q1 on while the 3.3 V falls). Then JP1.
6. **HDMI**: a picture on a monitor and a TV; 5 V on HDMI pin 18.
7. **Ports**: GPIO 11 high: 5 V on each pair. A keyboard on each port in turn; the hub enumerates on
   PIO-USB. A 3.3 ohm load on one port: its FLT goes low, the other pair keeps working.
8. **Sound**: the DAC acks at 0x18; a tone left then right (tip = left); listen for pops at power on and off.
9. **microSD**: card detect, then read and write a file.
10. **Load and heat**: 500 mA on each port, SD and sound busy, 15 minutes: U2, U5, U6 temperatures;
    5 V at each port at least 4.75 V.

## Sources

- TI TLV320DAC3100: https://www.ti.com/lit/ds/symlink/tlv320dac3100.pdf (SLAS671C)
- TI TPS2069C: https://www.ti.com/lit/ds/symlink/tps2069c.pdf (SLVSAU6I)
- Microchip USB2514B: https://ww1.microchip.com/downloads/en/DeviceDoc/00001692C.pdf
- ST USBLC6-2: https://www.st.com/resource/en/datasheet/usblc6-2.pdf
- Diodes AP2112: https://www.diodes.com/assets/Datasheets/AP2112.pdf
- Diodes AP7361C: https://www.diodes.com/assets/Datasheets/AP7361C.pdf (DS37274)
- Littelfuse 0466 series fuse (0466004.NRHF) and SMF5.0A TVS: the makers' datasheets
- Awinic AW32901 (AW329xx family, V1.0 Apr. 2018): LCSC's copy for C407920 (the former switch)
- TI ATL431LI (SLVSD20): https://www.ti.com/lit/ds/symlink/atl431li.pdf
- AOS AO4485: https://www.aosmd.com/res/datasheets/AO4485.pdf; onsemi FDS6679AZ: https://www.onsemi.com/pdf/datasheet/fds6679az-d.pdf
- onsemi MMBT3906LT1G, MM3Z12VT1G, BAT54CLT1G, 2N7002LT1G: the makers' datasheets (onsemi.com)
- Diodes BAT54 series: https://www.diodes.com/assets/Datasheets/ds11005.pdf
- Diodes 2N7002: https://www.diodes.com/assets/Datasheets/ds11303.pdf
- GCT USB4105: https://gct.co/files/drawings/usb4105.pdf
- Amphenol 10029449 (HDMI): https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10029449.pdf
- Amphenol UE27 (USB-A): drawing P-UE27-ACX4-X0X rev H (Amphenol's product page)
- Same Sky SJ-352X-SMT: https://www.sameskydevices.com/product/resource/sj-352x-smt.pdf
- Panasonic EVQP7: https://www.farnell.com/datasheets/1520562.pdf
- Abracon ABM8: https://abracon.com/Resonators/abm8.pdf
- Raspberry Pi RP2350 datasheet: https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf
- Hardware design with RP2350: https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf
- Adafruit Fruit Jam PCB (licence): https://github.com/adafruit/Adafruit-Fruit-Jam-PCB
