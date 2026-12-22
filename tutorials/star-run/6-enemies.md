# Star Run: 6. Enemies, from the map

The enemies you placed in Maps come to life as the camera comes near them: drones weave up and down,
divers come straight at you. Shoot them for 10 points each; touch one and it costs a life.

Under `shotSprite := {2, 1}`, the enemies' sprites:

```rio
droneSprite := {3, 1}
droneFlap := {4, 1}
diverSprite := {5, 1}
```

Under `solid := ...`, the enemies' layer, by the name you gave it:

```rio
enemyLayer := level.layerNamed("enemies")
```

Before `camera := 0.0`, the enemies:

```rio
# enemies: each from a thing in the map, made
# when the camera comes near it
Kind :: enum
  drone
  diver
end
Enemy :: struct
  kind: Kind
  at: [2]Float
  baseY: Float
  age: Int
  live: Bool
end
ENEMIES :: 24
enemies: [ENEMIES]Enemy
# which of the map's things are made already
THINGS :: 64
made: [THINGS]Bool
```

Under `lives := 3`, the score:

```rio
score := 0
```

Before `hurt :: proc()`, a test of two sprites touching:

```rio
# two 8 by 8 sprites touching (a little inside)
touching :: proc(a: [2]Float, b: [2]Float) -> Bool
  d := a - b
  return abs(d.x) < 6.0 and abs(d.y) < 6.0
end
```

Before `update* :: proc()`, adding enemies, making them from the map, and moving them:

```rio
# a new enemy, in the first free place
add :: proc(kind: Kind, at: [2]Float)
  for i in 0..<ENEMIES
    if not enemies[i].live
      enemies[i] = Enemy{kind = kind, at = at,
        baseY = at.y, live = true}
      return
    end
  end
end
# the map's things the camera's come near: each
# made an enemy, by its name
spawn :: proc()
  count := min(level.things(enemyLayer), THINGS)
  for j in 0..<count
    if made[j] do continue
    t := level.thing(enemyLayer, j)
    x := t.at.x.toFloat() - camera
    if x > 168.0 do continue
    made[j] = true
    at := {x, t.at.y.toFloat()}
    name := t.name.asString()
    if name == "diver" do add(.diver, at)
    if name == "drone" do add(.drone, at)
  end
end

moveEnemy :: proc(e: &Enemy)
  e.age += 1
  # the level goes by under them too
  e.at.x -= 0.5
  switch e.kind
  case .drone
    e.at.x -= 0.6
    wave := sin(e.age.toFloat() * 0.08)
    e.at.y = e.baseY + wave * 10.0
  case .diver
    e.at.x -= 0.9
    e.at.y += clamp(you.y - e.at.y, -0.6, 0.6)
  end
  if e.at.x < -8.0 do e.live = false
end
```

In `update`, after the shots' loop, the enemies: made, moved, shot, and touching you:

```rio
  spawn()
  for i in 0..<ENEMIES
    e := &enemies[i]
    if not e.live do continue
    moveEnemy(&enemies[i])
    for k in 0..<SHOTS
      if shots[k].live and touching(shots[k].at, e.at)
        shots[k].live = false
        e.live = false
        explode(e.at, 28)
        score += 10
      end
    end
    if e.live and safe == 0 and touching(you, e.at)
      e.live = false
      hurt()
    end
  end
```

In `draw`, after `level.draw(...)`, the enemies:

```rio
  for i in 0..<ENEMIES
    e := enemies[i]
    if not e.live do continue
    sprite := diverSprite
    if e.kind == .drone
      sprite = droneSprite
      if e.age / 8 % 2 == 1 do sprite = droneFlap
    end
    level.sprite(ROCKS, sprite, e.at.toInt())
  end
```

And the line `_ = line.print("Lives ", lives)` becomes:

```rio
  _ = line.print("Score ", score, "  Lives ", lives)
```

Run it. Enemies come on from the right, where you put them.

What's new:

- **The map's things.** `level.layerNamed("enemies")` finds the layer by its name; `level.things` says
  how many things it has, and `level.thing(layer, j)` gives one: its place in the level (`at`, in pixels),
  its sprite, and its name.
- **Spawning.** A thing becomes an enemy when it's 168 pixels from the camera: just past the screen's
  right edge, so it flies on, not appearing out of nowhere. `made` remembers which have been made, so
  each comes once.
- **By name.** `t.name.asString()` is the name you typed in Maps: `drone` or `diver`. The kind's an enum,
  `Kind`. A thing with another name is passed over: a name's how you add more kinds later.
- **`&Enemy`.** `moveEnemy` changes the enemy it's given, so it takes a reference: `&enemies[i]` passes
  the enemy itself, not a copy. `e := &enemies[i]` in `update` does the same, so `e.live = false` changes
  the one in the array.
- **A `switch`** does one thing by the kind: a drone flies left on a wave (`sin` of its age, up and down
  10 pixels round where it started), a diver steers toward you, at most 0.6 a frame.
- All of them move left another half pixel a frame, as the level does: they're in the level, so the
  camera moving leaves them behind.
- **`touching`:** two sprites' places less than 6 apart across and down. Not 8: they must overlap a
  little before it counts.


Back: [5. Shooting](5-shooting.md)

[Star Run](README.md)

Next: [7. Sound and music](7-sound.md)
