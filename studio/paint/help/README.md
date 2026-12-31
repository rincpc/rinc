# Paint

Paint (`studio/paint/paint.rio`) draws sprite sheets and pictures a pixel at a time, in any of Rinc's 256
colors. Color 0 is see-through, shown checkered.

## The sheet and its sprites

A sheet's size is auto, or exact. Auto (to start with): it's saved as big as what's drawn, from its
corner out to the furthest sprite with anything in it, up to 320 pixels across (a screen's width) and 256
down (a green line in the sheet marks where that is, and "saves as" under the sprite says how big).
Exact: the command list's "Picture size", a size typed (320x240 for a screen's picture, 160x120 for half
of one, say; "auto" back), kept in the file's notes: saved that size, whatever's drawn (and the whole
picture, below, that size). Its sprites are any size up to 32 by 32 (8 square to
start; Z steps through 8, 16 and 32 square, and the command list's "Set the sprites' size" takes any,
typed: 6x9, say, for a font's letters): each sheet's own, noted in its file. Turning (T) is for square
sprites; flipping, shifting and the rest, any. The sprite picked is big at the left, to draw in, and the sheet is
beside it, its sprites' edges marked, the one picked framed in yellow; the sheet scrolls to keep the
sprite picked in view.

| key | |
|---|---|
| a click on the sheet, `-`, `=` | pick a sprite |
| Z | the sprites' size: 8, 16, 32 square (any other: the command list's Set the sprites' size) |
| M | the sheet seen twice as big, four times, then as it fits again (as long as the picked sprite fits), following the picked sprite |
| Ctrl+plus, Ctrl+minus, Ctrl+0 | the sheet zoomed in (twice as big, while the picked sprite fits), out, and as it fits again: as every app zooms (`-` and `+` alone pick the sprite) |
| H, V | flip the sprite across, or up and down |
| T | turn it a quarter, clockwise |
| Alt+arrows | shift it a pixel that way, round: what goes off one edge comes on at the other |
| Ctrl+A, then Delete | clear it |
| Ctrl+C, Ctrl+V | copy a sprite, paste it into the one picked (with nothing selected): on the clipboard every app shares, so it's there after another app, or a restart |
| Ctrl+N | a new sheet, its sprites 8 by 8 again (Z steps them) (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |

## Drawing

The mouse draws with the tool picked (a click on a tool's name picks it), and its other button picks up
the color it's on. Or the arrows (or the d-pad) move the cursor, the box in yellow, and Space uses the
tool there; held as the arrows move, the pencil and the eraser draw a stroke, as dragging does. Each tool
keeps to the sprite. The pencil started on a pixel of its own color erases instead, just that color, as
the stroke goes on: a quick way back, with no other key. Delete erases the pixel under the cursor (held,
each one the cursor comes to).

| key | tool |
|---|---|
| P | pencil |
| E | eraser: paints 0, see-through |
| F | fill: the area of one color the cursor's in |
| L | line: Space (or press) at one end, then at the other (or let go there) |
| R | rectangle, the same way; R again: filled, or its outline again (one tool: its icon shows which) |
| B | the rectangle, filled, at once |
| I | pick up a color |
| O | oval: an ellipse's outline, in the box from one corner to the other, as a rectangle's; O again: filled |
| D | gradient: the area of one color the first point's in (as the bucket fills it), from the color picked before to this one, through the palette's colors between (or, with a color picked from the ramp, the ramp's colors, end to end), from one point to the other, dithered; D again: radial (from the first point out to the second, all round); Shift+D: dithered by noise; again, not dithered at all (a band of each color); again, by the pattern |
| W | words: Space where they start, then type them (under the sprite; shown in it as they'll be), Enter draws them, Esc doesn't |

Ctrl+Enter makes the sprite (or the sheet) the whole screen, and again (or Esc) brings it back; the
command list has it too.

X picks up the color under the cursor too, and Esc lets go of a line or rectangle half drawn.

Shift and the arrows select a rectangle of pixels (Ctrl+A: all of the sprite), dashed. Ctrl+C copies
it (with nothing selected, the whole sprite), Ctrl+X cuts it, and Delete clears it; Esc, or an arrow
without Shift, selects nothing. In the sheet (Tab), they work on the sprite picked, whole: Delete clears
it, Ctrl+X cuts it (copied, then cleared), Ctrl+C copies it, and Ctrl+V pastes into the one picked; Ctrl+Z
undoes any of them.

What's copied is a brush: held at the cursor (or under the mouse), its top left there, shown but not yet
drawn. Space, a click or A stamps it, as often as you like (held as it moves: at each pixel it comes
to), its 0s see-through, so a brush has a shape; each stamp undoes on its own. H and V flip it and T
turns it while it's held, any shape (a 3x5 brush turned is 5x3). Esc, or a tool, puts it down. Ctrl+V
picks up the newest copy again (another run's, another sheet's: the clipboard is on the card). In the
sheet (Alt+H), Ctrl+V pastes it whole into the sprite picked, at its corner, its 0s too. K shows the
brushes copied lately (the clipboard keeps 8): the arrows or a click pick one, and Space holds it.

With a controller, the d-pad moves the cursor and A uses the tool there, held as a mouse button is: a
stroke as the cursor moves, or a line's or rectangle's ends where it's pressed and let go (or pressed
twice). X picks up the color there, and B lets go of a line half drawn. The left stick moves the pointer
instead, and then A and B are its buttons.

## Where the arrows work

Paint's five parts each take the arrows when they're focused, as every app's parts do: the sprite
(Alt+S), the sheet (Alt+H), the colors (Alt+C), the tools (Alt+T) and the flags (Alt+A). Holding Alt
shows each one's letter, and each tool's name and key: a tool's key picks it, with Alt or without. Alt and the
letter goes to one; Tab moves on to the next, Shift+Tab back; a click goes there too. The one focused has
a frame of the pick's color, and the line at the bottom says which it is, its letter and its keys. In
the sheet the arrows pick a sprite, in the colors a color (the classic and bonus rows, the ramp's, then the ones
picked lately), in the tools a tool, in the flags a flag. Space or Enter brings them back to the sprite, to draw.

## The whole screen, and the whole picture

Ctrl+Enter on the sprite expands it to the whole screen (Ctrl+Enter again, or Esc, brings the rest back);
the tools' keys work as ever, and the color shows in the title line.

Ctrl+Enter on the sheet makes it the whole picture: all 320 by 240 of the screen, no bars, the sheet as
it is (M zooms it in, twice or four times; G shows each sprite's edges, or not), drawn on in its own
pixels, across its sprites' edges. A cursor (a crosshair, its middle open) moves a pixel at a time with the arrows, or a
sprite's width or height with Ctrl and an arrow; the view follows it as it nears an edge. Every tool works
here as in the sprite: Space uses it (the pencil and the eraser held, a stroke), a shape's two corners,
the bucket's area and a gradient's across as many sprites as they reach, and X picks up the color under
it. The mouse draws too: a click uses the tool there. Ctrl+Z undoes a change whole, all the sprites it
touched. Esc, or Ctrl+Enter, brings the rest back.

The whole picture is the sheet's exact size, if it has one (zoomed to fill the screen, a small one);
auto, the screen's, 320 by 240 from the sheet's top left (all of the sheet, if something's drawn below
that). Lines mark its edges; the cursor, the bucket, the gradient and the view stay inside it.

## Colors

Under the sheet are rows of colors, 16 a row: the classic and bonus 32 (0 to 15, then their partners, 16 to 31), a
ramp's, and the colors picked lately from the rest; a click picks one, or the arrows in them. The color
picked is big at the bottom left. C opens Colors to pick any of the 256, and `[` and `]` step to the color
before or after: through the classic and bonus, then on through the rest by number.

A ramp is a named row of colors: Ramps (studio's app) makes them, a file of them each. Ctrl+Shift+O
opens a `.rramp` file (Files starts in `/save/ramp`, where Ramps saves them), or a click on
"Ramps" over the row; `<` and `>` (or `,` and `.`), or a click on its name, step to the file's ramp
before or after. Its colors are there to draw with, and picking one of them makes the gradient tool use
the whole ramp, from its first color at one end to its last at the other: the ramp's name says
"gradient" while it does. Picking a color from the other rows (or X, or Colors) makes the gradient the
one between the two colors picked again; the command list's "Gradient: the ramp's colors" switches it
too. Paint remembers the file and the ramp picked.

## The grid, undo, and files

G shows the grid or hides it: each pixel's in the big sprite, and each sprite's edges in the sheet.

| key | |
|---|---|
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo, a sprite's change at a time, as far back as the sheet was started or opened (kept on the card: there after another app's run) |
| Ctrl+S | save (Files picks where, the first time, a name or a whole path typed: `/save/paint`, to start) |
| Ctrl+Shift+S | save as |
| Ctrl+O | open, with Files |
| Ctrl+Tab, Ctrl+Shift+Tab | the file had before this one (the last 8 kept), or the one longest ago; while Ctrl's held, each Tab one further, letting go opens it (its name said as it goes) |
| Ctrl+W | close this file: out of the files had lately, the one before it opened (none left: a new one). Not saved: Ctrl+W again drops the changes |

Paint keeps where it was, its sheet too, when it calls Colors or Files, or you go elsewhere.

## Every command

Ctrl+Shift+P, or the system key with P, lists every command, each with its key: typing narrows the
list, and Enter does the one picked. It's the place to find a key you've forgotten.

## Flags

Each sprite has 8 flags, each on or off, and each named if you like ("solid", "ladder"). A game asks for
one by name once, then tests sprites for it (see below). The boxes under the sprite show the sprite
picked's: a box filled is a flag on.

| key | |
|---|---|
| 1 to 8 | the sprite picked's flag of that box: on, or off |
| Alt+A (to the boxes), then left, right | pick a flag |
| Space (in the boxes) | the flag picked, on or off |
| up, down (in the boxes) | the sprite before, after |
| Enter (in the boxes) | name the flag picked (Enter keeps it, Esc doesn't) |
| a click on the sheet (in the boxes) | the flag picked, on or off, for that sprite |

While the boxes have the arrows, the sheet outlines each sprite with the flag picked. A flag goes with
its sprite's top left pixel, so changing the sprites' size (Z) leaves it where it was: one that no
longer starts a sprite is stranded, counted at the right ("2 stranded"). The command list (Ctrl+Shift+P)
finds the next one, snaps them all to the sprite each is in, or takes them out.

## Fonts

A sheet can be a font: its sprites are its letters' cells, a character each, 16 across, from 32 (a
space) to 126 (~): `!` is the second, `A` the 34th (row 2, sprite 1). The command list's "Make it a font"
makes it one; then the picked sprite's character shows by its number, and under the sprite a line is
drawn in the font as it is, so each letter shows in words as it's drawn. It's proportional: each letter
as wide as what's drawn in its cell, a pixel after it, a space 4 wide (half a cell). The command list's
"Font: fixed width" makes each letter its whole cell instead (as Rinc's own font is), and again, back. A game reads it with
`pc.fontRead` and prints with it (`pc.print(s, at, color, {font = f})`): rinc's docs/spec/screen.md#fonts
says how, and the notes a font can have (a gap, a space's width, its own colors). The command list's
"Set the font's characters" takes its first and its last, typed (`32 126`, or `65 90` for capitals). With
the grid on, each cell shows its character in its corner over the sheet, where there's room: M zooms in
for a font's small cells.

## The code for a game

The command list's "Open a code snippet to read it" (Ctrl+Shift+P, then type "snippet") gives the code
a game needs to read the sheet, as saved, from studio's Snippet: its pixels' room, sized as it needs, and
its flags by name, read a byte a sprite (a font: its room, and the read). Edit opens it, a file of Snippet's (in its stash), to
copy from with Edit's own selection; Sys+Q comes back. Snippet's help says more.

## A sheet's file

A PNG, 0 see-through, so other programs show it as a picture: its palette just the colors it uses, at as
few bits a pixel as hold them (a font of one color: 1 bit, so it takes an eighth of the room of 8 in every
app that reads it), its rows uncompressed (so a row can be read where it is, one day). Its
notes (text, in the PNG) say its sprites' size and its flags' names, and its flags are a chunk of Rinc's
own beside them. Most other programs leave chunks they don't know out when they save a PNG, so change a
sheet's flags in Paint, and its picture anywhere you like: one that comes back without its flags has
lost them. Paint opens any PNG (up to 320 by 256), each color made Rinc's nearest. Its sprites' size
comes with it (9 by 9, say), as its notes say.

How much room a game needs to read the sheet, Paint shows at the top right: a `Blob[..]` for its pixels
and a byte for each sprite's flags after them (and, while it's read, room for its rows as they come).
A map in Maps reads its sheet into the room it's given just so; or a game reads it itself:

```rio fragment
room: Blob[..129 * 64]            # (as Paint says at its top right)
PATH :: "/save/paint/tiles.png"
tiles := pc.imageRead(PATH, room)
flagsAt := room.len()
_ = pc.imageSpriteFlags(PATH, 8, 8, room) # (a byte for each sprite, after its pixels: its sprites 8 by 8)
solid := pc.imageFlag(PATH, "solid")      # (a flag's bit, once: 0 if the sheet has none of that name)
n := 19                                   # (a sprite, by number, across its rows)
pc.blit(tiles, {100, 60}, {from = {n % 16 * 8, n / 16 * 8}, size = {8, 8}})
hits := room[flagsAt + n] & solid != 0
```
