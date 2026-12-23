"""python version.py path/to/rinc work-folder: where a build came from. rinc -version says Rinc's commit and
Rio's (a + after one built with changes not committed) and when it was built, UTC; an app reads the same
from /sys/version.txt, which /sys lists; and an export's -version-line (Studio's commit, say) comes after
them, in its -version and its /sys/version.txt alike. And a web page's player has its own (with node)."""
import os, re, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, 'reader'))
failed = 0
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok
def run(*args):
  r = subprocess.run(list(args), capture_output=True, text=True, timeout=120)
  return r.returncode, (r.stdout + r.stderr).replace('\r', '')

code, said = run(rinc, '-version')
lines = said.strip().split('\n')
check(code == 0 and len(lines) == 3 and re.fullmatch(r'rinc ([0-9a-f]{7}\+?|unknown)', lines[0]) and
      re.fullmatch(r'rio ([0-9a-f]{7}\+?|unknown)', lines[1]) and re.fullmatch(r'built \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', lines[2]),
      "-version: Rinc's commit, Rio's, when it was built", said)
reader = os.path.join(work, 'reader', 'reader.rio')
open(reader, 'w').write('t: Blob[..512]\n_ = pc.fileRead("/sys/version.txt", t)\nlog(t.asString())\n'
                        'l: Blob[..400]\n_ = pc.dir("/sys", l)\nlog(l.asString())\n')
code, out = run(rinc, reader, '-frames', '2')
check(said.strip() in out, '/sys/version.txt: the same, for an app', out)
check('f version.txt' in out.split('\n'), '/sys lists it', out)

game = os.path.join(work, 'game' + ('.exe' if os.name == 'nt' else ''))
code, out = run(rinc, reader, '-version-line', 'maker 1234567', '-export', game)
code2, said2 = run(game, '-version')
check(code == 0 and code2 == 0 and said2.strip().split('\n') == lines + ['maker 1234567'],
      "an export's -version-line: after Rinc's, in its -version", out + said2)
code, out = run(game, '-frames', '2')
check(said.strip() + '\nmaker 1234567' in out, "and in its /sys/version.txt", out)
node = shutil.which('node') # (the web player: its own build of Rinc, its version as the desktop's)
if node:
  page = os.path.join(work, 'reader.html')
  code, out = run(rinc, reader, '-web', page)
  code2, out2 = run(node, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'webplay.mjs'), page, '2', os.path.join(work, 'shot.ppm'))
  got = out2.replace('\n\n', '\n')
  check(code == 0 and re.search(r'rinc ([0-9a-f]{7}\+?|unknown)\nrio ([0-9a-f]{7}\+?|unknown)\nbuilt \d{4}-', got) is not None,
        "a web page's player: its /sys/version.txt", out + out2)
shutil.rmtree(work, ignore_errors=True)
if failed: sys.exit(1)
print('the version came through')
