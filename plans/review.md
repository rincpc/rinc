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

### Issues, by severity

**Would not work**: none found. Every footprint checked matches its datasheet, and the pinouts match.

**Risky**

1. **VBUS to U6 (ports 3, 4) still runs 40 mm at 0.15 mm, and 5 mm to U5** (B.Cu, between the hub's
   lines: no room to widen in place). At 1.5 A that is about 0.2 V lost and the track hot. Fix: reroute
   the 5 V trunk at 0.5 mm or more (or a 5 V pour on B.Cu along the back edge).
2. **The 3.3 V LDO (U2, AP2112K, SOT-23-5) runs hot.** 5 V to 3.3 V at 0.25 to 0.35 A is 0.4 to 0.6 W;
   at 184 C/W that is 75 to 110 C above the air (shutdown at 160 C). Fix: a 1 A LDO in SOT-89 or SOT-223
   with an EN pin (AP7361C class), or a small buck. At least measure it on the first boards, all ports loaded.
3. **The power-off can fail to stay off.** The hold path (3.3 V, 10k, the BAT54C) keeps EN above 1.5 V
   while the 3.3 V is above about 1.9 V; Q1's gate is the falling 3.3 V itself (GPIO 9), and a 2N7002's
   threshold is up to 2.5 V. If Q1 lets go first, the LDO turns on again and the board restarts. The
   AP2112's 60 ohm discharge helps. Fix (cheap): 1 to 4.7 uF from PWR_OFF to GND, so Q1 stays on for tens of
   ms after GPIO 9 lets go. At least test 50 or more power-offs on the first boards.
4. **The ports' bulk caps (C35, C36: 100 uF 1206) are likely 6.3 V parts on 5 V**, where a ceramic keeps
   only 20-30% of its value. USB asks 120 uF a port. Plugging a device in may dip the other ports. Fix:
   100 uF 10 V in 1210, or a 150 uF polymer cap.
5. **The USB-C input has no protection** past the ESD array: no fuse, no TVS. A faulty supply over 6 V
   kills U2 (6.5 V max) and the switches (6 V). Fix: a 5 V TVS (SMF5.0A class) on VBUS, if room.
6. **The microSD footprint (J7, KiCad's) is not checked** against Hirose's drawing (it couldn't be
   downloaded). To do before ordering.

**Minor or cosmetic**

1. **HDMI J3 is 10029449-111RLF; KiCad's footprint is for -x01xLF.** Amphenol's drawing: the same pads,
   the rear legs 4.95 mm behind the front ones instead of 4.90 (1.30 mm holes: fits). Order -101RLF (or
   -001RLF), which match the footprint exactly, or keep -111RLF.
2. **Both side buttons' plates sit 0.3 mm inside the board edge** (SW1 at the back edge, SW2 at the
   right end). A finger can't press them through a case wall: the case needs plungers.
3. **USB-C VBUS has 12 uF** (C1 10 uF, C33, C34): USB allows 10 uF at attach. Harmless in practice.
4. **HDMI's +5 V has no backdrive diode.** A TV could feed 5 V back through F1 while the board is unplugged.
5. **No ESD at the jack or the microSD.** The DAC's outputs are behind the 100 uF caps; its pins are 2 kV HBM.
6. **The headphone caps have no bleed resistors** (10k to 47k from the jack side to GND): a click on plugging in.
7. **The board can't tell what the USB-C source offers** (Rd only). CC1 and CC2 could go to GPIO 28 and 29
   (free, ADC) to read it.
8. **Silkscreen**: 143 silk-over-copper, 92 overlaps, 9 near the edge (DRC warnings); no board name,
   revision or licence text on the silk.
9. **re-runs**: route.py's unhang() skips locked items, so stubs cut off from the locked block stay;
   route.py now adds vias to the chips' exposed pads before routing (pad_vias).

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
| DRC's remaining warnings | To do | silk only (see Silkscreen); 33 lib_footprint_issues (footprints differ from the libraries: expected) |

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
| U2, U13 AP2112K | SOT-23-5 | Diodes: 1 VIN, 2 GND, 3 EN, 4 NC, 5 VOUT | OK |
| U5, U6 TPS2069C | SOT-23-5 (DBV) | TI table 5-2: 1 OUT, 2 GND, 3 FLT, 4 EN (high on), 5 IN | OK |
| D1 BAT54C | SOT-23 | 1, 2 anodes, 3 common cathode (Diodes' drawing; Nexperia the same) | OK |
| Q1 2N7002 | SOT-23 | 1 G, 2 S, 3 D | OK |
| J1 USB4105-GF-A | KiCad's GCT USB4105 | GCT's recommended layout: pegs 0.65 at 5.78, pads 0.60 x 1.15 at 6.40 / 3.68; edge line at the board edge | OK |
| J3 HDMI 10029449-111RLF | KiCad's -x01xLF | Amphenol 10029449 rev Y sheet 4: pads the same (pin 1 right, seen from above, mouth down); rear legs 4.95 not 4.90 | Issue (minor) |
| J5, J6, J9, J10 UE27AC54100 | rinc's own | Amphenol P-UE27-ACX4-X0X rev H: pins 2.5/2.0/2.5, 0.92 holes, 2.71 behind the 2.30 shell holes at 13.14; pin 1 (VBUS) on the right seen from above, mouth up: right | OK |
| J8 SJ-3523-SMT | KiCad's CUI | Same Sky 04/2025: sleeve, ring, tip pads and the 1.7 pegs 7 mm apart match with the mouth at the back edge | OK |
| J7 DM3AT-SF-PEJM5 | KiCad's Hirose | pins 1-8 as the SD standard (DAT2, CD/DAT3, CMD, VDD, CLK, VSS, DAT0, DAT1); drawing not fetched | To do |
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
| U2 thermal | Issue | see Risky 2 |
| Sequencing | OK | DAC: all 3.3 V rails together, DVDD after (U13 from 3.3 V), RESET held low by R31: TI says this is tolerated ("extremely tolerant") and RESET low while DVDD rises |
| Power latch | Issue | see Risky 3; the rest checked: EN up to 4.7 V (AP2112 VIH 1.5-6 V), GPIO 10 sees 3.0 V (RP2350: 3.3 V failsafe unpowered), JP1 for always on |
| Port power | OK | TPS2069C: 1.55 A (1.2-1.9) per two ports, EN high, faults to the hub's OCS inputs (pulled up), off while the chip starts (R26) |
| USB-C current | Issue (minor) | Rd only: 500 mA from a computer; ports can ask 3 A. Documented in pcb.md |
| 5 V traces | Issue | see Fixed and Risky 1 |

### USB

| Item | Status | Finding |
|---|---|---|
| USB-C CC | OK | 5.1k each to GND: a sink |
| USB-C data | OK | both rows joined, 27 ohm (R7, R8) to the RP2354A, USBLC6 |
| Hub straps | OK | CFG_SEL 00 (default: self-powered, ports switched and sensed one by one), NON_REM 00 (100k), VBUS_DET to 3.3 V (permanently attached host, as table 3-2 says), PRTPWR left open (internal pull-downs: no battery charging) |
| Hub parts | OK | RBIAS 12k 1%, CRFILT and PLLFILT 100 nF (0.1 uF max), RESET RC 10k/100 nF (1 us min), TEST to GND |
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
| THIRD_PARTY.md | Issue (minor) | lists firmware only: add a row for Raspberry Pi's RP2350A Minimal design (MIT, hardware/board) |
| Fruit Jam files | OK | Adafruit's Fruit Jam PCB files are CC BY-SA 3.0 (github.com/adafruit/Adafruit-Fruit-Jam-PCB, README and license.txt). Nothing here is copied from them: the schematic is written by board.py from its netlists on KiCad's and Raspberry Pi's symbols; no footprint, symbol, drawing or layout of theirs. eaglenets.py only reads an EAGLE file's nets |
| Choices that follow the Fruit Jam | OK | the same parts (TLV320DAC3100, USBLC6), the same GPIO for firmware compatibility, common values (220 ohm on HSTX): functional choices, not their drawings |
| Wording | Recommended | in board.py's sheet titles and notes, say what is meant: "the Fruit Jam's GPIO, so the firmware runs on both", "the same DAC as the Fruit Jam (its driver works as it is)"; avoid "as the Fruit Jam" for values |
| KiCad libraries | OK | CC BY-SA 4.0 with an exception: designs made with them may be under any licence. Shipping the board and its embedded footprints is fine |
| rinc.pretty/SW_SPST_EVQP7A_4pad | Issue (minor) | a modified KiCad library footprint, shipped as a library file: strictly that file is CC BY-SA 4.0. Redraw it from Panasonic's land pattern (four pads; a script, CC0) or note its licence |
| rinc.pretty/USB_A_Amphenol_UE27AC54100 | OK | drawn here from Amphenol's drawing |

## 5. Still to do before ordering

| Item | Status | What to do |
|---|---|---|
| VBUS reroute to U6 | Issue | Risky 1 |
| U2 choice | Issue | Risky 2 |
| Power-off cap | Issue | Risky 3 |
| microSD footprint | To do | compare J7 with Hirose's DM3AT-SF-PEJM5 drawing (CL0609-0031-0-00) |
| Silkscreen | To do | clear the silk off pads (the fab clips it, but reference text may vanish); pin-1 marks visible for U1, U4, U12, RN1-3, D1, Q1, U2, U5-U13, the LED's polarity; a board name, rev A, date, "CC0, RP2350 block MIT (Raspberry Pi)" |
| Fab DFM | To do | upload Gerbers to the fab's checker. Rules used: 0.15 track/clearance, 0.25 drill, 0.5 via, 0.25 hole clearance: within JLCPCB's 4-layer standard. Vias in the exposed pads (U1, U4, U12): ask for tented or filled vias, or accept some wicking at 0.25-0.3 mm drills |
| Stackup | To do | HDMI pairs at 100 ohm need the fab's stackup (JLC04161H-7628 or similar): check the pair width and gap against its calculator |
| BOM | To do | MPNs for every passive and the LED; 10 V parts on 5 V (C1, C33-C36); the 100 uF headphone caps 6.3 V X5R 1206 (fine at 3.3 V) |
| Stock | To do | parts-links.md: check Digi-Key, Mouser, LCSC by hand; USB2514B-AEZC is Microchip's legacy QFN (the SQFN /M2 is "preferred for new designs": same pinout, check its pad) |
| Assembly side | OK | all parts on the top. Through-hole: four USB-A, HDMI's and USB-C's shell legs (hand or selective soldering at the fab; JLC charges for THT) |
| Fiducials | To do | none on the board; the fab adds them on the panel rails (check) |
| 3D and case | To do | STEP export with the case: connector mouths flush with the back edge (J1, J3, J5-J10, J8 checked from the footprints' edge marks), microSD 0.5 mm in from the right edge with the card standing out, both button plates 0.3 mm in (plungers) |
| Thermal | To do | measure U2, U5, U6 and the hub on the first boards (all ports loaded) |
| ESD | To do | decide on the jack and SD (minor 5); HDMI relies on 220 ohm |

## 6. First boards: bring-up

Five boards, one at a time; stop at the first fault.

1. **Look**: QFN joints (U1, U4, U12) under a microscope; no bridges on the USB-C pins.
2. **Unpowered**: VBUS, 3.3 V, 1.8 V and 1.1 V to GND are not shorts.
3. **First power**: 5 V at 200 mA limit into J2 pin 9 (fit J2 on one board) or a USB-C meter. Off,
   the board draws microamps. Press SW2: 3.3 V, then 1.8 V and 1.1 V come up; about 30-60 mA.
4. **USB**: to a computer, a blank RP2354A shows the RP2350 boot drive. Copy the firmware's UF2.
   SWD (J4, a Debug Probe) is the way in if USB fails.
5. **Power latch**: off by a long press, 50 times; it must stay off. Scope EN and 3.3 V. Then JP1.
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
