"""python ramps.py path/to/rinc: studio's Ramps, run headless (rinc -type): a file opened as Files
opens one, keys typed, saved (Ctrl+S), and the file as saved checked, line by line. Each case: what it
does, what's typed, and the file wanted after (a file that isn't one: what it says, nothing saved)"""
import os, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
ramps = os.path.join(here, '..', 'ramps')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')
library = os.path.join(here, '..', '..', 'library')
colors = os.path.join(here, '..', '..', 'system', 'colors')
UP, DOWN, LEFT, RIGHT = '\\x1b[A', '\\x1b[B', '\\x1b[D', '\\x1b[C'
ALT_UP, ALT_DOWN, ALT_LEFT, ALT_RIGHT = '\\x1b[1;3A', '\\x1b[1;3B', '\\x1b[1;3D', '\\x1b[1;3C'
DEL, SHIFT_DEL, SAVE, UNDO, TAB, ENTER, WAIT = '\\x1b[3~', '\\x1b[3;2~', '\\x13', '\\x1a', '\\t', '\\n', '\\f'
FILE = 'rinc ramp 1\nsunset: 1 2 8 9 10\nwater: 1 12 7\ngrass: 3 11\n'

def lines(*rows): return 'rinc ramp 1\n' + ''.join(r + '\n' for r in rows)
cases = [
  ('opened and saved: the file as it was', '', FILE),
  ('] and [: the color at the cursor, the palette\'s next and the one before', ']]]' + RIGHT + '[', lines('sunset: 4 1 8 9 10', 'water: 1 12 7', 'grass: 3 11')),
  ('Space: a color after the cursor, the same; Delete: one out (the cursor kept: water\'s third)', RIGHT + ' ' + DOWN + DEL, lines('sunset: 1 2 2 8 9 10', 'water: 1 12', 'grass: 3 11')),
  ('A: a ramp after the one picked, two colors', DOWN + DOWN + 'a', lines('sunset: 1 2 8 9 10', 'water: 1 12 7', 'grass: 3 11', 'ramp4: 1 7')),
  ('A typed a capital (Caps Lock): the same, a ramp', DOWN + DOWN + 'A', lines('sunset: 1 2 8 9 10', 'water: 1 12 7', 'grass: 3 11', 'ramp4: 1 7')),
  ('F: filled between its ends, the palette\'s nearest to the colors between', DOWN + 'f', None),
  ('Enter: renamed (a colon, a dash: a colon ends a name in the file)', ENTER + '\\x08' * 6 + 'deep:sea' + ENTER, lines('deep-sea: 1 2 8 9 10', 'water: 1 12 7', 'grass: 3 11')),
  ('Alt+Right: the color moved along; Alt+Down: the ramp', ALT_RIGHT + ALT_DOWN, lines('water: 1 12 7', 'sunset: 2 1 8 9 10', 'grass: 3 11')),
  ('Shift+Delete: the ramp out', DOWN + SHIFT_DEL, lines('sunset: 1 2 8 9 10', 'grass: 3 11')),
  ('Ctrl+Z: the change undone', ']]' + UNDO, lines('sunset: 2 2 8 9 10', 'water: 1 12 7', 'grass: 3 11')),
  ('C: Colors, called to pick the color (from it: one right, Enter), back with it', 'c' + WAIT * 6 + RIGHT + ENTER + WAIT * 6, lines('sunset: 2 2 8 9 10', 'water: 1 12 7', 'grass: 3 11')),
  ('C, then Esc in Colors: the color as it was', 'c' + WAIT * 6 + RIGHT + '\\x1b' + WAIT * 6, FILE),
]

def run(typed, body):
  data = tempfile.mkdtemp(prefix='ramps-test-')
  try:
    os.makedirs(os.path.join(data, 'save', 'ramp'))
    shutil.copytree(library, os.path.join(data, 'lib'))
    shutil.copytree(ramps, os.path.join(data, 'apps', 'ramps'))
    shutil.copytree(colors, os.path.join(data, 'apps', 'colors')) # (Rinc's, C's picker)
    os.makedirs(os.path.join(data, 'apps', 'caller'))
    path = os.path.join(data, 'save', 'ramp', 'a.rramp')
    with open(path, 'w', newline='') as f: f.write(body)
    with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='\n') as f:
      f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("ramps", "open /save/ramp/a.rramp")\nend\n')
    r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '90', '-type', '\\f' * 4 + typed + SAVE, '-o', os.path.join(data, 'shot.ppm')], capture_output=True, text=True, timeout=60)
    with open(path, newline='') as f: return f.read(), r.stdout + r.stderr
  finally:
    shutil.rmtree(data, ignore_errors=True)

failed = 0
for name, typed, want in cases:
  got, said = run(typed, FILE)
  if want is None: # (F: its ends kept, more colors between, each a palette number)
    row = got.split('\n')[2] if got.count('\n') >= 3 else ''
    nums = row.split(':')[1].split() if ':' in row else []
    ok = row.startswith('water:') and len(nums) > 3 and nums[0] == '1' and nums[-1] == '7' and all(0 <= int(n) < 256 for n in nums)
  else:
    ok = got == want
  print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ': wanted %r, got %r %s' % (want, got, said[-200:])))
  failed += not ok
got, said = run('', 'not a ramp file\n')
ok = got == 'not a ramp file\n'
print(('ok   ' if ok else 'FAIL ') + 'a file that isn\'t one: left as it was' + ('' if ok else ': %r' % got))
failed += not ok
print('all %d of Ramps\' cases came through' % (len(cases) + 1) if not failed else '%d failed' % failed)
sys.exit(1 if failed else 0)
