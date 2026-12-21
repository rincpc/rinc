"""python turbo.py path/to/rinc work-folder: turbo, as fast as the computer goes, not the board. The turbo
setting (settings:turbo, "on") turns board speed off on the desktop and the web (each app's start reads it);
an export made with -turbo carries it in its bundle, as a default: the player's own setting wins. rinc -board
runs headless as a window does (board speed, unless the setting's on), and says each frame's board time
at the end, only at board speed; -turbo, never board speed. docs/spec/apps.md#settings"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
def check(ok, why):
  print(('ok   ' if ok else 'FAIL ') + why)
  if not ok: sys.exit(1)
app = os.path.join(work, 'busy.rio')
open(app, 'w').write('draw* :: proc()\n  for i in 0..<40 do pc.rect({0, 0}, {320, 240}, i % 16)\nend\n')
def board(program, *args, setting=None): # (at board speed: its frames' board time said, at the end)
  data = os.path.join(work, 'data%d' % len(os.listdir(work)))
  if setting is not None:
    os.makedirs(os.path.join(data, 'settings'))
    open(os.path.join(data, 'settings', 'turbo'), 'w').write(setting)
  r = subprocess.run([program] + list(args) + ['-frames', '20', '-board', '-data', data], capture_output=True, text=True, timeout=120)
  check(r.returncode == 0, 'ran: %s' % (r.stdout + r.stderr).strip()[-300:])
  return 'frame: update' in r.stdout + r.stderr
check(board(rinc, app), 'rinc -board: board speed')
check(not board(rinc, app, setting='on'), 'the turbo setting on: as fast as the computer goes')
check(board(rinc, app, setting='off'), 'the turbo setting off: board speed')
ext = os.path.splitext(rinc)[1]
fast, plain = os.path.join(work, 'fast' + ext), os.path.join(work, 'plain' + ext)
for to, more in ((fast, ['-turbo']), (plain, [])):
  r = subprocess.run([rinc, app, '-export', to] + more, capture_output=True, text=True, timeout=120)
  check(r.returncode == 0, 'exported %s' % os.path.basename(to))
check(not board(fast), 'exported with -turbo: turbo, nothing given')
check(board(fast, setting='off'), "exported with -turbo, the player's setting off: board speed (theirs wins)")
check(board(plain), 'exported without: board speed')
page = os.path.join(work, 'fast.html')
r = subprocess.run([rinc, app, '-web', page, '-turbo'], capture_output=True, text=True, timeout=120)
if r.returncode == 0: # (its bundle, base64 in the page: RINCBUN1 first)
  import base64, re
  found = re.search(r'UklOQ0JVTjE[A-Za-z0-9+/=]*', open(page, encoding='utf-8').read())
  check(found and b'settings/turbo' in base64.b64decode(found.group(0)), "a page with -turbo: its bundle carries the setting (the web reads it as the desktop does)")
else:
  check('web player' in r.stderr, 'a page: no web player in this rinc')
print('turbo came through')
