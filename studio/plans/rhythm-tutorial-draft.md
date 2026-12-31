# Rhythm game tutorial: a rough draft

A rough draft (2026-12-12), written before Songs' rhythm work (plans/songs-rhythm.md) so it shows what Songs
needs: each step marks **needs:** where Songs or the songs library doesn't do it yet. Not a tutorial page yet:
once Songs has what's marked, it becomes pages as Gem Hunt's are (each step complete, no files given,
deepening as it goes), with screenshots.

## The game

**Mountain King**: Grieg's *In the Hall of the Mountain King* (1875, public domain), the melody, a bass, and
a drum track added, getting faster and faster as the piece does. Notes fall down four lanes toward a line;
press the lane's button as a note crosses it. Hit in time: points, and the note flashes; late, early or
missed: the combo breaks. The song's own placements are the notes, so what you compose is what you play.

What it teaches: Songs from a written score (meter, note lengths, rests, tracks, triplets, holds, speed per
use, pans), Sound for drums, and in code: reading a song's placements, timing against the song's position,
arrays of structs, game states (title, playing, results), a high score in `save:`.

## 1. The theme, in Songs

The score: the theme is eight bars of eighth notes in 4/4, B minor, starting low. Explain reading it just
enough: a bar, a beat, an eighth note is half a beat, a rest is silence.

- New song; Sound's square wave as a start (or make a bassoon-ish one in Sound: two minutes).
- The pattern's meter: 4 beats a bar, 2 steps a beat (eighth notes). **needs:** a pattern's meter (Alt+?),
  beat lines and bar lines drawn from it, and the info line naming a step as a note ("a step: an eighth").
- Typing the notes: the piano keys (Z S X...), a step at a time; a rest is a step left empty. The first two
  bars, then copy them a fifth up (Shift+arrows, copy, paste, Alt+Up seven times).
- Note lengths: a quarter note is a hold of 2 steps. **needs:** a key for the hold in notes ("a quarter"),
  from the meter; holds drawn as long as they are.
- Play the pattern (Space); tempo: Alt+L, so the line says 120 beats a minute.

## 2. A bass and a beat

- Track 2 (T in the song): the bass, one note a beat, on the theme's roots; its own pattern, same meter.
- In Sound: three drums, a kick (a low sine dropping fast), a snare (noise, short), a hi-hat (noise,
  shorter, higher). Saved beside the song.
- Track 3: the beat, kick on 1 and 3, snare on 2 and 4, hats on every eighth. Pan the hats a little right.
- **needs:** zooming the roll out (a whole phrase on the screen), copying several uses at once in the song
  view (the beat under every theme).

## 3. Faster and faster

- The song view: the theme's pattern used 8 times, each use a little faster (each use's speed in percent:
  100, 110, 120... to 200), the bass and beat alike (the same speeds in their tracks).
- The last uses louder too (each use's volume and its volume at its end: a swell).
- **needs:** nothing new, but help that says how speed per use and tracks line up.

## 4. A fill, in triplets, and the end

- Before the last rush, a drum fill: snare triplets, three in a beat. **needs:** placing a note within a step
  (a key that splits the beat in three), shown inside the step; the format's start within a step.
- The ending: two big chords, held, with a crash (noise, long). **needs:** holds of any length drawn whole;
  holding a sound's loop while held, its tail on release.

## 5. Notes falling

Code, in Edit (Snippet gives the song's loading code: `import songs as s`):

- Load and play the song (Snippet's code), the screen half size.
- Four lanes: which notes go where. The melody's channel: notes in four bands of pitch, low to high, one a
  lane (or by channel: the beat's kick and snare, the melody, the bass).
- Each note's time: its use's start, its step times the step's length, its pattern's speed and the use's.
  **needs (songs library):** a placement's time in the song, in ticks, from its use and step (so a game
  doesn't redo the player's sums); the song's time now (`pc.songAt` gives a use and thousandths: a
  `s.Song.now()` in ticks would be simpler).
- An array of notes (a struct each: lane, time, hit), made once from the song; draw each that's within the
  next two seconds, falling toward the line.

## 6. Hitting them

- Buttons: left, down, up, right (the d-pad) or A B X Y, one a lane (`pc.btnp`).
- A press: the nearest note in its lane, if within 100 ms of the line: a hit (perfect within 40 ms).
  Points, a combo; else a miss breaks it.
- Notes that pass unhit: misses.

## 7. Feel

- A hit flashes the lane, a short sound on a game voice (`pc.freeVoice`), sparkles as in Gem Hunt.
- The combo and score on screen; a results screen at the song's end (hits, misses, best combo).
- A title screen: press A to start; the song's first bars playing under it.
- The high score kept in `save:` (`pc.fileWrite`), shown on the title.

## 8. Extras

- An easy mode (only the melody's notes on the beats).
- Your own song: everything reads the song, so a new song is a new level.
- Hold notes (a long note held as its hold lasts): **needs:** the library giving a placement's hold in ticks.

## What Songs needs, gathered

From the plan (plans/songs-rhythm.md), in the order the tutorial meets them: a pattern's meter, beat and bar
lines, a step named as a note; note lengths by key; holds drawn whole; zoom out; copying several uses;
placing within a step (triplets); a sound's loop held; and in the songs library, a placement's time and the
song's time now, in ticks.
