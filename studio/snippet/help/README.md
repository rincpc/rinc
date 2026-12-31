# Snippet

Snippet (`studio/snippet/snippet.rio`) gives the code a game needs to load a file of studio's, so it's never
typed: just what the file needs, sized as it is now. Studio's apps call it, each for the file it has
open, as saved (their command list's "Open a code snippet to load it"); run on its own, it asks
Files for a file.

The code is written to a file of Snippet's own, in its stash (`/stash/snippet/level-rmap.rio` for
`level.rmap`), and Edit opens it: select what you want and copy it (Ctrl+C), then paste it into your game
(Ctrl+V). It can be changed or kept there too; the next snippet for the same file writes it afresh.
Sys+Q in Edit comes back, through Snippet, to the app that asked for it.

What it shows for each:

- **A map** (Maps'): `import maps as m`, its room and its sheets' pixels, sized as it needs (a byte less,
  and it doesn't load: the log says how much it needs), the `m.Map`, its load, its layers
  and its sheets' flags (`SOLID :: 1`, for `level.flagsAt(layer, cell) & SOLID`). Its layers are an enum (`Layer :: enum`), which maps's calls take as they are:
  `level.at(Layer.ground, cell)`. A map with more than 4 sheets or 8 layers gets arrays of its own for them.
- **A picture** (Paint's): a sheet, its pixels' room and its read (`pc.imageRead`), and its flags by
  name, read a byte a sprite (`pc.imageSpriteFlags`); a font, its room and `pc.fontRead`.
- **A song** (Songs'): `import songs as s`, its buffer (its sounds' notes and the song), the `s.Song`
  on voices 1 on (0 the game's own), and its loop; and its sounds' names, as below (those it reads: to
  the last it places).
- **Sounds** (Sound's): their notes' room, as many sounds as the file has, and their load, for
  `.sound(voice, n)`; and, if Sound named them, an enum of their names, in order, each its number, so a
  game says `.sound(-1, Sounds.kick)`. A sound without a name (or with one the code can't have: one of
  Rio's words, or a name a sound before it has) is `sound` and its number (`sound3`), so the rest keep
  theirs; the enum ends at the last named.

The names come from the file's: `cloudlamp.rmap` is `level`, `title.png` is `title`, its room
`titleRoom`. The file loads by its name alone, beside the game: an app's files are in its folder.
