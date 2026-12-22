# Mountain King: 7. How it feels

Last, a title to start from, the lanes lighting up when hit, and an end with the best combo; Ⓐ plays
again. Ⓐ is a button, drawn so by `pc.print` (V on the keyboard, A on a controller): Edit types it with
Ctrl+Shift+A, as Ⓑ Ⓧ Ⓨ with B, X and Y.

Replace everything from `_ = tune.play(0, false)` down to the end with this:

```rio
State :: enum
  title
  playing
  done
end
state := State.title
started := 0.0   # the app's time the song began
score := 0
combo := 0
best := 0
said := ""       # how the last press went
saidAt := 0.0
lit: [4]Float    # when each lane was last hit

start :: proc()
  for n in notes do n.done = 0
  score = 0
  combo = 0
  best = 0
  _ = tune.play(0, false)
  started = pc.appTime()
  state = .playing
end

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
  lit[b] = pc.appTime()
  if abs(notes[near].at - at) < PERFECT
    score += 2 * combo
    said = "perfect"
  else
    score += combo
    said = "good"
  end
end

update* :: proc()
  if state != .playing
    if pc.btnp(.a) == 1 do start()
    return
  end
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
  over := notes[count - 1].at + 2.0
  if count > 0 and now > over do state = .done
end

draw* :: proc()
  pc.cls(1)
  if state == .title
    pc.print("Mountain King", {121, 80}, 7)
    pc.print("press Ⓐ", {137, 120}, 6)
    return
  end
  now := pc.appTime() - started
  for b in 0..<4
    x := LEFT + b * WIDE
    c := 5
    if pc.appTime() - lit[b] < 0.1 do c = 7
    pc.rect({x, 0}, {WIDE - 2, 240}, 0)
    pc.rect({x, LINE}, {WIDE - 2, 3}, c)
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
  if state == .done
    line.clear()
    _ = line.print("best combo ", best)
    pc.print(line.asString(), {109, 110}, 7)
    pc.print("press Ⓐ", {137, 124}, 6)
  end
end
```

- `State` is what the game's doing: the title, playing, or done. `update` and `draw` each do what the
  state wants: on the title or at the end, Ⓐ starts the song again (`start`, which resets the notes and
  the score).
- `lit` keeps when each lane was last hit, and `draw` lights its line for a tenth of a second.
- The song's done two seconds after its last note.

That's the game. [The whole game](whole-game.md) has all of it in one place.


Back: [6. Hitting them](6-hitting.md)

[Mountain King](README.md)

Next: [8. Extras](8-extras.md)
