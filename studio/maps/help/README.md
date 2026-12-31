# Maps

Maps (`studio/maps/maps.rio`) lays out tile maps in up to 8 layers, drawn one over another: tiles
layers, grids of cells, and things layers, sprites placed anywhere. Each layer has its own sheet of
Paint's (and so its own tile size) and its own offset: where its first cell is, in pixels; a tiles
layer has its own size too. A cell is a tile, a sprite of its layer's sheet by its place there ({column, row}, from {0, 0}), or empty.
The map is at the left. At the right is the kit: the brushes picked lately, a sprite or a rectangle of
them each. At the bottom, the brush (big), the layer, where the cursor is, and the layer's size.

A layer grows as you draw: the cursor goes anywhere past its edges (outlined, not in the layer yet), and a
tile put there makes the layer bigger to reach it, as drawing past it with the mouse does. Grown left or
up, its offset moves back as far, so its tiles stay where they were. Two short marks show the map's
origin (its pixel 0, 0), just outside it: left of its top row and above its first column. A map opens
with a little room shown past its top left, where they are. The layers together hold 16384
cells, and a layer is 1024 cells across or down at most: 128 by 128, or 512 by 32, or two of 128 by 64.

## Picking a brush

| key | |
|---|---|
| Tab | the layer's sheet, as it's laid out in Paint, over the map and the kit (Tab again or Esc: back) |
| arrows (or the d-pad) | (in the sheet) the sprite picked |
| Shift+arrows | (in the sheet) a rectangle of them, up to 16 across and down |
| Enter, Space (or A) | (in the sheet) that, as the brush, kept in the kit too, and back to the map |
| 1 to 9 | a brush from the kit (the newest is 1) |
| Ctrl+K | keep the brush in the kit (it stays where it is as newer ones come), or let it go |
| `[` `]` | the sprite before, the sprite after |
| X (or the controller's X) | pick up the tile under the cursor (an empty one: what's put empties cells) |

The sheet's shown as big as it fits: 4 times (a sheet up to 80 pixels across), 2 (160) or 1, scrolling
down as you go past its bottom. Its sprites are its whole ones, across and down. In it, a click picks a
sprite and a drag a rectangle, taken as you let go; the wheel scrolls it. A click on the kit picks a brush.

## Putting tiles down

| key | |
|---|---|
| arrows (or the d-pad) | move the cursor, in the layer or anywhere past its edges (Home, End: its corners) |
| Space (or A) | put the brush there: a rectangle puts each of its sprites in a cell of its own (Space or A held: a stroke, as the cursor moves; started on the brush's own tile, an erasing one: each cell that's the brush's, emptied) |
| Delete | empty the cell (held: each cell the cursor comes to) |
| F | fill: the area of one tile the cursor's in, with the brush's tile (its top left, for a rectangle) |
| G | the grid, shown or not |

With a mouse, pressing and dragging puts the brush (past the layer's edge, too), the other button picks
up the tile it's on, and the wheel moves the map up and down.

## Placing things (a things layer)

A things layer is a list of things placed anywhere, each a sprite, or a rectangle of a sheet's sprites
placed as one, or nothing to see (a trigger, a start), with a name if a game looks for it: the player's
start, enemies, items, doors, signs. Its cursor is a spot, in pixels from the layer's offset.

| key | |
|---|---|
| arrows (or the d-pad) | move the cursor: a tile at a time with snap on, a pixel with it off |
| S | snap, on or off: things go on the grid of the sheet's sprite size |
| Space (or A), a click | place the brush as a thing, where the cursor is (a rectangle: one thing, that span) |
| Ctrl+Space | place a thing with nothing to see (a trigger, a start), the brush's size: a dashed box |
| Delete | take out the thing under the cursor (the one drawn last, if they overlap) |
| Enter | name the thing under the cursor (up to 15: letters, digits, `_`, `-`, `.`; nothing typed: no name) |
| Alt+arrows | move the thing under the cursor, the cursor with it (a tile with snap, a pixel without) |
| X (or the controller's X), the other button | pick up the thing's brush: its sprite and span |
| N | names shown beside things, or not |

The thing under the cursor is framed. Things draw in the order they were placed. Each is a step undo
takes back (placed, named, moved or taken out).

## Selecting, copying and pasting

| key | |
|---|---|
| Shift+arrows | select: a rectangle of cells, from where the cursor was (in a things layer, the things whose top left is in it) |
| Ctrl+A | select all of the layer |
| Ctrl+C, Ctrl+X | copy the selection, or cut it (copied, then emptied) |
| Ctrl+V | paste: its top left at the cursor (past the layer's edge, the layer grows, as drawing does) |
| Delete | empty the selection (in a things layer, take its things out) |
| F | fill the selection with the brush (a rectangle brush, over and over): a rectangle of tiles |
| Esc, or an arrow without Shift | select nothing |
| Ctrl+arrows | scroll the view a tile, the cursor staying where it is |
| `-`, `+` (or Ctrl+minus, Ctrl+plus) | zoom the map out (half its size, then a quarter), and back in; Ctrl+0: its whole size again |

What's copied goes on the clipboard every app shares (on the card: rinc's clip), so it's there to paste
after another app has run, after a restart, or in another map. Tiles paste into a tiles layer and things into a things layer. A paste, a cut, a fill
and an emptying are each one step for undo.

## Layers

| key | |
|---|---|
| Page Up, Page Down | the layer worked on (the cursor stays over the same place) |
| Ctrl+L | the layers, listed over the map: each one's name, kind and size, sheet, and whether it's hidden |
| (in the list) Up, Down | pick one (a click picks one; a click on the one picked works on it) |
| (in the list) Enter, Space (or A) | work on it |
| (in the list) Ctrl+N | a new tiles layer after it: as big, where it is, with its sheet |
| (in the list) Ctrl+Shift+N | a new things layer after it, with its sheet |
| (in the list) F2 | name it (1 to 15 letters, digits, `_`, `-` and `.`; Enter, or Esc to leave it as it was) |
| (in the list) Alt+Up, Alt+Down | move it under the one before, or over the one after |
| (in the list) Delete | take it out (with tiles in it: press it twice) |
| (in the list) V | hide it, or show it again (the one worked on is always shown) |
| (in the list) Esc, Ctrl+L | back to the map |
| Ctrl+Shift+L | take the layer worked on out (with tiles in it: press it twice) |
| V | the other layers, shown or not |
| Ctrl+Shift+arrows | move the layer a pixel |
| Alt+arrows | the layer a cell wider, narrower, taller or shorter, at its right and bottom (with Shift: 8) |
| Shift+F | fit the layer to its tiles: no empty rows or columns at its edges |

Undo takes back adding, moving, naming and taking out a layer (its tiles and things with it), as it does
the rest; hiding one is only how it's shown, so undo leaves it.

## The map and its file

| key | |
|---|---|
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo: a stroke, a fill, a thing placed, moved, named or taken out, a layer added, moved, named, taken out, or given another sheet |
| Ctrl+S | save (Files picks where, the first time, a name or a whole path typed: in the folder of the map last opened or saved, or `/save/maps`) |
| Ctrl+Shift+S | save as |
| Ctrl+O | open, with Files, starting in the same folder (Files opens a `.rmap` here, too, with Enter) |
| Ctrl+Tab, Ctrl+Shift+Tab | the file had before this one (the last 8 kept), or the one longest ago; while Ctrl's held, each Tab one further, letting go opens it (its name said as it goes) |
| Ctrl+W | close this file: out of the files had lately, the one before it opened (none left: a new one). Not saved: Ctrl+W again drops the changes |
| Ctrl+N | a new map: one layer, 32 by 16 (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |
| Ctrl+T | the layer's sheet: a PNG of Paint's, picked in Files (starting in its sheet's folder) |
| Ctrl+Shift+P | every command (the system key with P, too) |

A sheet's sprites are 8 pixels square, or as Paint's notes in it say: `sprite 16`, or `sprite 8x16` for
sprites 8 across and 16 down. A layer of tiles bigger than 16 pixels is shown at half size (or a
quarter). Maps keeps where it was, its map too, while you're in another app, and what undo can take back:
its undo is kept on the card (in its stash), so it goes back as far as you've drawn since the map was
opened or started, and still does after another app, or Files, has run.

## The code for a game

The command list's "Open a code snippet to load it" (Ctrl+Shift+P, then type "snippet") gives the code
a game needs to load the map, as saved, from studio's Snippet: its room and its sheets' pixels, sized as
it needs, its load, its layers as an enum (`Layer.ground` straight into maps's calls) and its sheets'
flags. Edit opens it, a file of Snippet's (in its stash), to
copy from with Edit's own selection; Sys+Q comes back. Snippet's help says more.

## A map's file

Text, so it's small, and readable in the editor: `rinc map 4`, then its sheets, each its number, its
path and its tiles' size; then each layer: its number, its name, its kind and its sheet's number, its
size in cells, its offset in pixels, then a line a row, four hex digits a cell: its sprite's column,
then its row, in the sheet (`0201`: column 2, row 1), or `----` for empty:

```
rinc map 4
sheet 1 /save/paint/ground.png 8
sheet 2 /save/paint/things.png 16
layer 1 ground tiles 1
size 4 2
offset 0 0
000001000200----
------------0300
layer 2 trees tiles 2
size 1 1
offset 4 -8
0a00
```

A tile is where its sprite is in the sheet, so a sheet made wider or narrower never moves a map's tiles
(one past its edge now shows as missing, and comes back if the sheet grows again). Maps reads and
saves `rinc map 4` only.

The whole format, and the library below: Rinc's docs, `spec/maps.md`.

A game reads a map, and draws it, with Rinc's library, `maps` (`/lib/maps.rio`, as Maps
does). The game gives it its room, as much as it wants, and reads each level into the same room. How
much room: Maps shows it at the top right, as the `Blob` the game needs.

```rio fragment
import maps as ma
sheetRoom: [4]ma.Sheet
layerRoom: [8]ma.Layer
room: Blob[12000]
level := ma.Map{sheets = sheetRoom[], layers = layerRoom[], room = room[]}
pixels: Blob[..(128 + 1) * 128]
sheet := pc.Image{}
if level.load("/save/maps/level.rmap") # (else the log says why: the room it needs, say)
  sheet = pc.imageRead(level.sheetPath(0), pixels)
end
draw* :: proc()
  pc.cls(0)
  level.draw(0, sheet, {0, 0})   # layer 0, the map's top left at the screen's
end
```

A game that draws its own way (its edges worked out from the cells around, say) reads each cell with
`level.at(layer, {x, y})`, and draws as it likes.

A `Map` and its `Sheet`s are classes: a game gives and reads the fields marked `*` (a map's `room`,
`pixels`, `sheets`, `sheetCount`, `layers` and `count`; a sheet's `path`, `sprite` and `size`), and the
library keeps the rest. Rinc's `spec/maps.md` lists them.
