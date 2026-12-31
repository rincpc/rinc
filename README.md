# Rinc OS

Disclaimer: Claude Code produced almost every line of code so far.

An instant-on, PICO-8-flavored computer for making and playing little games, built on
[Rio](https://github.com/contextfreeinfo/rio). It runs on RP2350 boards (the Adafruit Fruit Jam
first), where it boots to its home screen and a console in an instant, and the same apps run on the desktop
and in the browser.

**[Play the demo apps](https://rincpc.com/demos.html)** in a browser, or read **[the docs](https://rincpc.com/docs/)**.

```rio
x := 0
update* :: proc()
  x += pc.btn(.right) - pc.btn(.left)       # the arrow keys move it
end
draw* :: proc()
  pc.cls(1)
  pc.rect({150 + x, 110}, {20, 20}, 8)
  pc.print("HELLO", {10, 10}, 7)
end
```

An app is a Rio program: its top-level code runs once, then Rinc calls `update` and `draw` 60 times a
second. It draws on a 320x240 screen of 256 colors, plays sound on 16 voices, and reads the keyboard and
a controller, all through the `pc` module. On the board, apps run straight from source, with simple
loops compiled to machine code as they load.

## Docs

- [Making apps](docs/apps/first-app.md): drawing, input, sound and apps, by example.
- [The Rinc platform](docs/spec/platform.md): exactly what any Rinc provides: the screen, input, sound,
  memory, and apps.
- [The guide](docs/guide/building.md): building and using this Rinc on the Fruit Jam, the desktop and the
  web.
- [Roadmap](ROADMAP.md): what's planned on the way to a Rinc 1.0 that stays put, and
  [what's done](DONE.md).

## Try it

```sh
git clone --recursive https://github.com/rincpc/rinc && cd rinc
cmake -S . -B build-desktop -DRINC_PLATFORM=desktop && cmake --build build-desktop --config Release
build-desktop/rinc apps/breakout.rio        # (build-desktop/Release/rinc.exe with MSVC)
```

Or download Rinc Studio (Rinc with Studio's apps for making games: studio/) from
[itch.io](https://rincpc.itch.io/studio) or the [releases](https://github.com/rincpc/rinc/releases). The
releases also have Rinc for your system (rinc, and runners/ beside it: each system's program for
exporting games, the web players, and the Fruit Jam's firmware and SD card files) and the Fruit Jam's
firmware alone. itch.io has tagged releases (v0.1.0, say), updated now and then; the
[nightly release](https://github.com/rincpc/rinc/releases/tag/nightly), rebuilt each night main changes, has the latest.

## Hardware

Rinc's own board and keyboard, designed in KiCad by scripts: [hardware/board](hardware/board) and
[hardware/keyboard](hardware/keyboard). [ORDERING.md](hardware/board/ORDERING.md) walks through ordering
assembled boards.

## Community

Questions, help, and games to share: [the Rinc Discord](https://discord.gg/nzR48p4gGj).

## License

Everything here is CC0 (public domain; see LICENSE), Rinc Studio included. Code from others keeps its own
license: see THIRD_PARTY.md. Rinc, Rinc PC and Rinc Studio are trademarks of Context Free LLC: TRADEMARKS.md
says how to use the names (freely, mostly).
