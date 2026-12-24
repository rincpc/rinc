# A Rinc board of our own

The user, 2026-12-23: a minimum PCB for Rinc. Its parts as good as the Fruit Jam's where Rinc uses them,
nothing Rinc doesn't need, good enough and as cheap as possible, and easy to make and order in the US,
Europe, China and elsewhere. Up to four USB-A ports considered.

Prices are rough, from memory of the usual distributors (not checked today), and only to compare choices.

## Decided (the user, 2026-12-23)

- **RP2350A with a 16 MB W25Q128JV** (first the RP2354A, then changed: the same cost or near it, 8 times
  the flash for built-in apps and full CJK, and Raspberry Pi's reference design already has it laid out).
  An **RP2350B** version later (48 GPIO), for a keyboard computer driving its own key matrix, from
  Raspberry Pi's RP2350B reference design.
- **TLV320DAC3100** for sound, as the Fruit Jam (first PCM5102A, then changed: the PCM5102A is a line
  output, and headphones on it are quiet and distort). Its driver works as it is.
- **Started from Raspberry Pi's RP2350A Minimal design**, its MIT notice kept in hardware/.
- **A push on/off button** (the user asked; recommended circuit below), for this board and the keyboard's.
- **Goal**: a Rinc in a keyboard for under $10 over the keyboard's own cost.
- **Four USB-A ports** behind a 4-port hub. One port would save the hub, its crystal, about a dozen
  passives, three connectors, a power switch and some ESD (about 25 parts, $3 to $4): not much simpler.
- **Built in the US and in China alike**: every part stocked at Digi-Key or Mouser and at LCSC.

Recommended from those (not yet settled): Microchip's **USB2514B** as the hub (the CH334 and FE1.1s are
LCSC's mainly), and two TI **TPS2069C** for the ports' power (1.5 A each, two ports each, their faults
to the hub's over-current inputs).

## Pins (RP2350A)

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

To check in the datasheets: the AP2112K's EN threshold and its input at 5 V (it's rated to VIN), and the
TPS2069C's enable polarity (a pull-down on it, so the ports are off while the chip starts).

## Shape, case and handling

plans/pcb-sketch.svg (from hardware/board/sketch.py): the planned shape, to scale. Not a layout yet:
the .kicad_pcb is still Raspberry Pi's board.

- **70 x 50 mm, 4 layers, every part on top**, the bottom flat (only through-hole legs), so it sits on
  four stick-on feet as it is, or in a case.
- **The back edge** has what's plugged in once: USB-C (power, the console), HDMI, the 3.5 mm jack
  (speakers, or headphones on a cable). **The front edge** has what hands reach for: the four USB-A
  ports (two stacked pairs), the microSD, the power button (pressed from the front, its LED beside
  it). BOOT is on the left edge, pushed from the side (below).
- **Holes**: four M2.5, three in the corners and the fourth behind the right USB-A pair (the ports
  fill that corner). They take feet, standoffs or a case's posts.
- **A case** (optional): about 74 x 54 x 25 mm, a tray and a lid, 3D printable (files beside the board's,
  CC0), the board on the tray's four posts, cut-outs in the front and back walls only, a light pipe or
  a hole for the LED, the power button reached through the front wall (a printed cap on the
  side-push switch), and BOOT in a fingertip slot in the left wall. The USB-A pairs (15.6 mm tall) set the height. A keyboard's case can take the board
  the same way, its back edge at the keyboard's back.
- **The connectors' strength**: USB-C, HDMI, the USB-A and the jack all with through-hole shell legs
  (the parts chosen have them), since those take the pulling. The microSD is the delicate one (as on
  any board): a push-push socket, set back a little behind the case's slot.

**Flashing, with no tools** (the user, 2026-12-23: no paperclips or pinholes):

- A new board's flash is empty, so its first start is BOOTSEL by itself: plugged into a computer, it's
  a drive to copy rinc.uf2 to, no button.
- After that, the firmware starts BOOTSEL itself: the power button held about 3 seconds while turning
  on (or picotool, as now). So most people never need BOOT.
- BOOT is for a firmware that won't start: a side-push button flush in a small labelled slot in the
  case's left wall, pressed with a fingertip; on a bare board, a button on its edge. Away from the
  power button, so hands reaching for the front don't hold it by chance (and if they do, at worst the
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

## The chip: RP2350A and a 16 MB flash

Rinc needs about 24 GPIO: HDMI 8 (GPIO 12-19, the HSTX pins: on both the A and the B), USB host 2, the
USB ports' power 1, microSD 5 (SPI and card detect), the DAC's 6 (I2S 3, I2C 2, reset 1) and the power
button's 2. The RP2350A (QFN-60, 30 GPIO) has those with room to spare, costs less than the B, and is
easier to lay out.

The RP2354A (2 MB of flash inside) was first chosen, then the RP2350A with a W25Q128JV (16 MB, the most
the RP2350 addresses) instead: from memory (to check), the RP2350A is about $0.80 and the RP2354A $1.10,
the W25Q128JV $0.80 to $1.00 (8 MB $0.40, 4 MB $0.30), so the cost is near the same, and the reference
design lays the flash out already. The firmware is about 0.98 MB now (rinc.uf2 being twice its bytes);
the CJK font the roadmap plans about 290 KB (the common 16,000 glyphs of Fusion Pixel 12px) or 600 KB
(all of Chinese's 20,000 and every hangul). 16 MB holds those and many built-in apps.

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
| 3.3 V LDO | NCP1117ST33 (SOT-223), 10 uF in and out (C1, C5); AP2112K-3.3 here instead is smaller and enough (~300 mA: chip, hub, microSD, DAC; the ports take 5 V) |
| Crystal | 12 MHz Abracon ABM8-272-T3 (10 pF load, 50 ohm ESR), 15 pF each side (C3, C4), 1 kohm in series on XOUT (R2): the guide warns any change needs extensive testing |
| USB | 27 ohm in series on USB_DP and USB_DM (R7, R8), close to the chip, 90 ohm pairs |
| BOOT | QSPI_SS through 1 kohm (R6) to the BOOT button to ground; the 10 kohm pull-up (R1) not fitted |
| Flash | W25Q128JVS (SOIC-8, U3), its QSPI pins straight to the chip's, 100 nF |
| RESET | the button on RUN (through R4, 1 kohm): left off here, the power button in its place |

| Block | Recommended | Why | Rough cost |
|---|---|---|---|
| MCU | RP2350A (QFN-60) | above | ~$0.80 |
| Flash | W25Q128JV (16 MB) | above | ~$0.90 |
| Crystal | 12 MHz, as the reference design's (ABM8-272-T3) | the USB and the HSTX clocks rely on it | ~$0.20 |
| 3.3 V | an LDO, 600 mA or more (AP2112K-3.3, or XC6220) | ~250 mA at most here; an LDO is cheaper than a buck at that | ~$0.10 |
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

## The board

- **4 layers**, 1.6 mm, the fab's impedance-controlled stackup: HDMI's three lanes and clock are 100 ohm
  differential pairs at 252 Mbit/s, the RP2350's QFN wants a solid ground under it, and 4 layers costs
  little more than 2 now at the usual fabs. 2 layers would likely work (the traces are short), but
  needs more care for less saving.
- **Size**: about 60 x 50 mm, connectors on two edges (HDMI and USB-C on one, the USB-A ports on
  another, microSD and the jack where they fit), mounting holes in the corners, for a case later.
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

## The schematic (hardware/board, 2026-12-23)

- rinc-board.kicad_sch: Raspberry Pi's RP2350A Minimal R4-S1 (MIT, LICENSE-raspberrypi.txt), its pin
  headers, micro-USB, NCP1117 and RESET button taken off (prune.py, the netlist otherwise unchanged:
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
- **AP2112K** (Diodes): EN high 1.5 to 6.0 V (so 5 V from the button is fine), low below 0.4 V; its
  output discharged when off (60 ohm), so the 3.3 V falls quickly and the latch lets go.
- **microSD detect**: the firmware only pulls it up so far, reading nothing, so either switch sense
  works; it reads it to match when it starts using it.

## Parts, stock and cost (2026-12-24)

hardware/board/parts.csv lists them; hardware/board/stock.py checks them: JLCPCB's assembly library
(LCSC's stock, China) and findchips.com's rows for Mouser, Newark, Arrow and TME (US, Europe). Digi-Key
isn't on findchips, and its Mouser rows came and went between runs, so a part missing on the US side is
unknown, not out of stock: Digi-Key's and Mouser's own sites (or their BOM tools, with parts.csv) are
the check there.

At JLCPCB, per board at 100 (US prices where seen were higher, often by half again):

| Part | JLCPCB stock | At 100 | US/EU seen |
|---|---|---|---|
| RP2350A | 5,106 | $1.16 | (Digi-Key, Mouser: not seen) |
| W25Q128JVSIQ (16 MB) | 73,565 (basic) | $1.44 | |
| ABM8-272-T3, AOTA inductor | 3,874; 5,737 | $0.32; $0.29 | Newark, Mouser |
| AP2112K-3.3, -1.8 | 69,886; 10,370 | $0.09; $0.14 | Newark, TME |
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
| side-push buttons x2: **C&K PTS815** (the PTS810 first drawn pushes from the top) | 14,192 | $0.20 | TME |
| HDMI 5 V fuse (Littelfuse 0603L010YR) | 16,333 | $0.04 | Newark |
| the rest (BAT54C, 2N7002, LED, arrays, ~60 passives) | plenty | ~$0.35 | |

About **$11 of parts a board** at 100, before the board itself and assembly (JLCPCB also charges about
$3 an order for each "extended" part's loading: most of these are). So the parts alone are above the
$10 hoped for. The levers, each to decide:

- **The hub ($1.38 and its crystal)**: the CH334F is $0.42 with its own clock, but LCSC's alone.
- **16 MB of flash ($1.44)**: 8 MB (W25Q64) is about a third of that.
- **The jack ($0.75) and the microSD ($0.90)**: generic ones are a few cents at LCSC, but not stocked in
  the US: a footprint for both (the generic fitted in China, the branded one in the US) is a way.
- **The DAC**: its stock is thin at JLCPCB (329), the risk worth watching rather than the price.

Decided (the user, 2026-12-24): the branded parts, which JLCPCB stocks as well, everywhere (one parts
list for the US and China); the hub, jack and microSD kept. 8 MB of flash was to be taken if it saved a
dollar: it doesn't (W25Q64JVSSIQ $1.41, against $1.44 for the W25Q128JVSIQ, a JLCPCB basic part, no
setup fee), so 16 MB stays.

DAC alternatives, should the TLV320DAC3100's stock stay thin (each a new setup driver, I2C, I2S as now):
Nuvoton NAU88C22 ($0.78, 6,880 at JLCPCB) and Everest ES8388 ($0.70, 29,537), both stereo codecs with
headphone drivers; Western stock to check (Digi-Key and Mouser refuse scripts: their links are checked
by hand). The WM8960 and SGTL5000 were out of stock at JLCPCB; TI's TLV320AIC3100 is $2.15.

The Amphenol 87520 and the PTS815 have no footprints in KiCad: drawn from their datasheets for the
layout (rinc: footprints, hardware/board). The RP2350A block's BOOT button (SW1, the reference's
top-push Wurth) becomes a PTS815 too, at the layout.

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
