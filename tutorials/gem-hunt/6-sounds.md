# Gem Hunt: 6. Sound effects, in Sound

Open Sound. Press Ctrl+N for a new file (if it asks, Enter). A file holds 32 sounds of 32 notes each; the
lanes across the screen are each note's pitch, volume, wave and effect. Alt+P, Alt+V, Alt+W and Alt+F go
to each lane; Left and Right move along the notes; `-` and `=` go to the sound before or after. Enter
plays the note at the cursor, and Space plays the whole sound.

In the pitch lane the keyboard is a piano: Z is C, S is C sharp, X is D, and so on along the bottom row
(the white keys Z X C V B N M), Q and the row above it an octave higher. Each key enters a note and moves
on. The piano starts at middle C, which music calls C4 (the octave's number after its letter: C2 is two
octaves lower, C5 one higher); `<` and `>` move it an octave, and the line under the piano says where it
is. Delete silences a note. In the volume, wave and effect lanes,
the number keys 0 to 7 set them.

![Sound: a sound's settings, and its pitch, volume and wave lanes](sound.png)

Sound's settings along the top (the sound picked, its name, its speed), then the lanes: a note's pitch,
its volume, its wave. The cursor is the column framed in yellow.

Make four sounds, and name each as you make it: Alt+N goes to the Name setting, beside the sound's
number; type the name, then Alt+P goes back to the pitch lane. A name is letters, digits and `_`, from a
lowercase letter. The game's code will say each sound by its name, not its number.

- **Sound 0, `footstep`:** one short, quiet note: in the pitch lane, a low C, C2 (press `<` twice first,
  then Z). Wave 6 (noise), volume 3. Then set the sound's speed low, so it's quick: Alt+E
  goes to the Speed setting, where Left and Right change it (or type it): about 4. Alt+P goes back to
  the pitch lane.
- **Sound 1, `gem`:** four notes rising fast, from middle C (press `>` twice first, back to C4): Z, C, B,
  then Q (C4, E4, G4, then C5). Wave 0 (triangle), volume 5, speed about 5.
- **Sound 2, `door`, the door opening:** two notes, a low C and the G above (C2 and G2: `<` twice, then Z
  and B), the second with effect 1 (slide),
  so it swoops up; wave 2 (saw), speed about 12.
- **Sound 3, `organ`, for the tune:** one note, any, wave 5 (organ), with effect 5 (fade out), speed about 16.
  Songs will play it at other pitches.

Play each with Space, and change them till you like them. Save: Ctrl+S, type `/projects/gems/gems.rsound`,
Enter.


Back: [5. Gems, and the door](5-gems.md)

[Gem Hunt](README.md)

Next: [7. A tune, in Songs](7-tune.md)
