# Building

This guide is about the Rinc in this repository: the Fruit Jam firmware, the desktop program and the
web player, all from one C core. What any Rinc provides is in [the platform](../spec/platform.md).

```sh
git clone --recursive https://github.com/rincpc/rinc     # (or: git submodule update --init)
```

- **The Fruit Jam:** the Pico SDK and an ARM GCC, then
  `cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk && cmake --build build`. See
  [the Fruit Jam](fruit-jam.md).
- **The desktop:** `cmake -S . -B build-desktop -DRINC_PLATFORM=desktop && cmake --build build-desktop
  --config Release`. See [the desktop](desktop.md).
- **The web:** `python tools/web.py --wasm=rinc.wasm --wasm-full=rinc-full.wasm`, with zig. See
  [the web](web.md).

Prebuilt downloads (each system's rinc, with runners/ beside it: the other systems' programs, the web
players and the Fruit Jam's files), the firmware and Rinc Studio (studio/RELEASING.md) are in the
[nightly release](https://github.com/rincpc/rinc/releases/tag/nightly).

## Source layout

```
lib/rio/           Rio, as a git submodule
lib/Pico-PIO-USB/  USB host over PIO, for keyboards on the Fruit Jam
lib/fatfs/         FatFs, the SD card's filesystem (vendored)
src/core/          shared by every platform: the screen, palette, font and console, host procs
                   (rinc.c, audio.c), bundles, the terminal REPL, and pc.rio (the host procs,
                   written out in Rio: its parts in pc/, a section each, included) with
                   pc_host.h, its C (rinc -H src/core/pc_host.h src/core/pc.rio, after changing
                   a part: its source, joined, structs and sigs)
src/rp2350/        the Fruit Jam: HDMI out (video.c), USB keyboards (keyboard.c) and controllers
                   (gamepad.c), sound (audio.c), the SD card (sd.c), the main loop
src/desktop/       a window (SDL3, built in) or headless
src/web/           wasm for a web page, and the page around it (page.html)
system/            the built-in apps, ordinary apps: home, console, edit, files, help, log and the rest
apps/              demo apps
library/           Rio libraries for apps (ui and more), built into rinc
studio/            Rinc Studio: Paint, Maps, Sound, Songs, Ramps, Snippet, its tests and release tools
tutorials/         the tutorials (Gem Hunt, Mountain King, Star Run), Studio's Help and the site's book
site/              rincpc.com's front page and demos page (tools/site.py makes the site)
hardware/          the Rinc board (board/, with ORDERING.md) and keyboard (keyboard/), in KiCad by scripts
tests/             pc.c: pc_host.h is pc.rio's, and pc.rio matches what Rinc registers
tools/             font.py (the font table), web.py (the web players' wasm), send.py (an app to
                   the board), install.py (Rinc's apps and docs onto the board's SD card),
                   embed.cmake (the web players, built into the desktop rinc), bundle.cmake (a
                   firmware's own apps, if any), adpcm.py (sound into IMA ADPCM)
docs/              these docs: SUMMARY.md sets the order; mdbook builds them as a site
```
