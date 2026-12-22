# Mountain King: 5. Notes falling

Now the game. Open `/projects/mk/mk.rio` in Edit (Files: the project's folder; or Home, then Edit, then
Ctrl+O). It's one line so far. Select it (Ctrl+A) and type this over it:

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

LEFT :: 100      # the lanes' left edge
WIDE :: 30       # a lane's width
LINE :: 200      # the line to hit them on
FALL :: 120.0    # pixels a second

_ = tune.play(0, false)
started := pc.appTime() # the app's time it began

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
end
```

What it does, from the top:

- **The song:** `import songs as s` brings in Rinc's songs library, as `s`. A `Song` keeps the song's
  sounds and tables in a `Blob` you give it: as big as Songs said at its top right (more is fine). `load`
  reads `mk.rsong`, and the sounds file it names, from the project's folder.
- **The notes:** each a `Note` (its lane, when it comes, and how it went), in an array of 200 at most.
- **Reading them from the song:** a use is a pattern played; `useTrack` says which track (0 the first),
  `usePattern` which pattern. A pattern's notes (its placements) are numbered from `patternFirst`, and
  there are `patternCount` of them. `placeTime(u, i)` is when note `i` sounds in use `u`, in ticks from the
  song's start (120 a second), with every use's speed counted in. `placeShift(i)` is its pitch: the
  semitones from the sound's own note, so the theme's B3 is -1, its B4 11.
- **Lanes:** `laneOf` sorts the pitches into four bands, low to high, left to right.
- **Falling:** `pc.appTime()` is the seconds since the game started; `started` keeps it as the song
  began, so `now` is the song's time. A note `at` seconds is `(at - now) * FALL` pixels above the line.

Run it (F5): the song plays, and its notes fall, each reaching the line as it sounds. Esc comes back.

![The game: notes falling in four lanes toward the line](falling.png)

If the notes fall but there's no sound, Sys+O shows the log: the songs library says there why a song didn't
load (its sounds file not found, say). If it says the room's too small, make `room` as big as Songs said. If a lane gets all the notes, your
theme may be in another octave: change `laneOf`'s numbers to your notes' shifts (Songs shows a note's
shift: put the cursor on it).


Back: [4. Faster and faster](4-faster.md)

[Mountain King](README.md)

Next: [6. Hitting them](6-hitting.md)
