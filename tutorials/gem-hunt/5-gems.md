# Gem Hunt: 5. Gems, and the door

Gems: walking onto one picks it up (the cell becomes floor) and counts it. When none are left, the doors
open (their cells become the open door), and walking through one wins.

Add these after `at := {1, 1}`:

```rio
gemFlag := level.flag(0, "gem")
doorFlag := level.flag(0, "door")
# the sheet's sprites, {column, row}
floor := {0, 0}
openDoor := {4, 0}

# the gems left: counted in the map, cell by cell
gems := 0
for y in 0..<15
  for x in 0..<20
    f := level.flagsAt(0, {x, y})
    if f & gemFlag != 0 do gems += 1
  end
end
opened := false
won := false
```

Change `step` to this:

```rio
# a step: blocked by walls and the shut door;
# a gem picked up; through the open door, won
step :: proc(d: [2]Int)
  to := at + d
  f := level.flagsAt(0, to)
  # a wall, or the door while it's shut
  if f & (solid | doorFlag) != 0 do return
  at = to
  if f & gemFlag != 0
    level.set(0, at, floor)
    gems -= 1
  end
  if level.at(0, at) == openDoor do won = true
end
```

And `update` and `draw` to these:

```rio
update* :: proc()
  if won do return
  d := pc.dpadp()
  if d != {0, 0} do step(d)
  # every gem: the door opens
  if gems == 0 and not opened
    opened = true
    for y in 0..<15
      for x in 0..<20
        f := level.flagsAt(0, {x, y})
        if f & doorFlag != 0
          level.set(0, {x, y}, openDoor)
        end
      end
    end
  end
end

draw* :: proc()
  pc.cls(0)
  level.draw(0, {0, 0})
  level.sprite(0, you, at * 8)
  if won
    # a dark box: the words clear of the maze
    pc.rect({53, 54}, {54, 11}, 0)
    pc.print("You win!", {56, 56}, 7)
  else
    line: Blob[..20]
    _ = line.print("Gems left: ", gems)
    # a dark strip: the text clear of the walls
    pc.rect({0, 111}, {160, 9}, 0)
    pc.print(line.asString(), {2, 112}, 7)
  end
end
```

Run it, and play it through. Things to notice:

- `solid | doorFlag` puts both flags' bits together: a cell with either stops you. The open door has
  no flags, so it doesn't.
- `level.set(0, at, floor)` changes the map as the game plays: the gem's cell becomes floor. (Only the
  map in memory: the file stays as you saved it.)
- `level.at(0, at)` is the sprite in a cell, `{column, row}`, so it can be compared with `openDoor`.
- `line.print` writes text and numbers into a Blob; `asString` lets `pc.print` draw it.


Back: [4. Walking the maze](4-walls.md)

[Gem Hunt](README.md)

Next: [6. Sound effects, in Sound](6-sounds.md)
