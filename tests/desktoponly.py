"""python desktoponly.py path/to/rinc work-folder: an app of the desktop's only (desktop.txt in its folder:
Setup, which needs the desktop module) is listed where the desktop module is, and not elsewhere. A page
(rinc -web, run in node: webplay.mjs) has no desktop module, so its list leaves the app out, as a board's
would, though the bundle carries it; the desktop's lists it. Both through appfiles.list, Home's list. And
pc.moduleSource("desktop") says which: its source here, -1 there. Without node or the web player, skipped (77)."""
import os, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
rinc, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
node = shutil.which('node')
if not node: print('no node: skipped'); sys.exit(77)
shutil.rmtree(work, ignore_errors=True)
def check(ok, why, more=''):
  print(('ok   ' if ok else 'FAIL ') + why + ('' if ok else ': ' + more))
  if not ok: sys.exit(1)
for name, src in (('lister', 'import appfiles\nout: Blob[..2000]\nn := appfiles.list(out)\nprobe: Blob[..1]\n'
                             'log("listed: ", out[].asString(), " desktop module: ", pc.moduleSource("desktop", probe) >= 0)\n'
                             'draw* :: proc()\n  pc.cls(0)\nend\n'),
                  ('deskapp', 'import desktop\ndraw* :: proc()\n  pc.cls(1)\nend\n'), ('plain', '# Plain: an app any Rinc lists\ndraw* :: proc()\n  pc.cls(2)\nend\n')):
  os.makedirs(os.path.join(work, name))
  open(os.path.join(work, name, name + '.rio'), 'w').write(src)
open(os.path.join(work, 'deskapp', 'desktop.txt'), 'w').write('needs the desktop module\n')
# the desktop: installed in storage, listed
data = os.path.join(work, 'data')
for name in ('deskapp', 'plain'):
  r = subprocess.run([rinc, '-data', data, '-install', os.path.join(work, name) + '/'], capture_output=True, text=True, timeout=60)
  check(r.returncode == 0, 'installed %s' % name, r.stdout + r.stderr)
r = subprocess.run([rinc, os.path.join(work, 'lister', 'lister.rio'), '-data', data, '-frames', '2'], capture_output=True, text=True, timeout=60)
out = r.stdout + r.stderr
check('deskapp' in out and 'plain' in out and 'desktop module:  true' in out, "the desktop: the desktop's app listed, and its module here", out[-300:])
# a page: the same apps in its bundle, no desktop module
page = os.path.join(work, 'page.html')
r = subprocess.run([rinc, os.path.join(work, 'lister', 'lister.rio'), os.path.join(work, 'deskapp', 'deskapp.rio'), os.path.join(work, 'plain', 'plain.rio'),
                    '-home', 'lister', '-web', page], capture_output=True, text=True, timeout=120)
if r.returncode and 'web player' in r.stderr: print('no web player: skipped'); sys.exit(77)
check(r.returncode == 0, 'a page made', r.stdout + r.stderr)
r = subprocess.run([node, os.path.join(here, 'webplay.mjs'), page, '5', os.path.join(work, 'page.ppm')], capture_output=True, text=True, timeout=120)
out = r.stdout + r.stderr
check('listed:' in out and 'plain' in out and 'deskapp' not in out and 'desktop module:  false' in out,
      "a page (no desktop module, as a board): the desktop's app left out, the plain one listed", out[-400:])
print('desktop-only apps came through')
