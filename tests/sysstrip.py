"""The overlay's words for newcomers. The system key's strip, while it's held: what each key with it does,
the keys' names in the strip's accent (its yellow edge's color), on the strip itself: not as caps, filled with
the letters cut out, which is how a button's badge (Ⓐ, an abstract button) is drawn. Esc's first. And the first time on a
machine a game reads a button with no controller: a word on which keys they are and where that's said
again (Help: Start here), once (settings/buttons-told), and never in an app the letters type in (home).
docs/spec/running.md

  python tests/sysstrip.py path/to/rinc path/to/rinc-repo work-folder"""
import os, shutil, subprocess, sys

rinc, repo, work = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
GAME = os.path.join(repo, 'apps', 'breakout.rio') # (it reads Ⓐ from its first frame)
failed = 0
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok
def shot(app, hold, args=()): # (the screen as shown, the overlay over it: -hold with sys)
  out = os.path.join(work, 'shot.ppm')
  subprocess.run([rinc, '-data', work] + list(args) + [app, '-frames', '30', '-hold', hold, '-o', out], capture_output=True, timeout=60)
  data = open(out, 'rb').read()
  rgb = data[data.index(b'255\n') + 4:]
  return lambda x, y: rgb[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]

shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, 'settings'))
open(os.path.join(work, 'settings', 'buttons-told'), 'w').write('1') # (told already: the strip alone)
at = shot(GAME, 'sys 5-29')
key = [at(x, y) for y in range(230, 240) for x in range(2, 23)] # (Esc: 21 wide, 10 high)
accent, strip = at(160, 229), at(1, 235) # (the strip's edge, its top row; and the strip, before Esc)
inked = key.count(accent)
check(0 < inked < len(key) * 35 // 100 and inked + key.count(strip) == len(key), "the strip: Esc's name in the accent, not a key's cap",
      '%d of its %d pixels the accent, %d the strip' % (inked, len(key), key.count(strip)))

told = lambda at: at(1, 230) != at(300, 230) and at(150, 230) == at(1, 230) # (the word's box, across most of the bottom)
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
check(told(shot(GAME, 'sys 999-999')), "a game's button read, the first time: the keys said")
check(os.path.exists(os.path.join(work, 'settings', 'buttons-told')) and not told(shot(GAME, 'sys 999-999')), 'the next time: not again')
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
check(not told(shot(os.path.join(repo, 'system', 'home', 'home.rio'), 'sys 999-999')), "home (its letters type): not said")

if failed: sys.exit('%d failed' % failed)
print('the strip came through')
