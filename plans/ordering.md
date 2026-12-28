# Ordering: where to buy and build

Rinc can be built from makers and distributors in China, the US and elsewhere: every part is stocked at
distributors in several regions (Digi-Key, Mouser, LCSC and others). This page lists where to order
everything so far: built boards, parts, keyboard parts, cases, cables and chargers. Then it lists how to
cut costs and stay practical.

Rinc supports manufacture in any region where it's an option, with no region as the default: fabs,
assemblers and distributors in China, the US, Europe and elsewhere take the same files (pcb.md names
Aisler and Eurocircuits in Europe).

Every link was checked on 2026-12-27 (see "Link check" at the end). Prices marked **est.** are my
estimates, to be replaced by quotes. Sources: pcb.md, review.md (section 5), keyboard.md,
hardware/board/parts.csv and parts-links.md. Rinc, Rinc PC and Rinc Studio are trademarks of Context
Free LLC. This page, like the rest of Rinc, is CC0.

## 1. Boards: fabrication and assembly

### What our board asks of a fab

| Need | Rinc board (rev A) | Key board (planned) |
|---|---|---|
| Layers | 4, 1.6 mm | 2 |
| Size | 137.5 x 40 mm (8.5 sq in) | ~310 x 100 mm (~48 sq in) |
| Track / space | 0.15 / 0.15 mm (5.9 mil) | looser |
| Drill / via | 0.25 mm drill, 0.5 mm via | standard |
| Fine pitch | QFN-60 (RP2354A), QFN hub, DAC | SOIC/TSSOP logic |
| Impedance | 100 ohm pairs for HDMI (fab's stackup) | none |
| Through-hole | 4 USB-A, HDMI and USB-C shell legs | none (hot-swap sockets are SMT) |
| Other | vias in exposed pads (tented or filled); 0.12 mm stencil for the microSD | 68 reverse-mount LEDs |

### US fabs and assemblers

"US-made" below means the bare board is made in the US. Many US assemblers buy bare boards from Asia.

| Who | Where | Does | Bare boards made in US? | Fits our board? | Quote |
|---|---|---|---|---|---|
| [MacroFab](https://macrofab.com/) | Houston, TX | Turnkey assembly (SMT, through-hole, parts bought), 2-36 layers ([search snapshot of its capabilities](https://macrofab.com/pcba/capabilities); the page refuses scripts) | Only on its 10-day service; other tiers are "assembled in North American factories" (US or Mexico) ([its blog](https://macrofab.com/blog/macrofab-now-offers-10-day-prototyping)) | Yes (fine-pitch QFN, through-hole, impedance on request) | Upload Gerbers + BOM: itemized quote "in under 15 minutes", no minimums ([page](https://www.macrofab.com/lp/domestic-advantage)) |
| [Screaming Circuits](https://www.screamingcircuits.com/) + [ASC Sunstone](https://sunstone.com/pcb-assembly-services) | Canby, OR + Mulino, OR | Sunstone makes boards; Screaming assembles (turnkey, partial, or your parts) | Sunstone: domestic production in Mulino or Chicago, offshore also offered ([Circuits Assembly](https://circuitsassembly.com/ca/editorial/menu-features/40838-sunny-times-at-sunstone-circuits.html)): ask for domestic | Yes; Sunstone has an impedance calculator | Sunstone OneQuote with assembly added, or Screaming's online quote; custom quotes in 3 business days |
| [Advanced Circuits (4PCB)](https://www.4pcb.com/) | Aurora, CO | Boards; turnkey assembly in the same building | Yes: "100% US based", no board production sent to China ([2015 release](https://www.mynewsdesk.com/us/advanced-circuits/pressreleases/circuit-board-manufacturer-advanced-circuits-focuses-on-creating-american-jobs-1175745)) | 4-layer special is 6 mil track/space ([page](https://advancedpcb.com/en-us/66-each-special)): **our 0.15 mm is 5.9 mil**, so it needs their custom spec | Online instant quote (Gerbers) |
| [Sierra Circuits (ProtoExpress)](https://www.protoexpress.com/pcb-manufacturing-capabilities/) | Sunnyvale, CA | Boards and turnkey assembly | Yes: "PCBs manufactured and assembled in the United States" ([page](https://www.protoexpress.com/pcb-manufacturing-capabilities/)) | Yes: 1-30 layers, +-5% impedance; QFN 0.4 mm pitch to confirm | [Online quote](https://www.protoexpress.com/pcb/pcb-fab-and-assembly/) for rigid boards (Gerbers, BOM) |
| [Bay Area Circuits](https://bayareacircuits.com/) | Fremont, CA | Boards (own plant); assembly through "EMS partners" | Boards yes; assembly location not stated | Boards yes | InstantDFM: upload Gerbers |
| [OSH Park](https://docs.oshpark.com/services/four-layer) | US (Oregon) | Bare boards only | Yes: "manufactured in the United States" | Yes: 5/5 mil, 10 mil drill, 4 mil ring, FR408-HR | Upload Gerbers; fixed public price |
| [Digi-Key PCB Builder](https://www.digikey.com/en/resources/design-tools/pcb-builder) | (a broker) | Bare boards from Royal Circuits (Hollister, CA), Precision PCBs (Vista, CA), Advanced Circuits (Aurora, CO), or Seeed (Shenzhen) | Yes, if a US partner is picked | Check per partner | Bids from the partners |
| [Advanced Assembly](https://www.digikey.com/en/design-services-providers/advanced-assembly) | Aurora, CO | Quick-turn assembly (Royal Circuits' affiliate; [iConnect007](https://iconnect007.com/article/131856/summit-interconnect-acquires-royal-circuit-solutions-and-affiliates/131859/pcb)) | With Royal's boards | Likely; ask | Upload BOM + Gerbers |

**OSH Park's public prices** ([4-layer](https://docs.oshpark.com/services/four-layer),
[medium run](https://docs.oshpark.com/services/four-layer-medium-run)): $10 per sq in for 3 boards, so
**3 Rinc boards ~$85**; medium run $2 per sq in, 100 sq in minimum, multiples of 3, so **12 boards ~$205
(~$17 each)**. Its stackup (FR408-HR, 7.87 mil prepreg, Dk 3.61) differs from JLC's 7628 (Dk ~4.4): our
HDMI pairs would come out ~5-10% high (est.), inside HDMI's +-15%, but recompute the pair width first.
**Advanced Circuits' 4-layer special**: $66 a board, up to 30 sq in, at least 4 (so ~$264), 5 days
([page](https://advancedpcb.com/en-us/66-each-special)). Neither assembles.

### Rough prices for assembled Rinc boards (all **est.**, parts included)

| Run | JLC (pcb.md) | US turnkey (MacroFab, Screaming, Sierra, 4PCB) | Note |
|---|---|---|---|
| 5-10 boards | ~$30 a board (~$300 for 10) | **~$150-300 a board, $1,000-2,500 an order** | US setup, stencil, parts at cut-tape prices and minimum buys dominate |
| 100 | ~$15 | **~$21-30** | pcb.md had $21-25 for MacroFab-class |
| 1,000 | ~$10-11 | **~$15-20** | labour and boards cost ~2-3x China's; parts about the same |

Why: bare 4-layer boards cost ~2.5-3x in the US at 100 pieces ([AtlasPCB, 2026](https://www.atlaspcb.com/blog/china-vs-us-pcb-manufacturing-cost-comparison-2026),
a fab's own blog), narrowed by the 25% Section 301 tariff on Chinese PCBs and by shipping and customs.
For a US buyer, since 2025-08-29 every import pays duty and needs an entry, small parcels too (de minimis suspended:
[Federal Register 2025-16802](https://www.govinfo.gov/content/pkg/FR-2025-09-02/html/2025-16802.htm)).
Hackaday's 2025 test: JLC's $7.10 boards cost $48.08 landed; OSH Park's were $7.75 all in for a small
board ([Hackaday](https://hackaday.com/2025/07/06/does-made-in-america-make-sense-for-pcb-prototyping)).
For a US buyer, US fabs win only on small boards and small runs. Other regions have their own duties.

### The comparison

- [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) (Shenzhen): 4-layer 0.09/0.09 mm, 0.15 mm
  vias, impedance +-10%; PCBA with LCSC parts; our layout was drawn to its rules. Cheapest by far.
- [PCBWay](https://www.pcbway.com/) (Shenzhen): similar boards and turnkey assembly; a second China quote.

### What every quote needs from us

Gerbers and drill files, the stackup with the 100 ohm pair widths, IPC-2581 or ODB++ if asked, a BOM
with MPNs (parts.csv, every passive pinned first: review.md section 5), placement (pick-and-place) file,
the notes: tented or filled vias in U1/U4/U12's pads, 0.12 mm stencil at J7, through-hole USB-A, HDMI and
USB-C legs. For a US build, ask each US firm for "US-made bare board" in writing.

## 2. Parts distributors

| Distributor | Notes |
|---|---|
| [Digi-Key](https://www.digikey.com/) | BOM upload (myLists); most of parts.csv (parts-links.md) |
| [Mouser](https://www.mouser.com/) | [BOM tool](https://www.mouser.com/bom/); second source |
| [Arrow](https://www.arrow.com/) | Often cheaper at reel quantities; free shipping offers |
| [Newark](https://www.newark.com/) | Seen for USB2514B, HDMI, microSD, SMF5.0A (pcb.md, [findchips](https://www.findchips.com/search/SMF5.0A)) |
| [LCSC](https://www.lcsc.com/) | JLC's stock; cheapest; China |
| [Findchips](https://www.findchips.com/) / [Octopart](https://octopart.com/) | Price and stock across all (Digi-Key isn't on findchips) |

**LCSC-only parts in parts.csv**: none since 2026-12-27. The Awinic AW32901FCR (U14, LCSC only) was
replaced by a discrete over-voltage switch, every part of it at Digi-Key and LCSC (tmp/ovp3/review.md;
the ATL431LIBQDBZR is the ATL431LIBQDBZRQ1 at Digi-Key, the same die). The rest were seen at a distributor in the US or
Europe (pcb.md's table, parts-links.md); Digi-Key and Mouser refuse scripts, so their stock is
checked by hand. Passives and the LED have no MPNs yet. On the key board: generic reverse-mount LEDs and
the Kailh socket are LCSC-only too (section 3).

**Alternatives for builds sourced from US distributors** (the user decides; nothing changed in the board):

| Part | Now | US-sourced choice | Notes |
|---|---|---|---|
| U14, over-voltage switch (done 2026-12-27: the discrete switch) | AW32901FCR, FCQFN-12, ~$0.21 | **TI TPD1S514-1YZR** ([product](https://www.ti.com/product/TPD1S514), [datasheet SLVSCF6F](https://www.ti.com/lit/ds/symlink/tpd1s514.pdf)) | -1 trips at 5.90-5.99 V fixed (no divider): under the TPS2069C's 6 V, but with only 0.01 V margin at worst; ours is 5.35-5.95. 3.5 A, 39 mohm typ (50 max), 30 V in. **DSBGA-12, 0.4 mm ball pitch, ~1.39 x 2.09 mm**: a WCSP, not a QFN, so no shared footprint with the FCQFN; it needs its own land pattern (0.225 mm pads) and a fab that places 0.4 mm WCSP. Findchips: TME $0.50-1.05, Win Source; Digi-Key/Mouser by hand |
| BAT54C (done 2026-12-27: onsemi BAT54CLT1G, C14308) | BAT54C,215 (Nexperia) | [Nexperia at Digi-Key](https://www.digikey.com/en/products/detail/nexperia-usa-inc/BAT54C-215/763216) ($0.043 at 100); or Diodes BAT54C-7-F, onsemi BAT54CLT1G | Nexperia is Wingtech-owned (China); the Dutch state took powers over it in 2025, since suspended ([government.nl](https://www.government.nl/latest/news/2025/10/12/minister-of-economic-affairs-invokes-goods-availability-act)). Diodes (Plano, TX) or onsemi for a US maker |
| 2N7002 (done 2026-12-27: onsemi 2N7002LT1G, C16338) | 2N7002,215 (Nexperia) | Diodes 2N7002-7-F, onsemi 2N7002LT1G | same pinout (SOT-23) |
| SMF5.0A (LCSC C151296 pinned 2026-12-27) | generic (JLC may pick MDD, JSMSEMI) | Littelfuse SMF5.0A or onsemi SMF5.0AT1G ([findchips](https://www.findchips.com/search/SMF5.0A): Newark has Littelfuse) | pin the maker in the BOM |

## 3. Keyboard parts

| Item | Where | Price seen | Notes |
|---|---|---|---|
| Choc v2 + KS-33 tester | [Keebio MX/Choc tester](https://keeb.io/products/mx-choc-keyboard-switch-tester) (US) | $23.99 (search snapshot) | Choc v1, Choc v2 and Gateron KS-33 in one; Keebio refuses scripts |
| Kailh Choc v2 switches | [Keebio](https://keeb.io/products/kailh-choc-v2-low-profile-switches-mx-stem), [Keyboardio](https://shop.keyboard.io/products/kailh-choc-v2-red-linear-switches-x-10), [Newegg](https://www.newegg.com/p/3C6-00BG-00668); maker: [Kailh](https://www.kailhswitch.com/) | $1.00-1.25 a switch retail (keyboard.md) | v2 needs the larger centre hole; not v1 sockets' boards |
| Gateron KS-33 LP 2.0 | [Gateron's tester](https://www.gateron.com/products/gateron-low-profile-switches-series-tester-with-sample-set), [Keebio singles](https://keeb.io/products/gateron-ks-33-low-profile-2-0-switches) (from $0.25), [Keychron sets](https://www.keychron.com/products/low-profile-gateron-mechanical-switch-set) (45 or 110) | see links | MX stem; shares Choc v2 stabilizers |
| Hot-swap sockets (Kailh CPG135001S30) | [MechanicalKeyboards.com](https://mechanicalkeyboards.com/products/kailh-low-profile-switch-hot-swap-socket) ~$0.09; [LCSC C5333465](https://www.lcsc.com/product-image/C5333465.html) $0.07 at 2,500 | | Not found at Digi-Key or Mouser; JLC mounts LCSC's |
| Choc v2 stabilizers | [Keebio](https://keeb.io/products/kailh-choc-v2-stabilizers) | $1.99, 5 for $8.99 | Plate-mount, PCB cut-out; no 6.25u found yet (keyboard.md's open question) |
| LP MX-stem shine-through caps | [Keychron LSA ABS](https://www.keychron.com/products/low-profile-abs-full-set-keycap-set) (shine-through ABS), [Keychron LSA PBT](https://www.keychron.com/products/low-profile-dye-sub-pbt-lsa-full-set-keycap-set) $34.99 (dye-sub: not shine-through), Keebio LPF Shine and Tai-Hao THT sets ([Keebio's guide](https://blog.keeb.io/low-profile-keycap-options-what-works-with-what/)) | | Keychron ships from a US warehouse; made in China |
| US-made caps | [Signature Plastics](https://deskthority.net/wiki/Signature_Plastics) (Custer, WA) | | No low-profile caps found. Its DSA (0.291 in, uniform, double-shot ABS or PBT; [Deskthority](https://deskthority.net/wiki/Signature_Plastics_DSA_family)) fits an MX stem but is taller than LP caps: worth one sample and a quote for a custom double-shot shine-through run |
| Reverse-mount white LEDs | Kingbright APTR3216VW1F ([datasheet](https://datasheets.globalspec.com/ds/kingbright/aptr3216vw1f/f4b1fe15-d32c-4d93-a67c-c2e419914407)), Broadcom HSMW-C191 ([datasheet](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/20/HSMW-C191_190_170_150_110_265.pdf)): [Digi-Key](https://www.digikey.com/en/products/result?keywords=APTR3216VW1F) | ~$0.10-0.25 (est.) | Würth's WL-SMRW has no white ([catalog](https://www.we-online.com/catalog/en/WL-SMRW)). LCSC generics ~$0.01-0.03 (keyboard.md) |

Kinetic Labs had no Choc v2 in search results; Typeractive's boards are Choc v1 (a
[forum post](https://www.answeroverflow.com/m/1417567681267372132), unconfirmed). For M0, one order
from Keebio (tester, stabilizers, KS-33 singles, a cap set) plus one from Keychron covers most of it.

## 4. Cases

| Service | Where | Offers | Quote | Rough cost (est.) |
|---|---|---|---|---|
| [Protolabs](https://www.protolabs.com/services/injection-molding/prototyping/) | Plymouth and Rosemount, MN ([IndustryWeek](https://www.industryweek.com/resources/industryweek-best-plants-awards/article/21248819/pushing-the-limits-of-prototyping-speed-at-iw-best-plants-winner-protolabs-injection-molding-facility)) | Aluminium moulds "from $1,500", prototype and on-demand tooling; 3D printing, CNC | Upload STEP: instant quote with DFM | Two ~320 x 115 mm shells: **$8,000-20,000 tooling** in aluminium (~10,000 shots), parts $3-8 each |
| [Xometry](https://www.xometry.com/3d-printing-services) | US network (and abroad) | MJF, SLA, FDM, moulding, CNC | Instant quote from CAD | MJF shell pair **$50-80**, SLA $25-45 (keyboard.md) |
| [Fictiv](https://www.fictiv.com/north-american-molding-solution) | SF; tooling mostly made in China, moulding in the US or Mexico ([Fictiv](https://www.fictiv.com/north-american-molding-solution)) | Moulding, printing, CNC | Free quote with DFM | China tooling prices, US/Mexico parts |
| [Craftcloud](https://craftcloud3d.com/en/p/3d-printing-services) | Marketplace (All3DP) | Compares 150+ printers; "Best Local Price" | Upload STL | lowest of many |
| [Shapeways](https://www.shapeways.com/) | Eindhoven, NL since its 2024 relaunch ([3DPrint.com](https://3dprint.com/314952/shapeways-relaunched-with-all-assets-under-one-roof/)) | Printing | Upload | not US any more |
| Local | Makerspaces, print farms near the builder | FDM/PETG/ASA on a 350 mm bed | ask | cheapest for dev kits |

**US vs China tooling**: keyboard.md reckons $15,000-35,000 for steel tools in China, 2-3x in the US
(est.). Protolabs' aluminium tools sit between: cheaper to start, fewer shots (~10,000 by Protolabs'
rule of thumb, [Protolabs](https://protolabs.com/resources/blog/injection-molding-aluminum-vs-steel-tooling)),
higher part price. For the first 1,000-5,000 keyboards an aluminium tool (Protolabs, in the US) is practical.

## 5. Cables and chargers

| Item | Choice | Where | Price seen |
|---|---|---|---|
| FFC, 12-pin 1.0 mm (keyboard.md's choice) | Molex Premo-Flex 15267/15167, e.g. 0151670271 (76 mm) | [Digi-Key](https://www.digikey.com.au/en/products/detail/molex/0151670271/3281524) | check |
| JST SH 12-pin (the fallback) | JST A12SR12SR30K203B (8 in) | [Digi-Key](https://www.digikey.com/en/products/result?keywords=A12SR12SR30K203B) | ~$3.02 at 1, $2.18 at 100 |
| USB-C charger, 5 V 3 A, UL | Phihong AQ15A-050B-H (US blades, USB-C, cULus, 62368-1) | [Digi-Key](https://www.digikey.co.uk/en/products/detail/phihong-usa/AQ15A-050B-H/22481805) | ~$9.90 at 1 |
| USB-C charger (retail) | Raspberry Pi 15 W (5.1 V 3 A, US plug) | [Adafruit 4298](https://www.adafruit.com/product/4298) | $8.74, $6.99 at 100 |
| USB-C cable | any USB 2.0 C-to-C or A-to-C | Digi-Key, Adafruit | ~$0.60-0.80 bulk (est.) |

Adafruit's page names no safety listing for the Pi supply; Phihong's is cULus. No US-made USB-C chargers
were found: US brands (Phihong USA, GlobTek) sell imported ones. A kit charger must be UL (or ETL)
listed; look for the mark and file number on the unit.

## 6. How to cut costs while staying practical

| Lever | Rough saving (est.) | Practical? |
|---|---|---|
| **Panelize** (2-4 Rinc boards per panel, rails, fiducials on the rails) | 5-15% of board and assembly cost at 100+ | Yes: every US assembler asks for it; free from us |
| **Key board on 2 layers** (already planned) | ~40% of that board's fab cost vs 4 | Yes |
| **DNP J2 and J4** (test and SWD headers) | $0.10-0.30 a board plus through-hole setup | Yes after bring-up: keep them on the first 5 |
| **One USB-A port on a cheaper tier** (no hub) | $3-4 a board (pcb.md) | A second board version to keep; not before volume |
| **The Rinc box tier** | Sells the same board for $39-49 with a ~$5,000-8,000 small mould (keyboard.md) | Yes: the cheapest first product |
| **ABS shine-through caps, not PBT** | $3-5 a keyboard | Yes for the main tier |
| **Soldered switches, not hot-swap** | ~$3 a keyboard (keyboard.md) | Hot-swap is better for repair; decide at M3 |
| **Plate**: FR4 at a PCB fab, or none on the cheap tier (case ribs instead) | $1-2.50 | FR4 from the same fab order; no plate risks feel |
| **Case printed below ~500-1,000, moulded above** | $30-40 a unit after break-even | Yes; one build123d source for both |
| **One mould shared** (plungers and light pipes in one family tool for every tier) | one tool instead of two or three: $2,000-5,000 | Yes |
| **Reels, not cut tape** (at 1,000+) | 15-25% of parts | Yes; reels also avoid assembler's feeder fees |
| **One turnkey supplier** (assembler buys all parts) | no consignment handling, fewer shipments; ~5-10% | Yes; but keep switches and caps outside |
| **Fewer unique parts** (one resistor value where two would do, one cap size) | setup fees per line item (JLC: ~$3 each; US: similar) | Yes |
| **US assembly, imported switches/caps** (for a US build) | see below | Yes: the realistic plan for a US build |

### What US manufacturing does to the price (for a US build; honest ranges, est.)

- **Rinc board**: +$7-11 a board at 1,000 (~$18-22 against ~$11); at 5-10 boards, 5-10x JLC.
- **Key board** (PCB, plate, sockets, LEDs, SMT): +$6-12 at 1,000.
- **Final assembly and test** in the US: +$5-8 a keyboard (wages).
- **Case**: US aluminium tooling is cheaper to start; part prices +$1-3.
- **Switches, caps, stabilizers**: no US source at scale; imported either way (with tariffs).
- **Saved**: some freight and tariff on the boards, ~$2-6.
- **Net**: the main keyboard goes from **~$67 to ~$85-98 factory cost at 1,000**. $79 retail is out of
  reach; **$99-129 direct** is plausible. The Rinc box goes from ~$17-20 landed to **~$25-30**, so $49
  direct still works.

### Origin labels: the US case ("Made in USA", "Assembled in USA")

Other regions have their own rules for origin labels; check them for a build sold there. In the US, the FTC's rule: an unqualified "Made in USA" needs "all or virtually all" of the product made in the US:
final assembly, all significant processing, and nearly all parts
([FTC guide](https://www.ftc.gov/business-guidance/resources/complying-made-usa-standard),
[16 CFR 323](https://www.ftc.gov/legal-library/browse/rules/made-usa-rule)). Our chip (Taiwan), switches
and caps (China) rule that out. "Assembled in USA" is allowed when the principal assembly and the last
substantial transformation happen in the US; screwdriver assembly of imported parts does not count (the FTC's
own computer example). So: **boards assembled in the US** (SMT from bare parts) plus case and final
assembly in the US can likely say "Assembled in USA" or "Made in USA from imported parts"; a keyboard built
from imported boards with US screws cannot. Check the wording with a lawyer before printing a box.

## Decisions for the user

1. **First Rinc boards**: any fab or turnkey assembler in a region where it's an option, e.g. JLC or
   PCBWay (China, ~$300 for 5-10), Aisler or Eurocircuits (Europe), or US turnkey (MacroFab 10-day for
   US-made, or Sierra, or 4PCB; ~$1,000-2,500 for 5-10, est.). Recommended: quotes from more than one
   region before rev A's bring-up, to learn the gap in price and turnaround.
2. **U14**: decided (2026-12-27): the discrete over-voltage switch, stocked at Digi-Key and at LCSC.
3. **Pin Western makers** for BAT54C, 2N7002, SMF5.0A (Diodes or onsemi; Littelfuse), and for every
   passive (recommended).
4. **The stackup**: draw the HDMI pairs for the chosen fab's stackup (OSH Park's FR408-HR differs from JLC's).
5. **Keyboard samples**: Keebio and Keychron orders for M0 (recommended), and a sample request to
   Signature Plastics for a custom low-profile cap.
6. **Cases**: printed (Xometry, Craftcloud or local) until ~1,000; then a Protolabs aluminium tool (US)
   or a China steel tool.
7. **Price with US building** (for a US build): main keyboard at $99-129 direct, or a China build to keep $79-89.
8. **The label**, for a US build: "Assembled in USA" (with US board assembly) as the claim to aim for.

## Recommended priorities

1. Finish review.md section 5 (passives' MPNs, fab DFM, stackup), then **get quotes from the same
   files** in several regions: JLC (China), Aisler or Eurocircuits (Europe), MacroFab or Sierra Circuits
   (US), 10 and 100 boards. This turns every est. here into a number.
2. **Check the over-voltage switch on the first boards** (tmp/ovp3/review.md section 7); it replaced the
   one LCSC-only part.
3. **Order M0 keyboard samples** from Keebio and Keychron (tester, stabilizers, caps, sockets, LEDs).
4. **Pin Western makers** in parts.csv and check Digi-Key and Mouser stock by hand.
5. Print the first case at Xometry or locally; ask Protolabs for an aluminium tool quote with the M1 model.
6. For a US build, ask a lawyer about "Assembled in USA" once the build plan is set.

## Link check (2026-12-27)

All 73 links were opened by script on 2026-12-27: 44 answered 200 (two dead ones replaced). These refuse scripts (403 or 429)
and were confirmed in search results or by fetch the same day: Keebio, Keychron, Keyboardio,
MechanicalKeyboards.com, Newegg, Digi-Key, Xometry, Octopart, Würth, Deskthority, GlobalSpec, MacroFab's
capabilities page, answeroverflow. The FTC pages answer 404 to scripts but open in a browser fetch.
Arrow's home page timed out from our script twice: not confirmed.
