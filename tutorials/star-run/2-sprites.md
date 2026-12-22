# Star Run: 2. The sprites, in Paint

Open Paint. If it shows a picture already, press Ctrl+N for a new one (if it asks, Enter). (Paint's keys are in
[Gem Hunt's step 2](../gem-hunt/2-sprites.md), if you need them again: the arrows and Space draw, `[`
and `]` pick a color, `-` and `=` go to the sprite before or after, P E F L R O pick a tool.)

You'll draw two rows of 8 by 8 sprites. The game finds each by its place on the sheet, {column, row},
so put each just where it's listed.

The top row, the rock the level's made of:

- **{0, 0}, rock:** solid rock, all of it filled: a dark brown or rust, with darker specks and lighter
  ones. It's everywhere, so keep it quiet.
- **{1, 0}, the ceiling's edge:** a copy of the rock (Ctrl+C, `=`, Ctrl+V, Space, Esc), its bottom row or
  two ragged: E, the eraser, takes out pixels here and there, leaving bumps of rock. Erased is color 0,
  see-through, so the stars show between. The rock above you doesn't end in a ruler's line.
- **{2, 0}, the floor's edge:** copy the ceiling's edge to it, and press V: flipped, its top ragged.
- **{3, 0}, a crystal:** a lump of rock floating in the middle of the cave, to steer round: purple
  (color 13), with a few pixels of pink, color 14, inside it, and a white one. Use 14 for nothing else:
  in step 9 it'll glow.

The second row, everything that moves. To start it, Alt+H goes to the sheet: the arrows pick {0, 1},
the first sprite under the rock, and Enter brings you back to draw it. Leave the background 0
(see-through) in all of them:

- **{0, 1}, your ship:** pointing right. A light gray body, a few pixels long, its nose at the right; a
  darker fin or two; a blue pixel for the window.
- **{1, 1}, your ship again, its engine lit:** copy {0, 1} here (Ctrl+C, `=`, Ctrl+V, Space, Esc), then a
  pixel or two of orange and yellow at its back. The game flips between the two, so it flickers.
- **{2, 1}, your shot:** a short dash, a pixel high, yellow, with a white pixel at its front. Draw it
  near the middle of the sprite's height.
- **{3, 1}, a drone:** a small machine, red or magenta, with wings or legs out to the sides.
- **{4, 1}, the drone again,** its wings moved: up instead of down. The game flips between the two.
- **{5, 1}, a diver:** another enemy, a different shape and color (green, say): it'll fly at you.

![Paint: the sheet's two rows, the crystal in the big sprite](paint.png)

The sheet: rock and its edges and the crystal along the top; the ship, its shot and the enemies under
them.

### The flag

The game needs to know what's rock. Go to sprite {0, 0} (Alt+H, pick it, Enter), press Alt+A for the flags, press Enter, type
`solid`, press Enter, then Space: flag 1, named solid, is on. In the flags, Down goes to the next
sprite: Down and Space three times sets it for {1, 0}, {2, 0} and {3, 0} too. Alt+S goes back to the sprite,
to draw. Your ship, shots and enemies have no flags.

Save: Ctrl+S, type `/projects/starrun/starrun.png`, Enter. At its top right, Paint shows the room the
game needs to read the sheet, a `Blob[..]`: note it for step 4.


Back: [1. A project, and a ship that flies](1-flying.md)

[Star Run](README.md)

Next: [3. The level, in Maps](3-level.md)
