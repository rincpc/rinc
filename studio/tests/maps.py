"""Maps' keys, each case typed into a fresh Maps, checked in the map and state it stashes (3 seconds after
a change: so 250 frames); then map files opened (as Files would: "open /its/path"), drawn from their
sheets, saved; and where Files starts, for open and save.

  uv run studio/tests/maps.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)

The state (parts/files.rio, remember) is numbers: the cursor, the view, the layer, where the arrows work,
the grid, the others shown, changed, calling, then each layer's tile picked. A case checks a cell as
(x, y) (in the layer worked on) or (layer, x, y): its tile, EMPTY for none; ('size', layer) and
('offset', layer); 'layers'; TILE: the tile picked in the layer worked on."""
import os, shutil, struct, subprocess, sys, tempfile, zlib

here = os.path.dirname(os.path.abspath(__file__))
maps = os.path.join(here, '..', 'maps')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')

RIGHT, DOWN, LEFT, UP, DELETE = '\\x1b[C', '\\x1b[B', '\\x1b[D', '\\x1b[A', '\\x1b[3~'
ALT_RIGHT, ALT_SHIFT_DOWN, ALT_LEFT, SHIFT_RIGHT = '\\x1b[1;3C', '\\x1b[1;4B', '\\x1b[1;3D', '\\x1b[1;2C'
CTRL_SHIFT_RIGHT = '\\x1b[1;6C' # (the layer a pixel right)
PAGE_UP, CTRL_L = '\\x1b[5~', '\\x0c'
CTRL_N, F2, ALT_UP, ALT_DOWN, ESC_ = '\\x0e', '\\x1b[12~', '\\x1b[1;3A', '\\x1b[1;3B', '\\e'
ADD = CTRL_L + CTRL_N + ESC_ # (the layers' list: a new tiles layer after the one worked on, and back)
BS = '\\x08'
UNDO, REDO, LIST = '\\x1a', '\\x19', '\\sp'
CX, CY, VX, VY, LAYER, AREA, GRID, OTHERS, CHANGED = range(9)
TILE = 'tile'
EMPTY = 65535 # (tiles as Maps keeps them: column + row * 256, packed; none, 65535)

library = os.path.join(here, '..', '..', 'library')
def withLibrary(data): # (rinc's library, as every Rinc has it: /lib/maps.rio)
  os.makedirs(os.path.join(data, 'lib'), exist_ok=True)
  shutil.copy(os.path.join(library, 'maps.rio'), os.path.join(data, 'lib'))
def run(data, typed, frames=250, app=None, hold=None):
  withLibrary(data)
  args = [rinc, '-data', data] + (['-app', app] if app else [maps]) + ['-frames', str(frames)] + (['-type', typed] if typed else []) + (['-hold', hold] if hold else [])
  r = subprocess.run(args, capture_output=True, text=True, timeout=60)
  return (r.stdout + r.stderr).strip()
def parse(text):
  """a map's text (rinc map 4: its tiles packed, column + row * 256; 3 or 2: as numbered): its layers, each {'size', 'offset', 'cells', 'things'}"""
  layers, rows = [], 0
  w = 4 if text.startswith('rinc map 4') else 3
  for line in text.split('\n')[1:]:
    word = line.split(' ')[0]
    if word == 'layer': layers.append({'cells': {}, 'things': [], 'name': (line.split() + ['', ''])[2], 'kind': (line.split() + ['', '', ''])[3]}); rows = 0
    elif word == 'size': layers[-1]['size'] = tuple(int(v) for v in line.split()[1:3])
    elif word == 'offset': layers[-1]['offset'] = tuple(int(v) for v in line.split()[1:3])
    elif word == 'thing': layers[-1]['things'].append(line.split()[1:])
    elif word in ('sheet', 'tiles', 'across') or not line: pass
    else:
      for x in range(len(line) // w):
        d = line[x * w:x * w + w]
        layers[-1]['cells'][(x, rows)] = EMPTY if d == '-' * w else (int(d[:2], 16) + int(d[2:], 16) * 256 if w == 4 else int(d, 16))
      rows += 1
  return layers
def stashed(data):
  path = os.path.join(data, 'stash', 'maps')
  if not os.path.exists(os.path.join(path, 'map')): return None
  layers = parse(open(os.path.join(path, 'map')).read())
  state = [int(v) for v in open(os.path.join(path, 'state')).read().split()]
  got = dict(enumerate(state))
  got['layers'] = len(layers)
  got[TILE] = state[10 + state[LAYER]]
  for i, l in enumerate(layers):
    got[('size', i)], got[('offset', i)], got[('name', i)] = l.get('size'), l['offset'], l['name']
    got[('things', i)], got[('kind', i)] = [tuple(t) for t in l['things']], l['kind']
    for (x, y), t in l['cells'].items():
      got[(i, x, y)] = t
      if i == state[LAYER]: got[(x, y)] = t
  return got

cases = [
  ('Space: tile 0 (a sprite, not empty) at the cursor', ' ', {(0, 0): 0, (1, 0): EMPTY, ('size', 0): (32, 16)}),
  ('] twice: tile 2', ']] ', {(0, 0): 2, TILE: 2}),
  ('[ from 0: no lower', '[[', {TILE: 0}),
  ('the arrows, then Space', RIGHT + RIGHT + DOWN + ' ', {(2, 1): 0, CX: 2, CY: 1}),
  ('Delete empties it', ' ' + DELETE, {(0, 0): EMPTY}),
  ('F fills the area of one tile', ' ' + RIGHT + ']f', {(0, 0): 0, (1, 0): 1, (31, 15): 1}),
  ('X picks up the tile there', ']]] ' + RIGHT + '[[[' + LEFT + 'x', {TILE: 3}),
  ('X on an empty cell: what Space puts empties', ' ' + RIGHT + 'x' + LEFT + ' ', {(0, 0): EMPTY, TILE: EMPTY}),
  ('Ctrl+Z undoes', ' ' + RIGHT + ' ' + UNDO, {(0, 0): 0, (1, 0): EMPTY}),
  ('Ctrl+Y redoes', ' ' + RIGHT + ' ' + UNDO + REDO, {(1, 0): 0}),
  ('Ctrl+Shift+Z redoes too', ' ' + RIGHT + ' ' + UNDO + '\\x1b[27;6;122~', {(1, 0): 0}),
  ('a fill, undone at once', ' ' + RIGHT + 'f' + UNDO, {(0, 0): 0, (5, 5): EMPTY}),
  ('Alt+Right: a cell wider', ALT_RIGHT, {('size', 0): (33, 16)}),
  ('Alt+Shift+Down: 8 taller', ALT_SHIFT_DOWN, {('size', 0): (32, 24)}),
  ('narrower: what was past the edge, gone', RIGHT * 31 + ' ' + ALT_LEFT + ALT_RIGHT, {(31, 0): EMPTY, ('size', 0): (32, 16)}),
  ('narrower, undone: what was past the edge, back', RIGHT * 31 + ' ' + ALT_LEFT + UNDO, {(31, 0): 0, ('size', 0): (32, 16)}),
  ('the cursor goes on past the layer, as far as it likes', RIGHT * 40 + DOWN * 20, {CX: 40, CY: 20, ('size', 0): (32, 16)}),
  ('a tile put far past its edge: the layer grows to it', RIGHT * 40 + ' ', {('size', 0): (41, 16), (40, 0): 0, (39, 0): EMPTY}),
  ('G: the grid', 'g', {GRID: 1}),
  ('V: the other layers, not shown', 'v', {OTHERS: 0}),
  ('the command list (Sys+P): a command by name', ' ' + RIGHT + LIST + 'fill a tile\\n', {(31, 15): 0}),
  # past the edges: the layer grows, its cells (and the cursor) staying where they were on the map
  ('a tile past the right edge: a cell wider', RIGHT * 32 + ' ', {('size', 0): (33, 16), (32, 0): 0, (31, 0): EMPTY}),
  ('past the left edge: wider, its offset a cell left', ' ' + LEFT + ' ', {('size', 0): (33, 16), ('offset', 0): (-8, 0), (0, 0): 0, (1, 0): 0, (2, 0): EMPTY, CX: 0}),
  ('past the top left corner: both', LEFT + UP + ' ', {('size', 0): (33, 17), ('offset', 0): (-8, -8), (0, 0): 0, (1, 1): EMPTY}),
  ('grown, undone: as it was', ' ' + LEFT + ' ' + UNDO, {('size', 0): (32, 16), ('offset', 0): (0, 0), (0, 0): 0}),
  ('grown, undone, redone', ' ' + LEFT + ' ' + UNDO + REDO, {('size', 0): (33, 16), ('offset', 0): (-8, 0), (0, 0): 0, (1, 0): 0}),
  ('Shift+F: fitted to its tiles', RIGHT * 3 + DOWN * 2 + ' ' + RIGHT + ' F', {('size', 0): (2, 1), ('offset', 0): (24, 16), (0, 0): 0, (1, 0): 0}),
  ('fitted, undone', RIGHT * 3 + DOWN * 2 + ' ' + RIGHT + ' F' + UNDO, {('size', 0): (32, 16), ('offset', 0): (0, 0), (3, 2): 0}),
  ('no bigger than 16384 cells', ALT_SHIFT_DOWN * 70, {('size', 0): (32, 512)}),
  # layers
  ('Ctrl+L, then Ctrl+N: a new layer after it, as big, worked on', ADD, {'layers': 2, LAYER: 1, ('size', 1): (32, 16)}),
  ('a tile in the new layer, not the first', ADD + ' ', {(1, 0, 0): 0, (0, 0, 0): EMPTY}),
  ('Page Up: the first layer again', ADD + PAGE_UP + ' ', {LAYER: 0, (0, 0, 0): 0, (1, 0, 0): EMPTY}),
  ('Page Up: the layer before', ADD + PAGE_UP, {LAYER: 0}),
  ('each layer grows on its own', ADD + LEFT + ' ', {('size', 1): (33, 16), ('offset', 1): (-8, 0), ('size', 0): (32, 16), ('offset', 0): (0, 0)}),
  ('an empty layer taken out at once', ADD + LIST + 'take this layer\\n', {'layers': 1, LAYER: 0}),
  ('one with tiles, after a warning', ADD + ' ' + LIST + 'take this layer\\n\\w' + LIST + 'take this layer\\n', {'layers': 1}),
  ('one with tiles, not at once', ADD + ' ' + LIST + 'take this layer\\n', {'layers': 2}),
  ('the first layer taken out: the second, first', ADD + ' ' + PAGE_UP + LIST + 'take this layer\\n', {'layers': 1, (0, 0, 0): 0}),
  ('Ctrl+Shift+Right: the layer a pixel right', CTRL_SHIFT_RIGHT, {('offset', 0): (1, 0)}),
  ('the layers kept apart through undo', ADD + ' ' + PAGE_UP + RIGHT + ' ' + UNDO + UNDO, {(0, 1, 0): EMPTY, (1, 0, 0): EMPTY}),
  # the layers' list (Ctrl+L): the one picked worked on, named, moved, taken out, hidden (state 330 on: each shown)
  ('the list: Enter works on the one picked', ADD + CTRL_L + UP + '\\n', {LAYER: 0, AREA: 0}),
  ('Ctrl+N, unsaved, then Esc: the map kept as it was', ' ' + CTRL_N + '\\w\\x1b[27u', {(0, 0): 0}),
  ('Ctrl+N, unsaved, then Enter: a new map', ' ' + CTRL_N + '\\w\\n', {(0, 0): EMPTY}),
  ('F2: a layer named', CTRL_L + F2 + BS * 15 + 'trees\\n' + ESC_, {('name', 0): 'trees', AREA: 0}),
  ('F2: its name selected, typing takes its place', CTRL_L + F2 + 'trees\\n' + ESC_, {('name', 0): 'trees', AREA: 0}),
  ('F2, Enter: its name as it was', CTRL_L + F2 + '\\n' + ESC_, {('name', 0): 'tiles1', AREA: 0}),
  ('F2, Backspace: the selected name gone, then typed', CTRL_L + F2 + BS + 'ab' + BS + 'c\\n' + ESC_, {('name', 0): 'ac', AREA: 0}),
  ('a name another layer has: not taken', ADD + CTRL_L + F2 + BS * 15 + 'a\\n' + UP + F2 + BS * 15 + 'a\\n' + ESC_ + ESC_, {('name', 1): 'a', ('name', 0): 'tiles1'}),
  ('Alt+Up: moved under the one before, its tiles with it', ADD + ' ' + CTRL_L + ALT_UP + ESC_, {(0, 0, 0): 0, (1, 0, 0): EMPTY, LAYER: 0}),
  ('Delete: an empty one taken out', ADD + CTRL_L + DELETE + ESC_, {'layers': 1}),
  ('Delete, one with tiles: not at once', ADD + ' ' + CTRL_L + DELETE + ESC_, {'layers': 2}),
  ('Delete, one with tiles: twice', ADD + ' ' + CTRL_L + DELETE + DELETE + ESC_, {'layers': 1}),
  ('V: the one picked hidden', ADD + CTRL_L + UP + 'v' + ESC_, {330: 0, 331: 1}),
]

failed = 0
for name, typed, want in cases:
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    said = run(data, typed)
    got = stashed(data)
  finally:
    shutil.rmtree(data, ignore_errors=True)
  if said or got is None or any(got.get(k) != v for k, v in want.items()):
    failed += 1
    print('FAIL %s: wanted %s, got %s %s' % (name, want, {k: got.get(k) for k in want} if got else None, said))
  else:
    print('ok   %s' % name)

# map files, opened as Files would ("open /its/path"), each with its sheet: drawn from it, saved (Ctrl+S)
def png(w, h, color_of):
  def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
  raw = b''.join(b'\x00' + b''.join(bytes(color_of(x, y)) for x in range(w)) for y in range(h))
  return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
def four(text):
  """a map's text in a format before (rinc map 2 or 3: sprites numbered across their sheet's rows), as rinc map 4
  (Maps reads only 4 now): the cases below written as they were, put as 4"""
  lines = text.split('\n')
  if lines[0] not in ('rinc map 2', 'rinc map 3'): return text
  sheets, layers = [], [] # (path, size, across); {name, kind, sheet, lines}
  def sheetOf(path, size, across):
    for i, sh in enumerate(sheets):
      if sh[:2] == (path, size): return i
    sheets.append((path, size, across))
    return len(sheets) - 1
  def cell(c, l):
    if c.strip('-') == '': return '----'
    a = sheets[l['sheet']][2] if l['sheet'] >= 0 else 16
    t = int(c, 16)
    return '%02x%02x' % (t % max(a, 1), t // max(a, 1))
  for ln in lines[1:]:
    w = ln.split(' ')
    if lines[0] == 'rinc map 3' and ln.startswith('sheet '):
      head, across = ln[6:].split(' ', 1)[1].rsplit(' across ', 1)
      path, size = head.rsplit(' ', 1)
      sheets.append((path, size, int(across)))
    elif ln.startswith('layer '):
      if lines[0] == 'rinc map 3': layers.append({'name': w[2], 'kind': w[3], 'sheet': int(w[4]) - 1, 'lines': []})
      else: layers.append({'name': 'tiles%d' % (len(layers) + 1), 'kind': 'tiles', 'sheet': -1, 'lines': [], 'tiles': None})
    elif ln.startswith('tiles ') and lines[0] == 'rinc map 2':
      path, size = ln[6:].rsplit(' ', 1)
      layers[-1]['tiles'] = (path, size)
    elif ln.startswith('across ') and lines[0] == 'rinc map 2':
      layers[-1]['sheet'] = sheetOf(layers[-1]['tiles'][0], layers[-1]['tiles'][1], int(w[1]))
    elif ln.startswith(('size ', 'offset ')) or not ln: layers and layers[-1]['lines'].append(ln)
    elif ln.startswith('thing '): layers[-1]['lines'].append(' '.join([w[0], cell(w[1], layers[-1])] + w[2:]))
    else: layers[-1]['lines'].append(''.join(cell(ln[k:k + 3], layers[-1]) for k in range(0, len(ln), 3)))
  out = ['rinc map 4'] + ['sheet %d %s %s' % (i + 1, sh[0], sh[1]) for i, sh in enumerate(sheets)]
  for i, l in enumerate(layers):
    out += ['layer %d %s %s %d' % (i + 1, l['name'], l['kind'], l['sheet'] + 1)] + l['lines']
  return '\n'.join(out) # (its last line empty, as the text's was: ending with a newline)
def put(data, path, b):
  if isinstance(b, str) and (path.endswith('.rmap') or path.endswith('stash/maps/map')): b = four(b)
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'wb') as f: f.write(b if isinstance(b, bytes) else b.encode())
def opened(data, at, typed, frames=60):
  """Maps, called by an app to open the map at at, then typed: its screen, and what it said"""
  shutil.copytree(maps, os.path.join(data, 'apps', 'maps'), dirs_exist_ok=True)
  withLibrary(data)
  put(data, 'apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("maps", "open %s")\nend\n' % at)
  shot = os.path.join(data, 'shot.ppm')
  r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', str(frames), '-type', typed, '-o', shot], capture_output=True, text=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(shot) else b''
  return (lambda x, y: tuple(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3])), (r.stdout + r.stderr).strip()
def near(a, b): return len(a) == 3 and all(abs(p - q) <= 8 for p, q in zip(a, b)) # (as shown: 16 bits a pixel)
def read(data, path): return open(os.path.join(data, *path.split('/'))).read()
red, green, blue = (0xFF, 0x00, 0x4D), (0x00, 0xE4, 0x36), (0x29, 0xAD, 0xFF) # (PICO-8's 8, 11 and 12)
def check(name, ok, why):
  global failed, count
  count += 1
  failed += not ok
  print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ': ' + why))
count = len(cases)

# two layers: 8 by 16 tiles, then 8 by 8 ones over them, moved 20 pixels right: each drawn from its sheet,
# saved as it was
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/tall.png', png(16, 16, lambda x, y: red if x < 8 else green)) # (sprite 0 red, 1 green: 8 by 16)
put(data, 'save/paint/small.png', png(8, 8, lambda x, y: blue))
text = ('rinc map 2\nlayer 1\ntiles /save/paint/tall.png 8x16\nacross 2\nsize 4 2\noffset 0 0\n001---------\n---------001\n'
        'layer 2\ntiles /save/paint/small.png 8\nacross 1\nsize 2 1\noffset 20 0\n000---\n')
put(data, 'save/maps/m.rmap', text)
text3 = ('rinc map 4\nsheet 1 ../paint/tall.png 8x16\nsheet 2 ../paint/small.png 8\nlayer 1 tiles1 tiles 1\nsize 4 2\noffset 0 0\n0100------------\n------------0100\n'
         'layer 2 tiles2 tiles 2\nsize 2 1\noffset 20 0\n0000----\n') # (as it's saved now: rinc map 4, tiles {column, row}, its sheets' paths from its folder)
pixel, said = opened(data, '/save/maps/m.rmap', '\\x13')
saved = read(data, 'save/maps/m.rmap')
X0 = 22 # (the map's box: from x 22, the tools at its left)
check('two layers, each its sheet and tile size, one moved over the other: drawn, saved (as a map of now)',
  near(pixel(X0 + 8 + 3, 20 + 8), green) and near(pixel(X0 + 8 + 8 * 3 + 2, 20 + 16 + 8), green) and not near(pixel(X0 + 8 + 8 + 3, 20 + 8), green) and near(pixel(X0 + 8 + 22, 20 + 3), blue) and not near(pixel(X0 + 8 + 30, 20 + 3), blue) and saved == text3,
  '%s %s %s %r %s' % (pixel(X0 + 11, 28), pixel(X0 + 34, 44), pixel(X0 + 30, 23), saved, said)) # (the map from X0 + 8, 20: the view's margin past its top left)
shutil.rmtree(data, ignore_errors=True)

# a map of the first format (rinc map 1): not read (a new map instead), and the file left as it was
data = tempfile.mkdtemp(prefix='maps-test-')
old = 'rinc map 1\nsize 3 1\ntiles /save/paint/tall.png 8x16\nacross 2\n01--00\n'
put(data, 'save/maps/old.rmap', old)
pixel, said = opened(data, '/save/maps/old.rmap', '', 250)
got = stashed(data)
check('a map of the first format (rinc map 1): not read, the file as it was', read(data, 'save/maps/old.rmap') == old and (got is None or got[('size', 0)] == (32, 16)),
  '%r %s %s' % (read(data, 'save/maps/old.rmap'), got and got[('size', 0)], said))
shutil.rmtree(data, ignore_errors=True)

# at the top right, the room a game needs for its cells (a Blob that big): a new map's, Blob[1024]
# (512 cells, 10 characters); fitted to its one tile, Blob[2] (7 characters), its text starting further on
def shown(typed):
  data = tempfile.mkdtemp(prefix='maps-test-')
  withLibrary(data)
  shot = os.path.join(data, 'shot.ppm')
  subprocess.run([rinc, '-data', data, maps, '-frames', '30', '-type', typed, '-o', shot], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  bar = pixels[0:3]
  lit = [x for x in range(200, 320) if any(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != bar for y in range(2, 10))]
  shutil.rmtree(data, ignore_errors=True)
  return lit[0] if lit else None
wide, fitted = shown(''), shown(' F')
check('the bytes its cells need, at the top right: 1024 B, then fitted, 2 B', wide == 317 - 6 * 6 and fitted == 317 - 3 * 6, '%s %s' % (wide, fitted))

# a sheet of one sprite, 8 by 8: it's tile 0, drawn in the map and as the brush (under the tools)
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
put(data, 'save/maps/one.rmap', 'rinc map 2\nlayer 1\ntiles /save/paint/one.png 8\nacross 1\nsize 2 1\noffset 0 0\n000---\n')
pixel, said = opened(data, '/save/maps/one.rmap', '')
check('a sheet of one sprite: tile 0, drawn in the map and as the brush', near(pixel(X0 + 8 + 3, 23), red) and near(pixel(8, 112), red) and not near(pixel(X0 + 8 + 11, 23), red),
  '%s %s %s' % (pixel(X0 + 11, 23), pixel(8, 112), said))
shutil.rmtree(data, ignore_errors=True)

# the sheet (Tab), a sheet 4 sprites across and 2 down: a sprite picked in it, or a rectangle; the kit, the
# brushes picked lately (1 to 9: the newest first), one kept (Ctrl+K) where it is. The state's numbers: the
# spans from SPANS, a span a layer, then the kits, KIT brushes a layer, 4 numbers each
SPANS, KIT = 26, 9
SHIFT_DOWN, ESC, CTRL_K, ENTER = '\\x1b[1;2B', '\\e', '\\x0b', '\\n'
def kit(got, k): return got and tuple(got.get(SPANS + 16 + k * 4 + j) for j in range(4))
def picking(typed, again=None):
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    put(data, 'save/paint/four.png', png(32, 16, lambda x, y: red))
    put(data, 'save/maps/four.rmap', 'rinc map 3\nsheet 1 /save/paint/four.png 8 across 4\nlayer 1 a tiles 1\nsize 4 4\noffset 0 0\n' + '------------\n' * 4)
    pixel, said = opened(data, '/save/maps/four.rmap', typed, 250)
    if again is not None: said += run(data, again)
    return stashed(data), said
  finally:
    shutil.rmtree(data, ignore_errors=True)
for name, typed, again, want in [
    ('Tab, the arrows, Enter: the sprite picked, back in the map', '\t' + RIGHT + DOWN + ENTER, None, {TILE: 1 + 256, AREA: 0, SPANS: 1, SPANS + 1: 1}), # ({1, 1})
    ('Shift and the arrows: a rectangle, put a sprite a cell', '\t' + SHIFT_RIGHT + SHIFT_DOWN + ENTER + ' ', None,
     {TILE: 0, SPANS: 2, SPANS + 1: 2, (0, 0): 0, (1, 0): 1, (0, 1): 256, (1, 1): 257, (2, 0): EMPTY}),
    ('Esc: back, the brush as it was', '\t' + RIGHT + ESC, None, {TILE: 0, AREA: 0}),
    ('the command list: the sheet, a sprite picked in it', LIST + 'the sheet\\n' + RIGHT + ENTER, None, {TILE: 1, AREA: 0}),
    ('the kit: the newest first, 2 the one before', '\t' + RIGHT + ENTER + '\t' + RIGHT + ENTER + '2', None, {TILE: 1, 'kit0': (2, 1, 1, 0), 'kit1': (1, 1, 1, 0)}),
    ('Ctrl+K: kept where it is, a newer one after it', '\t' + RIGHT + ENTER + CTRL_K + '\t' + RIGHT + ENTER + '\t' + RIGHT + ENTER + '1', None,
     {TILE: 1, 'kit0': (1, 1, 1, 1), 'kit1': (3, 1, 1, 0), 'kit2': (2, 1, 1, 0)}),
    ('the kit, there again in the next run', '\t' + RIGHT + ENTER + '\t' + RIGHT + ENTER, '2', {TILE: 1, 'kit0': (2, 1, 1, 0)})]:
  got, said = picking(typed, again)
  if got:
    for k in range(3): got['kit%d' % k] = kit(got, k)
  check('the sheet: ' + name, got is not None and all(got.get(k) == v for k, v in want.items()), '%s %s' % (got and {k: got.get(k) for k in want}, said))

# the origin's mark: two short lines just outside the map's pixel 0, 0 (a new map's, there: the view's
# margin past it), left of its top row and above its first column; past the margin, the background
data = tempfile.mkdtemp(prefix='maps-test-')
withLibrary(data)
shot = os.path.join(data, 'shot.ppm')
subprocess.run([rinc, '-data', data, maps, '-frames', '30', '-o', shot], capture_output=True, timeout=60)
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
px = lambda x, y: tuple(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3])
back = px(X0 + 3, 15)
check("the origin's mark: left of the map's top row, above its first column", px(X0 + 3, 20) != back and px(X0 + 8, 15) != back and px(X0, 20) == back and px(X0 + 8, 18) == back, # (19: the cursor's outline)
      '%s %s %s %s %s' % (back, px(X0 + 3, 20), px(X0 + 8, 15), px(X0, 20), px(X0 + 8, 18)))
shutil.rmtree(data, ignore_errors=True)

# a fill with more runs waiting than it keeps seeds for (256): row 0 open, then 512 teeth down from it
# (rows 1-13, every other column), a wall (row 14), and row 15 open but shut off. Every tooth filled, and
# not row 15
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
rows = ['---' * 1024] + [('---001' * 512)] * 13 + ['001' * 1024, '---' * 1024]
put(data, 'save/maps/teeth.rmap', 'rinc map 3\nsheet 1 /save/paint/one.png 8 across 1\nlayer 1 a tiles 1\nsize 1024 16\noffset 0 0\n' + '\n'.join(rows) + '\n')
pixel, said = opened(data, '/save/maps/teeth.rmap', 'f', 250)
got = stashed(data)
WALL = 256 # (001 in a sheet 1 across: {0, 1})
wrong = [(x, y) for y in range(16) for x in range(1024) if got and got.get((x, y)) != (EMPTY if y == 15 else WALL if y == 14 or (y > 0 and x % 2) else 0)]
check('a fill of more runs than its seeds (512 teeth): each filled, not past the wall', got is not None and not wrong, '%s %s %s' % (len(wrong), wrong[:4], said))
shutil.rmtree(data, ignore_errors=True)

# things layers: placed (Space; Ctrl+Space, a thing with nothing to see), snapped or not, named (Enter),
# moved (Ctrl+arrows), taken out (Delete), picked up (X), undone and redone (THING steps), a rectangle
# placed as one thing; a things layer added in the list (Ctrl+Shift+N) and from the command list. Each case
# starts in a map of a tiles layer and a things layer ("actors"), the things layer worked on (Page Down)
CTRL_SHIFT_N, CTRL_SPACE, ALT_RIGHT_ = '\\x1b[27;6;110~', '\\x00', '\\x1b[1;3C'
PAGE_DOWN = '\\x1b[6~'
SPOT = 339 # (the state's: the spot, then snap)
def thinging(typed, again=None, first=PAGE_DOWN):
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    put(data, 'save/paint/four.png', png(32, 16, lambda x, y: red))
    put(data, 'save/maps/act.rmap', 'rinc map 3\nsheet 1 /save/paint/four.png 8 across 4\nlayer 1 a tiles 1\nsize 4 4\noffset 0 0\n' + '------------\n' * 4 +
        'layer 2 actors things 1\noffset 0 0\n')
    pixel, said = opened(data, '/save/maps/act.rmap', first + typed, 250)
    if again is not None: said += run(data, again)
    return stashed(data), said
  finally:
    shutil.rmtree(data, ignore_errors=True)
for name, typed, again, want in [
    ('Space: a thing placed at the cursor, a tile on (snap)', RIGHT + ' ', None, {('things', 1): [('0000', 'at', '8', '0')], SPOT: 8}),
    ('S: snap off, a pixel at a time', 's' + RIGHT + RIGHT + ' ', None, {('things', 1): [('0000', 'at', '2', '0')], SPOT + 2: 0}),
    ('Ctrl+Space: a thing with nothing to see', DOWN + CTRL_SPACE, None, {('things', 1): [('----', 'at', '0', '8')]}),
    ('Enter: the thing under the cursor named', ' \\n' + 'hero\\n', None, {('things', 1): [('0000', 'at', '0', '0', 'name', 'hero')]}),
    ('Enter again: its name selected, typing takes its place', ' \\n' + 'hero\\n' + '\\n' + 'king\\n', None, {('things', 1): [('0000', 'at', '0', '0', 'name', 'king')]}),
    ('Alt+Right: the thing moved, the cursor with it', ' ' + ALT_RIGHT_ + ALT_RIGHT_, None, {('things', 1): [('0000', 'at', '16', '0')], SPOT: 16}),
    ('Delete: the thing under the cursor taken out', ' ' + RIGHT + ' ' + LEFT + DELETE, None, {('things', 1): [('0000', 'at', '8', '0')]}),
    ("X: a thing's brush picked up", ' \\t' + RIGHT + RIGHT + '\\n' + RIGHT + 'x' + LEFT + 'x' + RIGHT + ' ', None,
     {('things', 1): [('0000', 'at', '0', '0'), ('0000', 'at', '8', '0')]}),
    ('a rectangle placed as one thing, its span', '\\t' + SHIFT_RIGHT + '\\n ', None, {('things', 1): [('0000', 'at', '0', '0', 'span', '2', '1')]}),
    ('undo: taken out, put back where it was (second of three)', ' ' + RIGHT + ' ' + RIGHT + ' ' + LEFT + DELETE + UNDO, None,
     {('things', 1): [('0000', 'at', '0', '0'), ('0000', 'at', '8', '0'), ('0000', 'at', '16', '0')]}),
    ('undo: placed, named, moved, a step at a time', ' \\n' + 'hero\\n' + ALT_RIGHT_ + UNDO, None, {('things', 1): [('0000', 'at', '0', '0', 'name', 'hero')]}),
    ('undo twice, then redo', ' \\n' + 'hero\\n' + UNDO + UNDO + REDO, None, {('things', 1): [('0000', 'at', '0', '0')]}),
    ('undone in the next run', ' ' + RIGHT + ' ', UNDO, {('things', 1): [('0000', 'at', '0', '0')]}),
    ('Ctrl+Shift+N in the list: a things layer after it', CTRL_L + CTRL_SHIFT_N + ESC_, None, {'layers': 3, ('kind', 2): 'things', LAYER: 2}),
    ('the command list: a new things layer', LIST + 'new things layer\\n', None, {'layers': 3, ('kind', 1): 'things'}),
    ('the command list: this layer moved under the one before', LIST + 'move this layer under\\n', None, {('kind', 0): 'things', LAYER: 0})]:
  got, said = thinging(typed, again)
  check('things: ' + name, got is not None and all(got.get(k) == v for k, v in want.items()), '%s %s' % (got and {k: got.get(k) for k in want}, said))

# Space held as the arrows move (pc.keyHeld): a stroke, the brush put in each cell the cursor comes to,
# one group (one undo takes it all back); Delete held, the cells emptied as it goes. Right held from frame
# 15 to 40: a step, then more as the ui's arrows repeat while held (as in Paint: to cell 4)
def held(typed, hold, frames=250):
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    said = run(data, typed, frames, hold=hold)
    return stashed(data), said
  finally:
    shutil.rmtree(data, ignore_errors=True)
row = lambda got, n: got and tuple(got.get((x, 0)) for x in range(n))
got, said = held(' ', 'space 0-60, right 15-40')
check('Space held as the cursor moves: the brush in each cell it comes to', got is not None and got[CX] == 4 and row(got, 8) == (0,) * 5 + (EMPTY,) * 3, '%s %s %s' % (got and got[CX], row(got, 8), said))
got, said = held(' ' + '\\f' * 60 + UNDO, 'space 0-60, right 15-40')
check('one undo: the stroke, all of it', got is not None and row(got, 8) == (EMPTY,) * 8, '%s %s' % (row(got, 8), said))
got, said = held('f' + DELETE, 'delete 0-60, right 15-40')
check('Delete held as the cursor moves: each cell it comes to emptied', got is not None and row(got, 8) == (EMPTY,) * 5 + (0,) * 3, '%s %s' % (row(got, 8), said))

# a stroke started on a cell that's the brush's own tile already: an erasing one, emptying the cells that
# are the brush's as it goes, the others left (here a 1, at cell 3)
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, '  ')
got = stashed(data)
check("Space on the brush's own tile: erased", got is not None and got.get((0, 0)) == EMPTY, '%s %s' % (got and got.get((0, 0)), said))
shutil.rmtree(data, ignore_errors=True)
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, 'f' + RIGHT * 3 + '] ') + run(data, '\\x1b[H[ ', hold='space 0-60, right 15-40')
got = stashed(data)
check("an erasing stroke: the brush's tile emptied as it goes, others left", got is not None and row(got, 8) == (EMPTY,) * 3 + (1,) + (EMPTY,) + (0,) * 3,
      '%s %s' % (row(got, 8), said))
shutil.rmtree(data, ignore_errors=True)

# where the view starts: a map opened, at its top left (a layer grown left and up: -8, -8), not 0, 0; a
# layer picked, wherever it is (600 pixels right: the cursor a cell before it, the view moved to it)
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/maps/up.rmap', 'rinc map 3\nsheet 1  8 across 16\nlayer 1 a tiles 1\nsize 2 1\noffset -8 -8\n000001\nlayer 2 b tiles 1\nsize 2 1\noffset 600 0\n000001\n')
pixel, said = opened(data, '/save/maps/up.rmap', '', 250)
first = stashed(data)
pixel, said2 = opened(data, '/save/maps/up.rmap', '\\x1b[6~', 250)
second = stashed(data)
check('a map opened: shown from its top left (a margin, 8 more); a layer picked: the cursor over the same place', first is not None and second is not None and
  (first[VX], first[VY]) == (-16, -16) and (second[LAYER], second[CX], second[VX]) == (1, (-4 - 600) // 8, -16),
  '%s %s %s %s' % (first and (first[VX], first[VY]), second and (second[LAYER], second[CX], second[VX]), said, said2))
shutil.rmtree(data, ignore_errors=True)

# V (in the map): the other layers hidden, and the status line says so (instead of the cursor's place)
def said218(typed):
  data = tempfile.mkdtemp(prefix='maps-test-')
  put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
  put(data, 'save/maps/two.rmap', 'rinc map 3\nsheet 1 /save/paint/one.png 8 across 1\nlayer 1 a tiles 1\nsize 2 1\noffset 0 0\n000---\nlayer 2 b tiles 1\nsize 2 1\noffset 0 0\n---000\n')
  pixel, said = opened(data, '/save/maps/two.rmap', typed, 60)
  shutil.rmtree(data, ignore_errors=True)
  return [pixel(x, y) for x in range(22, 250) for y in range(216, 225)], said
before, after = said218(''), said218('v')
check('V: the other layers hidden, said at the bottom', before[0] != after[0], after[1])

# a state kept by the Maps of before the kit (16 numbers): read as it was, the kit empty
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'stash/maps/state', '3 1 0 0 0 0 1 1 0 0 2 0 0 0 0 0')
put(data, 'stash/maps/map', 'rinc map 3\nsheet 1  8 across 16\nlayer 1 a tiles 1\nsize 4 2\noffset 0 0\n000001------\n------------\n')
said = run(data, RIGHT)
got = stashed(data)
check('a state of before the kit: as it was, the kit empty', got is not None and (got[CX], got[CY], got[GRID], got[TILE], got.get((1, 0))) == (4, 1, 1, 2, 1) and kit(got, 0) == (-1, 1, 1, 0),
  '%s %s' % (got and (got[CX], got[CY], got[GRID], got[TILE], got.get((1, 0)), kit(got, 0)), said))
shutil.rmtree(data, ignore_errors=True)

# a sheet grown or shrunk across since the map was saved: its tiles, {column, row}, never move (one past
# its edge now drawn as missing, kept); a map of before (numbered across 2) read as {column, row}
for name, sheetW, before in [('grown across: its tiles as they were', 24, False), ('shrunk across: its tiles kept, one past its edge too', 8, False),
                             ('a map of before (across 2): its tiles as {column, row}', 16, True)]:
  data = tempfile.mkdtemp(prefix='maps-test-')
  put(data, 'save/paint/s.png', png(sheetW, 16, lambda x, y: red))
  if before:
    put(data, 'save/maps/s.rmap', 'rinc map 2\nlayer 1\ntiles /save/paint/s.png 8\nacross 2\nsize 3 1\noffset 0 0\n001002---\n') # (sprite 1: row 0, column 1; 2: row 1, column 0)
  else:
    put(data, 'save/maps/s.rmap', 'rinc map 4\nsheet 1 ../paint/s.png 8\nlayer 1 tiles1 tiles 1\nsize 3 1\noffset 0 0\n01000001----\n')
  pixel, said = opened(data, '/save/maps/s.rmap', '\\x13')
  saved = read(data, 'save/maps/s.rmap').split('\n')
  check('a sheet ' + name, saved[:2] == ['rinc map 4', 'sheet 1 ../paint/s.png 8'] and saved[5] == '01000001----', '%r %s' % (saved, said))
  shutil.rmtree(data, ignore_errors=True)

# left at once (the system key with Esc, half a second after V): kept all the same, by its leaving*
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, 'v\\se', 30)
got = stashed(data)
check('left at once after V: the other layers still not shown, coming back', got is not None and got[OTHERS] == 0, '%s %s' % (got and got[OTHERS], said))
shutil.rmtree(data, ignore_errors=True)

# kept in the stash: run again, it's as it was (its layers, the one worked on)
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ADD + ' ') + run(data, RIGHT + ' ')
got = stashed(data)
check('run again: as it was, its layers and the one worked on', got and got['layers'] == 2 and got[LAYER] == 1 and got.get((1, 1, 0)) == 0 and got.get((1, 0, 0)) == 0, '%s %s' % (got and {k: got.get(k) for k in ('layers', LAYER, (1, 0, 0), (1, 1, 0))}, said))
shutil.rmtree(data, ignore_errors=True)

# undo kept in the stash too (its log, "undo", on the card): run again, Ctrl+Z undoes what was done
# before, a step at a time, and Ctrl+Y redoes it, in a run after that
def cells(got, *at): return got and tuple(got.get(a) for a in at)
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ' ' + RIGHT + ' ')
said += run(data, UNDO)
after1 = cells(stashed(data), (0, 0), (1, 0))
said += run(data, UNDO)
after2 = cells(stashed(data), (0, 0), (1, 0))
said += run(data, REDO + REDO)
after3 = cells(stashed(data), (0, 0), (1, 0))
log = open(os.path.join(data, 'stash', 'maps', 'undo'), 'rb').read() if os.path.exists(os.path.join(data, 'stash', 'maps', 'undo')) else b''
check('run again: undone a step at a time, then redone, each in a run of its own',
  after1 == (0, EMPTY) and after2 == (EMPTY, EMPTY) and after3 == (0, 0) and log[:1] == b'\x04', '%s %s %s %r %s' % (after1, after2, after3, log[:8], said))
shutil.rmtree(data, ignore_errors=True)
# a layer grown left (its size and offset changed, a step of its own), undone in the next run
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ' ' + LEFT + ' ') + run(data, UNDO)
got = stashed(data)
check('run again: a layer grown left, undone', got and got[('size', 0)] == (32, 16) and got[('offset', 0)] == (0, 0) and got.get((0, 0)) == 0,
  '%s %s' % (got and (got[('size', 0)], got[('offset', 0)], got.get((0, 0))), said))
shutil.rmtree(data, ignore_errors=True)
# a log that isn't this Maps' (its HEAD's version another), one with a step damaged (its last byte), and one
# that doesn't fit the map stashed (a cell changed since): none undoes anything, and the log starts again
# (HEAD's version this Maps', the state's end of it just past that HEAD)
def broken(name, spoil):
  data = tempfile.mkdtemp(prefix='maps-test-')
  said = run(data, ' ' + RIGHT + ' ')
  path = os.path.join(data, 'stash', 'maps')
  spoil(path, [int(v) for v in open(os.path.join(path, 'state')).read().split()])
  before = cells(stashed(data), (0, 0), (1, 0))
  said += run(data, UNDO)
  got = stashed(data)
  log = open(os.path.join(path, 'undo'), 'rb').read()
  check(name, cells(got, (0, 0), (1, 0)) == before and log[0] == 4 and log[4] == 2 and got[15] < 20,
        '%s %s %r %s %s' % (before, cells(got, (0, 0), (1, 0)), log[:8], got and got[15], said))
  shutil.rmtree(data, ignore_errors=True)
def poke(path, at, b):
  with open(os.path.join(path, 'undo'), 'r+b') as f: f.seek(at); f.write(bytes([b]))
def changeCell(path, state):
  text = open(os.path.join(path, 'map')).read().replace('\n00000000', '\n00000500', 1)
  open(os.path.join(path, 'map'), 'w', newline='').write(text)
broken('undo: a log of another version, not read', lambda path, state: poke(path, 4, 0))
broken('undo: a step damaged, not undone', lambda path, state: poke(path, state[15] - 1, 9))
broken("undo: a log that doesn't fit the map, not undone", changeCell)
# left at once (the system key with Esc, the steps not on the card yet): its leaving* puts them there
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ' ' + RIGHT + ' \\se', 30) + run(data, UNDO)
check('left at once, then run again: the last tile undone', cells(stashed(data), (0, 0), (1, 0)) == (0, EMPTY), '%s %s' % (cells(stashed(data), (0, 0), (1, 0)), said))
shutil.rmtree(data, ignore_errors=True)

# the selection (Shift and the arrows; Ctrl+A, all of the layer): copied, cut, pasted at the cursor (a
# group: one undo; past the layer's edge, it grows), emptied (Delete), filled with the brush (F); the clip
# kept on the card (the stash's), so it pastes in another run; in a things layer, its things. And Ctrl and
# an arrow scrolls the view a tile
CTRL_A, CTRL_C, CTRL_X, CTRL_V = '\\x01', '\\x03', '\\x18', '\\x16'
SHIFT_DOWN_, CTRL_RIGHT_ = '\\x1b[1;2B', '\\x1b[1;5C'
TWO = ' ' + RIGHT + ']' + ' ' + LEFT # (cells 0,0 and 1,0: tiles 0 and 1, the cursor back at 0,0)
for name, typed, again, want in [
    ('copied, then pasted where the cursor is', TWO + SHIFT_RIGHT + CTRL_C + DOWN + DOWN + CTRL_V, None, {(1, 2): 0, (2, 2): 1, (0, 0): 0, (1, 0): 1}),
    ('cut: emptied, and pasted back elsewhere', TWO + SHIFT_RIGHT + CTRL_X + DOWN + CTRL_V, None, {(0, 0): EMPTY, (1, 0): EMPTY, (1, 1): 0, (2, 1): 1}),
    ('pasted, undone at once', TWO + SHIFT_RIGHT + CTRL_C + DOWN + CTRL_V + UNDO, None, {(1, 1): EMPTY, (2, 1): EMPTY, (1, 0): 1}),
    ('pasted past the edge: the layer grows', TWO + SHIFT_RIGHT + CTRL_C + RIGHT * 30 + CTRL_V, None, {('size', 0): (33, 16), (31, 0): 0, (32, 0): 1}),
    ('Delete: the selection emptied', 'f' + SHIFT_RIGHT + SHIFT_DOWN_ + DELETE, None, {(0, 0): EMPTY, (1, 1): EMPTY, (2, 0): 0, (0, 2): 0}),
    ('F: the selection filled with the brush', SHIFT_RIGHT + SHIFT_RIGHT + SHIFT_DOWN_ + 'f', None, {(0, 0): 0, (2, 1): 0, (3, 0): EMPTY, (0, 2): EMPTY}),
    ('Ctrl+A, Delete: all of it emptied', 'f' + CTRL_A + DELETE, None, {(0, 0): EMPTY, (31, 15): EMPTY}),
    ('copied in one run, pasted in the next', TWO + SHIFT_RIGHT + CTRL_C, DOWN + CTRL_V, {(1, 1): 0, (2, 1): 1}),
    ('copied again: the second copy pasted, not the first', TWO + SHIFT_RIGHT + CTRL_C + DOWN + CTRL_V + UP + SHIFT_DOWN_ + CTRL_C + LEFT + DOWN * 2 + CTRL_V, None,
     {(0, 3): 1, (0, 4): 0, (1, 3): EMPTY}), # (the second: 1 above 0, a column; the first, 0 then 1, a row)
    ('Ctrl+Right: the view scrolled a tile', CTRL_RIGHT_, None, {VX: -8 + 8, CX: 0})]:
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    said = run(data, typed)
    if again: said += run(data, again)
    got = stashed(data)
  finally:
    shutil.rmtree(data, ignore_errors=True)
  check('the selection: ' + name, got is not None and all(got.get(k) == v for k, v in want.items()), '%s %s' % (got and {k: got.get(k) for k in want}, said))
for name, typed, want in [
    ('things: all of them copied, pasted at the cursor', ' ' + RIGHT + ' ' + CTRL_A + CTRL_C + DOWN + DOWN + CTRL_V,
     [('0000', 'at', '0', '0'), ('0000', 'at', '8', '0'), ('0000', 'at', '8', '16'), ('0000', 'at', '16', '16')]),
    ('things: all of them (Ctrl+A: from the layer\'s corner), pasted elsewhere: each where it was in the layer, from the cursor',
     RIGHT + ' ' + RIGHT + ' ' + CTRL_A + CTRL_C + LEFT + LEFT + DOWN + DOWN + CTRL_V,
     [('0000', 'at', '8', '0'), ('0000', 'at', '16', '0'), ('0000', 'at', '8', '16'), ('0000', 'at', '16', '16')]),
    ('things: cut, and gone', ' ' + RIGHT + ' ' + SHIFT_RIGHT + CTRL_X, [('0000', 'at', '0', '0')]),
    ('things: a named one pasted, its name too', ' \\nhero\\n' + CTRL_A + CTRL_C + DOWN + CTRL_V, [('0000', 'at', '0', '0', 'name', 'hero'), ('0000', 'at', '0', '8', 'name', 'hero')]),
    ('things: tiles copied, not pasted in a things layer', PAGE_UP + ' ' + SHIFT_RIGHT + CTRL_C + PAGE_DOWN + CTRL_V, [])]:
  got, said = thinging(typed)
  check('the selection, ' + name, got is not None and got[('things', 1)] == want, '%s %s' % (got and got[('things', 1)], said))

# a THING step damaged (its name's length, 200: past a name's 15), undone in the next run: not undone, and
# the log starts again (its end just past its head)
data = tempfile.mkdtemp(prefix='maps-test-')
try:
  put(data, 'save/paint/four.png', png(32, 16, lambda x, y: red))
  put(data, 'save/maps/act.rmap', 'rinc map 3\nsheet 1 /save/paint/four.png 8 across 4\nlayer 1 a tiles 1\nsize 1 1\noffset 0 0\n---\nlayer 2 actors things 1\noffset 0 0\n')
  pixel, said = opened(data, '/save/maps/act.rmap', PAGE_DOWN + ' \\n' + 'hero\\n', 250)
  log = open(os.path.join(data, 'stash', 'maps', 'undo'), 'rb').read()
  poke(os.path.join(data, 'stash', 'maps'), log.rindex(b'hero') - 1, 200)
  said += run(data, UNDO)
  got = stashed(data)
  check('things: a damaged step, not undone, the log started again', got is not None and got[('things', 1)] == [('0000', 'at', '0', '0', 'name', 'hero')] and got[15] < 40,
        '%s %s %s' % (got and got[('things', 1)], got and got[15], said))
finally:
  shutil.rmtree(data, ignore_errors=True)

# undo for every change to the layers: a layer moved a pixel (AT), added (LAYER), taken out (its cells as
# RUN steps, its things as THING steps, then LAYER: undone, put back and filled again, as one), moved over
# another (ORDER), named (NAME), its sheet changed (RESHEET); and taken out in one run, undone in the next
SHIFT_RIGHT_ = SHIFT_RIGHT
DEL2 = CTRL_L + DELETE + DELETE + ESC_ # (the layer worked on taken out: in the list, Delete twice)
for name, typed, want in [
    ('a layer moved a pixel, undone', CTRL_SHIFT_RIGHT + UNDO, {('offset', 0): (0, 0)}),
    ('and redone', CTRL_SHIFT_RIGHT + UNDO + REDO, {('offset', 0): (1, 0)}),
    ('a layer added, undone', ADD + UNDO, {'layers': 1, LAYER: 0}),
    ('and redone', ADD + UNDO + REDO, {'layers': 2}),
    ('a layer with tiles taken out, undone: back, its tiles too', ADD + ' ' + RIGHT + ' ' + DEL2 + UNDO,
     {'layers': 2, (1, 0, 0): 0, (1, 1, 0): 0, (1, 2, 0): EMPTY}),
    ('and redone', ADD + ' ' + DEL2 + UNDO + REDO, {'layers': 1}),
    ('a layer of 2048 cells taken out (two RUN steps), undone', 'f' + ALT_SHIFT_DOWN * 6 + DOWN * 20 + 'f' + ADD + PAGE_UP + DEL2 + UNDO,
     {'layers': 2, ('size', 0): (32, 64), (0, 0, 0): 0, (0, 31, 63): 0, (0, 5, 40): 0}),
    ('a layer moved under the one before, undone', ADD + ' ' + CTRL_L + ALT_UP + ESC_ + UNDO, {(1, 0, 0): 0, (0, 0, 0): EMPTY}),
    ('a layer named, undone', CTRL_L + F2 + BS * 15 + 'treesNL' + ESC_ + UNDO, {('name', 0): 'tiles1'}),
    ('and redone', CTRL_L + F2 + BS * 15 + 'treesNL' + ESC_ + UNDO + REDO, {('name', 0): 'trees'})]:
  data = tempfile.mkdtemp(prefix='maps-test-')
  try:
    said = run(data, typed.replace('NL', '\\n'))
    got = stashed(data)
  finally:
    shutil.rmtree(data, ignore_errors=True)
  check('undo: ' + name, got is not None and all(got.get(k) == v for k, v in want.items()), '%s %s' % (got and {k: got.get(k) for k in want}, said))
# a things layer taken out (its things, as THING steps), undone: its things back, in their order
got, said = thinging(' ' + RIGHT + ' \\nhero\\n' + DEL2 + UNDO)
check('undo: a things layer taken out, undone: its things back, in order', got is not None and got['layers'] == 2 and
  got[('things', 1)] == [('0000', 'at', '0', '0'), ('0000', 'at', '8', '0', 'name', 'hero')], '%s %s' % (got and got[('things', 1)], said))
# taken out in one run, undone in the next
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ADD + ' ') + run(data, DEL2) + run(data, UNDO)
got = stashed(data)
check('undo: a layer taken out, undone in the next run', got is not None and got['layers'] == 2 and got.get((1, 0, 0)) == 0, '%s %s' % (got and (got['layers'], got.get((1, 0, 0))), said))
shutil.rmtree(data, ignore_errors=True)
# its sheet changed (Ctrl+T: Files, here an app that answers with another sheet as wide), undone
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/four.png', png(32, 16, lambda x, y: red))
put(data, 'save/paint/other.png', png(32, 16, lambda x, y: green))
put(data, 'save/maps/four.rmap', 'rinc map 3\nsheet 1 /save/paint/four.png 8 across 4\nlayer 1 a tiles 1\nsize 2 1\noffset 0 0\n000001\n')
put(data, 'apps/files/files.rio', 'update* :: proc()\n  pc.done("/save/paint/other.png")\nend\n') # (its answer: the new sheet, picked)
pixel, said = opened(data, '/save/maps/four.rmap', '', 60)
said += run(data, '\\x14', 400, app='maps') # (Files answers, then the map's kept 3 seconds on)
changedTo = read(data, 'stash/maps/map').split('\n')[1]
said += run(data, UNDO, 250, app='maps')
back = read(data, 'stash/maps/map').split('\n')[1]
check('undo: a layer\'s sheet changed (Ctrl+T), undone', 'other.png' in changedTo and 'four.png' in back, '%r %r %s' % (changedTo, back, said))
shutil.rmtree(data, ignore_errors=True)
# two layers on one sheet: Ctrl+T in one changes both (a sheet each layer had, the same: picked for all);
# one undo, both back
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/four.png', png(32, 16, lambda x, y: red))
put(data, 'save/paint/other.png', png(32, 16, lambda x, y: green))
put(data, 'save/maps/two.rmap', 'rinc map 3\nsheet 1 /save/paint/four.png 8 across 4\nlayer 1 a tiles 1\nsize 2 1\noffset 0 0\n000001\nlayer 2 b tiles 1\nsize 2 1\noffset 0 0\n000001\n')
put(data, 'apps/files/files.rio', 'update* :: proc()\n  pc.done("/save/paint/other.png")\nend\n')
pixel, said = opened(data, '/save/maps/two.rmap', '', 60)
said += run(data, '\\x14', 400, app='maps')
changedTo = read(data, 'stash/maps/map')
said += run(data, UNDO, 250, app='maps')
back = read(data, 'stash/maps/map')
check('Ctrl+T, two layers on one sheet: both changed; one undo, both back', 'other.png' in changedTo and 'four.png' not in changedTo and 'four.png' in back and 'other.png' not in back,
      '%r %r %s' % (changedTo, back, said))
shutil.rmtree(data, ignore_errors=True)

# where Files starts, for open and save as: the folder of the map last opened (from Files too) or saved,
# kept in the stash (Maps run again: there still), and after Ctrl+N; with none, Maps' own
files = os.path.join(here, '..', '..', 'system', 'files')
def withFiles(data): shutil.copytree(files, os.path.join(data, 'apps', 'files'))
def place(data): return read(data, 'stash/files/place') if os.path.exists(os.path.join(data, 'stash', 'files', 'place')) else None
one = 'rinc map 2\nlayer 1\ntiles %s 8\nacross 1\nsize 2 1\noffset 0 0\n000---\n'
data = tempfile.mkdtemp(prefix='maps-test-')
withFiles(data)
said = run(data, '\\x0f', 30)
check('Ctrl+O, nothing opened yet: Files starts in /save/maps', place(data) == '/save/maps', '%r %s' % (place(data), said))
shutil.rmtree(data, ignore_errors=True)
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
withFiles(data)
put(data, 'levels/one.rmap', one % '/save/paint/one.png')
pixel, said = opened(data, '/levels/one.rmap', '', 250)
said2 = run(data, '\\x0e\\x13', 30, 'maps')
check('opened from Files, then Ctrl+N and Ctrl+S (run again): Files starts in its folder', place(data) == '/levels', '%r %s %s' % (place(data), said, said2))
shutil.rmtree(data, ignore_errors=True)
data = tempfile.mkdtemp(prefix='maps-test-')
withFiles(data)
put(data, 'art/one.png', png(8, 8, lambda x, y: red))
put(data, 'levels/one.rmap', one % '/art/one.png')
pixel, said = opened(data, '/levels/one.rmap', '\\x14', 30)
check("Ctrl+T: Files starts in its layer's sheet's folder", place(data) == '/art', '%r %s' % (place(data), said))
shutil.rmtree(data, ignore_errors=True)

# the ui's layout (as Paint's): a tool picked (Alt+T, Down: Erase, Enter back to the map), then Space: the
# cell emptied, not put; Ctrl+Enter: the map full screen (no title, the map where it was); - zoomed out (the
# map half as wide); Ctrl+E: the layer's sheet opened in Paint
ALT_T, CTRL_ENTER, CTRL_E = '\\x1b[27;3;116~', '\\x1b[13;5u', '\\x05'
data = tempfile.mkdtemp(prefix='maps-test-')
said = run(data, ' ' + RIGHT + ' ' + ALT_T + '\\w' + DOWN + '\\n' + LEFT + ' ')
got = stashed(data)
check('a tool picked (Erase), then Space: the cell emptied', got is not None and got.get((0, 0)) == EMPTY and got.get((1, 0)) == 0, '%s %s' % (got and (got.get((0, 0)), got.get((1, 0))), said))
shutil.rmtree(data, ignore_errors=True)
def wide(typed):
  data = tempfile.mkdtemp(prefix='maps-test-')
  put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
  put(data, 'save/maps/wide.rmap', 'rinc map 2\nlayer 1\ntiles /save/paint/one.png 8\nacross 1\nsize 40 4\noffset 0 0\n' + ('000' * 40 + '\n') * 4)
  pixel, said = opened(data, '/save/maps/wide.rmap', typed)
  shutil.rmtree(data, ignore_errors=True)
  return pixel, said
plain, _ = wide('')
full, said = wide(CTRL_ENTER)
check('Ctrl+Enter: the map full screen, over the title and the panel', not near(plain(250, 10), red) and near(full(250, 10), red) and near(full(300, 30), red), said)
listed, said = wide(LIST + 'full screen\\n')
check('full screen from the command list (Sys+P), as it says', near(listed(250, 10), red) and near(listed(300, 30), red), said)
half, said = wide('-')
check('-: zoomed out, the map half as wide', near(plain(X0 + 8 + 200, 24), red) and not near(half(X0 + 8 + 200, 24), red) and near(half(X0 + 8 + 100, 24), red), said)
half, said = wide('\\x1b[27;5;45~')
check('Ctrl+minus: zoomed out too, as every app zooms', not near(half(X0 + 8 + 200, 24), red) and near(half(X0 + 8 + 100, 24), red), said)
whole, said = wide('--\\x1b[27;5;48~')
check('Ctrl+0: its whole size again', near(whole(X0 + 8 + 200, 24), red), said)
data = tempfile.mkdtemp(prefix='maps-test-')
put(data, 'save/paint/one.png', png(8, 8, lambda x, y: red))
put(data, 'save/maps/one.rmap', 'rinc map 2\nlayer 1\ntiles /save/paint/one.png 8\nacross 1\nsize 2 1\noffset 0 0\n000---\n')
put(data, 'apps/paint/paint.rio', 'a: Blob[..120]\n_ = pc.args(a)\nlog("paint got", a.asString())\n')
pixel, said = opened(data, '/save/maps/one.rmap', CTRL_E)
check('Ctrl+E: its sheet, in Paint', 'paint got open /save/paint/one.png' in said, said)
shutil.rmtree(data, ignore_errors=True)

print('%d of %d failed' % (failed, count) if failed else "all %d of Maps' cases came through" % count)
sys.exit(1 if failed else 0)
