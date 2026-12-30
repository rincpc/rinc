# Rinc roadmap

The goal is a Rinc 1.0 that's stable and stays put: the `pc` module, the screen, sound, input and files
as the [platform spec](docs/spec/platform.md) describes them, so apps written for it keep running.
Rinc follows [Rio's roadmap](https://github.com/contextfreeinfo/rio/blob/main/ROADMAP.md), since an
app is a Rio program. What's done (and closed) is in [DONE.md](DONE.md).

## Recommended next

1. Faster compiling on the board (a check's card reads: half of Maps' 0.6 s)
2. UI and controls audit
3. Host clipboard (desktop, web)
4. Hex editor
5. Settle pc before sharing (shared already, and uptake will be slow: things improved before the API's
   final, the user, 2026-12-28)
6. Edit saying "Too big to check in Edit" when a project outgrows its check room (2026-12-29)

Kept current as work finishes; the user reorders.

Try on the board: Edit's F2 rename across a project's files (one look for every place now, its own files
only: a library's name refused), Shift+F12 listing every place a name's named (Enter goes there), Ctrl+H
replace, and F12 into a project's part (2026-12-28); Files asking before saving over a file (2026-12-28); Sound's copy and paste across
restarts and of selected notes, Songs' paste of a chord (2026-12-28); Songs' roll playing from the cursor,
< and >, and its small piano (2026-12-28); Edit's check giving way to input (2026-12-28: Maps open in Edit, keys typed, the cursor
moved, Sys+Tab pressed at once and during pauses: nothing lost or late; a pause of about 3 s checks it,
an error then marked); Sys+Tab no longer typing a Tab (2026-12-18); Edit's check of an app importing a
library, its time on a big app and Edit's memory (2026-11-27); Edit completing enum values in an array
literal (2026-12-18); Files' prompt and "New folder here" (and the web's Keyboard Lock); native procs'
whole values past 16 words (Rio, 2026-12-28); Songs' pops between notes (Studio, 2026-12-18).
Try by hand: on a Mac, a held key repeating and full screen (2026-12-22); a double-clicked rinc.exe's
window not opening behind others (2026-12-22).

## Decide first: changes that would break apps

- Adjust apps and `pc` to each breaking Rio 1.0 change as it's decided.
- Freeze `pc`: names and arguments (images bind host procs by name, and a struct or a proc may grow at
  its end), once its long calls are settled: `blit` takes a `pc.Blit` now, and the rest are weighed in
  notes/pc-long-calls.md.

## Next

- **Held while the user tests (2026-12-21 on; the user reorders these later):**
  - A check's sources read faster from the card (Maps' check on the board, 2026-12-28: 0.61 s, of which
    0.29 s is reading, 108 KB in 91 reads of a 2 KB window, the file opened again at each switch between
    files): a bigger window takes room from the check's tables (Maps' check needs 83 KB of Edit's 104 on
    the desktop); keeping files open, or reading each whole once, are the others to weigh.
  - Speed fit for app starts (compiling, loading: not counted yet; the turbo item below).
  - Turbo while running: a system setting, on or off (the turbo item below).
  - Rio's compile timing on the board (Rio's ROADMAP: big apps starting faster).
  - tests/boardsetup.py (setup_board) sometimes fails, in a full parallel run and (2026-12-23, the
    machine heavily loaded) alone too: its app part logs "first: looking" and then nothing, not even
    "ended" (not the old 200 million looks running out: that bound is gone, a hang is the run's 300 s
    timeout now). Run by itself it passes every time. Likely the app crashing or quitting early under
    load, a race in the desktop's setup thread (src/desktop/board.c); the test now says the exit code.
    Next: run it in a loop under load, the exit code, then the thread's shared state.
- **Toward sharing more publicly (the user, 2026-12-04: by Christmas or the New Year):** backward
  compatibility (apps written now still run after), usability, a clean look, and good features. Left
  before then: the breaking changes decided and made (Rio's 1.0 list; `pc` frozen: the "Decide first"
  list above, plans/compatibility.md, and plans/host-procs.md's cuts made or not); nothing that loses
  work (Files asking before it writes over a file, below). Additions to `pc` after don't break apps, so
  they can come later, though their shape is best known before the freeze.
- More apps on the ui library: Help, the console, Edit (left from the list for Friday 2026-12-04).
- **From the user, 2026-12-02 on (to place in the list):**
  - A project too big for Edit's check room, said plainly (2026-12-29): today the check fails quietly;
    instead Edit says so ("Too big to check in Edit", say), and check, completion, F12, F2 rename and
    Shift+F12 all show it. The room stays at 104 KB (the user, 2026-12-29: shrinking it toward 88 KB
    isn't safe).
  - Files asking before it writes over a file: Paint, Maps, Sound and Songs save through Files, and its
    save writes without asking (files/parts/input.rio's saveKey). Edit already never saves over a project
    (a new one, chord2+). The last "nothing loses work" gap (the user, 2026-12-04).
  - Compiling in less room, for every app (the user, 2026-12-10; no extra RAM, nor a slower compile or
    run): instructions are 8 bytes while compiling, about 5 once packed at the end (the frames procs
    share are laid out only then, and short forms' slots count from them). Investigate: each proc's code
    kept in a compact form as it ends (variable length), expanded only as the end packs it; or the
    finished procs' code out to the card and read back to pack (if needed). Done so far: the procs the
    measuring check finds nothing calls aren't compiled at all (their bodies passed over: no code,
    constants or strings), about 4 KB for Maps.
    (Check: done by Rio's procs packed as they end and the two-pass layout, 2026-12-11?)
  - Alt's key tips (the user, 2026-12-10): tips that overlap moved apart, by themselves, or an offset an app
    gives; and while Alt's squares show, the underlined letters perhaps not needed (they're how the keys
    are found without Alt, so kept when it isn't held).
  - Draw targets of 1, 2 or 4 bits a pixel; the shapes demo's shading option (a sprite's and a rect's
    shadow or light over what's there): left from pc.target and pc.shade (2026-12-05).
  - A full clip mask, for apps and games that want one (a bit a pixel, 9.6 KB for the screen, in the
    app's memory), beyond the clip rect; the studio apps don't need it.
  - The speed demo with native procs: some of its loops native and some bytecode, side by side.
  - Itch's studio image with every app precompiled (.rioi), so all of it is fast from the first start.
  - Setting up a board, left (Setup and `rinc -setup-board` done, 2026-12-20 and 12-21):
    - Later, maybe: a newer image found online, through the system's curl (every desktop OS has one), its
      checksum checked; the built-in image stays the default.
    - Not yet: macOS run on a real Mac (built by CI, not yet run against a board); and by hand, each
      release: a new board through BOOT and RESET; a board with no card (its message); a card in a reader
      (-to, and Setup's card choice).
    - Linux's likely snags, each to be said plainly: a serial port the user can't open (many systems
      give them to the dialout group only: now it looks like no Rinc, and asks for BOOT by hand), and a
      bootloader's drive not mounted by itself (a system without a desktop: -drive).
  - Ways to make apps fit (the user: keep thinking about it): code shared by apps (the ui library
    compiled once, kept in flash, as the firmware's own), an app's rarely used parts in modules loaded
    when needed, strings (messages, help) read from a file instead of held in the compile, and Rio's
    compiler using less room.
  - CJK text (the user, 2026-12-05): Fusion Pixel Font 12px (OFL), for Chinese (simplified and
    traditional), Japanese and Korean, with other important languages' glyphs, in the RP2354's 2 MB
    flash. The firmware's about 0.9 MB now; a glyph of 12x12 at a bit a pixel is 18 bytes, so about
    16,000 glyphs (the common hanzi/kanji of GB2312, Big5's common ones and JIS, kana, KS X 1001's 2,350
    hangul) is about 290 KB, less compressed. All 11,172 hangul could be made from their jamo instead.
  - Drawing speed's next rounds (2026-12-05): packed sheets (1, 2, 4 bits) and scaled blits (not turned)
    through the interpolator; ellipses and polygons transformed; the hot drawing paths in RAM, if it pays
    and there's room (Maps 6% over its best, likely the firmware's layout in flash).
  - A landscape generator (the user, 2026-12-05): terrain from noise, plants and details drawn by rules
    (branching trees, grass, rocks), haze and light through colour tables; simple display modes (a quick
    height map, flat colours) as well as the fancy drawing. Its noise and plant loops native procs.
  - Host procs in pc for the libraries' heavy lifting, to consider (the user, 2026-12-05): would a few for
    tilemaps (a layer's cells drawn in one call) or the ui library (laying out a row, measuring and
    fitting text) take code out of every app that uses them, and make them faster? Weighed against pc's
    host proc count (RINC_MAX_FFI) and keeping the libraries readable Rio.
  - Comparisons, for game complexity (code size) and speed (the user, 2026-12-05): besides Pico-8,
    CircuitPython and MicroPython on the RP2350, PicoGame's games (picogame.makerclass.cz), and Lua games
    on the RP2350 if there are any; the same game, or games of the same kind, measured on each.
  - Tech demos that are nearly games, made with the studio apps (the user, 2026-12-05: made on the
    desktop if that's quicker; the board shows they're good enough): impressive enough for attention,
    each also a tutorial, on the board itself (offline: no internet needed), with its code and asset
    files to look at. The tutorials not just about Rio, Rinc, the studio apps and the libraries, but
    about writing kinds of games and game logic in general (useful outside Rinc too), with exercises for
    changing things. (Cloudlamp's tutorial, long recommended, among them.)
  - The tutorials "fractal" (the user, 2026-12-05): something interesting happening fast, then more detail
    and richness added to its parts as the tutorial goes on, rather than much detail up front and
    little happening. The first simpler than 3D (the user, 2026-12-06): sprites, and sound in it from the
    start; ideas generic (techniques that carry into many games and styles: billboards as sprites, say),
    filled out into elaborate demos as it goes; techniques over whole games.
  - Color cycling (the user, 2026-12-06): blits cycle colors now through Blit.map (the source's colors
    alone, whatever's under them), and pc.shade can (a table whose rows ignore what's under); shapes take
    a color as they're drawn anyway. A whole screen cycled at once, as old games' palettes were (water,
    fire, a waterfall: every pixel of some colors stepping each frame, for nothing): a map applied as the
    screen's shown, set once (pc.showMap, say), not drawn again.
  - Modules loaded while running (the user, 2026-12-06): the console already runs other Rio programs
    from the card, and apps call others (pc.call), each its own program in its own memory. A module
    loaded into a program that's running (its code from the card, its procs called, then let go: a
    game's level logic) is different: Rio's ROADMAP, Modules loaded while running.
  - A system on-screen keyboard (the user, 2026-12-05), standard across Rinc, so someone can work wholly
    from a controller (a SNES pad), Edit and the console included.
    Recommended (2026-11-28, not decided): Rinc's own, as the command list is, for every app, typing into
    the queue key() reads (plans/ui.md, at its end); maybe a touch screen later.
  - A demo of gradients themselves (the shapes demo, a key for them; linear and radial, dithered and
    banded) (2026-12-05).
  - A visual novel library (the user, 2026-12-05): scenes, characters, lines, choices, saves.
  - A headless browser for the web's tests again (the user can grant it): puppeteer-core and
    chrome-headless-shell (npx @puppeteer/browsers), about 150 MB, in projects/tmp; then the web's
    modifier locks under a heavy app (floor) checked.
    (Check: tests/websharp.py takes headless Chrome's shots since 2026-12-20.)
  - F5 from Studio's apps (the user, 2026-12-06): save, then run the active project (Rinc's setting, as
    Edit's F5 does), so what was just drawn or composed is a key from playing: Paint, Maps, Sound, Songs.
  - Help, next: a bookmark finer than a heading (a page without headings keeps one); the search's results
    with the heading each is under. Then: a picture bigger than 20 KB to read, drawn in bands
    (imageRead's from and size); Help, left open, seeing help texts added since (the user had to
    restart it, Sys+R, to see the tutorials: read the contents again when it's shown again, or on a key).
  - A small 2D collision library (the user, 2026-12-06): boxes against a map's solid cells and against
    each other, moving and sliding, for games past the grid (the first tutorial needs none).
  - The ui's hint line: an app's hint too long for it (Ramps', 66 characters) dropped for the ui's own
    (Arrows move, Tab next), silently; cut where a word ends instead (as hints too long are already),
    or said, so it's seen while the app's made.
  - A full 3D library (the user, 2026-12-05), beyond ground: models, a camera anywhere, triangles sorted
    and lit (textured, through the interpolator), as the floor demo's ship does by hand.
    Next from the fly demo (2026-12-05): a texture a model's faces (triangles through the interpolator), a
    sky that turns with the camera, a 3D scene of several models.
  - Ports of bigger games, where their licenses allow (the user, 2026-12-05): later.
  - Pico-8-sized games on a Rinc (the user, 2026-12-05): a cart's logic (8,192 tokens at most) is well
    within an app's room (Maps, Rinc's biggest, is about 16,000 instructions), and its 128x128 screen fits
    centered at full resolution (half resolution's 160x120 is too short). A repo of games of that size
    showing it: originals written for Rinc, or ports of carts whose licenses allow it (the user: large
    games especially) (many carts are
    CC BY-NC-SA; each one's terms checked first).
  - The ui library smaller, for every app that uses it (the user, 2026-12-11): about 1,600 instructions
    in an app (Paint's: begin 292, done 210, hints 162, meet 134, fontUse 107, named 77, areaMove 68,
    fitted 51, areaKey 48). Its key and focus engine (keys carried a frame when focus may move, typed and
    held arrows, Alt and plain letters, the pointer) the most; the & in a label is named's 77 (a letter
    given, as an argument, instead: a little less, and labels no longer parsed). Measure each change by
    what Paint and Maps save, keeping what they do.
    Tried (2026-12-05), and not done: the hint line's texts as one constant picked by kind, in place of
    its switch: one instruction more, and Maps (its compile at its room's edge) no longer fitting; top-level
    code's slots named from a base after the constants (its globals in short forms' reach): code 1 KB
    bigger, its short forms reaching the constants before. Of Paint's wide instructions, those naming a
    slot out of a short form's reach are all top-level code's (1,753; Songs' 1,954), the rest having no
    short form (1,136) or operands too big (170).
  - Completion's context from the top-level statement the cursor's in (the user, 2026-12-08): the check
    keeps the top levels before it compiled, so completion gets the text from that statement's start
    (a proc's whole body so far, its locals and their types too; F12 for a local as well), not just the
    lines back to an open bracket. Cost: the text per keypress grows with a long proc; cap it (8 KB).
  - /sys/pc.rio as the repo's file (the user, 2026-12-08): its include lines too, not only its opening
    words. pc_host.h keeps pc.rio's own text beside pc_SOURCE (in flash, read only: no RAM), served as
    /sys/pc.rio, so a Rinc shows the files as they are.
    (Check: /sys/pc.rio is pc.rio's opening words since 2026-12-07; whether its include lines show.)
  - Fuller docs on the Rinc (the user, 2026-12-08): every pc proc's and library's documentation, with
    examples, reachable from Help and from F12/hover in Edit; Help linking into /sys/pc and /lib.
  - Code snippets for where you are: Paint showing the code that blits the picked sprite (its sheet's
    Blob, its place and size), as Songs shows a song's; Maps a map's layer; the snippet app taking them.
  - Edit called to open a file while it has unsaved changes (Files, say) shows the draft, with only a
    brief line: easy to miss, and looks like "it opened the file before" (the user, 2026-12-06, opening
    /sys/pc's parts from Files). Say it plainly and stay on it (a question: keep the draft, or open the
    file and drop it), never quietly.
  - Mouse and controllers kept (the user, 2026-12-06): the mouse isn't a Rinc's own, but on the desktop
    and the web it's accessibility, and some will make mouse-driven apps and games; Xbox controllers too,
    rumble (haptics) later. The system key with the arrows to scroll (across and down), and with Ctrl or
    Shift and the arrows to move a pretend pointer, its buttons on keys alike in every app (as the ones
    there are now: to look up and line up).
  - Prompts for the input in use (the user, 2026-12-06): breakout says "press V", which is A on a
    controller. Rinc knows which was used last (the keyboard, a controller): pc says so, and the UI
    library's hints and an app's prompts show that one's ("V" or "A"), as consoles' games do, rather than
    a neutral "button 1".
  - Libraries of one's own (the user, 2026-12-06): today only by Files copying into /lib (Edit won't
    save there). Make a library as a project (mylib+, its file mylib.rio) and install it into /lib, as an
    app is installed from its project; Edit and the check find it there as any library.
  - Export an app or project to the stick (the user, 2026-12-06): from Files and Edit, everything it needs
    in one folder on the stick, its name made unique by a number (racer, racer2, ...): its files, the
    libraries it imports (as they are on this Rinc), and which Rinc it was made on, so another Rinc (a
    desktop's) can run or export it.
  - "Stick" means two things (the user, 2026-12-06): pc.sticks() (a controller's) and /stick (a USB
    drive). The drive renamed /thumb ("the thumb drive" in Files and docs: USB is other devices too, and
    a thumb drive's the common case; the user, 2026-12-07), "stick" kept for controllers; before 1.0, as
    a path apps use.
  - Places gone to shown centered (F12, Find, Ctrl+G, an error): the line in the middle of the view,
    not at its edge, when it was off screen (the user, 2026-12-07).
  - Back and forward between places gone to (the user, 2026-12-07): Alt+Left and Alt+Right, as browsers
    and editors have them: a jump (F12, Find, Ctrl+G, Ctrl+Tab, an error, a file opened) kept in a
    list, in this file or another, each where it was.
  - F12 for a name declared in the text before the line (a proc's local): rio_lookupAt's textAt doesn't
    find it from the line alone; pass Edit's proc text, or have the check keep locals' places.
  - Apps moved by a stick to a desktop Rinc and exported there: a Rinc runs apps made for itself or an
    older one (the point of freezing pc and Rio's 1.0), so the desktop's should be the same version or
    newer; an export could say which it needs, and a Rinc that's too old say so.
  - Keys that move as a text editor's do, everywhere it fits (the user, 2026-12-05): Home and End, Page
    Up and Down, Ctrl with the arrows (a word's step: a bigger step, or to the next thing), Ctrl+Home and
    Ctrl+End, in the UI library's lists, grids and areas, and in the apps' own views: Paint's sprite (a
    row's ends, the sprite's corners), its sheet (a row of sprites, a page of them), its colors, Maps'
    map, Songs' roll and song, Sound's lanes. One set of meanings, in the UI library (an area asks for
    them as it does the arrows), so every app's alike.
- **From the older lists (2026-11-06 to 11-24), still open:**
  - Cloudlamp as a walkthrough in the docs, now its code's settled (2026-11-14).
    - With it (the user, 2026-11-15: for later): Cloudlamp's setup made of studio's snippets as they
      come (Maps', Songs', Paint's "Copy a code snippet": docs/spec/apps.md#the-code-to-load-a-file),
      so a tutorial can say "paste the snippet" and the game reads the same. That means the snippets'
      names (level, GROUND, FOLK, SOLID: 12 uses in its body renamed, on the board, in the editor) and
      their sizes, exact.
    - To reconsider then (the user, 2026-11-15): a snippet's sizes are just what the file needs now
      (the map's room 1247; Cloudlamp gives 2000, with room to spare). Room to spare lets a map grow a
      while without the code changing, but not forever: a map grown past it fails to load and the log
      says how much it needs, so a new snippet's copied. Maybe a snippet rounds up, or says what the
      room is for, or a game's room grows on its own (a Blob[..] with a most, say).
    With it: Cloudlamp's tutorial would help polish how things work (2026-11-23).
  - Clocks alike everywhere: pc.time() is the board's real time since it started, the desktop's
    window's real time, the desktop's headless runs' frames / 60 (tests, -frames), and the web's the
    browser's clock, so a game timing itself by pc.time() can differ between a test and the real
    thing (notice's first version did: the exported page, in node, ran faster than its frames).
    Decided (the user, 2026-11-15): pc.frame(), the frames since the app started, the same on every
    Rinc, for a game's timing (as notice counts its frames); pc.time() documented as wall time, for
    showing time; and the web test player (tests/webplay.mjs) stepping its clock a frame at a time, as
    headless runs do.
    (Check: superseded by pc.appTime on the board's clock everywhere, docs/spec/input.md#time? The user
    to confirm.)
  - The app's log over serial while it runs, if it helps working on the board (Sys+M already shows frame
    times on screen).
    Also: a screenshot no longer stops the app (Print Screen, boardget); the log over serial is what's
    left (2026-11-14).
  - Maps' cleanups (paste anchor, Ctrl+T for every layer) and map parts as brushes (2026-11-23; Studio's
    ROADMAP).
  - The user (2026-11-24), before long: a review of rinc and every app for consistency and cohesion, and
    for people coming from modern systems: far less opaque, obvious to use, still efficient by keys.
    (plans/consistency.md: the UI and controls audit. It takes in Sound's `-`/`=`, keys without F1 to
    F12, centering on the cursor and pickers' start folders.)
  - The user (2026-11-24): lines thicker than a pixel, dashed, with end caps (flat, square, round) and
    joins (miter, bevel, round), for line, curve, the outlines and paths: pc.Shape growing (width, dash,
    cap, join). (An outline of just a star's outside: its outside points as the polygon, a concave one,
    already: the user, 2026-11-24, nothing to trace.)
  - Clips, left (2026-11-24, 2026-12-05): the rest of the ui library's boxes (a dialog's question, a label
    scrolling in), and its clips inside an app's own (nested: the two intersected); convex clips (any
    transformed rect, triangle or convex polygon: one span a row).
  - Antialiasing (2026-11-24): hard with a fixed palette (a blend needs the colour between two, which the
    palette may lack): ideas, a dither of the two colours at the edge, or blending to the nearest palette
    colour (a table, too big for the board as is); later, if wanted.
  - The user (2026-11-24): paths filled with a picture (an image's pixels, placed and maybe transformed),
    and with gradients (linear, radial; dithering modes), the same fills for every shape, Paint using them.
    (Gradients done: pc.gradient, 2026-12-05. Left: fills with a picture.)
  - Paint's tools growing with pc's (line, rect, ellipse, triangle, curves, gradients) (2026-11-24; check
    what Paint has).
  - The user (2026-11-24): a vector drawing and animation tool, its animations playing with sound and
    music (linked to Songs' songs and Sound's sounds), with text and text styling and animation; maybe
    one with the 3D app, or at least taking 3D models. Paths can get costly: what to speed up first, to
    see when it's nearer (drawing speed's pass, after the transformed blit).
  - Simple 3D and an ultra easy 3D modelling app (the user, 2026-11-23: later, maybe); perspective in a
    textured triangle (each corner's depth taken from the start: to decide, 2026-11-24).
  - To discuss Friday (the user, 2026-11-24): Float positions for all drawing (pixel x the plane from x to
    x + 1, a pixel drawn if its center's inside; whole numbers drawing as now), floored inside for the
    simple common cases. The host's cost is small (a conversion is a few cycles against a call's ~180 ns:
    maybe 10% on pset, under 1% on a rect or a blit); the apps' math is where Floats cost (91 vs 72 ns an
    op interpreted, 20 vs 5 JIT'd). The user's read: grid and turn games (Int) are the less busy ones;
    busy action games (platformers, shooters, racing, particles: as PICO-8's, all fractional) do Float
    math already and only pay .toInt() at drawing. No Int-to-Float conversion by itself (the user,
    2026-11-24: neither is wider than the other, both 32 bits: a Float holds Ints exactly only to 2^24);
    literals already pass as Floats. So all-Float drawing means apps give Floats: Int code converts at
    the call ((cell * 8).toFloat(), a point at a time), clear if a little more to type. Evidence to gather:
    port a few games each way (raceworld, Cloudlamp, a shooter, a grid puzzle) and count the conversions
    and frame times; look at how PICO-8 and Picotron carts use positions. Fixed point (Ints times 256) as
    a heavy game's speed-up, not the default.
  - The user (2026-11-24): fewer host procs in pc (near rinc's cap): plans/host-procs.md, about 40 of 121
    that could go (storage as file paths first); to act on, the user deciding.
  - More than one stick, later (the user, 2026-11-22: no rush): today the first drive plugged in is
    the stick and others are ignored; pulled out, the next isn't taken up till replugged (small fix:
    take the next one still in). Perhaps a folder of them (/mount/stick, say), so more devices can
    come; to plan, not to rush.
    - Held (the user, 2026-11-23): more sticks, /mount/stick and other mounts: still being considered.
  - In and out (1b, 2026-11-20 and 21), left: a page's stick kept through a reload, taking a stick out
    (plans/drives.md); later, an app for what came in and went out (when, from where), tied to local
    history.
  - /save/rinc and /stash/rinc as sys? (the user asked, 2026-11-22: rinc is Rinc's own owner name there,
    fixed; sys would only say "Rinc's own" more plainly). Low priority, the user to decide.
  - Files' jobs: one carried on after coming back to Files (2026-11-22).
  - A faster thumb drive: more packets a 1 ms frame in Pico-PIO-USB (a submodule: a patch, or upstream;
    CPU time in its interrupt), maybe 5 to 10 times as fast; not now (the user to decide; 2026-11-22).
  - Tests that fail on a slow frame, on board time (2026-11-20).
  - MIDI keyboards over USB (the user, 2026-11-15: of most interest): playing Sound's and Songs'
    notes from a keyboard plugged in beside the computer keyboard (TinyUSB's MIDI host; under 1 KB).
  - A debugger (the user, 2026-11-15: of most interest): breakpoints, stepping, a look at variables,
    in the editor or the console (a few KB).
  - Fonts from more than one sheet (the user, 2026-11-16): a font made of several of Paint's sheets,
    each for a range of its own (Latin, accents, symbols, kana...), so a font isn't one picture.
  - Rinc's own font 3 pixels taller (the user, 2026-11-16, considering): 5x11 glyphs in 6x12 cells,
    room for Latin's accents and less padding around text everywhere, and closer to what CJK will
    want; the editor then dropping its top or bottom bar to keep 19 lines. Paint's fonts first, to
    explore Latin (32 to 255).
    (Check: Rinc's font has a full mode, a line of 12, since; the editor's setting is below.)
  - A font's layout (the user, 2026-11-16, then 2026-11-20): rather than fonts 32 across, Paint's
    limit a number of pixels, not a width and a height (at least 320 by 240's), so a font of 224
    characters stays 16 across, a row a hex digit (0x20, 0x30...), and grows taller as it needs. Done meanwhile: - and = step a font's
    cells in its characters' order, and the status line gives a character's code point in hex, as
    Unicode tables do (U+00A2).
    (Check: how far this is done.)
  - Sheets read in place (the user, 2026-11-20, considering): a font, or Paint's brushes across
    sheets, read from the card or flash where they are, a glyph or a sprite at a time, without the
    whole sheet in RAM, and one font format everywhere. Recommended: still PNG, but saved
    uncompressed: zlib's stored blocks (5 bytes of header each), a row a block, 8-bit palette pixels,
    filter 0 (as Rinc writes now), so pixel (x, y) is at a sum (start + y * (6 + w) + 6 + x) and any
    program still opens it. Reading in place is free; a pixel written in place means Adler-32 and the
    chunk's CRC done again, so saves stay whole-file writes. Others' PNGs (compressed) are read as
    now, until saved again in Paint. Rather than a format of Rinc's own (tried, and back to PNG). Planned (2026-11-20): plans/sheets.md: sheets
    at 1, 2, 4 or 8 bits with their own palette and a color map on blit (palette swaps; a 1-bit font
    about 1.5 KB, not 12), saved uncompressed, drawn from storage through an app's cache or from flash.
    Next after the current work, before thumb drives (the user, 2026-11-20).
    (Check: plans/sheets.md; sheets of 1, 2, 4 and 8 bits are done, ImageWrite.sheet.)
  - Smaller, any time: a picker for the clipboard's kept ones (Sys+V, say); the volume shown as it
    changes; one snippet for a whole project.
  - Home (the user, 2026-11-22): two apps with the same title are hard to tell apart; each such one shows
    its key (its folder's name, chord or chord+) at the start of its description, say.
  - The editor's full lines (a line of 12, the font whole) as a setting, compact the default: its 9s made a line height it keeps (keys.rio, screen.rio); the console app the same, later.
  - A gradients view in Paint, later (2026-11-20).
  - Messages, grown from notice (the user, 2026-11-15: later): a library for dialog and visual
    novels as well as a status line: text revealed a letter at a time (its speed, a sound a letter),
    styled within a line (colors, a font, a word held), a speaker's name and portrait, pages, a key to
    go on or see all, and choices; notice's say and draw as its simplest case.
  - maps' room and pixels as one Blob, as Song's are (a growable view of part of a Blob works: the
    editor's paste): worth a look (2026-11-15).
  - Recommended from Cloudlamp's song (2026-11-14, made in Sound and Songs on the board; the user
    decides where they go; studio's ROADMAP, "From Cloudlamp's song", has studio's side):
    - Medium, with 6: an installed app's files and its project's split: Sound and Songs changed
      `/rinc/apps/cloudlamp` in place, while the editor works in `/rinc/projects/cloudlamp` (apps read
      only), which kept the old song. One rule: changes go to the project, installing carries them.
      (Check: whether Studio's apps save to the project now.)
    - Medium: Files: a replace choice when pasting onto a taken name; narrowing the list picks the
      first match (it keeps the row's number now); the picker taking a typed path, as Save does.
    - Low: desktop `-type` keys typed while an app hands back to its caller (Files to Songs) land in
      the wrong place; waiting for the switch, as `\w` waits for what's typed.
  - Sounds edited in Songs, each level shown as the same kind of piano roll (decided 2026-11-13: later).
  - A `game` library of the usual (a sheet and a map loaded by name, sprite and map drawn in a call, btn
    and btnp, sounds and a song played by number), and the templates new projects start from (ideas to
    weigh, 2026-11-14).
  - To think about (the user, 2026-11-13: deferred): a card's newer library copy, an upgrade beyond the
    firmware's, is said the same as an old one (it differs). Ideas: a version in each library file
    (VERSION*), so only an older copy is said and a newer one just logged; and an app's own copy, in its
    folder, imported as `import .song`, for one app alone (each app an island).
  - Sizes on disk (the user, 2026-11-13), for later: exported programs and web pages (rinc -export,
    -web) compressed, each app whole at a go maybe, the players inflating them as they're read (they
    have inflate already, for PNG): no oversized .exe or page, whatever a web server does. Maps, and
    maybe other formats, binary too, later. And run lengths
    for sheets' pixels, if their size on the card matters (a 128x128 sheet: 19.5 KB as Rinc's own,
    7 KB as a PNG). Binary where it's for speed and size (sheets' pixels and flag records), text where
    it's for people (their heads, songs, maps).
  - More fonts (the user, 2026-11-14: later), maybe a font mode in Paint; a small one for the half and
    quarter screens (until then, text there is drawn big, as the screen is).
  - Drawing speed (docs/guide/fruit-jam.md, Speed): a scaled sprite takes the slow path, a pixel at a
    time as blocks (a solid 16x16 at 2x, 33 us: 299 in 10 ms, where Cloudlamp draws everything at 2x),
    and a small rect or blit costs about 3.4 us before its first pixel (2,960 8x8 rects in 10 ms).
    Fast paths for 2x (and mirrored) sprites, and less per call. A grid drawn as one picture (falling
    sand: 200x200 at 60 frames a second) is already fast; a rect a cell is what's slow (about 50x50).
  - Libraries compiled once (Rinc's library, 2026-11-09), the bytecode kept in flash and run from there, so an app pays only for the library's
    data (maps: ~17 KB of an app's 256 KB now, 13 KB of it code). Needs from Rio: a module compiled
    on its own, its tables kept and copied into each compile (Rio's roadmap, compiler speed), and a
    second, read-only code segment the VM calls into (apps' code is in their memory now). Kept by its
    source's hash, so a card's newer source is compiled as now. Its constants and strings stay in RAM
    (~3 KB for maps) unless the VM can read those from flash too. Check what running from flash, through
    the 16 KB cache, costs a library's hot loops and core 1.
  - tools/send.py sending binary files (a PNG, a WAV) with the console's put, as hex (2026-11-09; check:
    it may be done).
  - System apps' reads: where a buffer is only ever read into, a builder of its own would read better
    than a view declared before each call (2026-11-06).
- The editor's screen flickers while a check runs (about half a second on the board, for a big app).
  Suspect: core 1 (HDMI and sound) running some of its code from flash, which the compiler (~225 KB,
  also from flash) pushes out of the 16 KB cache they share. Check: whether video's and sound's hot
  paths are all in SRAM; whether a long busy loop in an app (no compiling) flickers too; and what the
  frame loop does after a slow frame.
- Dithered image reading: an option on pc.imageRead (in pc.ImageRead, say) to map a full-color PNG to
  the palette with error diffusion (Floyd-Steinberg, the error carried in OKLab) instead of the nearest
  color, so photos' gradients come out smooth; on a board, a row of error at a time, within imageRead's
  (w + 1) * h of room.
- Paint: dithering tools for gradients: a gradient fill between two colors (or along a ramp of the
  palette's bands) drawn with ordered (Bayer) dithering, so it stays clean as pixel art, and a dither
  brush or pattern fill.
  (Check: pc.gradient dithers, 2026-12-05; whether Paint has the tools.)
- Themes: the gray theme (in progress) as the default; no theme called Rinc.
  (Check: whether it's done.)
- Display modes, maybe (not decided: one mode for every app has its appeal): 640x480 in 16 colors,
  drawn straight to what's shown (no second buffer: the same memory), for a text editor with more on
  the screen in a bigger font; and half and quarter resolutions (160x120, 80x60) for apps that want
  big pixels. Each would need the HDMI line code (video.c) to read a different layout, apps a call to
  pick one, and the desktop and web players the same modes.
  (Half and quarter screens: done, pc.screen. Left: 640x480 in 16 colours.)
- The system volume, next, in order (the user, 2026-11-15; the volume keys and keeping it: done):
  - Shown while it changes: a bar over whatever's on the screen, for a second or so after the last
    step (the level of 16, or muted), drawn by Rinc, not the app, as the command list is.
  - Keys for it on any keyboard, not only ones with volume keys, and a controller's. Not Sys with +
    and - (those would suit a text zoom, if one comes). To decide: Sys+V then the arrows, the bar
    showing, until a key or a second's pause; Sys+M to mute (as Sys+L sleeps); a controller's Start
    held with up and down; or only the settings app's slider, keys left to keyboards that have them.
  - A settings app's slider (with the theme and the other settings), and `pc.settingRead("volume")`
    for an app that wants to show it.
  - On the desktop and the web: their own volume (the window's, the page's), or the same keys.
- Sleep (Sys+L, done 2026-11-06), later: a lock (a PIN, say) on waking, on the same path, said plainly to
  be no real security (anyone with the board has its card).
- The synth, still to do: deciding by ear which rate and smoothing to start at, and the synth's loudness
  beside recorded sound (8 dB down for now: notes/native-synth.md).
- Speed, compiling and checking on the board (measured 2026-11-02, the editor checking itself, ~2,600
  lines in 9 files: 746 ms on the board, 4 ms on a desktop; pc alone, which every check and compile
  compiles first, 34 ms and 0.4 ms). Not started; ideas, roughly by what they'd likely give:
  - Profiled (Rio's bench/compile-profile.md): of a 763 ms check of the editor, the lexer ~150 ms of
    its own, reading the card 150 ms (twice reading the files whole: 2 KB windows, a file reopened at
    each include and back), lookups 55 ms, and half in the rest of Rio's compiler. Rio's roadmap has
    the compiler's side; the board's: the lexer's hot loop in SRAM, as the interpreter's is (the
    compiler runs from flash, through a 16 KB cache), and reading in bigger windows with files kept
    open (FatFS's fast seek), or sources cached in PSRAM (the SDK has `hardware_psram`).
  - pc compiled once, its compiler tables kept and copied into each check and compile after (34 ms
    each; most of a small app's compile).
  - Rio's own: see Rio's roadmap (name lookup by hash, a check that makes no code).
  - Imports instead of includes would only help once Rio can keep a module's compiled tables between
    compiles (it compiles every module every time now), so not yet: keep using whichever reads best.
- A diff view in the editor (inline, maybe): what changed since the file was saved, or between two.
- Key handling, an audit and a pass to refine it (for review): how each platform's keys become
  `pc.key()`'s codes (Ctrl with letters, and now Ctrl+Space and Ctrl+/ added one at a time), other
  keyboard layouts (where / or a letter's key is elsewhere, AltGr's characters), and typing text in
  other languages (i18n: dead keys, characters past ASCII).
- The themes, another pass: roles that are the same color where one is drawn on the other (select and
  bar in slate and green, faint and bar in green: a list's pick, and its dim text, didn't show; the
  editor works around them for now).
- Fonts: several fonts and sizes (text measured, and apps laid out from it: done 2026-12-04):
  - A 6x12 font, half-width ASCII and the like, and 12x12 full-width glyphs (two columns) for Chinese,
    Japanese and Korean, as 12-dot CJK fonts are (Shinonome, say): a system setting, with the
    language. 6 pixels across keeps 53 columns; 12 down gives 20 rows, not 26, which the editor and
    console feel most. Whether it becomes the default: decided once it's seen on screen.
  - The editor's (and console's) font chosen on its own, since rows matter most there.
  - Glyphs in flash, read in place (no RAM): ASCII at 6x12 about 1.2 KB; Japanese (kana and about
    7,000 kanji) about 130 KB; all of Chinese's 20,000 about 360 KB; Korean's 11,172 syllables about 200
    KB whole, much less built from their parts. Drawing costs about what it does now, plus decoding
    UTF-8 and a table lookup.
  - The bigger work past fonts: typing CJK (an input method), the apps' text and help translated, and
    text in Rio's byte strings cut and stepped by character (UTF-8) and width. Right-to-left and
    shaped scripts (Arabic): not planned.
  - Diacritics at 5x8.
  - The 8x12 English font already drawn (40 columns, so not the system's: for games, maybe).
  - Proportional fonts: not for the system's UI (its layouts are grids); a library font for games'
    titles and dialogue, with a way to measure text, maybe.

## From working through Gem Hunt (the user, 2026-12-12: notes in /projects/gem/gem.rio)

Grouped into chunks; their order isn't decided yet.

- **Compatibility locked first** ([plans/compatibility.md](plans/compatibility.md), 2026-12-12: each
  item for the user to settle): enums from pc and libraries open (or frozen); the board's RAM reserve
  and the app space promised; libraries named as their apps (`maps`, `songs`) and their public parts
  gone through; Songs' rhythm and flags shared by value done now, files growing only by additions
  after (no versions); libraries' words translatable.
- **Sharing, left:** Studio's docs on the site (each app noted as Studio's), screenshots in the docs where
  they help, and demos (Paint and Sound, say; a whole Rinc Studio under an unlisted path, to try and
  share). Itch's download is done (2026-12-22).
- **Controllers (the user, 2026-12-12), left:** the Xbox 360 pad plugged in after starting isn't seen at
  all (no device enumerated; its unplugging is). TinyUSB's log (2026-12-12): its descriptors are read, then
  Set Configuration fails, three tries; a full-speed keyboard replugged fails the same, low-speed SNES pads
  don't, and everything works plugged in at start (so not the drivers, not the hub, not the port). Next: a
  newer Pico-PIO-USB (lib/Pico-PIO-USB is at 5a37a66) and the SDK's TinyUSB, then PIO-USB's timing with the
  video running (full speed is the tighter). Haptics:
  `pc.rumble(player, low, high, ms)` (an addition, nothing where a controller can't: Xbox pads on the board,
  SDL's rumble on the desktop, the Gamepad API's on the web), decided before `pc` is frozen.
- **From trying Mountain King (the user, 2026-12-18: notes in /projects/mk/mk.rio on the board), left:**
  - Keys without F1 to F12 for everything (keyboards without that row; small ones), even if awkward.
  - pc.print aligned in a box: left, centred, right.
  - Voice synthesis (vocaloid-like singing): how hard? Later, if ever.
  - A screen of 320 by 180 (16:9) as a mode of its own, `pc.screen(.wide)`, an addition: 720p out of
    HSTX clocked from the USB PLL (372 MHz) with USB's clock from the system PLL, so flash and the card
    aren't overclocked; an experiment after sharing (the user, 2026-12-18).
- **Moving between apps, left:** pickers (sounds for Songs, sheets for Maps; Edit's Ctrl+O) starting in
  the current file's folder or project (Paint's ramps and Maps do; Songs' sounds picker starts at
  /save/sound when the song has no sounds file); what "the current project" is for, and using it more;
  centering on the cursor (a key for it, in every app; Paint's sheet scrolling less eagerly, not past the
  sheet's content); copy and paste with the host's clipboard on the desktop and the web.
- **Edit.** Markdown highlighting, and plain text; hiding the bottom bar for a line more.
- **Look.** rinc12's square brackets down to the descender pixel (projects/hithere/rinc12.png); large
  multicolour fonts (do they work? and more than one colour remapped, 2026-11-14), and vector fonts (in C?).
- **Gradient lists, left:** the colour index parameter, a tutorial bonus, and whether the HDMI picture
  tears (seen on a monitor, not in shots).
- **A tables app**, which also makes i18n templates (enums generated from its row headings); i18n of
  an app's title and description.
- **Board.** Brief hangs (the card?); a state where the keyboard stopped working right (reset needed;
  the stash kept everything, which was great: maybe a key typed twice after a rollover, whose report is
  ignored since 2026-12-28).

## Later

- Moved from "Decide first" (2026-12-04: they add, not change, so they don't block freezing pc):
  - Text past ASCII, typed and shown: key() gives any character now (2026-11-28), and Rinc's own font has
    Latin-1 too (33 to 255), its accents over capitals whole in its full mode (a line of 12), cut in the
    compact one apps use (9). But the editor and pc.Field take ASCII only, and draw compact; with the UI
    library's text field: Latin-1 typed and kept as UTF-8, a cursor that steps by characters, columns as
    characters, and the full mode where accents matter (the user, 2026-11-28).
  - Apps in other languages (i18n; the user, 2026-11-28: sometime, to think about now). To weigh before
    1.0, as some of it shapes pc and the libraries:
    - an app's text by key, from a file of its own a language (apps/<app>/lang/de.txt, say: key, tab,
      text), the language a setting (settings:language), with a library to look them up (falling back to
      the app's own words), so the system and studio apps' words, help texts (help/<lang>/...) and command
      lists (pc.Command's label and keys) can be given in another;
    - fonts past Latin-1 (a font of the app's, or one the system has: wide characters, as CJK's, two
      columns, as leaned above), and text measured, so layouts don't assume 6-pixel characters;
    - keyboard layouts: the board's keyboard (US only now) by tables, chosen as a setting; the desktop and
      the web already take the platform's; and keys by place (pc.keyAt) for games, maybe;
    - numbers, dates and lists as a language writes them, only as far as apps need (a small library);
    - right-to-left text: probably not, but say so.

- Other RP2350 boards (the user, 2026-11-23: cheaper Rincs, and none with a radio). Rinc needs only the
  RP2350's 520 KB (no PSRAM), DVI on HSTX, an SD card, a USB host and sound (HDMI's own works with no
  codec: hdmi_packet.c), so a port is mostly pins: a board setting in the build, its pins under it.
  - Waveshare RP2350-PiZero (about $10): RP2350B, DVI on mini HDMI, microSD (SPI or SDIO), one PIO-USB
    host port (a hub for a keyboard and a gamepad), USB-C, a LiPo header, no radio, no audio codec (sound
    over HDMI, if its DVI is on HSTX's GPIO 12-19). To check in its schematic first: the pins, and whether
    DVI and PIO-USB share any (a summary of its page said they can't be used at once: likely its demo's).
  - Olimex RP2350pc (about EUR 25): RP2350B, HDMI/DVI, 4 USB ports, microSD, an ES8311 codec with
    headphone and line-in jacks, no radio: the closest to the Fruit Jam without Wi-Fi (a codec driver new).
  - Adafruit Metro RP2350 ($25; $28 with PSRAM): an HSTX connector (a DVI breakout), microSD, USB host
    pins: more parts to add.
  - Pimoroni Pico DV Demo Base with a Pico 2 (or Pico Plus 2): HDMI, SD, I2S audio; two boards.

- Working as a team, on the board itself (ideas, 2026-11-10: not decided; for later, after the priorities in Next). No chat, no netplay, no
  Wi-Fi needed; phones do the talking. What's missing is moving files safely without pulling the card:
  - Not the board as a USB drive (its card shown to a computer): tried before and not working yet, and
    it makes a board depend on a computer, which Rinc shouldn't.
  - A phone on the board's USB hub, for a moment (the user's idea, 2026-11-10): the board is the USB
    host already (keyboards, controllers), so a phone plugged into its hub can be reached. Android: MTP
    (the phone's shared folder, as a computer sees it: no app needed), or Android Open Accessory, which
    a small Rinc app on the phone answers, to automate it (pick a project, send, receive, back it up to
    the phone's cloud or git). iOS: an iPhone as a USB device needs Apple's MFi licensing, so not this
    way; iPhones take the local Wi-Fi or QR roads below.
  - No camera or microphone on a Rinc by default (the user's rule, 2026-11-10): a Rinc can't be made to
    spy. So nothing that needs one to reach the board: QR codes go out only, and no sound modem in.
  - Sync over the USB cable: a desktop `rinc sync` (or a page, through WebSerial or WebUSB, which
    Android phones' Chrome has over a USB-C cable) that brings a project's changed files across, both
    ways, with the serial REPL's put and get. A phone then carries files between teammates' boards,
    or to a shared folder (git, a cloud drive) that the team already uses: Rinc needs no network of its
    own.
  - Bundles that say who made them: a project's bundle (a .zip, as now) signed with its maker's key
    (Ed25519, small and fast on the RP2350), and checked on the way in: trusted keys are a list on the
    card, added by hand once per teammate. Then any channel is safe enough (a drive, a phone, a
    stranger's USB stick): what isn't signed by someone trusted says so before it's installed.
  - Merging by file: a project's files with a version each (its hash, and the one it came from), so a
    sync says which are new, changed on one side, or changed on both (then both kept, side by side,
    for a person to choose): no merge tools on the board.
  - If Wi-Fi ever: optional, for those who want it for shared work, perhaps as a USB Wi-Fi adapter
    plugged in when wanted (so a Rinc without one has no radio at all), or the Fruit Jam's own ESP32.
    Local only, never the internet, so no certificates to update (the ESP32's firmware never reflashed
    for them): two boards, or a board and a computer on the same network,
    paired once by a short code shown on one screen and typed on the other (a pre-shared key, and
    authenticated encryption: Noise, or ChaCha20-Poly1305), then syncing as over the cable.
  - QR codes (the user likes these): the board shows a project as a run of QR codes, a phone's camera
    reads them (its Rinc app, or a web page: no install), and the phone keeps or sends them on. One
    way only (no camera on a Rinc); the way back is the hub or Wi-Fi. A QR code carries about 2 KB, so a project of 40 KB is 20 codes,
    shown a few a second: fine for code and small art.
  - Files as sound, played by the board for a phone to hear (a modem, as on cassettes): out only, as QR
    codes are (no microphone on a Rinc); fun, no radio at all, slow.
  Recommended first: signed bundles (every channel needs them), then QR codes out (no radio, no
  install, delightful), then local Wi-Fi with pairing (both ways, iPhones too), then the Android app
  over the hub. Each keeps the board the place where the work happens.

- Apps prebuilt into a firmware (their images run in place from flash, freeing their code's RAM): later, and
  never in the default firmware, which stays free of apps; a build option for a board of its own (a game
  console, say). Meanwhile, code in RAM; libraries built in (as source) already.
- The card as a USB drive (branch `usb-drive`). (USB thumb drives: done, /stick.)
- Installing bundles on the web and onto a card; zip bundles everywhere (a dropped zip mounts as the
  stick already).
- Saving into the active project (check: Edit saves into projects). (Apps registered for file types: done,
  2026-11-07.)
- A sprite library for apps. (Sprite depths, 1, 2, 4 and 8 bits: done for sheets, ImageWrite.sheet.)
- A hex editor, as a system app.
- Themes: editing titles, saving into the active project.
- Lending the app's free memory to Rinc while Rio isn't running.
- PSRAM (the Fruit Jam's 8 MB, unused so far), as a cache only, never where anything lives: the card
  stays the truth, everything read back from PSRAM is checked (a hash, kept with it, of what it holds
  and of what it was made from), and a check that fails just means doing the slow thing. A plan:
  1. Bring-up, alone first: the QMI's second chip select set up at our clocks (252 MHz system, with HSTX
     video and PIO-USB running), and a test at boot (patterns over all of it, or a sample each boot and
     all of it on request); PSRAM that fails it isn't used, and everything works as now without it.
     Reached through the XIP cache, which flash shares: measure what reading it costs flash's code.
  2. Files, cached: a source file's bytes, kept by path, size and its hash (or the card's date); a
     compile or check reads from there (about half of a big check's time now is the card). Written
     through: saving writes the card first, then the cache.
  3. Compiled pc, and apps' images: pc's compiler tables, copied into each check and compile; an app's
     image, kept as the card's image cache keeps it now (keyed by its sources' hashes), so starting it
     again needs no compiling and no reading.
  4. Apps swapped out whole, so going back to one is instant. Coming back as it was is the stash's job
     already (pc.stash*: an app keeps what it needs, and gets it back as it starts again), so this is
     for speed, and for what an app doesn't stash: its 256 KB of app space, its vm, and the host's state
     that's the app's (sound's voices, keys typed ahead, its screen, open files). The hard part, and
     why it's last: that host state is C statics all over today; it would have to be gathered into one
     per-app struct first, with a test that swaps and resumes every system app mid-use. Until then,
     images (3) and the stash get most of it.

## Maybe

- Ideas that take RAM (brainstormed 2026-11-15; the user's picks are in Next: MIDI keyboards, a
  debugger, CJK sometime). Guesses: the PSRAM (8 MB, unused) is where most would go.
  - Apps switched instantly, each kept whole (256 KB each: PSRAM; Later, below).
  - An echo or reverb on the sound, as the SNES had (8 to 32 KB of delay).
  - Controllers (2026-11-22, Claude's thoughts; the user has their own, not shared yet): not a move from
    Xbox to SNES pads but the SNES layout as what every app can count on (d-pad, A B X Y, L R, Start,
    Select: Rinc's buttons already), sticks and triggers extras (pc.stick, pc.trigger 0 without them),
    Xbox pads a superset. To check: cheap USB SNES-style pads (plain HID gamepads) on the board's
    gamepad.c, which knows Xbox 360 pads.
    The user (2026-11-22): the keyboard alone must keep everything usable, so controllers get nothing
    that doesn't map well to keys; four action buttons (SNES-like) is fair for a game to expect; local
    multiplayer up to 4 controllers wanted (the user will get some to test).
  - Recorded sounds: sampled instruments, voices (the app's, or PSRAM).
  - Drawing a scanline at a time from tile and sprite layers, as old consoles did: this one gives RAM
    back (no second 75 KB screen buffer), paying for others.
  - A bigger screen (640 by 480, 256 colors: 300 KB a buffer): PSRAM, if HDMI can read it fast enough
    (doubtful).
  - Local multiplayer or sharing over a USB Wi-Fi stick (radios optional, local only): 20 to 40 KB of
    network stack.
  - A GIF of play recorded, or the last 10 seconds rewound (100s of KB: PSRAM).
  - Longer console and log scrollback (PSRAM).

- An input method for Chinese and Japanese.
- Right-to-left text: drawing first, editing much later if ever.
- USB speakers.
- Other boards: the PicoCalc, and someday a keyboard computer of Rinc's own.
- A VS Code extension, a language server, a web playground.
  (Check: Rio's `rio lsp` and its VS Code extension take rinc's pc through rio.json; a web playground is
  Rio's too.)
- Not now (the user, 2026-11-23, the recommendation): patterns from another song (copy and paste
  covers it; a live link only if a real game asks).
- The editor and native code: the check's room (formatted, now 60 KB) leaves the editor 1.6 KB free,
  and rio_jit, which puts an app's native loops in its free memory (needing ~8 KB to compile them),
  now does nothing for the editor: on the board, it all runs as bytecode (it had 26 KB free before).
  Measured (2026-11-02, a big file, a full draw): 4.3 ms with native code, 6.6 ms without, of a
  frame's 16.7 ms; moving the cursor, next to nothing either way. So the editor's well inside a frame
  as it is. If its room is wanted back later: a smaller check room (Rio's check tables sized closer to
  need), or freeing the 32 KB edit scratch (an in-place move: a memmove-like builtin, or a byte loop). Desktop and web have no
  JIT and nothing to reserve: native code only ever uses what an app leaves free, so an app that fits
  one fits all.

## Known bugs

- Ctrl-B after the console app runs an app hangs the board's USB serial.
- Desktop tests now and then fail under heavy parallel runs on Windows (`ctest -j 12`): `stash_first`
  twice, `projects` once, each passing alone and in reruns. Maybe a file still held just after rinc
  exits, so a test's clean start (`rm -rf` of its data folder) misses it.
