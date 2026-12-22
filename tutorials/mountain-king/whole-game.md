# Mountain King: the whole game

All of `mk.rio`, as it is after step 7:

```rio
# Mountain King: notes fall down four lanes;
# press each lane's arrow as its note crosses
# the line
import songs as s

# the song: its sounds and tables (Blob: as
# Songs says, at its top right)
room: Blob[4000]
tune := s.Song{buffer = room[], voice = 1}
_ = tune.load("mk.rsong")

# a note to hit: its lane, when (seconds from
# the song's start), and how it went
Note :: struct
  lane: Int
  at: Float
  done: Int # 0 to come, 1 hit, 2 missed
end
MOST :: 200
notes: [MOST]Note
count := 0

# a note's lane, by its pitch: low to high, left
# to right
laneOf :: proc(shift: Int) -> Int
  if shift <= 1 do return 0
  if shift <= 3 do return 1
  if shift <= 6 do return 2
  return 3
end

# the melody's notes: track 1's uses, in order
for u in 0..<tune.uses
  if tune.useTrack(u) != 0 do continue
  p := tune.usePattern(u)
  first := tune.patternFirst(p)
  last := first + tune.patternCount(p)
  for i in first..<last
    if count == MOST do break
    ticks := tune.placeTime(u, i)
    notes[count] = Note{
      lane = laneOf(tune.placeShift(i)),
      at = ticks.toFloat() / 120.0,
    }
    count += 1
  end
end

# each lane's button, left to right
keys := [4]pc.Button{.left, .down, .up, .right}
LEFT :: 100      # the lanes' left edge
WIDE :: 30       # a lane's width
LINE :: 200      # the line to hit them on
FALL :: 120.0    # pixels a second
HIT :: 0.1       # seconds off: still a hit
PERFECT :: 0.04  # seconds off: perfect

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


[Mountain King](README.md)
