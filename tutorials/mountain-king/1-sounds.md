# Mountain King: 1. Sounds, in Sound

First, the game's project: a folder of its own, `/projects/mk`, where its files go.

1. Open Files (from Home).
2. Press Ctrl+N for a new project. Type `mk` and press Enter. Files makes the folder, with the game's
   first file, `mk.rio`, and opens it in Edit. Leave it for now: the code comes at step 5.

Now open Sound (the system key with H goes Home; pick Sound there). Press Ctrl+N for a new file. Each
sound is 32 notes; the lanes are each note's pitch, volume, wave and effect (Alt+P, Alt+V, Alt+W, Alt+F go
to each). Left and Right move along the notes, and `-` and `=` go to the sound before or after. In the
pitch lane the keyboard is a piano: Z is C, X is D, and so on, from middle C (C4) to start, `<` and `>`
moving it an octave; in the other lanes the number keys 0 to 7 set them. Space plays the sound. Notes are
named as music names them: C4 is middle C, C2 is two octaves under it, low in a bass's range.

Make six, and name each as you make it: Alt+N goes to the Name setting, beside the sound's number; type
the name, then Alt+P goes back to the pitch lane. A name is letters, digits and `_`, from a lowercase
letter; the game's code says the sound by it.

- **Sound 0, `lead`:** eight notes all the same C: middle C, C4 (Z, as the piano starts). Wave 4 (a
  pulse), volume 6. Its speed (Alt+E): 4. Its loop (Alt+L) from note 2, to (Alt+T) note 8: held in the
  song, a note goes round its loop while it's held, then plays on to its end, inside the time it's held. A pulse alone is
  harsh: Alt+M, Smooth, softens it.
- **Sound 1, `bass`:** the same, two octaves lower: C2 (`<` twice, then Z), wave 0 (a triangle), volume 7.
  Smooth too.
- **Sound 2, `kick`, a kick drum:** two notes: one around F#4 with wave 0, volume 7 and effect 3 (a drop:
  its pitch falling), then one lower and quieter (volume 4) with effect 5 (a fade out). Speed 2, no loop.
- **Sound 3, `snare`:** two notes of noise (wave 6) around E5, volumes 6 then 3, each effect 5. Speed 2.
- **Sound 4, `hihat`, a hi-hat:** one high note of noise (around C7), volume 3, effect 5, speed 3 (at 1 it's
  over before it's heard). Then Alt+M, Smooth, and Space: noise smoothed is a soft hiss, not a rattle.
  Try it both ways.
- **Sound 5, `hit`, for a hit:** one high note (as high as the lane goes: D#7), wave 3 (a square), volume 5, effect 5,
  speed 3. The game plays it when you hit a note.

![Sound: sound 0, named lead, its eight notes of C4 in the pitch lane, its loop from note 2 to 8, smoothed](sound.png)

Run a note of noise along the pitch lane and back: lower is a rumble, higher a hiss. Change them till you
like them. Save: Ctrl+S, type `/projects/mk/mk.rsound`, Enter.


[Mountain King](README.md)

Next: [2. The theme, in Songs](2-theme.md)
