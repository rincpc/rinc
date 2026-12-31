# Rinc: done

What's done, moved out of [ROADMAP.md](ROADMAP.md) (2026-12-28), grouped as the roadmap grouped it,
newest first within each group. An entry's date is when it was done, or the item's own date where that
isn't known. "(to try on the board)": done in code, not yet tried there (the roadmap lists these too).
Entries keep their wording, so some still say what was left at the time: what's left now is in the
roadmap.

## Decide first: changes that would break apps

- **2026-12-05:** **Decided (the user, 2026-12-04, the review page "Rinc Decide First"):** Rio's big values by value
  (done: Rio's ROADMAP, threshold 16 words, tested on the board's JIT too). Explicit JIT as `name ::
  native proc(...)`, a context word after `::` as `callback` and `static` are (no word taken from
  names), its error saying why a body can't go native, `-m` reporting what went native. `pc.soundSet`
  kept, but only discoverable once Edit completes the fields and enum values of a value whose type is
  inferred, on the board too (`pc.soundSet(v, .` listing the settings). pc's merges: transformBy into
  transform(m, by?), stick and trigger as one struct, screenSize from screen, appTimeReset into
  appTime(reset?), the three image flag calls as one, appError and checkError as one (7 procs); not
  triangle into polygon, nor curve into paths. Done (2026-12-05): transform(m, by?), sticks(player?) (a
  pc.Sticks: left, right, triggers), appTime(reset?), appError(path, message, check?): 85 host procs,
  RINC_MAX_FFI 86. Kept after all: screen and screenSize (screen(size) giving its size made every
  pc.screen(.half) need `_ =`, as Rio wants a value used), and the three image flag calls (Paint edits
  from the records, a stranded flag's too; a game reads a byte a sprite: both needed). Room for what's coming: pc.clip(r?), pc.target(img?), and
  colour tables as a map field on Shape, Blit and Text (no new procs). Edit: a new project rather than
  saving over one; /lib read only, Ctrl+Shift+S a copy into the project.
- **2026-12-04:** (settled 2026-12-04: `pc.print` reads UTF-8, `pc.textSize` measures, the UI library measures
  all its text; the 6-pixel grid leaning below is superseded). `pc.print` reads UTF-8, for fonts beyond ASCII; and text measured (a `pc.textWidth`, say) rather
  than counted at 6 pixels a character, which the apps' layouts (and the command list's "38
  characters") assume today; and whether a font is the app's or the system's. Decide these before
  `pc` is frozen. Later, and not breaking: the fonts themselves (glyphs past ASCII, a second size)
  and the system apps' text in other languages. Leaning (2026-11-09): text stays on a grid of
  6-pixel columns (cursors, columns and cutting text to fit stay simple), and apps ask `pc` for the cell
  (`pc.textCell()`, say: 6x9 now) instead of assuming 6 and 9, so a taller cell (6x12) changes only
  rows. Wide characters (CJK) take two columns, so measuring is counting columns, not pixels.
- **2026-12-04:** (settled 2026-12-04: `[2]Int` points and `pc.Rect` (pos, size) are used across pc and the apps).
  Points and rects, to discuss: a `pc.Point` (a struct of x and y, or `[2]Float`) and a `pc.Rect` (two
  points, or a point and a size) used across `pc` (rect, blit's source, clipping, hit tests) and kept by
  apps as values, if they're not much slower, since they could make drawing code easier to write and
  read. `blit` would take them too (notes/pc-long-calls.md).
- **2026-11-09:** `pc.keyHeld(k)`, a key held down (for drawing with Space held as the arrows move, in
  Maps and Paint), on the desktop, the web and the board: added to `pc` before its freeze.

## Next

### Held while the user tests (2026-12-21 on)

- **2026-12-28:** A check's tables, when one fills: Rio grows them in place and reads only the statement
  that filled again (Rio's DONE), so a check reads the program once. pc.referencesRio's retry at a 20th
  for the constants is gone (one check, a 12th: tests/checklib.py's big procs case fails without Rio's
  change). On the board: Edit's check of Songs 2.75 s (6 reads) to 0.64 s, Maps' 0.67 s to 0.66 s (1
  read); F2 on Maps' `stale` 5.2 s (7 reads) to 1.6 s, Songs' `pat` 8.9 s (12 reads) to 1.8 s; F12
  0.43 and 0.84 s to 0.40 and 0.43 s.
- **2026-12-28:** Edit: references, and rename in one look. Rio finds every place a name's named in one
  check (rio_setReferences: scope-correct, places streamed, nothing kept but what the host keeps), and
  pc.referencesRio(main, path, code, from, at, room, files, out) gives Edit its declaration's file and
  line (out empty: F12's, which pc.lookupRio did: gone, pc's procs 91, under the FFI cap with desktop's)
  or every place (file, where, how). F2 renames with it: one look (Esc stops it, a key typed has it look
  again after), then "To x: N in F files? Enter: yes"; it only ever changes the project's own files
  (its folder and the folders in it): a name declared outside it (a /lib or library module, /sys/pc,
  another app) is refused, "Declared in /lib/...: rename it there", nothing changed. Shift+F12 lists
  every place (Edit's list, as completion's: file:line and the line; places outside the project by
  their whole path), Enter goes there. On the board, Maps' `stale` (94 places, 7 files): 29.4 s
  looked for a place at a time, 5.0 s now; Songs' `pat` (165 places) 8.5 s; F12 0.4 to 0.8 s. A
  references check reads whole only the files that name it (the others' declarations, as completion's)
  and gives its constants a 12th of the room (a 20th, if that fills): Maps', Paint's and Songs' biggest
  names fit Edit's 104 KB with 6 KB or more to spare. An odd-sized room no longer fails a check silently
  (the compiler's room aligned). Edit 444 bytes free (416 before), the board's RAM 1392 as it was.
  tests/editor.py, checklib.py. (to try on the board)
- **2026-12-28:** Files: ask before overwriting. Saving (an app's Save as, through Files) onto a file
  that's there asks "name is there already. Replace it?", as Files' other questions look: Enter or Y
  replaces it, Esc or N goes back to the name. An app's own Ctrl+S on the file it has open doesn't go
  through Files, so it never asks. tests/files.py. (to try on the board)
- **2026-12-28:** Sound and Songs copy and paste bugs (Studio). Sound's copy lived only in its memory, so
  it was gone after anything that starts Sound again (Files, Sys+Tab, Songs' Ctrl+E), and it ignored a
  selection: it's on the shared clipboard now (kind "sound": the whole sound, or the notes selected,
  pasted at the cursor). Songs' pasted or moved notes kept their channel, so where that channel already
  started a sound at the same step one of the two was silent (a channel plays one at a time); they go to
  the next free channel, as placing one does (an old song's clashes: select all, Alt+Right, Alt+Left
  mends them). studio/tests/sound.py, songs.py. (to try on the board)
- **2026-12-28:** Edit: search and replace, rename. Ctrl+H replaces (what to find, Enter, what to put
  there; Enter replaces the one found and finds the next, Down skips it, Ctrl+Enter replaces them all,
  undone as one). F2 renames the name at the cursor everywhere it means the same thing, in the
  project's files (its folder and the folders in it), as Rio sees each place (the check and F12's
  lookup, a place a frame), so a local or a field of the same name, strings and comments are left
  alone; it says how many in how many files and asks (Enter); Ctrl+Z undoes it all, the other files too
  (kept in the stash), Ctrl+Y redoes it. Found on the way: a name declared in a project's part was looked
  up as /lib/projects/... (F12 there failed too). Room: completion's lists shared, Edit 416 bytes free.
  tests/editor.py. (to try on the board)
- **2026-12-28:** Songs: play from the cursor, octave keys, a small piano (Studio). In the roll, Space
  plays its use from the cursor's step (Shift+Space the song from there): pc.songPlay's how takes the
  step from bit 16 (Song.play(use, alone, step?)); < and > (or , and .) move the piano an octave, as
  Sound's; a small piano at the right of the roll's name shows its two octaves and lights the note at
  the cursor. tests/songrhythm.py, studio/tests/songs.py. (to try on the board)
- **2026-12-28:** Edit's check, from the keys lost during long work (the user, 2026-12-28): the check
  waits for a pause after anything done (an edit, a key, a file opened: Ctrl+Tab's list let go, say),
  and a check in progress stops as soon as a key, the mouse or a controller does anything (Rio's
  rio_setCheckStop, asked every 256 tokens; Rinc's rinc_inputPoll runs the board's USB host there, a
  window's events, -type's next key headless; pc.checkRio says 1): the key is Edit's at once, nothing
  queued or replayed, Edit keeps the last check's marks and checks again at the next pause. On the
  board: a key reaches Edit within about 12 ms of the poll and 0.15 ms of unwinding, a frame at most.
  The web has nothing coming in during a check (it's tens of milliseconds there). tests/checkstop.py.
  Rejected (the user, 2026-12-28): queuing keys during long compiles, which could surprise people.
  (to try on the board)
- **2026-12-28:** Edit's check of a big file froze it 1.55 s on the board, against about 0.5 s: Maps'
  check read all its files three times, a table filling each time (modules, then constants, sized from
  what the first, partial read used). A check's first tables now share their room as big apps use it
  (Rio: rio_checkLimits), so Maps, Paint and Songs fit the first time: 0.61 s on the board (0.29 s of it
  reading the card).

- **2026-12-28:** Native procs past 16 words, and small arrays stored natively (Rio's ROADMAP).
  Done in Rio: small arrays stored natively (2026-12-21), whole values past 16 words (2026-12-28, checked
  under qemu). (to try on the board)

### Friday 2026-12-04, in order

- **2026-12-05:** **Friday 2026-12-04, in order (the user, 2026-11-30; colour tables and Rio's fixes moved up 2026-12-02):**
  first Rio's (its ROADMAP): a table filling no longer hiding the real error (the measuring check reports
  its own error at once, no retries), and big apps starting faster (each step timed on the board, then
  fewer tries); explicit JIT
  (an app asks for a proc to be native); colour-mapped drawing (the colour tables below: a remap for every
  drawing call, then shade tables), in before the drawing's optimized, so the fast paths are written once
  with it (draw targets, below, likewise: the span writers given a base and a stride); the RP2350's
  interpolators for transformed blits (scaled, rotated: its hardware interp); faster drawing generally;
  Paint's further tools, gradients and dithering (on draw targets); more apps on the ui library (Help,
  console, Edit, Maps, the rest). Paint's redesign: done 2026-11-30 (layout A, key tips, expand,
  drawing across sprites).
  Done since: Rio's fixes, explicit JIT (`native proc`), colour tables (pc.shade, Blit.map), the
  interpolators, drawing speed's passes, gradients and dithering (pc.gradient), Maps on the ui library.
  Left (the roadmap): more apps on the ui library (Help, the console, Edit).

### From the user, 2026-12-02 on

- **2026-12-23:** From the user's testing (2026-12-23): Ctrl+Shift+P opens the command list in every app, as Sys+P does
    (rinc_queue: never typed to the app; Edit's and Files' own gone; tests/cmdlist.py). The mouse never
    held in: the desktop's full-screen mouse rect and the web page's pointer lock gone (tests/pointerfree.py).
    Hello out of the demos (DEMOS: the downloads, Studio, the site's demos page; still a test fixture).
    A nightly's files named by when it was built, UTC to the minute (rinc-202612231530Z-linux-x86_64.tar.gz;
    Studio's the same), the release still the "nightly" tag, replaced each time; a Mac app's version 0.0.0
    for one (tests/package.py).
- **2026-12-23:** Also (2026-12-23): Sys+Q at home starts it again, the recent apps kept; Sys+Shift+R there forgets them
    (tests/recentapps.py). Home's welcome from the user's board edits, its "Welcome message" command fixed
    (a key, read in ui.key()'s loop; tests/welcome.py). Where a build came from: /sys/version.txt and
    rinc -version, Rinc's and Rio's commits and the build time (tools/buildid.cmake, tools/web.py), an
    export's -version-line after them (Studio's commit); tests/version.py, Studio's tests/export.py.
- **2026-12-22:** (from the user's testing) the tools moved out beside the runners (the user, 2026-12-22):
  runners/web/rinc.wasm.gz and rinc-full.wasm.gz, runners/boards/rinc-fruitjam.uf2 (the firmware, to drop
  on the drive by hand too; other boards' later, beside it) and rinc-card.zip. The top program's slim
  like the rest; rinc reads a tool there when it hasn't it after its program (a build's), and moved away
  alone says where it looked. `-export -tools` from a slim rinc puts runners/' in. Studio's program is
  slim too, Rinc's runners/ beside it. Windows' zips hold their files at the top (Windows unzips into a
  folder already). A double-clicked rinc.exe closes its console only once its window's up (closed first,
  the window opened behind others: to be tried by hand). Setup's endings, "Finished." and "It couldn't
  finish:". tests/package.py, studio's tests/export.py.
- **2026-12-22:** (the user's Setup run: "apps/colors/parts/screen.rio: saved") a line from the board
  was taken before its end had come, so "saved 1234 bytes", read in two, failed a good file. Lines are
  taken whole now (src/desktop/boardlines.h); tests/boardlines.c (ctest board_lines). On the board:
  135 files over USB and the firmware from runners/boards/, from a download's layout.
- **2026-12-31:** (the user) Rinc Studio moved here (studio/: its apps, tests, export and itch text) and is
  CC0 like the rest; Rinc, Rinc PC and Rinc Studio stay trademarks of Context Free LLC. ci.yml's studio
  job makes its downloads for each system and the release job publishes them with Rinc's (and pushes to
  itch with BUTLER_API_KEY and ITCH_GAME set); tools/studio-fetch.py readies a release's for itch by hand.
- **2026-12-22:** (the user) the site and the tutorials moved here from Rinc Studio's repo (CC0, the
  user: fine): site/ (the front page), tutorials/, tools/site.py, and .github/workflows/pages.yml makes
  the whole site (the front page, the demos, the tutorials, Rinc's docs, Rio's). tests/site.py,
  tests/sharp.py, tests/tutorials.py (ctest site, site_sharp, tutorials). rincpc.com's custom domain
  belongs on this repo's Pages now (Settings, Pages).
- **2026-12-22:** (the user) runners/web/page.html, the web page's template beside the players (rinc
  uses it when it's there, else its own), so the whole web runner's in view. The site's front and demos
  pages grow with a wide window (text 17 px to 21 from about 1550 px wide: a 1920 screen reads as zoomed
  to 125%, its shots at twice); phones and Windows-scaled screens as before, the docs and tutorials as
  they were. tests/sharp.py's 1920 case, tests/package.py's page checks.
  Then (2026-12-22, the user: the text didn't grow with the shots): the text's sized from the shots
  instead (site/sharp.js): their grid on whole device pixels, in 80% of the window up to 1400 CSS
  pixels, and the text's column as wide, so the page keeps its proportions on any screen, at any
  Windows scaling or zoom (1920 at 100% and 1536 at 125% alike: shots 640 device pixels, text 26 px);
  phones as before. tests/sharp.py's cases (14).
- **2026-12-22:** macOS: "Rinc Studio is damaged and can't be opened" (2026-12-22, the user's Mac). An app's program now
    holds its code alone, with what rinc -export puts after the code (a bundle, tools) moved to
    Contents/Resources/<name>.rinc, which rinc reads from there (src/desktop/main.c's
    rinc_selfSection). A signature can't cover bytes after the code. The app is also signed whole, ad
    hoc (tools/package.py's signApp: codesign -s -), so Rinc's package job and Studio's build job run on
    macOS runners. Without an Apple Developer ID and notarizing, the first open is still right-click,
    Open (or System Settings, Privacy & Security, Open Anyway). tests/package.py's app checks.
    On CI's Mac, tests/package.py expects the signature (_CodeSignature/CodeResources, the program's bytes
    its own) and checks it with codesign --verify --deep --strict.
- **2026-12-22:** Helpers off Home (2026-12-22, the user: Snippet does nothing much alone): an app whose description
    starts "(helper)" (# Snippet: (helper) ...) isn't on Home's list; Files and the console still have
    it, and other apps open it. tests/home.py's two helpers. Snippet the only one; "UI demo" retitled
    "UI Demo" (kept: the user, good to explore).
- **2026-12-22:** Apps listed or not in Home (the user, 2026-12-10): an app only other apps call (a tile picker, say)
  left out of Home's list, its main file's first line saying so; still run from Edit, the console, or
  Files (opening an app's folder or main file runs it).
  Done as helpers off Home (above).
- **2026-12-22:** Web demos with a native proc (Shapes, Fly) didn't start (2026-12-22, the user, on rincpc.com): Rio refused
    their images where native procs are only measured (Rio's fix, tests/image.c). demo_site played them
    and passed anyway: the failure was only on the screen (text, so "something drawn"), its line never
    ended, so the page's console never had it (rinc_back now ends it: rinc_outEnded). tests/demosite.py
    fails a page whose app says "name: ..." or "name.rio:...", as a failed start does.
- **2026-12-22:** (the user's macOS try) Rinc.app (Finder opens it without a terminal; ./rinc, a link
  into it, for the command line), its runners inside it (an app opened where it's unpacked runs from a
  copy of the .app alone), runners a link beside it; its icon, src/desktop/rinc.icns (tools/icon.py).
  Studio's the same, "Rinc Studio.app" (tools/package.py --app). A held key repeats instead of macOS's
  accent menu (SDL_HINT_MAC_PRESS_AND_HOLD: C held for B, in Fly). Full screen: Ctrl+Cmd+F too (F11 is
  macOS's Show Desktop), and Rinc follows the window's own (the green button), so Sys+Enter, F11 or
  Ctrl+Cmd+F leave it, and the mouse is kept to the screen there as with Rinc's own. tests/package.py
  (the layout; in an app, its runners found inside it). The press-and-hold and full-screen changes need a
  Mac's window: for the user to try. Unsigned, a first open is right-click, Open (or System Settings,
  Privacy, Open Anyway).
- **2026-12-21:** exports for every platform, and the downloads. Decided (the user, 2026-12-21): a
  download a system; the top program with its tools after it (it works moved anywhere: Studio's too, an
  export of its own with -tools), and runners/ beside it with every system's program, slim, for new
  exports. tools/package.py makes the four (Windows a zip; macOS, Linux x86-64 and Linux arm64, a 64-bit
  Raspberry Pi, a .tar.gz) from CI's builds. `-export game -for linux-arm64` (a name's start will do, if
  it fits one); runners/ found beside rinc's real file (a link followed, macOS too), or -runners folder.
  Studio's download: its program and the same runners/. tests/package.py, studio's tests/export.py.
- **2026-12-21:** Exports for every platform from one machine (the user, 2026-12-20: exports stay command-line, for any
  build pipeline). Now `-export` copies the running Rinc, so it makes a program for its own platform
  only; `-web` uses the players built in. Recommended: a release carries the runners for every platform
  as files beside rinc (rinc.exe, the Linux and macOS ones, the web players, the board's image), and
  `-export game -for linux` takes the one asked for; nothing downloaded, and no runner holds the
  others (only the small ones built in: the web players and the board's image).
  - The download's layout (the user, 2026-12-20, asked): one per system, the same inside: Windows a
    zip, Linux and macOS a .tar.gz (so the programs stay runnable). At its top, that system's rinc
    (its tools after it: the web players, the board's firmware and card's files, so it works alone,
    moved anywhere); beside it, runners/ with the other systems' programs, lean (tools left out, as an
    export's: about 3.7 MB each), which `-export game -for linux` takes; and Studio's own files as
    now. An itch upload a system (butler channels: windows, linux, mac). One zip of every system
    instead: simpler to make, but Windows' zip loses Linux's and macOS's execute bits, and each
    download carries two programs its user can't run. Decided: one a system, the top program
    with its tools, runners/ slim (above).
- **2026-12-21:** board speed's next fit (plans/board-speed.md). Text by the pixels its loops walk
  (badges, proportional fonts, clipped text, glyphs a font hasn't), cls a row at a time (half and
  quarter screens, targets), a picture through a colour map (sprites recoloured), narrow rects' rows.
  Colour lists, maps, the clip and targets were right already. Every test within 15% (was 105% with
  the new ones). tests/boardpaths.rio's second line.
  - Done (2026-12-21, asked by the user): native procs draw. A vector or struct passed to a host proc
    (pset, rect, blit, print) is native now (Rio's movn); before, drawing from native code was cls
    only. And native calls are counted native: Rio's plan took a call's operand as an entry, so a
    native proc calling another counted as bytecode (its cost fit to 0, nCall 15% off); now n_call
    fits 139 ns and nCall is exact. apps/speed.rio's nRect32, nBlit8, nPset; tests/meternative.py.
    Every test within 10%.
    Lists' tests are exact (27 ns an element now that native time isn't charged to them).
  - Left: app starts (compiling, loading: not counted).
- **2026-12-21:** Setting up a board as easily as possible: an installer that flashes the system and copies its files
  in one step on supported boards, or at least clear step-by-step instructions. The user (2026-12-20):
  in Rinc itself, not only Studio, to get people on boards as easily as can be; imaging is the finicky
  part. Supported boards: the Fruit Jam only, for now, said plainly. Recommended:
  - The board's image built into the desktop Rinc as data (the firmware's raw image, about 1 MB; its UF2,
    twice that, made as it's written), as the web players already are: firmware, system apps and the
    desktop always the same version, nothing fetched (local only).
  - Flashing: the UF2 copied onto the RP2350's BOOTSEL drive (no picotool): Rinc finds the drive (its
    INFO_UF2.TXT names the board), says how to get there (hold BOOT, tap RESET), writes, and waits for
    the board to come back. Then the card: the system apps, library and help written to it, by a card
    reader (Rinc finds the card) or over the board's serial (as tools/install.py --system does).
  - From the command line (rinc -board-install, say) and from a desktop app with steps on the screen.
  - Tested on the board: the serial half and the flashing automatically (boardplay); the BOOTSEL and
    card-reader steps by hand, with a checklist, each release.
- **2026-12-21:** `rinc -setup-board` (src/desktop/board.c, docs/guide/fruit-jam.md). The firmware
  (gzipped, 586 KB) and the card's files (a zip, 361 KB: what install.py --system writes) built in
  by tools/boardsetup.cmake, from RINC_BOARD_UF2 (CI: the board's job's rinc.uf2). A board running
  Rinc is found by Raspberry Pi's USB vendor id and its answer, restarted at 1200 baud into its
  bootloader (the Pico SDK's), flashed by copying onto its RP2350 drive, then its files put over
  serial: 39 s on the board, files alone 18 s; `-to E:` for a card in a reader. tests/boardsetup.py:
  the reader's files, the flash onto a drive, another board's drive refused (Windows and Linux).
- Done (2026-12-21): the Setup app (system/setup), the same steps on the screen. The desktop's own
  module, desktop (src/desktop/desktop.rio: one host proc, setup, asked to start, to stop, for the
  step it's at and what it said, or for the card readers), its steps on a thread so the app draws
  meanwhile. desktop.txt in an app's folder lists it only on a Rinc with the desktop module
  (appfiles.list; pc.moduleSource("desktop") says whether). It adds 3.5 KB to the desktop program,
  exports included; the firmware and card files stay in the tools after it, not in exports.
  tests/boardsetup.py (from an app: the same files; stopped), tests/desktoponly.py.
- Later, with packaging (the download's runners and the like): the board's image and the card's files
  may move beside rinc as files, Setup reading them from there.
- **2026-12-20:** board speed's measures with only native procs native: each instruction test also
  a native proc of its own (apps/speed.rio's natives()), so native code's costs are fitted again (they'd
  come out 0, nothing native in the bench).
- **2026-12-20:** Exports without the tools (the user, 2026-12-20): every desktop Rinc carries the web players (1.1
  MB) and the board's firmware and files (1 MB), and -export copies the running Rinc, so a game carries
  them too, unused: 2 of its 5 MB. Recommended: those after the program in its file (as an export's
  bundle already is), not compiled in, and -export copying the program alone, with the game's bundle.
  Done (2026-12-20): tools/tools.cmake appends them after each link (cmake -E cat: no Python), linked
  again when one changes; a game's 3.7 MB, not 5.1 (Windows); startup reads only the file's end for a
  bundle, not all of it. tests/exportlean.py.
- **2026-12-20:** Words for the site and README (the user, 2026-12-20): "A computer that's yours alone: your card, your
  files. No accounts, no cloud, no network." Claims kept literal: Rinc and Rio CC0 from the firmware up;
  "all the way down" avoided (the RP2350 isn't open silicon, and Studio isn't open for now).
- **2026-12-20:** board speed's fit, drawing by the path the board's code takes (the user: shapes,
  shading, gradients, dithering, the interpolators and their pictures' sizes). Each its own cost
  (rinc.h's rinc_COST_KINDS), decided on the desktop as the board decides it: a shape's rows walked and
  a polygon's edges a band; a line's pixels a step; a gradient's pixels repeated (across, down: 42 ns),
  stepped (127), noise (200), radial (242), one at a time (1060); shade on a fill (17) and on a blit
  (43); a transformed blit's rows (1.5 us) and pixels, the interpolator's (a byte a pixel, rows a power
  of two wide, the row inside the picture: 43 ns) or not (193; packed or mapped 345); blitRows' alike
  (43, 72, wrapped 162); a sheet font's text (3.5 us a letter, unmeasured before: 0). 104 tests, 89 on
  the board, each within 13% but nCall (19%); before, the new tests were 2 to 100 times off.
  tests/boardpaths.rio; tests/boardslack.rio's frame 140 lines now (print was charged 22% high).
- **2026-12-20:** sharp pixels on the web. The player (src/web/page.html) sizes its canvas a whole
  number of device pixels each (CSS pixels times devicePixelRatio: 125% and 150% laptops too), on whole
  device pixels, again on resizing, zooming or moving to another screen; tests/websharp.py, and
  headless Chrome's shots at 1, 1.25 and 1.5 (each pixel 4 device pixels; 4 and 5 before). Studio's
  site and tutorials alike (its site/sharp.js, tests/sharp.py).
- **2026-12-20:** Turbo (the user, 2026-12-20). Rinc and Studio start at board speed on the desktop and the web, as
  now, so developing without it is on purpose. To add:
  - Done (2026-12-20): exporting with turbo chosen, `rinc game.rio -export game -turbo` (and `-web
    game.html -turbo`): the bundle carries the turbo setting (settings/turbo, on), a default the
    player's own setting wins over (a bundle's settings: storage's first); the setting itself, read at
    each app's start, on the desktop and the web (the board ignores it). -board headless as a window
    (board speed, unless the setting's on). tests/turbo.py. Left: changing it while running (below).
  - A system setting, turbo on or off, saved to Rinc's own storage (its settings, as the theme's are),
    changed while running (in Themes' or a Settings app, or the command list), on the desktop and the
    web; the board ignores it. Off by default.
  - A web page's own switch meanwhile (exports take -turbo already; a page has none): the setting
    above covers it.
- **2026-12-20:** newcomers' help (the user: not getting in the way, each once-shown word saying
  where it is again): Help's contents start with a primer (links, back, find, search) and Start here
  (home/help/start.md: the buttons by place, the system key and its keys, the window's and the
  browser's differences, Help); home's welcome, once a machine (settings:welcomed); the system key's
  strip with keys' caps; a game's first button read with no controller says the keys, once
  (settings:buttons-told). Help's tables with a narrow last column (under 24) as lists instead (Edit's
  keys had 13).
- **2026-12-19:** Buttons shown as buttons (the user, 2026-12-06): in help and the ui's hints, A, B, X and Y (or any
  character) drawn inverted in a rounded box, as a controller's buttons look, so they read as the
  abstract buttons, on the keyboard (V, C, X and Z now) or a controller alike, from context; a markup
  for it (in a help page's text and a hint's: [A], say), the ui library and Help both drawing it.
  - Done (2026-12-19): circled capitals, Ⓐ to Ⓩ, are the markup: `pc.print` draws each as a badge
    (its letter cut out of a rounded box; 2 characters wide since 2026-12-20, 12 pixels, so text
    after one stays in Edit's and Help's columns), so every app, help page and hint has them
    with nothing to parse. Edit types them (Ctrl+Shift+A, B, X, Y). Edit and Help count columns on
    the screen, not bytes: a badge 2 (as a Chinese character's would be), é 1, so the cursor, up and
    down, selection, clicks, Help's wrapping and its tables line up. The ui's controller hints, bars and fly use them. Left: Studio's apps and
    tutorials (Mountain King's "press A", Star Run's "V (or the A button)").
  Done since: Studio's apps and tutorials use the badges too (studio 62bdbde; Mountain King's "press Ⓐ").
- **2026-12-11:** Maps on the ui library, layout A, on the board too (compiled there, its procs
  packed as they end: Rio, plans/packed-procs.md); its undo and redo one step's code (applyStep), its
  parts merged in pairs (31 files a compile), 1,468 bytes free running. The compile hint keeps whether
  a program's procs needed packing ("rh2"), so it doesn't fail a first try each time it's compiled.
- **2026-12-11:** Maps on the ui library (2026-12-09, layout A of studio/plans/maps-design): tools at the left (Put,
  Erase, Fill, Pick, Select: Space, a click and A use the one picked), the map, and a panel of the
  layers, the sheet and the kit, each an area (Tab, Alt and its letter, a click); Ctrl+Enter the map
  full screen or the sheet big; - and + zoom out and in; Ctrl+E the layer's sheet in Paint; the bytes a
  game needs as "1024 B". Its buffers shared where they never overlap (a fill's seeds and the clip's
  read-back; the calls' arguments; the start's answer). Waits on the board's compile room to ship.
- **2026-12-11:** Friday 2026-12-11, before the Rio spec and the compiler's redo (the user, 2026-12-07): Paint's undo
  of big changes as area files (studio ROADMAP: one write, 0.24 s for 80 KB on the board; only the redo's
  rect saved on undo; a bounded number of files, deleted with the log), and the 32 flags (below), if
  they fit.
  Done: Studio f17ff5e and df004b5 (2026-12-11).
- **2026-12-11:** 32 flags a sprite, back from 8 (the user, 2026-12-07): the PNG's rnFg records 8 bytes (x, y, flags as
  4), not 5 (a version: old files read as 8 flags); pc.imageFlags and imageSpriteFlags giving 32 bits;
  the maps library's flags room 4 bytes a sprite (its room, a map's, 4 times: 1,280 sprites, 5 KB);
  Paint's flags in pages of 8 (PAGE: 4 pages), its undo's flag steps 4 bytes. Doable, a breaking change
  to the file and the library, so before 1.0's freeze, or not at all.
  Done: pc's files.rio has 32 flags (2026-12-11).
- **2026-12-11:** Rio's compiler redone in two passes, Friday 2026-12-11: Rio's ROADMAP. For Rinc: apps with more room,
  starting faster.
  Done: Rio's plans/two-pass-compiler.md, steps 2 to 8.
- **2026-12-07:** pc.rio split in the repo too: src/core/pc/<part>.rio, the parts /sys/pc serves,
  pc.rio its opening words and include lines that rinc -H (src/core/pcjoin.h) joins for pc_host.h, so
  pc_SOURCE is one text as before; /sys/pc.rio is pc.rio's opening words.
- **2026-12-07:** Edit called to open a file while it has unsaved changes (Files, say) shows the draft, with only a
  brief line: easy to miss, and looks like "it opened the file before" (the user, 2026-12-06, opening
  /sys/pc's parts from Files). Say it plainly and stay on it (a question: keep the draft, or open the
  file and drop it), never quietly. And /sys/pc.rio itself: a short file of its own, its opening words
  and its parts listed, so pc.rio is where it's expected.
  Done: /sys/pc.rio is pc.rio's opening words (2026-12-07). Left (the roadmap): asking about the draft.
- **2026-12-06:** Edit's completion from what's expected (Rio's rio_complete): a struct's fields in
  its literal (T{, and { where the type is known: name: T = {, x = {, a call's argument, a field's
  value), the ones not named yet; .value where an enum is expected (pc.soundSet(v, .); a name's type
  from what it's set to (s := pc.sticks(), s.), compiled or in the text. Tested in Rio
  (tests/complete.c), in Edit (tests/editor.py) and on the board. Before:
  Edit's completion of a struct's fields inside its literal's braces, from nothing typed: every field
  it has, so the options show (pc.RectOpts' outline, ui.Next's plain, font, flex).
- **2026-12-06:** plain letters either case (the user: Caps Lock broke apps, x and X apart).
  pc.keyBase gives a letter small, so an app's switch on it (all of Studio's and the system's) takes
  either; pc.shifted(c) tells Shift+F from Caps Lock's F (Shift held as it came; in a terminal, a
  capital is Shift's), for a key of its own on Shift (Maps' fit, Paint's noise gradient). Ctrl and
  Shift with other keys are as they were. Edit types the key as it came, not keyBase's (its test
  types a capital). tests/keys.rio (key_case).
- **2026-12-06:** the ui's focus frames (a view's, a list's marked pick, an area's) drawn as the frame
  ends (ui.done), over what the app drew after the widget (the user: later drawing covered them).
  tests/uifocus.py (ui_focus). Three at most; no clip of their own (a first try kept each one's clip, and
  its few more instructions put Songs, at 98% of its instructions, out of the compiler's room).
- **2026-12-06:** Help: pictures in a page (`![what](p.png)`, a line of its own, beside the page:
  help: names with their own extension keep it, help:tutorials/gem-hunt/game.png; rows kept for its
  height, drawn as they scroll past, one read at a time into 20 KB: (w + 1) * h of it, 160 by 120 say;
  not there, what it shows said); Rio's code colored as Edit colors it (a block of no language, or rio);
  typing a link's first letters picks it (the same letter again, the next; a pause starts afresh); a
  tutorial's pages (tutorials/) in lines of 12, the font whole, their code still 9; the contents a set
  by its title alone (its README lists its texts). Its row tables cut to 2048 (24 KB of text fills
  fewer) to pay for the picture's room: 16 KB free. tests/helppages.py (help_pages).
- **2026-12-06:** Help: bookmarks (Ctrl+D a place, the text and the heading over the top row, kept
  in save:bookmarks so Sys+R keeps them; Ctrl+B lists them, Delete takes one out); find in the text
  (Ctrl+F: from where it is, Enter the next, the match marked); a search of all of Help (Ctrl+Shift+F:
  each text read 2 KB at a time, so little room; a page of up to 40, each with its line; opened from
  there, found in it): under a second on the board over all the docs. Alt+Up a level at a time (the
  folder's SUMMARY or README, then the one above's). Only code tagged rio colored (the untagged blocks
  in the docs are layouts, formats and output). install.py takes a folder of help texts (no app in it,
  a README): install.py ../studio/tutorials. The board's docs were behind (apps.md without blitRows):
  install.py --docs after docs change, as the search showed.
- **2026-12-06:** (the user's) Edit runs with F5 alone (Ctrl+E is other apps' edit: Maps' sheet in
  Paint, Paint's ramps in Ramps); the web page keeps F5 for Rinc (a reload would lose the work),
  the browser F11 and F12. Sys+R starts the app again as it was left (its stash kept); Sys+Shift+R from
  scratch (its stash dropped: harder to press by mistake), both in the system's list. Help: its own
  commands in the system's list (Sys+P); bookmarks with no room of their own (read from their file into
  the names' room when wanted: 8.2 KB free); its contents made again when help texts come or go, not
  only apps (a text installed while Help's open shows without Sys+Shift+R). tests/sysr.py (sys_r),
  tests/helppages.py. The tutorial's first step: the project made from Files (Ctrl+N, its name), F5 to
  run (the user couldn't see how to make one: Edit's Ctrl+N hint said Ctrl+S; it says F5 now).
- **2026-12-06:** (the user's reports) Help colors "rio fragment" and "rio file" blocks (rio as the
  first word: 44 blocks in the docs had gone plain), and a scroll bar at its right. Edit keeps a new
  file, nothing typed in it yet, as it's left (back at it after Help, not at the file before), and an
  empty new one isn't marked changed. A worn button's bounce: what's held as an app starts, or as the
  command list closes, is free again only after 4 frames let go (rinc_QUIET), so a bounce isn't a
  press (Select, Home, then A's bounce had opened Home's pick, Audiobench); and A and B type no Enter or
  Esc while the command list is up. The web page: a key pressed since the last frame counts as held for
  one, so a quick tap between a heavy app's bursts of frames still locks a modifier (untested on the
  web: no headless browser here now). tests/bounce.py, tests/editor.py, tests/helppages.py.
- **2026-12-06:** Files, saving for an app: a folder made (Ctrl+Shift+N) is gone into, to save
  there (tests/files.py). Paint (studio): Delete and Ctrl+X in the sheet clear and cut the sprite
  picked, whole, undoable; Ctrl+N's new sheet back to 8 by 8 sprites (tests/paint.py).
- **2026-12-05:** Songs' song blocks and their words cut at the song's box (pc.clip; Studio's
  tests/songs.py). pc.target(image?), drawing into an 8-bit image, and pc.shade(table?, first?), a colour
  table keyed by the colour drawn and the one under it (256 bytes a colour from first), both drawing
  state as the transform and clip are (reset each frame and app) rather than fields on Shape, Text and
  Blit: no bigger calls for every app (Maps and Songs near their room), one rule for every kind of
  drawing (tests/drawtarget.rio: each kind, 1, 2, 4 and 8 bits a pixel by palette and by Blit's map,
  plain, scaled, transformed). The user to decide: state, or the fields. The board: Paint and Songs
  draw as before (within 1%), Maps 3% slower (4.1 to 4.2 ms), for drawing speed's pass. Not yet: the
  shapes demo's shading option (a sprite's and a rect's shadow or light over what's there); targets of
  1, 2 or 4 bits a pixel.
- **2026-12-05:** interpolator blits. On the board, a transformed blit's row is stepped by interp0
  (each pixel one read: its address), for a picture of a byte a pixel whose rows are a power of two
  wide (sheets), not mirrored, no colour table, the row's ends inside it; else C, as before. Four
  turned 128x128 blits a frame: 12.8 ms to 3.6 ms. tools/boardmatch.py draws an app on the desktop and
  the board and compares them pixel by pixel (tests/boardblits.rio: they match; an interpolator set
  wrong, 31,508 pixels off). Next for effects (the user hoping for many): a transform a row (Mode 7
  floors, wavy rows, a tilted plane: each row its own start and steps, through the same path); packed
  sheets (1, 2, 4 bits) and colour tables through the interpolator too (lane 1's second result a
  table's index); scaled blits (not turned) through it as well.
- **2026-12-05:** interpolator blits mirrored and through colour tables too (tests/boardblits.rio).
- **2026-12-05:** Drawing speed's pass, first round, done (2026-12-05), measured on the board: a filled path walked a
  band of 8 rows at a time (it was a walk a row, its arcs' points made again for each) and its arcs
  stepped by a turn (no sin or cos a point): the shapes demo's ring 13.3 to 1.0 ms, its pie 5.2 to 0.5;
  the demo shaded and turning 12.9 ms a frame (at most 29, 120 slow) to 4.2 (at most 7.6, none slow).
  Text and plain blits clipped once a call, not a pixel or row at a time, the target read once: Files
  2.11 to 1.79 ms, Maps 4.23 to 3.94, Paint 7.75 to 7.47, Songs 7.94 to 7.73 (all now as fast as before
  colour tables, or faster). Each change drew the same pixels as before (desktop renders compared; the
  board's by tools/boardmatch.py); a band with more crossings than it keeps falls back a row at a time
  (tests/shapes.py's comb). Next rounds: the desktop's board-speed model brought in line after the
  passes on the board (the user, 2026-12-05: its prediction for the shapes demo was 0.9 ms, the board
  4 to 13), then more of the hot paths (ellipses and polygons transformed, scaled blits through the
  interpolator).
- **2026-12-05:** pc.blitRows(image, top, rows, wrap?), each row of the screen its own u, v and steps
  (tests/blitrows.rio: every pixel as worked out, wrapped or not, both kinds of picture, clipped; on the
  board, tests/boardblits.rio by tools/boardmatch.py), and apps/fly.rio, a ground in perspective to
  drive around (2.6 ms a frame on the board). Polygons (and so turned rects and ellipses) filled a band
  of rows a walk, as paths are: the shapes demo shaded and turning 4.2 to 3.4 ms. Tried and not kept:
  scaled blits written a row at a time (no gain on the board: Paint's time is elsewhere, to profile).
- **2026-12-05:** effects, one chunk. library/ground.rio, a camera over a floor: its rows for
  pc.blitRows, and see/seeAll, where a point above the ground shows (tests/ground.rio: they agree).
  apps/fly.rio: a ship (a model of a few triangles, lit, banking, sorted far to near) flying over the
  ground, its shadow through a colour table, trees as sprites scaled by distance (through the
  transform: the interpolator), haze (the smaller grounds hazed at the start: a colour table for
  every colour the blending makes would be 64 KB a step), mip levels down to a pixel (averaged, so far
  off the ground's colours blend; the farthest rows one even colour: at a texel a pixel, the last
  colours sparkle). M and F turn the mips and haze off, to compare. 9.7 ms a frame on the board (14.2
  before seeAll: see's host calls, a point at a time). Next: a texture a model's faces (triangles
  through the interpolator), a sky that turns with the camera, a 3D scene of several models.
- **2026-12-05:** Gradients drawn fast, dithered as they're drawn (the user, 2026-12-05), after drawing speed's next
  rounds.
  Done: pc.gradient (2026-12-05).
- **2026-12-05:** the floor demo's ship banks the right way (the inner wing down; it was the
  outer), and its shadow is one triangle, its outline from above (two sharing an edge darkened that
  edge twice, through the table each time: the user saw it doubled down the middle).
- **2026-12-05:** (in Rio: its ROADMAP) Random, built into Rio (no host proc needed). Rinc's part,
  once lib/rio's bumped: core_host.h made again (rinc -H), and the demos' own generators (floor's
  trees) to use it. And pc.gradient's noise (a seed: dithered by noise, not the ordered pattern) with
  its pattern and noise starting at from, so a view scrolled moves them with it (tests/gradient.rio;
  the board by tools/boardmatch.py); a whole screen of noise 12.8 ms on the board.
- **2026-12-05:** drawing speed's next round. Paint's checkerboard (what's see-through) a tile
  drawn by pc.blitRows, wrapped, not 500 rects a frame: Paint 7.5 to 5.7 ms on the board (the sheet's
  3.0 ms of it to almost nothing; the rest mostly Rio's work, not drawing). pc.gradient(g?): linear and
  radial gradients, dithered (4 by 4 ordered) or banded, for shapes, lines, pset and text, in whole
  numbers so every Rinc picks the same pixels (tests/gradient.rio; the board by tools/boardmatch.py);
  a whole screen 0.6 ms down or across (a row's pattern repeated; rows repeating 4 apart), 7.4
  slanted, 10.5 radial. Looked over for more: the per-pixel loops are near their memory's speed; what's
  left is calls (a map's tiles a blit each: a host proc for a layer, roadmapped) and Rio's own work.
  After it, on the board: Paint 5.8 ms, Songs 7.8, Files 1.1; Maps 4.2, 6% over its best (3.9) with
  nothing new on its paths but a flag read a call: likely the firmware's layout (its drawing code run
  from flash through a cache, shifted as it grows); to look at in drawing speed's next round (the hot
  paths in RAM, if it pays and there's room).
- **2026-12-05:** Studio's Songs at the edge of its compile room (2026-12-05: pc's Gradient took it over, run from the
  card as Recent's and Snippet's tests run it); Rio's fixes for it (Rio's ROADMAP) bring it back, the
  Friday compiler's exact sizing the real answer.
  Superseded: the two-pass compiler's exact layout.
- **2026-12-05:** the floor demo's sky a dithered gradient (pc.gradient), deep blue down to the
  haze's colour at the horizon (9.8 ms a frame on the board, as before). A demo of gradients
  themselves (the shapes demo, a key for them; linear and radial, dithered and banded) to come.
- **2026-12-05:** maps.rio and songs.rio in parts (library/maps/*.rio, library/songs/*.rio, each
  under 30 KB), their main files the same names, including them, so an import finds them as before and
  installing writes over a card's older whole one; pc.rio as /sys/pc/<part>.rio (screen, input, data,
  sound, apps, files, rio, field), read only, cut from the firmware's own copy (no room of its own),
  listed in / as sys, in Edit read only too (tests/syspc.rio). Left: Edit going from a pc proc's use to
  its declaration there; Help linking to it. Before:
  Libraries split into parts, as apps are, so Edit can open each (its text holds 32 KB): maps.rio
  (52 KB), songs.rio (37 KB), and pc.rio (42 KB: its parts included from pc.rio, which rinc -H reads
  as Rio does).
- **2026-12-05:** pc.rio readable on the board (the user, 2026-12-05): the firmware's own copy (pc_host.h is made from
  it) shown read only at a path of the system's, /sys/pc.rio and its parts, not /lib (a copy there
  could be edited, and changing it wouldn't change pc); Edit and Help open it, and Edit goes from a
  pc proc's use to it.
  Done: /sys/pc and its parts; F12 opens a pc proc's declaration there (tests/editor.py). Left (the
  roadmap): Help linking to it, under fuller docs.
- **2026-12-05:** Colour tables (below), with the pixel under it: a sprite's colours mapped through a table that also
  sees the colour already there, even for a sprite of 1, 2 or 4 bits (a 1-bit sprite whose map darkens
  what's under it: a shadow; tables chosen per source colour, 256 bytes each), the big tables only for
  the low depths, where the room's small.
  Done: pc.shade.
- **2026-12-04:** pc.rio readable in Rinc, for reference: the firmware's own copy (pc_host.h's source) as a read-only
  file Edit and Help can open (say /sys/pc.rio), and Edit going to a pc proc's or type's declaration
  from its use. Help's docs alone aren't enough to find out what's there.
  Done: /sys/pc (2026-12-05), F12 going to a pc declaration (tests/editor.py).
- **2026-12-04:** Saving over a project: Edit saves an installed app's file into its project, made from the app if
  there's none; but if the project's there already, the file's saved into it as it is, over the
  project's own version, which may have moved on. Never save over (the user, 2026-12-04): a new
  project instead (chord2+, say), or ask whether to make one. Paint, Sound, Songs and Maps save through Files: check it asks before
  writing over a file too.
  Done: Edit's part (a new project, chord2+). Left (the roadmap): Files asking before it writes over a
  file.
- **2026-12-04:** The system's libraries guarded: /lib isn't read only in Edit (an installed app's files are), so a
  change there changes every app at once (and the card's copy shadows the built-in one). Read only as
  apps are, Ctrl+Shift+S saving a copy into the active project, where its import finds it first.
  Done: files.rio's read-only /lib, Ctrl+Shift+S saving a copy.

### Next, in order (2026-11-24, from Friday 2026-11-27)

- **2026-11-28:** **Next, in order (the user, 2026-11-24, from Friday 2026-11-27):** 1. the API cleaned up
  (plans/host-procs.md; storage done 2026-11-28: save:, stash:, cache:, settings: through the file calls; the pointer
  too: pc.pointerState(); and apps' files, by the library appfiles; the app list,
  pc.apps(out)); keys by name (2026-11-28: pc.ENTER, pc.UP, pc.CTRL and the rest), and Ctrl with a letter
  as the letter with Ctrl's bit ('s' | pc.CTRL, not 19: a terminal's bytes read so; pc.keyBase for an app's
  key switch); then text past ASCII in key() itself (2026-11-28): characters as code points, in order with
  the keys (é 233), the keys that type none from 0x110000 (pc.LEFT on), the modifiers bits 22 to 24 (pc.MODS),
  commands from bit 25 (pc.COMMAND); typing's UTF-8 read on every Rinc, AltGr's text as text; the board's
  keyboard is still US (layouts: the board's tables, and maybe keys by place, pc.keyAt, for games); 2. maybe the UI library first, if it helps (the user, 2026-11-24): the text
  field helper and the notice box folded into it; then the system and studio apps' UI cleaned up on it
  (plans/consistency.md: extremely
  clear for new users, extremely consistent, still very efficient for experienced ones); 3. more on
  drawing (gradients and image fills, clip, colour tables, drawing speed's pass).

### Next, in order (2026-11-23)

- **2026-12-05:** Draw targets (the user, 2026-11-30, for Paint's further tools): pc's drawing into an image in the app's
     memory (a Blob of w*h colors, as pc.blit takes) instead of the screen, then back: every primitive
     (shapes, paths, fills, gradients, text, blits) the same, cut to the image's size. So Paint's tools draw
     into the sheet with Rinc's own shapes rather than each its own code (ellipses, gradients and text for
     free), and apps get layers, cached backgrounds and composed sprites; the clip mask above is the
     same thing at a bit a pixel. To decide: a call to set the target (pc.target(img), pc.target() back) or
     a target argument; whether the transform and clip apply (likely yes: the same state); see-through
     (0) kept; the cost: the core's span writers given a base and a stride instead of the screen's, which
     costs a frame nothing when drawing to the screen.
  Done: pc.target (2026-12-05).
- **2026-12-05:** The user (2026-11-24): drawing modes through colour tables, as Picotron's. A full table (the colour
     drawn by the colour under it) is 256 by 256, 64 KB: too much to keep in the host; recommended (not
     decided), in steps: a remap for every drawing call (as blit's map, 256 bytes); then a shade table:
     each pixel covered becomes table[the colour under it] (256 bytes each: shadows, light, tint,
     glass-ish), the palette's hues and steps making darker and lighter ones easy to make (a tool, or a
     library); a few translucent colours (256 bytes each); a whole 64 KB table for an app that wants it.
     The user (2026-11-24): every table in the app's own memory (a Blob it passes), none kept by the
     host. Each a pixel read and written: slower than a fill, still a C loop.
  Done: pc.shade and Blit.map (2026-12-05).
- **2026-11-28:** The user (2026-11-24): a general UI library for Rinc, with layout (buttons, lists, fields, menus,
     dialogs, scrolling, focus by keys), used by the system and studio apps so they look and work alike
     (the consistency review). Recommended (not decided): immediate mode (each frame, ui.button("Save")
     draws it and says if it was pressed), the app keeping its own state; the library keeping just what
     it must between frames (focus, the hot item, scroll), by an id per widget. It fits Rio (no closures,
     no allocation), the apps already redraw each frame, and the board's room (no tree of widgets kept).
     Layout as rows and columns that the calls fill in order (a cursor that moves, sizes from text), with
     a measuring pass only where a size must be known first.
     A flat look and simple borders by default (the user, 2026-11-24).
     Easy above all (the user, 2026-11-24): hello world a line or 3, a kitchen sink as short as it can
     be. So: defaults for everything (the theme's colors, Rinc's font, a margin, top to bottom), focus
     and keys (Tab, arrows, Enter) from the order of the calls, no ids unless two widgets share a label,
     and an app's state in its own plain values (a Bool, an Int, a Blob[..] for text), e.g.
       update* :: proc()
         if ui.button("Hello") do log("hi")
       end
     The user (2026-11-28): approachable above all, and light in RAM; flow and form layout, fonts of other
     sizes, Alt letters, fields with up and down, widgets linked to commands, rich text and animation
     later. The design, for the user to pick from: plans/ui.md.
  Done: the ui library (library/ui), the system and studio apps on it.
- **2026-11-24:** (the user's raceworld): an app whose update was empty (its lines commented out) hung
     the board, all of it: the board's JIT compiled the empty proc (just its ret), and native code carries
     on at the ret, which was its own entry, now the jit op: around for ever. Rio's JIT leaves such procs
     out (src/jit.c; tests/jit_procs.rio, on ARM); checked on the board. The desktop and web have no JIT.
- **2026-11-24:** Drawing primitives (the user, 2026-11-24). Done (2026-11-24), first batch: pc.line; pc.rect with
  pc.Shape (outline, radius: rounded corners); pc.ellipse (a square box: a circle); pc.triangle (three
  points, filled or outlined); in C, clipped, charged as rect is; tests/shapes.py. Then pc.curve (a
  cubic Bezier, stroked: lines a few pixels long, its points by forward differences, adds alone); the
  ellipse outline's rows worked out once, the triangle's slopes once. Speed (the user, 2026-11-24):
  designed for it as they're made; a pass over all of them with drawing speed, after the transformed
  blit. Then pc.polygon (2026-11-24): its points a [][2]Int (Rio's ffi taking slices of [2]Int now:
  a sig's [ii]); filled by non-zero winding, a row
  at a time, no room needed (64 crossings a row at most). Polygons and curves take [2]Float points
  (2026-11-24: between pixels, for smooth turning and moving). Then pc.Path (2026-11-24): lines,
  curves and arcs in parts, filled (non-zero: holes the other way round) or outlined; 128 points in the
  app's memory; filled a row at a time, curves and arcs flattened only where they cross it, no room
  needed. Arcs alone: a path of one (an
  option of ellipse). Also (the user, 2026-11-24): gradients, with dithering options, as primitives
  (linear and radial fills), which Paint uses too; and Paint's tools to grow with them (line, rect,
  ellipse, triangle, curves, gradients). Before: pc had only cls, pset, rect, blit and print. Candidates,
  in the host (fast, clipped, every platform alike): line; a rectangle's outline; ellipses and circles,
  filled and outlined; filled triangles and polygons; arcs; Bezier curves (maybe in a library, from
  line). Antialiasing: hard with a fixed palette (a blend needs the colour between two, which the
  palette may lack): ideas, a dither of the two colours at the edge, or blending to the nearest palette
  colour (a table, 256 by 256 by a few levels, too big for the board as is); later, if wanted.
- **2026-11-24:** The user (2026-11-24): transformed drawing for everything, not just blit: one current transform (2x3,
     floats) over all drawing; vector shapes transform their points (a rect a 4-point polygon, ellipses and
     rounded rects flattened), images and text by each screen pixel's source (the transformed blit); no
     transform set, today's fast paths. Basics stay Int (pset, rect, blit, print). Done (2026-11-24), the
     shapes: pc.transform and pc.transformBy (each giving back the one replaced), pc.plain, moved, scaled,
     turned, turnedAround; every shape through it (rects and ellipses as polygons, paths a piece at a
     time); plain again each frame and app; tests/transform.py; the shapes demo's T. Host procs past
     rinc's cap (RINC_MAX_FFI): 120 to 122 (each a slot in both VMs: the board's RAM, short). Then blit and
     print through it (2026-11-24): each screen row's span worked out from the image's edges, the image's
     pixel stepped in 16.16 fixed point (two adds a pixel; a byte a pixel read straight); the board: a 64 by
     64 image at scale 2, 2.0 ms plain, 2.8 ms turned. The transform is of the plane the pixels tile (a
     scale of 2: as blit's own). The shapes demo: a sprite, spinning, the scene tilting (Left, Right).
     The user (2026-11-24): with host procs near rinc's cap, more optional params (a how? as Shape and
     Blit are) rather than more procs; to weigh as calls are added.
     Recommended (the user
     agreeing, 2026-11-24): two calls, one applying a transform on top of the one there (nesting: a
     part's own turn inside its whole's), one setting it outright, each giving back the one it replaced
     (to put back: no stack in the host); kept until changed, and reset at each frame's start and each
     app's (a forgotten put-back can't leak further); the clip rect alike. Perspective (to decide): the
     textured triangle taking each corner's depth from the start, so perspective (a divide each 8 to 16
     pixels, a few percent more) is an option later, not a new call. For 3D later: the app
     (or a library) projects its points and draws screen triangles textured by their corners' image points
     (the same machinery as the transformed blit; affine, as early consoles').
     Done (2026-12-05): `pc.clip(r?) -> Rect`, the clip rect: every kind of drawing cut to it (not cls),
     the one it replaced given back, reset each frame and each app (tests/drawclip.rio); a list's rows cut
     to their boxes in the ui library (tests/ui.py). Not yet: the rest of the ui library's boxes (a
     dialog's question, a label scrolling in), and its clips inside an app's own (nested: the two
     intersected), each a little more code, Maps' compile having little room to spare.
     Clipping (the user, 2026-11-24): a clip rect (every span cut to it: nearly free; scrolled panes, the
     UI library, split screens); then convex clips (any transformed rect, triangle or convex polygon: one
     span a row, so each span's cut cheaply); and any shape at all through a mask in the app's memory
     (a bit a pixel: 9.6 KB for the screen), drawn into with the shapes themselves.
- **2026-11-23:** Cloudlamp's dialog font and text (4 below), made on the board with the apps, as a person would.
  Done (2026-11-23): dialog.png, 5x6 cells, proportional, the 31 characters its lines use, drawn in
  Paint on the board (by keys); the notice library takes a font (Notice.font: its box two of its lines
  high; tests/notice.rio); Cloudlamp's dialog in it, its title taken out (title.png left in its folder,
  unused, for the user to keep or drop). Left for the user: touching up letters (its "s" reads small).
- **2026-11-23:** Close (drop a file from the recent list; Ctrl+W or such, 1b's note) and Ctrl+Tab in every studio app.
  Done (2026-11-23): rinc's recent library (the editor's list and walk, moved out): Ctrl+Tab and
  Ctrl+W (close: out of the list, the one before opened; not saved: again drops the changes) in the
  editor, Paint, Maps, Songs and Sound. Paint and Songs had almost no room (372 and ~500 bytes free):
  they say the pick's name instead of drawing the list (the compiler leaves draw out); Paint's fill
  stack made 2-byte (2 KB), its flag records sized to a whole sheet of 8s (1,280: 1.4 KB) and its flag
  buffer to 384 bytes. Tests: rinc's editor.py (Ctrl+W), studio's recent.py (each app). Ctrl+W chosen
  (the user's note: one finger slipping; it only drops a file from the list, and asks first if unsaved).
  The user (2026-11-23): later, maybe simple 3D and an ultra easy 3D modeling app, after a transformed
  blit with shading; and text formatting, text animation and visual novel features in a library.
- **2026-11-23:** The user (2026-11-23): the recent apps (Sys+Tab's) kept over a restart: done (2026-11-23), in rinc's
     own stash (/stash/rinc/recent), an app gone since left out, garbage there never stopping home; Sys+Q
     at home forgets them. Tests: tests/recentapps.py.
- **2026-11-23:** Studio state per file (done 2026-11-23: each file's place, in the recent list); Maps' cleanups
  (paste anchor, Ctrl+T for every layer); map parts as brushes.
- **2026-11-23:** Sometime: drawing speed, and a transformed blit (rotated, scaled: 3D-ish); the Cloudlamp tutorial
  (it would help polish how things work).
  Done since: drawing speed's passes and the transformed blit. Left (the roadmap): the Cloudlamp
  tutorial.

### Priorities (2026-11-15)

- **2026-11-23:** With it (the user, 2026-11-23): a command to drop a file from the recent list, Close (Ctrl+W, as in
  browsers and most editors; in the command list too): the file shown leaves the list and the next one
  comes up (unsaved changes asked about first), without leaving the app. For files looked at a while
  and done with, a snippet opened from Snippet, say. In the editor first, then the shared library.
  The user (2026-11-23): Ctrl+W may be OK, but one finger slipping shouldn't do something else (W is
  next to Q, and Sys+Q quits the app). Recommended: Ctrl+W, since it only drops the file from the
  list (it's still on the card, Ctrl+Tab's list or Ctrl+O brings it back, and unsaved changes are
  asked about), so a slip costs little either way. Not decided.
- **2026-11-23:** the {column, row} way (the user's pick): see below. Was: a map's tile numbers are a sheet's sprites counted across its rows, so a sheet saved
  wider (Paint saves as wide as what's drawn) renumbers them. Maps notes each sheet's across and
  renumbers when it opens a map (maps's refit), but a game's m.load doesn't, so the game
  shows the wrong tiles until the map is opened in Maps and saved; and Rio code naming sprites by
  number (pc.spr) has nothing to renumber it. Recommended: a sheet's across is set when it's made
  (16 by default, as fonts are: a sprite's number then reads row * 16 + column) and kept in its
  notes; Paint saves it that wide, empty columns too, and it grows only down, so numbers never move.
  Changing across is a command of its own that says it renumbers; readSheets refitting too, as a
  fallback for sheets made elsewhere. The other way (the user, 2026-11-20): sprites always named by
  2D place, {column, row}, in code and maps, so any width works and nothing's noted. Recommended
  for maps: a cell as two bytes, column and row (sheets up to 256x256 sprites), written as four hex
  digits (`0301`, `----` empty) in `rinc map 4`, still text; never renumbered, on save or anywhere.
  Done (2026-11-23): `rinc map 4` (cells and things' sprites as 4 hex digits, column then row; no
  across on sheet lines); maps 3 and 2 read and made {column, row} with their across, written as 4.
  maps: at() -> [2]Int ({-1, -1}: none), filled(), set(layer, p, {c, r}), clear(); Thing.sprite
  [2]Int; for editors cell()/setCell() packed (column + row * 256, NO_TILE 65535) and
  packed()/unpacked(); flagsAt by {column, row} in the sheet as it is now; refit, renumber, across
  and EMPTY gone; start() and sheetFor() without across. Its work 4224 bytes (a 1024-cell row, 4 KB,
  fits). Maps keeps tiles packed (the fill's mark: 65534, so {254, 255} can't be placed); its undo
  log version 2 and state 5 (older ones dropped, not misread). Cloudlamp: filled(), its visitor
  {4, 0}, its map converted. Tested: tests/maps.py (map 3 across 3 read as {column, row}, map 4
  round trip, packed limits, flags by place, a 1024 row), studio's maps.py (125, a sheet grown or
  shrunk keeping tiles, a map of before), snippet.py; the board (Cloudlamp from its map 3; Maps on
  the user's raceworld map).
- **2026-11-23:** Also (the user, 2026-11-20): Ctrl+Tab in every studio app as in the editor (the files had lately,
  walked while Ctrl's held), from one library (the editor's files.rio recent list and walk, moved
  out), with Paint's step 4 (plans/sheets.md). A gradients view in Paint, later.
- **2026-11-23:** Cloudlamp as a walkthrough (4 below), its setup made of studio's snippets as they come.
  Cloudlamp's dialog font (the user, 2026-11-21): the text at the bottom in a font of its own, smaller
  than the built-in one and proportional, made as a person would, on the board in studio's apps
  (Paint's font sheet, then the game's code changed in Edit), not on the host; the "Cloudlamp" title
  at the top taken out, as the dialog is the better font exercise.
- **2026-11-23:** Studio from Cloudlamp: state per file (6 below); Maps' paste anchor, Ctrl+T for every layer
  (studio's ROADMAP).
- **2026-11-22:** `/` as Rinc's root (the user, 2026-11-21): apps say `/projects/...`, not `/rinc/projects/...`;
  storage keeps /rinc/ on the card. Devices stay short names at the top (recommended: /stick, no
  /devices/ level). Plan: plans/root.md; after writing to the stick. Done (2026-11-22): apps use /;
  the board's card updated. Left: boot and the clipboard into folders (the top only folders). Boot done (2026-11-23):
  /save/rinc/boot, the old /boot carried over once and taken away (tests/boot.py; the board's moved).
  The old /clipboard file is a leftover (the clip library keeps /stash/rinc/clip): deleted on the
  user's card; recommended: boot to /save/rinc/boot (moved once). Asked (the user, 2026-11-22): are
  /save/rinc and /stash/rinc better as sys? Today rinc there is Rinc's own owner name, fixed (an
  exported game's storage takes the game's name, but inside it, Rinc's own is still rinc), so nothing
  changes with an export's name; sys would only say "Rinc's own" more plainly. Low priority, the
  user to decide.
- **2026-11-22:** Long jobs in pieces (the user, 2026-11-22: very important): Files copying a file or a folder a
  piece a frame (pc.fileReadAt and fileWriteAt), a progress line, Esc to stop; a thumb drive takes
  about 120 ms a small file, so a folder of 50 froze the screen 6 s. Then other long jobs the same
  way (deleting a big folder, saving a big map).
  Done (2026-11-22), Files' pastes: a copy, or a move between drives (copied, then the sources
  taken away), a job a piece a frame (files parts/jobs.rio: a folder made, or 8 KB of a file, a
  step); "Copying 9 of 28: name (Esc stops)"; Esc, or leaving Files, stops it with no file half
  there. tests/stick.py (part of it after a few frames, all of it after enough, Esc, left in the
  middle of a big file, a move onto the stick), failing on the Files before. On the board: about
  3 files a second onto the thumb drive, the screen keeping up. Then (the user: /apps pasted onto the
  stick looked hung): the progress line had been too long for Files' message (53 characters) with a
  long path, so nothing showed: now the file's name, cut to fit; the folder shown refreshed as the job
  makes one in it; deleting a folder a job too ("Deleting 3 of 40"; an app's or project's through
  pc.appDelete as before). On the board: /apps (157 files) onto the stick, about 1.5 a second with
  pictures, shown as it goes. Then (the user: still felt locked up, arrows did nothing): folders
  looked in as steps too (the first piece at once, "8 of 8+" while more's found), a small file
  read and written whole, steps a few milliseconds a frame, Files usable meanwhile (only what
  changes files waits); deletes charged a write's cost on the board clock; and what's copied is
  what's shown (a filter typed dropped hidden selections: up from /stick, save typed, Ctrl+C had
  copied the stick). Then (the user: still unclear what was happening; wanted a plan made first, a
  box in the middle with a bar, and the plan's surprises handled): a job is planned (a folder
  looked in a step, its files and sizes written to a plan in /cache/files/job, as long as it needs
  to be), then done by it; a box from the moment it begins (Looking: folders, files, size; Making
  folders: 21 of 74; 17 of 92 files, 85 KB of 630 KB; the bar by bytes, a folder as 4 KB); Esc
  stops it, the rest waits (modal); what's not as planned (gone, another size, a damaged file, a
  folder too big to list) said in the log and counted; its start and end logged. Tests: said at
  once, 400 files, a damaged file on a zip stick. Left: a job carried on after coming back; the
  stick's flush after each write (each folder made takes about 0.4 s there) maybe once a file.
  Then (the user: stalled at "Looking: 74 folders, 105 files", then done): two board things. A
  file's size was found by reading it all, 256 bytes at a time (rinc_readFile): now storage's own
  size, and only what fits read; planning /apps (157 files) 1.2 s. And the display: the picture is
  copied at a refresh only between an app's frames, so frames back to back, each longer than the
  display's (a stick's writes), left the screen as it was the whole job: now a frame none of whose
  pictures was shown waits for the next refresh (video.c's rinc_waitShown, at most a 60th of a
  second; the copy 3% slower). The user saw it moving. The job's log says how long planning and
  the whole job took. Not tested automatically (it's HDMI's): tried on the board.
  Then the stick's speed (/apps onto it, 157 files, 74 folders): 98 s to 76 s. Folders made only when
  a write finds them missing (not looked up each write); the stick flushed a quarter second after
  writing pauses and at least every 2 s while it goes on (not at each close: it was never the cost);
  a folder made cleared from 32 KB of zeros in flash in a few writes (FatFs's ff_zeros), not 32
  writes of a sector. Measured (the firmware console's stick: reads, writes, flushes): what's left is
  Pico-PIO-USB's one packet a 1 ms frame (64 KB/s, ~8 ms a block); FatFs's tiny buffers made no
  difference (2,504 reads without, 2,529 with). The stick to the card: 52 s. Further, only by more
  packets a frame in Pico-PIO-USB (a submodule: a patch, or upstream; CPU time in its interrupt):
  maybe 5 to 10 times as fast; not now (the user to decide).
- **2026-11-21:** In and out, one way everywhere (the user, 2026-11-20: once current work settles, a priority):
 getting files, apps and projects into and out of a Rinc made easy and the same on every Rinc.
 A thumb drive on the board, a zip dropped on the desktop or web player, an export (rinc -export,
 -web), a download from the web player: each one a volume that comes and goes, as a drive does
 (a zip dropped is a drive plugged in; taking it out is saving it back). An app for it (Files', or
 its own): what came in and what went out, when and from where, so work can be followed both ways;
 and it ties to local history (what changed on the Rinc, and since when), so "what's new since I
 last took this out" is one look. Recommended: one volume layer under Files (the card, a drive, a
 zip, the host's folder alike: a path like /stick/...), so every app gets it at once; the in-and-out
 app built on it; the thumb drive's RAM first (6 below: a few KB to free).
 First round (the user, 2026-11-21): no in-and-out app yet; a drive is /stick, a dropped zip
 mounts as one (replacing today's installing on drop), an export drive on the desktop and the web
 downloads as a zip, and Files does the copying. Bundles lose their fixed size (the card has none).
 Plan: plans/drives.md. Done (2026-11-21): step 1, bundles of any size (5 MB pages and programs
 tested).
 Then (2026-11-21): /stick on the desktop and the web, read only (a zip dropped on a Rinc with home,
 rinc -stick), Files up from /rinc to /, copying off it; and on the board, a thumb drive at /stick
 (its RAM paid by FatFs's tiny buffers). Then writing to the stick everywhere, and the desktop's
 and the web's downloaded as a zip (the command list). Left: a page's stick through a reload, taking
 one out (plans/drives.md).
- **2026-11-21:** To fix (the user, 2026-11-20): the whole Rinc's web page shows only black in their browser.
  Done (2026-11-21): its bundle, with both docs, had passed the web player's 512 KB for one, and ran
  over its memory; one limit now, 2 MB (rinc_BUNDLE_BYTES), for rinc -web's bundles and the player's.
  web_drop has a page of 700 KB. The speed app is left off the demo site, as bench and micro are.
- **2026-11-21:** Caps Lock on the board (the user asked, 2026-11-21): the desktop and the web type capitals with it
  (the system's text, SDL's and the browser's), the board ignores it (keyboard.c: Shift alone picks
  the letter's case). Recommended: the board keeps it as a toggle and its light (the keyboard's LED
  report), letters only, as the others do; about 15 lines. Shift tapped twice, Rinc's own lock,
  stays. Done (2026-11-21): rinc_hidShifted (tests/capslock.c), the light set on a press and on a
  keyboard plugged in; to try with a real keyboard (no tool here types as a USB keyboard).
- **2026-11-21:** USB thumb drives: files, apps and projects in and out with no serial and no card taken out. The
  keyboard is on the Fruit Jam's USB host already (PIO-USB, TinyUSB), and TinyUSB has a mass
  storage host, with FatFS (the card's) reading the drive: a few KB of RAM (a sector buffer, a
  volume), full speed (12 Mbit/s, about 1 MB/s). Files would show the drive beside /rinc.
  Done: /stick (2026-11-21).
- **2026-11-20:** Rio's compiler tables sharing their room (Rio's ROADMAP, Next), before Maps is trimmed (9 below).
  Done (2026-11-20): a program past a table compiled again with its tables as a check counted them
  (Maps: 397 procs, or about 15,900 instructions, from 14,800). Maps' limit now is its code; code
  packed while compiling assessed and written up for later (Rio's ROADMAP: about +5,000 instructions
  for Maps, then its running memory binds: its data, 146 KB of 256, is the place to look first).
- **2026-11-20:** Board speed everywhere, by default (the user, 2026-11-16): the desktop and the web run an app no
  faster than the Fruit Jam would (Rio's instructions metered to the board's measured rate, drawing
  and sound calls charged their board cost, a frame waiting when its budget's spent), so a game
  made on a computer isn't a surprise on the board, and a too-slow frame shows on the desktop and
  in tests (Paint's font line, 2026-11-16, was fine on the desktop and unusable on the board).
  Not perfect, but close; a turbo mode only when asked (a setting, or rinc -turbo). With it: a
  frame-time readout, and tests that fail when a frame runs over on board time. What's measured:
  plans/board-speed.md (remeasured every few weeks while drawing and the VM change).
  Done (2026-11-20), for the user to try: the desktop's window and the web count each instruction and
  call, skip the frames the board would still be busy for, and pc.time reads the board's clock;
  `rinc -turbo` turns it off, `rinc -board -frames` has it headless (tests). `uv run
  tools/boardspeed.py COM3 build-desktop-rio/Release/rinc.exe` remeasures (2 minutes) and rewrites
  src/core/boardcost.h. Within 10% on the speed app's 100 timings, about 15% on Paint (draw 5.9 ms
  guessed, 6.8 ms on the board) and falling sand. Left: a frame-time readout on screen; tests that fail
  on a slow frame; a setting for turbo (the web has none yet); app starts (compiling) not counted.
  Native code too: the JIT's check of which loops and procs qualify runs on every Rinc (only the
  Thumb-2 output is the board's), so a loop the board runs natively is charged the native rate.
  Related, can wait but before Rio 1.0 (the user, 2026-11-20): only loops marked (`# jit` or such)
  compiled, and an error saying why when a marked one can't be (the same check's reasons).
  Done since: the frame-time readout on screen (Sys+M's performance strip); native procs marked
  (`native proc`, 2026-12-05).
- **2026-11-20:** Board tools (5 below): the app's log over serial while it runs, a frame-time readout (the firmware
  console's `frame`, 2026-11-20: update's and draw's time, slow frames, gaps; on screen, still to do).
- **2026-11-20:** Also (the user, 2026-11-20): Paint feels sluggish drawing pixels and moving round the sprite grid.
  Measured on the board (the firmware console's new `frame`): Paint's draw is 3 to 6 ms (9 at most,
  32x32 sprites), well inside a frame, so Rinc's C drawing wasn't it. It was Paint: on a font sheet,
  its line of the font's letters was read and measured again each frame anything was held (48 ms a
  frame: 209 of 1,194 frames slow with an arrow held; now 4 in 2,243, held 20 s), and its stash (the
  whole sheet, 0.1 to 0.2 s on the card) was written every 3 seconds even while the arrows were held.
  Done: the line redone only when a pixel or a key (not an arrow) may have changed it, and after a
  stroke, not during it, and then just the glyph drawn in looked at again (not all 224); the stash 3
  seconds after the last input. The 0.3 s gap first seen was the measure's own (counted across an
  app's start); held 12 s now, frames at most 63 ms apart. Done (2026-11-20).
- **2026-11-16:** Paint unresponsive on a font of 32 to 255 (the user, 2026-11-16, rinc12extra.png, 5x11): fixed
  (studio): the line of the font's drawn letters read every cell of its 224 and made the font again
  each frame, too slow on the board to keep up with keys; now redone only after input. No test yet
  (the desktop is fast enough to hide it): a frame-time readout (board tools, 4 above) would catch
  it. Still open: the file's notes say 16 across, but Paint saved its picture 40 wide (8 cells of
  5: "saves as" trims to what's drawn), so a font read from it has its characters in the wrong
  cells. Fixed (2026-11-16): a font's saved at least its across's cells wide and its characters'
  rows high (studio/tests/paint.py); rinc12extra.png re-saved on the board: 80 by 154.
- **2026-11-16:** Pan in songs and sounds (the user, 2026-11-16; studio's ROADMAP, Pan): the C song player taking a
  pan for each sound placed and each use, the files carrying it.
  Done: the songs library's places and uses carry pan.
- **2026-11-20:** Parallel tracks in songs (the user, 2026-11-20; studio's ROADMAP): patterns side by side (a drum
  track kept going), voices shifted to free ones and the last over dropped; with pan's file change.
  Done: Songs' tracks.
- **2026-11-16:** More than one controller (the user, 2026-11-16): two or more players, each controller its own
  pc.btn (a player number).
  Done: a player argument, pc.controllers (2026-12-12).
- **2026-11-16:** The editor's completion and error reporting, exactly where they belong, may be broken again (the
  user, 2026-11-16): to check.
  Stale: completion reworked and tried on the board since (2026-12-06, 12-18).
- **2026-11-24:** Not used yet (2026-11-24): the transformed blit steps u, v in plain C (16.16, clamped), about 25
  cycles a pixel on the board (a 128 by 128 turned: 2.8 ms). For drawing speed's pass: on the board,
  an interpolator pair giving each texel's address (u and v stepped, masked, added to the row's base:
  one load a pixel), for images whose row is a power of two wide (sprites, 128 or 256 sheets, mode-7
  maps; others as now); its gain measured first. Also for gradients (a value stepped, clamped).
  Done: interpolator blits (2026-12-05).
- **2026-11-15:** Rotated, scaled and skewed drawing (SNES's mode 7: a whole layer turned and stretched a line at a
  time, and sprites turned), and textured triangles for simple 3D: the RP2350's interpolators
  (two a core) are made for exactly that lookup (u, v stepped along a line). Little RAM (it draws
  into the screen there is); the question is time a frame, and how pc says it (a transform on
  blit, a triangle call).
  Done: pc.blitRows and the interpolator (2026-12-05).
- **2026-11-15:** RAM outside app space (measured 2026-11-15, build-rio's rinc.elf): about 2.5 KB of the 512 KB
  free (app space 256 KB, the screen and the frame shown 75 KB each, .data 36 KB, mostly code in
  RAM for speed, PIO-USB's buffers 6 KB, the big stack 6 KB, the rest of .bss about 25 KB).
  Transformed drawing fits (code in flash, the interpolators' state in hardware, only stack); a
  thumb drive is borderline (a volume, a sector buffer, the class's buffers: 1.5 to 3 KB), so free
  a few KB first, keeping the 256 KB app space and the 16 voices (2.4 KB all told, so cutting
  them would buy little). .data is code kept in RAM (docs/guide/fruit-jam.md, Memory): the
  interpreter and sound's mixing stay (they run every frame). Candidates: the log's and the serial
  ring's 4 KB each, halved (if serial keeps up); malloc's 1 KB arena, if nothing calls malloc; the
  command list's 3.5 KB overlay, shared with something not used at once; code that rarely runs
  moved back to flash; then the PSRAM (8 MB, unused) for what isn't speed-critical; the second
  screen buffer last.

### Priorities (2026-11-14)

- **2026-11-23:** Copy as Rio, in studio's apps (Paint: an enum of its flags' names and the calls that read them;
  Maps', Songs' likewise), after a clipboard apps share (text at least: below, 3 of 2026-11-13).
  The order (the user, 2026-11-15): Cloudlamp made as simple as generalizes first, so what's copied
  is what simple looks like. The clipboard (the user, 2026-11-15): one for every app, in Rinc's own
  storage (/rinc/stash/rinc/clipboard, say: not /rinc/clipboard, the editor's, nor each app's own
  stash "clip", as Maps' and Songs' are now), with flavors (text; Rio, a kind of text; an app's own,
  sprites or uses, beside text for the rest), and the last few kept, the newest pasted; a fancier
  clipboard view later (the recent ones, picked from).
  The clipboard: done (2026-11-15): rinc's clip library (library/clip.rio, docs/spec/apps.md#the-
  clipboard), in /rinc/stash/rinc/clip, the last 8 kept: kinds text, line, and an app's own (paint,
  maps, music, files: Files' paths beside as text), with text beside for the rest. The editor, Files,
  Paint (its copy in memory before: lost as Paint closed), Maps and Songs (each its own stash before)
  all on it; tested in each, and on the board (one app's copy pasted in the editor). Next: copy as Rio
  (an app's own kind, its Rio beside as text), and a list of the kept ones to pick from (Sys+V, say).
  Copy as Rio: done (2026-11-15), as an explicit command, not beside each copy (the user: what's
  copied should be seen first): studio's Snippet app shows the code to load a map, sheet, font, song or
  sounds in a box (library/codebox.rio), sized as the file needs, Enter copying it as text; each
  studio app's command list calls it (docs/spec/apps.md#the-code-to-load-a-file; studio's roadmap).
  Then (2026-11-23) the box went: Snippet writes its code to a file in its stash and opens it in Edit
  (copied with Edit's own selection), a map's layers always an enum; library/codebox.rio and its test gone.
  The clipboard's line kind went too: whole lines are text, the editor keeping their number
  (clip.number()) to paste them above a line while they're the newest.
  Found on the way: the command list took 56 of an app's commands and left the rest out without a
  word, so Maps' last 14 (Undo, Redo, Save, Save as, Open, New...) were never in its list. Now Rinc
  reads them in place, in the app's memory (no copy: 1.1 KB less), up to 240, and the log says when
  there are more (tests/commands.py: 150 commands, the last picked by name).
  Also: a growable view of part of a Blob works (the editor's paste: got: Blob[..] = formatted[0..<n]),
  so maps's room and pixels could be one Blob after all, as Song's are: worth a look.
- **2026-11-15:** A print that wraps: done (2026-11-15): `pc.print(s, pos, c, how?)` with a `pc.Text` (its width:
  lines broken at spaces, 9 pixels apart for now) and `pc.textSize`; Cloudlamp's hand wrapping
  goes. Then fonts (the user, 2026-11-14), in steps: font sheets (a grid of any cell size; a glyph's
  width found by trimming its empty columns, a gap after each, the space's width in the notes; one
  color, given when drawn, unless the notes say colors), pc.fontRead and `font` in pc.Text, lines
  spaced by the font's size; Paint's font mode (each cell's character shown, a preview line typed in
  it), and a quick zoom in and out key in Paint; later, more than one color remapped (multicolor
  fonts), and sprites handled as flexibly.
  Done (2026-11-14): pc.Text (width, line, font) and textSize; fonts from sheets (pc.fontRead, fontOf,
  fontNotes: docs/spec/screen.md#fonts); Paint's notes kept (a font's, another program's), any sprite
  size (Set the sprites' size: 6x9), Make it a font, the picked cell's character, and a line of the
  font's drawn letters in it; Cloudlamp's title in a font drawn in Paint on the board, over serial.
  Done (2026-11-15), the rest: Paint's M (the sheet twice, four times as big, following the picked
  sprite), its "Set the font's characters" (32 126, typed), and each cell's character over the
  sheet (with the grid, where a cell has room); a gap for fixed fonts too, negative closer, and a
  loaded font's gap changed before drawing. Met on the way: the firmware's console (Ctrl-B) didn't
  let the app keep its state (no leaving*): fixed; Paint's files.txt lacked four of its parts (an
  install from its folder, or a release, couldn't start it): fixed, and studio/tests/filelists.py
  checks every app's.
- **2026-11-15:** Tilemap's last rough edges from Cloudlamp: a thing's name a plain String (no `.asString()`); a
  map's sheets and layers its own, once Rio can keep a view of a struct's own array (Rio's ROADMAP:
  a static lifetime marker), so a game gives just its room; a song's two buffers one.
  - Static views tried (2026-11-14, Rio d2f25c8), where they help and where not:
    - Done: a song's one buffer (`s.Song{buffer = ...}`, a `static Blob` field: `load` puts the
      sounds' notes first, as many as the song plays, then its room; Songs shows the one Blob a
      game gives). Cloudlamp's `say` keeps its literal (`s: static String`, no copy), and Songs'
      too (its messages are all literals).
    - Not taken: a thing's name as a view. Maps keeps Things across edits (undo, the clipboard)
      with names from buffers it rewrites, so a view would change under them: static is about how
      long memory lasts, not what's in it. The copy stays (`.asString()` stays).
    - Not taken: Paint's, Sound's and Maps' `say`. Each builds some messages in its buffer, which
      stays, so static only moves the copy, no simpler.
    - Done (2026-11-15), another way: the library's own sheets and layers (4 and 8, about 930
      bytes once in an app, not in each Map: a Map inside a local, roomIn's, stays small), for a
      map given none, one map at a time. With notice (a few words shown a while, counted as drawn)
      and song's loop(path), Cloudlamp went from 106 lines (87 of code) to 85 (67): its two
      screens one wide map in Maps (a screen at a time by its camera), made on the board.
- **2026-11-15:** The dev folder: done (2026-11-15): an app is all of its folder but dev/, its maker's (a project's
  own saves, dev/save, moved in from save/ as it first runs; its tests, dev/test.rio, run as
  game+/dev/test); installing, copying as a project, bundles and exports leave it out. files.txt is
  gone (each listed its whole folder; Paint's had fallen behind), and tools/install.py and send.py
  take folders as the desktop does (tests/devfolder.py).
- **2026-11-15:** Songs played by the host (9c below): done (2026-11-15).
- **2026-11-15:** 16 voices, measured (2026-11-15; the user: people would appreciate them, if they fit): a voice's
  sound and synth parts now share their room (244 bytes to 152: 8 voices leave 2,820 bytes of SRAM
  free, 16 leave 1,460, with room for 120 host procs; a build tries 16 with `-Drinc_VOICES=16`). Mixing runs on core 1, with the
  HDMI, so it costs the app nothing; the firmware console's `audio` says how much of core 1's time
  it takes, and apps can ask (`pc.audioLoad()`: apps/audiobench.rio plays N voices at a rate and shows
  it, `pc.call("audiobench", "16 48000")`, no serial needed). At
  most, of a block's time: none playing 2%; 8 synth voices 21% at the synth's starting rate (16,000)
  and 50% at its top, smoothed (48,000); 16 voices 42% and 98%. Recommended: 16 voices, with the top
  rate's cost in the sound spec (16 at 48,000 smoothed is too much: sound would break up), or a
  cheaper synth step first (smoothing and the phaser are the costly parts). To hear on the board
  before deciding: 16 at the top rate.
  Done: 16 voices (rinc.h, rinc_VOICES 16).
- **2026-11-14:** Tools for working on the board: an app's log over serial as it runs, without stopping it (a
  screenshot stops it today); a frame-time readout (is a game keeping 60 frames a second?).
  tools/board*.py are the start: put, get, paste an app, play one and take screenshots.
  Met editing Cloudlamp in the editor over serial (2026-11-14), all fixed: the list left open over
  the next app (Ctrl-C over serial), Print Screen while it's up, its narrowing a word at a time
  ("delete line" finds "Delete the lines"); kitty's Ctrl+Shift+letter (ESC [107;6u) read as xterm's
  is; and an editor's draft lost through the firmware's console (Ctrl-B gave no leaving*: the editor
  keeps a draft, and says how to drop it, when it's left).
- **2026-11-23:** Studio: state kept per file, not per app (5 below).
- **2026-11-14:** High, after 2: `songs`'s room explodes when sounds' speeds don't divide a pattern's step (each
  channel's notes written at their gcd: 20,951 bytes for a 4-pattern song at speeds 14 and 100);
  render each placement at its own speed.
  Superseded: the host's song player (9c).

### Priorities (2026-11-13)

- **2026-11-28:** Studio: state kept per file, not per app.
  Done (the user, 2026-11-28): the console's load and save dropped (Edit writes apps), and its 24 KB
  file buffer with them; a library is still tried there by typing its import.
- **2026-11-15:** Songs played by the host: done (2026-11-15, plans/song-player.md): a sequencer in the mixer
 (audio.c), a tick at a time (1/120 s), each placement started at its step at its own speed from
 the app's tables and notes (pc.songPlay, songStop, songPause, songLevers, songAt: sound.md#songs),
 one song at a time. A song's room is its tables now (Cloudlamp's: 841 bytes, from 3,694; a song
 that took 6,703, 53), placements start on their tick, and a game calls nothing each frame (tick
 only tells where it's playing). On the board, 148 bytes of SRAM; 1,092 left with 16 voices.
- **2026-11-15:** Maps' memory: 36.6 KB free since Rio's smaller code (2026-11-13; was 2 KB), so less pressing; what
  binds now is the compiler's instruction table, 84% full (12,560 of 14,945).
  Now (2026-11-15): 31.9 KB free, instructions 92% (13,758 of 14,868: the shared clipboard took
  about 300, Snippet's command 30) and procs 92% (277 of 300), while the compiler's slots are 17%
  used. First (the user, 2026-11-15): Rio's compiler tables sharing their room (Rio's ROADMAP, Next),
  which frees both; then Maps trimmed only if it still needs it (its clipboard code first). Before, the plan was
  Maps made smaller on its own (handling smaller maps to start with, say), rather than a bigger app
  space or code in flash, which carry risks.
  Constraints breed creativity: getting by on little is part of the point, so limits are loosened
  with care, and the hardware Rinc needs kept as small as it can be.
  Superseded: Rio's two-pass layout.
- **2026-11-14:** Sprite flags, as PICO-8's (fget, fset), and names for them: a sprite's flags are a few classes it
  belongs to (solid, ladder, hurts), a simple ECS-like tag a game asks of a tile. Set in Paint, kept
  with the sheet, read by maps and games. Built (2026-11-14, after a .sheet format of Rinc's own
  the day before): flags in the sheet's PNG, 8 a sprite in a chunk of Rinc's own (rnFg), named in its
  notes, read by host calls (pc.imageFlags, imageSpriteFlags, imageFlag: docs/spec/apps.md#sprite-flags),
  so a game needs no library (8 KB more free than the sheet library left); Paint's flags by each
  sprite's top left pixel (stranded ones counted, snapped or taken out): studio/plans/sprite-flags.md.
  More than 8, if it matters later: a wider record. Then (2026-11-14): maps's readFlags and flagsAt
  (a cell's tile's flags), and Cloudlamp's walls from its sheet's "solid" (tests/cloudlampwalk.py).
  Later (the user, 2026-11-14): a command in studio's apps that shows Rio source to copy into a game,
  several lines (Paint's: an enum of its flags' names, with the calls that read them; Maps', Songs'
  likewise). It needs a clipboard shared by apps first (the user, 2026-11-14): text at
  least, so what one app copies another (the editor) pastes; pc has none yet, each app's is its own.
  The thoughts before it (kept for the record):
  - Where: in the PNG's notes (the tEXt chunk Paint keeps its sprite size in already: one file, the
    picture still a plain PNG elsewhere), as a line a flag's name and a run of hex, a byte a cell.
    Other editors may drop the notes (they keep the pixels), so Paint says when a sheet it opens has
    lost them; a side file (.flags) is the fallback if that's common.
  - Buffers (the user, 2026-11-13): loading and saving flags shouldn't take much buffer space, and
    should stay easy to use: a 256x256 sheet has 1,024 cells, so its flags are 1 KB, 2 KB as hex,
    past the notes' 512 bytes today. Maybe kept as bytes, not text; maybe not PNGs at all (worth a
    rethink, maybe overkill: later). The user, 2026-11-13: moving away from PNG entirely is worth
    considering. Then: a sheet format of Rinc's own (its pixels a byte each, or packed, its sprite
    size, flags and names together), read with no inflate buffers; PNG kept as an import and export
    in Paint, for other tools and sharing.
  - Kept by cell, not by sprite number: each 8 by 8 cell of the sheet has its flags, so changing the
    sprite size (8, 16, 32) or the sheet's width doesn't move them; a bigger sprite's flags are its
    top left cell's (or all its cells' together). Tested, as the auto-test rule says.
  - Named and fast: names in the notes (flag 0 solid), the game asks once (`solid := sheet.flag("solid")`,
    a bit) and then tests a byte (`sheet.has(t, solid)`): no strings in the loop.
- **2026-11-14:** An ergonomics pass: making a game as quick to write as on PICO-8, keeping Rinc general. Begun
  (2026-11-14), each a general win, no game library: pc.screen (half, quarter), named buttons with
  btnp, dpad and dpadp; a map that reads its own sheets and flags (pixels, readSheets, flag, flagsAt,
  sprite, draw with no sheet, thingIn); song's loop; Rio's `if name := value`. Cloudlamp, rewritten on
  the board over serial with them: 130 lines of code to 96, at half the screen's size. Met on the way,
  still to do: a String given a proc can't be kept (Cloudlamp's say copies it into a Blob; Rio's
  ROADMAP); a map's sheets and layers still the app's arrays to give (a view of a struct's own array
  can't be kept in it); a thing's name a Blob (t.name.asString()); text wrapped by hand at the half
  screen's 26 letters (a print that wraps, or 9d's small font). Ideas still to weigh:
  weigh: a `game` library of the usual (a sheet and a map loaded by name, sprite and map drawn in a
  call, btn and btnp, sounds and a song played by number), so a small game is PICO-8-short; the
  templates new projects start from; and Rio's own rough edges met in Cloudlamp (one-pass order,
  views returned from procs, logging inside an expression). Style (the user, 2026-11-13): short
  names for modules, which Rio has already (`import maps as m`, `import game as g`), in the
  docs, examples and templates: a module's name repeats at every use, so short there cuts noise,
  though other names stay long and readable.
- **2026-11-13:** Rio's bytecode smaller: done (2026-11-13, Rio f328c2f, lib/rio bumped): 35% off an app's code (Maps
  100 KB to 66), with the JIT as fast as before, bytecode alone 6 to 16% slower on the Fruit Jam
  (rio/plans/smaller-instructions.md has each step's numbers).
- **2026-11-13:** Songs (more important than sprite flags, the user said 2026-11-13): a pitch shift on each sound a
  pattern plays, kept in the song (as every tracker does); the sounds themselves don't change, so
  Sound isn't needed to make a tune (picking sounds in Songs and changing them in Sound was
  unusable, as the user found). The songs library plays the shift with
  pc.synthBend (the synth's own: each note made at the shifted pitch, at the same speed and length,
  not the sound played faster). The user leans to a horizontal piano roll (time across, pitch up and
  down), to see timing better than tracker rows. Up to 8 channels wanted: Rinc mixes 8 voices, and
  the songs library takes 4 (4 to 7; 0 to 3 a game's effects), so an 8-channel song shares voices with
  effects (an effect taking a channel while it plays, as PICO-8's do) or Rinc mixes more voices
  (about 250 bytes of RAM each, and core 1's time, to measure). Decided (2026-11-13):
  - A song takes the voices it wants, up to all 8 (using them all is the maker's choice); more
    voices maybe later.
  - Patterns, each edited as a piano roll (sounds placed in time, each at its pitch shift), then
    arranged into the song: two views, the pattern's roll and the song's row of patterns, with a
    clear way between them.
  - Playing the whole song doesn't move the view on its own (jarring): a playhead shows where it is,
    and following it is asked for.
  Leaning (to settle when it's built): no nested patterns (repeats are the same pattern placed again,
  and the song's loops); the roll's grid, a pattern's length in steps and each sound's own speed.
  Considered (2026-11-13): a sound as just a pattern, which nests and composes. Against it: the
  player then needs a stack and a depth limit (no recursion in Rio), cycles to forbid, voices
  counted by flattening, tempo passed down; and the levels that make PICO-8 easy blur. A middle way:
  fixed levels (a sound's notes, a pattern's sounds, the song's patterns), each shown as the same
  kind of piano roll, so a sound's notes could be edited in Songs too. Decided: the middle way;
  sounds edited in Songs later. The data model, for review: studio/plans/music-patterns.md.
- **2026-11-13:** A card's stale /rinc/lib copy shown: done (2026-11-13): after a compile, each /rinc/lib file read
  that isn't Rinc's own of that name is said, in the app's log and on the screen (tests/stalelib.py).
  And each app an island (the user): paths relative to the file that names them, not absolute ones.
  Done for songs' sounds (the songs library reads them from the song's folder; Songs saves them so)
  and maps' sheets (maps reads them from the map's folder; Maps saves them so).
- **2026-11-13:** A read-only maps for games (load, at, spriteAt, things), importable on its own: Cloudlamp pays
  4,350 of its 4,845 instructions for all of maps, editing and writing included (less once 1 is
  done; still worth it). Likely not needed now (2026-11-13): Rio drops procs nothing calls (its
  ROADMAP, Done recently), so Cloudlamp keeps only the maps it uses: its code 37.4 KB to 23.1 KB
  (59 procs dropped), 16.3 KB more free. The same goes for a `game` library (4): an app pays for what
  it calls. Needs rinc's lib/rio bumped once Rio's commit is in.
  Stale: Rio drops procs nothing calls, so a read-only maps isn't needed.

### From making Cloudlamp (2026-11-09)

- **2026-11-13:** A card's /rinc/lib copy wins over the built-in one, and goes stale: the card had an older maps.
  Listing /rinc/lib (below) could say when a card's copy is older than the one built in.
  Done: a stale /lib copy said after a compile (2026-11-13).
- **2026-11-09:** an app run from its folder (rinc game/) reads its own files there, as installed (pc.fileRead,
  fileReadAt, imageRead: tests/folderfiles.py); it read storage's only, so a game's map and sheet
  weren't found.
- **2026-11-09:** exported, as a program and as a page (2026-11-09): pc.imageRead and pc.imageNotes read an
  app's picture from the bundle too (they read storage's only: an exported game's sheet was empty;
  tests/bundleimage.py), and on Windows, -export to a name with no extension makes name.exe.
- **2026-11-09:** a song player in the library (song, above): Cloudlamp read .snd and .mus itself, 60
  lines a game shouldn't need.
- **2026-11-09:** A screen capture over serial (the console's `shot`, as a PNG): the board's screen can't be seen
  from the computer, so testing over serial is blind but for the files an app saves; bug reports too.
  Done: Print Screen, and boardget and boardplay's shot.

### Next (2026-11-09) and before

- **2026-11-22:** Paths: maybe show /rinc as /, since nothing gets out of it: /save/chord/best, /apps/chord. Apps,
  the docs and the console would all change at once; /rinc/ given would still have to work, or not.
  Done: / as Rinc's root (1d, 2026-11-22).
- **2026-11-15:** The system volume: done (2026-11-15): a keyboard's volume keys (up, down, mute) set it on the board,
  and it's kept in the settings (`/rinc/settings/volume`), so it's the same after a restart (written a
  second after it last changed). (Next: the roadmap).
- **2026-11-09:** Next (2026-11-09): /rinc/lib listed in Files and the editor, the library built in shown there (and
  pc.rio, to read); memory for apps, the next big step (code in flash, or a bigger app space: see Later).
  Superseded: /sys/pc and the / root.
- **2026-11-09:** Rinc's library (library/, as /rinc/lib, installed with the system apps): done (2026-11-08):
  `maps`, tile maps read, written and drawn, pure Rio, the app owning its maps' memory (spec/maps.md),
  which studio's Maps uses; and pc.blit a row at a time when it isn't scaled or mirrored across (a screen
  of 8 by 8 tiles, 25 ms on the Fruit Jam before, 9 now). Then (2026-11-09) song, songs as studio's
  Songs plays them; and libraries in the firmware's bundle, for a board with no card and to save apps' memory:
  - Mounted read-only as /rinc/lib (the bundle's lib/ entries, read in place in flash, as its apps are
    now), sources too, so the editor and help can open them; a card's /rinc/lib file of the same name
    wins, so a library can still change without new firmware.
  - Done (2026-11-09), for imports: the library built into every Rinc (desktop, web, board: tools/library.cmake),
    after a card's own and the bundle's. Left: its files listed in /rinc/lib (Files, the editor, help), and
    pc.rio there too, to read.
  - Done (2026-11-09): undolog, undo and redo kept on the card (spec/apps.md: Rinc's library).
- **2026-11-09:** An app's own files by relative path: in (pc's file procs: a path not starting with / is in the app's
  folder, its project's or as installed; for reading). Next with it: run from the desktop's own files
  (rinc mygame/), the same path reads from there; and tools/send.py sending binary files (a PNG, a WAV)
  with the console's put, as hex (today it sends text only, so a picture arrives broken).
- **2026-11-07:** Apps for file types: done (2026-11-07): each app's opens.txt, pc.appsFor, the setting
  files/appreg/<ext>, Files' Enter and Open with (asking when two apps open a kind and none's picked),
  apps given a file as "open /its/path", and the editor editing any text. Left: Ctrl+O in the editor
  starting in the current project's folder.
- **2026-11-07:** A palette with a perceptual spread, in place of the 6x6x6 cube's many bright, saturated colors:
  done (2026-11-07): PICO-8's 32, then 12 OKLCH hue bands (8 vivid, 8 muted each), 16 tints and 16
  pure grays, 16 a row (src/core/palette.h, made by tools/palette.py), and Colors showing them a band
  to a row. Tried on 25 photos and game screenshots (people of many skin colors, skies, foliage, food,
  night, a reef): it holds up well; retuning (a sky-blue azure, darker muted steps) gained ~2.5% and
  cost near-duplicates, so it stays. What any 256 colors can't do is smooth gradients (skies band to
  the nearest color): that wants dithering, below.
- **2026-11-06:** Where an app's messages go: done (2026-11-06): each app's log in its cache space, and the Log app
  (Sys+O). Was: its log, and Rinc's lines about it (imageRead's "needs N bytes of room",
  runtime errors short of stopping it), go to the platform's output (serial, stdout, the browser's
  console) and to the screen only until the app draws. On the board, that's nowhere to be seen. Maybe a
  log app: each app's log kept as it runs (in its stash, say: per app, kept across a restart, dropped on
  Sys+Q, and out of the save space), shown per app, opened from a Sys key or the console; and maybe a
  mark on screen when there's something new.
- **2026-11-06:** pc's reads into builders: done (2026-11-06). What reads into out takes a Blob[..], adds as much as
  fits, and gives the whole length; pictures are pc.Image (imageRead, imageWrite, blit(image, at, b?)),
  imageRead needing (w + 1) * h of room for Rinc's PNGs and saying so in the log. Left: the system
  apps read into arrays through views declared just before each call (fooIn: Blob[..] = foo[...]),
  made mechanically; where a buffer is only ever read into, a builder of its own would read better.
- **2026-11-06:** Sleep, Sys+L: done (2026-11-06): the screen black and the sound silent everywhere, and on the board
  the HDMI pins let go of, so the monitor sees no signal and goes to standby; the app goes on; any key
  or button wakes it, once everything's been let go. Later: a lock (a PIN, say) on waking, on the same
  path, said plainly to be no real security (anyone with the board has its card).
- **2026-11-06:** Ctrl+Tab: done in the editor (2026-11-06: its stash "recent", the last 8, where each was; Ctrl+Tab
  the one before, again within 1.5 s the next along, Ctrl+Shift+Tab the other way). Left: the same in
  Paint and Sound; and walking while Ctrl is held, ending when it's let go (as browsers do), which needs
  pc to say whether a modifier is held.
  Done since: Paint and Sound too, and walking while Ctrl is held (the recent library).
- **2026-11-15:** Commands for every serious app, as the editor has them: an app declares its list (label, keys, what
  it does), and Rinc draws and filters the list the same way for all of them. Ctrl+Shift+P stays the
  key (as most editors have it), with Sys+P opening the same list from any app; the editor's own list
  becomes the first user of the shared one. Most commands are an app's own; a few are every app's
  (Help, Home, copy and paste), which Rinc adds to each list.
  Done: the command list.
- **2026-11-15:** A clipboard shared across apps, kept through switching apps (and restarting): a file on the card
  (/rinc/clipboard: text, or a picture), read and written through pc procs (clipRead, clipWrite), so
  the editor's cut, copy and paste, Paint's, and others' all meet there; cached in PSRAM later, when
  that's in.
  Done: the clip library (2026-11-15).
- The synth (`pc.synth`, `pc.synthMake`: Sound's notes, made in C as they play) is in, with each
  voice's rate, bend, envelope and smoothing changeable as it plays, and waves of an app's own. Still
  to do: deciding by ear which rate and smoothing to start at, and the synth's loudness beside
  recorded sound (8 dB down for now: notes/native-synth.md); a small library that plays Sound's
  files in games; music (patterns of sounds across voices), in Rio on top or in the core.
  Done since: the songs library and the host's song player. Left (the roadmap): the starting rate and
  loudness.
- Editing code on the board: completion knows types now (pc.checkRio, Rio's check up to the cursor's
  line, then pc.completeRio; Ctrl+Space only), and a pause in typing checks the
  whole file and underlines its first error. Next: go to definition (across files: the check's tables
  need where each name was declared), then renames (a check that reports a name's every use).
  Done since: go to definition (F12, across files). Left (the roadmap): renames.
- Help search.
  Done: Ctrl+Shift+F.
- **2026-12-04:** Fonts: several fonts and sizes, 5x8 the default, and text measured, so apps lay text out by its
  size rather than counting 6-pixel characters (home's columns, the editor's, Paint's panels).
  - First, whatever the fonts: every app laid out from the text cell `pc` says, not 6 and 9 (the
    top and bottom bars, lists, the editor's and console's rows). That's what would fall apart if the
    cell changed under them.
  Done: pc.textSize (2026-12-04), apps laid out from it.

## From working through Gem Hunt

- **2026-12-28:** Keys sent over serial reach apps again: an echo app run from the console got typed keys
  and editing keys whole; serial bypasses keyboard.c, so it wasn't that.
- **2026-12-28:** **Starting faster while editing (the user, 2026-12-13; after the rhythm tutorial).** Saving a compiled
  image costs 0.1 to 0.9 s each time source changes, wasted while editing (Edit's F5 over and over). Cache
  only on the second run of unchanged source: the first run of new source notes its hash and saves no
  image; run again unchanged, it saves one. Edit's runs never pay; apps that are just used are cached from
  their second start. No setting to remember.
  Done (2026-12-28): apps (system, installed, the bundle's) save their image on their first start of new
  source, so they load it from their second; projects keep the second-start rule (Edit's F5 never pays).
  (Not committed yet, 2026-12-28: rinc.c, tests/cache.py.)
- **2026-12-22:** **Sharing by Christmas: Rinc Studio from itch.io.** The desktop's package
  put together from CI's release binaries for each platform, with Studio, by a local script. The desktop download is the whole Rinc Studio,
  run as it comes (no install); if it stays light, it also exports for the web and the desktop's
  platforms, and sets up an attached board (its firmware and files, perhaps fetching parts from GitHub
  releases). The site: rincpc.com built by CI from the Studio repository too, with all of Studio's docs
  (each app noted as Studio's), screenshots in the docs where they help, and demos (Paint and Sound, say;
  a whole Rinc Studio under an unlisted path, to try and share).
  Done but for Studio's docs and demos on the site (the roadmap).
- **2026-12-20:** **Gradient lists ("copper lists", another name).** A colour list for what's drawn in colour 0
  explicitly (pc.cls(0) a background gradient; sprites' 0 stays transparent), at any angle (up to 400
  RGB565 colours, 800 bytes), or a ramp's few colours interpolated (cost on the fly?); the fly demo's
  sky (the floor demo, renamed fly: done, 2026-12-19).
  - Started (2026-12-19), vertical: pc.colorList(colors) (the user's name; optional parameters to come,
    a gradient's two points and the colour index, say): a few colours spread and blended down the 240
    rows, or 240 of them one a row; the app's colour 0 only (not the overlay, pointer or command list).
    The list is the app's, kept, not copied (the user, 2026-12-19): Rinc holds a pointer and a count, the
    board's video takes them as a frame starts and sets the palette's colour 0 each line (no copies, no
    cost a pixel). Static: Rio's host procs take static parameters now (pushed 2026-12-19), so a
    local's list won't compile. Print Screen in true colour then (png.c's RGB mode; boardplay enlarges
    RGB shots). Demos: apps/bars.rio (raster bars, two lists taking turns), fly's N (its sky as a list).
  - Angles (2026-12-19): pc.colorList(colors, from?, to?), points as pc.Gradient's; Rinc works out each
    pixel's place along it once a call. On the board, an angled list is made into 256 RGB565 steps as
    blanking begins (16 a blank line), in core 1's scratch bank (its stack 1216 bytes: 776 at most seen,
    fw:video), then each pair of pixels is a step: a line in 24 us at most (of 31 at least), down the
    screen still 7. Under the overlay, an angled list's line takes its middle's colour (one pass).
    Per-pixel blending from the app's list was 65-76 us; the line code itself is slow from scratch (a
    fill of 320 words ~7 us from flash's cache, twice that from scratch_x: why, unknown). Next: the
    colour index parameter, a tutorial bonus, and whether the HDMI picture tears (seen on a monitor,
    not in shots).
  - Exact (the user, 2026-12-20; done): no blending. The colours spread evenly from `from` to `to`, each a
    band (2: two halves; 240 down the screen: one a row), so an app says how many bands and where; at an
    angle, each of the 256 steps its middle's colour (up to 256 each shown). bars and fly already gave a
    colour a row: unchanged. tests/colorlist.py: bands, none blended, 128 colours over 256 pixels.
- **2026-12-19:** **Help.** Done (2026-12-19): Backspace and Esc don't go back (typing to a link or in a search can't by
  mistake): Alt+Left does, and a controller's B, read as itself; Esc leaves the bookmarks or a search's
  results. A search says "Searching all of Help..." while it looks (it runs a frame after Enter, so that's
  drawn), and its results' title names it.
- **2026-12-19:** The new logo (projects/raceworld/rinclogo.png, sprite 2,2: bright, a gradient circle, a
  dark border) as the usual one, the monochrome ones kept (docs/logo icons, d1657e3).
- **2026-12-18:** Moving between apps: Alt+Tab as well as Sys+Tab, on the board (the desktop's own Alt+Tab
  leaves its window, so not there); Ctrl+N the same in every app (asking only when there's something
  unsaved); an app's RAM seen from inside Rinc (Sys+P's "This app's memory", 0278565).
- **2026-12-18:** Edit: Ctrl+Up/Down scrolling past the cursor moves the cursor along.
- **2026-12-18:** **Help.** Done (2026-12-18): lines cut by the bottom edge drawn clipped, not left out.
- **2026-12-12:** **Thumb-2 native code's size counted on the desktop**, so a program that won't fit the board says so
  everywhere (Rio's plans/two-pass-compiler.md, open questions).
  Done: rio_jitMeasure (rinc.c).
- **2026-12-12:** Controllers: an Xbox 360 controller beside two SNES ones didn't register (the board's USB
  log named it, 045e:028e, but no player, and only one SNES pad as a player). Found: four HID interfaces
  weren't enough (a keyboard takes three), now eight, paid for with the log's buffer (4 KB to 3 KB); all
  three work when plugged in before starting. Left (the roadmap): plugged in after starting; rumble.
- **2026-12-20:** Board: drawing's speed estimates on the desktop and the web remeasured (board speed's
  fits, 2026-12-20 and 12-21).

### From trying Mountain King (2026-12-18)

- **2026-12-19:** Swatches renamed Ramps (pixel art's word for a row of colors, light to dark, and a
  gradient's): the app, its files (`.rramp`, "rinc ramp 1") and every mention; Paint's color chip drawer
  is `chip`.
- **2026-12-18:** the stall every few seconds in Sound: each Space (play, stop) marked Sound changed,
  and the stash's save 3 s later took 50 to 60 ms on the board (now Space marks nothing).
- **2026-12-18:** to try on the board (2026-12-18): Sys+Tab typing a Tab into Edit: a key pressed with the
  system key (the GUI key) was queued as typed before the system saw it; now it isn't (keyboard.c).
  (to try on the board)
- **2026-12-18:** a bundle's apps, files and library come before storage's of the same names (an
  older install's in %APPDATA%\rinc stopped Studio's export: Home's old source, pc.apps gone), so an
  exported game just works; saves and projects are storage's alone (a bundle never carries them).
- **2026-12-18:** file extensions settled before sharing: `.rsong`, `.rsound`, `.rmap`, `.rramp`
  (were `.mus`, `.snd`, `.map`, `.swatch`; `.rns` and `.rnd` taken, Reason's songs and OpenSSL's seed).
- **2026-12-18:** Sys+Q keeps an app's stash (its leaving* called), only taking it off the recent
  list; Sys+Shift+R still wipes it. Edit's Ctrl+W already only closed the file.
- **2026-12-18:** logging in a tight loop: the card was never flooded (the newest 3 KB, written at
  most a second apart), but one line pushed all else out: a line repeated is now kept once and counted.
- **2026-12-18:** Edit's Ctrl+/ on a blank line starts a comment; `case` no longer steps back past a
  switch (its first case, after `return switch`; one-line cases).
- **2026-12-18:** Edit's completion fuzzy (`.patC` finding `.patternCount`, after the names that
  start with what's typed).
- **2026-12-18:** Edit: completion for enum values in an array literal (`[4]pc.Button{.left`...).
  Done in Rio (8673b20, tests/complete.c). (to try on the board, in Edit)
- **2026-12-18:** Help draws tables in columns, the last wrapped under its start (too wide for
  that: joined by | as before).

## Later

- **2026-11-21:** USB thumb drives (/stick). (The card as a USB drive stays in the roadmap.)
- **2026-11-07:** Apps registered for file types.
- **2026-12-11:** Sprite depths for sheets: 1, 2, 4 and 8 bits (ImageWrite.sheet). (A sprite library stays
  in the roadmap.)

## Maybe

- A speed throttle matching the board.
  Done: board speed is the default (2026-11-20).

## Known bugs

- **2026-11-27:** not yet checked on the board (the user's raceworld in Edit: Ctrl+Space after "level."
  listing wrong things): Edit's check (pc.checkRio, which completion and error marks rely on) failed for an
  app that imports a library of any size ("/maps.rio too many fields"), so completion fell back to
  wrong names. Now (Rio): a check takes the files other than the one being edited as declarations only
  (rio_Source's declsOnly, which rinc's check loader sets): their procs' bodies are skipped, so their
  errors aren't marked there (running still reports them); a check whose first sizes are short for one
  table is checked again with more room for it, as a compile is; a check's first shares suit host
  modules as pc (more types, fields and params a symbol); constants filling counts as a table filling.
  Tests: tests/checklib.py (an app importing maps, in Edit's room); Rio's tests/complete.c.
  Then (2026-11-27), for big apps (Maps needed ~90 KB, Paint ~80 KB): an imported module's private procs
  are skipped whole in a check (nothing outside can call them; if top-level code did, the check goes
  again, keeping them); a check ends with the file being edited (rio_Source's endsCheck: a part cut at the
  cursor, with the main file after it using the part's names past the cut, no longer fails); Edit's check
  room is 94,208 bytes, its formatted buffer taking the 32 KB its scratch had (the text now moves in
  place: pushAll moves, as memmove does, now in Rio's spec), so Edit's memory is as it was; Maps' and
  Songs' main files split into parts (every studio file under the 32 KB Edit opens). Test: studio's
  tests/checks.py, every studio app's files checked as Edit checks them, in Edit's room. Then: a part
  being edited takes the main file as declarations only too (rio_checkMainDeclsOnly), its private procs
  kept for its parts. Still to try on the board: a check's time on a big app, and Edit's memory.
  (to try on the board)
- **2026-11-24:** (found making the shapes demo): what's held as an app starts (the Enter or A that
  started it from home) was the app's: a press on its first frame. Now the buttons and keys held as an app
  starts aren't its till each is let go (btn, btnp, keyHeld); others work at once. (The A an app run
  with -app without a window sees for 3 frames is the desktop's own, to start games in tests: as before.)
  Tests: tests/startkeys.py (an app started by another while A is held, as home does).
- Fixed, not yet checked on the board or the web: Files' prompt and "New folder here", fullscreen mouse
  confinement, the web's Keyboard Lock.
  (to try on the board and the web) The mouse confinement is gone since (2026-12-23: the mouse never held
  in), so only Files' prompt and the Keyboard Lock are left to try.

## Closed

- **2026-12-28:** the keyboard's own behaviour, not Rinc's: Edit's selection on the Fruit Jam (the
  user, 2026-12-22: a 65% keyboard, 05ac:024f, End as Fn+'): Shift+Fn+', Fn let go, Shift kept, then
  Left collapsed the selection. A capture of every report on the board showed the keyboard itself
  reporting Shift let go 33 ms after Fn's release while Shift was still held, then Left without Shift;
  it does the same in VS Code on Windows (2026-12-28). Done alongside: an editing key with Sys, or Tab
  with Alt, no longer typed too, and a rollover's report ignored (keyboard.c, tests/boardkeys.c); the
  web page's modifiers as each key's event has them, a key pressed with Cmd let go with it
  (tests/webkeys.py). The rule for a keyboard of Rinc's own: plans/keyboard.md.
- **2026-12-06:** Mouse and pointer measured (2026-11-16): about 90 bytes of RAM and 1.5 KB of flash; the USB HID
  code that reads a mouse is the keyboard's too. So dropping them frees nearly nothing: mouseless
  would be a design choice, not a memory one. If chosen, desktop and web users moving the mouse
  over the screen would get a note in the window or page (not Rinc's drawing): "Rinc uses the
  keyboard". Not decided (the user: worth considering).
  Closed: the mouse and controllers kept (the user, 2026-12-06).
