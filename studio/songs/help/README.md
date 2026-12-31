# Songs

Songs (`studio/songs/songs.rio`) makes songs out of the sounds of a file of Sound's. A song is patterns
used in turn; a pattern is a piano roll, the file's sounds placed in time, each at a pitch, on one of 8
channels. A pattern can be used again and again, each use with its own shift, volume and speed.

A **step** is one slot of the roll's grid in time, as in a step sequencer (not a half or whole step of
pitch: pitch is in semitones). A pattern's meter says what a step is as a note: at 4 steps a beat, a step
is a sixteenth; at 2, an eighth; at 3, an eighth triplet (a beat is a quarter note).

## The song

The song's uses are a row of blocks, each as wide as it plays (all its times round: x3 on it), its pattern's number and name on it (and
its color: the same pattern, the same color), its marks at its right. Below: the use at the cursor's
settings, the song's levers, and a small picture of its pattern.

Each setting has a letter, underlined: Alt and it goes there (Alt+S back to the song's blocks, Alt+R to
the roll's cells); Tab goes to the next, Shift+Tab the one before. On a setting, Left and Right change it
(a speed ten at a time), and its digits typed set it.

A song can have tracks, up to 4, a row each, played side by side: a drum beat in one, kept going under
the melody's patterns in another. With more than one, the blocks line up in time (6 ticks a pixel). The
tracks take Rinc's voices in order: the first track's channels first (as many as its highest), a later
track's after the tracks above it, just the channels it uses (a bass on channel 6 alone takes one); a use whose notes would go past the song's 8 voices (and be dropped as it
plays) is outlined in red. Playing from a use starts the other tracks where they'd be then.

| key | |
|---|---|
| T | a new track, below the others: its first use a new pattern's |
| up, down | the track above, below (the use there playing when the cursor's starts) |

Left and right stay in the cursor's track; N, D and Ctrl+V add to it. A track whose uses are all taken
out goes, those below it moving up.

| key | |
|---|---|
| left, right (or the d-pad) | the use before, after, in its track (Home, End: the first, the last) |
| Enter (or a click on the use picked) | open its pattern's roll |
| N | a new pattern, used after this use |
| D | this use's pattern used again, after it (the same pattern: changing it changes both); with uses selected, all of them again, in order, after the last (the new ones selected then: D again, again) |
| C | this use's pattern copied to a new one, which this use plays (to change it for this use alone); with uses selected, each one's pattern (a pattern used twice among them: one copy, both playing it) |
| Shift+left, right | select uses, from the one at the cursor (Ctrl+A: all of them) |
| Ctrl+C, Ctrl+X | copy the uses selected (or the cursor's), or cut them, with their patterns (on the clipboard every app shares: there after another app, or a restart) |
| Ctrl+V | paste them after the cursor's use (a pattern the song has already, the same, is used; others are added: from another song too) |
| Delete | take the uses selected out |
| Alt+left, right | move the uses selected (or the cursor's) one along |
| Shift+Delete | take this use out (its pattern stays) |
| B, E, S | a loop begins here, a loop ends here (back to where it began), the song stops here: each on or off |

The settings: the use's pattern (Alt+P), and the pattern's name (Alt+M: typed, it's renamed); its shift
(Alt+H), in semitones, and its shift at its end (Alt+T; different: a ramp across it); its volume (Alt+V) and
its volume at its end (Alt+O: a fade); its speed (Alt+E), in percent; how many times it's played over
(Alt+I; its ramps across them all: a fade over four times round, say); its pan (Alt+N), in eighths left (-)
or right (+), and its pan at its end (Tab to it; different: a sweep, across all its times round). Then the
levers, the whole song's: shift (Alt+F), volume (Alt+L), speed (Alt+D). A shift, volume or pan changed
while its end's the same moves its end too.

## The roll

A pattern's roll: time across, its steps (a line each beat, a brighter one each bar, as its meter says),
pitch up and down, a semitone a row (the sharps darker, each C named as music names it: C4 middle C, A4
440 Hz, from C1, the synth's lowest, 32.7 Hz, up). Each sound placed is a bar from
its step (or a part of the way into it: a triplet's) for as long as it plays: to its sound's end, its
hold, or the next sound on its channel. A sound with a loop goes round it while another time round and
its tail (the notes after the loop) fit before then, then it's let go: on to its loop's end and its tail,
so it ends inside its bar, as Rinc plays it. Held longer than its sound plays, a thin line goes on from the
bar to where its hold ends: the note as long as it's written. It
sits at its sound's own note (its main note: the one it plays most, loudest) plus its shift, so moving
it up or down shifts it. Its channel is its color.

| key | |
|---|---|
| arrows (or the d-pad) | move the cursor (up and down a semitone; Ctrl+up, Ctrl+down an octave; Ctrl+left, Ctrl+right a beat; Home, End: the first step, the last) |
| Z S X D C V G B H N J M, Q 2 W 3 E R 5 T 6 Y 7 U | a piano, as Sound's is: the sound picked placed at that note (Z the cursor's octave's C, Q the next one's), the cursor moving a step on. A small piano at the right of the roll's name shows its two octaves (C4 to B5), the note at the cursor lit |
| <, > (or `,` and `.`) | the piano an octave down, up (the cursor where it is), as Sound's |
| Enter (or a click on the cursor's cell) | place the sound picked at the cursor, on its channel (ending what plays there, as playing does: a melody stays on one channel; on the next free one if a sound starts on its channel at that step: a chord); where a sound starts, pick that one |
| Shift+Enter | a triplet: the beat at the cursor split in three, the sound picked placed at each third, at the cursor's pitch, on its channel (what started in that beat at that pitch taken out first); the cursor on to the next beat |
| [, ] | the hold a note value shorter, longer (of the sound at the cursor, or what Enter places): a sixteenth, an eighth, a dotted eighth, a quarter... as many steps as the meter makes them; shorter than the shortest, all (its sound's end) |
| -, + (or Ctrl+minus, Ctrl+plus) | zoom the roll out (4, 2, then 1 pixel a step: a long phrase whole), its rows shorter too (more octaves shown, each C named; the sounds' names and numbers hidden), and back in; Ctrl+0: as it fits |
| Delete | take the sound at the cursor out |
| Alt and an arrow | move the sounds selected (or at the cursor) a step, or a semitone |
| Shift and an arrow | select a rectangle of steps and pitches, from where the cursor was (Ctrl+A: all of the pattern) |
| Ctrl+C, Ctrl+X | copy the sounds selected (or at the cursor; the cursor then at the selection's top left, where a paste puts the copy's), or cut them |
| Ctrl+V | paste them, the copy's top left at the cursor (past the end: the pattern grows); each on its channel, or the next free one where a sound starts on its channel at that step (a chord, as Enter places one; moving one there with Alt and an arrow does the same) |
| Delete | take the sounds selected (or at the cursor) out |
| Ctrl+E | edit the sound at the cursor (or the one Enter places) in Sound: Esc there saves it and comes back |
| Esc | select nothing; with nothing selected, back to the song |

The settings: the sound at the cursor's, or (on none) what Enter places next: its sound (Alt+S; another
keeps it on its row; with its name, as Sound gave it: `Sound 2 kick`), its channel (Alt+C), its volume (Alt+V; eighths: 8 as Sound made it), its speed
(Alt+E; own: its sound's), its hold (Alt+H; steps it plays at most; all: to its end; [ and ] set it in note values), its pan (Alt+N;
eighths left `-` or right `+`, with its use's; kept as Songs restarts). Then the pattern's length in steps
(Alt+P: Right and Left a beat at a time, its digits typed any), a step's length (Alt+L: 120ths of a second),
its meter: its steps a beat (Alt+B) and beats a bar (Alt+A), 4 and 4 to start (only how it's shown and
walked: it plays the same), and its name (Alt+M). The line under the roll says what a step is as a note,
and the tempo in beats a minute (`a step: a sixteenth, 112 bpm`: 4 steps a beat of 16 120ths); on a sound,
how far into its step it starts (`step 5+40/120`) and its hold as a note value (`held a quarter`). The
cursor goes past the pattern's end too (the darker part): a sound placed or moved there makes the
pattern longer, to the next beat. Each sound's bar shows
its sound's name, or its number, and its channel's (`kick/2`, `3/2`: sound 3, channel 2), as much as fits (a
name too long for the bar: its number), as well as its channel's color. The line under the roll names it
too.

## Laying out a rhythm

Sheet music to a roll, a bar at a time:

1. **The meter.** Pick the shortest note the part has, and make it a step: eighths at most, 2 steps a beat
   (Alt+B); sixteenths, 4; eighth triplets all through, 3. Then the beats in a bar (Alt+A): 4 for 4/4, 3 for
   3/4. The roll draws a line each beat, a brighter one each bar, and the line under it says what a step
   is (`a step: an eighth`).
2. **The tempo.** A step's length (Alt+L) in 120ths of a second: the line under the roll says the beats a
   minute it makes (at 2 steps a beat, 30 is 120 bpm; at 4, 15).
3. **The length.** As many steps as the bars (Alt+P, Right: a beat more): 8 bars of 4 beats of 2 steps, 64.
4. **The notes.** Each note at its step, at its pitch: the piano's keys place one and move on a step; a
   rest is a step left empty (Right). A note longer than a step: its hold in note values, [ and ], before
   placing (what Enter places) or after (on it): a quarter at 2 steps a beat is 2 steps. A note ends where
   the next on its channel starts, so a melody on one channel needs holds only before rests.
5. **Triplets.** Three in a beat where the meter has two or four steps: Shift+Enter on the beat (a third of
   a beat each: past their steps, as the bars show). For a part that's triplets all through, 3 steps a
   beat instead.
6. **Repeats.** A bar copied (Shift and the arrows select it, Ctrl+C: the cursor goes to its top left),
   moved a bar on (Ctrl+Right, a beat at a time), Ctrl+V; or the pattern used again in the song (D).
7. **Zoom out** (- or Ctrl+minus) to see a long phrase whole, more octaves too; + back in (Ctrl+0: as it fits).

In the song, a part of its own (a bass, a drum beat) is a track (T), its patterns in the same meter, so
the bars line up; each use's speed (Alt+E) applies to that use alone, so uses played side by side want the
same speeds (the song's speed lever, Alt+D, moves them all).

## A pattern's own sounds

A pattern can use a file of sounds of its own, not the song's: Ctrl+T in its roll picks one (in the song,
Ctrl+T picks the song's own; picked again in the roll, the pattern goes back to it). Up to 3 such files a
song. Its roll's title and the pattern's line in the song say which; its sounds are numbered as that file
numbers them. A game carries just the sounds the song places from each (128 bytes each), so the Blob at
the top right grows by those alone: the room is spent only where it's chosen. In the file, a pattern's
own is a line after its `pattern` line: `sounds bass.rsound` (from the song's folder).

## Playing

Space plays the song from the use at the cursor, and stops it; Shift+Space plays just that use. In
the roll, Space plays its use from the cursor's step (Home first: from its start), Shift+Space the song from there. Esc stops (in the song). A line shows
where it's playing; F makes the view follow it (the song's cursor, the roll's pattern). The sounds
play on Rinc's synth, a voice a channel, as Sound plays them.

## Files

| key | |
|---|---|
| Ctrl+T | its sounds: a file of Sound's, picked in Files |
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo, as far back as the song was started or opened (kept on the card: there after another app's run); a change made in the other view (the song, or another pattern's roll) is shown first, the cursor where it was, then undone, so nothing changes out of sight |
| Ctrl+S | save (Files picks where, the first time, a name or a whole path typed: `/save/music`, to start) |
| Ctrl+Shift+S | save as |
| Ctrl+O | open, with Files (Files opens a `.rsong` here, too, with Enter) |
| Ctrl+Tab, Ctrl+Shift+Tab | the file had before this one (the last 8 kept), or the one longest ago; while Ctrl's held, each Tab one further, letting go opens it (its name said as it goes) |
| Ctrl+W | close this file: out of the files had lately, the one before it opened (none left: a new one). Not saved: Ctrl+W again drops the changes |
| Ctrl+N | a new song (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |
| Ctrl+Shift+P | every command (the system key with P, too) |

Songs keeps where it was, its song too, while you're in another app. The top right shows the room a
game needs to play the song: `Blob[...]`, the song's sounds' notes and the song itself, together.

## The code for a game

The command list's "Open a code snippet to play it" (Ctrl+Shift+P, then type "snippet") gives the code
a game needs to play the song, as saved, from studio's Snippet: its buffer, sized as it needs (its sounds'
notes and the song), and its loop. Edit opens it, a file of Snippet's (in its stash), to
copy from with Edit's own selection; Sys+Q comes back. Snippet's help says more.

## A song's file

Text: `rinc music 2` (`rinc music 3` with more than one track), its sounds' file, its levers (shift, volume, speed in percent); then each
pattern, `pattern` with its steps, their speed and its name; its meter, `meter` with its steps a beat and
beats a bar (none: 4 and 4); and a line for each sound placed in it (step, channel, sound, shift, volume,
speed or 0 for its own, hold or 0, and its pan, when the song pans anything; then, for a sound that starts
past its step, how far, in 120ths of a step, 1 to 119: its pan's written then too, 0 if the song pans
nothing); then `song`, and a line for
each use (pattern, shift, shift at its end, volume, volume at its end, speed in percent, times, its
pan and pan at its end when the song pans anything, marks:
`-` for none; `b` a loop begins, `e` it ends, `s` the song stops); then, for each track after the
first, `track` and its number (2 on), and its uses' lines:

```
rinc music 2
sounds /save/sound/tune.rsound
levers 0 8 100
pattern 16 8 verse
0 0 3 0 8 0 0
4 0 3 7 8 0 0
8 1 5 -12 6 0 4
pattern 8 8 fill
meter 4 2
0 2 6 0 8 0 0
1 2 6 0 8 0 0 0 40
2 2 6 0 8 0 0 0 80
song
0 0 0 8 8 100 1 b
0 5 5 8 0 100 2 e
```

With a second track (the file says `rinc music 3` then):

```
song
0 0 0 8 8 100 2 -
track 2
1 0 0 8 8 100 4 -
```

Songs of `rinc music 1` (Songs' before: a line a pattern, each of 4 channels' sound in hex) open as
they played, and save as version 2.

A game plays a song as Songs does, with Rinc's library, `songs` (`/lib/songs.rio`, as Songs plays
them). The game gives it one Blob, its buffer, as big as Songs shows at the top right: `load` puts the
song's sounds there first (128 bytes each, from the file's first to the last the song plays), then the
song itself (its patterns, uses and placements, and its sounds' speeds and loops). Rinc plays it on its
own once it's started: each sound placed as Sound plays it, from its step, at its speed. The sounds are read from the file the
song names, or one of that name beside the song, so a game can keep its song and sounds in its own
folder:

```rio fragment
import songs as s
buffer: Blob[1112]                        # (as Songs says at its top right)
tune := s.Song{buffer = buffer[], voice = 4} # (voices from 4 on: 0 to 3 the game's own)
if tune.load("tune.rsong")                  # (else the log says why: the room it needs, say)
  _ = tune.play(0, false)                 # (Rinc plays it from here, round its loops: nothing to call each frame)
end
tune.setShift(2)                          # (the whole song up 2 semitones, at once: setVolume, setSpeed too)
tune.pause(true)                          # (held where it is; false, on again)
```

A `Song` is a class: a game gives it its `buffer` and `voice` (and `voices`, how many it may take),
and reads what's loaded (`uses`, `patterns`, `hasSounds`, `soundsPath`...) and where it's playing
(`playing`, and after `tune.tick()`, `playUse` and `playPart`); the library keeps the rest, read through
its procs (`levers()`, `soundLoop(n)`). Rinc's `spec/sound.md` lists them.
