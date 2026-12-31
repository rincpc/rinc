"""Rinc Studio as one program to download and run: Rinc with the system apps and Studio's apps in it, its docs
and the tutorials as help, starting at home, keeping its files where Rinc does (its storage folder "rinc").
Made with Rinc's own -export (docs/guide/desktop.md, exported games): a bundle after a copy of rinc.

  python studio/tools/export.py --rinc path/to/rinc --out dist/rinc-studio [--runner path/to/another-systems-rinc]
      [--rinc-src path/to/rinc-checkout]

--rinc is a rinc that runs here (it makes the bundle); --runner, a rinc for the system the program's for
(another system's, from a release: its top rinc, as -export's -runner); without it, --rinc's own. Its tools
(the web players, the board's files) aren't in it: a release puts Rinc's runners/ beside it (web/, boards/
and each system's program), where it finds them, as Rinc's own top program does. --out gets .exe on
Windows' (when the runner's a .exe). --rinc-src is the Rinc checkout whose system apps, demos and docs go in:
by default this one (Studio's in Rinc's repo, studio/, since 2026-12-31). Anyone can make their own set
this way: other apps, another home.
"""
import argparse, glob, os, subprocess, sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # (studio/, in Rinc's checkout)
SYSTEM = ['home', 'console', 'edit', 'files', 'help', 'log', 'colors', 'themes', 'setup']  # (rinc's system apps)
def rincDemos(src):
  """Rinc's demos, as the whole Rinc starts with them (its tools/demosite.py's DEMOS): the same here"""
  sys.path.insert(0, os.path.join(src, 'tools'))
  import demosite
  return demosite.DEMOS

def studioApps():
  return sorted(os.path.basename(d) for d in glob.glob(os.path.join(here, '*'))
                if os.path.isfile(os.path.join(d, os.path.basename(d) + '.rio')))  # (each folder with its own app)

def demoPath(src, name):
  """a demo's main file in Rinc's apps/: a file of its own, or a folder's"""
  folder = os.path.join(src, 'apps', name)
  return os.path.join(folder, name + '.rio') if os.path.isdir(folder) else folder + '.rio'

def bundleArgs(src):
  """rinc's arguments for Studio's bundle, before -export"""
  apps = [os.path.join(src, 'system', n, n + '.rio') for n in SYSTEM] + [os.path.join(here, n, n + '.rio') for n in studioApps()]
  apps += [demoPath(src, n) for n in rincDemos(src)]
  missing = [p for p in apps if not os.path.isfile(p)]
  if missing: sys.exit('missing apps: %s' % missing)
  return apps + ['-home', 'home', '-name', 'rinc',
                 '-docs', 'rinc=' + os.path.join(src, 'docs'), '-docs', 'rio=' + os.path.join(src, 'lib', 'rio', 'docs'),
                 '-docs', 'tutorials=' + os.path.join(src, 'tutorials'), # (Rinc's, with its site, since 2026-12-22)
                 '-files', 'apps/rinc=' + os.path.join(src, 'system', 'rinc')]

def commit():
  """Studio's commit (Rinc's checkout's, since Studio's in it), as rinc -version and /sys/version.txt say it
  after Rinc's (a + if made with changes not committed): "studio 5d6e7f8", or unknown where there's no git"""
  run = lambda *a: subprocess.run(['git', '-C', here] + list(a), capture_output=True, text=True)
  try:
    sha = run('rev-parse', '--short=7', 'HEAD')
    if sha.returncode: return 'studio unknown'
    changed = run('status', '--porcelain', '--untracked-files=no').stdout.strip()
    return 'studio ' + sha.stdout.strip() + ('+' if changed else '')
  except OSError:
    return 'studio unknown'

def main():
  a = argparse.ArgumentParser()
  a.add_argument('--rinc', required=True)
  a.add_argument('--rinc-src', default=os.path.dirname(here))
  a.add_argument('--out', required=True)
  a.add_argument('--runner')
  o = a.parse_args()
  out = os.path.abspath(o.out)
  if (o.runner or o.rinc).lower().endswith('.exe') and not out.lower().endswith('.exe'): out += '.exe' # (Windows', made anywhere)
  os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
  cmd = [os.path.abspath(o.rinc)] + bundleArgs(os.path.abspath(o.rinc_src)) + ['-version-line', commit(), '-export', out] # (slim: its tools in runners/ beside it)
  if o.runner: cmd += ['-runner', os.path.abspath(o.runner)]
  r = subprocess.run(cmd, capture_output=True, text=True)
  if r.returncode: sys.exit('export failed:\n' + r.stdout + r.stderr)
  names = SYSTEM + studioApps() + rincDemos(os.path.abspath(o.rinc_src))
  print('made', out, '(%d apps: %s)' % (len(names), ', '.join(names)))

if __name__ == '__main__':
  main()
