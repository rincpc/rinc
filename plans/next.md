# Next: what to do, in order (2026-12-28)

All prices are estimates (est.) until a quote replaces them. Links marked * loaded by script on 2026-12-27; the
rest refuse scripts and were confirmed by search. (US) = a US company.

## Do next

1. **Check stock by hand** for the parts below (Digi-Key, Mouser and LCSC refuse scripts): the number in stock
   at each, and tell me the numbers. If one is out, the last column says what to use.
2. **Regenerate the order package** after any board change (the command below). It writes
   `hardware/board/out/fab/` and `hardware/keyboard/out/fab/` (not in git). Every BOM line has an MPN and an
   LCSC number. Pre-order checks: review.md.
3. **Quote 5 Rinc boards**: [JLC](https://jlcpcb.com/quote)* plus [MacroFab](https://macrofab.com/)* (US) or [Sierra](https://www.protoexpress.com/pcb/pcb-fab-and-assembly/)* (US).
   - Upload from `hardware/board/out/fab/`: rinc-gerbers.zip, rinc-bom-jlc.csv, rinc-cpl-jlc.csv.
     rinc-bom-us.csv is the BOM with Digi-Key links, for a fab that buys the parts itself.
   - Choose: 4 layers, 137.5 x 40 mm, 1.6 mm, ENIG (HASL lead-free is cheaper), impedance control with
     JLC04161H-7628, vias "epoxy filled & capped", qty 5. Assembly: Standard, top side, 5 (or 2).
   - In the notes, ask for a 0.12 mm stencil and say the USB-A, HDMI and USB-C legs are through-hole.
     At US firms, also ask for "US-made bare board" (ordering.md).
   - In the preview, check U1, U4 and U12 (pin 1), Q2, the SOT-23s, RN1-RN3, the diodes' polarity and the
     centres of J1, J3, J7 and J8 (rinc-summary.txt lists them all).
4. **Quote the key board and plate** at [JLC](https://jlcpcb.com/quote)*.
   - Upload from `hardware/keyboard/out/fab/`: keyboard-gerbers.zip, keyboard-bom-jlc.csv,
     keyboard-cpl-jlc.csv. Key board: 2 layers, 314.4 x 105.6, 1.6, HASL lead-free, qty 5, Standard
     assembly on the **bottom side only** (all 299 parts; the sockets sit under the switches).
   - Plate: plate-gerbers.zip, 2 layers (it has no copper), FR4 1.6, qty 5, no assembly.
   - In the preview, check the socket rotation on SW1: one correction fixes all 68. Then the reverse-mount
     LEDs, D1-D68 polarity and U1-U3 pin 1 (keyboard-summary.txt).
5. **Order samples, the charger and the headers.**
   - Switches: a [Gateron tester](https://www.keychron.com/products/gateron-switch-tester)* and a 110-pack of
     [G Pro 3.0](https://www.keychron.com/products/gateron-g-pro-3-0-switch)*.
   - Sockets: 4 x [Adafruit 4958](https://www.adafruit.com/product/4958)* (4 packs of 20 cover 68 keys), and in the same order
     1 x [Adafruit 1950](https://www.adafruit.com/product/1950)* (the 150 mm jumpers).
   - Stabilizers: a [Durock plate-mount kit, 4 x 2u + 6.25u](https://keebsforall.com/products/durock-plate-mounted-stabilizers)*.
   - Caps: [Keychron Cherry-profile PBT shine-through, 65%](https://www.keychron.com/products/cherry-profile-double-shot-pbt-shine-through-keycap-set)* and the lower
     [Keychron LP ABS shine-through](https://www.keychron.com/products/low-profile-abs-full-set-keycap-set)*. Check that each set has a 6.25u space bar.
   - From Digi-Key: the [Phihong AQ15A-050B-H charger](https://www.digikey.com/en/products/detail/phihong-usa/AQ15A-050B-H/22481805) (5 V 3 A, cULus, ~$9.90)
     and 2 x [Samtec TSW-110-08-T-S-RA](https://www.digikey.com/en/products/result?keywords=TSW-110-08-T-S-RA) (the right-angle headers).
6. **Print one case** (table B): upload hardware/keyboard/out/case_top.stl, case_bottom.stl and plunger.stl, in PETG or ASA.
7. **Order 2-3 Rinc boards** from the quote you like, then bring-up (review.md section 6):
   - the over-voltage tests first (they can destroy a board);
   - then the power latch: 50 power-offs by a long press, each staying off, with PWR_OFF, EN and 3.3 V on the scope.

```
"C:/Program Files/KiCad/10.0/bin/python.exe" hardware/board/fab.py          # the Rinc board, key board and plate
```

**Stock to check by hand** (step 1). The search links open each site's results for the part number.

| Part | Used for | Search | If it's out |
|---|---|---|---|
| RT0402BRD0727KL (27k 0.1 % 0402) | R33, the trip divider (0 at Mouser, Newark and TME on 2026-12-27) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=RT0402BRD0727KL), [Mouser](https://www.mouser.com/c/?q=RT0402BRD0727KL), [LCSC](https://www.lcsc.com/search?q=RT0402BRD0727KL) | Panasonic ERA-2AEB273X: [Digi-Key](https://www.digikey.com/en/products/result?keywords=ERA-2AEB273X), [Mouser](https://www.mouser.com/c/?q=ERA-2AEB273X), [LCSC](https://www.lcsc.com/search?q=ERA-2AEB273X) |
| RT0402BRD0733KL (33k 0.1 % 0402) | R32, the trip divider | [Digi-Key](https://www.digikey.com/en/products/result?keywords=RT0402BRD0733KL), [Mouser](https://www.mouser.com/c/?q=RT0402BRD0733KL), [LCSC](https://www.lcsc.com/search?q=RT0402BRD0733KL) | Panasonic ERA-2AEB333X: [Digi-Key](https://www.digikey.com/en/products/result?keywords=ERA-2AEB333X), [Mouser](https://www.mouser.com/c/?q=ERA-2AEB333X), [LCSC](https://www.lcsc.com/search?q=ERA-2AEB333X) |
| ATL431LIBQDBZRQ1 | U14, the trip reference (Digi-Key's name for it) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=ATL431LIBQDBZRQ1), [Mouser](https://www.mouser.com/c/?q=ATL431LIBQDBZRQ1), [LCSC](https://www.lcsc.com/search?q=ATL431LIBQDBZRQ1) | ATL431LIBQDBZR, the same die (the BOM's MPN; LCSC C701720): [Digi-Key](https://www.digikey.com/en/products/result?keywords=ATL431LIBQDBZR), [Mouser](https://www.mouser.com/c/?q=ATL431LIBQDBZR) |
| GRM188R61A106ME69D (10 uF 10 V 0603) | key board C4, C5 (Digi-Key number and stock unverified) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=GRM188R61A106ME69D), [Mouser](https://www.mouser.com/c/?q=GRM188R61A106ME69D), [LCSC](https://www.lcsc.com/search?q=GRM188R61A106ME69D) | JLC fits LCSC's C90053 anyway (660,229 on 2026-12-27). Alternate: Murata GRM188R61A106KE69D (LCSC C77044; Digi-Key showed 0): [Digi-Key](https://www.digikey.com/en/products/result?keywords=GRM188R61A106KE69D), [Mouser](https://www.mouser.com/c/?q=GRM188R61A106KE69D) |
| CPG151101S11-16 (Kailh MX hot-swap socket) | key board SW1-SW68 (Digi-Key unverified) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=CPG151101S11), [Mouser](https://www.mouser.com/c/?q=CPG151101S11), [LCSC](https://www.lcsc.com/search?q=CPG151101S11-16) | JLC fits LCSC's C41430893; for hand fitting, Adafruit 4958 (step 5) |

Two sourcing options below, US and China makers; the same files go to fabs elsewhere too (Aisler or Eurocircuits in Europe: pcb.md).

**A. Quotes.** US makers: 4-8x the price at qty 5, with no import duty for a US buyer. China makers: cheapest and quick, with import duty on arrival (in the US, and wherever else it applies).

| What | US makers | China makers |
|---|---|---|
| Rinc board, assembled | MacroFab (no minimum; its 10-day tier makes US bare boards), Sierra Circuits (made and assembled in CA), [Advanced Circuits](https://www.4pcb.com/)* (its 6 mil special is too coarse for our 5.9 mil: custom spec) | JLCPCB, [PCBWay](https://www.pcbway.com/orderonline.aspx)* |
| Key board + plate | same three | JLCPCB (mounts the LCSC sockets), PCBWay |

**B. Samples, case, charger.** US shops: quick to ship and easy returns within the US, a little dearer. China shops: cheap but slow, often 2-4 weeks.

| What | US shops | China shops |
|---|---|---|
| Switches | Keychron's US warehouse (Gateron), Keebio | [AliExpress](https://www.aliexpress.us/)* Gateron store; LCSC's generic C49234237 only through JLC assembly |
| Sockets | Adafruit 4958, also at Digi-Key and Mouser | LCSC C41430893 (with the JLC order) |
| Stabilizers | KeebsForAll kit $8.50, [Divinikey](https://divinikey.com/products/durock-plate-mount-stabilizers)* $1.75 each, Kinetic Labs | AliExpress Durock store |
| Caps | Keychron US warehouse, [Glorious ABS doubleshot](https://www.gloriousgaming.com/products/gmmk-keycaps)* | AliExpress |
| Case print | [Craftcloud](https://craftcloud3d.com/en/p/3d-printing-services) (choose a US printer), [Xometry](https://www.xometry.com/3d-printing-services), Protolabs (dearest) | [JLC3DP](https://jlc3dp.com/)* (cheapest, with duty and shipping) |
| Charger | Digi-Key Phihong (cULus) | none: we need a UL listing we can check |

**Can I buy just 1 board?** At JLC, the bare-board minimum is 5 and the assembly minimum is 2. MacroFab has no
minimum. Ask Sierra and the others. Setup costs dominate, so 1 costs nearly as much as 2. At JLC: 2 boards
~$170-230, 5 boards ~$230-330. At US makers: 1 board ~$500-1,000, 5 boards ~$1,000-2,000.
**Recommended: 2-3 boards.** The over-voltage tests can destroy a board, and a spare keeps the work going.

## Cost to you (est., 2026-12-27; per unit unless noted)

| Item | JLC-assembled (China) | US-assembled |
|---|---|---|
| Rinc board, qty 2 (one order) | ~$85-115 each, ~$170-230 the order | ~$350-600 each, ~$700-1,200 the order |
| Rinc board, qty 5 | ~$45-65 each, ~$230-330 the order | ~$200-400 each, ~$1,000-2,000 the order |
| Rinc board, qty 1,000 | ~$13-15 landed | ~$15-22 |
| Rinc board, qty 10,000 | ~$10-12 landed | ~$12-16 |
| Keyboard computer, qty 1-5 (printed case, retail parts) | ~$200-300 each | ~$500-850 each |
| Keyboard computer, qty 1,000, printed case | ~$85-105 | ~$100-125 |
| Keyboard computer, qty 1,000, moulded (mould amortized) | ~$70-100 (China steel mould $15-35k) | ~$80-110 (Protolabs aluminium $8-20k) |
| Keyboard computer, qty 10,000, moulded | ~$43-56 | ~$58-80 |
| Charger (separate) | ~$3-5 bulk | ~$9.90 at 1 (Phihong, Digi-Key) |

Main cost drivers:
- **JLC fees** (its price page today): setup $25.56 a side, stencil $8.21 a side, $1.53 a feeder (38 extended parts on the Rinc board, 14 on the key board), hand soldering $3.58 + $0.0164 a joint (51 through-hole pads), SMT $0.0016 a joint. fab.py's estimate (LCSC prices today): Rinc x5 ~$191 assembled (parts $88, fees $103), key board x5 ~$114, before bare boards.
- **Rinc board, qty 2-5**: bare boards ~$20-30, parts ~$12-18 a board (minimum buys), DHL ~$25, import duty (into the US ~25-55% of value: Section 301 + current IEEPA rates; elsewhere, the local rate): the biggest unknown at small runs.
- **Small runs at US makers**: setup, stencil and cut-tape parts dominate (ordering.md). At 1,000 pcb.md's $10-11 factory cost, plus $7-11 in the US; at 10,000 reels cut parts 15-25%.
- **Prototype keyboard**: Rinc ~$55, key board + plate ~$55-70, G Pro switches ~$20 (110 for $27-34), stabilizers $8.50, caps $24-34, printed case $30-80, cable + headers ~$4, screws/foam ~$8, shipping ~$10.
- **Keyboard at volume**: keyboard.md's $67 at 1,000 (Choc) minus $15-20 for MX (kbchoice) = ~$50; printed case $35-45 vs moulded $3.50; building in the US +$18-30 (ordering.md 6). Not included: FCC/CE testing, $5-15k once (~$5-15 a unit at 1,000).

## Waiting on

- **Rinc boards**: over-voltage tests (slow ramp: off at 5.49-5.73 V; 9-20 V stays off; a 20 V hot plug), bring-up,
  heat, the parts' real heights.
- **Samples**: keycap height, a 6.25u stabilizer in the 1.6 plate, socket grip, the LED's light through the caps.
- **Printed case + a board**: push and pull the microSD card, press POWER, plug every port.
- **Quotes**: replace every est. above; bulk quotes for switches, caps and the mould come at M3.
