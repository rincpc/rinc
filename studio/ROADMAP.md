# Studio roadmap

Studio's apps for making things on Rinc: Paint, Sound, Maps and Songs, and Snippet (the code a game needs
to load their files, shown to copy). They follow [Rinc's roadmap](../ROADMAP.md), and get adjusted as Rio
and `pc` settle. In Rinc's repo (studio/) and CC0 since 2026-12-31 (the user): run the suites from Rinc's
checkout, `python studio/tests/<app>.py path/to/rinc`.

## Paint

- On the ui library (2026-11-30): its five parts (sprite, sheet, colors, tools, flags) the ui's areas at
  Paint's own boxes (ui.areaAt): Alt+S H C T L to each, Tab round them, the focus frame and the hint line as
  every app's (each hint naming its part and letter). Room: 61 KB free (78 before). Next, as it grows: more
  tools (the tools part a list as it outgrows its row), and a hop from Maps' tile to Paint and back, as
  Songs' to Sound.
- Done (2026-12-05): Paint's first tools drawn by pc into the sheet (pc.target, the sprite's rect its
  clip), as planned: O oval (an ellipse's outline) and D gradient (the sprite from the color picked
  before to this one, dithered); their preview drawn the same way into a sprite-sized picture, shown
  zoomed, so it's what will be drawn. The tools 13 pixels apart, nine in the room seven had; their icons
  a picture made once (a pixel at a time each frame was 576 checks). tests/paint.py: each tool's pixels,
  undo. Paint on the board 5.7 ms a frame.
- Done (2026-12-06): the oval filled (O again), gradients radial (D again) and by noise (Shift+D), their
  icons showing which; a gradient through the palette's colors between its two (up to 6, the nearest to
  the RGB between: no longer just two dithered); W words (typed under the sprite, shown in it as they'll
  be, Enter draws them); line, rectangle and box drawn by pc too (Paint's own rectangle code gone; its
  line stays for the pencil's strokes, which erase just their color); full screen in the command list.
  Ten tools, 12 pixels apart. tests/paint.py: 97, each tool's pixels (the six new ones failing on the
  Paint before).
- Done (2026-12-06): a gradient fills the area of one color its first point's in, as the bucket does (an
  empty sprite: all of it); R again, the rectangle filled (B still the box). Unifying the variants (the
  Box tool folded into Rect) waits on the shape tools' options, below: it renumbers the tools.
- Done (2026-12-19): Swatches renamed Ramps (studio/ramps, `.rramp`, "rinc ramp 1"): the entries here
  say Ramps throughout, though they were done as Swatches.
- Done (2026-12-06): Ramps (studio/ramps), the gradients' app: up to 16 ramps a file, each named,
  up to 16 colors each; the list (names and colors) and the palette's 256 under it; colors added, taken
  out, changed ([ ], or from the palette), moved; ramps added, taken out, moved, renamed; F fills one
  between its ends from the palette (Paint's automatic gradient); undo, recent files, Files to open and
  save. Its files .swatch, text: "rinc ramp 1", a line each, "name: 1 2 8" (a colon, so names may have
  spaces). tests/ramps.py: 11 cases, each change saved and read back. On the board, 2.8 ms a frame.
  Then (2026-12-06): no palette of its own: C opens Colors for the color (as Paint's C does), [ and ]
  still step it, and the list shows all 16 at once.
  Later, with the keys across the apps: Shift and the arrows selecting several colors, or ramps,
  for copy and paste between ramps (and files), and to take several out at once (the user).
  Done (2026-12-06), Paint's side, with its colors laid out again: under the sheet, PICO-8's 32 as two rows
  of 16, a ramp's row (its name over it), the colors picked lately (16 now) a row; the color picked big
  at the bottom left, the tools' column free to grow (room for four more). Ctrl+Shift+O opens a .swatch
  (Files at /save/ramp), < > step its ramps; a color picked from the ramp's row makes the gradient
  the ramp's colors end to end (its name says "gradient"), one from the other rows the two colors' ramp
  again (or the command). Kept in the stash. tests/paint.py: 5 cases more.
  Then (2026-12-06): the recent colors right under PICO-8's ("Recent" over them), the ramp's row under
  those; Ctrl+E edits the ramps in Ramps, at the one picked (as Maps' Ctrl+E edits a sheet in Paint):
  Esc there saves and comes back, and Paint reads the file again. The gradient not dithered too: Shift+D
  steps the pattern, noise, bands (pc.gradient's banded). The brushes' kit drawn over everything (the
  areas' focus frames showed through it). tests/paint.py: 108 cases, and the kit's screen.
  The space under the flags and the colors' rows (y 206 on) left for what's next: several brushes copied
  lately shown (the kit, K, has them now), or more ramps at once.
  Was next, Paint's side: a ramp picked (from a .swatch file) as the gradient's colors (the automatic one
  between two colors kept, as an option), and as a row of colors to draw with; recent ones kept.
- The picker tool (I) and X (the user, 2026-12-06): X picks the color under the cursor already; the tool
  is for the mouse (a click on the pixel). With a click picking another way (the right button, or
  Alt and a click), the tool could go, its room another tool's: with the shape tools' options, as it
  renumbers them.
- Done (2026-12-06): the gradient's variants said: with the gradient tool in the sprite, the hint is
  "Gradient: Space each end  D radial  Shift+D noise" (noise was found only in help); the oval's and the
  rectangle's say O and R again fill them.
- Tutorials (the user, 2026-12-06): Studio's, in tutorials/ (installed as /help/tutorials, Help's
  "Tutorials"): every step, no files given (each says how to make them, the look the reader's own).
  Moved (the user, 2026-12-22): the tutorials and the web site (site/, tools/site.py, the Pages workflow
  and their tests) are in Rinc's repo now, CC0; tools/export.py takes them from Rinc's checkout.
  First: Gem Hunt (2026-12-06), a grid maze with gems and a door, all five apps (Paint's sprites and flags,
  Maps' maze, Sound's effects, Songs' tune, Edit's code), then smooth steps, a walk and sparkles. Its code
  run at each stage on the desktop, with files made to match (the finished listing the one run). Then
  (2026-12-06): a page a step (tutorials/gem-hunt/, Back and Next at each page's end, its README the
  steps), pictures (the game, Paint, its flags, Maps, Sound, Songs: screenshots of example files, cropped,
  at as few bits as their colors need), and example sprites drawn as pixel art (outlines, a lit side), not
  squares; "Gems left" on a dark strip. Next: the user's run through it on the board; more tutorials after
  Help's next and Paint's whole picture (a match-3, a minesweeper; past the grid with a collision library).
  Installing them: uv run tools/install.py ../studio/tutorials (rinc's; a folder of help texts goes to
  /help/<its name>). Their code kept within Help's 52 columns (comments on lines of their own), every
  block tagged rio, and every stage built as the pages say and run (tmp's stages.py, 2026-12-06).
- Done (2026-12-07), Paint's whole picture: Ctrl+Enter on the sheet, the whole screen (no bars), a cursor
  in the sheet's pixels (arrows; Ctrl, a sprite's step; the view follows near its edges), every tool in
  the sheet's pixels (at, set and plot over a region: the sprite's, or the whole sheet's), the mouse too;
  shapes previewed at the view's zoom. Undo: each sprite a change touches kept first (a step each, one
  group), so a change across sprites undoes whole (the old drag across sprites kept only its first).
  The bucket by scan lines and the gradient a row at a time through a mask (a bit a pixel, 10 KB), any
  size; marking, writing and keeping sprites native procs; the undo room 8 KB (a whole sheet's change in
  11 writes): filling a whole empty 320 by 256 sheet, 1.3 s on the board (6.9 s first). Paint at 92% of
  its instructions, 8 KB free: room for little more till the compiler's redone. tests/paint.py: 5 cases.
  Next: a pixel grid at 4 times; selecting, copying and pasting in the whole picture; bigger steps
  elsewhere (Page Up/Down, Home/End).
- Done (2026-12-07): Paint's rectangle one tool (R again: filled; B: filled at once), its icon showing
  which, as the oval's does (a tool's room freed); the whole picture's cursor a crosshair, its middle open;
  the whole picture 320 by 240 (the screen's) by default, a line at its bottom, the bucket and gradient
  kept above it, the command list's "Whole picture: 240 high or the whole sheet's 256" for all of it.
- Done (2026-12-07): the whole picture's size, the command list's "Whole picture's size": 320 by 240 (the
  default), 160 by 120, 80 by 60 (each zoomed to fill the screen), the whole sheet; the cursor, bucket,
  gradient and mouse kept inside it, lines at its edges, the view not scrolled past it (but for what's
  drawn past it); the crosshair even round its pixel at any zoom (its arms 2 thick at an even one).
- The whole picture's undo, a change's area kept as a file (the user, 2026-12-07): its rows to a stash
  file a change, its before; undoing, what's there now written (for redo, or only the redo's rect, as
  the user suggests) and the before read back. Measured on the board, 80 KB: one write 0.24 s, ten of
  8 KB 0.31 s, eighty of 1 KB 1.24 s (today's sprite steps, through an 8 KB room, are the second; through
  the old 1 KB room, the third); a read about 0.6 to 0.8 s. So a change's keeping drops from about 0.6 s
  (a whole sheet's 1,280 sprite steps) to about 0.25 s, and the undo room could shrink to a sprite's
  again (8 KB to 1 KB), the rows written straight from the sheet. Not a compressed PNG: reading one back
  needs (w + 1) * h bytes at once (82 KB), more than Paint has, where raw rows read in bands.
  The card: area files named by the step that keeps them, deleted as the log starts again (a new file,
  the log past its 4 MB, its steps dropped from the front), and at most a few (say 8, the oldest gone
  first: undoing that far, the oldest change can't come back, said so); so they stay bounded, and undo
  persists across apps and restarts as it does now.
- Done (2026-12-07): Paint's picture size, exact or auto, in place of the whole picture's set sizes: the
  command list's "Picture size", typed (320x240, any to 320x256; auto); exact, kept as a notes' line
  ("picture 160x120", saved in the PNG), saved that size and the whole picture that size (zoomed to fill);
  auto, saved as drawn and the whole picture the screen's 240 high (the sheet's 256 if something's below).
- Paint ideas (the user, 2026-12-07): a shading mode: each pixel a tool touches stepped up or down a
  gradient (a ramp's, or the ramp), from its own color (monochrome: the steps of one gradient; colors
  of several gradients each its own, trickier to manage); a monochrome mode for any brush, a copied one
  drawn in the color picked, its shape alone; the bucket's tolerance: an area out to every pixel not
  see-through, not just one color.
- Paint, the picture's size, explicit (the user, 2026-12-07): saving now trims to what's drawn, out to whole
  sprites from the corner (the sprites with anything in them); an explicit size instead, kept in the
  PNG's notes ("size 320x240"), saving exactly that, and the whole picture that size. Set by the command
  that types a size (as the sprites' is), or the whole picture's sizes; "auto" as now. Waits on Paint's
  room (93% of its instructions) till the compiler's redone.
- An image compositor (the user, 2026-12-07): layers for big pictures, which Paint can't keep (one
  sheet's room); an app with little tooling of its own, its room for the layers' buffers, each layer a
  picture Paint edits (a hop to Paint and back, as Maps' sheets are), composited and saved; Maps, or the
  vector drawing and animation app planned, could do it only if they leave room for big buffers.
- Paint, the whole picture (the user, 2026-12-06): a true full screen (320 by 240 at 1 to 1, no bars;
  zoomed with M, scrolled), and drawing anywhere on the sheet, not just in the sprite: the pencil, line,
  shapes, words and picker first (they draw straight into the sheet, little RAM); fill and gradient after
  (their buffers are a sprite's, 32 by 32 at most: the whole sheet's need about 10 KB more, a bit a pixel).
- Gradients of their own (the user, 2026-12-06): a gradient app, its files holding several gradients
  each (a name and its colors, in order, a line each: rinc gradient 1), so they're kept and reused;
  Paint picking one (its colors, not just the two ends and the palette between), and recent ones kept
  under the colors. Also a shading mode in Paint: a pixel stepped up or down its gradient (lighter,
  darker) as the pencil goes over it, and the many-selection's colors taken along one.
- Shape tools with options, unified (the user, 2026-12-06): paths (points, curves, closed or not) and
  rounded rectangles too, each tool's options (outline or filled, its radius, gradient or noise) in one
  place rather than a key a variant.
- Paint's layout (the user, 2026-12-06): PICO-8's 32 colors in two rows of 16 (each column a color's
  steps, its alignment easy to see), leaving room under them for more recent colors and recent
  gradients; and more room at the left for more tools, if they can't all be combined.
- Painting a whole picture, 320 by 240 (the user, 2026-12-06): sheets that big are already read and
  saved (up to 320 by 256), but the tools work on a sprite (32 by 32 at most: the preview's picture and
  the fill's stack sized for that). A picture mode: the sheet itself the sprite, shown 1:1 on the whole
  screen (or zoomed, scrolled), its tools drawn straight into it by pc, the preview drawn on the screen
  rather than into a copy, and the fill a row at a time (a small stack, not a pixel's room each). In
  Paint's room (the sheet's buffer is there already, 50 KB free besides), likely not expensive.
- Paint's checkerboard drawn as one tiled picture (pc.blitRows), not 500 rects: 7.5 to 5.8 ms (2026-12-05).
- Memory (the user, 2026-11-23: Paint's low room, with gradients wanted): done (2026-11-23): its second
  sheet-sized buffer (file, 82 KB) gone: a picture read into the sheet itself (its PNG's header checked
  first: one that's too big or not a picture leaves the sheet as it was), its rows spread to the sheet's
  width; saved and stashed gathered tight in place, then spread back (Blob.pack: a row at a time, native).
  The stash's restore reads a sheet's notes and flags without its pixels (Flagged.noted: they'd have
  landed over it). 204 bytes free before, 81 KB now. Tests: a whole 320 by 256 sheet round trip; a bad
  and a too-big file refused, the sheet kept; a restored sheet saved unchanged.
  Next, when wanted: flags a byte a sprite, not 3 Ints a record (about 14 KB more; a host change to
  imageWrite and imageFlags; a sprite size change re-lays 1,280 bytes, quick).
- Gradients (the user, 2026-11-23): linear and radial gradient fills, with dithering modes (ordered,
  noise, none, ...); maybe gradients as files of their own, edited in a small gradient app and kept in a
  project (a .grad of color stops), Paint reading just the one in use.
- Sheets of at least 320x240, for full-screen pictures.
- Sprites of any width and height, with what's past the sheet's edge counting as 0.
- The sprite size kept in the sheet's PNG.
- Font editing, once Rinc has font files.
- 8 flags per sprite.
- A sprite library for apps.
- Redrawing only what changed, if the board needs it.
- Selections as brushes (the user, 2026-11-13, to consider): a copied selection drawn with, as the
  pencil draws a pixel (stamped along a stroke), a lower-friction way than pasting each time; and brushes
  kept from one picture for others, a brush library (its own file, or a sheet of them).

## Sound

- Smooth sounds (the user, 2026-12-05): a sound's steps are discrete now (each step's pitch and volume
  held, the volume eased a little against clicks; only the slide effect glides, linearly, from the step
  before). An option, a sound's own, to run its pitch and volume through a curve instead: a cubic
  (Catmull-Rom, through each step's value and its neighbours') or a quadratic fit, so whole melodies and
  swells glide. Cheap on the second core (its coefficients worked out once a step, a few multiplies a
  sample); one more field in the sound's file, its toggle in Sound. Useful for voices, winds, sirens,
  and smoother instruments generally.
- From the user, 2026-12-03: sounds combined. Additive: a sound made of two or more (picked, then
  "combine" makes another sound), played as layers on more voices (cheap, costing voices) or mixed in
  one (each sample two waves: twice a voice's work, still small at 16 kHz). Subtractive: a filter on a
  voice (low-pass with resonance, cutoff per note: a filter lane, as the volume's), sweeps and plucks
  from the same waves. The filter first, probably: more sounds from the same notes; measure fw:audio.
  The user (2026-12-04): the second core must always keep up. So each layer added costs a voice (no limit
  of its own: the voices are it, and a song's are counted already), and the filter's cost per voice is
  measured with every voice filtered, the worst case, before it's in.

- Plays and writes WAV files through Rinc's synth now, at a quality picked (Ctrl+R). Which quality
  to start at, once heard side by side.
- Waves of its own (8 to 15), drawn in Sound, kept in the file with the sounds.
- An envelope for each sound (`pc.synthEnvelope`), kept in the file.
- A new UI.
- What's hard to use now (the user, 2026-11-29, trying it; for the design pass with Songs, on the ui
  library, before any code): how to change the pitch couldn't be found at all (the letters turned out to
  be piano keys: an on-screen piano might help those who know one, but music's made in Songs, so maybe
  just pitch up and down); Tab misses most of the fields; the chart is across, so Left and Right are
  wanted for moving along it, but values need Up and Down; how to change the speed couldn't be found;
  whether the octave does anything can't be told; the hints at the bottom only vaguely help (Help, the
  app, did). Ideas from it: Tab between the volume side and the pitch side; another way than up and down
  to show the other properties. The horizontal chart is fine, and Songs' time is across too: some
  alignment between the two apps is good.
- Design pass (2026-11-29, for the user to pick from): mock-ups in plans/sound-music-design (rinc
  path/to/sound-lanes.rio draws one): Sound as lanes under one time axis (A) or as a roll as Songs'
  patterns are (B); Songs' song as an arrangement (tracks as rows, uses as blocks) and a pattern as a
  roll with Sound's keys. Shared rules proposed: time across, Left and Right along it, Up and Down the
  value at the cursor (pitch: a semitone, Shift an octave), Tab between lanes and panels, settings as
  labeled ui values, the piano keys a shortcut only. Decided (the user, 2026-11-29): Sound as lanes,
  the whole pitch range shown (C0 to D#5, a pixel a semitone); Up and Down a semitone; the piano keys
  kept if it's clear when they work (the pitch lane's own, as a field keeps its letters, said in its
  hints); Songs' song as the arrangement, a refinement of what it has; both on the ui library, with
  Alt letters for as much as possible (the easy way around, alike in every app). And from a Songs note,
  straight to its sound in Sound, then back (the user, 2026-11-29: "sounds great"; as Files' picker is
  called, pc.call, Sound opening that file at that sound). Later, the same between Maps and Paint (a
  map's tile, edited in Paint, then back). Songs' pattern as a roll with Sound's pitch keys: yes, if
  their scope is clear (the user, 2026-11-29). Done (2026-11-30): Sound, then Songs, on the ui library.

## Maps

- From the user, 2026-12-03: clearer, on the ui library (as Paint and Songs now are); its tiles edited
  in Paint, called and back (as Songs' sounds in Sound); a full-screen mode and a real zoom, as Paint's
  (today a layer's tiles over 16 pixels are shown smaller to fit, nothing more): zooming out first (the
  user, 2026-12-04: more of the map at once matters more than bigger tiles). Tile sizes: each layer's
  sheet's sprite size, as Paint saved it in the PNG's note.

- Made (2026-11-07): tile maps up to 128x64 of a Paint sheet's sprites (square, or as its notes say:
  "sprite 8x16"), in a text file (.map), opened from Files.
- Empty cells are `--`, so sprite 0 is a tile like the rest. An `across` line keeps tiles in place when
  their sheet changes width (2026-11-08).
- Made (2026-11-08): `rinc map 2`. Up to 4 layers, each with its own sheet, tile size, size and pixel
  offset. 3 hex digits a cell (`---` empty). Layers grow as you draw past their edges, and Shift+F fits
  one to its tiles. 16384 cells in all, 1024 a side, set by the board's 256 KB app space. (`rinc map
  1` isn't read now.)
- Drafted (2026-11-09): `rinc map 3`, with things layers (sprites, or rectangles of them, placed
  anywhere, snapped or not, named), any number of named layers, sheets listed once, and the sheet
  picked from as it's laid out, with a kit of brushes: all built since (below). Format and library:
  rinc's spec/maps.md; the app: maps/help/README.md. Version 2 read until its maps are converted.
- Done (2026-11-09): Maps reads and writes `rinc map 3` (rinc's maps, rewritten: a map read and
  written a piece at a time, its cells, things and names in one room), and fills a row's run at a time
  (1 KB of seeds, not a 32 KB queue): 42 KB free.
- Done (2026-11-09): the sheet (Tab), picked from as it's laid out in Paint, a sprite or a rectangle of
  them; the kit at the right, the brushes picked lately (1 to 9, Ctrl+K keeps one); a rectangle put a
  sprite a cell; up to 8 layers, Page Up and Page Down picking them.
- Done (2026-11-09): the layers' list (Ctrl+L): work on one, add one (Ctrl+N), name it (F2), move it
  (Alt+Up, Alt+Down), take it out (Delete), hide it (V).
- Done (2026-11-09): things layers in Maps (Ctrl+Shift+N in the list): place (Space; Ctrl+Space, one with
  nothing to see), snap (S), name (Enter), move (Ctrl+arrows), take out (Delete), names shown (N); each
  a step undo takes back. Every command in the command list.
- Done (2026-11-09): Space held as the arrows move draws a stroke in Maps and Paint, and Delete held
  empties cells in Maps (rinc's new pc.keyHeld); tried on the board's keyboard too.
- Done (2026-11-09): selecting in Maps (Shift and the arrows, Ctrl+A), copy, cut and paste (the clip on
  the card, the stash's: no memory of Maps', and there after other apps), Delete and F on it (F: a filled
  rectangle); Ctrl and the arrows scroll the view, Alt and the arrows move a thing, Ctrl, Shift and the
  arrows the layer. Next: lines, replacing a tile everywhere, zoom.
- Next for Maps: lines, replacing a tile everywhere, zoom (each needs memory freed first: Maps has about 2
  KB); Maps onto rinc's undolog (its own log now).
- Done (2026-11-09): a stroke started on the brush's own tile (Maps) or the pencil's own color (Paint)
  erases just that one as it goes; Delete in Paint erases the pixel (held, as it moves; the sprite: Ctrl+A,
  Delete), and Paint selects too (Shift and the arrows, Ctrl+A), copies, cuts and pastes at the cursor.
- Done (2026-11-09): undo for every change to the map: layers added, moved (in the list, or a pixel),
  named, taken out (their cells kept as runs of 2,000, their things each, then the layer) and given
  another sheet (one that renumbers its tiles: undo starts again). Hiding a layer stays out (it's how
  it's shown). Maps' things: 768 at most now, till the libraries' code goes in flash.
- Done (2026-11-09): memory back (1 KB free to 11 KB): undo's steps and the state kept in maps's work
  (its room for reading and writing a map, empty between its calls), and maps's line buffer gone (a
  line read in place in work): load 338 ms, save 325 ms for a 38 KB map on the board (382, 339 before).
- Flags for cells (solid, say), once a game wants them.
- Naming layers in Maps (the file's `layer` line takes a name already), and reordering them.
- Done (2026-11-09): undo kept on the card (the stash's "undo", a binary log of steps, each its kind and
  length at both ends, so undo reads back and redo on), so it reaches back to where the map was opened
  and survives other apps and Files; 16 KB of memory back (22 KB free now). The log's head has its
  version (a log of another Maps isn't read), and each step's checked as it's read back (its ends, and
  the map as it left it): one that doesn't fit, and the log starts again.
- Undo for adding and taking out a layer, and for moving one (now there's room on the card for a layer's
  cells), and for a sheet's width changing.
- Done (2026-11-09): undo kept the same way in Paint, Sound, Songs and the editor (rinc's undolog, built
  from Maps' log): as far back as each file goes, there after other apps; Paint's, Sound's and Songs' 16
  steps gone (and their memory: Paint's 16 KB), the editor's 256 too. Maps keeps its own log for now.
- Paint noting non-square sprites ("sprite 8x16") for sheets of them.
- Done (2026-11-08): games read and draw maps with rinc's library, `maps` (rinc/library, as
  `/rinc/lib`), which Maps uses too. The format and the library: rinc's docs, spec/maps.md.
- Next (the user, 2026-11-23: after boot; recommendations, the user decides):
  1. Done (2026-11-23): sprite numbers that never move, the user's {column, row} way: tiles and
     things' sprites are a sprite's place in its sheet (rinc map 4, four hex digits a cell), so a sheet's
     width never renumbers anything (rinc's ROADMAP has the details).
  2. Text or binary on disk: a cell is 3 characters in the text (a newline a row), 2 bytes in memory.
     A 256x64 level is ~49 KB of text, against ~33 KB in binary; a full 1024x1024 layer is ~3 MB against
     2 MB, but that doesn't fit the board's memory anyway. Recommended: keep text (the editor and a diff
     read it; the hex editor isn't needed for it). If size ever matters, a run of empty or repeated cells
     written once with a count (`---*40`) shrinks typical levels several times over, still as text.
  3. Reading part of a map: sheets can be read in part already (pc.imageRead's `from` and size); a
     map's load reads all its cells into the room. Worth it once maps outgrow the room (a big world on
     the board): m.load given a rectangle reads just its cells (with a margin), the rest left on
     the card, and a game moving far reads the next part. Recommended: plan it with a world of several
     screens in a game first, so the shape of the call comes from a real need.
     The user (2026-11-23): maybe a layer (like things) that refers to regions of another map, kept in
     sync live: a room or a prefab drawn once and placed in many maps, each place following its
     changes. Doable as a "regions" layer kind: each entry a map's path, a rectangle in it, and where it
     goes; maps reads the referred cells when the map loads (or draws them from the other map's
     room). The costs: loading follows references (a missing or changed map, cycles to refuse), and
     memory holds both. To consider with libraries, below.
  4. A sheet for each layer: there already. Each layer names its own sheet (`layer 1 ground tiles 1`;
     up to 4 sheets, more with the app's own arrays), so a background layer and a foreground one can
     use different sheets now.
  5. Libraries (the user, 2026-11-23): the reason for sheets per layer and sounds per pattern is building
     things up as libraries: a map using regions of a map that's a library of rooms (3 above), a song
     using patterns from a song that's a library of patterns, each with its own sounds. The common
     need: a file referring to parts of another, read in at load (or saved in whole, as an export), with
     memory and loading juggled so it fits the board. Recommended: one design for all three (maps,
     songs, sheets), a reference being a path and a name or rectangle, plan first.

## Songs

- On the ui library (2026-11-30): the song's tracks an area (Up and Down the track, Left and Right the
  use), the roll an area (Up and Down a semitone, Ctrl an octave; Z to M and Q to U a piano, as Sound's, the
  roll's own while it's focused); every setting a labeled value with an Alt letter (Tab, too), Left and
  Right or its digits changing it, the pattern's name a field beside its number (no R). Ctrl+E in the roll:
  the sound at the cursor in Sound (pc.call, its file opened at it), Esc there saving it and coming back.
  Room: Songs and the ui together didn't fit the compiler's room on a 256 KB card; Rio now drops the
  procs nothing calls as it compiles (a library's procs an app doesn't use), and packs its code with a
  smaller map. Songs compiles with 400 instructions to spare and runs with about 3.7 KB free: a step
  more of either may need its buffers shared (the user's go-ahead, 2026-11-30, before trimming anything).
- Hung the board as it started (the user, 2026-11-29): fixed the same day, in Rio. Compiling it went
  through its tables' retries, and in one the compiler's view marks for a big local (above the slots it
  sizes them for) read and wrote far past their end: on the desktop unseen, on the board a fault (found
  by the board's new crash report: a fault's place kept over a reboot, said by the firmware console's
  frame). Rio's tests/errors.c keeps a case for it (the sanitizer's run in its CI sees any return).
- At the top right, "Blob[2805]": the size of the Blob a game gives the song player; cryptic to a user
  (the user, 2026-11-29, trying it): for the design pass.
- Up and Down changed values when going between tracks was wanted (the user, 2026-11-29): done
  (2026-11-30): the tracks an area, Up and Down its own.
- Memory (the user, 2026-11-23: Songs' low room): done (2026-11-23): undo's scratch (the song's text
  and a step's copy, 16 KB each) works in the song's text and the copy room (rinc's clipboard refills
  that at every paste); 132 bytes free before, 28 KB now. Ctrl+Tab's list drawn in Songs and Paint now.
  Tested: a copy, a change undone, then a paste: the copy.

- Made (2026-11-07): songs of up to 64 patterns, 4 channels of a Sound file's sounds, with loop and
  stop marks, played on the native synth, in a text file (.mus), opened from Files.
- Done (2026-11-09): a library for games to play a song, as Songs does: rinc's `songs`, beside
  `maps`, pure Rio, and Songs playing with it too. The app owns its memory, as maps's maps do:
  room for its sounds' notes, 128 bytes a sound, as many as it likes (Cloudlamp's 4: 512 bytes), and
  files read a line at a time, so no room for their text. Songs shows the room a song needs, Sound a
  file's, Paint a sheet's (pc.imageRead's), as Maps does a map's.
- Done (2026-11-13): patterns as piano rolls, arranged into a song (studio/plans/music-patterns.md):
  sounds placed in time on up to 8 channels, each at a pitch shift, volume and speed; patterns named,
  used again (the same pattern) or copied; each use's shift, volume and speed, ramped across it; the
  song's levers; version 2 files (version 1's open). Next there: copy and paste, a tracker view, Sound's
  "root to C", samples.
- Opening a sound in Sound, to change it there.
- Songs as WAV files, as Sound writes a sound.

## From making Cloudlamp

Rinc's apps/cloudlamp was made with these apps on the board, typed at over serial (2026-11-09):

- A new file named up front (or Files' save taking a typed path): the save dialog, the first time, is
  the hard part to drive by keys alone; a starter file opened by path stood in.
- Each app keeps one open file's state (its stash), so making a game's files takes over whatever was
  open; state kept per file would leave it. Done (2026-11-23): each file's place kept in the files the
  app had lately (rinc's recent library, beside its path: Recent.placeOf, recent.num), noted as the app
  leaves the file (another opened, Ctrl+Tab, Ctrl+N) and taken up as it opens again: Paint's sprite and
  cursor, Maps' layer, cursor and view, Songs' use, pattern, roll cursor, scrolls (and the roll, if its
  use still plays that pattern), Sound's sound and note. Each number checked against the file as it is
  now. Ctrl+W's file isn't noted again. Tested in each app: moved, Ctrl+Tab away and back: where it was.
  Not kept: undo (a log per file would cost the card room), and what Paint's flags or zoom show.
- Done (2026-11-10): Sound's = (and -) start the sound picked at its first note, not the row the last one
  ended on.

## From Cloudlamp's song

Cloudlamp's song (after Satie's Gymnopédie No. 1: bass, pad, lead, bell and wind, sounds 4 to 8; four
patterns, intro, theme, drift and rise, looping) was made in Sound and Songs on the board, typed at
over serial (2026-11-14), then brought into Cloudlamp's project with Files and the editor, and
installed. What got in the way, by priority (recommendations: the user decides):

1. Done (2026-11-15, Rinc's song player: rinc/plans/song-player.md): **a song's room exploded with
   speeds that don't divide its step.** Rinc plays each placement at its own speed now, so a song's room
   is its tables. Was: rinc's `songs` wrote each
   channel's notes at a unit, the gcd of its sounds' speeds and the step's: a bass of speed 14 under
   steps of 100 made it 2 ticks, and the song's room went from 159 bytes to 20,951. Songs shows the
   number but not why. Recommended: render each placement at its own speed (no common unit) in the
   library; or at least Songs saying which sound and channel drive it. (Speeds of 12, 24 and 48 under
   steps of 96 took Cloudlamp's song to 3,694.)
2. Done (2026-11-15): **a melody entered left to right on one channel scattered.** Enter put a sound
   on another free channel while its own still played (maybe the bass's or the chords'), and on a
   sound's tail it picked that sound (no repeated note). Now it places on the brush's channel, ending
   what plays there (as playing does), on the next free one only for a chord (a sound starting on its
   channel at that step), and picks only where a sound starts.
3. **Medium: the channels a game hears.** Songs offers 8 channels; a game starting a song at voice 4
   (as the help's example does) hears 4. Recommended: Songs showing the channels a song uses beside
   its room (`7 ch: voice 1 at most`), and the help's example saying so.
4. **Low: step lengths a step at a time.** A pattern's step goes by 1 per `[` or `]` (16 to 96: 80
   presses), and a new pattern starts at 8. Recommended: by 4 (`{` `}` one), as the length does, or a
   tempo field (beats a minute).
5. **Low: Ctrl+T's picker starts in the sounds' own folder** (`/rinc/save/sound`), not beside the
   song, where a game keeps them (apps are islands).
6. **Low: the title cuts the path mid-word** (`udlamp/cloudlamp.mus*`). Recommended: the name, or cut
   at a `/`.
7. **Low: the song's picture hides a bar under another on its row** (a held lead note under the pad's
   on the same pitch).
8. **Low: a held note in Sound** is the same key typed for each of its notes, then each volume:
   overlaps the envelope item (Sound, above), or a fill (the note picked, to the row picked, with a
   volume ramp).

And outside studio (rinc's roadmap has them too):

- **Medium: an app's files and its project's.** Sound and Songs changed `/rinc/apps/cloudlamp`'s
  files in place; the editor opens an installed app's source in `/rinc/projects/cloudlamp` (apps read
  only), whose song and sounds were the old ones: running the project played the old song, installing
  it would have put them back. Recommended: one rule for every app: an installed app's files are
  changed in its project (Sound and Songs too), and installing carries them over.
- **Medium: Files.** Pasting refuses a name that's taken (so: delete, then paste); recommended, a
  replace choice. Typing narrows the list but keeps the picked row's number (on `save`, typing `a`
  picked `stash`); recommended, the first match. A typed path (`apps/cloudlamp`) matches nothing in
  the picker; recommended, taken as Save takes one.

## From Cloudlamp's one map (2026-11-15)

Cloudlamp's two screens (island, yard; a things layer each) made one wide layer in Maps on the board:
the yard's cells copied into the island's widened right, its lamp into the island's things, the yard's
layers taken out, the rest renamed. What got in the way (recommendations: the user decides):

1. Done (2026-11-24): Ctrl+A in a things layer selects from the layer's own corner, so pasted elsewhere
   each thing keeps where it was in the layer (a selection made by hand: from its top left, as before).
   Medium: pasted things land by their own top left, not the selection's: copying a whole things layer
   to another, at another offset, loses where they were in it (the lamp, pasted at 160, 0, was at 120, 56
   in the yard's). Recommended: the selection's top left as the paste's corner (as tiles go).
2. Done (2026-11-24): Ctrl+T changes every layer that had the same sheet, said, one undo for all (not
   asked: the user can say if it should ask). Low: Ctrl+T sets one layer's sheet; a map of layers on one sheet needs it on each. Recommended: Ctrl+T
   asks "every layer on this sheet?" (or a command for it).
3. Low: the title cuts the path mid-word, as Songs' does.
4. Low: taking out a layer with things in it takes two presses, as one with tiles does: right, but
   the first press's warning goes away as the list opens (Ctrl+L), so it's easy to think it's gone.

## Pan (the user, 2026-11-16)

Pan in Songs' patterns (each sound placed: its pan, as its shift and volume are) and in its uses (the
whole pattern panned, maybe sliding to a pan at its end, as volume does), and maybe in Sound's sounds (a
sound's own pan, or a pan for each note). Rinc's voices pan already (pc's voice pan, -1 to 1, eased so
it doesn't click); the song player in C (rinc's audio.c) and the song and sound files would carry it: a
field in each placement and use, files of the old version read as centered.

## Sounds for each pattern? (the user, 2026-11-23: asked)

Not today: a song has one set of sounds, up to 32 (its .snd file's), and any note of any pattern can use
any of them. A set for each pattern would mean a pattern's sound numbers mean different sounds in
different patterns, which is confusing to edit and gains little while 32 is enough. Recommended: keep one
set a song. If a song needs more than 32, raise the count for the song as a whole, and only once a song
actually runs out.

## Parallel tracks in a song (the user, 2026-11-20)

A song's patterns in tracks played side by side, not only one after another: a drum beat in a track of
its own, kept going under the melody's patterns and changed on its own. Voices: a track's sounds take
voices as they come, and when more are wanted than there are, either the first pattern to want a voice
keeps it (a later one's notes dropped) or the voices shift automatically, each track to the free ones,
the furthest over dropping out. Recommended: shift automatically, the tracks in order (the first track
keeps its voices first), so a song written for fewer voices plays as written; the dropped notes shown in
Songs. The song file gains tracks (old ones: one track); the C song player (rinc's audio.c) plays each
track's position on its own. With pan (above), in the same file change. Not decided.
Decided (the user, 2026-11-23): voices shift automatically. Steps 1 and 2 done (2026-11-23): rinc's
player and songs library (rinc/plans/song-tracks.md): a use's track in its marks byte, tracks side by
side, voices shifting (a track's channels after the earlier tracks'), rinc music 3, pc.freeVoice and
sound(-1, n); tests/songtracks.py, on the board too. Songs' tracks done (2026-11-23): a row each,
lined up in time, T adds one, Ctrl+Up and Down, a use whose notes would drop outlined in red (help,
tests/songs.py). Pan done (2026-11-23): a placed sound's pan and a use's (and at its end: a sweep),
eighths -8 to 8; the song's tables grew (a use 11 bytes, a placement 9: a game's song Blob grows a
little, as Songs shows); written only when a song pans anything (older Rincs read such a song, centered).
A later track's voices are just the channels it uses (a bass on channel 6 alone: one voice). Songs'
brush pan kept as it restarts. Cloudlamp's song (on the board, with Songs): the theme sweeps -3 to +3,
and a second track, a bass at +4, loops under it. Fixed after (the user, 2026-11-23): Ctrl+Up and Down
did nothing on the board (a keyboard's arrow is held as it's typed: the held arrows took it; now Ctrl and
Alt arrows go to key, and the held ones stand aside; tests/songs.py holds one), and the playhead
followed the track played from (a track's use looping on itself jumped the view back each time round):
now the first track's, but for a use played alone. A pattern's own sounds done (2026-11-23): Ctrl+T in
its roll; only the sounds placed cost a game anything (rinc/plans/song-tracks.md); Cloudlamp's bass from
bass.snd, made in Sound and picked in Songs on the board. Next (recommended): patterns from another song
(the libraries item above), now that a pattern can carry its own sounds. Was next: a pattern's own sounds (rinc/plans/song-tracks.md:
the user wants it, easy and the RAM their choice).

## Snippet (2026-11-15)

Done: studio's Snippet app (snippet/snippet.rio, its help; tests/snippet.py) shows the code a game needs to load a
map, a sheet or font, a song or sounds, each size just what the file needs (tested: each pasted into a
game loads, and a byte less doesn't); Enter copies it as text, E shows a map's layers as an enum. Maps,
Paint, Songs and Sound each have "Copy a code snippet to load it" in their command lists (a call to
Snippet for the file as saved). The box is rinc's codebox library. It's an app of its own because Maps had
no room: the code inside Maps went past its instructions (94% before). Not in Files' Open with (two
apps for a kind make Files ask which, the first time: Enter on a .png would ask).
Next (recommendations: the user decides):

1. Medium: a whole project's code, from its folder (every map, sheet, song in it, at once), so a game
   starts as one paste.
2. Low: a sheet's sprites by name (Paint has none yet): constants for the sprites a game draws.
3. Done (2026-11-23): snippets as stash files. Snippet writes its code to /stash/snippet/<name>-<ext>.rio
   and opens it in Edit (copied with Edit's own selection; kept or changed there); Sys+Q in Edit comes
   back through Snippet (its mark, "edited") to the app that asked. A map's layers are always an enum,
   passed straight to maps's calls (Rio passes an enum as an Int). The apps' commands are "Open a
   code snippet to ...". Rinc's codebox library and its test are gone. Tested: tests/snippet.py (each
   file's code from its stash file, as Edit opened it, loads in a game; a byte less doesn't; Sys+Q back
   in the app that called; each app's command opens it in Edit). One edge: left from Edit some other
   way (Sys+Esc), the mark stays, and Snippet run on its own next goes straight back once.

## From working through Gem Hunt (the user, 2026-12-12: notes in /projects/gem/gem.rio)

Grouped into chunks; their order isn't decided yet.

- **Songs' rhythm: transcribing sheet music without pain** (the user, 2026-12-12: its format changes
  done before sharing, so files then only grow by additions, no versions; a piano roll that zooms out is
  enough, no sheet music view needed). A bar's beats shown (major lines every N
  beats, a meter per pattern: 3 or 4 or any), what a step is as a note (at 225 bpm and 4 steps a beat,
  a step is a 16th), triplets (a start offset?), zoom out in the roll, holds of any length (now they
  look capped at half a bar), overlapping holds laid out across voices, a sound's loop played while held
  and its rest on release; copying many patterns at once in the song (insert too); after a copy in the
  roll, the cursor at the selection's top left (as Paint's); a pasted note that doesn't play until it's
  deleted and placed again (a bug); undo scoped to the pattern or the song. Help that teaches laying out
  a rhythm. Maybe pattern editing as its own app (room), maybe sheet music view one day.
- **From trying Mountain King (the user, 2026-12-18: notes in /projects/mk/mk.rio on the board).**
  - Done (2026-12-18): a song naming another project's sounds (`../gem/gems.snd`) loaded silently, false
    with no reason (the songs library now says why; Songs warns on saving such a song); a new track or
    pattern took the song's sounds file, not the one the pattern it was made from used (it takes that one now).
    Tutorial: the hi-hat's and hit's speeds (1 is too short to hear), Smooth on the lead and bass, steps
    counted from 0 as Songs shows them, speeds Songs reaches in tens, the log (Sys+O) when a song's silent.
  - **High (before sharing):** Songs' use speed changes only by 10 and typing its digits doesn't take (the
    help says they do; fixed, 2026-12-19: 5 on the way to 50 was held to the lowest, 10, before the 0); Sound's copy and paste unreliable (fixed, 2026-12-28: on the shared clipboard, so a
    restart keeps it, and the notes selected; Songs' pasted chords on free channels); `-` and `=` sometimes change a setting, sometimes
    the sound (one key for the next sound, as other apps' next file); notes popping between them (fixed,
    2026-12-18, to hear: a voice started again while sounding, each song note on its channel's, was cut
    to nothing in a sample; now what it was playing fades out over a few ms beside it); the tutorial's music steps need
    screenshots (the bass especially) and a check by replaying them, as the theme's were.
  - Done (2026-12-18): a held note's loop let go early, so it and its tail end inside its bounds (its hold,
    else the next on its channel or the pattern's end), its bar drawn so; the roll's bars name a sound
    only where its channel fits too (`kick/1`), else its number (`2/1`) as before names.
  - Done (2026-12-28): Songs plays from the cursor in the roll; `<` and `>` move its piano an octave, as
    Sound's; a small piano on the roll's label line, the cursor's note lit. Left: the bass at B0 still
    only sort of bassy (a lower or fuller bass sound in the tutorial). `setSpeed` before playing makes
    notes start too soon in a game reading placeTime (check placeTime against the levers' speed).
  - Sound: the piano kept below the list of sounds instead of replacing it; wave names shown when several
    notes are selected; pitches above D#5 (the lane's top: the hit sound wanted higher).
  - Tutorials: effect numbers aren't shown in Sound, so naming the effects helps more than numbers;
    "replace everything from here down" steps and scattered changes are hard to follow: code organised so
    each step adds a part, or changes marked (comments, or Edit showing the diff); they're like the old
    BASIC type-ins, and that's fine (no copying from Help, on purpose, for now).
- **Sound: a name for each sound (the user, 2026-12-13: first, on Friday 2026-12-18).** Sound names each of
  a file's sounds (a setting beside its speed and loop: `kick`, `lead`), kept as an optional field at the
  end of the sound's line in `rinc sound 1` (absent: no name, so older files read as they are; no
  version), after the smooth field. Then shown wherever a sound is picked: Songs' Sound setting and its
  roll's bars (the name where the number is now, when it fits), Sound's own list; the songs library
  reading them (`Song.soundName(n)`, and finding one by name: `Song.soundNamed("kick")`); and Snippet's
  code for a sounds file giving an enum of them (`Sounds :: enum` with `kick`, `lead`...), so a game says
  `song.sound(-1, Sounds.kick.toInt())` instead of a number. Tutorials (Gem Hunt, Mountain King) then
  name their sounds. Smoother noise: done (2026-12-13, `.smooth`). Names: done (2026-12-18; the songs
  library keeps none: soundName and soundNamed read the file when asked, so effects keep their high bits).
- **Maps.** A command to set the size (not only Alt+arrows); tools like Paint's (F picks fill, not
  fills); layers after the tiles in Tab order though drawn above; the library finding a sprite in a map
  (the player's start) and the map's size without hard-coding; loops over a layer's cells made easier;
  the API taking a layer once (a layer value) instead of naming it each call; an app/library name pair
  that matches (Maps and maps, Songs and song: rename, or `import maps as m` in the code given).
- **Paint.** Shift+arrows selecting a rectangle of sprites in the sheet, for Delete, copy, cut and paste.
- **Sprite flags, smaller.** A flag's value stored in 1, 2 or 4 bytes by the highest flag used, and
  identical values shared (the index then names a value, not a sprite: a sheet of walls and floors keeps
  a couple of values).
- **Tutorials.** Gem Hunt: a file name early (saving before the edits are done); the code generation
  (Snippet) used or mentioned; some steps as exercises. New ones, each a different kind of game and feel,
  covering what Gem Hunt doesn't (below); a sheet music to song tutorial that becomes a rhythm game
  (epic public domain classical music with a drum track added, using most song features).
- Done (2026-12-19): what each teaches, as lists (Help shows no tables), and the planned ones, on
  tutorials/README.md (the user, 2026-12-19): a space shooter next (a long map, rocks to dodge, enemies
  placed in Maps and read by the code; two players as a "try it yourself"); a racer (maps as data, not
  what's drawn; two players, split screen); a dungeon crawler or offset-grid RPG (display tiles and data
  tiles apart).
- Done (2026-12-19), from following Star Run's steps 2, 3 and 7 by hand: Maps' F2 and a thing's Enter
  start with the old name selected (typing takes its place, Backspace clears it, as Files has it), not
  typed after; Sound's piano stays where it is as notes are typed (Q, Q, M was C5, C6, B6: each typed note
  moved it to its octave). Ctrl+N (the user's call, 2026-12-19): the same
  in every app, Rinc's Edit too: saved, a new file at once (Ctrl+Tab gets back); unsaved, one question,
  recent.drawNewFile's "a.png isn't saved yet." / "Start a new file anyway?" (Enter, Esc). It's in the
  recent library, not ui, as Maps and Songs had no room for ui.ask's (tests: each app's suite, editor.py).
  Undo doesn't keep a file left unsaved (each app's log starts again with a new file), hence the question.
- Done (2026-12-19): Star Run, a space shooter (tutorials/star-run): a long cave level in Maps, its
  enemies a things layer read by name; shots, sparks, lives; extras: shake, crystals glowing by color
  cycling (pc.shade), swarms, aiming turrets, a second player to try. tests/tutorials.py compiles every
  tutorial's whole programs (each whole game, and each step that gives the whole file).
- **What each tutorial teaches (the user, 2026-12-13):** a matrix, or a list, of the tutorials and the topics
  each covers: Rio (structs, enums, arrays, procs, imports, classes...), Rinc (pc calls: input, sound,
  pressTime, files, save:), Studio's apps (Paint, Maps, Sound, Songs, Snippet: which features), and game
  making generally (grids, timing, states, scores, sprites, physics). On the tutorials' page above the list,
  so a reader can find the one that teaches what they want; and kept as each tutorial is added.
- **A vector drawing and animation app,** whose paths sprites can also follow.

## Shipping

- Free, or with an optional donation, on itch.io, as a zip laid out like the card.
- Compiled images rather than source.
- License kept open between open source and paid for now.
- rincpc.com (the user, 2026-11-21): once it has a better home page, its prominent link is to itch,
  where a whole Rinc with studio is easy to get, pay what you want to start; the GitHub repo still
  linked, in a margin.
- The site's screenshots as a gallery (the user, 2026-12-20, for later): a shot clicked opens it large,
  arrows (and the keys) to the next and the last, Esc to close. The tutorials' shots link to their
  tutorials now: a gallery fits them only if the shot opens large and a link under it goes on to the
  tutorial, so decide that first.
