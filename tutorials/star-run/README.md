# Star Run

You'll make a space shooter: your ship flies right through a long cave of rock, rock above and below,
and now and then a rock in the middle to steer around. Things come at you; shoot them, dodge them,
and reach the end. The level is one long map in Maps, and the enemies are placed in it too: the code
reads where they are, and brings each to life as you come near.

It builds on [Gem Hunt](../gem-hunt/README.md): do that one first. This one adds a camera that scrolls,
things moving freely (not a cell at a time), a map's things read by the code, and a game you can lose.

It takes an evening or two. Nothing is given to you: each step says what to make, and you make it as
you like. Keep this page open in Help; the system key with Tab switches between it and the app you're in.

The game's files all go in its project folder, `/projects/starrun`, side by side:

- `starrun.rio`, made with Edit: the code.
- `starrun.png`, made with Paint: the sprites (rock, your ship, shots, enemies).
- `starrun.rmap`, made with Maps: the level, and where the enemies are.
- `starrun.rsound`, made with Sound: the sound effects, and the tune's instruments.
- `starrun.rsong`, made with Songs: the tune.

## The steps

- [1. A project, and a ship that flies](1-flying.md)
- [2. The sprites, in Paint](2-sprites.md)
- [3. The level, in Maps: the rocks, and the enemies placed](3-level.md)
- [4. Flying through it: a camera, and crashing](4-flying-through.md)
- [5. Shooting](5-shooting.md)
- [6. Enemies, from the map](6-enemies.md)
- [7. Sound and music](7-sound.md)
- [8. Winning, losing, and again](8-ending.md)
- [9. Extras: a shake, glowing crystals, swarms, turrets, and a second player to try](9-extras.md)
- [The whole game](whole-game.md)

## What it teaches

- Rio: floats and pairs of them (`[2]Float`) for smooth movement, structs in arrays, an enum for a
  thing's kind and one for the game's state, procs that return a `Bool`.
- Rinc: buttons held (`pc.dpad`) and pressed (`pc.btnp`), sprites, sound effects.
- Studio: Paint (sprites, a flag), Maps (a long tiles layer, a things layer with names), Sound, Songs.
- Making games: a scrolling camera, the screen's place and the level's, collisions with tiles and
  between things, spawning, explosions, lives and score.
