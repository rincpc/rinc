"""Paint and Sound called with "open /a/path" (as Files calls the app for a file's kind) open that file.

  uv run studio/tests/opening.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)

Paint: a picture opened, a pixel drawn, and Ctrl+S saves it there (no Files to ask where). Sound: a file of
its own opened, its first note there, and where it was is the file's (its stash says)."""
import os, shutil, struct, subprocess, sys, tempfile, zlib

here = os.path.dirname(os.path.abspath(__file__))
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')
data = tempfile.mkdtemp(prefix='opening-test-')

def put(path, data_):
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'wb') as f: f.write(data_ if isinstance(data_, bytes) else data_.encode())
def get(path):
  path = os.path.join(data, *path.split('/'))
  return open(path, 'rb').read() if os.path.exists(path) else None
caller = 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("%s", "open %s")\nend\n'
def calling(app, path, keys, frames=250):
  put('apps/caller/caller.rio', caller % (app, path))
  return subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', str(frames), '-type', keys], capture_output=True, text=True, timeout=60)
def png(w, h, rgb):  # a picture all of one color
  def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
  raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
  return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

for app in ('paint', 'sound'):
  shutil.copytree(os.path.join(here, '..', app), os.path.join(data, 'apps', app))
failed = 0
def check(ok, why):
  global failed
  print(('ok   ' if ok else 'FAIL ') + why)
  failed += not ok

before = png(8, 8, (0, 0x87, 0x51)) # (PICO-8's dark green, 3)
put('save/pics/p.png', before)
r = calling('paint', '/save/pics/p.png', ' \\x13') # (Space draws at the cursor; Ctrl+S saves)
after = get('save/pics/p.png')
check(after is not None and after != before and get('stash/paint/path') == b'/save/pics/p.png', 'Paint, called to open a picture: it, drawn on and saved there (%s)' % (r.stdout + r.stderr).strip())

line = '10' + '0000' + '24050' + '00000' * 31 # (speed 16, no loop; the first note C4, 36, triangle, volume 5)
put('save/tunes/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32)
r = calling('sound', '/save/tunes/t.rsound', '>') # (a change: then it's stashed, where it was)
check(get('stash/sound/path') == b'/save/tunes/t.rsound' and (get('stash/sound/sounds') or b'').find(b'24050') >= 0, 'Sound, called to open a file of its own: it, its notes there (%s)' % (r.stdout + r.stderr).strip())

shutil.rmtree(data, ignore_errors=True)
print('%d failed' % failed if failed else "all of opening's cases came through")
sys.exit(1 if failed else 0)
