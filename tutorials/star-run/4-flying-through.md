# Star Run: 4. Flying through it

Now the game flies through your level. Back in Edit, change the code to this (Ctrl+A selects it all, to
type over). If Paint or Maps asked for more room than it gives, use their numbers.

```rio
# Star Run: fly right through the rocks, shoot
# what comes at you, and reach the end.
import maps as m

# the level's cells and things (Maps says how
# much), and the sheet's pixels (Paint says)
room: Blob[9000]
pixels: Blob[..1200]
level := m.Map{room = room[], pixels = pixels}
_ = level.load("starrun.rmap")
# 160 by 120 pixels: 20 by 15 cells of 8
pc.screen(.half)

ROCKS :: 0 # the rocks' layer: the first
solid := level.flag(ROCKS, "solid")
# the sheet's sprites, {column, row}
ship := {0, 1}
shipFlame := {1, 1}
# the camera's last place: the level's end
LAST :: 240 * 8 - 160

# the stars behind: each its place and how
# fast it seems to go by (far ones slower)
STARS :: 30
starAt: [STARS][2]Float
starSpeed: [STARS]Float
dice := Random{}
for i in 0..<STARS
  x := dice.float() * 160.0
  starAt[i] = {x, dice.float() * 120.0}
  starSpeed[i] = 0.1 + dice.float() * 0.4
end

camera := 0.0       # the level's x at the left
you := {20.0, 56.0} # where you are on the screen
lives := 3
safe := 60          # frames unhurt, after a hit
frame := 0

# a rock at a point in the level's pixels?
rockAt :: proc(p: [2]Float) -> Bool
  cell := p.toInt() / 8
  return level.flagsAt(ROCKS, cell) & solid != 0
end
# your ship's corners: a little inside it
corners := [4][2]Float{{1.0, 2.0}, {6.0, 2.0},
  {1.0, 5.0}, {6.0, 5.0}}
hitsRock :: proc() -> Bool
  for c in corners
    p := you + c + {camera, 0.0}
    if rockAt(p) do return true
  end
  return false
end
hurt :: proc()
  lives -= 1
  safe = 90
end

update* :: proc()
  frame += 1
  # the level goes by: the camera moves on
  camera = min(camera + 0.5, LAST.toFloat())
  for i in 0..<STARS
    starAt[i].x -= starSpeed[i]
    if starAt[i].x < 0.0 do starAt[i].x += 160.0
  end
  # you: the arrows, kept on the screen
  you += pc.dpad().toFloat() * 1.5
  you.x = clamp(you.x, 0.0, 150.0)
  you.y = clamp(you.y, 8.0, 110.0)
  if safe > 0
    safe -= 1
  case hitsRock()
    hurt()
  end
end

draw* :: proc()
  pc.cls(0)
  for i in 0..<STARS
    c := 5
    if starSpeed[i] > 0.3 do c = 6
    pc.pset(starAt[i].toInt(), c)
  end
  # the rocks, the camera at the screen's left
  level.draw(ROCKS, {camera.toInt(), 0})
  # after a hit: blinking, unhurt a while
  if safe / 4 % 2 == 0
    sprite := ship
    if frame / 3 % 2 == 1 do sprite = shipFlame
    level.sprite(ROCKS, sprite, you.toInt())
  end
  line: Blob[..30]
  _ = line.print("Lives ", lives)
  pc.rect({0, 0}, {160, 8}, 0)
  pc.print(line.asString(), {2, 0}, 7)
end
```

Press F5. The level goes by, rock above and below, the stars behind it. Fly into rock and your ship
blinks, and you've a life less (the blinking's a second and a half you can't be hurt again: time to get
clear).

What's new:

- **The camera.** The level's 240 cells across are 1920 pixels; the screen shows 160 of them. `camera` is
  the level's pixel at the screen's left edge, and it moves on half a pixel a frame. `level.draw(ROCKS,
  {camera.toInt(), 0})` draws the rock layer with that place at the screen's top left. Everything that's
  in the level, as the rock is, is drawn at its place less the camera; your ship's place is on the
  screen, so it's drawn where it is.
- **`LAST`** is the camera's last place: the level's width less the screen's. `min` stops it there.
- **Crashing.** `rockAt` takes a place in the level, in pixels, and asks the map whether the cell there
  is solid: `/ 8` turns pixels into cells, and `flagsAt` gives the cell's sprite's flags. Your ship is on
  the screen, so `hitsRock` adds the camera to make its places the level's. It tries four points a little
  inside the ship's corners, not its very edges: a near miss feels fair.
- **`hurt`** takes a life and makes you `safe` for 90 frames. While you're safe, the ship blinks:
  `safe / 4 % 2` is 0 then 1 every 4 frames.
- **The flame.** `frame / 3 % 2` flips every 3 frames between the ship's two sprites.
- `level.sprite(ROCKS, ship, ...)` draws one sprite from the rock layer's sheet: the same sheet has all
  of the game's sprites.
- **The lives** go below 0 for now. Losing comes in step 8.


Back: [3. The level, in Maps](3-level.md)

[Star Run](README.md)

Next: [5. Shooting](5-shooting.md)
