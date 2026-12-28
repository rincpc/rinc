"""python checkstop.py path/to/rinc path/to/system work-folder: a check (pc.checkRio) stops as new input
comes (rinc_inputPoll: here, -type's next key, as time passes, a \\f each poll), gives way to it, and
leaves nothing behind: pc.checkRio says 1, the key is the app's at once, the last check's error is kept,
and the next check finds what one never stopped finds. Then Edit: a key during its check stops it (no
mark yet, the key done at once), and it checks again once the user pauses; Sys+Tab during its check
switches at once, not after it; and a file opened (Ctrl+Tab) waits for the pause, as an edit does.
docs/spec/apps.md#the-editor"""
import os, shutil, subprocess, sys

rinc, system, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
failed = 0
def check(ok, why):
  global failed
  print(('ok   ' if ok else 'FAIL ') + why)
  failed += not ok
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='\n', encoding='utf-8') as f: f.write(text)
def run(app, frames, keys='', shot=None, ctrl=0):
  r = subprocess.run([rinc, '-data', work, '-app', app, '-frames', str(frames)] + (['-type', keys] if keys else []) + (['-o', shot] if shot else []) +
                     (['-ctrl', str(ctrl)] if ctrl else []),
                     capture_output=True, text=True, timeout=120)
  return (r.stdout + r.stderr).replace('\r', '')
WAIT = '\\f'

# a game big enough for a check to ask many times whether to stop: a library imported, many procs, an
# error near its end
GAME = 'import maps as m\n\nlevel: m.Map\n' + ''.join('p%d :: proc(a: Int) -> Int\n  b := a\n  for i in 0..<a\n    if b > %d\n      b = b * 3 - i\n    end\n  end\n  return b\nend\n' % (i, i) for i in range(120)) + 'count: Int = "three"\nlog(p119(2))\n'
ERROR_LINE = GAME.count('\n') - 1
CHECKER = '''room: Blob[94208]
src: Blob[..32768]
ep: Blob[..200]
em: Blob[..200]
game := "/apps/game/game.rio"
step :: proc(what: String, r: Int)
  ep.clear()
  em.clear()
  e := pc.appError(ep, em, true)
  log(what, r, e.line, em.asString())
end
_ = pc.fileRead(game, src)
done := false
update* :: proc()
  if done do return
  done = true
  step("STOPPED", pc.checkRio(game, game, src.asString(), room[])) # (x comes as it's checked)
  step("WHOLE", pc.checkRio(game, game, src.asString(), room[])) # (y waits for x to be taken: none comes)
  log("KEY", pc.key())
  step("KEPT", pc.checkRio(game, game, src.asString(), room[])) # (y comes: stopped, the last error kept)
  log("KEY", pc.key())
  step("AGAIN", pc.checkRio(game, game, src.asString(), room[]))
end
'''
shutil.rmtree(work, ignore_errors=True)
put('apps/game/game.rio', GAME)
put('apps/checker/checker.rio', CHECKER)
said = run('checker', 3, WAIT * 3 + 'x\\w' + WAIT * 3 + 'y')
lines = [l for l in said.split('\n') if l.split(' ')[0] in ('STOPPED', 'WHOLE', 'KEY', 'KEPT', 'AGAIN')]
error = 'WHOLE -1 %d ' % ERROR_LINE
whole = [l for l in lines if l.startswith('WHOLE ')]
check(len(whole) == 1 and whole[0].startswith(error) and 'mismatch' in whole[0], 'the whole check, nothing coming: its error (%r)' % whole)
want = ['STOPPED 1 0 ', whole[0] if whole else '?', 'KEY 120', 'KEPT 1 ' + (whole[0][len('WHOLE -1 '):] if whole else '?'), 'KEY 121', 'AGAIN' + (whole[0][len('WHOLE'):] if whole else '?')]
check(lines == want, 'a check stopped as a key comes: 1, the key the app\'s at once, the last error kept, the next whole as before (%r)' % lines)
plain = [l for l in run('checker', 3).split('\n') if l.startswith('AGAIN ')]
check(plain == [want[-1]], 'the same check, never stopped, finds the same (%r)' % plain)

# Edit: a project of the game's file, with the other app to switch to (Sys+Tab)
for app in ('edit', 'files'):
  shutil.copytree(os.path.join(system, app), os.path.join(work, 'apps', app))
put('projects/big/big.rio', GAME)
put('projects/big/parts/a.rio', 'early :: 1\n')
put('apps/other/other.rio', 'log("other runs")\nupdate* :: proc()\nend\n')
put('settings/active', 'big+')
def gutter(shot): # (the colors down the slim gutter, x = 1: the cursor's line, and the error's once it's marked)
  data = open(shot, 'rb').read()
  w, h = (int(v) for v in data.split(b'\n', 1)[0].split()[1:3])
  body = data[data.index(b'255\n') + 4:]
  return {body[(y * w + 1) * 3:(y * w + 1) * 3 + 3] for y in range(h)}
END = '\\x1b[1;5F' # (Ctrl+End, first: the error's line on the screen)
def edit(frames, keys='', ctrl=0):
  shot = os.path.join(work, 'edit.ppm')
  if os.path.exists(shot): os.remove(shot)
  said = run('edit', frames, END + keys, shot, ctrl)
  return gutter(shot), said
unmarked, _ = edit(20) # (before its check: none yet, 0.6 s after it opened)
marked, _ = edit(120)
mark = marked - unmarked
check(len(mark) == 1, 'Edit marks the error once its check is done (%d new colors)' % len(mark))
# a key (Right) during the check (due at 0.6 s, frame 37 or so; the key once 55 frames have passed,
# but checking, a \f a poll): stopped, nothing marked at frame 60; once paused, it's checked again
RIGHT = '\\x1b[C'
seen, _ = edit(60, WAIT * 55 + RIGHT)
check(mark and not (mark & seen), 'a key during Edit\'s check: stopped, nothing marked yet, the key done at once')
seen, _ = edit(140, WAIT * 55 + RIGHT)
check(mark and mark <= seen, 'then checked again, once the user pauses: marked')
# Sys+Tab during the check: to the app before, at once (frame 50), not after the check (frame 56)
put('stash/rinc/recent', 'other\n')
_, said = edit(50, WAIT * 55 + '\\st')
check('other runs' in said, 'Sys+Tab during Edit\'s check: the app before, at once (%r)' % said[-200:])
# opening a file counts as activity: its check waits for the pause, as after an edit. Ctrl+Tab's list,
# Ctrl held till frame 50: letting go opens the file before (no key then: frame 50 on, not marked at 62,
# marked by 150)
put('stash/rinc/recent', '')
run('edit', 5, END) # (big.rio, its place kept)
put('apps/opener/opener.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("edit", "open /projects/big/parts/a.rio")\nend\n')
CTRL_TAB = '\\x1b[27;5;9~'
for frames, marks in ((62, False), (150, True)):
  run('opener', 5) # (a.rio: Ctrl+Tab's file before is big.rio)
  seen, _ = edit(frames, CTRL_TAB, 50)
  if marks: check(mark and mark <= seen, 'then checked, once paused: marked')
  else: check(mark and not (mark & seen), 'a file opened (Ctrl+Tab\'s list, Ctrl let go): its check waits for a pause, not marked at once')
print('%d failed' % failed if failed else "Edit's check gives way to input")
sys.exit(1 if failed else 0)
