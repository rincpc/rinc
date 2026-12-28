"""python webkeys.py path/to/rinc work-folder: keys pressed on a web page (rinc -web), run in node (webkeys.mjs),
reach the app as pc.key() gives them on every Rinc (docs/spec/input.md#typed-text): any character with
Ctrl or Alt, the character with their bits (Ctrl+= '=' | CTRL, Ctrl+Shift+= '+' | CTRL, Ctrl+0, Ctrl+minus
and the keypad's, Alt+1 (and a Mac's Option+1, by its key), a letter small with Shift's bit, Ctrl+Space,
Ctrl with e acute), none of them typed too or left to the browser (its zoom); plain - and Shift's + typed.
An arrow pressed between frames: pc.pressTime its time as its event had it, not the frame's. The modifiers
as each key's event has them (Shift+End then Shift+Left; a Shift let go unseen isn't held), and a key let go
with Cmd (a Mac sends no let-go for it).
Without node, skipped (77)."""
import os, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
node = shutil.which('node')
if not node: print('no node: skipped'); sys.exit(77)
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
app, page = os.path.join(work, 'keys.rio'), os.path.join(work, 'keys.html')
with open(app, 'w', newline='\n') as f:
  f.write('was := 0.0\ntold := false\nmods := -2\naHeld := -2\nupdate* :: proc()\n  now := pc.appTime()\n  p := pc.pressTime(.right)\n'
          '  if p >= 0.0 and not told\n    told = true\n    log("press between frames", p > was and p < now - 0.003)\n  end\n  was = now\n'
          '  c := pc.key()\n  for c >= 0\n    log("key", c)\n    c = pc.key()\n  end\n'
          '  m := pc.modsHeld()\n  if m != mods\n    mods = m\n    log("mods", m)\n  end\n'
          '  h := pc.keyHeld(\'a\')\n  if h != aHeld\n    aHeld = h\n    log("a held", h)\n  end\nend\n')
r = subprocess.run([rinc, app, '-web', page], capture_output=True, text=True)
if r.returncode: sys.exit('FAIL: rinc -web: ' + r.stdout + r.stderr)
r = subprocess.run([node, os.path.join(here, 'webkeys.mjs'), page], capture_output=True, text=True, timeout=60)
SHIFT, CTRL, ALT = 1 << 22, 1 << 23, 1 << 24
want = ['=' , '+', '0', '-', '-']
want = [ord(c) | CTRL for c in want] + [ord('1') | ALT, ord('1') | ALT, ord('s') | CTRL, ord('z') | CTRL | SHIFT, 32 | CTRL, 0xE9 | CTRL, ord('-'), ord('+'), 0x110001]
# (then the board's case on a page, Shift held: End, then Left, each with Shift; Left with a Shift whose let-go
# the page missed: plain, and Shift no longer held; Cmd+A on a Mac, its A's let-go never sent: let go with Cmd)
want += [0x110005 | SHIFT, 0x110000 | SHIFT, 0x110000]
mods = [int(l.split()[1]) for l in r.stdout.splitlines() if l.startswith('mods ')]
aHeld = [int(l.split()[2]) for l in r.stdout.splitlines() if l.startswith('a held ')]
got = [int(l.split()[1]) for l in r.stdout.splitlines() if l.startswith('key ')]
# (and the arrow pressed, its time as its event had it, 5 ms before the frame took it: pc.pressTime)
if got != want or 'left to the browser' in r.stdout or r.returncode or 'press between frames true' not in r.stdout or \
   mods[-2:] != [SHIFT, 0] or aHeld[-2:] != [1, 0]:
  sys.exit('FAIL: wanted %s, got %s\n%s' % (want, got, r.stdout + r.stderr))
print('web keys came through')
