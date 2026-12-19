"""python maps.py path/to/rinc path/to/library data-folder: library/maps.rio, as an app imports it from
/rinc/lib: tests/maps.rio's asserts, then its screen: a map's two layers drawn from their sheet."""
import os, shutil, struct, subprocess, sys, zlib

rinc, library, data = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
here = os.path.dirname(os.path.abspath(__file__))
shutil.rmtree(data, ignore_errors=True)
os.makedirs(os.path.join(data, 'lib'))
shutil.copy(os.path.join(library, 'maps.rio'), os.path.join(data, 'lib'))
os.makedirs(os.path.join(data, 'apps', 'tilemaptest'))
shutil.copy(os.path.join(here, 'maps.rio'), os.path.join(data, 'apps', 'tilemaptest', 'tilemaptest.rio'))
red, green = (0xFF, 0x00, 0x4D), (0x00, 0xE4, 0x36) # (PICO-8's 8 and 11: sprite 0 red, 1 green)
def png(w, h, color_of):
  def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
  raw = b''.join(b'\x00' + b''.join(bytes(color_of(x, y)) for x in range(w)) for y in range(h))
  return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
os.makedirs(os.path.join(data, 'save'))
open(os.path.join(data, 'save', 't.png'), 'wb').write(png(16, 8, lambda x, y: red if x < 8 else green))
two = ('rinc map 4\nsheet 1 /save/t.png 8\nlayer 1 tiles1 tiles 1\nsize 3 2\noffset 0 0\n00000100----\n----01000000\n'
       'layer 2 tiles2 tiles 1\nsize 2 1\noffset 4 16\n0100----\n')
open(os.path.join(data, 'save', 'two2.rmap'), 'w', newline='').write('rinc map 2\nlayer 1\ntiles /save/t.png 8\nacross 2\nsize 3 2\noffset 0 0\n000001---\n---001000\n') # (of before: not read)
open(os.path.join(data, 'save', 'two.rmap'), 'w', newline='').write(two)
open(os.path.join(data, 'save', 'big.rmap'), 'w', newline='').write('rinc map 4\nsheet 1 a.png 8\nlayer 1 a tiles 1\nsize 30 10\noffset 0 0\n' + ('----' * 30 + '\n') * 10)
open(os.path.join(data, 'save', 'bad.rmap'), 'w', newline='').write('rinc map 4\nsheet 1 a.png 8\nlayer 1 a tiles 1\nsize 1 1\nwxyz\n')
open(os.path.join(data, 'save', 'long.rmap'), 'w', newline='').write('rinc map 4\nsheet 1 a.png 8\nlayer 1 a tiles 1\nsize 1 1\n' + 'x' * 5000 + '\n') # (a line longer than the library's work)
open(os.path.join(data, 'save', 'old.rmap'), 'w', newline='').write('rinc map 1\nsize 3 1\ntiles a.png 8\n01--00\n')
shot = os.path.join(data, 'shot.ppm')
r = subprocess.run([rinc, '-data', data, '-app', 'tilemaptest', '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60)
said = (r.stdout + r.stderr).strip()
if 'maps came through' not in said or 'assert' in said or 'error' in said:
  sys.exit('FAIL: %s' % said)
for want in ('/save/none.rmap: no such file', '/save/big.rmap: needs Blob[600], 1 sheets, 1 layers (has 400, 3, 6)',
             "/save/old.rmap: not a map (its first line isn't rinc map 4) (line 1)", "/save/bad.rmap: a row with a cell that isn't one (line 5)", "/save/long.rmap: couldn't read it all (line 5)",
             '/save/three.rmap: needs Blob[52], 2 sheets, 2 layers (has 400, 3, 1)'):
  if want not in said: sys.exit('FAIL: load\'s log: wanted %r in %r' % (want, said))
# Map and Sheet are classes: an app names only their fields marked * (a literal too); the rest, a
# compile error
for name, code in (('cells', 'import maps as ma\nroom: Blob[10]\nlevel := ma.Map{room = room[], cells = 3}\n'),
                   ('thingCount', 'import maps as ma\nlevel: ma.Map\nlog(level.thingCount)\n'),
                   ('flagCount', 'import maps as ma\nsheets: [1]ma.Sheet\nlog(sheets[0].flagCount)\n')):
  os.makedirs(os.path.join(data, 'apps', 'private'), exist_ok=True)
  open(os.path.join(data, 'apps', 'private', 'private.rio'), 'w', newline='').write(code)
  r = subprocess.run([rinc, '-data', data, '-app', 'private', '-frames', '1'], capture_output=True, text=True, timeout=60)
  if "a field of another module's class, not exported" not in r.stdout + r.stderr:
    sys.exit('FAIL: %s, outside maps: not a compile error: %r' % (name, (r.stdout + r.stderr).strip()))
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
def pixel(x, y): return tuple(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3])
def near(a, b): return all(abs(p - q) <= 8 for p, q in zip(a, b))
white = (0xFF, 0xF1, 0xE8)
checks = [((2, 2), red, 'layer 0, cell 0,0: sprite 0'), ((10, 2), green, 'cell 1,0: sprite 1'), ((18, 2), None, 'cell 2,0: empty'),
          ((2, 10), white, 'cell 0,1: past the sheet, a box'), ((10, 10), green, 'cell 1,1'), ((6, 18), green, 'layer 1, 4 right and 16 down: sprite 1'),
          ((1, 102), red, 'again, 4 on: cell 0,0 half off the left, its right half there'), ((4, 102), green, 'and cell 1,0 from x 4'), ((12, 102), None, 'cell 2,0 empty, from 12'),
          ((162, 2), red, 'things: door.1, its span 2 across: sprite 0'), ((170, 2), green, 'and sprite 1 beside it'), ((182, 32), green, 'player, at 20, 30: sprite 1'),
          ((158, 20), None, 'the thing with no sprite: not drawn'), ((241, 1), red, 'at half size: door.1, sprite 0'), ((245, 1), green, 'and sprite 1, 4 on'), ((250, 15), green, 'player, at 10, 15')]
bad = [(name, pixel(*at)) for at, want, name in checks if (want is None and (near(pixel(*at), red) or near(pixel(*at), green))) or (want is not None and not near(pixel(*at), want))]
if bad: sys.exit('FAIL: drawn: %s' % bad)
print('maps came through')
