"""python webkeys.py path/to/rinc work-folder: keys pressed on a web page (rinc -web), run in node (webkeys.mjs),
reach the app as pc.key() gives them on every Rinc (docs/spec/input.md#typed-text): any character with
Ctrl or Alt, the character with their bits (Ctrl+= '=' | CTRL, Ctrl+Shift+= '+' | CTRL, Ctrl+0, Ctrl+minus
and the keypad's, Alt+1 (and a Mac's Option+1, by its key), a letter small with Shift's bit, Ctrl+Space,
Ctrl with e acute), none of them typed too or left to the browser (its zoom); plain - and Shift's + typed.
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
  f.write('update* :: proc()\n  c := pc.key()\n  for c >= 0\n    log("key", c)\n    c = pc.key()\n  end\nend\n')
r = subprocess.run([rinc, app, '-web', page], capture_output=True, text=True)
if r.returncode: sys.exit('FAIL: rinc -web: ' + r.stdout + r.stderr)
r = subprocess.run([node, os.path.join(here, 'webkeys.mjs'), page], capture_output=True, text=True, timeout=60)
SHIFT, CTRL, ALT = 1 << 22, 1 << 23, 1 << 24
want = ['=' , '+', '0', '-', '-']
want = [ord(c) | CTRL for c in want] + [ord('1') | ALT, ord('1') | ALT, ord('s') | CTRL, ord('z') | CTRL | SHIFT, 32 | CTRL, 0xE9 | CTRL, ord('-'), ord('+')]
got = [int(l.split()[1]) for l in r.stdout.splitlines() if l.startswith('key ')]
if got != want or 'left to the browser' in r.stdout or r.returncode:
  sys.exit('FAIL: wanted %s, got %s\n%s' % (want, got, r.stdout + r.stderr))
print('web keys came through')
