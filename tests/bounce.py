"""A press that starts an app isn't the app's till let go, for 4 frames: a worn button's bounce (up a frame,
down again) isn't a press of its own. A starter app starts another on A; A bounces as it starts; then a
real press: the app sees that one alone.

  python tests/bounce.py path/to/rinc work-folder"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
for name, text in (('starter', 'update* :: proc()\n  if pc.btnp(.a) == 1 do pc.launch("presses")\nend\n'),
                   ('presses', 'log("started")\nupdate* :: proc()\n  if pc.btnp(.a) == 1 and pc.btn(.a) == 1 do log("press")\nend\n')):
  os.makedirs(os.path.join(work, 'apps', name))
  open(os.path.join(work, 'apps', name, name + '.rio'), 'w', newline='\n').write(text)
r = subprocess.run([rinc, '-data', work, '-app', 'starter', '-frames', '60', '-hold', 'a 5-14, a 16-20, a 45-47'],
                   capture_output=True, text=True, timeout=60)
lines = [l.strip() for l in r.stdout.split('\n') if l.strip()]
if lines != ['started', 'press']: sys.exit('FAIL: a bounce of the press that started it taken as a press: %r' % lines)
print('the bounce came through')
