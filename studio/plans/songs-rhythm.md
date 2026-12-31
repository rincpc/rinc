# Songs: rhythm anyone can write

The user (2026-12-12, working through Gem Hunt): even as a piano roll, not sheet music, it should be easy
to transcribe sheet music and to lay out realistic rhythms. The format's changes come first, before sharing,
so files after only grow by additions (no versions). For the user's review; nothing here is decided.

## What's there now

- A pattern: its steps, a step's length (120ths of a second), its name; each placement: its step,
  channel, sound, shift, volume, speed, hold (in steps, 0: to the sound's end), pan.
- The roll draws a line each 4 steps, and says what a step's length is in beats a minute at 4 steps a beat.
- In room, a placement's 9th byte is "kept for later": a place for what's below, with no bigger tables.

## The format's additions (all optional, read as their default when absent)

- **A pattern's meter:** a line `meter 4 4` after its `pattern` line: steps a beat, beats a bar (absent:
  4 and 4). Only how it's shown and walked (beat lines, bar lines, Ctrl+arrows by a beat or a bar), not
  how it plays.
- **Starting within a step:** a placement's 9th field, after pan, its start past its step in 120ths of a
  step (0 to 119; absent: 0). Triplets in a 4-a-beat pattern: steps 0, 1 + 40, 2 + 80 (a third of a beat
  each); swing, grace notes, a drum flam too. Kept in the placement's spare byte. When a placement has one,
  its pan's written (0 when the song pans nothing), so fields stay in order.
- **Nothing else needs the format:** a whole pattern in triplets is a step length of two thirds; a hold
  is already any number of steps (to 255).

## The editor (Songs), after the format

- **Zoom out the roll:** 1, 2 or 4 pixels a step (Ctrl+minus, Ctrl+plus), so a long phrase fits.
- **Beats and bars shown:** a line each beat, a stronger one each bar, from the meter; the info line says
  what a step is as a note (at 4 a beat, a sixteenth) and the tempo in beats a minute.
- **Note lengths as people say them:** a key for the hold's length in notes (a quarter, an eighth...),
  from the meter, beside the steps.
- **Triplets placed by key:** with the cursor on a step, a key splits the beat in three and places there
  (the offsets above), shown inside the step.
- **Holds drawn as long as they are** (now they look capped at half a bar); overlapping holds on one
  channel laid out on free voices, as a song's tracks are.
- **A sound's loop held, its rest on release:** the hold plays the loop, the release its tail (a sound's
  loop begin and end are there already).
- **Also from the notes:** copying many uses at once in the song view (insert too); after a copy in the
  roll, the cursor at the selection's top left (as Paint's); a pasted note that doesn't play until placed
  again (a bug); undo scoped to the pattern or the song; help that teaches laying out a rhythm.

## Then: the rhythm game tutorial

Epic public domain classical music, a drum track added, transcribed step by step in Songs (meter,
triplets, holds, tracks, pans), then a rhythm game reading the song's placements for its notes to hit.
