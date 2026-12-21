"""python exportlean.py path/to/rinc work-folder [tools]: an export carries its game, not Rinc's tools. A Rinc
built with the web players or the board's firmware (tools: given when it is) carries them after its program
in its file (tools/tools.cmake: their size and RINCTLS1 at its end), not compiled in, so -export copies the
program alone, then the game's bundle: no 1-2 MB of players and firmware in every game. Exported again from
the export (-runner), the same; and it runs. docs/spec/apps.md#bundles"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
tools = len(sys.argv) > 3 and sys.argv[3] == 'tools'
here = os.path.dirname(os.path.abspath(__file__))
shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
def check(ok, why):
  print(('ok   ' if ok else 'FAIL ') + why)
  if not ok: sys.exit(1)
def export(to, *more):
  r = subprocess.run([rinc, os.path.join(here, '..', 'apps', 'breakout.rio'), '-export', to] + list(more), capture_output=True, text=True, timeout=120)
  check(r.returncode == 0, 'exported %s: %s' % (os.path.basename(to), (r.stdout + r.stderr).strip()))
  return open(to, 'rb').read()
me = open(rinc, 'rb').read()
program = len(me)
if me.endswith(b'RINCTLS1'):
  program = len(me) - 16 - int(me[-16:-8], 16)
check(not tools or program < len(me), "this rinc's tools after its program, not compiled in: %d bytes of %d" % (len(me) - program, len(me)))
ext = os.path.splitext(rinc)[1]
game = export(os.path.join(work, 'game' + ext))
check(game[:program] == me[:program] and game[program:].endswith(b'RINCBUN1'), 'the game: the program, then its bundle')
check(b'RINCTLS1' not in game[program:] and len(game) - program < 200000, 'nothing else: %d bytes past the program (its bundle)' % (len(game) - program))
again = export(os.path.join(work, 'again' + ext), '-runner', os.path.join(work, 'game' + ext))
check(again == game, 'exported from the export (-runner): the same')
r = subprocess.run([os.path.join(work, 'game' + ext), '-frames', '10', '-data', os.path.join(work, 'data')], capture_output=True, text=True, timeout=120)
check(r.returncode == 0, 'the game runs: %s' % (r.stdout + r.stderr).strip())
print('exports came through lean: %d bytes, the program and %d of game' % (len(game), len(game) - program))
