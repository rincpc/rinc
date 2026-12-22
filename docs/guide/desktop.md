# The desktop

```sh
cmake -S . -B build-desktop -DRINC_PLATFORM=desktop   # fetches and builds SDL3 the first time
cmake --build build-desktop --config Release
```

The result is one program, with SDL3 (and, with MSVC, the C runtime) linked in. `-DRINC_SDL=OFF` builds
it without a window, and a build carries its tools after it (below). A release is a download a system,
zipped on Windows and a `.tar.gz` on macOS (Apple silicon) and Linux (x86-64, and arm64 for a Raspberry
Pi 4 or 5 with 64-bit Raspberry Pi OS): that system's rinc, and beside it `runners/`, everything it
makes things for (the zip has them at its top, as Windows unzips into a folder already):

```
rinc-v0.1.0-linux-x86_64/
  rinc
  runners/
    windows-x86_64/rinc.exe  macos-arm64/rinc  linux-x86_64/rinc  linux-arm64/rinc   (-export -for)
    web/rinc.wasm.gz  web/rinc-full.wasm.gz      the web players (-web)
    boards/rinc-fruitjam.uf2                     the Fruit Jam's firmware (Setup; or drop it on its drive)
    boards/rinc-card.zip                         its SD card's files (Setup)
```

On macOS, rinc is an app, `Rinc.app`, so Finder opens it without a terminal, and its `runners/` are inside
it (`Rinc.app/Contents/Resources/runners`: a downloaded app opened where it was unpacked runs from a copy of
the app alone). Beside it, `rinc` and `runners` are links into it: `./rinc` for the command line, and the
runners to see. Full screen there is Ctrl+Cmd+F (or the window's green button), as F11 is the desktop's.

rinc finds `runners/` beside its real file (a link to it followed), or wherever `-runners folder` says.
Moved away from it alone, rinc still runs apps and exports for its own system, and says where it looked
for the rest.
`rinc -help` and `rinc -license` say the rest.

```
rinc app.rio                      play, in a window (closing it quits); it's home until then
rinc game/   (or rinc ., in it)   an app of a folder: game/game.rio, with its other files (include, import)
rinc                              home (or the app the home setting names), in a window; with nothing
                                  installed, a window that says so and takes a bundle dropped on it
rinc -app chord                   an app from storage, by name, home for this session too
rinc -install apps.zip game/      apps into storage: a bundle of them (a release's rinc-system-apps.zip),
                                  an app's folder (all of it, but its dev/ folder), or app.rio
  -data folder                    with any of these: storage in this folder instead
rinc -repl                        Rio typed in the terminal, a line at a time
rinc app.rio -m                   how near the app comes to its limits (see memory)
rinc -app maps -m                 the same for an installed app (an app fits the same on every Rinc: the
                                  board's console says it too, with memory)
rinc app.rio -frames 120          no window: run 120 frames (A held for the first 3, unless -type), as
                                  fast as they go, pc.appTime() the frames' (60 a second), as the sound is
  -board                          and as the board would run them (below): a frame its board time spans
  -nojit                          and count no code as compiled by the board's JIT (as on a Rinc without)
  -meter counts.txt               and write what's counted, at each pc.appTime and each frame's end
                                  (tools/boardspeed.py, tools/boardframe.py)
rinc app.rio -turbo               in a window as fast as this computer goes, not the board
rinc app.rio -play                with board speed as a player gets it (below): 20% slack
  -o screen.ppm                   then save the screen
  -wav sound.wav                  and the sound those frames made
  -type 'x := 1\nlog(x)\n'        and type this, as fast as the app takes it (\n Enter, \e Esc, \t Tab,
                                  \xHH a byte as a terminal sends it: \x13 Ctrl+S, \x1b[1;5C Ctrl+right)
  -drop apps.zip                  and first, as if it were dropped on the window
  -stick things.zip               and that zip (or folder) plugged in as the stick (/stick)
  -downloads folder               where the stick goes, downloaded (else the Downloads folder)
  -hold 'a 10-40, right 20-30'    and hold buttons, as a controller would, in those frames (counted from
                                  0): left right up down a b x y lb rb ls rs start back, and the
                                  sticks pushed: lsleft lsright lsup lsdown rsleft rsright rsup rsdown
rinc app.rio -i app.rioi          compile to an image, and list the host procs its code calls
rinc a.rio b.rio -export game     a program to hand out (game.exe on Windows): rinc with the apps in it
  -home a                         the one it starts at (by default the only one, or one named home)
  -name folder                    its storage folder's name (by default its home app's)
  -docs rinc=docs                 help texts for the help app: the folder's .md files, as rinc/... (repeatable)
  -files apps/rinc=system/rinc    other files: all of the folder, as apps/rinc/... (under apps/, help/ or
                                  lib/; repeatable), such as the themes
  -for system                     for a system, from runners/: windows, macos, linux-x86_64 or
                                  linux-arm64 (a name's start will do, if it fits just one)
  -runners folder                 the runners there, instead of beside rinc
  -tools                          the tools kept (the web players, the board's files): a program that
                                  makes pages and sets up boards, as Studio
  -runner path/to/rinc            a copy of that rinc instead, such as another system's
  -turbo                          it plays as fast as the computer goes, not the board (below)
rinc a.rio b.rio -web game.html   a page that plays them (see the web); -turbo too
rinc -setup-board                 Rinc onto a Fruit Jam: its firmware, then its card's files (see the
                                  Fruit Jam's guide); flash or files for one of them, -to E: for a card
                                  in a reader here
rinc -help                        all this; and rinc -license, the licenses of what's in it
```

## Board speed

An app in a window (and in a web page) runs no faster than on the Fruit Jam: what it does is counted
(each Rio instruction, apart those the board's JIT would compile, and each drawing and file call with
its pixels or bytes), each frame takes as many 60ths of a second as the board would need, and the ones
past its first are skipped, as the board would still be busy. pc.appTime() reads that board clock, so an
app timing itself sees the board's numbers. So a game made on a computer isn't a surprise on the
board. Drawing is charged by the path the board's code takes (a gradient's kind, shade, a picture
drawn turned through the RP2350's interpolator or not, a shape's rows and edges). It's within about 13%
on Rinc's own tests of each cost and within 15 to 20% on apps (Paint, falling sand), so a frame kept
under about 10 ms of board time (Sys+M) plays smoothly everywhere, with room for the model's misses.
`-turbo` turns it off, an exported game's too (`game.exe -turbo`), and so does the `turbo` setting (`on`,
in `/settings/turbo`: see settings), on the desktop and the web, from the next app started. A game
exported with `-turbo` (`-export game -turbo`, or `-web game.html -turbo`) carries the setting, so it
plays as fast as the computer goes with nothing given: for a game made for a computer, or one over the
board's budget. It's a default: a player's own setting wins. That's as
a developer sees it; an exported game and a web page play with slack, a frame skipped only once the
board's time passes 120% of a 60th of a second, so a game that just keeps up on the board isn't the one
that stutters on a computer (`-play` shows it so). Sys+M shows each frame's board time either way. What each thing costs is measured on the board by
`tools/boardspeed.py` (plans/board-speed.md), into src/core/boardcost.h; `rinc app.rio -frames 300
-board` ends with what the board's `frame` would say, and `tools/boardframe.py` says where a frame's
time went.


In a window, the arrows and V, C, X and Z are the buttons (in a game: in a pointer app, such as home,
the letters type, and a controller's A and B are Enter and Esc), any controller SDL knows is player 1 (Xbox,
PlayStation, Switch and more), and Esc is the app's. The system key is Ctrl and Shift tapped together
(the operating system keeps the Windows key), or a controller's guide button; with Esc (or Back) it goes
home. F11, or the system key with Enter, fills the display, and keeps the mouse on it until it's a
window again (or another window gets the focus: Alt+Tab, Cmd+Tab).

Dropping a `.zip` on the window plugs it in as the stick: its files at `/stick`, where Files shows them
(at `/`, beside Rinc's own folders), and copying an app's folder from there to `/apps` installs it. The stick can be
written to as well (in memory: copy things onto it), and the command list (Sys+P) has "The stick:
download it, as a zip", which writes it to the Downloads folder (`-downloads folder`: there), and "The
stick: a new, empty one". A second zip dropped replaces the first (what was written to it goes, unless
downloaded). On a Rinc with nothing installed yet (no home), a dropped zip is
installed instead, as `rinc -install` does, and then it goes home: a release's `rinc-system-apps.zip`
is how a Rinc starts. A folder dropped is the stick too, the folder itself (what's written to the stick
is written there, as it's made: nothing to download), unless it's an app's (its `name.rio` in it): that's
installed, as before. `rinc -stick things.zip` (or a folder) plugs one in from the start (plans/drives.md: a thumb drive on the board, and a stick you can write to, later). On Windows, a double-clicked `rinc.exe` closes the console Windows opens for it,
so there's only the window; started in a terminal, it prints there as usual.

## Storage

The desktop rinc carries no apps of its own, so the program stays small. Its storage is a folder in your
user data folder, laid out as on the Fruit Jam's SD card (`apps/name/name.rio`, and each app's
`save/name`):

| | |
|---|---|
| Windows | `%APPDATA%\rinc` |
| macOS | `~/Library/Application Support/rinc` |
| Linux and others | `$XDG_DATA_HOME/rinc`, or `~/.local/share/rinc` |

`rinc -install rinc-system-apps.zip` gets the same setup as the Fruit Jam: home, the console and the
rest of the standard apps, and the help texts, from the zip a [release](https://github.com/rincpc/rinc/releases)
carries (`rinc-demo-apps.zip` has the demos). A bundle's apps replace those of the same names; projects
and saves stay. `rinc -install mygame/` copies an app of your own in (all of its folder, but its `dev/`
folder: its tests, notes), as does `rinc -install mygame.rio`. Rinc itself never goes on the network.
Apps only see their Rinc's folder, never the rest of the computer.

`ctest --test-dir build-desktop -C Release` runs every app headless, checks that an exported game draws
exactly what rinc does, runs home, the console and the editor (typing at them), checks `pc.rio`, and runs the examples
in these docs.

An app's parts can be tested without running the app: see [an app's tests](../spec/apps.md#an-apps-tests).
`rinc mygame/dev/test.rio -frames 1` runs them from the folder (the app's other files from `mygame/`),
and `rinc -app mygame+/dev/test` a project's from storage, as every Rinc does. On the Fruit Jam, `uv run tools/send.py mygame --test` sends the app and its tests,
then runs them and prints what they say.

## Exported games

`-export` writes a copy of rinc with a bundle of the apps after it (see
[bundles](../spec/apps.md#bundles)): each app compiled to an image. Started without an app, rinc looks
for a bundle at its own end, and starts its home app, in a window, or headless with `-frames`. An
exported game keeps its save files in a storage folder of its own name (`-name`), not Rinc's. With
`-for`, one machine makes games for every system: `rinc game.rio -export game -for linux-arm64` takes the
release's slim runner for a 64-bit Raspberry Pi (on Linux and macOS, `chmod +x` a game made elsewhere).
`-runner` names any rinc file instead.
