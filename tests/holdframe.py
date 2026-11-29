"""pc.holdFrame: a frame not shown, the one before staying on the screen; never two held in a row (the
second shown). The app clears the screen to its frame's number, color 10 times it: what -o saves is the
frame shown.

  python tests/holdframe.py path/to/rinc work-folder"""
import os, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(work, exist_ok=True)
def shown(holds, frames=5):
  app = os.path.join(work, 'hold.rio')
  with open(app, 'w', newline='\n') as f:
    f.write('frame := 0\ndraw* :: proc()\n  frame += 1\n  pc.cls(frame * 10)\n  if ' + (' or '.join('frame == %d' % h for h in holds) or 'false') + ' do pc.holdFrame()\nend\n')
  shot = os.path.join(work, 'hold.ppm')
  if os.path.exists(shot): os.remove(shot)
  subprocess.run([rinc, app, '-frames', str(frames), '-o', shot], capture_output=True, text=True, timeout=60)
  if not os.path.exists(shot): return b'none'
  data = open(shot, 'rb').read()
  return data[data.index(b'255\n') + 4:][:3]
def colorOf(n):
  return shown([], n)
cases = [
  ('none held: the last frame shown', [], 5),
  ('the last held: the one before it shown', [5], 4),
  ('two in a row asked: the second shown anyway', [4, 5], 5),
  ('one held, then one not: that one shown', [4], 5),
]
failed = 0
for name, holds, want in cases:
  got = shown(holds)
  if got == b'none' or got != colorOf(want):
    failed += 1
    print('FAIL %s' % name)
  else:
    print('ok   %s' % name)
print('held frames came through' if not failed else '%d failed' % failed)
