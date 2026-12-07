"""Sys+R: the app started again as it was left, its stash kept; Sys+Shift+R: from scratch, its stash dropped
(harder to press by mistake: it loses what the app kept). An app that logs what its stash held, then
keeps something there: started again by each.

  python tests/sysr.py path/to/rinc work-folder"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, 'apps', 'kept'))
open(os.path.join(work, 'apps', 'kept', 'kept.rio'), 'w', newline='\n').write(
  'got: Blob[..8]\nlog("stash", pc.fileRead("stash:k", got))\n_ = pc.fileWrite("stash:k", "x")\ndraw* :: proc() do pc.cls(0)\n')
failed = 0
for keys, want, what in (('\\w\\sr', ['stash -1', 'stash 1'], 'Sys+R: started again, its stash kept'),
                         ('\\w\\sR', ['stash -1', 'stash -1'], 'Sys+Shift+R: started from scratch, its stash dropped')):
  shutil.rmtree(os.path.join(work, 'stash'), ignore_errors=True)
  r = subprocess.run([rinc, '-data', work, '-app', 'kept', '-frames', '30', '-type', keys], capture_output=True, text=True, timeout=60)
  got = [l.strip() for l in r.stdout.split('\n') if l.startswith('stash')]
  ok = got == want
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': %r' % (r.stdout + r.stderr)))
  failed += not ok
print('Sys+R came through' if not failed else '%d failed' % failed)
sys.exit(1 if failed else 0)
