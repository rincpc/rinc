# Sound

Sound (`studio/sound/sound.rio`) makes sound effects and short tunes out of notes, as PICO-8's sound
editor does. A file holds 32 sounds, each of 32 notes.

## Notes

A note is a pitch, a wave, a volume and an effect. The notes run across the screen, a column each, in
four lanes: its pitch (C1 to D#7, each octave's C marked and named), its volume, its wave (a color
each) and its effect (a mark each). The cursor is a column through all four; under the lanes, the note
at the cursor in words (`C#4`: C sharp in octave 4, just above middle C) and how long a note lasts.

Notes are named as music names them: C4 is middle C (261.6 Hz), A4 is 440 Hz, and C1, the lowest, 32.7
Hz. The pitch lane shows 64 of its 76 semitones at a time, from C2 to start: it scrolls to show the
sound's notes (all of them, where they fit) and the note at the cursor, and to the piano's octave as `<`
and `>` move it. A note past the rows shown is a faint line at their edge.

Tab moves from lane to lane (and on to the settings at the top), or Alt and a lane's letter goes straight
to it: Alt+P pitch, Alt+V volume, Alt+W wave, Alt+F effect. The lane focused is framed, and the line at
the bottom says what its keys do. In every lane:

| keys | |
|---|---|
| Left, Right | the note before, after |
| Up, Down | the lane's value at the cursor, a step: a pitch a semitone (Shift: an octave), a volume, wave or effect one more or less. On a silent note, Up enters one, where the piano is |
| 0 to 7 | set a volume, wave or effect; the cursor moves on |
| Delete, Backspace | silence the note |
| Enter | play the note alone |
| Shift+Left, Shift+Right | select a run of notes, from where the cursor was (below) |

### A run of notes

Shift+Left and Shift+Right select a run of notes, from the note the cursor was on to where it goes: it's
lighter behind them down every lane, edged in the pick's color, and the line under the lanes says which.
Left or Right alone (or another sound, or the mouse drawing) lets it go. On a run:

| keys | |
|---|---|
| Up, Down (pitch lane) | each note a semitone (Shift: an octave) from where it is, so a melody keeps its shape; a note at the top or bottom stays there; silent notes stay silent |
| Up, Down (volume lane) | each note's volume a step from its own, from 1 to 7 (a note gets quieter, not silent: Delete silences one) |
| Up, Down (wave, effect lanes) | the first note's next wave or effect, for every note in the run |
| 0 to 7 (wave, effect lanes) | that wave or effect for every note in the run (the cursor stays) |

In the pitch lane the keyboard is a piano too, entering a note and playing it, the cursor moving on. A
new note takes the wave and volume of the note before it. The piano is drawn under the lanes while the
pitch lane is focused, each key with its letter:

| keys | |
|---|---|
| Z S X D C V G B H N J M | C to B in the piano's octave (C4, middle C, to start) |
| Q 2 W 3 E R 5 T 6 Y 7 U | the octave above |
| `<` `>` | the piano an octave down, up (moving to a note moves it to that note's octave) |

The mouse draws in the pitch and volume lanes: pressing and dragging sets each note's pitch (a silent
note gets the wave and volume of the last note entered), or its volume. The other button silences notes.

| wave | |
|---|---|
| 0 tri | triangle: soft |
| 1 tilt | a triangle leaning over |
| 2 saw | bright |
| 3 sqr | square: hollow |
| 4 pulse | thinner |
| 5 organ | a triangle and its octave |
| 6 noise | for drums, hits and wind: higher is brighter |
| 7 phase | two triangles a little apart, beating |

| effect | |
|---|---|
| 0 | none |
| 1 slide | from the note before: its pitch and volume, to this one's |
| 2 vibrato | a quarter tone either way |
| 3 drop | the pitch falls away, to C2 (from below it, to C1) |
| 4 fade in | |
| 5 fade out | |
| 6 arp fast | the four notes of its group (0-3, 4-7, ...) in turn, quickly |
| 7 arp slow | the same, slower |

## A sound

The settings across the top, Tab or their letters to them, Left and Right to change them:

| setting | |
|---|---|
| Sound (Alt+S) | the sound picked, 0 to 31 (`-` and `=` too, from anywhere) |
| Name (Alt+N) | its name, typed: up to 15 letters, digits and `_`, from a lowercase letter (`kick`, `lead2`), so a game's code can say it by name (below). Others are left out as they're typed, and it says so; it says too if the name's one of Rio's words (`end`) or another sound's, which the code can't name |
| Speed (Alt+E) | how long each note lasts, in 120ths of a second (in milliseconds under the lanes) |
| Loop (Alt+L), to (Alt+T) | its loop: once it reaches the second note, it goes back to the first, until stopped ("off": no loop) |
| Smooth (Alt+M) | Space (or Enter) turns it on and off: the sound smoothed, as a game plays it too. Its noise glides from value to value (softer, a "shh"), and its saw, square and pulse are rounded off where they jump |

Under the lanes, while the pitch lane isn't focused, the file's 32 sounds: those with notes lit, the one
picked framed, a mark under each with a name; a click picks one. Under them, their names, with their
numbers, in order.

Space plays the sound, from its start (a mark under the lanes follows it), and stops it. A sound plays
up to its last note heard, or its loop. Esc stops it too. Opened from Songs' roll at a sound (its Ctrl+E),
Esc saves the file and goes back there, the song playing the sound as it is now.

| key | |
|---|---|
| Shift+Delete | clear the sound picked |
| Alt+Up, Alt+Down | the whole sound a semitone up or down (its silent notes stay as they are) |
| Alt+Shift+Up, Down | an octave up or down |

## Files, and games

| key | |
|---|---|
| Ctrl+S | save (Files picks where, the first time, a name or a whole path typed: Sound's own folder, `/save/sound`, to start) |
| Ctrl+Shift+S | save as |
| Ctrl+O | open |
| Ctrl+Tab, Ctrl+Shift+Tab | the file had before this one (the last 8 kept), or the one longest ago; while Ctrl's held, each Tab one further, letting go opens it (its name said as it goes) |
| Ctrl+W | close this file: out of the files had lately, the one before it opened (none left: a new one). Not saved: Ctrl+W again drops the changes |
| Ctrl+N | a new file, every sound empty (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |
| Ctrl+E | the sound picked as a WAV file: beside the file, its name and the sound's number (`tune-03.wav`) |
| Ctrl+R | the quality it plays and writes WAV files at: 16k (as PICO-8's), 16k smooth, 24k smooth, 48k smooth |
| Ctrl+C, Ctrl+V | copy a sound (its smoothing and name too), paste it into the one picked; with notes selected, copy just those, and paste them at the cursor (selected then). The copy's on Rinc's clipboard, so it's there in another file, and after Sound starts again |
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo, as far back as the sounds were started or opened (kept on the card: there after another app's run) |

A file is text: `rinc sound 1`, then a line a sound, its speed and loop, then its notes, in hex, then
`01` if it's smoothed, then a space and its name if it has one (a file with none smoothed or named is as
Sound always wrote it). A note's pitch is two digits, from 00 (C1) to 4b (D#7). A file saved before
December 2026 has every pitch 12 lower (its 00 was C2, which Sound called C0): Rinc's `tools/pitches.py`
converts it, once (a second time would move it another octave up). A WAV
file is IMA ADPCM (4 bits a sample, so small: about 8 KB a second at 16000 samples a second), at the
quality picked, and plays in a game with `pc.soundWav`:

```rio
wav: Blob[..100000]
_ = pc.fileRead("/save/sound/tune-03.wav", wav)
ok := pc.soundWav(0, wav[0..<wav.len()])
```

Or a game plays the sounds themselves, small, with Rinc's library, `songs` (as Songs plays them): it
gives it room for them, 128 bytes a sound, from the first to the last with a note heard, which Sound
shows at the top, left of the quality, as the `Blob` the game needs:

```rio fragment
import songs as s
notes: Blob[512]                          # (as Sound says: sounds 0 to 3)
sounds := s.Song{notes = notes[]}
if sounds.loadSounds("/save/sound/tune.rsound")
  sounds.sound(0, 2)                      # (sound 2, once, on voice 0)
end
```

A sound's name says it in the code: Snippet (below) gives an enum of the file's named sounds, in order,
each its number (`Sounds :: enum` with `kick`, `snare`...), so a game plays one as
`sounds.sound(-1, Sounds.kick)`; or the library finds it as the game runs, `sounds.soundNamed("kick")`
(-1: none), and says a sound's, `sounds.soundName(2)`.

## The code for a game

The command list's "Open a code snippet to play them" (Ctrl+Shift+P, then type "snippet") gives the
code a game needs to play sounds, as saved, from studio's Snippet: their notes' room, as many sounds as
the file has, their load, and an enum of their names. Edit opens it, a file of Snippet's (in its stash), to
copy from with Edit's own selection; Sys+Q comes back. Snippet's help says more.

## A controller

The d-pad moves along the notes and changes the lane's value, LB and RB move from lane to lane, A and B
change what's at the cursor up and down (A on a silent note enters one), and X plays the sound.

## How it makes sound

Rinc's synth plays the notes as Sound keeps them, 4 bytes each, making the sound as it goes:
`pc.synth(voice, notes, speed)` (see the sound guide). A game can play a sound's notes the same way,
without a WAV file. WAV files are made with `pc.synthMake`, a block at a time.

The quality is how many samples a second the synth makes, and whether the waves that jump (the saw,
square and pulse) are smoothed where they jump. A sound that's smoothed (its own Smooth) plays smoothed at
any quality; a game plays it so. The smooth qualities smooth every sound as Sound plays it, its noise
too, so a sound's noise is heard as a game plays it at 16k. At 16k, high notes on those waves have false tones in
them, lower than the note: smoothing takes most of them away, and more samples a second the rest. More
samples a second take more of the Fruit Jam's time, and make bigger WAV files.

## Every command

Ctrl+Shift+P, or the system key with P, lists every command, each with its key: typing narrows the
list, and Enter does the one picked.
