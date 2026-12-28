# A Rinc board of our own

The user, 2026-12-23: a minimum PCB for Rinc. Its parts as good as the Fruit Jam's where Rinc uses them,
nothing Rinc doesn't need, good enough and as cheap as possible, and easy to make and order in the US,
Europe, China and elsewhere. Up to four USB-A ports considered.

Prices are rough, from memory of the usual distributors (not checked today), and only to compare choices.

## Decided (the user, 2026-12-23)

- **RP2354A**, its own 2 MB of flash (first chosen; then the RP2350A with a 16 MB W25Q128JV, on prices
  from memory; then the RP2354A again, 2026-12-24, on JLCPCB's: $1.19 against $1.16 + $1.44, so about
  $1.40 a board saved, and the flash chip, its parts and its QSPI traces gone. 2 MB holds the firmware,
  ~0.98 MB, and the CJK font, ~0.3 to 0.6 MB, with 0.4 to 0.7 MB to grow).
  An **RP2350B** version later (48 GPIO), for a keyboard computer driving its own key matrix, from
  Raspberry Pi's RP2350B reference design.
- **TLV320DAC3100** for sound, as the Fruit Jam (first PCM5102A, then changed: the PCM5102A is a line
  output, and headphones on it are quiet and distort). Its driver works as it is.
- **Started from Raspberry Pi's RP2350A Minimal design**, its MIT notice kept in hardware/.
- **A push on/off button** (the user asked; recommended circuit below), for this board and the keyboard's.
- **Goal**: a Rinc in a keyboard for under $10 over the keyboard's own cost.
- **Four USB-A ports** behind a 4-port hub. One port would save the hub, its crystal, about a dozen
  passives, three connectors, a power switch and some ESD (about 25 parts, $3 to $4): not much simpler.
- **Built in China, the US and elsewhere alike**: every part stocked at Digi-Key or Mouser and at LCSC.

Recommended from those (not yet settled): Microchip's **USB2514B** as the hub (the CH334 and FE1.1s are
LCSC's mainly), and two TI **TPS2069C** for the ports' power (1.5 A each, two ports each, their faults
to the hub's over-current inputs).

## Pins (RP2354A)

| GPIO | Use | As the Fruit Jam's firmware |
|---|---|---|
| 1, 2 | USB host D+, D- (PIO-USB, to the hub's upstream port) | the same |
| 4, 5, 6, 7 | microSD: SPI0 RX (MISO), CS, SCK, TX (MOSI) | moved (from 36, 39, 34, 35: the B's alone) |
| 8 | microSD card detect | moved (from 33) |
| 11 | USB ports' power on (both TPS2069C's enables) | the same |
| 12-19 | HDMI over HSTX: clock 12-13, lanes 14-19, pairs (-, +) | the same |
| 9 | power off (high turns the 3.3 V off) | new |
| 10 | power button, pressed (high) | new |
| 20, 21, 22 | TLV320DAC3100: I2C SDA, SCL, reset | the same |
| 24 | I2S data (DAC DIN) | the same |
| 26, 27 | I2S bit clock, word select | the same |
| 0, 3, 23, 25, 28, 29 | free (to a test header) | |

So the firmware's board header moves the microSD pins and adds the power pins; video, USB and sound
stay as they are.

## Power on and off

A latch on the 3.3 V regulator's enable, about $0.10 of common parts, in place of a RESET button (off
and on again resets as well; BOOT stays):

- **On**: the button joins 5 V to the LDO's EN (through 1k and one diode of a BAT54C, a dual Schottky,
  common cathode). The 3.3 V then holds EN on by itself (10k and the BAT54C's other diode): no firmware
  needed, so a reset, a reboot by picotool, BOOTSEL or a hang (the watchdog) all keep it on.
- **Off**: the firmware reads the button on GPIO 10 (5 V divided by 10k and 15k to 3 V); on a long
  press it saves what's open, waits for the button to be let go (else it would start again), and drives
  GPIO 9 high: a 2N7002 pulls EN low, the 3.3 V falls, and with it the hold. 100k keeps GPIO 9's
  transistor off through resets. Off, the board draws next to nothing (the LDO off; the 5 V only to the
  ports' switches, off).
- **Always on** (a solder jumper, open as made): 5 V straight to EN, for a board that should start when
  plugged in, as the Fruit Jam does.
- **On a keyboard**: the same circuit, the power key a dedicated switch outside the matrix (the matrix
  is unpowered while it's off).
- A first design held EN from a GPIO instead, so every reset (picotool's reboot, BOOTSEL) turned the
  board off: found while thinking through flashing, and changed before any layout.
- **Staying off** (after the review, 2026-12-26): C48, 4.7 uF on GPIO 9's line, keeps the 2N7002 on for
  26 ms or more after the chip stops driving it. The regulator's 100 ohm discharge takes the 3.3 V away in
  about 10 ms, so the hold lets go first and the board stays off.

The 5 V from the USB-C (2026-12-27): J1's VBUS goes through F2 (a 4 A fast fuse), then a discrete
over-voltage switch to VBUS. D3 (an SMF5.0A TVS) goes from VBUS to GND.
- **The switch.** Q2 is a P-FET in SO-8 (AOS AO4485, 40 V; alternate onsemi FDS6679AZ). Its sources are
  on VBUS_F and its drains on VBUS.
- **The trip.** U14, an ATL431LIBQ reference, with R32 and R33 (0.1 %), turns Q3 (a PNP) on above
  5.49-5.73 V (typical 5.60, guaranteed over temperature). Q3 ties Q2's gate to its source within
  microseconds.
- **Recovery.** It turns VBUS back on about 120 mV lower, after about 5 ms.
- **Plug-in.** R35 and C51 turn Q2 on about 10 ms after plug-in, ramping VBUS in about 2.5 ms.
- **Wrong supplies.** D4 (12 V) guards Q2's gate, and R38 with C53 damps the cable's ring at a hot plug.
  So a wrong supply up to 20 V (28 V surviving) is only cut off.
- **Backups.** D3 and F2 are the backup if Q2 fails shorted.
- **Caps.** C50 (100 nF 50 V) is on VBUS_F, and C1 is on VBUS.

tmp/ovp3/review.md has the worst case and the ngspice runs.

The former design (2026-12-26) used an Awinic AW32901FCR. It was sold only at LCSC, and its trip was
5.35-5.95 V. Its footprint is kept in rinc.pretty.
From VBUS, 0.6-1.0 mm copper feeds U2, U5 (ports 1, 2) and, by a 1.0 mm run along the back edge, U6
(ports 3, 4). Each switch has 100 uF 10 V (1210) beside it. From J1, Q2's ~19 mohm included
(tmp/silk/drop3.py): about 42 mohm to U2, 69 to U5, 80 to U6, so about 0.15 V lost at 1.5 A a switch.

To check in the datasheets: the AP7361C's EN threshold and its input at 5 V (it's rated to VIN), and the
TPS2069C's enable polarity (a pull-down on it, so the ports are off while the chip starts).

**Power draw** (estimates from datasheet typicals, 2026-12-26; to measure on the first boards). Rinc
draws about 1-1.5 W running, about 1.8 W busy, before any USB devices (a keyboard about 0.1 W, a thumb
drive 0.5 W or more). The hub (USB2514B) is the largest single draw, about 0.3-0.5 W. Then come HDMI
output, the DAC, microSD writes, and the LDO's loss (about a third of the 3.3 V power).

| Board | Draw |
|---|---|
| Rinc board (estimate) | 1-1.5 W running, 1.8 W busy |
| Pico 2 | 0.1-0.2 W |
| Pi Zero 2 W | 0.6-0.7 W idle, 2-3 W loaded |
| Fruit Jam doing Rinc's job (estimate) | 0.7-1.2 W |

The Fruit Jam's hub (CH334F) draws less than the USB2514B. It also has an ESP32-C6 (about 0.1 W more if
running idle, near nothing held in reset), five WS2812B LEDs (about 1 mA each when dark) and PSRAM.

The user would like idle at or below a Pi Zero 2 W's. Ways to cut idle later (not now): suspend or power
down the hub when nothing is plugged in; stop HDMI output when not needed; lower the RP2354's clock when
idle; a switching 3.3 V regulator (about 0.3 W saved, with care for audio noise); or a lower-power hub
such as the CH334F (check its datasheet, and the licence of any reference design).

## Shape, case and handling

plans/pcb-sketch.svg (from hardware/board/sketch.py): the planned shape, to scale, and the layout's
guide. **One edge for cables, one end for hands** (the user, 2026-12-24), so the same board serves alone
and in a keyboard: a keyboard computer later is this board in a keyboard's back corner (off to one side,
as the user expects), its key matrix on the keyboard's own board, scanned through two or three shift
registers on a small connector from the six free GPIO (0, 3, 23, 25, 28, 29), or a keyboard controller on
an inner USB port. So no RP2354B board: one layout, one parts list, one firmware board header.

- **About 137.5 x 40 mm (116 first; then longer for plugs as the user measured them, 137.5 on measuring again: USB-C 12 mm, HDMI 20, USB-A cables 15-16, thumb drives 20-22; 2026-12-24), 4 layers, every part on top**, the bottom flat; **about 14 mm tall** with four
  flat USB-A ports (the user chose flat over stacked: $1.15 more, about half the height).
- **The back edge** has every cable: at its right corner the jack, facing back (the user: within reach
  for headphones, and speakers' cables run off the back, not the side; the DAC beside it, so its analog
  traces stay short), then the four USB-A ports (nearest a mouse and controllers, at the keyboard's
  side; ports 1-3 20 mm apart, for cables or a 20 mm drive beside a cable; port 4 24 mm on, so two 22 mm
  drives fit side by side in ports 3 and 4: the user, 2026-12-24, after about 25 at most, as Raspberry
  Pi's keyboard, 20 as a hub of the user's; USB-C to HDMI 18, HDMI to port 1 21, port 4 to the jack
  17.5: each gap its two plugs' halves and 2 mm; 16.7 mm is the least, the shells' pads). The jack's nose stands
  2.5 mm past the edge on purpose: a plug's sleeve can't enter a case's hole, so the nose reaches the
  wall's outside, then HDMI and
  USB-C toward the left (plugged in once), and BOOT at the back left corner, beside
  USB-C (the user, 2026-12-24): only for flashing (a new board's empty flash goes to BOOTSEL by itself,
  and holding power ~3 s does it after), which needs USB-C plugged into a computer anyway, so the hand
  is already there; far from the power button; and set back behind the case wall, so a plug's
  overmold doesn't press it.
- **The right end** has what hands reach for: the power button and its LED, and the microSD. In a keyboard's back right corner, that's its right side, reached
  without lifting it; alone, it's the front. A keyboard on the left takes the board mirrored (a
  second layout, the same parts), or the power button wired to a key.
- **Holes**: six M2.5: the left end's two corners; the front edge at 54 and 120 mm; one in front of the
  jack (the user asked, 2026-12-24: the right end takes the most pushing and pulling, headphones, the
  button, the card); and one in the back edge, between ports 3 and 4 (the user asked: every
  plug goes in along the back, and with no screw there for ~150 mm the edge flexes, straining the
  connectors' joints).
- **A case** (optional): about 141 x 44 x 16 mm, a tray and a lid, 3D printable (files beside the
  board's, CC0), cut-outs in the back wall and the right end only, the power button through the end
  wall (a printed cap on its side-push switch) and BOOT through the back wall (flush in a fingertip
  slot), a light pipe or a hole for the LED.
- **The connectors' strength**: USB-C, HDMI, the USB-A and the jack with through-hole shell legs. The
  microSD is the delicate one (as on any board): set back a little behind the case's slot.

**Flashing, with no tools** (the user, 2026-12-23: no paperclips or pinholes):

- A new board's flash is empty, so its first start is BOOTSEL by itself: plugged into a computer, it's
  a drive to copy rinc.uf2 to, no button.
- After that, the firmware starts BOOTSEL itself: the power button held about 3 seconds while turning
  on (or picotool, as now). So most people never need BOOT.
- BOOT is for a firmware that won't start: a side-push button flush in a small labelled slot in the
  case's back wall beside USB-C, pressed with a fingertip; on a bare board, a button on its edge. At the
  far end from the power button, so a hand reaching for power doesn't hold it by chance (and if they do, at worst the
  board starts in BOOTSEL: unplug and plug in).

What happens when things are plugged in or pressed:

| What | Then |
|---|---|
| USB-C in | the board stays off until the power button (or on, with the jumper); from a computer, the console and flashing as now |
| USB-C out | off at once (no battery): a file being saved then may be lost, as on the Fruit Jam |
| Power, tap | on |
| Power, long press | the firmware saves, then turns off when the button is let go |
| BOOT held, then power (or picotool) | BOOTSEL, staying on (the latch holds it); unplugging leaves it (no firmware runs to turn it off) |
| BOOT while running | nothing: it pulls the flash's select through 1 kohm, which the RP2350 overdrives (as on the Pico) |
| USB-A device in or out | the hub tells PIO-USB, and the firmware's mount and unmount run (a mouse's buttons let go, and so on); a shorted device trips its pair's switch, the hub sees the fault, the rest run on |
| HDMI in or out | nothing to handle: the picture is always sent (no hot-plug sense), and a monitor shows it when plugged in |
| microSD in or out | the card detect (GPIO 8), as now: out while saving loses that file |
| Jack in or out | nothing (no detect wired); a click, as with most jacks |

Fragile, to check on the first boards:

- **A monitor on while the board is off**: an HDMI monitor holds its inputs at 3.3 V through 50 ohm,
  so a little current flows into the RP2350's HSTX pins through the 220 ohm resistors and can raise its
  unpowered 3.3 V part way (the Fruit Jam has the same, when unplugged). Measure the 3.3 V with the board
  off and a monitor on: if it rises, the board may start badly; a fix then is the latch's 3.3 V pulled
  down harder while off, or a small switch on the pairs.
- **A computer's USB port as the only power**: four devices may want more than its 500 to 900 mA; a
  charger is the supply for a full set of ports.
- **The 100 uF on each port pair**: enough that a device plugged in doesn't reset the others (to watch).

## What Rinc uses on the Fruit Jam

Read from the firmware (src/rp2350/):

| Part | Fruit Jam | Rinc's use |
|---|---|---|
| RP2350B (QFN-80, 48 GPIO) | the chip | both cores, 520 KB SRAM, HSTX, PIO |
| 16 MB QSPI flash | firmware | about 1 MB of firmware (rinc.uf2 is 1.97 MB: a UF2 is twice its bytes) |
| 8 MB PSRAM | there | **not used** (Rio's rule: no PSRAM) |
| HDMI (DVI over HSTX, GPIO 12-19) | the connector | video, 640x480 at 60 Hz, and the sound too (HDMI audio packets) |
| USB-C (the RP2350's own USB) | power, and USB | power, the serial console (Ctrl-B, install.py, boardget.py), picotool |
| USB host (PIO-USB on GPIO 1-2), a hub, 2 USB-A | keyboard, mice, controllers | keyboard, mouse, controllers (as many as the hub has ports) |
| USB-A power switch (GPIO 11) | there | turned on at start |
| microSD (SPI0: GPIO 34-36, CS 39, detect 33) | the card | all apps, saves, help: the card is Rinc's storage |
| TLV320DAC3100 (I2S GPIO 24, 26-27; I2C 20-21; reset 22) | headphones, speaker | the sound, as well as HDMI's |
| ESP32-C6 (Wi-Fi) | there | **not used** (no network, ever) |
| 3 buttons, 5 NeoPixels, STEMMA QT, Pi-style header | there | **not used** (BOOT and RESET are needed: below) |

So a Rinc board needs: the RP2350, flash, HDMI, USB-C (power and serial), USB host ports, microSD, and
sound (HDMI's, and a headphone jack if wanted). That's all.

## The chip: RP2354A (the history: RP2354A, then RP2350A and 16 MB, then RP2354A again; see Decided)

Rinc needs about 24 GPIO: HDMI 8 (GPIO 12-19, the HSTX pins: on both the A and the B), USB host 2, the
USB ports' power 1, microSD 5 (SPI and card detect), the DAC's 6 (I2S 3, I2C 2, reset 1) and the power
button's 2. The RP2350A (QFN-60, 30 GPIO) has those with room to spare, costs less than the B, and is
easier to lay out.

The RP2354A is the RP2350A with 2 MB of flash stacked in its package, pin for pin the same. Its prices
were first guessed from memory (the RP2350A $0.80, the RP2354A $1.10), which made a separate 16 MB flash
look free; JLCPCB's (2026-12-24) are $1.16 and $1.19, so the flash chip ($1.44) was nearly all extra.
2 MB holds the firmware (about 0.98 MB now, rinc.uf2 being twice its bytes) and the CJK font the
roadmap plans (about 290 KB for the common 16,000 glyphs of Fusion Pixel 12px, about 600 KB for all of
Chinese's 20,000 and every hangul), with 0.4 to 0.7 MB to grow into. It's fixed: a firmware that
outgrows 2 MB can't take a bigger chip (the RP2350A and a flash chip would then be the way, the board
otherwise the same).

## Parts

Each chosen from parts stocked at LCSC (JLCPCB's assembly, China) and at Digi-Key and Mouser (US and
Europe), in common packages, all on one side for one pass of assembly. Around the RP2350 itself: the
"minimal design" in Raspberry Pi's *Hardware design with RP2350*, part for part (its crystal, its core
regulator's inductor, its decoupling), since that's what's been proven.

Raspberry Pi publishes that design as KiCad 10 files (RP2350A Minimal, revision R4, MIT license:
pip.raspberrypi.com/documents/RP-010328-CA), its layout included. It's for the RP2350A (the RP2354A is
the same QFN-60, pin for pin, so it suits either). This board starts from it: its RP2350 block's layout
kept as it is (the regulator's placement matters, as the guide says at length), its flash kept, the
rest of this board added round it. Its MIT notice comes along in hardware/ (Rinc's own parts stay CC0;
the user, 2026-12-23).

Its values (from the guide and the R4 schematic):

| Where | Parts |
|---|---|
| Core regulator | L1 3.3 uH Abracon AOTA-B201610S3R3-101-T (0806, polarity-marked: orientation matters); C6 (VREG_VIN), C7 (output), C9 (VREG_AVDD) 4.7 uF 0402; R3 33 ohm (VREG_AVDD's RC filter) |
| Decoupling | 100 nF per power pin (C8, C10-C18), but pins 53 and 54 (USB_OTP_VDD, QSPI_IOVDD) share one; 10 uF bulk (C19) |
| 3.3 V LDO | NCP1117ST33 (SOT-223), 10 uF in and out (C1, C5); here the AP7361C-33 (SOT-89-5, 1 A, with EN) instead, C1 4.7 uF in, C49 10 uF out (~300 mA: chip, hub, microSD, DAC; the ports take 5 V) |
| Crystal | 12 MHz Abracon ABM8-272-T3 (10 pF load, 50 ohm ESR), 15 pF each side (C3, C4), 1 kohm in series on XOUT (R2): the guide warns any change needs extensive testing |
| USB | 27 ohm in series on USB_DP and USB_DM (R7, R8), close to the chip, 90 ohm pairs |
| BOOT | QSPI_SS through 1 kohm (R6) to the BOOT button to ground; the 10 kohm pull-up (R1) not fitted |
| Flash | the reference's W25Q128JVS (U3), its 100 nF (C2) and R1, R9, R10: taken off for the RP2354A |
| RESET | the button on RUN (through R4, 1 kohm): left off here, the power button in its place |

| Block | Recommended | Why | Rough cost |
|---|---|---|---|
| MCU | RP2354A (QFN-60, 2 MB flash inside) | above | $1.19 |
| Crystal | 12 MHz, as the reference design's (ABM8-272-T3) | the USB and the HSTX clocks rely on it | ~$0.20 |
| 3.3 V | a 1 A LDO with EN, SOT-89-5: Diodes AP7361C-33Y5-13 (was the AP2112K-3.3, SOT-23-5: too hot at 0.5 W) | ~250-350 mA here; an LDO is cheaper than a buck at that; its GND tab on a copper pour | ~$0.47 |
| 5 V input | a 4 A fast fuse (Littelfuse 0466004.NRHF, 1206), a discrete over-voltage switch (AO4485 P-FET, ATL431LIBQ, MMBT3906, 12 V zener; trips at 5.49-5.73 V, 20 V working, 28 V surviving) and a TVS (SMF5.0A, SOD-123F) after J1 | a wrong supply (6-28 V) is cut off and nothing burns; a short opens the fuse | ~$0.7 (est.) |
| Core 1.1 V | the RP2350's own switching regulator (its inductor) | as the reference design | ~$0.10 |
| USB-C | a 16-pin USB 2.0 receptacle, 5.1k CC resistors | 5 V in (up to 3 A from a USB-C charger), the RP2350's USB | ~$0.15 |
| HDMI | a standard type A receptacle | as the Fruit Jam's; DVI signalling, HDMI audio packets | ~$0.30 |
| microSD | a push-push socket with card detect | detect: the firmware reads it (GPIO 8 here) | ~$0.25 |
| ESD | USBLC6-2 on each USB (5); HDMI's pins behind 220 ohm each (two 4-resistor arrays), as the Fruit Jam, no TVS | cheap, and boards get plugged in a lot | ~$0.40 |
| Buttons | BOOT (BOOTSEL) and power, tactile | BOOT: flashing (picotool usually does it, but a dead firmware needs BOOT); power: above | ~$0.10 |
| Power latch | BAT54C, 3 resistors, 10 uF | above | ~$0.05 |
| Sound | TLV320DAC3100, its 1.8 V LDO (AP2112K-1.8), a 3.5 mm jack; no speaker (the firmware leaves it off) | below | ~$1.80 |
| LED | power | someone looking at a black screen wants to know it's on | ~$0.02 |

### Sound

The firmware sends sound over HDMI already, and to the DAC. Choices:

- **HDMI only** (cheapest): nothing to add. A monitor without speakers is silent, though.
- **TLV320DAC3100, as the Fruit Jam** (~$1.50): headphones and a small speaker; the firmware's driver
  works as it is. **Chosen** (the user, 2026-12-23).
- **PCM5102A** (~$1.50, line out, no I2C): simpler wiring, but a new driver, no speaker, and headphones
  on it are quiet and distort (first chosen, then not).

### USB host ports

PIO-USB is full speed (12 Mbit/s), which every keyboard, mouse and controller is. Behind a hub, each port
gets its own device; the hub can be any USB 2.0 hub chip, since full and low speed pass through it.

- **One port, no hub** (cheapest): a keyboard alone, or the player's own hub. Rinc's two-player
  games and a keyboard plus a controller then need that hub.
- **Two ports, as the Fruit Jam** (a 4-port hub chip with two used): keyboard and controller.
- **Four ports**: keyboard, mouse and two controllers, Rinc's whole set (pc's players).

Hub chips, by where they're stocked:

| Chip | Ports | Stocked | Notes | Rough cost |
|---|---|---|---|---|
| CH334F / CH334R (WCH) | 4 | LCSC mainly | its own clock, few parts round it | ~$0.40 |
| FE1.1s (Terminus) | 4 | LCSC mainly | needs a 12 MHz crystal | ~$0.40 |
| USB2514B (Microchip) | 4 | everywhere | needs a 24 MHz crystal; more parts | ~$1.60 |

Four ports on a 4-port chip, chosen (the user, 2026-12-23). The USB2514B, since it's stocked for US
and Chinese assemblers alike (the CH334 would save ~$1.20 and its crystal at JLCPCB alone). Power for
the ports: current-limited switches (two TPS2069C, two ports each, on the firmware's power pin, GPIO 11),
so a shorted device can't brown out the board. Four ports at 500 mA is 2 A: a computer's USB port won't supply that, so the USB-C input
should be from a charger, or the ports' devices modest (keyboards and controllers take ~100 mA).

**An option not taken: the board as a plain USB hub** (the user's idea, 2026-12-26; noted, not planned).
Today the USB-C's data goes to the RP2354A's own USB, and the hub's upstream to PIO-USB (GPIO 1, 2).
A USB 2.0 2:1 switch (TS3USB221 or FSUSB42 class, ~$0.30) could give the hub's upstream to the USB-C
instead, chosen by a GPIO (or by the button held at power-up). The ports' power already comes from the
USB-C's 5 V through the two switches, and the hub is strapped self-powered, so little else changes. The
cost: one small part, a few tracks in the crowded USB-C corner, and firmware. The catches: in hub mode the
RP2354A is off the USB (no serial console, no BOOTSEL by USB); the hub's VBUS_DET is tied to 3.3 V, so it
would show itself to the computer even before the switch selects it (VBUS_DET would want a GPIO or the
USB-C's VBUS through 100k/100k); the hub's descriptor says self-powered while it really runs from the
host's own 5 V (a laptop port gives 500 mA in all, not 500 mA a port); and with only Rd on CC, the board
can't tell how much the USB-C source offers.

## The board

- **4 layers**, 1.6 mm, the fab's impedance-controlled stackup: HDMI's three lanes and clock are 100 ohm
  differential pairs at 252 Mbit/s, the RP2350's QFN wants a solid ground under it, and 4 layers costs
  little more than 2 now at the usual fabs. 2 layers would likely work (the traces are short), but
  needs more care for less saving.
- **Size**: 137.5 x 40 mm, one edge (see Shape).
- **Layout** (hardware/board, 2026-12-24): place.py seeds the board from Raspberry Pi's, its chip block
  turned 180 degrees so the HSTX pins face HDMI; the other parts each placed beside the pad they serve
  (a signal they share, or their sheet's chip's supply pin). route.py draws HDMI's eight lines itself
  (chip, 220 ohm pack, connector, on the top layer, no vias, nothing crossing: the packs' pins put in
  the chip's order), locks them, and gives the router the rest: Trouting since 2026-12-26 (the
  bake-off in plans/routing-tool.md: the only router to route the whole board completely and DRC-clean,
  in about an hour, where Freerouting took hours and hand finishing; `route.py --engine freerouting`
  keeps the old way). Each pair matches within 1.4 mm, the lanes within 5 mm (0.03 ns against a 4 ns bit). USB needs no pairs drawn: the RP2354A's USB is full
  speed (12 Mbit/s), so the hub's ports run at full speed too. Each chip keeps a clear ring for its
  lines to fan out (2.5 mm round the RP2354A); the block's own copper is locked, so the router keeps
  it. While routing, a keep-out (no tracks, no vias, top layer) covers the chip's +1V1 ring: no router
  models a small pour of another net, and every one tried dropped a via in it and split it; route.py
  adds it before and takes it out after. Trouting runs with the planes priced out (signals keep off
  In1/In2), 3 setups at once (2.5 GB in all), then the drills made the fab's, the exposed pads' vias, the
  zones refilled, what dangles gone. `route.py --finish` drops plane vias by supply pads left unjoined,
  routes what's still open, and clears what dangles. **Placement constraint** (the user, 2026-12-26):
  the DAC (U12) and its parts stay close to the jack, for a short, quiet audio ground path; the longer
  digital lines that follow are the router's to tidy, not a reason to move it. The router moves no
  part. The DAC sits by the jack (2026-12-26), between port 4's switch and the microSD
  slot, its small parts round it as before: its headphone lines run 4-5 mm to the blocking caps just
  above it, then 22 and 37 mm to the jack, all on the top layer over the ground plane, at least 1 mm
  from any digital line on that layer (before: 87 and 113 mm, across the board, beside the microSD and
  USB lines, a few under 0.5 mm). Lines on the bottom layer that cross them (SD_DET, a key line, port
  4's D-) have both planes between. What matters more for noise: the DAC's ground and the jack's
  sleeve now meet in a quiet corner, not 85 mm apart with the USB ports' currents flowing between.
  The cost is digital: the DAC's I2S and I2C lines run 85-185 mm from the chip (they were 26-53),
  drawn by hand round the board's edges where the middle was full; at a few MHz that does no harm,
  but they were worth tidying (done with Trouting, below). The microSD lines are as short as before (96-112 mm). The
  headphone lines are locked, so the router keeps them. (At the right end first, Freerouting left
  I2S_DIN unrouted, so the DAC moved by the SWD header; this time those lines were drawn by hand.)
  Not taken (the user prefers the jack at the right end): the jack on the back edge just right of
  HDMI, the USB-A ports shifted right into the 17 mm it frees. With the DAC back by the SWD header
  that gives short lines both ways (headphones about 25-30 mm, I2S as before), crossing port 1's
  USB lines only on the other layer; but all four ports move (the cases and the measured spacings
  to check again), the jack sits beside the HDMI plug (its lines kept off the TMDS pairs), and the
  DAC would move back. Best so far (2026-12-26): all joined, DRC clean but for KiCad's own USB-C
  footprint (its holes near its pads) and three dangling stubs of the block. The chip's +1V1 ring
  (the top-layer pour under it, joining the core supply's four vias) is whole: Freerouting drops vias
  in it, so those lines are ripped and routed again by hand or with all else locked (USBH_D- and
  GPIO3 fanned out right on the top layer first, DAC_RST round the chip's top). Tried and undone: I2S
  data on GPIO3 (the chip's other side) left two lines unrouted, not one. **Tidied with Trouting**
  (2026-12-26): the unlocked copper of the DAC's six lines and USBH_D+/D- ripped, all else locked, the
  ring kept out, the headphone lines kept 0.9 mm clear for the run (DAC_RST, static, exempt at its
  pin beside HP_R), no part moved. Their length 1013 mm to 834 (vias 72 to 76), all now 0.2 mm wide
  (most were 0.15): USBH_D+ 136 to 61 mm (it no longer loops round the chip), DAC_SCL 185 to 108,
  DAC_SDA 120 to 100, I2S_DIN 161 to 151, I2S_BCLK 153 to 151 (18 vias to 12), DAC_RST 112 to 104,
  USBH_D- 60 to 45; I2S_WS 87 to 114 (the one longer). But 6 mm of USBH_D- now runs on In1 (the GND
  plane) under the hub's lower edge, a thin slot in the plane: with all else fixed there is no other
  way for it (tried: a higher plane cost, D+ and D- again together, the planes kept out; the last left 7
  lines unrouted). Harmless at full speed, but worth a look by hand. Trouting's extra joins of
  supplies that the pours already join (+1V1, GND, +3V3, /VREG_LX) were taken out again. DRC, ERC, parity, the ring, HDMI's copper,
  the audio spacings and the 5 V resistances all as before. VBUS's 0.5 mm run to U5 was left: it is
  already a near-shortest 45-degree line, and Trouting routes only at the class width (0.5).
  route.py's whole run, tried on a fresh place.py board in a scratch folder: all joined, no DRC errors,
  parity clean, the ring whole, HDMI's copper as drawn, in 64 minutes (2.4 GB at most). Left by hand
  after it: the 5 V copper at class width (U6 164 mohm from J1 against the board's 102, where it was
  widened by hand), 12 segments of DAC_SCL on In1, and the headphone lines 0.7-0.9 mm from SD_MOSI
  and port 4's D+ (route.py gives the audio no clearance of its own yet).
  Since 2026-12-27 route.py gives the 5 V trunk (VBUS_IN, VBUS_F, VBUS, VBUS_A, VBUS_B) a 1.0 mm class,
  and adds two rules to the .kicad_dru for the run only (taken out after): the trunk no narrower than
  0.5 mm where 1.0 doesn't fit (else Trouting narrows to the Default's 0.2), and the headphone lines
  0.9 mm from every net but those whose pins sit beside theirs (GND, +3V3, +1V8, VBUS by C47, DAC_RST
  and USB_PWR_EN, both static). The over-voltage switch's power copper is drawn first and
  locked (ovp_power(), 2026-12-27: the trunk's wide lines don't fit among its small parts; it replaced the
  AW32901's fan-out). Tried the same way
  on a fresh board: all joined, no DRC errors, parity clean, the ring whole, HDMI's copper as drawn, in
  58 minutes (3.7 GB at most, 3 setups); the trunk narrowed to 0.5 on 5.6 mm only, U5 71 and U6 101
  mohm from J1 (the board's 80 and 91 by the same count, which joins overlapping copper); no digital
  line within 1 mm of the headphone lines on their layer (but DAC_RST at its pin); 15 mm of four
  signals on In1 (P2_D-, SD_CS, GPIO28, HUB_NR0) and two dangling GND vias, for the hand.
- **Assembly**: all surface mount on the top but the USB-A, HDMI and jack's through-hole legs (or
  surface-mount versions, if the fab's assembly takes them), so one pass of reflow does nearly all.
- **Where to make it**: JLCPCB or PCBWay (China: cheapest, assembly with LCSC's parts), Aisler or
  Eurocircuits (Europe), MacroFab or OSH Park with a US assembler (US). The same KiCad files go to all;
  each wants its own BOM and placement file format, which KiCad exports.

## Firmware

- The board header's pins: the microSD on 4-8, the power on 9 and 10; the rest as the Fruit Jam's.
- A board header (src/rp2350/boards/, the pins as #defines) chosen at build time, the Fruit Jam's and
  this board's; the same firmware otherwise.
- With one USB port and no hub, nothing changes: PIO-USB takes a device directly.
- BOOTSEL from the power button: held about 3 seconds at power-on (GPIO 10 read first thing), the
  firmware calls the bootrom's USB boot.
- The power latch: a long press on GPIO 10 asks the running app to save; when the button is let go,
  GPIO 9 high turns the board off. The watchdog then only reboots (the latch keeps it on).

## Cost (estimates, 2026-12-24; the user checks real prices later)

Parts at JLCPCB's prices for 100 (Parts, stock and cost, below), now with the RP2354A and four flat
USB-A ports: **about $11 a board**. At 1,000 and more, perhaps 15 to 25% less; from Digi-Key or Mouser at
small quantities, about a third to a half more.

| Run | Parts | Board (4 layers, 137.5 x 40) | Assembly | A board, all told |
|---|---|---|---|---|
| 10 (a first run, JLCPCB) | ~$12 (minimum buys, spares) | ~$4 | ~$15 (setup, stencil, ~$3 an order for each of ~22 extended parts, the through-hole connectors by hand) | **~$30** |
| 100 | ~$11 | ~$1.20 | ~$2.50 | **~$15** |
| 1,000+ | ~$8.50 | ~$0.60 | ~$1.20 | **~$10-11** |
| 100, assembled in the US (MacroFab and the like) | ~$13 | ~$2 | ~$6-10 | **~$21-25** |

Retail, roughly: makers selling direct usually price at 2.5 to 3 times what a board costs them, and
through shops at 4 or so. At 1,000 that's about **$29-35 for the board, $39-45 with a case**. Before
selling: FCC (US) and CE (Europe) testing for an unintentional radiator, about $5,000 to $15,000 once
(HDMI and USB make it worth doing properly), and a case ($1-3 molded at volume, $3-8 printed), packaging
and support. In a keyboard, the board's cost over the keyboard's is less than this (its USB-C, its
case, its assembly shared), toward the $10 hoped for at volume.

## The schematic (hardware/board, 2026-12-23)

- rinc-board.kicad_sch: Raspberry Pi's RP2350A Minimal R4-S1 (MIT, LICENSE-raspberrypi.txt), its pin
  headers, micro-USB, NCP1117 and RESET button taken off, then its flash (U3, C2, R1, R9, R10: the
  RP2354A, as its own notes say; QSPI_SS kept for BOOT, the other QSPI pins no-connect) (prune.py, the netlist otherwise unchanged:
  checked), its GPIO labels turned global and named for what they carry.
- power, hdmi, usb, sd, sound .kicad_sch: Rinc's sheets, written by board.py from the netlists in it
  (each pin a short wire and a label: a netlist to read, not a drawing; tidying the drawing in KiCad
  later is fine, but then board.py no longer rewrites them). rinc.kicad_sym: the TLV320DAC3100 (from
  TI's pin table, SLAS671C).
- `python board.py`, then `kicad-cli sch erc rinc-board.kicad_sch`: no errors but the reference
  design's own (two power pins of its core regulator's nets, two wires off grid); warnings for its
  libraries (RPI_DB and so on), whose symbols are embedded.

Checked against the datasheets (2026-12-23):

- **USB2514B** (Microchip DS00001692C): CFG_SEL1/0 low = its defaults: self-powered (dynamic power off by
  default, so LOCAL_PWR doesn't matter), ports switched and sensed one by one; NON_REM1/0 low (all
  removable) by 100k (47-100k asked); BC_EN on the PRTPWR pins has its own pull-down (left open: no
  battery charging); TEST to ground; VBUS_DET to 3.3 V (as it asks, for a host always attached); RBIAS
  12.0k 1%; RESET_N's RC (1 us low at least). Fixed: CRFILT and PLLFILT 100 nF (0.1 uF at most; 1 uF
  was drawn), and the 1M across the crystal taken off (it's inside). Its crystal: 24 MHz fundamental,
  load capacitors typically 18 pF.
- **TPS2069C** (TI): the active-high, 1.5 A, output-discharge version; SOT-23-5 pins as KiCad's symbol.
- **AP7361C** (Diodes DS37274; U2 since 2026-12-26, in place of the AP2112K): EN high 1.0 V or more,
  low below 0.3 V, up to 6.5 V (so 5 V from the button is fine); its output discharged when off (100
  ohm), so the 3.3 V falls quickly and the latch lets go. Dropout 90-140 mV at 300 mA. Stable with
  ceramic caps: 1 uF or more in (C1, now 4.7 uF 25 V), 2.2 uF or more out (C49, 10 uF at its OUT pin).
  At plug-in the USB-C sees only C50 (0.1 uF) and the damper's 1 uF: the rest is behind Q2, which
  turns on about 10 ms later and ramps VBUS in about 2.5 ms (USB allows 10 uF).
- **AP2112K-1.8** (Diodes; U13, the DAC's 1.8 V): EN high 1.5 to 6.0 V, low below 0.4 V.
- **microSD detect**: the firmware only pulls it up so far, reading nothing, so either switch sense
  works; it reads it to match when it starts using it.

## Parts, stock and cost (2026-12-24)

hardware/board/parts.csv lists them; hardware/board/stock.py checks them: JLCPCB's assembly library
(LCSC's stock, China) and findchips.com's rows for Mouser, Newark, Arrow and TME (US, Europe). Digi-Key
isn't on findchips, and its Mouser rows came and went between runs, so a part missing on the Digi-Key/Mouser side is
unknown, not out of stock: Digi-Key's and Mouser's own sites (or their BOM tools, with parts.csv) are
the check there.

At JLCPCB, per board at 100 (US and European distributors' prices where seen were higher, often by half again):

| Part | JLCPCB stock | At 100 | US/EU seen |
|---|---|---|---|
| RP2350A | 5,106 | $1.16 | (Digi-Key, Mouser: not seen) |
| W25Q128JVSIQ (16 MB) | 73,565 (basic) | $1.44 | |
| ABM8-272-T3, AOTA inductor | 3,874; 5,737 | $0.32; $0.29 | Newark, Mouser |
| AP7361C-33Y5-13 (3.3 V); AP2112K-1.8 | 14,490; 10,370 | $0.47; $0.14 | Newark, TME |
| USB2514B (-AEZC/-AEZG) | 10,582 | $1.38 | Newark $2.35 |
| 24 MHz crystal (ABM8) | 3,101 | $0.24 | Mouser, Newark, Arrow |
| TPS2069C x2 | 2,982 | $0.17 | |
| USBLC6-2SC6 x5 | 202,530 | $0.04 | Newark, TME |
| TLV320DAC3100 | **329** | $1.33 | (Mouser had 6 on one run) |
| USB-C (GCT USB4105) | 3,103 | $0.67 | Newark, TME |
| HDMI (Amphenol 10029449) | 850 | $0.39 | Newark $1.03 |
| USB-A stacked x2: **Amphenol 87520-0010BLF** (was Wuerth 61400826021: $1.83, 132 in stock) | 9,048 | $0.38 | Newark 2,838 |
| microSD (Hirose DM3AT) | 1,809 | $0.90 | Newark, TME ~$2 |
| jack (CUI SJ-3523-SMT) | 1,472 | $0.75 | Mouser, Arrow |
| side-push buttons x2: **Panasonic EVQ-P7A01P** (the PTS810, then the PTS815, push from the top: the PTS815's datasheet, 2026-12-24) | 2,668 | $0.14 | Digi-Key, Mouser (to check) |
| HDMI 5 V fuse (Littelfuse 0603L010YR) | 16,333 | $0.04 | Newark |
| USB-C fuse (Littelfuse 0466004.NRHF), TVS (SMF5.0A) | 7,314; 341,800 | about $0.15 together | |
| USB-C over-voltage switch, discrete (2026-12-27): AO4485 C51499, ATL431LIBQDBZR C701720, MMBT3906LT1G, MM3Z12VT1G, 0.1 % divider, 8 passives | 25,750; 4,430 | about $0.55 (est.) | all at Digi-Key (the ATL431 as -Q1) |
| 100 uF 10 V 1210 x2 (Samsung CL32A107MPVNNNE) | 7,416 | $0.15 | |
| the rest (BAT54C, 2N7002, LED, arrays, ~60 passives) | plenty | ~$0.35 | |

About **$11 of parts a board** at 100, before the board itself and assembly (JLCPCB also charges about
$3 an order for each "extended" part's loading: most of these are). So the parts alone are above the
$10 hoped for. The levers, each to decide:

- **The hub ($1.38 and its crystal)**: the CH334F is $0.42 with its own clock, but LCSC's alone.
- **16 MB of flash ($1.44)**: 8 MB (W25Q64) is about a third of that.
- **The jack ($0.75) and the microSD ($0.90)**: generic ones are a few cents at LCSC, but not stocked at
  Digi-Key or Mouser: a footprint for both (the generic fitted at JLCPCB, the branded one from other distributors) is a way.
- **The DAC**: its stock is thin at JLCPCB (329), the risk worth watching rather than the price.

Decided (the user, 2026-12-24): the TLV320DAC3100 kept (Digi-Key has over 1,000; Mouser, on order).
The RP2354A (above). The branded parts, which JLCPCB stocks as well, everywhere (one parts
list for every region); the hub, jack and microSD kept. 8 MB of flash was to be taken if it saved a
dollar: it doesn't (W25Q64JVSSIQ $1.41, against $1.44 for the W25Q128JVSIQ, a JLCPCB basic part, no
setup fee), so 16 MB stays.

DAC alternatives, should the TLV320DAC3100's stock stay thin (each a new setup driver, I2C, I2S as now):
Nuvoton NAU88C22 ($0.78, 6,880 at JLCPCB) and Everest ES8388 ($0.70, 29,537), both stereo codecs with
headphone drivers; Western stock to check (Digi-Key and Mouser refuse scripts: their links are checked
by hand). The WM8960 and SGTL5000 were out of stock at JLCPCB; TI's TLV320AIC3100 is $2.15.

The buttons' footprint is KiCad's own (SW_SPST_EVQP7A); BOOT (SW1, the reference's top-push Wurth)
is an EVQ-P7A01P too (board.py). The UE27AC54100 USB-A has none in KiCad: drawn from its datasheet for
the layout (rinc: footprints, hardware/board).

## Making it (the steps)

1. Settle the choices above: the chip, the sound, the ports, the hub, where it's assembled (all but
   the hub's part, the ports' switches and the reference design's license settled, 2026-12-23).
2. (Done but the checks above, 2026-12-23.) The schematic in KiCad (10.0 is installed here, with kicad-cli: it's free, and every fab takes its files): the reference
   design's RP2350 block, then each block above. Checked by KiCad's ERC.
3. The layout: placement by hand-picked rules (the RP2350 central, its decoupling at its pins, the HDMI
   pairs short and matched), routing of the pairs and power first, the rest with KiCad's router or
   Freerouting, checked by KiCad's DRC and the fab's own.
4. Five boards assembled, as a first run (at JLCPCB, roughly $30 to $60 all told, plus parts).
5. The firmware's board header, then each block tested on the board: USB serial, flash, HDMI, sound,
   microSD, each USB port, as the test matrix's board runs do.

Steps 2 and 3 are work Claude can do in KiCad's file formats, with kicad-cli checking each step (ERC,
DRC) and rendering the board to look at (KiCad 10 installed, 2026-12-23). A person experienced
with boards looking over the schematic and the layout before the first order is still worth it.
