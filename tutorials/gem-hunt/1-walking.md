# Gem Hunt: 1. A project, and something that walks

First, the game's project: a folder of its own, `/projects/gems`, where all its files go.

1. Open Files (from Home).
2. Press Ctrl+N for a new project. Files asks its name at the bottom: type `gems` and press Enter.
3. Files makes the folder, with the game's first file in it, `gems.rio`, and opens that in Edit. It
   holds one line, a comment for what the game does.

In Edit, press Ctrl+A to select that line, and type the code over it:

```rio
# Gem Hunt: walk the maze, pick up every gem,
# and the door opens
# 160 by 120 pixels, each shown 2 by 2:
# 20 by 15 cells of 8
pc.screen(.half)

at := {1, 1}      # where you are, in cells

update* :: proc()
  # the arrows (or the d-pad): {1, 0} right,
  # {0, -1} up, {0, 0} none
  d := pc.dpadp()
  if d != {0, 0} do at += d
end

draw* :: proc()
  pc.cls(1)
  pc.rect(at * 8, {8, 8}, 10)
end
```

Press F5 to run it: Edit saves it, then runs it. A yellow square on blue, which the arrows move a cell
at a time. The system key with Tab comes back to Edit (and from there, Tab with it again goes back to
the game, or Help: it switches between the apps you've had lately).

(Edit's Ctrl+N makes a new file, not a project: F5 on it asks for a project's name to make one. Files'
Ctrl+N is the simpler way.)

What it does:

- `pc.screen(.half)` makes the screen 160 by 120 pixels, each drawn as a 2 by 2 block. Sprites of 8 by 8
  pixels then make a grid of 20 cells across and 15 down: big enough to see, small enough to draw.
- `at` is where you are, counted in cells, not pixels. `{1, 1}` is a pair: x (across) and y (down).
- Rinc calls `update` 60 times a second. `pc.dpadp()` says which arrow was pressed this frame, as a step:
  `{1, 0}` for right, `{0, -1}` for up, `{0, 0}` for none. Held, it repeats, a step at a time.
- Rinc calls `draw` after each update. `pc.cls(1)` clears the screen to color 1 (dark blue), and
  `pc.rect` draws a filled rectangle: at `at * 8` (the cell's top left, in pixels), 8 by 8, color 10.


[Gem Hunt](README.md)

Next: [2. The sprites, in Paint](2-sprites.md)
