"""A terminal's keys, as Rinc reads them (rinc -type; the board's serial port the same): Esc whole, as kitty
(ESC [ 27 u) and xterm's modifyOtherKeys (ESC [ 27 ; 1 ; 27 ~) send it, so it's no lone ESC waiting for
what comes next; and a lone ESC still Esc, then what follows.

  python tests/termkeys.py path/to/rinc work-folder"""
import os, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(work, exist_ok=True)
app = os.path.join(work, 'keys.rio')
with open(app, 'w', newline='\n') as f:
  f.write('update* :: proc()\n  k := pc.key()\n  for k >= 0\n    log("key", k)\n    k = pc.key()\n  end\nend\n')
cases = [
  ("kitty's Esc", '\\x1b[27u', ['key 27']),
  ("xterm's Esc", '\\x1b[27;1;27~', ['key 27']),
  ("kitty's Esc, then a letter", '\\x1b[27ua', ['key 27', 'key 97']),
  ('a lone ESC, then a letter', '\\ea', ['key 27', 'key 97']),
]
failed = 0
for name, typed, want in cases:
  r = subprocess.run([rinc, app, '-frames', '6', '-type', typed], capture_output=True, text=True, timeout=60)
  got = [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]
  if got != want:
    failed += 1
    print('FAIL %s: wanted %s, got %s' % (name, want, got))
  else:
    print('ok   %s' % name)
print("a terminal's keys came through" if not failed else '%d failed' % failed)
