"""The files each of studio's apps had lately (rinc's recent library): Paint, Maps, Songs and Sound each
open two files (as Files would: "open /its/path"), then Ctrl+Tab goes back to the first; Ctrl+W closes it
(out of the list), the other opened; and each file's place (moved in one, away and back: where it was); Ctrl+W again, none left: a new one (no path).

  uv run studio/tests/recent.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)"""
import os, shutil, struct, subprocess, sys, tempfile, zlib

here = os.path.dirname(os.path.abspath(__file__))
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')
library = os.path.join(here, '..', '..', 'library')
CTRL_TAB, CTRL_W = '\\x1b[27;5;9~', '\\x17'
RIGHT, DOWN = '\\x1b[C', '\\x1b[B'
# each app's moves in a file, and the place they make (its first numbers, as the app notes it; None: any).
# Paint's: Z too, its sprites made 16x16 (not saved): back, they're 16x16 again, not the file's own 8x8
moves = {'paint': (RIGHT * 2 + DOWN + 'z', [0, 2, 1, 16, 16]), 'maps': (RIGHT * 2 + DOWN, [0, 2, 1]), 'songs': (RIGHT, [None, 1]), 'sound': (RIGHT * 2, [0, 2])} # (Sound: Right moves along the notes)

def png(w, h):
  def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
  raw = b''.join(b'\x00' + bytes([255, 0, 77]) * w for y in range(h))
  return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
snd = 'rinc sound 1\n' + ('10' + '0000' + '24050' * 4 + '00000' * 28 + '\n') * 32
song = 'rinc music 2\nsounds /save/x/s.rsound\nlevers 0 8 100\npattern 4 16\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n0 0 0 8 8 100 1 -\n'
mapText = 'rinc map 4\nsheet 1 /save/x/t.png 8\nlayer 1 a tiles 1\nsize 2 1\noffset 0 0\n0000----\n'
files = {'paint': ('png', lambda: png(16, 8)), 'maps': ('map', lambda: mapText), 'songs': ('mus', lambda: song), 'sound': ('snd', lambda: snd)}

failed = count = 0
def check(name, ok, why):
  global failed, count
  count += 1
  if not ok:
    failed += 1
    print('FAILED: %s\n  %s' % (name, why))

for app, (ext, make) in files.items():
  data = tempfile.mkdtemp(prefix='recent-test-')
  try:
    shutil.copytree(library, os.path.join(data, 'lib')) # (rinc's library, its folders too: lib/ui/...)
    shutil.copytree(os.path.join(here, '..', app), os.path.join(data, 'apps', app))
    os.makedirs(os.path.join(data, 'save', 'x'))
    for name in ('a', 'b'):
      body = make()
      open(os.path.join(data, 'save', 'x', name + '.' + ext), 'wb' if isinstance(body, bytes) else 'w', **({} if isinstance(body, bytes) else {'newline': ''})).write(body)
    open(os.path.join(data, 'save', 'x', 's.rsound'), 'w', newline='').write(snd)
    open(os.path.join(data, 'save', 'x', 't.png'), 'wb').write(png(16, 8))
    def run(args, typed=''):
      r = subprocess.run([rinc, '-data', data] + args + ['-frames', '60'] + (['-type', typed] if typed else []), capture_output=True, text=True, timeout=60)
      return (r.stdout + r.stderr).strip()
    def opened():
      p = os.path.join(data, 'stash', app, 'path')
      return open(p).read() if os.path.exists(p) else ''
    said = ''
    for name in ('a', 'b'): # (each opened as Files opens one: called with its path)
      os.makedirs(os.path.join(data, 'apps', 'caller'), exist_ok=True)
      open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='\n').write(
        'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("%s", "open /save/x/%s.%s")\nend\n' % (app, name, ext))
      said += run(['-app', 'caller'])
    check('%s: the second opened' % app, opened() == '/save/x/b.%s' % ext, '%r %s' % (opened(), said))
    said += run(['-app', app], CTRL_TAB)
    check('%s: Ctrl+Tab, the file before' % app, opened() == '/save/x/a.%s' % ext, '%r %s' % (opened(), said))
    # moved in it, then Ctrl+Tab to the other and back: where it was, again (its place, as noted on opening)
    keys, want = moves[app]
    said += run(['-app', app], keys + CTRL_TAB) # (each Ctrl+Tab a run of its own: quick ones, Ctrl not known to be let go, walk on)
    said += run(['-app', app], CTRL_TAB)
    lines = open(os.path.join(data, 'stash', app, 'recent')).read().split('\n')
    place = next((l.split('\t', 1)[1] for l in lines if l.startswith('/save/x/a.') and '\t' in l), '')
    nums = [int(x) for x in place.split()]
    check('%s: moved, Ctrl+Tab away and back: where it was' % app, opened() == '/save/x/a.%s' % ext and len(nums) >= len(want) and all(w is None or n == w for n, w in zip(nums, want)), '%r %r %r %s' % (opened(), place, lines, said))
    said += run(['-app', app], CTRL_W)
    recent = open(os.path.join(data, 'stash', app, 'recent')).read() if os.path.exists(os.path.join(data, 'stash', app, 'recent')) else ''
    check('%s: Ctrl+W, closed: the other opened, it out of the list' % app, opened() == '/save/x/b.%s' % ext and 'a.' + ext not in recent, '%r %r %s' % (opened(), recent, said))
    said += run(['-app', app], CTRL_W)
    check('%s: Ctrl+W, none left: a new one' % app, opened() == '', '%r %s' % (opened(), said))
  finally:
    shutil.rmtree(data, ignore_errors=True)

print('%d of %d failed' % (failed, count) if failed else 'all %d of the recent files cases came through' % count)
sys.exit(1 if failed else 0)
