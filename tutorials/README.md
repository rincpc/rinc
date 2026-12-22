# Tutorials

Games made from start to finish with Studio's apps: Paint for the pictures, Maps for the levels, Sound
and Songs for the sounds and the tunes, and Edit for the code. Each tutorial gives every step, and no
files: you draw, build and compose everything yourself, so your game looks and sounds as you like.

Read a tutorial in Help while you work. The system key with Tab switches apps: from Help to the app
you're working in, and back again, where you left off. Ctrl+D in Help bookmarks your place, and Ctrl+B
lists your bookmarks; typing a link's first letters picks it (a step's number, say).

- [Gem Hunt](gem-hunt/README.md): a maze of walls and gems on a grid, with sounds, a tune, smooth steps
  and sparkles. The first one: start here.
- [Mountain King](mountain-king/README.md): a rhythm game. Write the music in Songs from a little sheet
  music (Grieg's, with a bass and drums you add), and the game reads its notes from the song.
- [Star Run](star-run/README.md): a space shooter. Fly right through a long cave of rock, the enemies
  placed in Maps and brought to life as you come near; shots, explosions, sparks, and glowing crystals.

## What each teaches

So you can pick the one that teaches what you're after. Each builds on what the ones before it showed.

- **Gem Hunt**
  - Rio: variables, procs, arrays, an enum, `import ... as`.
  - Rinc: the buttons (`pc.dpadp`), drawing (`pc.cls`, `pc.rect`, `pc.print`), sprites and a map (the
    maps library), sound effects and a tune (the songs library).
  - Studio: Paint (sprites, flags), Maps (layers), Sound, Songs.
  - Making games: a grid, walls by flags, picking things up, winning; smooth steps, a walking animation
    and sparkles.
- **Mountain King**
  - Rio: a struct, an enum for the game's states, constants, arrays of structs.
  - Rinc: time (`pc.appTime`, `pc.pressTime`), a song's notes read from the code.
  - Studio: Sound (loops, smoothing), Songs (patterns, uses, tracks, speed, from sheet music).
  - Making games: timing windows, score and combo, a title, play and done.
- **Star Run**
  - Rio: floats and pairs of them for smooth movement, structs in arrays, a reference (`&`), `switch`,
    math (`sin`, `cos`, `sqrt`).
  - Rinc: buttons held and pressed, sprites, a color table (`pc.shade`) for color cycling.
  - Studio: Paint (sprites, a flag), Maps (a long tiles layer, a things layer with names), Sound, Songs.
  - Making games: a scrolling camera, collisions with tiles and between things, spawning from the map,
    particles, screen shake, lives, score, winning and losing. A second player to try yourself.

## Coming

- **A racer:** karts on a track seen in perspective (as the fly demo draws its ground). The map is the
  track's data, not what's drawn: its tiles say road, grass, wall, checkpoint, and the code reads them.
  Two players, split screen.
- **A dungeon crawler**, or a role-playing game on an offset grid: what's drawn and what's there kept
  apart, display tiles and data tiles, so one look can mean many things.
- **A first-person dungeon crawler:** the dungeon a map seen from above, drawn from inside it, a step and
  a quarter turn at a time: the walls ahead, near to far, filling the screen. Like the racer, the map is
  data, and the screen is drawn whole.

