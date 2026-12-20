"""python websharp.py path/to/rinc work-folder: a web page's (rinc -web) pixels sharp, run in node
(websharp.mjs) as each window and screen has it: each of Rinc's pixels a whole number of the screen's own
(device pixels, CSS pixels times devicePixelRatio: 1.25 and 1.5 as laptops have them), as many as fit,
the canvas on whole device pixels, centered; a window too small for one each, shrunk to fit; again when
the window moves to a screen of another scale. Without node, skipped (77)."""
import os, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
node = shutil.which('node')
if not node: print('no node: skipped'); sys.exit(77)
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
app, page = os.path.join(work, 'sharp.rio'), os.path.join(work, 'sharp.html')
open(app, 'w', newline='\n').write('draw* :: proc()\n  pc.cls(1)\nend\n')
r = subprocess.run([rinc, app, '-web', page], capture_output=True, text=True)
if r.returncode: sys.exit('FAIL: rinc -web: ' + r.stdout + r.stderr)
r = subprocess.run([node, os.path.join(here, 'websharp.mjs'), page], capture_output=True, text=True, timeout=60)
want = [ # (window w, h in CSS pixels, its scale: the canvas, in device pixels: width, height, left, top)
  '1920 1080 1 resized: 1280 960 320 60',         # (4 each: 4.5 would fit, unevenly)
  '1536 864 1.25 resized: 1280 960 320 60',       # (a 1920 by 1080 laptop at 125%: the same 4)
  '1280 720 1.5 resized: 1280 960 320 60',        # (at 150%)
  '1280 800 2 resized: 1920 1440 320 80',         # (2560 by 1600: 6 each, 7 down would be 1680)
  '800 600 1 resized: 640 480 80 60',
  '300 200 1 resized: 266.667 200 16 0',          # (too small for one each: shrunk to fit)
  '1280 720 1.5 rescaled from (resolution: 1dppx): 1280 960 320 60']
got = r.stdout.split('\n')[:len(want)]
if got != want or r.returncode:
  sys.exit('FAIL:\n wanted %s\n got    %s\n%s' % ('\n        '.join(want), '\n        '.join(got), r.stderr))
print('web pixels sharp came through')
