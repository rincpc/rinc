# Sound

A Rinc mixes 16 voices, numbered 0 to 15, into 48,000 frames a second of 16-bit stereo. Each voice plays
sound data straight from the app's memory, reading it as it plays, or notes, on [the synth](#the-synth).
(The Fruit Jam mixes on its second core, beside the HDMI, so sound takes none of an app's time: 16 synth
voices at the synth's starting rate take about 40% of that core's; at its top rate, smoothed, three times
the work a voice, so 16 of those would be too much, and the sound would break up. `pc.audioLoad` says.)

## The procs

Each proc takes a voice number first; a number outside 0 to 15 does nothing (and `soundPlaying` gives 0).

| proc | |
|---|---|
| `pc.sound(v, data, s)` | play `data` from its start, once, full volume, centered, with no loop, in place of whatever `v` was playing, as `s`, a `pc.Sound`, says: `bits` 16, 8 or 4 (0: 16), `channels` 1 or 2 (0: 1), else nothing happens, and `rate` frames a second (0: 16000) |
| `pc.soundWav(v, data) -> Int` | play a WAV file's sound data at the file's own rate, as `sound` would; 1 if it could, 0 if the file isn't one it plays |
| `pc.soundSet(v, setting, value)` | one of `v`'s settings, a `pc.SoundSetting` (below), from now on: `pc.soundSet(v, .volume, 0.5)` |
| `pc.soundLoop(v, start, stop)` | on reaching frame `stop`, go on from frame `start`; `stop` past the end is the end; `stop` 0 or less, or `start` not before `stop`, ends any loop: a sound held round its loop let go, it carries on past the loop's end and plays its tail to its end (on the synth, the notes after the loop, when they were given) |
| `pc.soundStop(v)` | stops (on the synth, fading out, as after its last note) |
| `pc.soundSeek(v, at)` | on from frame `at` (on the synth, note `at`), as it plays; past the end, the last |
| `pc.audioLoad() -> [2]Int` | how much of its time mixing takes, in percent: on average and at most, since last asked; `{-1, -1}` where it isn't measured (the board measures it: it mixes on its second core, with the HDMI, so its share is that core's, not the app's) |
| `pc.soundPlaying(v) -> Int` | 1 while `v` plays, else 0 |
| `pc.synth(v, notes, speed)` | play `notes` on the synth, from the first, each `speed` 120ths of a second (1 to 255), full volume, centered, with no loop, in place of whatever `v` was playing; fewer than 4 bytes of notes stops `v` |
| `pc.synthMake(out, notes, speed) -> Int` | the samples `synth` would make, added to `out` instead: 16-bit, little-endian, with voice -1's settings (below), until the notes end or `out` is full; how many. `speed` 0: on from where the last one stopped (its next sample, in the `notes` given now), so a sound longer than `out` holds can be made a piece at a time |
| `pc.synthWave(w, cycle)` | wave `w`, 8 to 15, for every voice: one cycle of 16-bit little-endian samples, read as it plays; fewer than 2 samples: silent (to start) |

A voice's settings, each a `Float`, the value given (outside its range: the nearest end):

| setting | |
|---|---|
| `.rate` | frames a second from now on, from 0 (paused) to 768,000 |
| `.volume` | from 0 to 1 |
| `.pan` | from -1 (left only) through 0 (both, full) to 1 (right only) |
| `.synthRate` | samples the synth makes a second, from 8,000 to 48,000 (16,000 to start) |
| `.bend` | every pitch moved by that many semitones, from -96 to 96 (0 to start) |
| `.attack`, `.release` | seconds the volume heard takes to rise, and to fall, about 2/3 of the way to a note's: from 0 (at once) to 10 (0.0062 to start) |
| `.smooth` | more than 0: the saw, square and pulse smoothed where they jump, and the noise gliding from each value to the next (softer: a "shh"); 0: not (to start) |

The synth's settings (`.synthRate` to `.smooth`) are a voice's own, kept from one `synth` to the
next, and a voice playing on the synth changes as they're set. Voice -1's are `synthMake`'s. An app
starts with every setting as above, and no waves of its own.

## Sound data

A frame is one sample for each channel; stereo samples come left first.

- **16 bits:** signed, little-endian.
- **8 bits:** signed, one byte each.
- **4 bits, IMA ADPCM,** laid out as in WAV files (format 0x11), in blocks of 256 bytes for each channel
  (256 mono, 512 stereo). A block starts with each channel's first sample (16 bits) and step index (a
  byte, then a byte of 0), then 4-bit codes: for mono, in byte order, the low half of a byte first; for
  stereo, 4 bytes (8 codes) of the left channel, then 4 of the right, and so on. A 256-byte mono block is
  505 frames.

`soundWav` plays WAV files with 16-bit PCM or IMA ADPCM (any block size), mono or stereo. It reads the
`fmt ` and `data` chunks, and plays what there is of a cut-short file. (WAV's 8-bit samples are unsigned,
so it doesn't take those.)

The number of frames is the data's length divided by the bytes a frame takes (rounded down), or for ADPCM
the frames its blocks hold.

## Mixing

A voice moves through its data at `rate / 48000` frames for each frame of output, and takes the value
between the two nearest frames in a straight line. A mono voice plays on both sides. Its volume and pan
scale each side: left by `volume * (1 - pan)` when `pan` is above 0, right by `volume * (1 + pan)` when
it's below 0, and each side by `volume` otherwise. The voices are added together, scaled by the Rinc's
own volume (where it has one), and cut off at the 16-bit range.

Changing a voice's data while it plays changes what's heard. A voice that reaches the end of its data
without a loop stops.

## The synth

On the synth, a voice plays notes: 4 bytes each, the same as Sound's (`studio/sound`).

| byte | |
|---|---|
| pitch | 0 is C1 (32.703 Hz), and each step a semitone up: `32.703 * 2^(pitch / 12)` Hz, so 12 is C2, 36 C4 (middle C, 261.63 Hz), 45 A4 (440 Hz), up to 107, B9 (above it: 107; bent below 0: 0). Sound's notes go from 0 to 75, D#7 |
| wave | 0 triangle, 1 tilted (a triangle up slowly, down fast), 2 saw, 3 square, 4 pulse (a quarter up), 5 organ (a triangle and its octave), 6 noise (a new value 8 times a cycle), 7 phaser (two triangles 0.7% apart), 8 to 15 the app's own (`synthWave`); only the low 4 bits count |
| volume | 0 (silent) to 7 (full); only the low 3 bits count |
| effect | 0 none, 1 slide (from the note before, its pitch and volume, across the note), 2 vibrato (a quarter tone either way, 7.5 times a second), 3 drop (the pitch down to 12, C2, across the note; from a note below it, to 0), 4 fade in, 5 fade out, 6 a fast arpeggio (the four notes of its group of 4, 30 a second), 7 a slow one (15 a second); 8 and up none, kept for effects to come |

Pitch 0 was C2 (65.406 Hz) until 2026-12, Sound and Songs calling it C0: an app that writes notes'
pitches itself adds 12 to what it wrote for them to sound as they did. Sound's files (`.rsound`) are
converted once each by `tools/pitches.py`, which adds 12 to every note's pitch; songs (`.rsong`)
don't change, a placement's pitch being a shift from its sound's main note.

It makes `rate` samples a second (`.synthRate`), as it plays, and they're mixed as any sound's at that
rate. A note lasts `speed * 133 * rate / 16000` samples, so the same time at any rate (a note partway
along when the rate changes stays as far along). Each sample is the wave at the note's pitch plus the
bend, at the volume heard, times 10,240: a synth wave's peak is near its average, so this is about as
loud as recorded sound peaking at full scale. The volume heard moves toward the note's by
`1 - e^(-1 / (seconds * rate))` of the way each sample, `seconds` being the attack while it rises and
the release while it falls (`.attack` and `.release`; to start, 1% a sample at 16,000), so changes don't
click. At full volume, the triangle and the saw reach 10,240 and 7,168, the square and the pulse
5,120, and an app's wave its own samples times 10,240 / 32,768. After the last note, it fades out
over 50 ms or 5 releases, whichever is longer, and stops.

An app's wave is read where the cycle is, in a straight line between its two nearest samples (after
the last, the first). Smoothing (`.smooth`) is PolyBLEP: within a sample's step either side of a
jump, the wave is rounded off, so the jump's overtones too high for the rate mostly don't come back as
false tones lower down. On the noise, it's a straight line from each of its values to the next, in
place of holding each: softer, its highs taken off.

On a synth voice, `soundLoop`'s `start` and `stop` are notes, `.rate` speeds it up or slows it
down as a whole (16,000 is as it is, at any `.synthRate`), and the rest are the same. Volume and pan
changes ease in within 64 frames of output. Changing the notes while they play changes what's heard.

## Songs

Rinc plays a song as studio's Songs makes it, on its own once started, so a game calls nothing each
frame: rinc's `songs` library reads the files and calls these, one song at a time.

| proc | |
|---|---|
| `pc.songPlay(v, room, notes, patterns, uses, from, how)` | play the song in `room`'s tables, its sounds' notes in `notes`, from use `from` (its track; the others where they'd be then), on voices from `v` on; `how`: 1 just that use (its track alone), 2 round again from the first at its end, from bit 8 on how many voices it may take (0: 8), and from bit 16 on the step of `from`'s pattern to start at (0, or past its end: its start); in place of the song playing |
| `pc.songStop()` | its voices fading out, as after a sound's last note |
| `pc.songPause(on)` | 1 holds it where it is (its voices silent), 0 goes on |
| `pc.songLevers(shift, volume, speed)` | semitones (-96 to 96), eighths (0 to 8), percent (1 to 400) over the whole song: shift and volume at once, speed from the next placements on |
| `pc.songAt() -> [3]Int` | the use playing in the track it was started from, its time round (from 0), and how far into its pattern, in thousandths (that track ended, the others on: its last use, 1000); `{-1, 0, 0}` when none plays |
| `pc.freeVoice() -> Int` | the first voice not playing and not the song's (-1: none): a game's sounds there, never in the song's way (the songs library's `sound(-1, n)` takes one so) |

`room` is the songs library's to lay out, and it changes with the library and Rinc together: an app plays
songs through the library (`s.Song`), not by filling a room itself. As it is now, it holds, from its start: the patterns, 6 bytes each (its steps; a step's length, in 120ths of a
second; its first placement, 2 bytes, low first; how many it has; its meter, its steps a beat plus 16 times
its beats a bar: only Songs' and a game's to read, not the player's); then the uses, 11 bytes each (its
pattern; its shift and its shift at its end, each plus 64; its volume and at its end, in eighths; its
speed, in percent, 2 bytes, low first; its marks, 1 a loop begins, 2 a loop ends, 4 the song stops, and
its track times 16, 0 to 7; how many times it's played over; its pan and its pan at its end); then the
placements, 9 bytes each (its step; its channel, 0 to 7; its sound; its shift plus 64; its volume, in
eighths; its speed, or 0 for its sound's; its hold, in steps, or 0; its pan; how far past its step it
starts, in 120ths of a step, 0 to 119), each pattern's in order of their starts (the library puts a file's
so, whatever order its lines are in). Its sound is its number in the row of all the song's sounds: the song's own file's first,
then each file a pattern picks of its own, just the sounds the song places from it (the songs library
lays them out so, and `notes` holds them in that order). A pan
is a signed byte, -8 to 8, eighths of the way left or right, 0 the center: a placement's and its use's
(ramped across its times round, as shift and volume are) added. Then, for each sound the song plays, from 0, its speed and its loop's start and end, 3 bytes (the start plus 128: the sound smoothed, played so whatever its voice's `.smooth`).
`notes` holds the sounds' notes, 128 bytes a sound (32 notes of 4 bytes, as the synth takes them).

A song's uses are in tracks, played side by side (a drum beat in one, the melody's patterns in another):
each track its uses in the table's order, in turn, as below, with its own loops; a stop mark in any
ends the song, and the song ends when every track has. The tracks take voices in order: track 0's
channel `c` on voice `v + c` (its pattern's highest channel, plus one, the voices it takes), a later
track's after the tracks before it, just the channels its pattern uses (a bass on channel 6 alone takes
one voice), worked out again as a track's pattern changes; a channel past the song's
voices is dropped (silent). So the first track's are never dropped.

Time goes in ticks of 1/120 s, kept by the mixer. At its step (and its part of a step past it: 40 of 120
a third of the way into the step, so the next tick at or after that) a placement starts on its channel's voice
as `pc.synth` would play its sound, its notes as long as its speed (scaled by its use's speed and the
speed lever), to its last note heard, round its loop, inside its bounds: until its hold is up (counted
from where it starts), the next placement on its channel starts, or its pattern ends, whichever's first.
A sound with a loop goes round it while another time round and its tail (the notes after the loop) fit
before then, else it's let go: on reaching the loop's end it carries on past it, its tail played to its
end, so it ends inside its bounds. Whatever's still heard at them (a sound too long for them) fades out
at once. Its pitch moves by its shift, its use's (ramped
across all its times round) and the shift lever's; its volume is its own times its use's (ramped) times
the volume lever's. At a pattern's end, the next time round, or the next use: after a loop's end, back to
the use where it began; after a stop, or the last use, the song ends (or, as `how` 2 says, starts
again). Rinc reads both as it plays, an app's changes too, and checks every index against them.

### The songs library's Song

A `Song` (`import songs as s`) is a class
([Rio's](https://contextfreeinfo.github.io/rio/spec/modules.html#classes)): a game gives and reads the
fields marked `*`, and the rest (where its tables are in `room`, its sounds' speeds and loops, its files
of sounds, the levers) are the library's own, read through its procs. A `Song` zeroed, or given only
its room, has nothing loaded.

```rio fragment
Song* :: class
  buffer*: static Blob    # the app's, one Blob for the sounds' notes and the song (or notes and room apart)
  notes*: Blob            # the app's: the sounds' notes, 128 bytes a sound (s.SOUND_BYTES)
  room*: Blob             # the app's: patterns, uses, placements, its sounds' speeds and loops
  voice*: Int             # the first of its voices
  voices*: Int            # how many it may take, from voice on (0: 8)
  whole*: Bool            # every file's sounds read whole, 32 each (an editor's, to pick from)
  tracks*: Int            # as read: its tracks, patterns, uses, placements, channels (the highest, plus one),
  patterns*: Int          # sounds read, and files of sounds (1 its own, more when a pattern picks its own)
  uses*: Int
  places*: Int
  channels*: Int
  sounds*: Int
  banks*: Int
  hasSounds*: Bool        # its file of sounds read
  soundsPath*: Blob[..96] # its file of sounds, as the song names it
  playing*: Bool          # as tick keeps them: playing, round and round (loop), the use playing, its
  looping*: Bool          # time round (from 0), and how far into its pattern, 0 to 1
  playUse*: Int
  playRep*: Int
  playPart*: Float
  ...                     # (the library's own)
end
```

| | |
|---|---|
| `levers() -> s.Levers` | its levers as they are: `shift`, `volume` and `speed` (`setShift`, `setVolume`, `setSpeed` change them) |
| `soundSpeed(n) -> Int`, `soundLoop(n) -> Range` | sound `n`'s speed (120ths of a second a note), and its loop: its notes looped, `from..<to` (empty, `len()` 0: none) |
| `soundSmooth(n) -> Bool` | whether sound `n` is smoothed (Sound's Smooth: its noise glides, its saw, square and pulse are rounded where they jump), as it plays, alone (`sound`, which sets its voice's `.smooth` so) or in a song |
| `soundName(n) -> String` | sound `n`'s name, as Sound gave it (`""`: none, or `n` not read), read from its file as it's asked for: good until the next call |
| `soundNamed(name) -> Int` | the first sound read with that name, by its number, as `sound` takes it (-1: none), read from the files the same way |
| `roomNeeds() -> Int`, `roomFor(notes) -> Int` | the room it needs after its sounds' notes: its tables, and a speed and loop for each sound it plays (`roomFor`: for `notes` bytes of notes, an editor's own count) |

### Sounds' names

Sound names a sound (`kick`, `lead2`: up to 15 letters, digits and `_`, `s.SOUND_NAME`), at the end of its
line in its file, after its smoothing: a space, then the name. The library keeps no names: they take no
room, a song's or a game's sounds. `soundName` and `soundNamed` read them from the sounds' files when
they're called, a line at a time (on from the last line read, when the next asked for is after it), so
they're slow: a game says its sounds in its code with an enum (Snippet gives one, its values the sounds'
numbers), and finds one by its name as it runs only now and then:

```rio fragment
import songs as s
fxNotes: Blob[512]                     # (sounds 0 to 3)
fx := s.Song{notes = fxNotes[]}
_ = fx.loadSounds("fx.rsound")
kick := fx.soundNamed("kick")          # (-1: none named so; read from fx.rsound)
fx.sound(-1, kick)                     # (on a free voice)
log(fx.soundName(kick))
Sounds :: enum                         # (Snippet's, for fx.rsound)
  kick
  sound1                               # (one without a name: its number's)
  lead
end
fx.sound(-1, Sounds.lead)
```

### The songs library's timing

A song's file can give each pattern a meter (`meter 3 4`: steps a beat, beats a bar; none: 4 and 4) and a
placement a start past its step (a 9th number, in 120ths of a step: 40 and 80 for a triplet's second and
third in a pattern of 4 steps a beat); both are read as their default when they're absent (studio's Songs'
help, "A song's file"). The library (`import songs as s`) reads them as `patternBeat(p)`, `patternBar(p)`
and `placeOffset(i)`, and says when things are heard, in ticks (1/120 s) from the song's start, its uses in
each track played straight on (round a loop, the uses there are heard again at these same times):

| | |
|---|---|
| `useStart(u) -> Int` | use `u`'s start: its track's uses before it, each all its times round, at their speeds and the song's |
| `placeTime(u, i, rep?) -> Int` | placement `i` (one of use `u`'s pattern's: from `patternFirst(p)`, `patternCount(p)` of them) as use `u` plays it, its time round `rep` (from 0): its step and part of a step, at its step's length, its use's speed and the song's |
| `now() -> Int` | the song's time now (-1: it isn't playing), as `placeTime` counts it: to a thousandth of the use playing's pattern (`pc.songAt`'s) |

A rhythm game's notes are the placements, each at its `placeTime`, and a press is in time when it's near
`now()`.
