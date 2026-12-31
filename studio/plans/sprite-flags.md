# Sprite flags, and a sheet format of Rinc's own (a plan, for review)

Status (2026-11-14): changed course, built. Flags live in the sheet's PNG again: 8 a sprite (a byte), in a
chunk of Rinc's own (rnFg: x, y, flags, 5 bytes a sprite with any), their names in its notes (`flag 0
solid`) with its sprites' size (`sprite 8x8`). Read by host calls (pc.imageFlags, imageSpriteFlags,
imageFlag), so games need no library: about 8 KB more free than with the sheet library (measured), and
PNGs are smaller (13.9 KB against 17.7 for a noisy 128x128 sheet; a few times smaller for usual art), as
fast to load (board: 25 ms; the .sheet, 26). The .sheet format and rinc's sheet library are gone. Other
programs drop unknown chunks when they save, so flags are Paint's to change. Below: the plan as it was.

## What PICO-8 does

A cart is one text file (.p8), in sections: `__gfx__` the sheet (128x128, a hex digit a pixel: 16
colors), `__gff__` the flags (a byte a sprite: 8 bits, unnamed, fget(n, f) and fset), `__map__`,
`__sfx__`, `__music__`. No compression in the text form (the .p8.png form hides it in a picture).
Flags have no names: games use 0 for solid by convention.

## Proposed

- **One file, a sheet format of Rinc's own, as Paint's default.** PNG needs inflate buffers to read,
  its notes (tEXt) hold 512 bytes here, and other editors drop them. Paint keeps PNG as an import and an
  export (for other tools, and sharing).
- **A head of text, then binary** (2026-11-13, measured on the Fruit Jam): the head (size, sprite size,
  flag names, how many flag records) is text; then `pixels`, and the pixels, a byte each, read straight
  into the app's room in one read; then the flag records, 12 bytes each (x, y, flags: 4 bytes each, the
  low byte first). A 128x128 sheet with 256 records loads in 27 ms (a PNG, 15 ms; all text, decoded in
  Rio, 100 ms at best, 1.1 s line by line) and is 19.5 KB on the card (all text, 35 KB; a PNG, 7 KB).
  Rinc's editor won't open it (not text), so saving there can't spoil it.
- **No compression**, for now: simple first. Run lengths could come later, as an option.
- **Up to 32 flags** (the user, 2026-11-13: "more than 8 sometimes"), named as the file lists them; a
  sprite's are an Int's bits (Rio's are 32): a game's table of them, 4 bytes a sprite (1 KB for 256).
- **Named, if wanted**: the file names its bits; a game asks once (`solid := sheet.flag("solid")`, a
  bit) and tests them in its loops, no strings there. An enum can't be made from the file (files are
  read as it runs); a game can declare its own and check the names against the file's at start.
- **By a sprite's origin, its top left pixel, not a grid** (the user: 9x9 sprites, say): a line for each
  sprite with flags, none for those without, so a sheet with a few flagged is short, and one with all
  256 flagged about 4 KB. Flags stay with the pixels whatever the sprite size; a game turns them into a
  table by sprite as it reads them (a lookup in its loops). A line whose origin no longer starts a sprite
  (the size changed) is kept, and Paint shows it, stranded, to move or take out.
- **Stranded flags, in Paint** (the user, 2026-11-13): its status line says how many ("3 stranded
  flags"); and three commands, in its list (Sys+P): list them (the cursor stepping through them, on the
  sheet), snap them (each to the start of the sprite it's in now, after a size change: two landing on
  one sprite, their flags joined), and take them out (the vacuum: one undo).
- **Paint's UI**: under the sprite, 8 small boxes, its flags (1 to 8 toggle them, or a click), the
  picked one's name shown; a flag view that tints every sprite with a flag across the sheet, where drawing
  sets or clears it, as the pen sets pixels (painting "solid" over the walls); Enter on a box names it.
  With more than 8 flags, a page of 8 at a time. A controller works it as it does the rest.
  As built: the boxes are an area Tab reaches (left and right pick a flag, Space sets it, up and down
  the sprite, Enter names it); while they have the arrows, the sheet outlines each sprite with the flag
  picked, and a click there sets or clears it (one sprite a click, not drawn across yet). The stranded
  are counted beside the boxes; the commands find the next one, snap them, or take them out.

```
rinc sheet 1
size 128 128
sprite 8x8
flag 0 solid
flag 1 ladder
marks 3               (how many flag records follow the pixels)
pixels
<128 x 128 bytes of pixels> <3 records of 12 bytes: x, y, flags, each 4 bytes, the low first>
```

## Settled (2026-11-13)

1. The new format, Paint's default; PNG kept, read where it's read now and an import and export.
2. Up to 32 flags.
3. Flags by sprite origin (sparse), any sprite size.
4. A head of text, then pixels and flag records as bytes (above).

Step 1 done (2026-11-13): rinc's library/sheet.rio (tests/sheet.py). Step 2 done: Paint saves .sheet by
default (a name ending .png, a PNG), opens either, keeps a sheet's flag names and records (and a sprite
size of its own, 9x9 say) when it saves, and shows a game's room (Blob[..] and [n]Int); Maps reads sheets
through the library (tests: studio's paint.py and maps.py). Next: Paint's flag boxes, naming, the flag view,
and the stranded flags' commands.
