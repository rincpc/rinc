# Check first (keyboard M1 and the Rinc board, 2026-12-27)

## The five most important things to check

1. The tuck and the heights in the section render (front 15.7, back 25.7, home row ~33.2 mm, 5 degrees): [section.png](../../tmp/keyboard/renders/section.png)
2. The Rinc board's over-voltage tests on the first boards (slow ramp: off at 5.49-5.73 V; 9-20 V off; a 20 V hot plug), before any keyboard work: [review.md, Risky 5](review.md#issues-by-severity)
3. Samples: a 6.25u plate-mount stabilizer in a 1.5 (and a 1.6) FR4 plate, with MX switches and sockets: [Durock plate-mount stabilizers](https://divinikey.com/products/durock-plate-mount-stabilizers)
4. A quote for the key board assembled with the MX sockets (C41430893) and a 1.6 FR4 plate (JLC has no 1.5): [JLCPCB quote](https://jlcpcb.com/quote)
5. A printed case: push and pull the microSD card through its slot, press POWER, plug every port: [Craftcloud](https://craftcloud3d.com/en/p/3d-printing-services)

## Links

Links marked * loaded today (2026-12-27, HTTP 200); the others refuse scripts and are from ordering.md
or keyboard.md (checked by hand or by search there).

Boards and assembly
- [JLCPCB quote](https://jlcpcb.com/quote)* and [capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)*; [PCBWay](https://www.pcbway.com/)*
- US: [MacroFab](https://macrofab.com/)*, [Sierra Circuits quote](https://www.protoexpress.com/pcb/pcb-fab-and-assembly/)*, [OSH Park 4-layer](https://docs.oshpark.com/services/four-layer)* (bare boards)
- [Digi-Key](https://www.digikey.com/) (BOM upload), [Mouser BOM tool](https://www.mouser.com/bom/)*

Parts
- 10 uF 0603 (C4, C5): [Murata GRM188R61A106ME69D, LCSC C90053](https://www.lcsc.com/product-detail/C90053.html)* (Digi-Key stock not verified)
- TI 74HC165: [CD74HC165M96, LCSC C470977](https://www.lcsc.com/product-detail/C470977.html)* (Digi-Key 296-25975-1-ND)
- M1 cable: [Adafruit 1950, 150 mm F-F jumpers](https://www.adafruit.com/product/1950)*

Keyboard parts
- MX hot-swap sockets: [LCSC C41430893](https://www.lcsc.com/product-detail/C41430893.html)*, [Adafruit 4958](https://www.adafruit.com/product/4958)* ([Mouser 485-4958](https://www.mouser.com/ProductDetail/485-4958)*, [Digi-Key 1528-4958-ND](https://www.digikey.com/en/products/detail/adafruit-industries-llc/4958/13997772))
- Switches: [generic, LCSC C49234237](https://www.lcsc.com/product-detail/C49234237.html)*; premium [Gateron G Pro 3.0](https://www.keychron.com/products/gateron-g-pro-3-0-switch)*
- Stabilizers: [Durock plate-mount](https://divinikey.com/products/durock-plate-mount-stabilizers)*

Case printing and moulding
- [Craftcloud](https://craftcloud3d.com/en/p/3d-printing-services), [Xometry](https://www.xometry.com/3d-printing-services) (STEP/STL from case.py)
- [Protolabs moulding](https://www.protolabs.com/services/injection-molding/prototyping/)*
