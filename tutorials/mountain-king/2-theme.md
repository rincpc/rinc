# Mountain King: 2. The theme, in Songs

## Reading a little music

The theme is four bars. A **bar** is four **beats** here (count 1 2 3 4, steady); each of its notes is an
**eighth note**, half a beat, so two to a beat and eight to a bar, unless it's held longer. In letters (a
`#` is a sharp: the next semitone up), each `-` a note held another eighth:

| bar | its eight eighths |
|---|---|
| 1 | B C# D E F# D F# - |
| 2 | F C# F - E C E - |
| 3 | B C# D E F# D F# B |
| 4 | A F# D F# A - - - |

Hum it: it's the one that creeps along, then rushes. The last A is held for half the bar.

## In Songs

A song in Songs is patterns, each a piano roll; the song plays them in turn (its **uses**). A **step** is
one slot of the roll's grid in time, as in a step sequencer (not a half or whole step of pitch: Songs says
pitch in semitones). We'll make each step an eighth note.

1. Open Songs. Ctrl+N starts a new song. Ctrl+T picks its sounds: `/projects/mk/mk.rsound` in Files.
2. Enter opens the pattern's roll: time across, pitch up and down, each C named at the left.
3. The pattern's settings, above the roll: Alt+B, **Steps a beat**: 2 (a step is an eighth now: the line
   under the roll says so). Beats a bar (Alt+A) is 4 already. Alt+P, **Steps**: 32 (four bars of eight).
   Alt+L, **Step length**: 30, in 120ths of a second (the line says 120 beats a minute). Alt+M, **Name**:
   `theme`. Alt+R goes back to the roll.

The roll's lines: a faint one each beat, a bright one each bar. Two things before typing:

- Put the cursor on the row named **C3** at the left: Ctrl+Down and Ctrl+Up move it an octave (from C6,
  where it starts: Ctrl+Down three times).
- Press `]` once, so the line under the roll says **held an eighth**: each note typed is an eighth long.

The keyboard is a piano: Z S X D C V G B H N J M are C to B from the cursor's C3 up, and Q 2 W 3 E R 5 T
6 Y 7 U the octave above: each key places sound 0 at that pitch and moves a step on. The piano stays in
that octave while you type. The theme runs from B3 to B4, around the lead's own note, middle C (C4), on
those two rows:

| note | B3 | C4 | C#4 | D4 | E4 | F4 | F#4 | A4 | B4 |
|---|---|---|---|---|---|---|---|---|---|
| key | M | Q | 2 | W | E | R | 5 | Y | U |

Type each bar, then lengthen its long notes:

- **Bar 1:** M 2 W E 5 W 5. The last F# is a quarter (two eighths): press Left to go back onto it and `]`
  (the note a value longer: the line says "held a quarter"), then Right twice, to the next bar.
- **Bar 2:** R 2 R, then Left, `]`, Right twice; E Q E, then Left, `]`, Right twice.
- **Bar 3:** M 2 W E 5 W 5 U.
- **Bar 4:** Y 5 W 5 Y, then Left and `]` three times ("held a half").

Space plays the pattern. A wrong note: Delete takes it out (Ctrl+Z undoes anything); type it again where
the cursor is (Left and Right move it). `-` and `+` zoom the roll out and in.

![Songs' roll: the theme's notes, the beats and bars marked, "held an eighth"](songs.png)

Esc goes back to the song. Save: Ctrl+S, type `/projects/mk/mk.rsong`, Enter.


Back: [1. Sounds, in Sound](1-sounds.md)

[Mountain King](README.md)

Next: [3. A bass and a beat](3-bass-and-beat.md)
