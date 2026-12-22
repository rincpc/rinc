# Gem Hunt: 9. Smooth steps, a walk, and sparkles

The game works. Now some fun: you slide from cell to cell instead of jumping, your feet move as you
walk, and each gem bursts into sparkles.

**Smooth steps.** Keep where you're drawn apart from where you are: `shown`, in pixels, slides toward
`at * 8`, 2 pixels a frame, and a new step waits till it gets there. Add after `at := {1, 1}`:

```rio
shown := at * 8   # where you're drawn, in pixels
youStepping := {6, 0}
```

At the start of `update` (after its first line), add:

```rio
  # sliding to where you are: 2 pixels a frame
  if shown != at * 8
    shown += clamp(at * 8 - shown, -2, 2)
    return
  end
```

**The walk.** In `draw`, in place of `level.sprite(0, you, at * 8)`:

```rio
  # mid-step: the other foot
  sprite := you
  if (shown.x + shown.y) % 8 >= 4
    sprite = youStepping
  end
  level.sprite(0, sprite, shown)
```

Halfway across a cell, the sprite is the other one: the feet move. Change the Blob for the sheet if Paint
says (sprite 6 makes the sheet 56 wide: 467, with its 3 sprites' flags).

**Sparkles.** A dozen dots fly out from each gem, fall, and fade. Each has a place, a speed and a life,
in arrays. Add before `step`:

```rio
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
```

In `step`, after `tune.sound(0, Sounds.gem)`, add `sparkle(at * 8)`. At the very start of `update`, before
everything (so sparkles fly even while you slide, or after you've won):

```rio
  # the sparkles fly on, and fall
  for i in 0..<SPARKS
    if sparkLife[i] > 0
      sparkAt[i] += sparkGo[i]
      sparkGo[i].y += 0.05
      sparkLife[i] -= 1
    end
  end
```

And in `draw`, after drawing you:

```rio
  for i in 0..<SPARKS
    if sparkLife[i] > 0
      c := 7 + sparkLife[i] % 3
      pc.pset(sparkAt[i].toInt(), c)
    end
  end
```

- `cos` and `sin` of each spark's angle send the twelve round a circle; `- 0.5` sends them up a little
  first, and `+ 0.05` each frame pulls them down: gravity.
- `dice` is a `Random`, a stream of random numbers: `dice.float()` from 0 to 1, `dice.within(0..<15)` a
  whole number from 0 to 14. So each burst differs a little.
- `7 + sparkLife[i] % 3` cycles each spark through colors 7, 8 and 9 (white, red and orange) as it
  flies: it twinkles.


Back: [8. Sound and music in the game](8-sound-in-game.md)

[Gem Hunt](README.md)

Next: [The whole game](whole-game.md)
