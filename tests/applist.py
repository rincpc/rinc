"""python applist.py path/to/rinc work-folder: appfiles.list(out), the apps a line each (docs/spec/apps.md#finding-apps):
its name, a tab and its first line after the # (nothing, for one that doesn't start with #), in order of
name ignoring case, a project after its app, home left out (settings:home, here the lister); and as many whole
lines as fit, never part of one, with how many apps there are all the same."""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
put('apps/Beta/Beta.rio', '#   Beta: the second\nlog(2)\n')
put('apps/alpha/alpha.rio', '# Alpha: the first\nlog(1)\n')
put('projects/alpha/alpha.rio', '# Alpha, in work\nlog(1)\n')
put('apps/gamma/gamma.rio', 'log(3) # (no first line of #)\n')
put('apps/rinc/themes/plain.theme.rio', '# Plain\n') # (the system's own folder: its themes, no app)
put('settings/home', 'lister')
put('apps/lister/lister.rio', '''import appfiles
all: Blob[..1024]
n := appfiles.list(all)
log("ALL", n)
log(all.asString())
few: Blob[..48]
m := appfiles.list(few)
log("FEW", m, few.len())
log(few.asString())
''')
r = subprocess.run([rinc, '-data', work, '-app', 'lister', '-frames', '1'], capture_output=True, text=True, timeout=60)
out = (r.stdout + r.stderr).replace('\r', '')
want = ['ALL 4', 'alpha\tAlpha: the first', 'alpha+\tAlpha, in work', 'Beta\tBeta: the second', 'gamma\t',
        'FEW 4 45', 'alpha\tAlpha: the first', 'alpha+\tAlpha, in work'] # (48 bytes: two lines, 23 and 22, not part of the third)
got = [l for l in out.split('\n') if l]
if got != want: sys.exit('appfiles.list: got\n%r\nwanted\n%r' % (got, want))
print('the app list came through')
