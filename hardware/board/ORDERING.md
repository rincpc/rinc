# Ordering assembled Rinc boards

A step-by-step guide to ordering Rinc boards with the parts already soldered on, from several makers.
Written 2026-12-30. Makers change their websites often, so a button may have moved or been renamed:
each section links the maker's own help page, which is more up to date than this guide.

Contents:

- [Step 0: make the order files](#step-0-make-the-order-files)
- [Which maker?](#which-maker), [a first order to learn on](#a-first-order-to-learn-on) and [vias in pads](#before-you-order-vias-in-pads)
- [JLCPCB](#jlcpcb), [PCBWay](#pcbway), [MacroFab](#macrofab), [Aisler and Eurocircuits](#aisler-and-eurocircuits)
- [What to check in the parts preview](#what-to-check-in-the-parts-preview)
- [What can go wrong](#what-can-go-wrong)
- [The key board and plate](#the-key-board-and-plate)

Words used here:

- **Gerbers**: the drawings of the bare board (copper, holes, outline). One zip file.
- **BOM** (bill of materials): the list of parts.
- **CPL**, **centroid** or **pick-and-place** file: where each part goes on the board, and which way it turns.
- **Assembly**: the maker solders the parts on for you. **Turnkey**: the maker buys the parts too.

## Step 0: make the order files

The files come from the board design by a script, `hardware/board/fab.py`. You only need to do this once,
and again after anyone changes the board.

1. Install **KiCad 10** from [kicad.org/download](https://www.kicad.org/download/). Keep the default install options.
   On Linux, use your distribution's package or KiCad's own (PPA) package, not the Flatpak: the script needs
   KiCad's Python module.
2. Get the Rinc files: on [github.com/rincpc/rinc](https://github.com/rincpc/rinc), click **Code**, then
   **Download ZIP**, and unzip it. (Or `git clone https://github.com/rincpc/rinc.git`.)
3. Open a terminal in the `rinc` folder (Windows: right-click the folder, **Open in Terminal**).
4. Run the command for your computer. It takes about a minute.

   Windows:

   ```
   "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/board/fab.py
   ```

   macOS:

   ```
   /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/board/fab.py
   ```

   Linux:

   ```
   python3 hardware/board/fab.py
   ```

5. Look for the new files in `hardware/board/out/fab/` (the Rinc board) and `hardware/keyboard/out/fab/`
   (the key board and its plate).
6. Check they are fresh: open `hardware/board/out/fab/rinc-summary.txt`. Its second line says when the files
   were made and when the board was last saved. If the board is newer, run step 4 again.
7. For JLCPCB, check its placement file: run step 4's command with `hardware/board/jlccheck.py` in place of
   `hardware/board/fab.py` (it needs the internet once). Its last line should say `0 wrong`.

The files in `hardware/board/out/fab/`:

| File | What it is | Upload it to |
|---|---|---|
| `rinc-gerbers.zip` | the bare board | every maker |
| `rinc-bom-jlc.csv` | the parts list, with LCSC part numbers | JLCPCB |
| `rinc-cpl-jlc.csv` | the parts' places, turned for JLCPCB's parts library | JLCPCB |
| `rinc-bom.csv` | the parts list in PCBWay's template (maker, part number, package, SMD or THT) | PCBWay, Eurocircuits, any turnkey maker |
| `rinc-cpl.csv` | the parts' places, as drawn in KiCad (no JLCPCB turns), in mm | PCBWay, Eurocircuits, any other maker |
| `rinc.XYRS` | parts' places and parts in one file, MacroFab's format | MacroFab |
| `rinc-macrofab-bom.xlsx` | the parts list as MacroFab's template (it takes BOMs only as .xlsx) | MacroFab |
| `rinc-bom-us.csv` | the parts list with Digi-Key links | buying parts yourself |
| `rinc-summary.txt` | the board options to pick and the parts to check | you: read it |

Never mix the JLCPCB files with the other makers' files: the two placement files turn some parts differently.

## Which maker?

Any maker that does 4-layer boards with assembly can build it. Some of them:

| Maker | Based in | Good for | Parts |
|---|---|---|---|
| [JLCPCB](https://jlcpcb.com/) | China | cheapest small runs; online price at once; the board was drawn to its rules | its own stock (LCSC); we give LCSC numbers |
| [PCBWay](https://www.pcbway.com/) | China | a second quote; a person reviews every order | buys them for you (turnkey) |
| [MacroFab](https://macrofab.com/) | US | no minimum order; online price | buys them for you |
| [Aisler](https://aisler.net/) | Germany | bare boards; assembly with parts it matches | buys them for you |
| [Eurocircuits](https://www.eurocircuits.com/) | Belgium | bare boards and assembly, online | buys them for you |

[plans/ordering.md](../../plans/ordering.md) lists more makers in several regions.

## A first order to learn on

A cheap, low-risk first order:

- **Assemble 5 boards, or at least 2** (JLCPCB's minimum is 2 assembled out of 5 bare boards). The setup fees are per
  order, so 5 cost little more than 2: seen at JLCPCB on 2026-12-30, assembly was **$170 for 2 (about $85 a board)
  and $215 for 5 (about $43 a board)**. Spares matter: some bring-up tests (over-voltage on the USB-C input) can
  destroy a board, and a spare keeps the work going.
- **Standard board options** (below), green solder mask, a flat surface finish (OSP or ENIG: see
  [Surface finish](#surface-finish-osp-hasl-or-enig)).
- **Every part on the top side**: the Rinc board has none underneath.
- Let the maker **check the placement** before building (JLCPCB: "Confirm Parts Placement: Yes").

Seen at JLCPCB on 2026-12-30 (examples; the quote page gives today's price): the 5 bare boards **$33.50** (OSP a little
less), assembly **$170 for 2 or $215 for 5** (parts and fees), plus shipping and any import duty or tax where you live.

JLCPCB's own example ([its blog](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype), quoted 2026-10-09):
a 4-layer 140 x 75 mm board with 75 BOM lines cost $280.97 for 2 assembled, before shipping. A maker that buys
the parts for you (MacroFab and others) usually costs several times more for 2 boards (plans/next.md has estimates).

### Before you order: vias in pads

Besides the chips' big centre pads, 4 vias still touch or sit in small pads: C14 and R18 (0402), U4 pin 35 and
U12 pin 2 (QFN pins). `viacheck.py` lists them
(KiCad's Python, as fab.py; it exits 1 while any is left). Those vias must be **filled and capped**
(JLCPCB: "Epoxy Filled & Capped"); open or tented vias there would drain the solder from the joints. On 2026-12-30
JLCPCB showed "Epoxy Filled & Capped is temporarily unavailable for 2- and 4-layer FR4 PCBs". Until it is back:

- wait for it, or
- pick "Copper paste Filled & Capped" if the page offers it for 4 layers (dearer), or
- order from a maker that fills vias on 4-layer boards (PCBWay and others: ask for "via in pad, resin filled and
  capped").

JLCPCB fills vias free on 6 layers or more, but this board is drawn for 4.

Don't order with "Tented" or "Untented" (No) via covering.

## JLCPCB

JLCPCB's own guide: [How do I place a PCBA order?](https://jlcpcb.com/help/article/how-do-i-place-a-pcba-order).
Fees: [its price guide](https://jlcpcb.com/help/article/pcb-assembly-price). Limits:
[assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities).

The labels and pages below are as JLCPCB showed them on 2026-12-30. Its pages change: if a label differs, look for
the nearest match, and read the notes under each step.

### Page 1: the board's options and assembly

1. Go to [jlcpcb.com/quote](https://jlcpcb.com/quote) and sign in.
2. Click **Add gerber file** and pick `hardware/board/out/fab/rinc-gerbers.zip`.
3. Wait for the picture of the board (bare: the parts come later). Check the size it read: **137.5 x 40 mm**.
4. Base Material: **FR-4**. Layers: **4**. PCB Qty: **5**. Product Type: **Industrial/Consumer electronics**.
5. PCB Thickness: **1.6 mm**. PCB Color: **Green** (the cheapest; other colours may rule out Economic assembly).
6. Surface Finish: **OSP** (the cheapest flat finish) or **ENIG** (flat, keeps longer). Not HASL:
   see [Surface finish](#surface-finish-osp-hasl-or-enig).
7. **Specify Stackup**: **Yes**, and pick **JLC04161H-7628**. The HDMI pairs' widths were drawn for its layer
   thicknesses.
8. **Impedance Control**: **No**. It asks JLCPCB to hold given impedances, which we don't need: on JLC04161H-7628 the
   HDMI pairs come out at about 108-112 ohms, within the 100 ohms +-15 % HDMI allows. (If the page only offers the
   stackup under Impedance Control, pick Yes there and choose JLC04161H-7628.)
9. Via Covering: **Epoxy Filled & Capped** (see [vias in pads](#before-you-order-vias-in-pads); if it's unavailable,
   don't order yet).
10. Leave every other board option as it is.
11. Scroll down to **PCB Assembly** and switch it **on**.
12. PCBA Type: pick **Economic**, note the price, then **Standard**, and keep the cheaper. If Economic can't be
    picked, use Standard.
13. Assembly Side: **Top Side**. PCBA Qty: **5** (or 2: see [a first order](#a-first-order-to-learn-on)).
14. Tooling holes, if asked: **Added by JLCPCB**.
15. **Depanel boards & edge rail before delivery**: **Yes**. The board is narrow, so JLCPCB may add break-off strips
    (edge rails) along its edges to hold it in the machines; Yes means they snap or cut them off before shipping, for a
    small fee. With No, the boards come in the frame and you snap the rails off yourself.
16. Confirm Parts Placement, if shown: **Yes** (a small fee; JLCPCB's engineers check each part's position and send it to you
    to approve before building).
17. In the remark box, paste:
    `Please use a 0.12 mm stencil (fine-pitch microSD J7 and 0.4 mm QFN U1). J5, J6, J9, J10 (USB-A) are through-hole; J1 (USB-C) and J3 (HDMI) have through-hole shell legs: please solder them. Connectors J1 J3 J5 J6 J8 J9 J10 overhang the top edge by up to 3 mm: no rail or V-cut along that edge.`
18. Click **Next**.

### Page 2: the board review

19. JLCPCB shows the top and the bottom of the bare board. The bottom's text reads backwards: that's normal, you are
    looking at it through the board. Click **Next**.

### Page 3: the parts list (BOM)

20. Click **Add BOM File** and pick `rinc-bom-jlc.csv`. Click **Add CPL File** and pick `rinc-cpl-jlc.csv`.
21. Click **Process BOM & CPL**. The parts table appears: every row should have a part, with a tick in its box.
22. **J2 isn't there, on purpose** (a test header, not fitted). Nothing to do.
23. A row that says **Shortfall** (not enough stock; on 2026-12-30 X1, the crystal, showed "5 shortfall") or
    **No Parts Selected**:
    - X1: keep the ABM8-272-T3 (Raspberry Pi's tested crystal) and **pre-order** it: JLCPCB listed it as available
      to pre-order (7400 on 2026-12-30). Open **Parts Manager**, **Order Parts**, search `C20625731`, order 5 or
      more, pay; then come back and tick it. JLCPCB confirms the price within 48 hours
      ([its guide](https://jlcpcb.com/help/article/what-is-jlcpcb-parts-pre-order-service)). Or use **Global
      Sourcing** ([its guide](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service)) to buy
      it from another distributor. Don't swap in another crystal: see the note in `rinc-bom-us.csv`.
    - Any other part: click the magnifier (**Search**) on that row, search the same part number or the alternate in
      the "Alternate / notes" column of `rinc-bom-us.csv`, check its package and values match, and tick it. Or
      pre-order the part as above.
    - Never leave a part unticked unless you will solder it yourself.
24. Click **Next**.

### Page 4: the parts' places

25. The board appears with every part on it. Check each part in
    [What to check in the parts preview](#what-to-check-in-the-parts-preview).
26. If a part is turned the wrong way, click it, rotate it in 90-degree steps until it matches, and click **Save**.
    (With Confirm Parts Placement on, JLCPCB's engineers check this too.)
27. Click **Next**.

### Page 5: pay

28. Pick a product description (what the boards are for, for customs). Click **Save to Cart**.
29. Open the cart and check the items: bare boards (5) and assembly. **Until you pay, you can still change a cart
    item**: open it and edit, or delete it and quote again.
30. Click **Secure Checkout**, enter your address, pick a shipping method (some include import duty and tax: it says
    so), and pay.
31. Watch your email and **Order History**. JLCPCB will ask you to approve the parts placement (step 16).

**Changing an order after paying.** Ask JLCPCB's support (live chat or the order page) at once. Before production
starts, support can open **Replace File** on the order page: you upload new Gerber, BOM or CPL files, the old order
is cancelled and refunded in full, and you pay the new price
([its guide](https://jlcpcb.com/help/article/pcba-order-file-replacement-service-guide)). Once board production has
started, an assembly order can't be cancelled
([its terms](https://jlcpcb.com/help/article/Terms-and-Conditions-of-JLCPCB-Assembly-Service)).

### Surface finish: OSP, HASL or ENIG

- **HASL** (solder-dipped): cheap, but the pads come out domed and uneven. Poor for the 0.4 mm-pitch main chip (U1)
  and the 0.5 mm QFNs. Don't.
- **OSP** (a thin organic coat on bare copper): flat and the cheapest. Fine when the boards are assembled at once, as
  here; it keeps for months, not years, and allows a couple of soldering passes.
- **ENIG** (nickel and a flash of gold): flat, keeps for years, best for later hand rework. A few dollars more.

Either OSP or ENIG works for this order.

## PCBWay

PCBWay's own guides: [How to place an assembly order](https://www.pcbway.com/blog/News/How_to_Place_a_PCB_Assembly_Order_at_PCBWay_PCBWay_Website_Exploration_02_021f07fa.html)
and [file requirements](https://www.pcbway.com/assembly-file-requirements.html). A person checks every order and
sends a final price, usually within a day or two.

1. Go to [PCBWay's assembly quote](https://www.pcbway.com/quotesmt.aspx) and sign in.
2. Pick **Turnkey** (PCBWay buys the parts).
3. Board type: **single pieces**.
4. Assembly side: **top side**.
5. Quantity: **5** (or 2).
6. Number of unique parts: **61**. SMD parts: **120**. Through-hole parts: **4** (or leave these counts blank).
7. Enter the bare board: 4 layers, 137.5 x 40 mm, 1.6 mm, qty 5, green, OSP or ENIG (not HASL: 0.4 mm-pitch
   QFN), vias resin filled and capped (via in pad: small pads have vias), no impedance control needed.
8. In the notes, paste:
   `100 ohm differential pairs (HDMI); the widths were drawn for JLC's JLC04161H-7628 stackup, please adjust to yours. J5, J6, J9, J10 are through-hole; J1 and J3 have through-hole shell legs. Please use a 0.12 mm stencil. Rotations in the centroid file are KiCad's (IPC zero, counter-clockwise, seen from the top).`
9. Click **Calculate**, then add it to the cart (the price shown leaves out parts).
10. Upload `rinc-gerbers.zip`, `rinc-bom.csv` (the BOM) and `rinc-cpl.csv` (the centroid file).
11. Submit it for review.
12. Answer PCBWay's questions by email, if any.
13. Check the final quote, then pay.

### After you submit: how to tell it will work

The site shows little while a person reviews the order, so it can look as if nothing is happening. What to expect:

- **The review.** The order sits in your order list (**My Orders**) as under review, usually for a working day or
  two (longer over Chinese holidays). Nothing is made or charged yet. The price shown so far leaves out the parts.
- **Questions by email.** If the engineers find something to ask, the order shows **Engineering Question** and
  PCBWay emails you (check the spam folder too). Answer by replying to the email or in the order's messages. Common
  questions: a part is out of stock or obsolete and they offer a substitute (check its value, package and voltage
  against `rinc-bom-us.csv`, or pick another yourself); which way a part turns or where pin 1 is (answer from the
  board: the rotations are KiCad's, seen from the top); a BOM line they can't match (give the part number from
  `rinc-bom.csv`); the via-in-pad filling, the stackup or the HDMI pairs' impedance. No email is good news: the
  files were clear.
- **The final quote.** When the review is done, the full price (board, parts, assembly) shows in the shopping cart,
  and your sales contact emails the quotation with the **quoted BOM**: a spreadsheet of each line, the part they will
  buy and its price.
- **What to check before paying:**
  - every BOM line is in the quoted BOM, priced, with the same part number (or a substitute you agreed to);
  - nothing is marked "customer supplied" or "not placed" except J2 (it is not fitted);
  - the board options are still yours: 4 layers, 1.6 mm, OSP or ENIG, vias filled and capped, the quantities;
  - the totals: parts, assembly, board and shipping.
- **Pay.** Production starts after payment. PCBWay may still email a question during the build; the order page
  shows each step until it ships.

If the quote or the answers seem wrong, ask before paying: an order can be changed freely until then.

## MacroFab

MacroFab's help: ["MacroFab Required Design Files"](https://help.macrofab.com/knowledge/macrofab-required-design-files)
and ["How do I import my Bill of Materials"](https://help.macrofab.com/knowledge/how-do-i-import-my-bill-of-materials)
(seen 2026-12-30). MacroFab takes the parts list only as an `.xlsx` spreadsheet, and reads every line of a `.XYRS`
file that does not start with `#` as a part; `fab.py` writes both that way, and
`hardware/board/fabcheck.py` (any Python) checks them as MacroFab reads them.

1. Make an account at [macrofab.com](https://macrofab.com/) and start a new PCB.
2. Upload `rinc-gerbers.zip`.
3. If it asks which layer a file is (our names are KiCad's, not MacroFab's): `F_Cu.gtl` top copper, `In1_Cu.g1`
   inner layer 2, `In2_Cu.g2` inner layer 3, `B_Cu.gbl` bottom copper, `.gto`/`.gbo` silkscreen, `.gts`/`.gbs`
   solder mask, `.gtp`/`.gbp` paste, `Edge_Cuts.gm1` the board outline, `PTH.drl` and `NPTH.drl` the drills. The
   `-job.gbrjob` file is not a layer: leave it out or ignore it.
4. **Through-hole layers.** For each drill file MacroFab asks what its holes are and which copper layers they span
   (the default reads like "top foil to bottom foil"). A plated through-hole goes through the whole board and joins
   every copper layer, so for this 4-layer board:
   - `rinc-board-PTH.drl`: plated, through-hole, **top to bottom** (layer 1 to layer 4): the default is right;
   - `rinc-board-NPTH.drl`: non-plated, through-hole, top to bottom (the mounting holes and the parts' pegs).

   The board has no blind or buried vias, so never pick a span that stops at an inner layer.
5. Upload `rinc.XYRS` (the parts' places, in mils from the board's bottom-left corner).
6. Upload `rinc-macrofab-bom.xlsx` (columns Designator, Value, Package, Populate, MPN, as MacroFab's template;
   Populate 0 is do not fit: J2). Open the **Bill of Materials** tab: when it asks whether the columns look right,
   say Yes. MacroFab matches each MPN to a part it can buy: check every line found a part.
7. Look at the board view: each part should sit on its pads. If they are all shifted the same way, ask support.
8. In **PCB Specifications**: 4 layers, 1.6 mm, OSP or ENIG. The vias in pads (see
   [vias in pads](#before-you-order-vias-in-pads)) must be filled and capped: they are in `rinc-board-PTH.drl` with
   the other holes, so ask support (support@macrofab.com) to fill and cap the vias (the holes under 0.5 mm).
9. Pick quantity **5** (or 2), check the online quote and order.

(MacroFab also reads KiCad's own `.kicad_pcb` file; it says it supports KiCad 8, so try that only if the files
above fail.)

## Aisler and Eurocircuits

- **Aisler** ([help](https://community.aisler.net/t/kicad/88)): upload `rinc-gerbers.zip` for bare boards. For
  assembly, Aisler matches parts by the part numbers in the design file, which our board doesn't carry; match them
  in its parts step from `rinc-bom.csv`, or ask its support.
- **Eurocircuits** ([input data](https://www.eurocircuits.com/input-data-requirements)): upload `rinc-gerbers.zip`,
  then in its assembly tool load `rinc-bom.csv` and `rinc-cpl.csv` and say which column is which.

## What to check in the parts preview

Every maker shows the parts on the board before building. Look at these (they are also in `rinc-summary.txt`).
For a chip, the dot or bevel for pin 1 on the part must sit on the pin-1 mark printed on the board. For a diode,
the band on the part must sit on the band printed on the board.

| Part | What it is | What to check |
|---|---|---|
| U1 | the main chip (QFN-60) | pin 1 on the mark; centred on its square pad |
| U4 | the USB hub (QFN-36) | pin 1 on the mark |
| U12 | the sound chip (QFN-32) | pin 1 on the mark |
| Q2 | a SOIC-8 switch | pin 1 on the mark (JLCPCB file: turned +270) |
| D1, Q1, Q3, U14 | SOT-23 (3 legs) | the single leg on the single pad (JLCPCB file: turned -90) |
| U5, U6, U13 | SOT-23-5 | as above |
| U7-U11 | SOT-23-6 | as above |
| U2 | SOT-89-5 regulator | its big tab on the big pad (JLCPCB file: turned 180) |
| RN1-RN3 | resistor arrays | lined up with their 8 pads (JLCPCB file: turned +90) |
| D1-D4 | diodes (D2 is the LED) | band or cathode on the marked side |
| J5, J6, J9, J10 | USB-A sockets | each opening at the top edge, facing out (JLCPCB file: turned 180 from KiCad's) |
| J1 | USB-C | there at all (it was missing from one preview); opening at the top edge, its legs in their 4 holes |
| J3 | HDMI | opening at the top edge |
| J8 | headphone jack | opening at the top edge, not pointing into the board (JLCPCB file: turned 270) |
| J7 | microSD | its pins on the pads, the card slot toward the right-hand end |
| J4 | SWD (3-pin) | on its pads |
| SW1, SW2 | side-push buttons | the button's plunger facing the nearest edge (SW1 top, SW2 right) |
| X1, Y2 | crystals | on their 4 pads |

The JLCPCB file already turns and shifts parts to JLCPCB's library (`rinc-summary.txt` lists them); the other makers'
file has none, because they work from KiCad's directions.

**If a part is missing from JLCPCB's preview** (J1 was, once): go back to the parts page and check its row is ticked
and has a part (J1: C3020560, USB4105-GF-A). If it is ticked and still not drawn, carry on and say so in the remark
box ("J1 C3020560 not shown in the preview; please place it as the CPL"); with Confirm Parts Placement on, JLCPCB's
engineers place and show it to you before building.

## What can go wrong

- **A part is out of stock** (JLCPCB: "Shortfall"). Pre-order it or use global sourcing (page 3 above), or pick the
  alternate from `rinc-bom-us.csv` with the magnifier. Never leave a part unticked unless you will solder it yourself.
- **A part is turned the wrong way.** The most common mistake. Check the table above in the preview, every time.
- **Extended-part fees.** At JLCPCB, "basic" parts cost nothing to load and "extended" parts cost a loading fee
  each (Standard $1.53, Economic $3.07; "preferred extended" free in Economic, 2026-12-30). The Rinc board has
  about 38 extended parts, so this is much of the fee.
- **Through-hole parts.** The four USB-A sockets and the USB-C and HDMI shell legs are soldered by hand, which costs
  a little per joint and may add a day. If the maker can't, solder them yourself (32 joints).
- **The maker emails a question.** Reply on the order page soon: the order waits until you answer.
- **Economic can't be picked.** Some board options need Standard. That's fine: it costs more in setup.
- **The boards come in a frame (edge rails).** Snap them off along the marked line, or ask the maker to remove them
  (JLCPCB: "Depanel boards & edge rail before delivery: Yes", a small fee).
- **Import duty and tax.** They depend on where you live. Check before paying; some shipping methods include them.

## The key board and plate

The key board (the keyboard's switches, LEDs and sockets) orders the same way, from `hardware/keyboard/out/fab/`.
Read `keyboard-summary.txt` first. Differences from the Rinc board:

1. Gerbers: `keyboard-gerbers.zip`. Check the size: about **314.4 x 105.6 mm**.
2. Layers: **2**. No impedance control, no via filling. HASL lead-free.
3. Assembly side: **Bottom Side**. Every part is underneath, the hot-swap sockets too (they sit under the switches).
4. PCBA Qty: **2** of 5.
5. JLCPCB: `keyboard-bom-jlc.csv` and `keyboard-cpl-jlc.csv`. Other makers: `keyboard-bom.csv` and
   `keyboard-cpl.csv` (MacroFab: `keyboard.XYRS` and `keyboard-macrofab-bom.xlsx`).
6. In the preview, check **SW1**'s socket turn first: all 68 sockets are alike, so one fix fixes all. Then the
   reverse-mount LEDs (LED1-LED68, LED101-LED103: the lens faces up through the board's cut-out), D1-D68 polarity,
   U1-U3 pin 1, R101-R104.
7. J2 (the header) is soldered by hand (10 joints).

The **plate** (`plate-gerbers.zip`) is a bare board with no parts: 2 layers, FR-4, 1.6 mm, qty 5, assembly off.
