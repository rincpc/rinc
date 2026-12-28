# A Rinc keyboard computer

A 65% mechanical keyboard with the Rinc board inside, as the Raspberry Pi 400 is a Pi in a keyboard.
Research and planning only (2026-12-27): no board, schematic or script changed yet. Rinc, Rinc PC and
Rinc Studio are trademarks of Context Free LLC; this plan, like the rest of Rinc, is CC0.

Prices below come from distributors' pages and search snapshots read on 2026-12-27 (cited at the end), or
are marked **est.** (estimates, to check by quote). One correction to the brief: Raspberry Pi lists the
Pi 400 at **$60**, not $80 (its 2026-02-02 price post: "remains our lowest-cost all-in-one PC at $60").
Kits and street prices run higher. So "below $80" means "near the Pi 400's price with a better keyboard",
not "below it".

## Decided (the user, 2026-12-27)

- **Product**: a 65% keyboard with the Rinc inside. The main tier is finished, assembled, and sold below
  $80. A cheaper tier, ideally below $50 (e.g. the Rinc board in a small box, used with any USB keyboard).
  A premium keyboard tier. Against the Pi 400: mechanical keys, instant on, simple and open.
- **Two boards**: the 4-layer Rinc board, and a separate 2-layer key board, joined by a short cable
  (M1: a 10-way 150 mm female-female jumper from the Rinc board's J2, a right-angle header on its
  underside, to a right-angle header under the space bar; a direct board-to-board joint was rejected:
  the key board is tilted 5 degrees and 6-12 mm above the Rinc board). Parts stocked at both
  Digi-Key/Mouser and LCSC where possible, Western makers preferred.
- **The Rinc board partly under the back rows** (2026-12-27, replacing "under the top rows"): its tall
  ports (USB-A, HDMI, jack) in a strip behind the keys' first row, the low part of the board under the
  back rows; the smallest depth with a low front and at most 5 degrees. As built (hardware/keyboard,
  printed walls 2.5 / moulded 2.0): outside 321 x 113.9 / 320 x 112.9 mm, front edge 15.7 / 15.3 mm,
  back 25.7 / 25.2 mm, 5.0 degrees, the home row's key tops ~33.2 mm (OEM R3 caps, est.; no feet).
  Why: MX switches stand ~11 mm taller than Choc v2, so a board fully under the keys made the front too
  tall; fully behind the keys made it ~5 mm deeper.
- **Heat**: at least 2 mm of air over the 3.3 V regulator (U2), hub (U4), port switches (U5, U6) and the
  over-voltage FET (Q2), no foam on them (all five sit under the key board, 4.2-5.4 mm of air; no foam
  pockets under the Rinc board).
- **Switches: MX-style, not low profile** (2026-12-27, replacing Choc v2: its hot-swap socket was out
  of stock at LCSC/JLC and not at Digi-Key, and no 6.25u Choc stabilizer was found). Hot-swap sockets
  in the Kailh footprint (HanElectricity CPG151101S11-16, LCSC C41430893; Kailh CPG151101S11 as
  Adafruit 4958 at Digi-Key/Mouser); the footprint also takes a soldered 5-pin switch. Plate-mount
  clip-in stabilizers (2u, 2.25u, 6.25u); an FR4 plate 1.5 mm (JLC offers 1.2/1.6); the switches' LED
  window lit by a reverse-mount LTW-C230DS; shine-through MX caps. A generic JLC switch on the cheaper
  tier, a named one (e.g. Gateron G Pro) on premium, on the same board. Everything switch-specific stays
  in one module (switch.py).
- **Stabilizers** on space, shifts, enter and backspace. Plate mounted to the top case with foam on the
  main tier (an FR4 plate); gasket mount optional on premium. Sound and feel matter: foam layers, a stiff case
  with ribs, factory-lubed stabilizers, the keycaps' material (PBT or ABS).
- **LEDs**: power and Caps Lock at least; perhaps microSD activity; no Num Lock on a 65%. An Fn layer for
  mute and volume up/down (no knob), with an on-screen level from the Rinc firmware.
- **Backlighting, for dark rooms: white per-key, on every keyboard tier** (the lowest-cost keyboard
  included), dimmable by PWM. No RGB on any tier. The Rinc board side is planned for a later revision
  (section 1, "Planned Rinc board changes"), not done now.
- **Easy to take apart**: 6-8 screws of one size from underneath, alignment pegs, no glue, no fragile
  clips; the Rinc board on 2-3 screws with one cable; keycaps pull off.
- **Spill-resistant, not waterproof**: the slope runs liquid forward, away from the Rinc board; drain
  holes under the key area; the plate as a shield; a silicone sheet on premium; no vents over the
  electronics. Heat: ~1.5 W needs no vents; no foam pressed onto the 3.3 V regulator or the hub.
- **Case**: one design source for 3D printing (small runs, premium, dev kits) and injection moulding
  later. Code-CAD (build123d, Apache-2.0; our output CC0). Uniform 2-2.5 mm walls, 1-2 degree draft,
  ribs not thick sections, no undercuts: the shells split at the ports' height, so every port hole is two
  notches (no side actions). Bosses for thread-forming screws when moulded, brass heat-set inserts when
  printed, at the same positions. +-0.2 mm at the port holes; plungers through the case for POWER and
  BOOT; a reachable microSD slot; a light path for the LEDs. microSD (2026-12-27): a fingertip or nail
  pushes the card to latch and release through a slot with a flared mouth, and the released card stands
  out to be grabbed (checked against Hirose's travel by check.py); the back wall closes up to the board
  under the port panel (only the plugs' openings); BOOT a paper-clip hole, POWER a plunger.
- **Licensing** at least as liberal as MIT; nothing copied from CC BY-SA sources. Parts stocked at
  distributors in several regions (Digi-Key, Mouser as well as LCSC) where practical; LCSC-only parts noted.
- **No soldering for anyone assembling it** (the user, or a buyer of any tier). Every board is ordered
  fully assembled (JLC PCBA, through-hole parts included: the Rinc's USB-A, HDMI and USB-C legs, which JLC
  solders for a fee). Switches are either factory-soldered or (preferred, if the cost fits under $80)
  pushed into hot-swap sockets that JLC mounts. Cables plug in.

## 1. How the keys reach the Rinc

### Free GPIO

From board.py (ROOT_LABELS) and place.py, the RP2354A's 30 GPIO:

| GPIO | Use |
|---|---|
| 1, 2 | PIO-USB to the hub (pio0 and pio1) |
| 4-8 | microSD (SPI0, card detect) |
| 9, 10 | power off, power button |
| 11 | USB ports' power |
| 12-19 | HDMI (HSTX) |
| 20, 21, 22 | the DAC's I2C0 (SDA, SCL; 4.7k pull-ups) and reset |
| 24, 26, 27 | I2S (pio2) |
| **0, 3, 23, 25, 28, 29** | **free: six**, all on J2 |

J2 (TEST, 1x10 2.54 mm, not fitted, at board x 62, y 37: near the front edge) carries 1 +3V3, 2 GPIO0,
3 GPIO3, 4 GPIO23, 5 GPIO25, 6 GPIO28, 7 GPIO29, 8 RUN, 9 VBUS, 10 GND. J4 (x 42, y 36.5) is SWD only
(SWCLK, GND, SWDIO). The DAC's I2C bus has only the DAC on it (address 0x18). GPIO 28 and 29 have the
ADC; review.md (minor 7) suggests them for reading the USB-C's CC lines.

Use: **GPIO 0, 3, 23, 25 for the matrix, GPIO 28 for the backlight's PWM** (PWM slice 6, channel A), and
GPIO 29 left for sensing the USB-C source (it matters more now: below).

GPIO 0 and 3 are SPI0 pins, but SPI0 is the microSD's, so the scan runs on PIO. pio2 holds only the I2S
program (7 of 32 instructions): a scan program fits beside it. Each PIO pin group has its own base, so
four non-adjacent pins work (side-set CLK on 0, set LATCH on 3, out on 23, in on 25).

### Three ways compared

| | Shift registers (1x 74HC595 + 2x 74HC165) | Two TCA9555 on the DAC's I2C | A keyboard MCU |
|---|---|---|---|
| Rinc pins | 4 (CLK, LATCH/LOAD, DATA OUT, DATA IN) | 0 (1 more for an interrupt) | 2 (UART), or a hub port (USB) |
| Lines | 8 outputs, 16 inputs | 32 | all its pins |
| Scan time (5 rows) | ~0.1 ms at 2 MHz shift clock | ~0.5-1 ms at 400 kHz | its own |
| Rinc CPU | none (PIO + DMA write the matrix to RAM) | an I2C driver, polling or IRQ | a UART or HID driver |
| Parts cost | ~$0.30 (LCSC: '595 $0.06-0.10, '165 $0.08-0.14) | ~$0.55-1.30 (LCSC $0.27-0.65 each; Mouser $1.71) | RP2040 + flash + crystal ~$1.50; CH32V003 $0.10 but LCSC-only and too few pins (18 for 20 lines) |
| Stocked | everywhere (Nexperia, TI) | everywhere (TI) | RP2040 everywhere; WCH parts LCSC-mainly |
| Catches | a PIO program to write | shares a bus with the DAC, over a cable; slower | a second firmware to build, flash and keep in step; USB would cost one of the four ports |

**Recommended: shift registers.** Cheapest, fastest, no shared bus, no second firmware, parts stocked
everywhere, and spare outputs for the indicator LEDs. The '595 drives the 5 rows plus 3 indicators. The
two '165s read 15 columns plus one spare. The '595's RCLK and the '165s' SH/LD share one line: a low pulse
loads the columns, and its rising edge latches the next row. So each read is the row latched one pulse
before (pipelined); the row has the whole 16-bit shift (~8 us) to settle. (The backlight's PWM can't come
from the '595: at the 1 kHz scan rate it would flicker and whine. Hence GPIO 28.)

### Matrix

- **5 rows x 15 columns** (75 places, 68 keys used; the layout's rows map straight onto it).
- **One diode a key** (1N4148W, SOD-123, a JLC basic part; ~68 x $0.003): no ghosting, full n-key rollover.
- Rows driven high one at a time; columns pulled down by 10k (two 8-resistor arrays, or 16 0402s).
- **Scan**: 1 kHz full matrix, PIO + DMA into a 10-byte buffer, per-key debounce (5 ms, eager press) in
  the firmware. Latency ~1-6 ms, like a good USB keyboard.
- **ESD**: the key board is inside a plastic case behind keycaps. 100 ohm in series on the signal lines
  at the key board's connector, 74HC inputs (2 kV HBM). Check at the pre-compliance ESD test (M3).
- **Power key**: outside the matrix (pcb.md: the matrix is unpowered while off). See the connector.

### Backlight: white, per key

- **68 white LEDs, reverse-mount**, one under each switch's LED window, soldered on the key board's
  bottom and shining up through a hole in the board (so every part stays on one side). Kailh sells Choc v2
  as "RGB/SMD" (the Alibaba listing's title), so it has the window; **its position (north, toward the
  back, as on Choc v1) to confirm on the M0 samples.** Generic reverse-mount white LEDs (1204/3528 class)
  are ~$0.01-0.03 at LCSC (est.; **LCSC-only**); branded ones at Digi-Key and Mouser are ~$0.10-0.20
  (est.), $7-14 a keyboard. So a build sourced from Digi-Key or Mouser is the exception here: generic LEDs, or a dearer BOM.
- **From 5 V, each LED with its own resistor** (~470 ohm for ~4 mA at full; equal brightness without
  matching), all switched low-side by **one N-MOSFET** (SOT-23, 2-3 A class, logic-level: e.g. Diodes
  DMG3414U or DMN2041L at Digi-Key/Mouser; AO3400A at LCSC), gate from GPIO 28 through 100 ohm, a 100k
  pull-down so it stays dark when the Rinc is off (VBUS is still there then).
- **PWM at ~25 kHz** (above hearing; no ceramic-cap whine), gamma-corrected, 8 steps.
- **Current**: ~4 mA x 68 = **~0.27 A (1.35 W) at full**; ~0.08 A at the default 30%. The firmware caps
  full at ~0.3 A whatever the setting.
- **The 5 V budget** (USB-C 5 V at 3 A from a charger, 15 W): the Rinc ~0.4 A from 5 V (its 3.3 V LDO
  passes its current through), the backlight ~0.3 A, leaving ~2.3 A for the ports (each pair limited to
  1.5 A by its TPS2069C). A mouse, two pads and a thumb drive take ~0.5 A. A computer's port (0.5-0.9 A) is
  another matter: there the backlight should stay low. With CC sense on GPIO 29 (a planned Rinc change),
  the firmware reads the source (default, 1.5 A or 3 A) and caps the backlight to suit.
- **Heat**: +1.35 W at full, spread across the key board; ~3 W in all. No vents still expected; measure
  at M2.
- **Firmware**: Fn+PgUp / Fn+PgDn brighter and dimmer, Fn+Right on/off, an on-screen level like the
  volume's; off after 2 minutes without a key (any key relights it) and with the screen's blanking; the
  level saved with the other settings.
- **Keycaps**: shine-through legends needed. ABS doubleshot shine-through is the common, cheap kind for
  low-profile MX-stem caps (Keychron's backlit low-profile boards ship them); PBT shine-through is rarer
  and dearer. Est. +$1-2 a set for ABS shine-through over plain; legends placed north, over the LED.
- **Rejected: per-key RGB** (SK6812-MINI-E class): cost (~$0.05-0.10 an LED, a data line, more
  firmware) and up to ~60 mA an LED at full white, **~4 A for 68**, more than the USB-C's 3 A.

### The cable and connector

What the key board draws: the three logic chips a few uA; the pull-downs 0.33 mA for each pressed key
(~3 mA with ten held); three indicator LEDs at ~2 mA each from the '595 through 1k: **under 15 mA on
+3V3**. Then the backlight: **up to ~0.3 A on 5 V**. And a power key, a few mA while pressed.

**J2 as it is** carries all the signals, but its VBUS (pin 9) is fed by 0.15-0.3 mm copper (~0.2 ohm),
with one GND pin for the return. At 0.3 A that is ~60 mV and some warmth in the thin copper: good enough
for M1 with the backlight capped at about half (0.15 A), not for the product.

- **M1 (no Rinc board change)**: J2 fitted with a right-angle 1x10 2.54 mm header (a straight header and a
  Dupont plug, ~11 mm, would not fit under the key board: section 3), and an adapter cable to the key
  board's connector. RUN left unconnected; power only by the side plunger (SW2); backlight capped at 50%.
- **Production**: a 12-pin connector in J2's place (planned Rinc change, below).

### Planned Rinc board changes (a later revision, not now)

1. **J2 replaced by a 12-pin keyed connector**: a 1.0 mm FFC with ZIF latch (e.g. Molex 52271 series,
   bottom contact, Digi-Key: the 10-pin 52271-1079 is $0.53 at 1,000, the 12-pin about the same, est.;
   generic 1.0 mm FFC sockets at LCSC ~$0.05-0.10, est.). Two contacts each for VBUS and its return, so
   ~0.15 A a contact. 1.0 mm rather than 0.5: easier for hands, sturdier. Fallback: JST SH 12-pin
   (SM12B-SRSS-TB, ~2.9 mm tall, 1 A a contact) with a crimped cable (~$0.50-1.00, est.).
2. **A 5 V feed of 0.5 mm or more** to it, from VBUS after U14 (the 1.0 mm trunk runs along the back edge;
   a branch from U2's corner is shortest), through a small polyfuse (0.5 A hold, as F1 does for HDMI) so a
   shorted key board can't pull the board's 5 V down.
3. **GPIO 28 for the backlight PWM**, through 100 ohm at the Rinc end; **GPIO 29 for CC sense** (CC1 and
   CC2 into one ADC through a BAT54C diode-OR and a pull-down; to work out, the thresholds shift by the
   diode's drop), so the firmware can cap the backlight on a weak source.
4. **PWR_KEY and VBUS on the connector**, for a power key on the key board.
5. 100 ohm in series on CLK, LATCH and row data at the Rinc end.

| Pin | Rinc (later revision) | Key board |
|---|---|---|
| 1 | VBUS | backlight, power key |
| 2 | VBUS | backlight |
| 3 | GND | backlight return |
| 4 | GND | backlight return |
| 5 | +3V3 | logic, indicators |
| 6 | GPIO0 | CLK |
| 7 | GND | a ground between the clocks |
| 8 | GPIO3 | LATCH/LOAD |
| 9 | GPIO23 | row data out (to the '595) |
| 10 | GPIO25 | column data in (from the '165s) |
| 11 | GPIO28 | backlight PWM |
| 12 | PWR_KEY | the power key (to VBUS, pin 1) |

60-80 mm of 1.0 mm FFC (~$0.10-0.20, est.) folds in an S under the key board; its width keys it. Its
contact sides (type A or B) to settle on the M1 mock-up.

## 2. Layout

### A standard 65% (68 keys, 16 x 5 units)

| Row | Keys (width in units) | Keys | Width |
|---|---|---|---|
| 0 | Esc, 1-0, -, = (1 each), Backspace (2), Del (1) | 15 | 16 |
| 1 | Tab (1.5), Q-P, [, ] (1), \ (1.5), PgUp (1) | 15 | 16 |
| 2 | Caps (1.75), A-L, ;, ' (1), Enter (2.25), PgDn (1) | 14 | 16 |
| 3 | Shift (2.25), Z-/ (1), Shift (1.75), Up, End (1) | 14 | 16 |
| 4 | Ctrl, Meta, Alt (1.25), Space (6.25), Alt, Fn, Ctrl (1), Left, Down, Right (1) | 10 | 16 |

At 19.05 mm: 304.8 x 95.25 mm of keys. Meta is the Rinc key (the firmware decides its use). The firmware
already handles F1-F12, Home, End and Delete (src/rp2350/keyboard.c).

**Stabilizers**: Backspace (2u), Enter (2.25u), left Shift (2.25u), Space (6.25u): four. The right Shift
is 1.75u and needs none (as on most 65% boards), so "both shifts" is one stabilizer, not two.

**The Fn layer** (legends on the keys' front faces):

| Fn + | Gives |
|---|---|
| 1 ... = | F1 ... F12 |
| Esc | ` and ~ (no key of their own on a 65%; Rio's library uses no backticks) |
| Backspace | Insert |
| Del | Home |
| Up / Down | volume up / down (thumb on Fn, a finger on the arrows: one hand) |
| Left | mute |
| Right | backlight on / off |
| PgUp / PgDn | backlight brighter / dimmer |

The firmware shows the volume and backlight levels on screen, mixes the built-in keys into the same path
as a USB keyboard's, and drives Caps Lock's LED from its own state (and the SD LED on card access).

**A design rule for the firmware's keys**: the modifiers (Shift, Ctrl, Alt, Meta) are physical keys, read
from the matrix as they are: an Fn layer changes only what the non-modifier keys mean, and never changes
a modifier's state; and no key's release ever reports another key's release. (A 65% USB keyboard on the
Fruit Jam, 2026-12-28, reported Shift let go 33 ms after Fn was, while Shift was still held, so
Shift+Fn+' (End), Fn let go, then Left lost its Shift, on the PC too.)

### Key spacing: 19.05 mm

Choc v2 has an MX-style stem (Deskthority), so it takes low-profile MX-stem caps (Keychron's LSA and
others, Tai-Hao THT, LPF Shine), which are made for the 19.05 mm grid and its standard modifier widths. The
18 x 17 mm "Choc spacing" belongs to Choc v1 caps (MBK and the like), which don't fit a v2 stem. 19.05
also suits the Gateron KS-33 (19 x 19), so a switch swap doesn't move a key, and it types like any
standard keyboard. **So 19.05 mm.** Keep the layout to one that stock low-profile shine-through 65% cap
sets cover (1.75u right Shift, 1.25u bottom-row modifiers, 6.25u space: check two sets at M0).

### The switch in one place

One Python module (`hardware/keyboard/switch.py`, to come) holds, per switch: the footprint (pins, centre
post, socket, LED window and its hole), the plate cut-out (Choc 13.8 x 13.8 mm; KS-33 to measure), the
plate thickness (1.2 mm for Choc), the heights (section 3) and the stabilizer type. The KLE file, the key
board, the plate and the case all read it. A KS-33 swap is still a new key board (other pins, its own
sockets), but no layout or case redesign beyond those numbers.

## 3. Stack-up and heights

Heights in mm above the desk (z), at the tightest place: where the Rinc board's USB-A ports end, 13.85 mm
in from the back edge. Switch figures are from datasheet summaries and reviews, **to measure on the M0
samples** before anything is fixed.

| Layer | Thickness | z top |
|---|---|---|
| Bottom shell floor | 2.0 | 2.0 |
| Rinc board standoffs (clear its through-hole tails, ~1.5) | 3.0 | 5.0 |
| Rinc board | 1.6 | 6.6 |
| Its tallest part: USB-A (6.9; HDMI ~6, the jack 5) | 6.9 | 13.5 |
| Clearance, with a 0.1 mm PET insulating sheet under the key board | 0.9 | 14.4 |
| Hot-swap sockets under the key board (Kailh CPG135001S30, ~1.8; diodes 1.1, SOIC 1.75, LEDs less) | 1.8 | 16.2 |
| Key board (2-layer FR4) | 1.6 | 17.8 |
| PCB top to plate top (Choc: ~2.2, the 1.2 mm plate on top) | 2.2 | 20.0 |
| Top shell rim above the plate | ~1.5 | ~21.5 |
| Switch and low-profile cap above the plate (12.1 from PCB top, botmonster) | ~9.9 | ~29.9 |

- **The slope**: the key board and plate tilt at 4 degrees; the Rinc board lies flat on the floor's
  bosses. At the back wall the key board is ~1 mm higher than at the binding point; at the front row it is
  ~6.4 mm lower (91 mm x tan 4). So the key board's underside is ~9.8 at the front and the case's top rim
  ~15 mm. **Back ~23 mm, front ~15 mm, 4 degrees**: within the user's targets (the Pi 400 is about
  286 x 122 x 23 mm). The home row's keycaps sit ~27 mm up (plus 1.5 mm rubber feet).
- **Everything else on the Rinc board is low**: chips and passives under 1.5 mm, the 100 uF caps 2.5,
  microSD ~1.9, USB-C ~3.3. Toward its front edge the key board is 3 mm lower again, still clear.
- **Below the front rows** there is ~7.8 mm of air: room for case foam (section 4).
- **The key board's top side** has only the switches: the gap under a Choc plate is ~1 mm. All its parts
  (diodes, sockets, LEDs, logic, connector) go on the bottom, so JLC assembles one side.
- **Soldered switches** put pins ~1.4 mm below the key board: less than the sockets, so one case fits both.
- **The cable**: J2 is at Rinc x 62, y 37: under the key board's row 1. The key board's connector sits
  just above it (offset a few mm), so 60-80 mm of FFC loops between them with room to open the case.

An option for the user: **the ports behind the keys instead of under them.** If the key board's back edge
starts 14-15 mm in from the back wall, the USB-A and HDMI bodies sit in the back border, and the tallest
part under the key board is a 2.5 mm cap. The key board then drops ~4.5 mm: back ~19 mm instead of ~23,
for a case ~5 mm deeper (~120 mm). Not recommended for M1 (the decided footprint), but worth a look on the
printed prototype.

## 4. Case

### Where things go (case coordinates: x from the inside of the left wall, y from the inside of the back)

- Keys: x 5-310, y ~9.5-105. Inner case ~315 x ~110; walls 2-2.5 mm; outer ~320 x 115.
- **The Rinc board in the back right corner** (pcb.md: one edge for cables, one end for hands), its right
  end against the right wall: board x 0 at case x 177.5. Ports through the back wall; POWER (SW2) and the
  microSD through the right wall, reached without lifting the keyboard; BOOT (SW1) through the back wall at
  the board's left end, in a fingertip slot. The jack's nose reaches the back wall's outside, as planned.
- The U2 regulator (case ~189, 20) and the hub U4 (case ~241, 27): no foam and nothing pressed on them.

### Shells and split

- **Two shells**: a top shell (the frame round the keys and the back border) and a bottom shell (a tray
  with the floor, the Rinc board's bosses and the ribs). The plate and key board hang between them.
- **The split is a horizontal plane at z ~10**, through the ports' middles (USB-A 6.6-13.5, HDMI ~6.6-12.5,
  the jack ~6.6-11.6). Each port hole is a notch down from the top shell plus a notch up from the bottom
  shell. USB-C (6.6-9.8), BOOT, POWER and the microSD sit wholly below the split: one notch each in the
  bottom shell, closed above by the top shell's edge. So every opening is open in the pull direction: no
  side actions.
- A tongue-and-groove lip (1 mm) along the split keeps the shells aligned and hides the seam.
- **Walls** 2.0 mm moulded (2.5 printed), draft 1.5 degrees outside, 1 degree inside, ribs 60-70% of the
  wall (1.2-1.5 mm), no section over 3 mm. Floor ribs in a 40 mm grid, 4-6 mm tall, tapering; a stiff
  spine of ribs along the back (the ports take the most pushing). Wide flat areas get ribs, not
  thickness: a 320 mm plastic span flexes, and flex sounds hollow.
- Port notches: +0.3 mm clearance a side for the ±0.2 mm tolerance; their positions come from place.py's
  numbers (SW1 3.1, J1 11.5, J3 29.5, J5/J6/J9/J10 50.5/70.5/90.5/114.5, J8 132, SW2 at the end, J7 y 30.2).

### Screws, bosses, pegs

- **8 screws, M2.5 x 8, all the same**, from underneath: through the bottom shell's bosses, the plate's
  tabs (with foam washers above and below), into the top shell's bosses. One set of screws holds the whole
  sandwich. Positions: the left corners, two along the front, two along the back left of the Rinc board,
  the front right corner, and one in the right side in front of the Rinc board (the back right corner is
  the Rinc board's; the lip and the Rinc's own screws hold that corner).
- **The Rinc board: 3 screws of the same size** into bottom-shell bosses (MH6 by the ports, MH5 by the
  jack, MH1 at the left end), and 2.5 mm pegs through MH2, MH3 and MH4.
- **Bosses**: 6.0 mm outside, the same positions for both builds. Moulded: a 2.0-2.1 mm hole for
  thread-forming screws (PT/Delta PT class, for ABS). Printed: a hole for M2.5 brass heat-set inserts
  (~3.5 mm, per the insert's maker) and plain M2.5 x 8 machine screws. A parameter in the CAD, nothing else.
- **Alignment pegs** on the top shell into holes in the bottom shell and through the plate (two each),
  so the parts go together only one way.

### Plungers and light paths

- **POWER and BOOT**: a small T-shaped plunger each (moulded or printed), its flange inside the wall,
  held in a notch between the shells; 0.3 mm short of the switch (the switch plates sit 0.3 mm inside the
  board edge: review.md minor 2). BOOT's head flush in its slot, so a plug can't press it.
- **microSD**: a notch in the right wall; the card stands out ~1 mm as planned (pcb.md).
- **Indicator LEDs on the key board**, not the Rinc board (its D2 is hidden under the keys): power (from
  +3V3: lit when on), Caps Lock and microSD activity (from the '595). Three 0603s on the key board's top
  side, behind the plate's back edge above the Del column, under three 2 mm holes in the top shell's back
  border. A clear light pipe in each (off the shelf, ~3 mm, press fit, est. $0.05-0.20) or a printed clear
  insert; a light-coloured printed case can use a 0.6 mm window instead.
- **The backlight** needs no case features: it shines through the switches into the caps. The plate's
  cut-outs and the plate foam must leave each switch's LED window clear (in the switch module).

### Foam and sound

| Layer | Where | Main tier | Premium |
|---|---|---|---|
| Plate foam | between plate and key board (~1 mm gap) | 0.8-1 mm PORON or PE, cut for switches and LED windows | the same |
| Switch pads | under the sockets | none | IXPE sheet |
| Case foam | the floor in front of the dam (front ~70 mm) | 5-6 mm closed-cell PE or EVA, drain channels cut | the same, denser |
| Tab washers | above and below the plate's tabs | PORON | gasket strips round the plate edge |
| Spill sheet | under the key board, over the Rinc zone | 0.1 mm PET (also insulates) | 0.3-0.5 mm silicone sheet, overhanging the dam |

Closed-cell foam only, so spilled liquid doesn't soak in. The ribs and the case foam do most of the work
on hollowness; lubed stabilizers and the cap material on rattle and pitch. Tune at M2.

### Spills and heat

- The plate and key board slope 4 degrees forward. Liquid through the caps runs down the plate and the key
  board to their front edges and drips into the front zone.
- **A dam**: a 4-5 mm rib across the floor at y ~48, just in front of the Rinc board, so liquid on the
  floor stays in front. Behind it, nothing opens to the outside but the ports.
- **Drain holes**: 8-10 holes of 3 mm in the floor in front of the dam, under the space bar and the front
  rows, each under a cut channel in the case foam. No vents over the electronics.
- The key board can take a conformal coat on its bottom side later if spill tests say so (M2). The LED
  holes in the key board are a path for liquid onto its bottom: another reason for the coat, to judge.
- **Heat**: ~1.5 W from the Rinc and up to ~1.35 W of backlight in a sealed plastic box. Measure U2, U4
  and the air inside at M1-M2, 30 minutes busy, all ports loaded, backlight full.

### Feet

Four 1.5 mm silicone pads on every tier (the screws stay visible, for repair). Premium: two fold-out feet
at the back, each a separate part on a pin in an open pocket in the floor (no undercut), adding ~4 degrees.

### Taking it apart (and back)

1. Unplug the cables. Lay the keyboard keys down on a cloth.
2. Take out the 8 screws.
3. Lift the bottom shell, hinged along the back like a book (the Rinc board rides in it).
4. Open the FFC's latch; take the cable out. The two halves are free.
5. The Rinc board: 3 screws, then lift it off its pegs.
6. The plate and key board lift out of the top shell. Keycaps pull off; on hot-swap, switches pull out.

Back together: the plate and key board onto the top shell's pegs (keys down), the cable into the key
board, the bottom shell beside it, the cable into the Rinc board, fold closed, 8 screws. One screwdriver.

### Printed and moulded, one source

| | Printed (M1, dev kits, premium early) | Moulded (main tier, later premium) |
|---|---|---|
| Walls | 2.5 mm | 2.0 mm |
| Draft | kept (harmless) | 1-1.5 degrees |
| Screw holes | M2.5 brass heat-set inserts, machine screws | thread-forming screws into plain holes |
| Port clearance | 0.3 mm a side; check the process (SLA ~±0.2, MJF ~±0.3) | 0.2-0.3 mm, set by the toolmaker's DFM |
| Size | 320 mm needs a 350 mm bed (or a service such as JLC3DP: check its size limit) | one cavity a shell |
| Finish | sanded and painted, or MJF dyed | a moulded texture (hides sink and scratches) |
| Material | SLA resin, MJF PA12, or PETG/ASA | ABS or PC/ABS |

The build123d script writes STEP and STL for both, from parameters (walls, holes, clearances) and the
layout and Rinc board positions (read from place.py's numbers).

## 5. Costs

### Prices found (2026-12-27)

| Part | Price | Source |
|---|---|---|
| Kailh Choc v2 switch | $0.32-0.34 bulk (4,000 MOQ); retail packs $1.00-1.25 a switch | Alibaba listing; Newegg packs |
| Kailh CPG135001S30 hot-swap socket | $0.13 at 5, $0.07 at 2,500 (LCSC C5333465; a JLC extended part) | LCSC; Adafruit $2.00-2.50 per 10 |
| Choc v2 stabilizer | $1.99 each, $8.99 for 5 (retail) | Keebio |
| LP MX-stem keycap set (PBT, full) | $34.99 retail | Keychron |
| 74HC595D / 74HC165D (Nexperia) | $0.06-0.10 / $0.08-0.14 | LCSC |
| TCA9555PWR | $0.27-0.65 (LCSC); $1.71 (Mouser) | LCSC, Flux |
| 1.0 mm 10-pin FFC connector (Molex 52271-1079) | $0.53 at 1,000 | Digi-Key |
| JLC assembly | SMT $0.0016 a joint; through-hole $0.0164 a joint and $3.58 an order | JLCPCB help, 2026-10-22 |
| Keyboard PCB, 5 pcs, TKL size | ~$28 plus ~$12 shipping (a user's report, undated) | Deskthority |
| Injection mould, small/medium, one cavity, P20 | $1,800-5,500 (a toolmaker's own range); $10,000-100,000 (another's) | Zetar Mold, RapidDirect |

JLC's PCB, PCBA and 3D-print calculators need Gerbers or a model uploaded (and an account to save a
quote), so no exact quote yet: an M1 task.

### Hot-swap or soldered (no soldering for the assembler either way)

| | Soldered by JLC | Hot-swap (JLC mounts sockets) |
|---|---|---|
| Extra parts | none | 68 sockets x $0.07 = $4.76 |
| JLC's work | switches sent to JLC (consigned) and hand-soldered: 136 joints x $0.0164 = $2.23 | 136 SMT pads x $0.0016 = $0.22 |
| Final assembly | switches already in | 68 switches pressed in (~1-2 min, ~$0.30-0.50, est.) |
| Per unit | **~$2.25** | **~$5.30** (+$3.05) |
| Other | switches must travel to JLC and through its line; a bad switch is a desoldering job | JLC never handles switches; a bad switch is pulled; the buyer can change switches; one key board for all tiers |

**Recommended: hot-swap on every tier**, if the main tier's margin holds (it costs ~$3 more). The soldered
version stays the fallback if the M3 quotes are short; the footprint can carry both (socket pads and the
switch's holes), so the choice is made at the order, not in the layout.

### The backlight's cost

68 reverse-mount white LEDs (LCSC generic, est. $0.01-0.03), 68 resistors, a MOSFET, ~140 more SMT pads:
**~$1.00-2.50 a keyboard** (est.), and shine-through caps **+$1-2**. So ~$2-4.50 in all; ~$9-16 with
branded LEDs from Digi-Key or Mouser.

### The main tier, per unit (hot-swap, white backlight, moulded case)

| Item | At 1,000 | At 5,000 | Basis |
|---|---|---|---|
| Rinc board, assembled (THT legs by JLC) | 11.00 | 9.50 | pcb.md (~$10-11 at 1,000+) |
| Key board PCB, 2-layer, ~310 x 100 | 2.50 | 1.80 | est. |
| FR4 plate, 1.2 mm | 2.50 | 1.80 | est. (a PCB without copper) |
| Key board parts (68 diodes, 3 logic chips, resistors, indicators, connector) | 0.80 | 0.60 | LCSC |
| Backlight (68 LEDs, resistors, MOSFET) | 1.50 | 1.00 | est. |
| 68 hot-swap sockets | 4.76 | 4.50 | LCSC |
| Key board SMT assembly (with fees) | 1.20 | 0.75 | JLC rates, est. |
| 68 Choc v2 switches | 23.10 | 17.00 | $0.34 (Alibaba); $0.25 at 5,000 est. |
| Low-profile MX-stem shine-through caps (ABS doubleshot) | 7.00 | 5.50 | est. (factory sets) |
| 4 stabilizers, lubed | 1.60 | 1.00 | est. |
| FFC cable | 0.20 | 0.15 | est. |
| Case, two moulded shells | 3.50 | 2.50 | est. (~150-200 g ABS) |
| Plungers, light pipes, screws, pads | 0.60 | 0.45 | est. |
| Foam and PET sheet | 1.00 | 0.70 | est. |
| Final assembly and test (switches in, caps on, screws, flash, key and LED test) | 3.50 | 2.50 | est. |
| USB-C cable, 1 m | 0.80 | 0.60 | est. |
| Box, insert, card | 1.50 | 1.00 | est. |
| **Factory cost** | **~67** | **~51** | |
| Freight, duty and tariffs (est. for the US; other markets differ) | 4-12 | 3-10 | est.: the largest unknown |
| Mould ($25,000, below) | 25.00 | 5.00 | |
| FCC and CE testing ($5,000-15,000, pcb.md) | 10.00 | 2.00 | |
| **Landed, all in** | **~106-114** | **~61-68** | |

No power supply in the box (the Pi 400 unit has none either): most homes have a USB-C charger, and a
bundled one needs a plug per region and its own approvals. Offer a kit with one (a 5 V 3 A charger,
~$3-5 bulk, est.): with the backlight, a 3 A charger matters more.

### Does below $80 work?

- **Selling direct at $79**, at 5,000: ~$61-68 landed, ~$7 of fees, warranty and returns: **$4-11 left
  (5-14%)**. Barely, and only at volume, with the mould and testing paid off over 5,000.
- **Through distributors and shops** (they keep 35-45% of the retail price): $79 returns ~$45 to us, under
  the landed cost. That channel needs **~$119-129**.
- **At 1,000**, $79 loses money. Sell the first runs at a launch price, or as a dev kit with a printed case.
- **The levers**, largest first: the switches (~$17-23: $0.18 each saves ~$5 at 5,000; ask Kailh directly
  at 10,000+, and price the KS-33 and other low-profile makers at M0); tariffs (assembly outside China);
  the Rinc board (the CH334F hub saves ~$1.20, LCSC-only, pcb.md); soldered switches (-$3). With switches
  at $0.18, $79 direct leaves **~$9-16 (11-20%)**.
- So: **<$80 with hot-swap and backlight is reachable direct at 5,000+ with a better switch price, not
  before, and not through shops.** Soldered switches give ~$3 more room; the backlight costs ~$2-4.50
  and stays (decided). A safer plan is $89 direct, or $79 as a launch price for a pre-order large enough
  to pay for the mould.

### The cheaper tier (<$50): the Rinc box

The Rinc board in its small case (pcb.md: ~141 x 44 x 16 mm, a tray and a lid), a USB-C cable, a box.
Factory ~$13-15 at 1,000 (board $11, moulded case $1-1.50 from a ~$5,000-8,000 mould, cable, box,
assembly $0.50); landed ~$17-20. **$39 direct or $49 in shops works**, at 2.5-3 times cost, as pcb.md
reckoned. Sold for use with any USB keyboard (no backlight: no keys); the same Rinc board as the
keyboard's.

### The premium tier

The main tier's key board (hot-swap, white backlight), plus: PBT shine-through caps (+$3-5, est.), gasket
strips (+$1), the silicone sheet (+$0.50-1), IXPE pads (+$0.50), fold-out feet (+$0.50), a choice of
switches, perhaps a printed (MJF, dyed) case in small runs. Factory ~$73-80 moulded at 1,000; **$129-149
direct**. A printed case (two shells, ~200 cm3: est. $25-45 in resin, $50-80 in MJF; to quote on JLC3DP
with the M1 model) suits small premium runs before the mould.

### The mould and break-even

Two shells, ~320 x 115 mm, one cavity each, P20 or 718H steel, no side actions, textured; plus a small
family mould for the plungers: **est. $15,000-35,000 in China** (2-3 times that in the US or Europe;
confirm with 2-3 toolmakers at M3). A printed case at ~$35-45 against a moulded one at ~$3.50 saves
~$32-42 a unit: **break-even at ~500-1,000 units**. But the <$80 price needs the mould anyway, so the
mould waits for orders of ~1,000+ (or a pre-order), and printed cases serve everything before it.

## 6. Tools and licences

| Tool | Use | Licence | Note |
|---|---|---|---|
| KLE (keyboard-layout-editor.com) JSON | the layout, the one source of key positions | MIT | written by our own script from the layout table, CC0 |
| kicad-kbplacer | places switches, diodes, LEDs, stabilizers from the KLE file in KiCad 10; routes rows and columns | GPL-3.0 | a tool only: its output (our board) is ours. Its footprints are not used |
| ergogen | alternative (better for ergo and column-staggered boards) | MIT | not needed for a standard 65% |
| Footprints | Choc v2 switch and socket, LED hole, stabilizer | KiCad's library (CC BY-SA 4.0 with the design exception) or drawn by us from Kailh's drawings | not from CC BY-SA keyboard repos without the exception |
| Trouting | routes the key board's rest (logic, connector, power) | MIT | as on the Rinc board; a 2-layer matrix is easy |
| build123d | the case and the plate (cut-outs from the same switch module) | Apache-2.0 | output CC0 |
| KiCad 10 | schematic, board, DRC, 3D export (STEP into build123d) | GPL (tool) | as now |

## 7. Risks and open questions

- **Switch cost**: the largest line. Bulk quotes are one listing; a Kailh direct quote is needed.
- **A 6.25u Choc v2 stabilizer**: Keebio sells Choc v2 stabilizers but its sizes weren't readable here.
  If no 6.25u exists, a split space bar (2.25 + 1.25 + 2.75, all stabilized at 2u-class) or a low-profile
  MX stabilizer that fits 1.2 mm FR4.
- **The heights**: Choc v2's PCB-to-plate distance, its height above the plate, the socket height and
  the HDMI connector's height are from summaries, not drawings. Measure at M0.
- **The LED window**: Choc v2's window position and the light reaching a north legend; even lighting.
- **Keycaps**: stock low-profile MX-stem shine-through sets must cover this 65%'s modifiers at 19.05 mm.
- **Backlight LEDs from Digi-Key or Mouser** cost ~5 times LCSC's generics.
- **A 320 mm plastic case**: flex, warp and sink; ribs and a textured finish; the toolmaker's DFM.
- **The FFC**: latches fail when forced; a JST SH cable is the fallback.
- **Tariffs and certification**: may move the landed cost by $5-10 a unit. FCC Part 15B and CE once.
- **The Pi 400 at $60**: our selling points (keys, backlight, instant on, openness) carry the difference.
- **Open**: the power key (side plunger only, or a key needing the Rinc revision); the ports under or
  behind the keys; ` and Del placement; hot-swap on the main tier; the PSU kit; CC sense by diode-OR.

## Milestones

- **M0, samples (January 2027)**: MX switches (the generic JLC switch and a Gateron G Pro), MX hot-swap
  sockets (Adafruit 4958 and LCSC C41430893), plate-mount stabilizers incl. a 6.25u in a 1.5 and a 1.6
  FR4 plate, OEM shine-through MX caps; reverse-mount white LEDs; FFC and JST SH parts. Measure the
  keycap height, the LED window's light and every Rinc part's real height (the boxes are KiCad models).
  (Choc v2 samples dropped 2026-12-27.)
- **M1, key board rev A and a printed case**: the layout script, KLE file, switch module; the key board
  in KiCad 10 (kbplacer, Trouting), 5 assembled at JLC with plates; a printed case from build123d; an
  adapter cable to a fitted J2 (no Rinc board change; backlight capped at 50%); firmware: the PIO scan,
  the Fn layer, indicators, the backlight PWM, the volume and backlight levels. JLC PCB, PCBA and 3D-print
  quotes from the real files. M1 design started: hardware/keyboard/ (2026-12-27); moved to MX and the
  partial tuck the same day (check-first.md lists what to check before ordering).
- **M2, sound, feel and light**: foam choices, ribs, stabilizer lube, caps; recordings side by side; the
  backlight's evenness in a dark room; a spill test (water on a unit with a dummy Rinc board); the heat
  test; the ports-behind-the-keys option if wanted.
- **M3, the Rinc board revision and moulding quotes**: the planned changes (section 1); DFM and quotes
  from 2-3 toolmakers; a pre-compliance scan (EMC, ESD); a full cost check against $79.
- **M4, pilot**: 50-100 units from the moulds' first shots; then production.

## Sources (read 2026-12-27)

- Raspberry Pi, "more memory driven price rises" (2026-02-02): https://www.raspberrypi.com/news/more-memory-driven-price-rises/
- Kailh Choc v2 (PG1353), travel and stem: https://deskthority.net/wiki/Kailh_PG1353_series
- Low-profile switches compared (heights, spacing, sockets): https://botmonster.com/hardware/low-profile-mechanical-switches-kailh-cherry-gateron/
- Low-profile keycaps, what fits what: https://blog.keeb.io/low-profile-keycap-options-what-works-with-what/
- Choc v2 bulk ("4Pin RGB/SMD/MX"): https://electronics.alibaba.com/product/kailh-choc ; packs: https://www.newegg.com/p/3C6-00BG-00668
- Choc socket: https://www.lcsc.com/product-image/C5333465.html ; https://www.adafruit.com/products/5118
- Choc v2 stabilizers: https://keeb.io/products/kailh-choc-v2-stabilizers (via search; the page refused fetching)
- Keychron LP PBT set: https://www.keychron.com/products/low-profile-dye-sub-pbt-lsa-full-set-keycap-set
- KS-33: https://www.keychron.com/products/low-profile-gateron-mechanical-switch-set
- TCA9555PWR: https://jlcpcb.com/partdetail/TCA9555PWR/C465732 ; https://www.flux.ai/lcsc/tca9555pwr~pu80.md
- 74HC595D: https://lcsc.com/datasheet/lcsc_datasheet_2407241044_Nexperia-74HC595D-118_C5947.pdf ; 74HC165D C546639
- Molex 52271-1079: https://www.digikey.com/en/products/detail/molex/0522711079/1960692
- JLC assembly prices: https://jlcpcb.com/help/article/pcb-assembly-price
- Moulds: https://zetarmold.com/?p=53782 ; https://www.rapiddirect.com/blog/injection-molding-costs/ ; https://www.protolabs.com/resources/design-tips/9-tips-to-reduce-injection-molding-costs/
- kicad-kbplacer: https://github.com/adamws/kicad-kbplacer ; ergogen: https://github.com/ergogen/ergogen

## Decisions for the user

1. **The key interface**: shift registers (1x '595 + 2x '165) on GPIO 0, 3, 23, 25, scanned by PIO
   (recommended), or TCA9555s, or a keyboard MCU.
2. **The Rinc revision's connector**: a 12-pin 1.0 mm FFC in J2's place (recommended), or JST SH 12-pin;
   the pin-out in section 1; the 5 V branch's fuse; GPIO 28 for PWM and GPIO 29 for CC sense.
3. **Hot-swap on the main tier** (recommended, +$3) or JLC-soldered switches.
4. **19.05 mm spacing** (recommended).
5. **The ports under the keys** (the decided footprint, back ~23 mm) or behind them (~19 mm, ~5 mm deeper).
6. **The power key**: SW2's side plunger only (recommended for M1), or a key on the key board (revision).
7. **The price**: $79 direct at 5,000+ with switch prices to confirm, or $89 direct; shops at $119-129.
8. **The Fn layer**: ` on Fn+Esc, Del on the top right, volume on Fn+arrows, backlight on Fn+PgUp/PgDn.
9. **Backlight LEDs**: LCSC generics in both builds (cheap), or branded ones for builds sourced from Digi-Key or Mouser (~$7-14 more).
10. **A power supply**: not in the box; a kit with a 3 A charger.

## Recommended priorities

1. **M0 samples and heights**: switches, shine-through caps, stabilizers (a 6.25u above all), sockets,
   LEDs; measure the stack and the LED window. Sections 3 and 4 hang on these numbers.
2. **A switch price from Kailh** (and one other maker) at 5,000-10,000: it decides whether $79 works.
3. **The layout script, switch module and KLE file**, then the key board in KiCad (kbplacer, Trouting)
   and 5 boards from JLC, with the adapter cable to a fitted J2.
4. **The firmware's matrix scan** on pio2, the Fn layer, the backlight PWM and the on-screen levels:
   testable on a Rinc board with the first key board.
5. **The printed case** in build123d, then M2's sound, light, spill and heat tests.
6. Later: the Rinc board revision (connector, 5 V feed, PWM and CC pins), moulding quotes, pre-compliance.
