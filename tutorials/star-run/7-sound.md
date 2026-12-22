# Star Run: 7. Sound and music

### The sounds, in Sound

Open Sound and press Ctrl+N for a new file (if it asks, Enter). (Its keys are in [Gem Hunt's step
6](../gem-hunt/6-sounds.md).) Two of Sound's keys save work here: a new note takes the wave and volume of
the note before it, and in the wave or effect lane, Shift+Left selects a run of notes, so one number sets
them all.

Make four sounds, naming each (Alt+N, type, then Alt+P back to the pitch lane); `=` goes on to the next
sound. The piano moves to the octave of a note the cursor goes to, so before typing notes, check the line
beside it:

- **Sound 0, `shot`:** three notes falling fast, high. In the pitch lane, `>` or `<` until the line
  beside the piano says `C5 to B6` (its bottom row, Z to M, is C5 to B5), then Q, M, B: C6, B5, G5. Then Alt+W, Left, and Shift+Left twice: the three notes
  selected; 4 makes them all pulse. Alt+E, type 3, Enter: the speed, 3. A "pew".
- **Sound 1, `boom`:** the piano at `C4 to B5`, then Q, B, V, Z: C5 down to C4.
  Alt+W, Left, Shift+Left three times, and 6: noise. Alt+V, Home, then 7, 6, 4, 2: louder to softer (a
  number sets the note's volume and moves on). Alt+F, Left, and 5: the last note fades out. Speed 6.
- **Sound 2, `hit`:** the piano at `C3 to B4`, then Q and Z: C4 and C3. Noise again (Alt+W, Left, Shift+Left, 6), and
  Alt+F, Left, 3: the last note drops away. Speed 10.
- **Sound 3, `bass`, for the tune:** one note, Z with the piano at `C3 to B4`: C3. Alt+W, Left, 2 (saw); Alt+F, Left, 5 (fade out).
  Speed 12.

Space plays the sound you're on; change them till you like them. Save: Ctrl+S,
`/projects/starrun/starrun.rsound`, Enter.

### The tune, in Songs

Open Songs and press Ctrl+N. Ctrl+T picks the sounds: in Files, Backspace twice goes up to `/`, then
`projects`, `starrun` and `starrun.rsound`, each with Enter (typing a name's first letters picks it).
(Songs' keys: [Gem Hunt's step 7](../gem-hunt/7-tune.md).)

A shooter wants something driving. Enter opens the roll; Alt+S, type 3 (the bass), Alt+R back to the
roll; Ctrl+Down, an octave lower. Then a bass line of short notes, a step apart, Right for a rest between
some: Z, Right, Z, Right, Z, G, Right, Z, Right, Z, Right, Z, B, Right, and again. Esc goes back to the
song; Space plays it. Save: Ctrl+S, `/projects/starrun/starrun.rsong`, Enter.

### In the game

Under `import maps as m`:

```rio
import songs as s
```

After `_ = level.load("starrun.rmap")`, the song and the sounds' names:

```rio
# the song and its sounds (Songs says)
songRoom: Blob[2000]
tune := s.Song{buffer = songRoom[], voice = 2}
_ = tune.loop("starrun.rsong")
# its sounds, by the names Sound gave them
Sounds :: enum
  shot
  boom
  hit
end
```

In `hurt`, after `explode(you, 40)`:

```rio
  tune.sound(0, Sounds.hit)
```

In `fire`, after `shots[i] = Shot{...}`:

```rio
      tune.sound(0, Sounds.shot)
```

In `update`, where a shot hits an enemy, after `explode(e.at, 28)`:

```rio
        tune.sound(0, Sounds.boom)
```

Run it: pew, boom, the tune going round. The tune plays on voices 2 and up (`voice = 2`), and the sounds
on voice 0, so neither cuts the other off. If Songs asked for more than 2000 at its top right, use its
number.


Back: [6. Enemies, from the map](6-enemies.md)

[Star Run](README.md)

Next: [8. Winning, losing, and again](8-ending.md)
