# Star Run: 5. Shooting, and sparks

Shots fly from your ship's nose when you press Ⓐ (V on the keyboard, A on a controller), and sparks fly: from your engine as
you go, and in a burst when you crash. Add each part where it says.

Under `shipFlame := {1, 1}`, the shot's sprite:

```rio
shotSprite := {2, 1}
```

After the stars' `for` loop (the one that fills `starAt` and `starSpeed`), the shots and the sparks:

```rio

# your shots: each where it is, and whether
# it's flying
Shot :: struct
  at: [2]Float
  live: Bool
end
SHOTS :: 8
shots: [SHOTS]Shot

# sparks: bits of explosions and your engine's
# trail, each fading white, yellow, orange, red
Spark :: struct
  at: [2]Float
  go: [2]Float
  life: Int
end
SPARKS :: 160
sparks: [SPARKS]Spark
nextSpark := 0
spark :: proc(p: [2]Float, go: [2]Float, life: Int)
  sparks[nextSpark] = Spark{at = p, go = go, life = life}
  nextSpark = (nextSpark + 1) % SPARKS
end
# n sparks flying out every way from a sprite
explode :: proc(p: [2]Float, n: Int)
  for k in 0..<n
    a := dice.float() * 6.283
    speed := 0.3 + dice.float() * 2.0
    go := {cos(a) * speed, sin(a) * speed}
    life := 14 + dice.within(0..<24)
    spark(p + {4.0, 4.0}, go, life)
  end
end
```

In `hurt`, a burst of sparks first:

```rio
hurt :: proc()
  explode(you, 40)
  lives -= 1
```

After `hurt` (after its `end`), firing:

```rio
# a shot from your ship's nose, if one's free
fire :: proc()
  for i in 0..<SHOTS
    if not shots[i].live
      at := you + {6.0, 0.0}
      shots[i] = Shot{at = at, live = true}
      return
    end
  end
end
```

In `update`, after `frame += 1`, the sparks fly and fade:

```rio
  for i in 0..<SPARKS
    if sparks[i].life > 0
      sparks[i].at += sparks[i].go
      sparks[i].go *= 0.96
      sparks[i].life -= 1
    end
  end
```

After the two `clamp` lines, your engine's trail, and firing:

```rio
  # your engine's trail
  back := {-dice.float(), dice.float() * 0.4 - 0.2}
  spark(you + {0.0, 4.0}, back, 8)
  if pc.btnp(.a) == 1 do fire()
```

After the crash's `if safe > 0` ... `end`, the shots fly:

```rio
  # shots fly right, till off the screen or
  # into rock
  for i in 0..<SHOTS
    if not shots[i].live do continue
    shots[i].at.x += 3.0
    p := shots[i].at + {camera + 4.0, 3.0}
    gone := shots[i].at.x > 160.0
    if gone or rockAt(p) do shots[i].live = false
  end
```

In `draw`, after `level.draw(...)`, the shots and the sparks:

```rio
  for i in 0..<SHOTS
    if shots[i].live
      p := shots[i].at.toInt()
      level.sprite(ROCKS, shotSprite, p)
    end
  end
  for i in 0..<SPARKS
    life := sparks[i].life
    if life > 0
      c := 8
      if life > 8 do c = 9
      if life > 18 do c = 10
      if life > 30 do c = 7
      pc.pset(sparks[i].at.toInt(), c)
    end
  end
```

Run it: Ⓐ fires, the engine leaves a trail, and a crash goes up in sparks.

What's new:

- **A struct, and an array of them.** `Shot` has a place and a `live`: whether it's flying. `shots` holds
  8; `fire` finds one that isn't live and sets it going. No free one, no shot: 8 at once is plenty.
- **Sparks** are the same, with how fast each goes (`go`) and how long it has left (`life`). There are
  160, used round and round: `nextSpark` is the next to use, and `% SPARKS` brings it back to 0 after the
  last. A new spark takes the place of the oldest, which is nearly out anyway.
- `explode` sends sparks every way: `a` is an angle (a whole turn is 6.283, two pi), and `cos(a)` and
  `sin(a)` are the step across and down for that angle, a pixel long; `speed` makes it longer.
- Each frame a spark moves by `go`, and `go *= 0.96` slows it: sparks burst out fast and drift to a stop.
  Its color goes by its life: white (7) when it's new, then yellow (10), orange (9), and red (8) as it
  dies.
- **The trail:** a spark each frame from behind the ship, going left and a little up or down, short-lived.
- `pc.btnp(.a)` is 1 the frame Ⓐ is pressed, and held, again every 4th frame after a
  moment: tap for a shot, hold for a stream. (`pc.btn(.a)` says it's held, every frame.)
- A shot's place is on the screen, like yours; to ask about rock, `rockAt` gets its place in the level,
  `camera` added, at its middle.


Back: [4. Flying through it](4-flying-through.md)

[Star Run](README.md)

Next: [6. Enemies, from the map](6-enemies.md)
