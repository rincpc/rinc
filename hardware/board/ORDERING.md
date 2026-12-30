# Ordering assembled Rinc boards

A step-by-step guide to ordering Rinc boards with the parts already soldered on, from several makers.
Written 2026-12-30. Makers change their websites often, so a button may have moved or been renamed:
each section links the maker's own help page, which is more up to date than this guide.

Contents:

- [Step 0: make the order files](#step-0-make-the-order-files)
- [Which maker?](#which-maker) and [a first order to learn on](#a-first-order-to-learn-on)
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

The files in `hardware/board/out/fab/`:

| File | What it is | Upload it to |
|---|---|---|
| `rinc-gerbers.zip` | the bare board | every maker |
| `rinc-bom-jlc.csv` | the parts list, with LCSC part numbers | JLCPCB |
| `rinc-cpl-jlc.csv` | the parts' places, turned for JLCPCB's parts library | JLCPCB |
| `rinc-bom.csv` | the parts list in PCBWay's template (maker, part number, package, SMD or THT) | PCBWay, MacroFab, Eurocircuits, any turnkey maker |
| `rinc-cpl.csv` | the parts' places, as drawn in KiCad (no JLCPCB turns), in mm | PCBWay, Eurocircuits, any other maker |
| `rinc.XYRS` | parts' places and parts in one file, MacroFab's format | MacroFab |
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

- **2 assembled boards out of 5 bare boards** at a low-cost maker (JLCPCB's minimum is 2 assembled; you get 3 spare
  bare boards).
- **Standard board options** (below), green solder mask, HASL lead-free finish (cheaper than ENIG).
- **Every part on the top side**: the Rinc board has none underneath.
- Let the maker **check the placement** before building (JLCPCB: "Confirm Parts Placement: Yes").

Why 2: the first boards are for testing, and some tests (over-voltage) can damage a board. A second board keeps
the work going. One board costs nearly as much as two, because the setup fees are per order.

Typical cost at JLCPCB for 2 assembled of 5, from its price page on 2026-12-30 (est.; the quote page gives the real
price):

| Item | About |
|---|---|
| 5 bare 4-layer boards with impedance control and filled vias | $20-70 |
| Assembly fees (setup, stencil, loading each "extended" part, hand-soldering the through-hole parts) | $20-130 |
| Parts for 2 boards (some parts have minimum quantities) | $40-60 |
| Shipping | $15-40 |
| **Total** | **~$100-300**, plus any import duty or tax where you live |

JLCPCB's own example ([its blog](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype), quoted 2026-10-09):
a 4-layer 140 x 75 mm board with 75 BOM lines cost $280.97 for 2 assembled, before shipping. A maker that buys
the parts for you (MacroFab and others) usually costs several times more for 2 boards (plans/next.md has estimates).

## JLCPCB

JLCPCB's own guide: [How do I place a PCBA order?](https://jlcpcb.com/help/article/how-do-i-place-a-pcba-order).
Fees: [its price guide](https://jlcpcb.com/help/article/pcb-assembly-price). Limits:
[assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities).

**Why you see a board with no parts:** after you upload the Gerbers, the picture shows only the bare board.
The parts appear later, after you switch on PCB Assembly and upload the BOM and CPL (step C below). That's
normal.

### A. The bare board

1. Go to [jlcpcb.com/quote](https://jlcpcb.com/quote) and sign in.
2. Click **Add gerber file** and pick `hardware/board/out/fab/rinc-gerbers.zip`.
3. Wait for the picture of the board. Check the size it read: **137.5 x 40 mm**.
4. Base Material: **FR-4**.
5. Layers: **4**.
6. PCB Qty: **5**.
7. Product Type: **Industrial/Consumer electronics**.
8. PCB Thickness: **1.6 mm**.
9. PCB Color: **Green** (the cheapest; other colours may rule out Economic assembly).
10. Surface Finish: **HASL lead-free** (cheaper) or **ENIG** (flatter pads for the small chips; better).
11. Impedance Control: **Yes**, and pick the layer stackup **JLC04161H-7628** (the HDMI pairs are drawn for it).
12. Via Covering: **Epoxy Filled & Capped** (U1, U4 and U12 have vias in their pads).
13. Leave every other option as it is.

### B. Switch on assembly

14. Scroll down to **PCB Assembly** and switch it **on**.
15. PCBA Type: pick **Economic**, note the price on the right, then pick **Standard** and note that price.
    Keep the cheaper one. If Economic can't be picked, use Standard. (Economic: one side only, up to 50 boards,
    fewer board options. Standard: a narrow board like this one may get rails added round it, which you snap off later.)
16. Assembly Side: **Top Side**.
17. PCBA Qty: **2**.
18. Tooling holes: **Added by JLCPCB**.
19. If it asks about edge rails or fiducials: **Added by JLCPCB**.
20. Confirm Parts Placement: **Yes** (a small fee; JLCPCB's engineers check each part's position and send it to you
    to approve before building).
21. In the remark box (under **Advanced options**, or "Remark"), paste:
    `Please use a 0.12 mm stencil (fine-pitch microSD J7). J5, J6, J9, J10 (USB-A) are through-hole; J1 (USB-C) and J3 (HDMI) have through-hole shell legs: please solder them.`
22. Click **Confirm** (or **Next**).
23. Look at the top and bottom of the board. Click **Next**.

### C. Upload the parts list and places

This is the page you were looking for: it comes after the board review, not on the first page.

24. Click **Add BOM File** and pick `rinc-bom-jlc.csv`.
25. Click **Add CPL File** and pick `rinc-cpl-jlc.csv`.
26. Click **Process BOM & CPL**.
27. The parts table appears. Every row should have a part with a tick in its box.
28. If a row says **No Parts Selected**, **Shortfall** or out of stock: click the magnifier (**Search**) on that row
    and pick the same part, or the alternate named in the "Alternate / notes" column of `rinc-bom-us.csv`. Tick it.
29. Leave **J2** off: it isn't in the file on purpose (a test header, not fitted).
30. Click **Next**.

### D. Check the parts' places

31. The board appears with every part on it. Check each part in
    [What to check in the parts preview](#what-to-check-in-the-parts-preview).
32. If a part is turned the wrong way, open the placement editor on this page, click the part, rotate it in
    90-degree steps until it matches, and click **Save**. (With Confirm Parts Placement on, JLCPCB's engineers
    check this too.)
33. Click **Next**.

### E. Pay

34. On the **Quote & Order** page, pick a product description (what the boards are for, for customs).
35. Click **Save to Cart**.
36. Open the cart and check the items: bare board (5) and assembly (2).
37. Click **Secure Checkout**.
38. Enter your address.
39. Pick a shipping method. Some include import duty and tax (it says so); otherwise the courier may ask you to
    pay them on delivery.
40. Pay (card, PayPal or bank transfer).
41. Watch your email and the order page (under **Account**, **Order History**). JLCPCB will ask you to approve the
    parts placement (step 20): look again at the parts listed below, then approve.

## PCBWay

PCBWay's own guides: [How to place an assembly order](https://www.pcbway.com/blog/News/How_to_Place_a_PCB_Assembly_Order_at_PCBWay_PCBWay_Website_Exploration_02_021f07fa.html)
and [file requirements](https://www.pcbway.com/assembly-file-requirements.html). A person checks every order and
sends a final price, usually within a day or two.

1. Go to [PCBWay's assembly quote](https://www.pcbway.com/quotesmt.aspx) and sign in.
2. Pick **Turnkey** (PCBWay buys the parts).
3. Board type: **single pieces**.
4. Assembly side: **top side**.
5. Quantity: **2**.
6. Number of unique parts: **61**. SMD parts: **120**. Through-hole parts: **4** (or leave these counts blank).
7. Enter the bare board: 4 layers, 137.5 x 40 mm, 1.6 mm, qty 5, green, HASL lead-free or ENIG, impedance
   control, vias filled and capped (in pad).
8. In the notes, paste:
   `100 ohm differential pairs (HDMI); the widths were drawn for JLC's JLC04161H-7628 stackup, please adjust to yours. J5, J6, J9, J10 are through-hole; J1 and J3 have through-hole shell legs. Please use a 0.12 mm stencil. Rotations in the centroid file are KiCad's (IPC zero, counter-clockwise, seen from the top).`
9. Click **Calculate**, then add it to the cart (the price shown leaves out parts).
10. Upload `rinc-gerbers.zip`, `rinc-bom.csv` (the BOM) and `rinc-cpl.csv` (the centroid file).
11. Submit it for review.
12. Answer PCBWay's questions by email, if any.
13. Check the final quote, then pay.

## MacroFab

MacroFab's help: [support.macrofab.com](https://support.macrofab.com/) ("What files are required"). Its pages need a
browser; the file format here comes from its help (seen 2026-12-30).

1. Make an account at [macrofab.com](https://macrofab.com/) and start a new PCB.
2. Upload `rinc-gerbers.zip`.
3. Upload `rinc.XYRS` (the parts' places, in mils from the board's bottom-left corner).
4. Upload `rinc-bom.csv`. If it asks which column is which: Designator, Manufacturer, Mfg Part #.
5. Look at the board view: each part should sit on its pads. If they are all shifted the same way, ask support.
6. Pick quantity **2** and the board options (4 layers, 1.6 mm, impedance control).
7. Check the online quote and order.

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
| J1, J3, J7, J8 | USB-C, HDMI, microSD, audio jack | centred, the opening at the board edge |
| SW1, SW2 | buttons | on their 4 pads |

The JLCPCB file already includes the usual turns for its library (`rinc-summary.txt` lists them); the other makers'
file has none, because they work from KiCad's directions.

## What can go wrong

- **A part is out of stock.** Pick the alternate from `rinc-bom-us.csv`, wait for stock, or let the maker order it
  (JLCPCB: pre-order or global sourcing; building waits until it arrives). Never leave a part unticked unless you
  will solder it yourself.
- **A part is turned the wrong way.** The most common mistake. Check the table above in the preview, every time.
- **Extended-part fees.** At JLCPCB, "basic" parts cost nothing to load and "extended" parts cost a loading fee
  each (Standard $1.53, Economic $3.07; "preferred extended" free in Economic, 2026-12-30). The Rinc board has
  about 38 extended parts, so this is much of the fee.
- **Through-hole parts.** The four USB-A sockets and the USB-C and HDMI shell legs are soldered by hand, which costs
  a little per joint and may add a day. If the maker can't, solder them yourself (32 joints).
- **The maker emails a question.** Reply on the order page soon: the order waits until you answer.
- **Economic can't be picked.** Some board options need Standard. That's fine: it costs more in setup.
- **The boards come in a frame (edge rails).** Snap them off along the marked line, or ask the maker to remove them
  (a fee).
- **Import duty and tax.** They depend on where you live. Check before paying; some shipping methods include them.

## The key board and plate

The key board (the keyboard's switches, LEDs and sockets) orders the same way, from `hardware/keyboard/out/fab/`.
Read `keyboard-summary.txt` first. Differences from the Rinc board:

1. Gerbers: `keyboard-gerbers.zip`. Check the size: about **314.4 x 105.6 mm**.
2. Layers: **2**. No impedance control, no via filling. HASL lead-free.
3. Assembly side: **Bottom Side**. Every part is underneath, the hot-swap sockets too (they sit under the switches).
4. PCBA Qty: **2** of 5.
5. JLCPCB: `keyboard-bom-jlc.csv` and `keyboard-cpl-jlc.csv`. Other makers: `keyboard-bom.csv` and
   `keyboard-cpl.csv` (MacroFab: `keyboard.XYRS`).
6. In the preview, check **SW1**'s socket turn first: all 68 sockets are alike, so one fix fixes all. Then the
   reverse-mount LEDs (LED1-LED68, LED101-LED103: the lens faces up through the board's cut-out), D1-D68 polarity,
   U1-U3 pin 1, R101-R104.
7. J2 (the header) is soldered by hand (10 joints).

The **plate** (`plate-gerbers.zip`) is a bare board with no parts: 2 layers, FR-4, 1.6 mm, qty 5, assembly off.
