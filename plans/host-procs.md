# Fewer host procs: pc redesigned smaller

The user (2026-11-24): with host procs near rinc's cap, see how many `pc` can lose with some redesign.
Nothing here is decided; the user picks. All of it breaks apps, so it belongs before 1.0 (ROADMAP's
"Decide first").

## Where it stands

- `pc` declares 120 host procs (`src/core/pc.rio`), plus one of its own (`imageLoad`, imageRead's).
- Rinc's cap is `RINC_MAX_FFI` in `CMakeLists.txt` (and `tools/web.py`): 122 since the transforms (it
  was 120). Each slot is 16 bytes in each of rinc's two VMs (the app's and the console's nest), and the
  board's RAM is short: the transforms' first version overflowed it by 1,580 bytes.
- The cap is per VM, so registering some procs only for system apps doesn't help: a system app's VM
  still needs them all.
- The user's direction (2026-11-24): more optional parameters (a `how?`, as `Shape`, `Blit` and `Text`
  are) rather than more procs, as calls are added.

## Clear wins (about 26): smaller and simpler

| Group | Now | Redesigned | Saves |
|---|---|---|---|
| Storage | `saveRead`, `saveWrite`, `saveDelete`; `stashRead`, `stashWrite`, `stashReadAt`, `stashWriteAt`, `stashDelete`; `cacheRead`, `cacheWrite`, `cacheDelete`; `settingRead`, `settingWrite` | The file calls (`fileRead`, `fileWrite`, `fileReadAt`, `fileWriteAt`, `fileDelete`) on app-relative paths: `stash/key`, `save/name`, `cache/name` (apps already reach `/stash/rinc/clip` with them); settings likewise, or a path of their own | 11 to 13 |
| Pointer | `pointerAt`, `pointerX`, `pointerY`, `pointerDown`, `pointerShown`, `scroll` | One `pointerState()` giving a struct: where, the buttons down, shown, scrolled. `pointer(mode)` stays | 5 |
| App files | `appSource`, `appSave`, `appDelete`, `appCopy`, `appRename` | The file calls under `/apps/...`, the host dropping a changed app's compiled image as it does now. `appInstall` stays | 4 |
| App list | `apps`, `appName(i)`, `appInfo(i)` | One `apps(out)`: a line each, its name and its info | 2 |
| Help | `helps`, `helpRead`, `helpTopic`, `help` | `dir` and `fileRead` on help's folder. `help(topic)` stays | 2 |

Storage first, recommended: the largest cut, it makes reaching files one API, and it fits apps being
islands (paths relative to the app). Done (2026-11-28, the user choosing the colon): the app's own areas
by a word and a colon, `save:best`, `stash:view`, `cache:thumbs`, `settings:theme`, through the file calls
(rinc.c's rinc_area; docs/spec/apps.md#an-apps-own-files; tests/areas.py); the 13 procs gone, 108 left,
`RINC_MAX_FFI` 112 (from 122), 320 bytes of the board's RAM back. Not yet on the board (the system apps
installed again with the firmware: tools/install.py --system).

Pointer done too (2026-11-28): `pc.pointerState()` gives a `PointerState` (at, primary, secondary, middle,
shown, scrolled), the same all through a frame; scrolling is this frame's whole steps (taken as each frame
starts), no longer "since it was last asked", so asking twice can't lose them (Edit's completion list
marks the wheel used, so the text under it doesn't scroll too). `pointer(mode)` stays. 103 host procs
left, `RINC_MAX_FFI` 108.

App files done too (2026-11-28, the user: "plain paths", no host procs where a library does): an app's
source is a file, /apps/<name>/<name>.rio (reading finds a bundled app's), and Rinc's library appfiles
does apps and projects by name with what goes with them (source, save, remove: its compiled image and
the active setting too; copy as a project: its main file renamed, a project's dev folder aside, a bundled
app's source from the bundle; rename). Compiled images need no dropping to stay right (each is checked
against its source's hash), only to free their room. The desktop's export knows an app that writes apps
by its importing appfiles (tests/webplayer.py). 98 host procs left, `RINC_MAX_FFI` 102. The cost: an app
that imports appfiles keeps a few hundred bytes of its paths, and the code of the procs it calls: the
console, 7,608 bytes free before, 5,220 now. (It was 2,708 until Rio gave back the room of the procs it
drops: a program whose unused procs had big locals is compiled again with none for them, 2026-11-28.)

App list done (2026-11-28): `pc.apps(out)` adds a line each, a name, a tab and its description, as many
whole lines as fit (Home, the console's ls and Help read them); appName and appInfo gone. 96 host procs
left, `RINC_MAX_FFI` 100. Then (2026-11-28, the user) out of pc altogether: appfiles.list(out), in Rio, from
pc.dir's folders and each app's first line (home from settings:home); Home and Help use it, the console's
ls lists folders itself (appfiles.list's room didn't fit the console). 95 host procs left.

Help done (2026-11-28): help texts are an area, `help:name`, read with fileRead (an app's own first, then
storage's, else the bundle's; never written), and `dir("help:", out)` lists every name, "f name" a line.
Help is opened by calling it, `pc.call("help", "rio/spec/statements#if")`, the topic its args (Sys+H
calls it the same way, as Sys+O calls the log app); helps, helpRead, help and helpTopic gone. And the
console lost load and save (the user: Edit writes apps), so its 24 KB file buffer went, and its ls uses
appfiles.list again; a library is still tried there by typing its import. 91 host procs left (90 in pc,
and imageLoad). Next: the sound and synth setters.

Sound setters, on trial (2026-11-28, the user to judge): soundRate, soundVolume, soundPan, synthRate,
synthBend, synthEnvelope and synthSmooth as one call, `pc.soundSet(v, .volume, 0.5)`, its setting a
`SoundSetting` enum (rate, volume, pan, synthRate, bend, attack, release, smooth), its value a Float
(the envelope two settings, so each call one value; smooth more than 0 for on). soundLoop and soundSeek
stay: positions, Ints (a Float would want .toFloat() at their callers). 85 host procs left (84 in pc, and
imageLoad).

Merges done (2026-12-05, the user choosing): transformBy into transform(m, by?); stick and trigger as
sticks(player?), a pc.Sticks; appTimeReset into appTime(reset?); checkError into appError(path, message,
check?). 85 host procs, RINC_MAX_FFI 86. Tried and kept apart: screen and screenSize (one call giving
the size made every screen(.half) need `_ =`), the image flag calls (Paint needs the records, games the
bytes). Not done, by choice: triangle into polygon, curve into paths.

## Reasonable merges (about 9)

- `transformBy` into `transform(m, by?)`: 1.
- `triangle` into `polygon` (its fast path kept for three points): 1.
- `curve` into a path of one part: 1, only if its no-room path stays as fast.
- `stick` and `trigger` into one call giving a struct: 1.
- `screenSize` given back by `screen`: 1.
- `appError` and `checkError` as one, with a flag: 1.
- `imageFlags`, `imageSpriteFlags` and `imageFlag` as one: 2.
- `appTimeReset` into `appTime(reset?)`: 1.

## Debatable (about 9): the sound setters

- `soundRate`, `soundVolume`, `soundPan`, `soundLoop`, `soundSeek` as one change call taking a
  settings struct, with flags for which fields it sets: 4 to 5.
- `synthRate`, `synthBend`, `synthEnvelope`, `synthSmooth` likewise: about 3.
- The song's controls (`songStop`, `songPause`, `songLevers`): 1 or 2.

As fast, but harder to discover than a call each.

## Probably not

- The Rio tools (`rioStart`, `rioEval`, `rioFrame`, `rioType`, `rioError`, `rioLog`, `rioIndent`,
  `checkRio`, `completeRio`, `formatRio`, `moduleSource`: 11): only Edit and the console use them, but
  the cap is per VM, so a system app's still needs them all.
- `fromHex`, as plain Rio: 1, if its speed doesn't matter.

## In all

About 40 of 121 could go, leaving about 80: room for what's coming (gradients, clip, colour tables,
the UI library's needs) without raising the cap, and RAM back on the board.

## Notes for doing it

- A struct given back (the pointer's state) costs no more than one Int: one call, not several; and a
  struct can gain fields at its end later without breaking an app (Rio's host spec says so).
- Each change: pc.rio, pc_host.h made again (`rinc -H src/core/pc_host.h src/core/pc.rio`), rinc.c's
  registrations, the system and studio apps and the demos that call the old procs, docs/spec, and tests
  (the old behaviour through the new call).
- Lower `RINC_MAX_FFI` afterwards to what's used plus a little room, for the board's RAM.
