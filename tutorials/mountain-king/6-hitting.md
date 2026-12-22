# Mountain King: 6. Hitting them

Each lane gets an arrow: left, down, up, right. A press looks for a note in its lane close to the line.

A frame is a sixtieth of a second, and a press can come anywhere in one; a note too. So the game asks
**when** the press came: `pc.pressTime(button)` is the time of that button's latest press, in seconds on
`pc.appTime()`'s clock, exact to a millisecond or so, whatever the frame rate. The difference from the
note's time says how close it was.

Replace everything from `LEFT :: 100` down to the end with this:

```rio
# each lane's button, left to right
keys := [4]pc.Button{.left, .down, .up, .right}
LEFT :: 100      # the lanes' left edge
WIDE :: 30       # a lane's width
LINE :: 200      # the line to hit them on
FALL :: 120.0    # pixels a second
HIT :: 0.1       # seconds off: still a hit
PERFECT :: 0.04  # seconds off: perfect

_ = tune.play(0, false)
started := pc.appTime() # the app's time it began
score := 0
combo := 0
best := 0
said := ""       # how the last press went
saidAt := 0.0

# lane b's button pressed: the nearest note
# waiting in its lane, if it's close enough
press :: proc(b: Int)
  at := pc.pressTime(keys[b]) - started
  near := -1
  for i in 0..<count
    n := notes[i]
    off := abs(n.at - at)
    if n.lane != b or n.done != 0 do continue
    if off >= HIT do continue
    if near < 0 or off < abs(notes[near].at - at)
      near = i
    end
  end
  saidAt = pc.appTime()
  if near < 0
    combo = 0
    said = "miss"
    return
  end
  notes[near].done = 1
  combo += 1
  best = max(best, combo)
  if abs(notes[near].at - at) < PERFECT
    score += 2 * combo
    said = "perfect"
  else
    score += combo
    said = "good"
  end
end

update* :: proc()
  for b in 0..<4
    if pc.btnp(keys[b]) == 1 do press(b)
  end
  now := pc.appTime() - started
  for n in notes[0..<count]
    if n.done == 0 and now - n.at > HIT
      n.done = 2  # gone past: missed
      combo = 0
    end
  end
end

draw* :: proc()
  pc.cls(1)
  now := pc.appTime() - started
  for b in 0..<4
    x := LEFT + b * WIDE
    pc.rect({x, 0}, {WIDE - 2, 240}, 0)
    pc.rect({x, LINE}, {WIDE - 2, 3}, 5)
  end
  for n in notes[0..<count]
    y := LINE - ((n.at - now) * FALL).toInt()
    if n.done == 0 and y > -10 and y < 240
      x := LEFT + n.lane * WIDE + 4
      c := 10 + n.lane # (a color a lane)
      pc.rect({x, y - 3}, {WIDE - 10, 6}, c)
    end
  end
  line: Blob[..40]
  _ = line.print("score ", score)
  _ = line.print("  combo ", combo)
  pc.print(line.asString(), {4, 4}, 7)
  if pc.appTime() - saidAt < 0.5
    pc.print(said, {LEFT + 40, LINE + 12}, 7)
  end
end
```

- `HIT` and `PERFECT` are how far off a press can be, in seconds: a tenth is easy, four hundredths is
  tight. Make them smaller for a harder game.
- `press(b)` finds the nearest note waiting in lane `b` within `HIT`; none is a miss.
- A note that passes the line by more than `HIT` unhit is missed (`done` 2): the combo's broken.
- The score grows by the combo: hits in a row are worth more, perfect ones twice.

Run it, and play along.


Back: [5. Notes falling](5-falling.md)

[Mountain King](README.md)

Next: [7. How it feels](7-feel.md)
