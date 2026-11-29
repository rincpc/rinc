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
print('a folder library came through' if 'got 42' in out.split('\n') else 'FAIL: a library in a folder, from the card')
