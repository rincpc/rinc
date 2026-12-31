"""Where Files starts when Paint, Sound or Songs calls it to open (Ctrl+O), or to pick a file of another
app's (Songs' sounds, Ctrl+T): with nothing opened yet, the app's own folder; after a file's opened (as
Files opens one: "open /its/path"), that file's folder, kept in the stash (the app run again: there still);
for Songs' sounds, their file's folder. (Maps': tests/maps.py.) Files' own stash says where it started.

  uv run studio/tests/folders.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)"""
import os, shutil, struct, subprocess, sys, tempfile, zlib

here = os.path.dirname(os.path.abspath(__file__))
studio = os.path.join(here, '..')
files = os.path.join(here, '..', '..', 'system', 'files')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')
CTRL_O, CTRL_T = '\\x0f', '\\x14'

def png(w, h):
  def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
  raw = b''.join(b'\x00' + b'\xff\x00\x4d' * w for y in range(h))
  return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
sound = 'rinc sound 1\n' + ('10' + '0000' + '24050' * 4 + '00000' * 28 + '\n') * 32
song = 'rinc music 1\nsounds /tunes/t.rsound\n00 -- -- -- -\n'

def fresh():
  data = tempfile.mkdtemp(prefix='folders-test-')
  for app in ('paint', 'sound', 'songs'):
    shutil.copytree(os.path.join(studio, app), os.path.join(data, 'apps', app))
  shutil.copytree(files, os.path.join(data, 'apps', 'files'))
  put(data, 'art/a.png', png(16, 16))
  put(data, 'tunes/t.rsound', sound)
  put(data, 'songs/s.rsong', song)
  return data
def put(data, path, b):
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'wb') as f: f.write(b if isinstance(b, bytes) else b.encode())
def run(data, app, typed, frames=30):
  r = subprocess.run([rinc, '-data', data, '-app', app, '-frames', str(frames), '-type', typed], capture_output=True, text=True, timeout=60)
  return (r.stdout + r.stderr).strip()
def place(data):
  p = os.path.join(data, 'stash', 'files', 'place')
  return open(p).read() if os.path.exists(p) else None

failed = 0
def check(name, want, data, said):
  global failed
  ok = place(data) == want and not said
  failed += not ok
  print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ': wanted %r, got %r %s' % (want, place(data), said)))

cases = [('paint', '/art/a.png', '/save/paint', '/art'),
         ('sound', '/tunes/t.rsound', '/save/sound', '/tunes'),
         ('songs', '/songs/s.rsong', '/save/music', '/songs')]
for app, path, own, there in cases:
  data = fresh()
  check('%s, nothing opened: Ctrl+O starts in %s' % (app, own), own, data, run(data, app, CTRL_O))
  shutil.rmtree(data, ignore_errors=True)
  data = fresh()
  put(data, 'apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("%s", "open %s")\nend\n' % (app, path))
  said = run(data, 'caller', '', 250) # (opened as Files opens it; kept in the stash, 3 seconds on)
  said += run(data, app, CTRL_O)
  check('%s, %s opened from Files (run again): Ctrl+O starts in %s' % (app, path, there), there, data, said)
  shutil.rmtree(data, ignore_errors=True)

data = fresh()
put(data, 'apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /songs/s.rsong")\nend\n')
check("music, Ctrl+T: starts in its sounds' folder", '/tunes', data, run(data, 'caller', CTRL_T))
shutil.rmtree(data, ignore_errors=True)

print('%d of %d failed' % (failed, len(cases) * 2 + 1) if failed else 'all %d of the folder cases came through' % (len(cases) * 2 + 1))
sys.exit(1 if failed else 0)
