# The screen

The screen is 320 pixels wide and 240 high, `x` from the left and `y` from the top. Each pixel holds a
color number, 0 to 255. A Rinc shows it at any whole-number scale (the Fruit Jam's HDMI output is
640x480, each pixel 2x2). An app starts with the screen all the theme's background (`pc.theme(.bg)`; 235, Steel's dark gray, without one): Rinc's text screen,
where what it logs shows until it draws, and where Rinc shows what went wrong if it fails.

## Drawing

| proc | |
|---|---|
| `pc.cls(c)` | every pixel becomes `c` |
| `pc.pset({x, y}, c)` | pixel `x, y` becomes `c`; nothing happens off the screen |
| `pc.pget({x, y}) -> Int` | pixel `x, y`, or 0 off the screen |
| `pc.rect({x, y}, {w, h}, c)` | pixels from `x` up to `x + w`, and `y` up to `y + h`, become `c`; cut off at the screen's edges; nothing when `w` or `h` is 0 or less |
| `pc.rect(pos, size, c, {outline = true, radius = r})` | its edge alone, a pixel wide; its corners rounded by `r` pixels (at most half its width or height) |
| `pc.ellipse({x, y}, {w, h}, c)` | the ellipse in that rectangle (a square: a circle); a pixel's drawn if its center's inside; `{outline = true}`: its edge alone, with no gaps |
| `pc.triangle(p, q, r, c)` | the triangle with those corners (pixels: each in it); `{outline = true}`: its three edges, as `line` draws them |
| `pc.curve(from, c1, c2, to, c)` | a curve (cubic Bezier; its points `[2]Float`, between pixels too) from `from` to `to`, pulled toward `c1` then `c2` (both the same point: a gentler, quadratic-like bend); as lines a few pixels long, both ends drawn |
| `pc.polygon(points, c, how?)` | a polygon, its corners in order (`[][2]Float`: between pixels too, a pixel in if its center is) (`{{10, 10}, {40, 10}, {25, 30}}`), the last joined to the first; filled where its edges wind around (crossing itself: still filled), each corner's pixel in; at most 64 edges crossing any one row; `{outline = true}`: its edges; two points: a line |
| `p: pc.Path`, then `p.clear()`, `p.move(to)`, `p.line(to)`, `p.curve(c1, c2, to)`, `p.arc(center, radii, from, to)`, `p.close()`, `p.draw(c, how?)` | a path of lines, curves and arcs (angles in radians, as `sin` and `cos`: 0 right, a quarter turn down; an arc begins with a line from where the path is), in parts (`move` starts one); kept in the app's memory, 128 points at most (a curve or an arc takes 3); filled: each part closed, filled where its edges wind around (a part inside another going the other way round: a hole; `move` to the center, `arc`, `close`: a pie's slice); `{outline = true}`: its lines, a part closed only by `close` |
| `pc.clip(r?) -> Rect` | drawing only inside `r` (and the screen): `pset`, the shapes, lines, `blit`, `print`, a map's tiles; not `cls`. Nothing given (or a size of 0): the whole screen. It gives back the clip it replaced, to put back: `saved := pc.clip(box)`, drawn, `pc.clip(saved)`. The whole screen again at each frame's start and each app's. The ui library cuts a list's row to its box with it |
| `pc.blitRows(image, top, rows, wrap?)` | a picture drawn a row at a time, each row its own: screen row `top + i` from `rows[i]` = `{u, v, du, dv}`, the picture's point (between pixels too) at the screen's left edge and its step a pixel right. A floor in perspective (each row further: smaller steps; `apps/fly.rio`), wavy rows, a tilted plane. `wrap`: the picture tiled; else nothing outside it. Color 0 see-through; through the clip, the target and the colour table, not the transform. On the board, for a picture of a byte a pixel whose rows are a power of two wide (and, wrapped, as high as a power of two), each row through the interpolators: a whole screen of floor in 3.7 ms (9.1 in C) |
| `pc.gradient(g?)` | shapes (filled and outlined), lines, `pset` and text drawn in a gradient's colours from now on, each pixel its colour where it is: `pc.Gradient{colors, from, to, radial?, banded?}`, its colours (palette indexes, in order) from `from` to `to` (radial: from `from` out to as far as `to` is, all round), dithered between each and the next by a 4 by 4 ordered pattern, or by noise (`noise`: its seed; a `Random`'s `next()` for new noise), or not (`banded`: each colour a band). The pattern and the noise start at `from`, so a view scrolled, with `from` and `to` moved with it, moves them too. Worked out in whole numbers, so every Rinc picks the same pixels; through the clip, the target and the colour table. Nothing given: their own colours, as at each frame's start and each app's. On the board a whole screen takes 0.6 ms down or across, 7.4 slanted, 10.5 radial; with noise, 12.8 (each pixel's own) |
| `pc.target(image?)` | drawing into `image`, an 8-bit picture in the app's memory (its `pixels` a Blob of its own, `size.x` a row), instead of the screen: every kind of drawing, `cls`, `pset` and `pget` too, the clip its whole. Nothing given (or an image it can't draw into: 1, 2 or 4 bits a pixel, or pixels too few): the screen. The screen again at each frame's start and each app's. For layers, backgrounds drawn once, sprites composed, Paint's tools drawing into a sheet |
| `pc.shade(table?, first?)` | a colour table every kind of drawing goes through: a pixel drawn in colour `c` over colour `u` becomes `table[(c - first) * 256 + u]`, 256 bytes a colour from `first` on; colours past the table's are drawn as they are. `c` is a shape's or text's colour, or a picture's pixel's (after its palette or `Blit.map`). So a shadow is a table of one colour (256 bytes: each colour under it, darker), drawn with that colour; light, tints and see-through colours alike. Nothing given: none, as at each frame's start and each app's. `Blit.map` stays the table by source colour alone |
| `pc.transform(m, by?)` | the transform all drawing goes through (`pset`, `line`, `rect`, `ellipse`, `triangle`, `curve`, `polygon`, paths, `blit`, `print`): `m` is `a, b, c, d, e, f`, the plane the pixels tile (pixel `x, y` the square from `x, y` to `x + 1, y + 1`) taken to `a x + c y + e, b x + d y + f`, an image's or a rect's whole area with it (a scale of 2: as `blit`'s own); a pixel's drawn if its center lands inside; an image, each screen pixel taken back to the image's pixel there (nearest); `transform` sets it, and with `by` puts `m` under the one there (`m` first: a part turned inside its whole, moved); it gives back the one it replaced, to put back with `transform`; plain again at each frame's start and each app's. Made by `pc.plain()`, `pc.moved(by)`, `pc.scaled(by)`, `pc.turned(angle)` and `pc.turnedAround(angle, at)` (radians: a quarter turn, right to down). Transformed, a rect or an ellipse is drawn as a polygon (filled: its area's edge; outlined: through its edge pixels) |
| `pc.line(from, to, c)` | a line, both ends drawn, a pixel each step along its longer way; cut off at the screen's edges (far off it costs nothing) |
| `pc.rgb(c) -> Int` | color `c` of the palette (0 to 255), as `0xRRGGBB` |
| `pc.colorList(colors, from?, to?)` | color 0, as the app draws it (`cls(0)`, say; a sprite's 0 isn't drawn), shown in `colors` (`[]Int`, `0xRRGGBB`, up to 16384), beyond the palette: spread evenly from `from` to `to` (`[2]Float`, the app's pixels, as `pc.Gradient`'s; the first colour before `from`, the last past `to`), each colour a band of its own, exactly: nothing's blended, so the app says how many bands there are and where (a smooth sky: a colour a row, as apps/fly.rio's N; 2 colours: two halves). Neither (or the same): down the whole screen, its 240 rows (240 colours: one a row; 3: 80 rows each). At an angle, it's 256 steps along it, each pair of pixels a step, each step its middle's colour: up to 256 colours each show, their bands as even as 256 steps make them (more: some left out; apps/bars.rio's L/R turns them). `colors` is static: kept, not copied, so a global's, a constant's or a literal's (a local's won't compile), and a change to it shows at once, as the screen is drawn; a list made anew each frame takes turns with another (apps/bars.rio). The call itself takes hold with the frame it's drawn in. It holds till it's called again; none: color 0 again. Shown as RGB565 (the board's screen), and not in the system's own drawing (the overlay, the pointer, the command list; on the board, under the overlay, an angled list's line takes its middle's colour). Print Screen saves such a screen in true colour (tests/colorlist.py) |
| `pc.print(s, {x, y}, c)` | the text's characters, one every 6 pixels from `x`, drawn at `y` in color `c` |
| `pc.blit(image, at, b?)` | a picture (a `pc.Image`: its `pixels`, row by row, a byte each or packed as its `depth` says, and its `size`; as `pc.imageRead` gives one, see [apps](apps.md#files)), its top left at `at`, or `b.size` of it from `b.from` (a 0 in `size`: the rest of it that way), each pixel `b.scale` wide and high (a 0: 1; negative mirrors it that way: `{-1, 1}` flips it left for right); its 0s are see-through. `b` is a `pc.Blit` (`from`, `size` and `scale`, each a `[2]Int`, and `map`), so what's left out of `{...}` is 0, and `b` left out is all 0s: `pc.blit(image, {10, 20})` draws all of it at its size. `b.map`, a `[]Int`, draws it in other colors: each pixel's index (a byte-a-pixel picture's color) to the color drawn, 0 or -1 see-through, instead of its own palette: a sheet's red team blue, a hit's flash |

A color is the low 8 bits of the number given: `pc.cls(257)` is `pc.cls(1)`.

```rio
pc.cls(300)
pc.rect({-5, -5}, {10, 10}, 7)
pc.rect({10, 10}, {0, 5}, 9)
log(pc.pget({0, 0}), pc.pget({4, 4}), pc.pget({5, 5}), pc.pget({10, 10}))
```

```output
7 7 44 44
```

A sprite drawn twice as big, its see-through pixel leaving what's under it, then its bottom row alone:

```rio
pc.cls(1)
pic: Blob[4] # (2 by 2)
pic[0] = 8
pic[1] = 0
pic[2] = 9
pic[3] = 10
image := pc.Image{pixels = pic[], size = {2, 2}}
pc.blit(image, {10, 10}, {scale = {2, 2}})
pc.blit(image, {40, 10}, {scale = {-2, 2}}) # (mirrored)
log(pc.pget({10, 10}), pc.pget({11, 11}), pc.pget({12, 10}), pc.pget({13, 13}), pc.pget({14, 14}))
pc.blit(image, {30, 30}, {from = {0, 1}, size = {0, 1}})
log(pc.pget({30, 30}), pc.pget({31, 30}), pc.pget({30, 31}))
```

```output
8 8 1 10 1
9 10 1
```

## Half and quarter screens

`pc.screen(.half)` makes the app's screen 160 by 120, each pixel shown 2 by 2; `pc.screen(.quarter)`,
80 by 60, each shown 4 by 4; `pc.screen(.full)`, 320 by 240 again. It's the app's alone: every app
starts full. Drawing is clipped to the screen's size, so drawing is quicker the smaller it is; text is
drawn as big as the pixels are, and the pointer's place (`pc.pointerState().at`) is in them. `pc.screenSize()`
is its size now. The system's own (its notices, the command list) stay full size.

```rio
pc.screen(.half)
log(pc.screenSize())
pc.screen(.full)
log(pc.screenSize())
```

```output
{160, 120}
{320, 240}
```

A frame that would come out wrong can be held back: `pc.holdFrame()`, during a frame, keeps it from being
shown, the frame before it staying on the screen a 60th of a second more. It's for drawing that's right a
frame late, as the ui library's layouts are when what's in them changes size: it holds that frame, and the
next, laid out by it, is shown. Never two in a row: the next frame is shown whatever it asks, so a screen
can't freeze.

## Text

`pc.print` draws each character of the text (UTF-8: a code point each) with Rinc's own font, 5x11 glyphs
in 6x12 cells, fixed width: the pixels of the character's glyph become `c`, and the rest are left as they
are. It has ASCII and Latin-1, 33 to 255 (é, ñ, ©), and buttons (Ⓐ: see buttons); the others draw nothing,
and every character moves 6 pixels to the right. It's compact unless asked: a line of 9 pixels (the default) leaves out the glyphs' top
3 rows, which no ASCII glyph uses (the accents over capitals: É is drawn as E there), and a line of 12
(`{font = {line = 12}}`) has them all; a line between leaves out what it must. Rinc works the 3 out from
the glyphs themselves (the rows above every ASCII one), so a font with other proportions needs no note.

A newline starts the next line, 9 pixels down. `pc.print(s, pos, c, how)` lays the text out as `how`, a
`pc.Text`, says: `width`, in pixels, wraps it, a line breaking at the last space that fits (the space
not drawn) and a word longer than a line breaking where it must; its `font`'s `line` is the pixels from a
line to the next (0: its cell's height; Rinc's own, 9, compact): `{font = {line = 12}}` spaces Rinc's own
font 12 apart, its glyphs whole. `pc.textSize(s, how?)` is how big `print` draws it: its widest line's width
and its lines' height, for a box around it or text placed by its size.

```rio
log(pc.textSize("Kree! Clouds below, stars above.", {width = 96}))
log(pc.textSize("a\nbc"))
```

```output
{71, 26}
{11, 17}
```

## Buttons

A circled capital, Ⓐ to Ⓩ (U+24B6 to U+24CF), is drawn as a button's badge: its letter cut out of a
rounded box of `c`, over the capitals' rows and one more above and below. Ⓐ Ⓑ Ⓧ Ⓨ are the abstract
buttons, V C X Z on the keyboard and A B X Y on a controller, so a hint that names one ("Ⓐ jump  Ⓑ run")
reads the same on either and isn't taken for a key to type. In Rinc's own font it's 2 characters wide,
12 pixels: a box of 11, the letter in its middle, and the gap after it any letter has, so text after a
badge stays in its columns, as a wide character's (Chinese, Japanese, Korean) does in a terminal. Edit
and Help count it as 2 columns, and Edit types them with Ctrl+Shift+A, B, X and Y. In a fixed font of
an app's it's 2 cells too; in a proportional one, its letter's width and 2 pixels each side.
`pc.textSize` counts it so.

```rio
log(pc.textSize("Ⓐ jump"))
```

```output
{41, 8}
```

## Fonts

Rinc's own font is such a sheet too: `src/core/rinc-font.png` (5x11 cells, 16 across, 32 to 255, 1 bit,
saved uncompressed), carried in the firmware as the file's bytes and drawn from where they lie, its cells
as its notes say. To change it, draw it in Paint (any depth), then `python tools/fontsheet.py --from
it.png`: it writes `rinc-font.png` and `font.c` (an ASCII glyph left blank keeps the one there now, named
as a placeholder).

A font is a sheet of glyphs, a picture in cells of one size, a character a cell across its rows: Paint
makes one as it makes a sprite sheet. Its notes say what it is, a line each:

| line | |
|---|---|
| `font 32 126` | it's a font: its first cell's character and its last's |
| `sprite 6x9` | its cells' size |
| `proportional` | each glyph as wide as its columns with pixels (its empty ones trimmed, either side); else every glyph its cell's width (a 6x12 font of glyphs up to 5x11: `sprite 5x11`, `gap 1`, `line 12`; or `sprite 6x12`, the spare column and row left empty) |
| `gap 1` | pixels after each glyph, negative for closer (if it's left out: 1 for a proportional font, 0 for a fixed one) |
| `space 3` | a space's width, and an empty glyph's (half a cell if it's left out) |
| `line 10` | pixels from a line to the next (its cells' height if it's left out) |
| `colors` | its glyphs drawn in their own colors (else in the color `print` is given) |

`pc.fontRead(path, room, o?)` reads one into the `Blob[..]` `room` (its picture, as `pc.imageRead` does, at its
own depth, or, `o` a `pc.ImageRead` with `from` and `size`, just whole rows of its cells: those characters,
`{from = {0, 12}, size = {80, 24}}` the second and third rows of a 16-across 5x12 font; at its own
depth: a font of 1 bit, 2 colors, takes an eighth of the room of 8; then two bytes a glyph for a
proportional one: where it starts in its cell, and its width), as a `pc.Font`;
`pc.Text`'s `font` draws in it (`print`) and measures it (`textSize`), wrapping as its glyphs' widths
say. A picture that isn't a font, or isn't there, reads as a `pc.Font` with no cells: Rinc's own.

```rio fragment
room: Blob[..(96 + 1) * 54 + 190]          # its picture's rows, as it's read; and two bytes a glyph
title := pc.fontRead("title.png", room)
pc.print("CLOUDLAMP", {20, 20}, 10, {font = title})
```

## The palette

The palette is 16 bands of 16 colors, a band to each row of 16 (as the Colors app shows them). Colors 0
to 15 are the classic 16, 16 to 31 the bonus 16; then a band for each of 12 hues; then 16 tints and 16
grays. The classic and bonus colors are the same as PICO-8's 16 and its 16 extra ones (its 128 to 143),
much loved for little games (PICO-8 is a trademark of Lexaloffle Games; Rinc isn't connected with it). The
classic 16 are:

| color | RGB | color | RGB |
|---|---|---|---|
| 0 | `000000` black | 8 | `FF004D` red |
| 1 | `1D2B53` dark blue | 9 | `FFA300` orange |
| 2 | `7E2553` dark purple | 10 | `FFEC27` yellow |
| 3 | `008751` dark green | 11 | `00E436` green |
| 4 | `AB5236` brown | 12 | `29ADFF` blue |
| 5 | `5F574F` dark gray | 13 | `83769C` lavender |
| 6 | `C2C3C7` light gray | 14 | `FF77A8` pink |
| 7 | `FFF1E8` white | 15 | `FFCCAA` peach |
| 16 | `291814` brownish black | 24 | `BE1250` dark red |
| 17 | `111D35` darker blue | 25 | `FF6C24` dark orange |
| 18 | `422136` darker purple | 26 | `A8E72E` lime green |
| 19 | `125359` blue green | 27 | `00B543` medium green |
| 20 | `742F29` dark brown | 28 | `065AB5` true blue |
| 21 | `49333B` darker gray | 29 | `754665` mauve |
| 22 | `A28879` medium gray | 30 | `FF6E59` dark peach |
| 23 | `F3EF7D` light yellow | 31 | `FF9D81` peach |

The rest are made in OKLCH (Björn Ottosson's OKLab, as lightness, chroma and hue: a color space made so
equal steps look equal), by `tools/palette.py`, which writes them as the table in
[`src/core/palette.h`](https://github.com/rincpc/rinc/blob/main/src/core/palette.h):

| colors | band | hue |
|---|---|---|
| 32 to 47 | red | 29 |
| 48 to 63 | orange | 65 |
| 64 to 79 | yellow | 100 |
| 80 to 95 | lime | 121 |
| 96 to 111 | green | 142 |
| 112 to 127 | teal | 169 |
| 128 to 143 | cyan | 195 |
| 144 to 159 | azure | 229 |
| 160 to 175 | blue | 264 |
| 176 to 191 | violet | 296 |
| 192 to 207 | magenta | 328 |
| 208 to 223 | crimson | 359 |
| 224 to 239 | tints: 8 warm, then 8 cool | 60, 250 |
| 240 to 255 | grays | |

- **A hue's band:** its first 8 are vivid, dark to light, then 8 muted, dark to light: `32 + 16 * k`
  is hue `k`'s darkest vivid, and `+ 8` its darkest muted. The hues are sRGB's red, yellow, green,
  cyan, blue and magenta (where OKLCH puts them, but a warmer yellow), and the hue halfway between each
  two. The vivid steps run from lightness 0.28 to 0.88 (0.91 for orange to azure, most vivid when light), one of them where the
  hue is most vivid, at nearly the most chroma sRGB has there, no step much more than its neighbours;
  the muted ones from 0.36 to 0.86, at the same chroma, 0.07, for every hue.
- **The tints:** warm grays (toward orange) and cool ones (toward blue), each 8 from lightness 0.18 to
  0.92, at chroma 0.025.
- **The grays:** pure grays, black to white, even in lightness as it looks: `000000`, `101010`,
  `202020`, `303030`, `404040`, `4E4E4E`, `5E5E5E`, `6E6E6E`, `808080`, `919191`, `A2A2A2`, `B4B4B4`,
  `C7C7C7`, `D9D9D9`, `EBEBEB`, `FFFFFF`. Color 240 is black, as 0 is, for when 0 is see-through.

Each of the hues' and tints' colors is the one at 16 bits a pixel (below) nearest what OKLCH asked for,
so what a Rinc shows keeps its hue.

Every Rinc shows the palette at 16 bits a pixel, RGB565: each component's top 5, 6 and 5 bits. Where a
display has more bits, a component `v` of `n` bits becomes `v * 255 / (2^n - 1)`, rounded down, so every
Rinc shows exactly the same colors.
