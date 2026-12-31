# Songs: patterns as piano rolls, arranged into a song (a plan, for review)

Status (2026-11-13): step 1 done, the songs library (rinc's library/songs.rio): version 2 songs read,
written and played (placements, uses with ramps, levers), version 1's converted, all its room the app's
(tests/song.py). Step 2 done too: Songs' two views, the song (its uses as blocks) and the roll
(a pattern's piano roll), its own tables saved as version 2 (studio/tests/songs.py). From rinc's ROADMAP, Priorities 2: a
pitch shift on each sound a song plays, kept in the song, so a tune needs no trip to Sound; piano roll
patterns, arranged into a song; up to 8 channels; fixed levels, no nesting.

## The three levels

- **Sound** (Sound's file, unchanged): 32 notes (pitch, wave, volume, effect), a speed, a loop.
- **Pattern** (a piano roll): sounds placed in time, each on a channel, at a pitch shift. Its length in
  steps, and how long a step is.
- **Song** (the arrangement): patterns in order, each use with its own shift, volume and speed, and
  ramps of shift and volume across it; loop and stop marks, as now.

Nothing nests: a pattern places sounds, a song places patterns. Repeats are the same pattern placed
again, and the song's loops.

## A pattern

| field | range | what |
|---|---|---|
| steps | 1 to 64 | its length |
| speed | 1 to 255 | a step's length, in 120ths of a second (a sound's speed counts the same way) |
| placements | up to 64 a pattern | the sounds placed in it |

A placement:

| field | range | what |
|---|---|---|
| step | 0 to steps - 1 | where it starts |
| channel | 0 to 7 | its voice (the roll colors them; the editor picks a free one) |
| sound | 0 to 31 | which of the file's sounds |
| shift | -48 to 48 | semitones, added to every note's pitch (clamped to the synth's 0 to 96) |
| volume | 0 to 8 | eighths of the sound's own (8: as Sound made it) |
| speed | 0, or 1 to 255 | 120ths of a second a note (0: the sound's own, as Sound made it) |
| hold | 0 to 64 | steps it plays at most (0: all its notes, or round its loop to the pattern's end) |

A placement ends at its last note, at hold, at the pattern's end, or where the next placement on its
channel starts.

## A song

Up to 128 uses of patterns:

| field | range | what |
|---|---|---|
| pattern | 0 to 63 | which |
| shift, shift at end | -48 to 48 | semitones on all its placements, ramped from one to the other across it |
| volume, volume at end | 0 to 8 | eighths, ramped the same way: fades in and out |
| speed | 1 to 400 | percent of the pattern's tempo (100: as written) |
| flags | b, e, s | a loop begins, ends (back to its begin), the song stops: as now |

Effects at each use, considered (the user, 2026-11-13: "at least consider"):

- Shift, volume and speed: in, as above.
- Ramps (envelopes) of shift and volume, start to end, a straight line across the use: in. They're
  worked out once a step (a pitch moves by whole semitones, a volume by eighths), so they cost nothing
  while playing (below).
- A speed ramp (slowing down at the end): later. Each channel plays at one speed (below), so it needs
  the synth to change speed partway.
- Ramps on placements too, and curves rather than lines: later, if wanted; the same mechanism.
- Pan (left, right), as the voices have it: later, cheap if wanted.

Levers on the whole song (the user, 2026-11-13), set in the file and changed by a game as it plays:

- shift (`tune.setShift(5)`): at once, through pc.synthBend on each of its voices (the synth bends
  every note it makes, without restarting them);
- volume (`tune.setVolume(0.5)`): at once, through pc.soundVolume on each of its voices;
- speed (`tune.setSpeed(...)`): from the next pattern (a channel's notes play at one speed).

So a game can raise the music's pitch as time runs out, or duck it under dialogue, with one call.

## Playing: each channel's notes worked out, then handed to the synth

The synth plays a voice's notes from the app's memory, each exactly on time, at one speed. So for
each use of a pattern the songs library writes each channel's notes for the whole pattern, one per
unit (the greatest common divisor of the pattern's step and its sounds' speeds on that channel: one
note a step, when they're all the same) into a buffer, then starts every channel at once with
pc.synth (as patterns start now):

- a placement's notes, at its speed, its shift and the use's (ramped) added to the pitch, its volume
  times the use's (ramped);
- silence (volume 0) where nothing plays.

Timing within a pattern is then the synth's: exact. Between patterns it's the frame's, as now
(within 1/60 of a second); a queue in the synth (the next notes, started on the last one's end) would
make it exact, later.

A repeated note doesn't restart (the synth eases to the same pitch and volume), so a slow plain note,
written as repeats of a finer unit, is seamless. A note with an effect is different: slide, drop and the fades run across one note,
so they'd run again on each repeat. Proposed: the first copy keeps the effect and the rest play its
end (for a slide, the note slid to; for a drop or a fade out, silence; a fade in, full volume);
vibrato and the arpeggios go on through the repeats (they follow time, not the note).

## Memory: all of it the app's, sized as it chooses

The Song struct holds views of the app's own Blobs, as it does the sounds' notes now, so each app
picks its room (the user, 2026-11-13: smaller or larger buffers as wanted); load says, as now, when a
song needs more than it was given (and Songs shows each need, at its top right):

| room | each | a small game's tune | Songs (all of it) |
|---|---|---|---|
| patterns | 4 bytes (steps, speed, first placement, count) | 4: 16 bytes | 64: 256 bytes |
| uses (the song's row) | 7 bytes | 8: 56 bytes | 128: 896 bytes |
| placements | 7 bytes | 100: 700 bytes | 4,096: 28 KB |
| channels' notes | 2 x channels x steps x 4 bytes | 4 x 32: 1 KB | 8 x 64: 4 KB |
| sounds' notes | 128 bytes a sound | 8 sounds: 1 KB | 32: 4 KB |

So a small tune costs about 3 KB, and only the songs library's code is fixed.

## The file

Text, read a line at a time (a game needs no room for it; read twice: counting, then filling), its
numbers decimal, a space between:

```
rinc music 2
sounds tune.snd
levers 0 8 100             (the whole song: shift, volume, speed in percent)
pattern 32 8               (steps, speed)
0 0 3 5 8 0 0              (step, channel, sound, shift, volume, speed, hold: a placement a line)
8 1 4 -12 6 32 0
pattern 16 8
...
song
0 0 0 8 8 100 b            (pattern, shift, shift at end, volume, volume at end, speed %, flags)
1 5 5 8 0 100 e            (a fade out, shifted up a fourth)
```

`rinc music 1` files still open: each of their patterns becomes a pattern with its channels' sounds
placed at step 0 at their own speeds (the pattern's step the speed of its longest sound, so its
length is exact), and the song plays each once, with their marks. Songs
writes version 2.

## Settled (the user left these to judgment, 2026-11-13)

1. Speed: one a pattern (a slow verse, a fast chorus), each use able to change it, and the song's
   lever over all.
2. A placed sound's speed: the sound's own to start (it plays as it was made in Sound), changeable in
   the roll. Each channel's notes are written at the finest unit its sounds and the pattern share, so
   sounds of different speeds play exactly (and old songs convert exactly).
3. More than 8 voices: later, if wanted.

## Songs' views (step 2: proposed 2026-11-13, the user's notes in)

- The song view, first: the uses as a row of blocks, each as wide as it plays, its pattern's number
  and name on it, its marks under it; the use at the cursor's fields (pattern, shift and shift at end,
  volume and volume at end, speed), the song's levers, and a small preview of its pattern's roll.
  Enter opens the pattern's roll; N a new pattern used after this one; D this use again (the same
  pattern: patterns are reused, not copied); C copies its pattern to a new one and uses that (the user:
  copying by hand, to vary one use); B, E, S the marks.
- The pattern view: a piano roll, time across (its steps), pitch up and down; each placement a bar from
  its step for as long as it plays, its sound's number on it, colored by channel, at its sound's first
  note's pitch plus its shift (a one-note sound sits at the note it plays; moving it up or down is its
  shift). Enter places the sound picked at the cursor, Delete takes one out, Shift with the arrows moves
  one; Esc back to the song.
- Fields the same way everywhere, by keyboard and controller: Tab picks one, [ and ] (or B and A)
  change it.
- Playing doesn't move the view: a playhead shows where it is; F follows it.
- Patterns are named (12 characters at most, the user: "we need to be able to name patterns"),
  kept on their line in the file (`pattern 32 8 chorus`), shown on their blocks and the roll.
- A sound's height in the roll, better than its first note (the user, 2026-11-13): its main note,
  each of its notes weighed by how long and how loud it plays (the first note only as a tie-break), so
  a sound with a short pickup note sits at the note it holds; the same note "root to C" would move.
  Kept with each sound in Sound's file (the user, 2026-11-13: saved, not worked out each time, and
  overridable): at the end of its line, past the 166 characters today's reader takes, so old files
  and old readers work both ways (none there: worked out from the notes). A synth sound's, worked out
  again on each save unless the person pinned their own; a sample's, measured once when it's brought
  in, and pinnable too (drums and noise have no clear pitch: a person's call wins).
- Pitch in half steps: the roll's rows are semitones, as notes' pitches and shifts are. Finer tuning
  (cents) isn't in a note; pc.synthBend takes fractions, so a fine-tune lever is possible later.
- Rounding: a synth sound's main pitch is one of its notes, so a whole semitone always. A sample's
  measured pitch is usually between two: kept exactly (in cents), placed in the roll at the nearest
  semitone, and played with its rate nudged by the cents left over, so it's in tune at every shift
  (Sound shows it as "A4 +12c").
- Later, room kept for it (the user: "making sure we have space for ideas"): copy and paste of
  placements between patterns, and of whole patterns between songs. The pieces travel as the file's own
  text (a pattern's line and its placements), so they paste anywhere a song is. Kept in Songs' stash
  (Songs starts again after Files opens another song), then the shared clipboard, once Rinc has one
  (rinc's ROADMAP: /rinc/clipboard). A pasted sound is a number in the song's sound file, so pasting
  between songs with different sound files keeps the numbers and says so.
- Later: a tracker view of the same patterns (channels as columns, steps as rows), beside the roll;
  the data and the file don't change for it.
- Consistent starting notes (the user's question): a "root to C" command in Sound, moving all a sound's
  notes so its first is C4, so instrument sounds line up in the roll and a shift of 7 is always a G.
  A root kept with each sound would be a file format change: not unless needed.

## Custom waveforms and samples

- Waves the app makes: the synth has them already. pc.synthWave(w, cycle) sets waves 8 to 15 from
  one cycle of 16-bit samples in the app's memory, and a note picks its wave by number. A cycle's
  pitch is just how fast it's read, so shifting it is exact and cheap: no FFT, and a note's length
  doesn't change. Sound doesn't offer them yet: drawing a wave in Sound, kept in its file, is the
  missing part (later: a Sound item). A cycle of 256 samples is 512 bytes.
- Samples (a recorded sound, a WAV): pc.sound plays them, at a rate (pc.soundRate). Shifted, they play
  faster or slower, so they get shorter or longer too, as in every tracker since the Amiga's: fine for
  drums and short instruments. Memory is the limit: a second at 16 kHz is 32 KB as 16-bit, 8 KB as
  IMA ADPCM (4 bits, which Rinc plays). Samples belong with sounds (the user, 2026-11-13): a sound in
  Sound's file is notes or a sample, made and heard in Sound, so patterns and songs place either the
  same way, and the song's player only asks a sound to play at a shift. Later, after the patterns.
  Shifting a sample without changing its length (an FFT's work, or a time-stretch): out of scope.
- Samples as part of a sound (the user, 2026-11-13: "instead of one of the builtin waveforms"),
  after samples as whole sounds: one of the app's waves (8 to 15, now each a single cycle from
  pc.synthWave) a whole sample instead, which a note using that wave plays at its pitch (the rate from
  the sample's main pitch), its volume and effect over it. So one sound can mix built-in waves and
  samples, and patterns and songs don't change. The synth would need: whether a new note starts the
  sample again (a struck key) or carries on (as a repeated note does now); loop points, to sustain a
  note longer than its sample; and the sample's main pitch, kept as above.
- A sample's pitch: none measured yet. Autocorrelation (a sample against itself, delayed: the delay
  that matches best is its period) finds its fundamental without an FFT, cheaply; Sound would show the
  note and offer the same "root to C", by its playback rate. With samples, later.
