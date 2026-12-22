"""The site's pixels sharp (site/sharp.js, on the front page, the demos page and in the tutorials book), run
in node with a page as each window and screen has it: each of a picture's pixels a whole number of the
screen's own (device pixels: CSS pixels times devicePixelRatio). The front page's grid of shots two across
at as many each as fit (the grid past the text's column, up to 1100 CSS pixels, its left edge on a device
pixel, centered), one across in a narrow window; the logo the whole number nearest its size; a tutorial's
picture up to twice its size, never past its column; a window too small for one each, the page's own size.
Real browsers checked by hand (headless Chrome's shots at 1, 1.25, 1.5 and 2: each run of a checkerboard
the same length). Without node, skipped.

  python sharp.py   (moved from Studio with the site, 2026-12-22)"""
import os, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
node = shutil.which('node')
if not node: print('no node: skipped'); sys.exit(77) # (ctest: skipped)
script = os.path.join(here, '..', 'site', 'sharp.js')
runner = r"""
const vm = require("node:vm"), fs = require("node:fs");
const [file, cases] = [process.argv[1], JSON.parse(process.argv[2])];
const out = [];
for (const c of cases) {
  const img = (w, h, css, column) => {
    const i = { naturalWidth: w, naturalHeight: h, complete: true, style: {}, addEventListener: () => {}, parentElement: { clientWidth: column } };
    i.removeAttribute = () => { i.style = {}; };
    i.getBoundingClientRect = () => ({ width: i.style.width ? parseFloat(i.style.width) : css });
    return i;
  };
  const shots = c.book ? [] : [img(320, 240, 408, 408), img(320, 240, 408, 408)];
  const root = { style: {} }, text = () => parseFloat(root.style.fontSize) || 17;
  const mainLeft = () => { const s = text() / 17, main = Math.min(c.w, 880 * s); return (c.w - main) / 2 + 20 * s; }; // (the page's column: 880 at most, 20 padding, at 17 px text: more as it grows)
  const grid = { style: {}, querySelector: () => shots[0], querySelectorAll: () => shots, getBoundingClientRect: () => ({ left: mainLeft() + (parseFloat(grid.style.marginLeft) || 0) }) };
  grid.removeAttribute = () => { grid.style = {}; };
  const logo = img(64, 64, 64, 400), picture = img(160, 120, 160, c.column || 750);
  const doc = {
    readyState: "complete",
    querySelector: s => (c.book && s.includes(".content main") ? {} : null),
    querySelectorAll: s => s === ".grid" ? (c.book ? [] : [grid]) : s === "img" ? [...shots, logo, picture] : s.includes(".content main") ? [picture] : s === "img.sharp" ? [logo] : [],
    addEventListener: () => {},
    documentElement: root,
  };
  const ctx = { document: doc, devicePixelRatio: c.d, innerWidth: c.w, innerHeight: 900, addEventListener: () => {}, matchMedia: () => ({ addEventListener: () => {} }), Math };
  vm.runInNewContext(fs.readFileSync(file, "utf8"), ctx);
  const dev = v => v === undefined ? "-" : Math.round(parseFloat(v) * c.d * 1000) / 1000;
  if (c.book) out.push(`book ${c.w} ${c.d} ${c.column || 750}: picture ${dev(picture.style.width)}x${dev(picture.style.height)}`);
  else out.push(`site ${c.w} ${c.d}: grid ${grid.style.gridTemplateColumns || "-"} shot ${dev(shots[0].style.width)}x${dev(shots[0].style.height)} left ${dev(mainLeft() + (parseFloat(grid.style.marginLeft) || 0))} of ${dev(c.w)}, logo ${dev(logo.style.width)}, text ${dev(text())} column ${dev(880 * text() / 17 - 40 * text() / 17)}`);
}
console.log(out.join("\n"));
"""
cases = [dict(w=1920, d=1), dict(w=1536, d=1.25), dict(w=1280, d=1), dict(w=2560, d=1), dict(w=2560, d=1.5), dict(w=1280, d=1.5), dict(w=1280, d=2), dict(w=560, d=2), dict(w=300, d=1),
         dict(book=1, w=1536, d=1.25), dict(book=1, w=1920, d=1), dict(book=1, w=1280, d=1.5), dict(book=1, w=400, d=1, column=200), dict(book=1, w=400, d=1, column=150)]
import json
r = subprocess.run([node, '-e', runner, script, json.dumps(cases)], capture_output=True, text=True, timeout=60)
want = [ # (sizes in device pixels: a shot 320 by 240, its grid's left edge and the window; the logo 64 (the mock's fixed); the
        # text and its column, as wide as the grid of shots where that's more than 17 px text gives; a tutorial's picture 160 by 120)
  'site 1920 1: grid repeat(2, 640px) shot 640x480 left 308 of 1920, logo 64, text 26.391 column 1304.047',      # (a 1920 screen at 100%: twice, the text to match)
  'site 1536 1.25: grid repeat(2, 512px) shot 640x480 left 305 of 1920, logo 64, text 26.513 column 1310.047',   # (the same screen at Windows' 125%: the same)
  'site 1280 1: grid repeat(2, 320px) shot 320x240 left 308 of 1280, logo 64, text 17 column 840',                # (a small screen: once, the text as it was)
  'site 2560 1: grid repeat(2, 640px) shot 640x480 left 628 of 2560, logo 64, text 26.391 column 1304.047',      # (1400 at most: not three times)
  'site 2560 1.5: grid repeat(2, 640px) shot 960x720 left 942 of 3840, logo 128, text 39.587 column 1956.07',    # (4K at 150%)
  'site 1280 1.5: grid repeat(2, 426.6666666666667px) shot 640x480 left 302 of 1920, logo 128, text 26.634 column 1316.047',
  'site 1280 2: grid repeat(2, 480px) shot 960x720 left 296 of 2560, logo 128, text 39.83 column 1968.07',        # (a Mac's 2x: three times)
  'site 560 2: grid repeat(1, 480px) shot 960x720 left 80 of 1120, logo 128, text 34 column 1680',               # (narrow: one across, the text as it was)
  'site 300 1: grid - shot -x- left 20 of 300, logo 64, text 17 column 840',                                      # (too small for one each: as the page has it)
  'book 1536 1.25 750: picture 480x360',                                                  # (twice its size the nearest: 2.5, 3)
  'book 1920 1 750: picture 320x240',
  'book 1280 1.5 750: picture 480x360',
  'book 400 1 200: picture 160x120',                                                       # (a narrow column: once)
  'book 400 1 150: picture -x-']                                                           # (narrower than it: the page's own)
got = r.stdout.strip().split('\n')
if got != want or r.returncode:
  sys.exit('FAIL:\n wanted %s\n got    %s\n%s' % ('\n        '.join(want), '\n        '.join(got), r.stderr))
print("all %d of the site's sharp pixel cases came through" % len(want))
