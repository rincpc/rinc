# Board speed everywhere: what to measure

DONE.md, Priorities (2026-11-15), 2. The desktop and the web charge each frame what it would cost on the Fruit Jam and run
no faster than it would. This is the list of costs the model needs, measured on the board by one bench
app and a tool, and re-measured every few weeks while Rio and the drawing code still change.

## The model, kept small (the web build too)

- One table of costs in board microseconds (or tenths of them), about 60 numbers, generated into
  `src/core/boardcost.h` from the board's measurements. It's the only part that changes when
  remeasured.
- Rio: a cost for each group of instructions (below, not each of the 173 ops). Each op maps to its
  group through a byte table, and the interpreter adds that group's cost as it runs: one add an
  instruction, so desktop is barely slower. A loop or proc the board would run natively is charged at
  its group's native cost.
- C calls (drawing, files, sound): a fixed cost plus a cost per pixel, byte or glyph, added where the call
  is made.
- Counted, not slowed (recommended, the user to decide): nothing is skipped and no op is made slower.
  A frame's costs add up on a board clock; at the frame's end it takes as many 60ths of a second as
  the board would need (over one: it drops to 30, as the board's waits for the next), and the desktop
  waits that long in real time. pc.time() reads the board clock, so an app timing itself sees board
  numbers. Tests and the web player's stepping run on the board clock without waiting (fast, and the
  same every run); turbo doesn't wait at all.
- The JIT's check of what qualifies, moved out of the Thumb-2-only part of jit.c so every Rinc runs it:
  a few KB of code.

## Rio's instructions (interpreted, and with the JIT)

Each measured as a loop of many, minus the empty loop's cost:

1. Moves and integer math (mov, add, sub, and, or, shifts, compares; the short forms).
2. Multiply; divide and modulo.
3. Float math (fadd, fmul; fdiv; itof, ftoi; sqrt, floor).
4. Branches and loops (jmp, the conditional jumps, fori, each), a loop's step on its own.
5. Loads and stores: a slot, a global, an array element (with its bounds check), a struct field,
   2-wide (vectors).
6. Vector math ([2]Int, [2]Float).
7. Calls: a Rio proc (call, ret, and per argument), through a proc value (calli), a host proc's own
   overhead (ffi, apart from its work).
8. Lists: push and pop, remove.
9. Strings and blobs: compare, slice, copy (fixed plus per byte), format to text.
10. log (only for its cost: the board's log goes to serial).
11. Native: groups 1 to 6 with the JIT, and a native loop calling C (rio_jitOp: log and most math).

## Drawing (each a fixed cost and a cost per pixel)

1. cls; the frame's own overhead (input, showing the frame).
2. rect, filled and outlined, small and large.
3. pset and pget, a call each.
4. blit: solid, with see-through pixels, scaled, mirrored or turned, clipped at the screen's edge, by
   size (8x8, 16x16, 32x32, a whole screen).
5. print: a glyph of the built-in font, of a sheet's font (pc.fontOf), proportional; textSize.
6. scroll; the half and quarter screens, if they cost differently.
7. imageLoad (PNG decoded, per pixel) and imageWrite (encoded).

## Files (a fixed cost for each file opened, plus per KB)

1. Reading and writing: fileRead/Write, At, saves, stashes, settings, the cache.
2. Directory listings, per entry; fileCopy, rename, delete.
3. audioLoad (WAV and ADPCM).

## Sound

Mixing runs on the second core, so an app pays only for its calls: sound, synth and song calls, a fixed
cost each. One check that heavy mixing (16 voices) doesn't slow the first core (memory shared).

## Apps

1. Starting an app: compiling its source (per KB), loading a compiled one, the JIT's compiling.
2. pc.call and returning (Ctrl+Tab between apps leans on it).
3. Input calls (btn, key, pointer, stick), time: a small fixed cost each, one number for all.

## An app's start, measured (2026-12-12)

The firmware console's `frame` says how the last start went: `start: N ms, launch to first frame (hash,
compile of which reading, image saved, image loaded, top level)`. Compiling Songs, Paint or Maps takes
3.5 to 4 s on the board:

- **Compute, about half** (Songs about 1.9 s; on the desktop about 17 ms): the compiler's code runs from
  flash through the 16 KB XIP cache, about 4M misses in Songs' compile. Making the compiler faster on
  the desktop (about a third) didn't move the board.
- **Reading the source, about a quarter** (Songs 1.0 to 0.8 s, both passes, about 225 KB with the
  library): the card waits about 0.33 ms before each command, so sd.c reads a run of blocks with one
  (CMD18), and keeps four files read open (their FatFs state; one opened again starts from its start).
- **Saving the image,** 0.13 to 0.9 s, once per change: the card's own speed varies about 3 times.
- **A cached image** starts in 0.2 to 0.45 s, most of it the app's top level.

No profiling with a timer interrupt on the board: a 10 kHz SysTick sampler hung it mid-compile (only
BOOTSEL brought it back). Timestamps around phases, and counters, are safe.

## Drawing by its path (2026-12-20)

A drawing call costs what the path its pixels take costs, as the board's code takes it, worked out the
same way on the desktop: the interpolator's rows (rinc_blitTm, blitRows) when the board would use it,
a gradient's rows by which loop draws them, shade by fill or blit. Shapes pay for their rows walked, and
polygons and paths for each edge a band of rows. Measured with apps/speed.rio's shapes() (ellipses,
triangles, polygons, lines, curves, rounded and turned rects, turned and doubled blits of 64-wide,
48-wide and packed pictures, blitRows inside, outside and wrapped, five gradients, shade, a sheet font)
and natives() (each instruction test as a native proc: only those are machine code now). Every test
within 13% of the board but a native call loop (19%).

## The next fit (2026-12-21)

apps/speed.rio's more(): badges in text, a proportional font and a fixed one (each with glyphs it has,
and lowercase it hasn't), a byte-a-pixel picture through a colour map, the half and quarter screens, a
colour list, a map's tiles as the maps library draws a layer, a native loop calling cls, the clip and a
target. Before, these were up to 105% off (clipped text: charged every glyph; badges 40% low; a
proportional font 61% high; a colour map 38% high; a small or zoomed cls up to 51% low). Now:

- Text by the pixels its loops walk: layout by its bytes (textSize, print's too); Rinc's own font, each
  glyph's rows with ink by its columns inside the clip (counted in rinc_charRows); a sheet font, a glyph
  it has, its rows inside the clip by its width; a badge, about 28 us. Spaces cost little, and glyphs a
  font hasn't are only an advance.
- cls a row at a time when it isn't one memset (a half or quarter screen, a target): 0.16 us a row.
- A byte-a-pixel picture through a colour map: its own path, 200 ns a pixel (a packed one's 276).
- A filled rect's rows, their first 8 pixels each (14 ns): short rows cost more a byte (rect1x9 was 18%
  off, now 0%).
- Unchanged, and right already: a colour list (shown, not drawn: it costs drawing nothing), clipped
  rects and blits, a target's rects and blits, the zoomed screens' rects and blits, a map's tiles (2%).
- Found: a native proc could call a host proc only with numbers: a vector or struct argument (pset's
  position, rect's or blit's optional ones left out) is a copy (movn), which native code couldn't make,
  so a native loop drew only by cls. Fixed in Rio (the same day): movn is native, a word at a time.
  nRect32, nBlit8 and nPset are native drawing loops, each within 6%.
- Native calls: Rio's plan (the desktop's guess of what the board runs natively) took a call's operand as
  the callee's entry, though it's the proc's index, so a native proc calling another was counted as
  bytecode: nCall's loop at bytecode's rate, its native calls at none (n_call fit 0, 15% over). Now n_call
  fits 139 ns a call and nCall is exact. tests/meternative.py checks both counts.

Every test within 10% of the board (convert, nFloat, rounded32, wideCaps40 the worst; 15% before, 19%
with the new tests). tests/boardpaths.rio's second line checks each new path against its plain one.

## How it's measured

- `apps/speed.rio` (bench.rio and drawbench.rio grown together) times each item above and logs one
  line each: `name fixed perUnit`.
- `tools/boardspeed.py COM3` runs it on the board over serial, writes `src/core/boardcost.h`, and
  shows what changed since the last run, so a faster blit shows in the diff (and in git).
- Checked against the real thing: the same bench run with board speed on the desktop, each item
  within about 25% of the board's; and apps (Paint, Maps, a game) through the firmware's `frame`.
- docs/guide/fruit-jam.md's Speed tables come from the same run.
- Remeasured every few weeks, and after a change to the VM, the JIT or drawing.

## Done (2026-11-20)

- Rio (built with `rio_METER`, the desktop's and the web's only): each instruction counted by op, in
  one place in the dispatch (the web player grew 10 KB: 215 to 225 KB); `rio_jitPlan` makes the JIT's
  choice of loops and procs on any machine (its check moved out of the Thumb-2-only part of jit.c,
  shared), so code the board compiles is counted apart.
- Rinc: `rinc_charge` on the drawing and file calls (rect and its rows, blit by path and pixels, scaled
  blits by their drawn blocks, print and textSize by bytes, files by bytes, images by pixels);
  boardcost.h the costs; a frame's end skips the frames the board would still be busy for; pc.time the
  board's clock. `rinc -turbo` off, `-board` for headless runs, `-nojit`, `-meter`.
- The firmware console's `jit off` / `jit on`, and `frame` counted from the app's start.
- The platforms' clock is a double now: a float of seconds since the board started had lost the
  microseconds within the hour.
- `tools/boardspeed.py COM3 rinc.exe`: the board restarted, apps/speed.rio run there with the JIT and
  without, the desktop's counts for each test, a non-negative least-squares fit, boardcost.h written,
  each test's error shown (`--check`: only that). About 2 minutes. `tools/boardframe.py` breaks a
  frame down (`rinc -board -meter`).

How close (the speed app's 50 tests, with and without the JIT, fitted): within 10%, but small rects
(17%) and SD writes (which vary run to run). Checked on what wasn't fitted: a frame of 60 printed lines
and 500 rects, 10.43 ms guessed, 10.47 on the board; falling sand's step 6 to 9% under, its drawing
within 5%; Paint on a font sheet, draw 5.9 ms guessed and 6.8 on the board, its opening frame 210 ms
and 177, 3 slow frames each.

Next: small rects' rows (the cost of a row likely depends on its width); app starts (compiling,
loading) not counted yet; a turbo setting (the web has none); tests that fail on a frame slow on the
board. (The readout is Sys+M's performance strip: on the desktop and the web, it shows board time.)

Recommended (2026-11-21, the user to decide): exported and web play skip a frame only past about 120%
of the board's time, so a game that plays on the board plays at least as well there; the developer's
window stays exact, with Sys+M's numbers. Apps kept under about 12 ms of board time a frame are safe
everywhere (the model's worst misses are 15 to 25%). pc.time() counted from the app's start (or a
pc.appTime(), with a way to reset it), so a Float keeps its microseconds; whole Ints for time since the
board started if wanted (pc.seconds() and pc.micros(): 68 years); frames as an Int at 60 a second last
414 days. A board run after the clock fix (2026-11-21): print2 (two letters a call) 26% under on the
board, from 17%: a short print's call cost moves with the code's layout in flash.
