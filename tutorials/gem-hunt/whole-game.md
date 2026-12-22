# Gem Hunt: The whole game

```rio
# Gem Hunt: walk the maze, pick up every gem,
# and the door opens. Walk through it to win.
import maps as m
import songs as s

# the map's cells (Maps says how much)
room: Blob[1200]
# the sheet's pixels and flags (Paint says)
pixels: Blob[..467]
level := m.Map{room = room[], pixels = pixels}
_ = level.load("gems.rmap")
# the song and its sounds (Songs says)
songRoom: Blob[2000]
tune := s.Song{buffer = songRoom[], voice = 1}
_ = tune.loop("gems.rsong")
# its sounds, by the names Sound gave them
Sounds :: enum
  footstep
  gem
  door
  organ
end
# 160 by 120 pixels: 20 by 15 cells of 8
pc.screen(.half)

solid := level.flag(0, "solid")
gemFlag := level.flag(0, "gem")
doorFlag := level.flag(0, "door")
# the sheet's sprites, {column, row}
floor := {0, 0}
openDoor := {4, 0}
you := {5, 0}
youStepping := {6, 0}

at := {1, 1}      # where you are, in cells
shown := at * 8   # where you're drawn, in pixels
gems := 0
for y in 0..<15
  for x in 0..<20
    f := level.flagsAt(0, {x, y})
    if f & gemFlag != 0 do gems += 1
  end
end
opened := false
won := false

# sparkles: dots flying out from a gem picked up,
# falling, gone after a while
SPARKS :: 12
sparkAt: [SPARKS][2]Float
sparkGo: [SPARKS][2]Float
sparkLife: [SPARKS]Int
dice := Random{}
sparkle :: proc(p: [2]Int)
  for i in 0..<SPARKS
    x := p.x.toFloat() + 4.0
    y := p.y.toFloat() + 4.0
    sparkAt[i] = {x, y}
    a := i.toFloat() * 6.283 / SPARKS.toFloat()
    speed := 0.6 + dice.float()
    up := sin(a) * speed - 0.5
    sparkGo[i] = {cos(a) * speed, up}
    sparkLife[i] = 20 + dice.within(0..<15)
  end
end

# a step: blocked by walls and the shut door;
# a gem picked up; through the open door, won
step :: proc(d: [2]Int)
  to := at + d
  f := level.flagsAt(0, to)
  # a wall, or the door while it's shut
  if f & (solid | doorFlag) != 0 do return
  at = to
  tune.sound(0, Sounds.footstep)
  if f & gemFlag != 0
    level.set(0, at, floor)
    gems -= 1
    tune.sound(0, Sounds.gem)
    sparkle(at * 8)
  end
  if level.at(0, at) == openDoor do won = true
end

update* :: proc()
  # the sparkles fly on, and fall
  for i in 0..<SPARKS
    if sparkLife[i] > 0
      sparkAt[i] += sparkGo[i]
      sparkGo[i].y += 0.05
      sparkLife[i] -= 1
    end
  end
  # sliding to where you are: 2 pixels a frame
  if shown != at * 8
    shown += clamp(at * 8 - shown, -2, 2)
    return
  end
  if won do return
  d := pc.dpadp()
  if d != {0, 0} do step(d)
  # every gem: the door opens
  if gems == 0 and not opened
    opened = true
    tune.sound(0, Sounds.door)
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
  # mid-step: the other foot
  sprite := you
  if (shown.x + shown.y) % 8 >= 4
    sprite = youStepping
  end
  level.sprite(0, sprite, shown)
  for i in 0..<SPARKS
    if sparkLife[i] > 0
      c := 7 + sparkLife[i] % 3
      pc.pset(sparkAt[i].toInt(), c)
    end
  end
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


Back: [9. Smooth steps, a walk, and sparkles](9-extras.md)

[Gem Hunt](README.md)

Next: [Where next](where-next.md)
