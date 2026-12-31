"""Studio's download (tools/export.py), made and run: from Home, each of Rinc's demos it carries opened by
typing its name (Home's find) and Enter; Hello's log line shows it ran, and each draws something. Slim,
with Rinc's runners/ beside it as a release puts them (Rinc's tools/package.py's, from this rinc's tools),
it makes a page and sets up a card, and lists Setup.

  uv run studio/tests/export.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)"""
import os, re, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
studio = os.path.join(here, '..')
rincSrc = os.path.join(studio, '..') # (Rinc's checkout: Studio's in it, since 2026-12-31)
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(rincSrc, 'build-desktop', 'Release', 'rinc.exe')
sys.path.insert(0, os.path.join(studio, 'tools'))
import export
sys.path.insert(0, os.path.join(rincSrc, 'tools'))
import package

def fail(why): sys.exit('export: ' + why)
work = tempfile.mkdtemp(prefix='studio-export-')
r = subprocess.run([sys.executable, os.path.join(studio, 'tools', 'export.py'), '--rinc', rinc, '--rinc-src', rincSrc, '--out', os.path.join(work, 'rinc-studio')], capture_output=True, text=True)
if r.returncode: fail('not made: ' + r.stdout + r.stderr)
game = [os.path.join(work, f) for f in os.listdir(work) if f.startswith('rinc-studio')][0]
said = subprocess.run([game, '-version'], capture_output=True, text=True).stdout.strip().split('\n')
if len(said) != 4 or not said[0].startswith('rinc ') or not re.fullmatch(r'studio ([0-9a-f]{7}\+?|unknown)', said[3]):
  fail("its -version: Rinc's lines, then Studio's commit: %r" % said) # (where a download came from)
demos = export.rincDemos(rincSrc)
for name in demos:
  data, shot = os.path.join(work, 'data-' + name), os.path.join(work, name + '.ppm')
  os.makedirs(os.path.join(data, 'settings')) # (welcomed already: home's welcome, once a machine, is Rinc's tests/welcome.py's)
  open(os.path.join(data, 'settings', 'welcomed'), 'w').write('1')
  r = subprocess.run([game, '-data', data, '-frames', '200', '-type', '\\w' + name + '\\w\\n', '-o', shot], capture_output=True, text=True, timeout=120)
  said = r.stdout + r.stderr
  if r.returncode or 'no app of this name' in said or 'error' in said.lower(): fail('%s: %s' % (name, said))
  px = open(shot, 'rb').read()[-320 * 240 * 3:]
  if len(set(px[i:i + 3] for i in range(0, len(px), 3))) < 3: fail(name + ': nothing drawn')
# Rinc's runners/ beside it, as the release puts them: a page made, a card set up, and Setup among its apps
_, tools = package.sections(open(rinc, 'rb').read())
if not tools: fail("this rinc hasn't its tools (the web players, the board's files) to put in runners/")
if len(open(game, 'rb').read()) > len(package.sections(open(rinc, 'rb').read())[0]) + 3000000: fail('the tools in the program too (slim, they belong in runners/)')
for where, data in package.toolFiles(tools):
  os.makedirs(os.path.dirname(os.path.join(work, where)), exist_ok=True)
  open(os.path.join(work, where), 'wb').write(data)
app = os.path.join(work, 'game', 'game.rio')
os.makedirs(os.path.dirname(app))
open(app, 'w').write('draw* :: proc()\n  pc.cls(3)\nend\n')
r = subprocess.run([game, app, '-web', os.path.join(work, 'game.html')], capture_output=True, text=True, timeout=120)
if r.returncode or not os.path.exists(os.path.join(work, 'game.html')): fail("no page made (Rinc's web players, its tools): " + r.stdout + r.stderr)
r = subprocess.run([game, '-setup-board', '-to', os.path.join(work, 'card')], capture_output=True, text=True, timeout=120)
if r.returncode or not os.path.isdir(os.path.join(work, 'card', 'rinc', 'apps')): fail("no card set up (the board's files, its tools): " + r.stdout + r.stderr)
if 'setup' not in export.SYSTEM: fail('Setup not among its apps')
shutil.rmtree(work, ignore_errors=True)
print("Studio's download came through: %d of Rinc's demos in it, each opened from Home" % len(demos))
