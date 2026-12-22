# Star Run: 9. Extras

The game's whole now. These make it busier and showier, each on its own: do the ones you like, in this
order (the ones after the shake use its `jolt`).

### A shake when you're hit

The screen jolts about for a moment: everything drawn a few pixels off, a different way each frame.

After `nextSpark := 0`:

```rio
shake := 0 # frames the screen shakes, after a hit
```

In `hurt`, after `explode(you, 40)`:

```rio
  shake = 12
```

In `update`, after `frame += 1`:

```rio
  shake = max(shake - 1, 0)
```

In `draw`, after `pc.cls(0)`:

```rio
  # after a hit: the view jolts about a while
  jolt := {0, 0}
  if shake > 0
    jolt = {dice.within(0..<5) - 2, dice.within(0..<5) - 2}
  end
```

Then each thing drawn moves by `jolt`. `level.draw(...)` becomes (less: the camera's the other way):

```rio
  level.draw(ROCKS, {camera.toInt(), 0} - jolt)
```

The enemies' `level.sprite(...)` becomes:

```rio
    level.sprite(ROCKS, sprite, e.at.toInt() + jolt)
```

The shots' `p := ...` becomes:

```rio
      p := shots[i].at.toInt() + jolt
```

The sparks' `pc.pset(...)` becomes:

```rio
      pc.pset(sparks[i].at.toInt() + jolt, c)
```

And your ship's `level.sprite(...)` becomes:

```rio
    level.sprite(ROCKS, sprite, you.toInt() + jolt)
```

### Glowing crystals: color cycling

The pink in your crystals, color 14, glows: pink, to darker, to white, and back. An old trick: change
what one color looks like, and every pixel of it changes at once.

Before `State :: enum`:

```rio
# the crystals' glow: color 14 drawn as one
# color after another, through a color table
glowTable: Blob[256]
glow := [6]Int{14, 30, 7, 30, 14, 2}
```

In `draw`, before `level.draw(...)`:

```rio
  # the crystals glow: color 14, through a table
  # of one color, the glow's color this frame
  glowing := glow[frame / 6 % 6]
  for k in 0..<256 do glowTable[k] = glowing
  pc.shade(glowTable, 14)
```

And after it, back to colors as they are:

```rio
  pc.shade()
```

`pc.shade` draws each pixel through a table: a pixel drawn in color 14 comes out as `glowTable`'s byte
for what's under it. All 256 bytes are the glow's color this frame, so 14 comes out as that color,
whatever's under it. Colors other than 14 are drawn as they are. `pc.shade()`, nothing given, stops it, so
only the rock's drawn through it. (Try other colors in `glow`, or more of them.)

### Swarms

A thing named `swarm` sends a line of six drones, one after another, at its height. In Maps, place a
few things named `swarm` (any sprite: a drone's good), on their own.

After `made: [THINGS]Bool`:

```rio
# a swarm: drones in a line, one at a time
swarmLeft := 0
swarmY := 0.0
```

In `start`, after `safe = 60`:

```rio
  swarmLeft = 0
```

In `spawn`, after `if name == "drone" ...`:

```rio
    if name == "swarm"
      swarmLeft = 6
      swarmY = at.y
    end
```

And at the end of `spawn`, after its `for` loop:

```rio
  # a swarm's next drone: every 12 frames
  if swarmLeft > 0 and frame % 12 == 0
    add(.drone, {160.0, swarmY})
    swarmLeft -= 1
  end
```

### Turrets that aim

Turrets sit on the floor and shoot at you. Draw two more sprites: {6, 1}, a turret (a dome, its gun up),
and {7, 1}, its shot (a pink dot, a pixel or two of glow round it). Place turrets on the floor in Maps,
named `turret`, the cell above the floor's edge.

Under `diverSprite := {5, 1}`:

```rio
turretSprite := {6, 1}
bulletSprite := {7, 1}
```

In `Kind`, after `diver`, a third kind:

```rio
  turret
```

After `shots: [SHOTS]Shot`:

```rio
# their shots: each flying its own way
Bullet :: struct
  at: [2]Float
  go: [2]Float
  live: Bool
end
BULLETS :: 24
bullets: [BULLETS]Bullet
```

In `start`, after the shots' line:

```rio
  for i in 0..<BULLETS do bullets[i].live = false
```

Before `add :: proc(...)` (its comment, `# a new enemy`):

```rio
# a turret's shot: at you, a little over a
# pixel a frame
aim :: proc(from: [2]Float)
  d := you - from
  far := sqrt(d.x * d.x + d.y * d.y)
  if far < 1.0 do return
  for i in 0..<BULLETS
    if not bullets[i].live
      go := d * (1.2 / far)
      bullets[i] = Bullet{at = from, go = go, live = true}
      return
    end
  end
end
```

In `spawn`, after `if name == "drone" ...`:

```rio
    if name == "turret" do add(.turret, at)
```

In `moveEnemy`, after the diver's line, a case for turrets:

```rio
  case .turret
    if e.age % 70 == 35 do aim(e.at + {3.0, 0.0})
```

In `update`, before `spawn()`:

```rio
  for i in 0..<BULLETS
    b := &bullets[i]
    if not b.live do continue
    b.at += b.go - {0.5, 0.0}
    out := b.at.y < 0.0 or b.at.y > 120.0
    if b.at.x < -4.0 or out do b.live = false
    if safe == 0 and touching(you, b.at - {3.0, 3.0})
      b.live = false
      hurt()
    end
  end
```

In `draw`, after the enemies' `sprite := diverSprite`:

```rio
    if e.kind == .turret do sprite = turretSprite
```

And before the sparks' loop in `draw`:

```rio
  for i in 0..<BULLETS
    if bullets[i].live
      p := bullets[i].at.toInt() - {4, 4} + jolt
      level.sprite(ROCKS, bulletSprite, p)
    end
  end
```

`aim` points a bullet at you: `d` is the way from the turret to you, `sqrt` its length (`far`), and
`d * (1.2 / far)` the same way, 1.2 pixels long. A turret fires every 70 frames; its bullets fly on in a
straight line, and drift left with the level.

### Try it yourself

- **A second player,** on a second controller: Rinc's buttons take a player last, so `pc.btnp(.a, 1)`
  and `pc.btn(.up, 1)` are player 1's (the keyboard and the first controller are player 0's).
  `pc.dpad()` is player 0's only: make a `pad(player)` of your own from `pc.btn`'s arrows. Then `you`,
  `lives` and `safe` become arrays of two, and each part of `update` and `draw` that uses them a loop
  over both. Two ships, two scores, one level.
- **Power-ups:** a thing named `power` that gives two shots at once, or faster ones, when you touch it.
- **A boss** at the level's end: the camera stops at `LAST`; the game's won when it's shot, not before.
- **More levels:** `level2.rmap`, loaded when the first's done.
- **A faster gun:** with `pc.btn(.a)`, a shot every 6 frames while it's held, not `btnp`'s every 4th.


Back: [8. Winning, losing, and again](8-ending.md)

[Star Run](README.md)

Next: [The whole game](whole-game.md)
