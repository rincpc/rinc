# Star Run: 1. A project, and a ship that flies

First, the game's project: a folder of its own, `/projects/starrun`, where all its files go.

1. Open Files (from Home).
2. Press Ctrl+N for a new project. Files asks its name at the bottom: type `starrun` and press Enter.
3. Files makes the folder, with the game's first file in it, `starrun.rio`, and opens that in Edit.

In Edit, press Ctrl+A to select its line, and type the code over it:

```rio
# Star Run: fly right through the rocks, shoot
# what comes at you, and reach the end.
# 160 by 120 pixels: 20 by 15 cells of 8
pc.screen(.half)

# the stars behind: each its place and how fast
# it seems to go by (far ones slower)
STARS :: 30
starAt: [STARS][2]Float
starSpeed: [STARS]Float
dice := Random{}
for i in 0..<STARS
  starAt[i] = {dice.float() * 160.0, dice.float() * 120.0}
  starSpeed[i] = 0.1 + dice.float() * 0.4
end

you := {20.0, 56.0} # where you are on the screen

update* :: proc()
  # the stars drift left, and come round again
  for i in 0..<STARS
    starAt[i].x -= starSpeed[i]
    if starAt[i].x < 0.0 do starAt[i].x += 160.0
  end
  # you: the arrows, kept on the screen
  you += pc.dpad().toFloat() * 1.5
  you = {clamp(you.x, 0.0, 150.0), clamp(you.y, 8.0, 110.0)}
end

draw* :: proc()
  pc.cls(0)
  for i in 0..<STARS
    c := 5
    if starSpeed[i] > 0.3 do c = 6
    pc.pset(starAt[i].toInt(), c)
  end
  pc.rect(you.toInt(), {8, 4}, 6)
end
```

Press F5 to run it. Stars drift by on black, near ones faster, and a gray bar, your ship for now,
flies about with the arrows, smoothly, for as long as they're held.

What it does:

- In Gem Hunt you moved a cell at a time, with whole numbers. Here everything moves a little each frame,
  so places are `Float`s: `{20.0, 56.0}` is a pair of them, a `[2]Float`. `pc.dpad()` gives the arrows
  held, as whole numbers (`{1, 0}`: right); `.toFloat()` makes them floats, so they can be added.
- `* 1.5`: a pixel and a half a frame, 90 a second. Try other speeds.
- `clamp` keeps a number between two others: your ship stays on the screen. The top 8 pixels are kept
  for the score, later.
- `STARS :: 30` is a constant: a name for a number that never changes, in capitals. The arrays
  `starAt` and `starSpeed` hold 30 each, filled in once, at the start, by `dice`, a `Random`:
  `dice.float()` is a number from 0 up to 1.
- Each star drifts left by its own speed, and when it goes off the left edge it comes back on the right.
  Slow ones look far off, fast ones near: depth, from speed alone. Far ones are drawn darker (color 5),
  near ones lighter (6).
- `.toInt()` turns a place back into whole pixels, to draw at.


[Star Run](README.md)

Next: [2. The sprites, in Paint](2-sprites.md)
