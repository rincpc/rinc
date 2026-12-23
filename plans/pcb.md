# A Rinc board of our own

The user, 2026-12-23: a minimum PCB for Rinc. Its parts as good as the Fruit Jam's where Rinc uses them,
nothing Rinc doesn't need, good enough and as cheap as possible, and easy to make and order in the US,
Europe, China and elsewhere. Up to four USB-A ports considered.

Nothing here is decided: each choice below is a recommendation, for the user to settle. Prices are rough,
from memory of the usual distributors (not checked today), and only to compare choices.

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

## The chip: RP2354A (an RP2350A with 2 MB of flash inside)

Rinc needs about 22 GPIO: HDMI 8 (GPIO 12-19, the HSTX pins: on both the A and the B), USB host 2, the
USB ports' power 1, microSD 5 (SPI and card detect), and the DAC's 6 (I2S 3, I2C 2, reset 1). The
RP2350A (QFN-60, 30 GPIO) has those with room to spare, costs less than the B, and is easier to lay out.
The RP2354A is the same chip with 2 MB of flash stacked in its package: it costs a little more than the
RP2350A (from memory, ten to twenty cents at volume; to check), but saves the flash chip, its
decoupling, its placement and the QSPI routing (the fussiest traces after HDMI's), so it's likely the
cheaper board, and simpler. 2 MB holds the firmware (about 0.98 MB now, rinc.uf2 being twice its
bytes) and the CJK font the roadmap plans (about 290 KB for the common 16,000 glyphs of Fusion Pixel
12px; all of Chinese's 20,000 and every hangul about 600 KB), with about 0.4 to 0.7 MB to grow into.
It's fixed, though: a firmware that outgrows 2 MB can't take a bigger chip. The roadmap's CJK plan
(2026-12-05) already counts on the RP2354's 2 MB.
Its microSD must move off GPIO 33-39 (the B's alone): to SPI1 on, say, GPIO 8-11 (or SPI0 on 4-7), so the
firmware gets a board header of its own (the pins as #defines, chosen by PICO_BOARD, as the Fruit Jam's
are now). Recommended: the RP2354A.

## Parts

Each chosen from parts stocked at LCSC (JLCPCB's assembly, China) and at Digi-Key and Mouser (US and
Europe), in common packages, all on one side for one pass of assembly. Around the RP2350 itself: the
"minimal design" in Raspberry Pi's *Hardware design with RP2350*, part for part (its crystal, its core
regulator's inductor, its decoupling), since that's what's been proven.

| Block | Recommended | Why | Rough cost |
|---|---|---|---|
| MCU | RP2354A (QFN-60, 2 MB flash inside) | above | ~$1.20 |
| Flash | none (the RP2354's own); or, with an RP2350A, a W25Q32JV (4 MB) | | ($0.30 with an RP2350A) |
| Crystal | 12 MHz, as the reference design's (ABM8-272-T3) | the USB and the HSTX clocks rely on it | ~$0.20 |
| 3.3 V | an LDO, 600 mA or more (AP2112K-3.3, or XC6220) | ~250 mA at most here; an LDO is cheaper than a buck at that | ~$0.10 |
| Core 1.1 V | the RP2350's own switching regulator (its inductor) | as the reference design | ~$0.10 |
| USB-C | a 16-pin USB 2.0 receptacle, 5.1k CC resistors | 5 V in (up to 3 A from a USB-C charger), the RP2350's USB | ~$0.15 |
| HDMI | a standard type A receptacle | as the Fruit Jam's; DVI signalling, HDMI audio packets | ~$0.30 |
| microSD | a push-push socket with card detect | detect: the firmware reads it (GPIO 33 now) | ~$0.25 |
| ESD | a 4-channel TVS on HDMI's pairs, USBLC6-2 on each USB | cheap, and boards get plugged in a lot | ~$0.40 |
| Buttons | BOOT (BOOTSEL) and RESET, tactile | flashing (picotool usually does it, but a dead firmware needs BOOT) | ~$0.10 |
| LED | power | someone looking at a black screen wants to know it's on | ~$0.02 |

### Sound

The firmware sends sound over HDMI already, and to the DAC. Choices:

- **HDMI only** (cheapest): nothing to add. A monitor without speakers is silent, though.
- **TLV320DAC3100, as the Fruit Jam** (~$1.50): headphones and a small speaker; the firmware's driver
  works as it is (only its pins move). Recommended, for "as good as the Fruit Jam" with no firmware work.
- **PCM5102A** (~$1.50, line out, no I2C): simpler wiring, but a new driver (no setup over I2C) and no
  speaker.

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

Recommended: four ports on a 4-port chip (the chip costs the same for two or four; the connectors are
~$0.15 each), with the hub chosen by where it's assembled: CH334 for JLCPCB, USB2514B for a US or Europe
assembler (or a footprint for both, one fitted). Power for the ports: one current-limited switch for all
(AP22653 or TPS2553, ~2 A, on the firmware's power pin, GPIO 11 now), so a shorted device can't brown
out the board. Four ports at 500 mA is 2 A: a computer's USB port won't supply that, so the USB-C input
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

- A board header (src/rp2350/boards/, the pins as #defines) chosen at build time, the Fruit Jam's and
  this board's; the same firmware otherwise.
- With one USB port and no hub, nothing changes: PIO-USB takes a device directly.
- With PCM5102A instead of the TLV320DAC3100: a second sound driver (I2S only).

## Making it (the steps)

1. Settle the choices above: the chip, the sound, the ports, the hub, where it's assembled.
2. The schematic in KiCad (10.0 is installed here, with kicad-cli: it's free, and every fab takes its files): the reference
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
