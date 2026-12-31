# Releasing Rinc Studio

Rinc Studio is one program to download and run: Rinc with the system apps and Studio's apps in it, its docs
and the tutorials as help. It starts at Home and keeps its files where Rinc does. It lives in Rinc's repo
(studio/, since 2026-12-31), CC0 like the rest.

## How it's made

`studio/tools/export.py` makes it with Rinc's own `-export` (Rinc's docs/guide/desktop.md, exported games):
the same bundling any game uses, with many apps instead of one. Locally, from Rinc's checkout:

```
python studio/tools/export.py --rinc build-desktop/Release/rinc.exe --out dist/rinc-studio
```

`--runner` makes it for another system, from that system's rinc (a Rinc release's download). Anyone can
make their own set the same way: other apps, another home.

## Automatically

Rinc's `.github/workflows/ci.yml` (its studio job) builds it for Windows (x86-64), macOS (Apple silicon),
Linux (x86-64) and Linux arm64 (64-bit Raspberry Pi OS, on a Pi 4 or 5), from the same run's Rinc
downloads, and its release job publishes them with Rinc's own: the "nightly" prerelease, or a tag's
release.

## itch.io

The page is https://rincpc.itch.io/studio. Each system goes to its own channel (`windows`, `mac`, `linux`,
`linux-arm64`); the itch app installs and updates it.

- By hand: `python tools/studio-fetch.py` (or `--tag nightly`, or `--tag v0.1.0`) gets a release's Studio
  downloads into `itch/`, a folder a channel, and prints the butler commands. Run it from macOS, Linux or
  WSL for the Mac and Linux channels (Windows loses their executable bits and links).
- Automatically: in Rinc's repository settings (Secrets and variables, Actions), a secret `BUTLER_API_KEY`
  (itch.io/user/settings/api-keys) and a variable `ITCH_GAME` = `rincpc/studio`. With both, each release
  run pushes to itch too; without them it only skips itch.

The page itself (its text, cover, screenshots and settings) is set by hand on itch: `itch/README.md` has
it all.

## Known rough edges

- macOS: the program isn't notarized (Apple's developer program), so the first launch needs right-click,
  Open (or System Settings, Privacy & Security, Open Anyway).
- Linux: unpack keeping the file executable (`tar xzf`); itch's app does.
