# Star Run: 3. The level, in Maps

The level is one long map, 240 cells across (12 screens) and 15 down (one screen), with two layers: the
rock, a tiles layer, and the enemies, a things layer, each placed anywhere and named.

### The rock

Open Maps, and press Ctrl+N for a new map: one layer of 32 by 16 cells.

1. **Its sheet:** press Ctrl+T, and pick `starrun.png` in Files: Backspace goes up a folder (twice, to
   `/`), then `projects`, `starrun` and `starrun.png`, each with Enter (typing a name's first letters
   picks it).
2. **Its size:** press Alt+Up once (16 down to 15), then Shift+Alt+Right 26 times: each adds 8 cells
   across, from 32 to 240. (The bottom line says the layer's size.)
3. **The cave:** Tab shows the sheet; pick a sprite with the arrows and Enter makes it the brush. `[` and
   `]` step the brush through the sheet, Space puts it at the cursor (hold it as you move, for a line),
   and Delete empties a cell. Home and End go to the layer's corners.
   - Along the top, rock {0, 0}: a row or two thick, sometimes three or four, with the ceiling's edge,
     {1, 0}, along its bottom. The top row is behind the score, so the ceiling always has it.
   - Along the bottom, the same, the floor's edge {2, 0} along its top.
   - Here and there, crystals, {3, 0}, floating in the middle: one alone, or a few together.
   - Leave room to fly: at least five cells between ceiling and floor everywhere, and more round the
     crystals. The first screen (20 cells) is better left easy.

Drawing 240 cells' worth of ceiling and floor goes faster with copies: draw 20 cells of it, then select
them (Shift and the arrows), Ctrl+C, move along and Ctrl+V; then change each copy a little, so it doesn't
look repeated.

### The enemies

1. Press Ctrl+L: the layers. Ctrl+Shift+N adds a things layer after the rock's, with the same sheet.
   Press F2, type `enemies`, Enter: its name, which the game looks for. Enter again works on it.
2. Things snap to the grid of cells, at first: the easiest way to line them up (S turns snap off, and on).
3. Tab, and pick the drone {3, 1} as the brush. Space places one at the cursor. Then Enter names it: type
   `drone`, Enter. The game makes each thing by its name, not its sprite: the sprite's what Maps shows.
4. Place drones about the level, a few at a time, from the second screen on: say 20, in twos and threes.
   X, over one, picks it up as the brush again; naming each is quicker by copying a named one (Shift and
   the arrows over it, Ctrl+C, Ctrl+V elsewhere).
5. The same with divers, {5, 1}, named `diver`: fewer of them, alone, say 8.

Keep it to 64 things in all: the game keeps track of that many. Each thing's name shows beside it (N
hides them, and shows them again).

![Maps: the level's third screen, rock above and below, a crystal, and two things named](maps.png)

Part of the level in Maps, the enemies layer worked on: a crystal, and things named `diver` and
`turret` (turrets come in step 9).

Save: Ctrl+S, type `/projects/starrun/starrun.rmap`, Enter. At its top right, Maps shows the room the
game needs for the map, a `Blob`: note it for the next step.


Back: [2. The sprites, in Paint](2-sprites.md)

[Star Run](README.md)

Next: [4. Flying through it](4-flying-through.md)
