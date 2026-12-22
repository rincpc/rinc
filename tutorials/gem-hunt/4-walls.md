# Gem Hunt: 4. Walking the maze

Back in Edit, change the code to this (Ctrl+A selects it all, to type over):

```rio
# Gem Hunt: walk the maze, pick up every gem,
# and the door opens
import maps as m

# the map's cells (Maps says how much)
room: Blob[1200]
# the sheet's pixels and flags (Paint says)
pixels: Blob[..467]
level := m.Map{room = room[], pixels = pixels}
_ = level.load("gems.rmap")
# 160 by 120 pixels: 20 by 15 cells of 8
pc.screen(.half)

solid := level.flag(0, "solid")
# your sprite in the sheet, {column, row}
you := {5, 0}

at := {1, 1}      # where you are, in cells

# a step, unless a wall's in the way
step :: proc(d: [2]Int)
  to := at + d
  if level.flagsAt(0, to) & solid != 0 do return
  at = to
end

update* :: proc()
  d := pc.dpadp()
  if d != {0, 0} do step(d)
end

draw* :: proc()
  pc.cls(0)
  # the map's first layer, its top left at the
  # screen's top left
  level.draw(0, {0, 0})
  level.sprite(0, you, at * 8)
end
```

If Paint showed another Blob size than 467, use Paint's. Run it (F5): your maze, and you
in it, stopped by the walls.

What's new:

- `import maps as m` brings in Rinc's library for Maps' maps. `level.load` reads the map, and with it its
  sheet, into the Blobs given: `room` for the map's cells, `pixels` for the sheet.
- `level.flag(0, "solid")` finds the flag you named `solid` in Paint, as a number with one bit set.
  `level.flagsAt(0, to)` gives the flags of the sprite in cell `to` of layer 0. `&` keeps the bits both have:
  not 0 means the cell's sprite is solid.
- `step` is a proc of your own: it works out where the step goes, and only moves you if it isn't a wall.
- `level.draw(0, {0, 0})` draws layer 0, and `level.sprite(0, you, at * 8)` draws one sprite of its sheet.


Back: [3. The maze, in Maps](3-maze.md)

[Gem Hunt](README.md)

Next: [5. Gems, and the door](5-gems.md)
