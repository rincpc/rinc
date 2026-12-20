"""python fitpaths.py path/to/rinc work-folder: an app (Fly: it imports a library module, and has native procs)
measured as rinc -m measures it, however its sources come: run from a folder on the host, from the data folder's
apps with the library built in, and with the data folder's own copy of the library (as a card has it). The same,
line for line, each time; and its native procs' machine code counted, as the board makes it. (The library's
files and a host app's were once named differently in the app's tables, and the code packed only when the room
ran short, so Maps fit with the built-in library and not with a card's; and the desktop counted no machine code,
so an app with native procs fit on the desktop and not on the board.)"""
import os, re, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

def fail(why): sys.exit('fit paths: ' + why)

shutil.rmtree(work, ignore_errors=True)
data = os.path.join(work, 'data')
app = os.path.join(data, 'apps', 'fitz')
os.makedirs(app)
shutil.copy(os.path.join(root, 'apps', 'fly.rio'), os.path.join(app, 'fitz.rio'))
def measured(*args):
  shutil.rmtree(os.path.join(data, 'cache'), ignore_errors=True) # (each compiled, not started from the one before's image)
  r = subprocess.run([rinc, '-data', data, '-m'] + list(args), capture_output=True, text=True, timeout=120)
  out = r.stdout + r.stderr
  lines = [l for l in out.splitlines() if l.startswith('  ')]
  if r.returncode or not any(l.split()[0] == 'free' for l in lines): fail('%s: not measured:\n%s' % (' '.join(args), out))
  return lines, out
host, hostOut = measured(os.path.join(app, 'fitz.rio'))
builtIn, _ = measured('-app', 'fitz')
shutil.copytree(os.path.join(root, 'library'), os.path.join(data, 'lib'))
card, _ = measured('-app', 'fitz')
for name, lines in (('from the data folder, the library built in', builtIn), ("from the data folder, the library its own copy", card)):
  if lines != host:
    fail('%s, against from the host:\n' % name + '\n'.join('  %-40s | %s' % (a, b) for a, b in zip(host, lines) if a != b))
native = re.search(r'native code\s+(\d+)', hostOut)
if not native or int(native.group(1)) == 0: fail("Fly's native procs: no machine code counted:\n" + hostOut)
print('fit paths: the same from the host, the data folder, and a copy of the library (%s bytes free, %s of machine code)' %
      (re.search(r'free\s+(\d+)', hostOut).group(1), native.group(1)))
