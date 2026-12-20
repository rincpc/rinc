"""python colorlist.py path/to/rinc work-folder: pc.colorList, colour 0 in a list of colours. What the app
draws in colour 0 is shown in the list's colours, spread down the screen's 240 rows and blended between (one:
all of it; 240: one a row), or from one point to another, at any angle (the app's pixels, zoomed or not:
before and past them, the first and last); its other colours stay the palette's; none given: colour 0 again.
The list is kept, not copied (static: a local's won't compile), so a change to it shows without calling
again. Print Screen saves such a screen as shown: in true colour (RGB), since the palette can't hold the
list. docs/spec/screen.md"""
import os, shutil, struct, subprocess, sys, zlib

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)

def check(ok, why):
  if not ok: sys.exit('FAIL: ' + why)
def run(top, body, shot=False): # (the app made and run: its folder, its name and how it went)
  os.makedirs(work, exist_ok=True)
  name = 'app%d' % len(os.listdir(work)); app = os.path.join(work, name)
  os.makedirs(app)
  with open(os.path.join(app, name + '.rio'), 'w') as f:
    f.write(''.join(l + '\n' for l in top) + 'draw* :: proc()\n' + ''.join('  ' + l + '\n' for l in body) + 'end\n')
  args = [rinc, app + '/', '-data', os.path.join(app, 'data'), '-frames', '10', '-o', os.path.join(app, 'out.ppm')] + (['-type', '\\x1b[57361u'] if shot else [])
  return app, name, subprocess.run(args, capture_output=True, text=True, timeout=60)
def shown(top, body, shot=False): # (the screen as shown, rows of (r, g, b): rinc -o's, or Print Screen's PNG)
  app, name, r = run(top, body, shot)
  out = os.path.join(app, 'out.ppm')
  if r.returncode: sys.exit('FAIL: the app ran: %s' % (r.stdout + r.stderr))
  if not shot:
    d = open(out, 'rb').read().split(b'\n', 1)[1] # (P6 320 240 255, then the pixels)
    return [[tuple(d[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]) for x in range(320)] for y in range(240)]
  b, at, c = open(os.path.join(app, 'data', 'shots', name + '-1.png'), 'rb').read(), 8, {}
  while at < len(b):
    n, t = struct.unpack('>I4s', b[at:at + 8]); c[t] = c.get(t, b'') + b[at + 8:at + 8 + n]; at += 12 + n
  w, h, depth, kind = struct.unpack('>IIBB', c[b'IHDR'][:10])
  check((w, h, depth, kind) == (320, 240, 8, 2), 'Print Screen with a list: true colour, 320 by 240: %r' % ((w, h, depth, kind),))
  raw = zlib.decompress(c[b'IDAT'])
  return [[tuple(raw[y * 961 + 1 + x * 3:y * 961 + 4 + x * 3]) for x in range(320)] for y in range(240)]
def near(a, b): return max(abs(p - q) for p, q in zip(a, b)) <= 8 # (RGB565's steps, as each platform widens them)

TWO = ['two := [2]Int{0xFF0000, 0x0000FF}']
plain = shown([], ['pc.cls(0)', 'pc.rect({10, 20}, {30, 40}, 7)'])
two = shown(TWO, ['pc.colorList(two[])', 'pc.cls(0)', 'pc.rect({10, 20}, {30, 40}, 7)'])
check(near(two[0][100], (255, 0, 0)) and near(two[239][100], (0, 0, 255)), 'two colours: the first at the top, the last at the bottom: %r, %r' % (two[0][100], two[239][100]))
check(near(two[120][100], (127, 0, 127)), 'two colours: blended between, halfway down: %r' % (two[120][100],))
check(two[30][20] == plain[30][20] and two[30][20] != two[30][100], 'colour 7 drawn: the palette\'s, not the list\'s: %r' % (two[30][20],))
one = shown(['one := [1]Int{0x00FF00}'], ['pc.colorList(one[])', 'pc.cls(0)'])
check(all(near(one[y][5], (0, 255, 0)) for y in (0, 120, 239)), 'one colour: all of it')
each = shown(['each: [240]Int'], ['for y in 0..<240', '  each[y] = (y % 2) * 0xFFFFFF', 'end', 'pc.colorList(each[])', 'pc.cls(0)'])
check(near(each[0][5], (0, 0, 0)) and near(each[1][5], (255, 255, 255)) and near(each[238][5], (0, 0, 0)) and near(each[239][5], (255, 255, 255)),
      '240 colours: one a row, not blended')
kept = shown(['kept := [1]Int{0x00FF00}', 'given := false'], ['if not given', '  pc.colorList(kept[])', '  given = true', 'end', 'kept[0] = 0xFFFF00', 'pc.cls(0)'])
check(near(kept[120][5], (255, 255, 0)), 'the list kept, not copied: a change to it shows, not called again: %r' % (kept[120][5],))
gone = shown(['one := [1]Int{0x00FF00}'], ['pc.colorList(one[])', 'pc.colorList(one[0..<0])', 'pc.cls(0)'])
check(gone[120][5] == plain[120][5], 'none given: colour 0 again: %r' % (gone[120][5],))
saved = shown(TWO, ['pc.colorList(two[])', 'pc.cls(0)', 'pc.rect({10, 20}, {30, 40}, 7)'], True)
check(all(near(saved[y][x], two[y][x]) for y in (0, 30, 120, 239) for x in (5, 20, 100)), 'Print Screen: the screen as shown, list and all')

# at an angle, from one point to another: the first colour at from and before, the last at to and past
across = shown(TWO, ['pc.colorList(two[], {0, 0}, {319, 0})', 'pc.cls(0)'])
check(all(near(across[y][0], (255, 0, 0)) and near(across[y][319], (0, 0, 255)) for y in (0, 120, 239)), 'across: the first at the left, the last at the right')
check(near(across[60][160], (127, 0, 127)) and across[0][160] == across[239][160], 'across: blended between, the same down a column: %r' % (across[60][160],))
inside = shown(TWO, ['pc.colorList(two[], {100.0, 0.0}, {200.0, 0.0})', 'pc.cls(0)'])
check(near(inside[9][50], (255, 0, 0)) and near(inside[9][250], (0, 0, 255)) and near(inside[9][150], (127, 0, 127)), 'before from: the first; past to: the last')
slant = shown(TWO, ['pc.colorList(two[], {0, 0}, {319, 239})', 'pc.cls(0)'])
def along(x, y): return (x * 319 + y * 239) / (319 * 319 + 239 * 239) # (how far along, 0 to 1)
check(all(near(slant[y][x], (round(255 * (1 - along(x, y))), 0, round(255 * along(x, y)))) for x, y in ((0, 0), (319, 239), (300, 10), (20, 200), (160, 120))),
      'slanting: each pixel blended as far along as it is: %r' % ([slant[y][x] for x, y in ((300, 10), (20, 200))],))
half = shown(TWO, ['pc.screen(.half)', 'pc.colorList(two[], {0, 0}, {159, 0})', 'pc.cls(0)'])
check(near(half[100][0], (255, 0, 0)) and near(half[100][319], (0, 0, 255)) and near(half[100][160], (127, 0, 127)), 'half the screen: the app\'s pixels, shown twice as big')
many = shown(['many: [20000]Int'], ['for i in 0..<20000', '  many[i] = 0xFF0000', 'end', 'for i in 16384..<20000', '  many[i] = 0x0000FF', 'end', 'pc.colorList(many[], {0, 0}, {319, 0})', 'pc.cls(0)'])
check(near(many[5][319], (255, 0, 0)), 'up to 16384 colours: those past them unused: %r' % (many[5][319],))
check(near(shown(TWO, ['pc.colorList(two[], {50, 50}, {50, 50})', 'pc.cls(0)'])[239][9], (0, 0, 255)), 'from and to the same: down the screen')
turned = shown(TWO, ['pc.colorList(two[], {0, 0}, {319, 239})', 'pc.cls(0)', 'pc.rect({10, 20}, {30, 40}, 7)'], True)
check(all(near(turned[y][x], slant[y][x]) for y in (0, 30, 120, 239) for x in (5, 100, 300)) and turned[30][20] != turned[30][100], 'Print Screen at an angle: as shown')
# kept, not copied: static, so a local's list won't compile
_, _, local = run([], ['mine: [2]Int', 'pc.colorList(mine[])'])
check(local.returncode and 'static parameter' in local.stdout + local.stderr, 'a local\'s list: a compile error, not garbage: %s' % (local.stdout + local.stderr))
print('colour lists came through')
