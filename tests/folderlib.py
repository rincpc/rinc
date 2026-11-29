"""A library in a folder (as Rinc's ui is: lib/ui/ui.rio and its parts), from the card: import finds its
entry file, lib/<name>/<name>.rio, and its include its parts, from its own folder.

  python tests/folderlib.py path/to/rinc work-folder"""
import os, shutil, subprocess, sys

rinc, work = sys.argv[1], sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='\n') as f: f.write(text)
put('lib/twopart/twopart.rio', '# twopart: a library of two files\ninclude "parts/more.rio"\nhello* :: proc() -> Int do return more() + 1\n')
put('lib/twopart/parts/more.rio', 'more :: proc() -> Int do return 41\n')
put('apps/user/user.rio', 'import twopart\nlog("got", twopart.hello())\n')
r = subprocess.run([rinc, '-data', work, '-app', 'user', '-frames', '2'], capture_output=True, text=True, timeout=60)
out = (r.stdout + r.stderr).replace('\r', '')
print(out.strip())
ok = 'got 42' in out.split('\n')
# and many files at once: an app of 10, a card library of 11 (past 16, Rinc's room once: a reader each)
for i in range(10):
  put('lib/wide/parts/p%d.rio' % i, 'w%d :: proc() -> Int do return %d\n' % (i, i))
put('lib/wide/wide.rio', ''.join('include "parts/p%d.rio"\n' % i for i in range(10)) + 'sum* :: proc() -> Int do return ' + ' + '.join('w%d()' % i for i in range(10)) + '\n')
for i in range(9):
  put('apps/big/parts/q%d.rio' % i, 'q%d :: proc() -> Int do return %d\n' % (i, i * 10))
put('apps/big/big.rio', 'import wide\n' + ''.join('include "parts/q%d.rio"\n' % i for i in range(9)) + 'log("sum", wide.sum() + ' + ' + '.join('q%d()' % i for i in range(9)) + ')\n')
r = subprocess.run([rinc, '-data', work, '-app', 'big', '-frames', '2'], capture_output=True, text=True, timeout=60)
out = (r.stdout + r.stderr).replace('\r', '')
print(out.strip())
ok = ok and 'sum 405' in out.split('\n')
print('a folder library came through' if ok else 'FAIL: a library in a folder, or many files, from the card')
