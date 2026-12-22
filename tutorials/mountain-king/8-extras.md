# Mountain King: 8. Extras

Ideas to take it further, each on its own.

## A sound for each hit

The song holds only the sounds it plays (0 to 4), so the hit sound comes from `mk.rsound` itself. Snippet
writes the code for it: in Sound, with `mk.rsound` saved, Ctrl+Shift+P and "Open a code snippet" opens it in
Edit. Copy it into the game under `_ = tune.load("mk.rsong")` (all but its `import` line, which the game
has):

```rio
# mk.rsound, sounds 0 to 5: mk.sound(voice, n)
mkNotes: Blob[768]
mk := s.Song{notes = mkNotes[]}
_ = mk.loadSounds("mk.rsound")
# its sounds by name: mk.sound(-1, Sounds.lead)
Sounds :: enum
  lead
  bass
  kick
  snare
  hihat
  hit
end
```

`Sounds` is an enum of the sounds' names, in order, so each is its sound's number: `Sounds.hit` is 5.
In `press`, after `lit[b] = pc.appTime()`, add:

```rio
  mk.sound(-1, Sounds.hit) # (on a free voice)
```

`-1` asks for a free voice, so the song plays on underneath.

## A high score, kept

`save:` is a folder of the game's own that stays between runs. Under `best := 0` add:

```rio
record := 0      # the best score yet, kept
kept: Blob[..12]  # (as text)
if pc.fileRead("save:record", kept) > 0
  record = kept.asString().toInt() or 0
end
```

and in `update`, replace the last line (`if count > 0 and now > over do state = .done`) with:

```rio
  if count > 0 and now > over
    state = .done
    if score > record
      record = score
      kept.clear()
      _ = kept.print(record)
      text := kept.asString()
      _ = pc.fileWrite("save:record", text)
    end
  end
```

Then show `record` on the title screen, as the score is shown while playing.

## A drum fill, in triplets

Before the last rush, a fill: three snare hits in a beat instead of two. In Songs, in the beat's pattern,
put the cursor on a beat's first step, pick the snare (Alt+S, 3), and press Shift+Enter: the beat split in
three, the sound placed at each third. Since the beat's one bar used over and over, make a copy for the
fill: in the song, on the last beat use, C copies its pattern to one of its own (then change that one).

## A big ending

The last theme's last A, held longer: in its roll, on that note, `]` till it says "held a whole". The lead
loops while it's held, and plays its tail as the hold ends. A crash on the beat track: a long noise sound
(made in Sound, a few notes fading out), placed on the last step.

## Easier, or harder

- Make `HIT` and `PERFECT` bigger for an easy game, smaller for a hard one.
- Easy mode: only the notes on a beat (`tune.placeStep(i) % 2 == 0`), skipping the rest when reading them.
- `FALL` faster spreads the notes out: easier to read, less time to see them coming.

## Late screens

A screen shows a frame or so after the game draws it, and sound has its own delay, so presses can feel
early or late. Add a constant, `LATE :: 0.03` say, subtract it in `press` (`at := ... - started - LATE`),
and try values till hits feel right on your Rinc.

## Your own song

Everything comes from the song: write another (any meter, any speed, any number of uses), save it as
`mk.rsong`, and it's a new level. `laneOf` might want new numbers for its notes' range.


Back: [7. How it feels](7-feel.md)

[Mountain King](README.md)
