"""python package.py path/to/rinc work-folder: a release's downloads (tools/package.py), as CI makes them,
from this build's rinc (its tools after it) standing in for every system's. Each a folder with that
system's rinc at its top, as built, its tools after it, and runners/ beside it: every system's program,
slim, runnable (a tar's modes; a zip's too, for unzipping on Linux or macOS). This system's, unpacked: its
rinc moved anywhere alone still makes pages and sets up a card (its tools after it); -export -for takes a
system's slim runner from runners/ beside rinc (a link to rinc followed, off Windows), or from -runners
folder, and says which when a name fits two (linux), or when there's none; -export -tools keeps the tools
in the program it makes (Studio's), and without it they're left out."""
import filecmp, os, shutil, subprocess, sys, tarfile, zipfile

rinc, work = (os.path.abspath(a) for a in sys.argv[1:3])
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
failed = 0
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok
def files(top):
  return sorted(os.path.relpath(os.path.join(d, f), top).replace(os.sep, '/') for d, _, fs in os.walk(top) for f in fs)
def run(*args):
  r = subprocess.run(list(args), capture_output=True, text=True, timeout=300)
  return r.returncode, r.stdout + r.stderr
def slim(data): # (the program alone: the tools after it left off)
  i = data.rindex(b'RINCTLS1')
  return data[:i + 8 - 16 - int(data[i - 8:i], 16)]

windows = os.name == 'nt'
me = 'windows-x86_64' if windows else 'macos-arm64' if sys.platform == 'darwin' else 'linux-arm64' if os.uname().machine in ('aarch64', 'arm64') else 'linux-x86_64'
systems = ['windows-x86_64', 'macos-arm64', 'linux-x86_64', 'linux-arm64']
exe = lambda s: 'rinc.exe' if s.startswith('windows') else 'rinc'
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
# the other systems' rincs, stood in for by this one's, each marked so it's told apart (its tools still after it)
data = open(rinc, 'rb').read()
given = []
for s in systems:
  path = rinc if s == me else os.path.join(work, 'given-' + s)
  if s != me:
    program = slim(data)
    open(path, 'wb').write(program + s.encode() + data[len(program):])
  given.append('%s=%s' % (s, path))
code, out = run(sys.executable, os.path.join(root, 'tools', 'package.py'), '--version', 'vtest', '--out', os.path.join(work, 'dist'), *given)
check(code == 0, 'packaged: one a system', out)

for s in systems:
  top = 'rinc-vtest-' + s
  want = sorted([exe(s)] + ['runners/%s/%s' % (o, exe(o)) for o in systems])
  if s.startswith('windows'):
    names = {i.filename: i.external_attr >> 16 for i in zipfile.ZipFile(os.path.join(work, 'dist', top + '.zip')).infolist()}
  else:
    names = {i.name: i.mode for i in tarfile.open(os.path.join(work, 'dist', top + '.tar.gz')).getmembers() if i.isfile()}
  at = '' if s.startswith('windows') else top + '/' # (the zip's files at its top: Windows unzips into a folder of its own)
  got = sorted(n[len(at):] for n in names if n.startswith(at))
  check(len(got) == len(names) and got == want and all(names[at + n] & 0o111 for n in got), "%s: its rinc, and every system's runner, runnable%s" % (s, '' if at else ', at the zip\'s top'), '%s vs %s' % (sorted(names), want))

# this system's, unpacked
mine = os.path.join(work, 'mine')
archive = os.path.join(work, 'dist', 'rinc-vtest-' + me + ('.zip' if windows else '.tar.gz'))
(zipfile.ZipFile(archive) if windows else tarfile.open(archive)).extractall(mine)
if not windows: mine = os.path.join(mine, 'rinc-vtest-' + me)
top = os.path.join(mine, exe(me))
check(open(top, 'rb').read() == data, 'its rinc: as built, its tools after it (%d bytes)' % len(data))
runners = {s: open(os.path.join(mine, 'runners', s, exe(s)), 'rb').read() for s in systems}
check(all(not r.endswith(b'RINCTLS1') and b'RINCTLS1' not in r[-16:] for r in runners.values()) and runners[me] == slim(data),
      'the runners: slim, the program alone (%d bytes)' % len(runners[me]))

# its rinc moved anywhere, alone: its tools with it
alone = os.path.join(work, 'alone')
os.makedirs(alone)
shutil.copy2(top, alone)
moved = os.path.join(alone, exe(me))
app = os.path.join(work, 'game', 'game.rio')
os.makedirs(os.path.dirname(app))
open(app, 'w').write('draw* :: proc()\n  pc.cls(3)\nend\n')
code, out = run(moved, '-setup-board', '-to', os.path.join(work, 'card'))
check(code == 0 and len(files(os.path.join(work, 'card'))) > 50, "moved alone: -setup-board -to puts the card's files (%d)" % len(files(os.path.join(work, 'card'))), out)
code, out = run(moved, app, '-web', os.path.join(work, 'game.html'))
check(code == 0 and os.path.getsize(os.path.join(work, 'game.html')) > 100000, 'moved alone: -web makes the page', out)
code, out = run(moved, app, '-export', os.path.join(work, 'alone-game'), '-for', 'linux-x86_64')
check(code != 0 and 'runners' in out, '-for, moved alone (no runners/ beside it): says where it looked', out)

# -for: each system's slim runner, from runners/ beside rinc
for s in systems:
  out_path = os.path.join(work, 'for-' + s)
  code, out = run(top, app, '-export', out_path, '-for', s)
  made = out_path + ('.exe' if s.startswith('windows') else '')
  ok = code == 0 and os.path.exists(made) and open(made, 'rb').read().startswith(runners[s]) and open(made, 'rb').read().endswith(b'RINCBUN1')
  check(ok, '-export -for %s: its runner, slim, the bundle after it%s' % (s, ' (game.exe)' if s.startswith('windows') else ''), out)
code, out = run(top, app, '-export', os.path.join(work, 'for-win'), '-for', 'windows')
check(code == 0 and os.path.exists(os.path.join(work, 'for-win.exe')), "-for windows: a name's start, if it fits one system", out)
code, out = run(top, app, '-export', os.path.join(work, 'for-linux'), '-for', 'linux')
check(code != 0 and 'which?' in out and 'linux-arm64' in out, '-for linux: two fit, so it asks which', out)
code, out = run(top, app, '-export', os.path.join(work, 'for-x'), '-for', 'amiga')
check(code != 0 and 'no such system' in out, '-for amiga: no such system, the ones there are listed', out)
code, out = run(rinc, app, '-export', os.path.join(work, 'for-runners'), '-for', 'linux-arm64', '-runners', os.path.join(mine, 'runners'))
check(code == 0 and open(os.path.join(work, 'for-runners'), 'rb').read().startswith(runners['linux-arm64']), '-runners folder: the runners there (the build\'s rinc, none beside it)', out)

# -tools: the program made keeps them (Studio's); without, it hasn't them
tooled = os.path.join(work, 'tooled', 'game' + ('.exe' if windows else ''))
os.makedirs(os.path.dirname(tooled)); os.makedirs(os.path.join(work, 'plain'))
code, out = run(top, app, '-export', tooled[:-4] if windows else tooled, '-tools')
code2, out2 = run(tooled, '-setup-board', '-to', os.path.join(work, 'card-tooled')) if code == 0 else (1, '')
check(code == 0 and code2 == 0 and files(os.path.join(work, 'card-tooled')) == files(os.path.join(work, 'card')),
      "-export -tools: the game carries the tools (it sets up a card, alone)", out + out2)
plain = os.path.join(work, 'plain', 'game' + ('.exe' if windows else ''))
code, out = run(top, app, '-export', plain[:-4] if windows else plain)
code2, out2 = run(plain, '-setup-board', '-to', os.path.join(work, 'card-plain'))
check(code == 0 and code2 != 0 and len(open(plain, 'rb').read()) < len(open(tooled, 'rb').read()) - 1000000, '-export alone: the tools left out', out + out2)

# a link to rinc (as in ~/bin): runners/ found beside the real one
if not windows:
  link = os.path.join(work, 'bin', 'rinc')
  os.makedirs(os.path.dirname(link))
  os.symlink(top, link)
  code, out = run(link, app, '-export', os.path.join(work, 'for-link'), '-for', 'linux-arm64')
  check(code == 0 and open(os.path.join(work, 'for-link'), 'rb').read().startswith(runners['linux-arm64']), 'through a link to rinc: runners/ beside the real one', out)

if failed: sys.exit('%d failed' % failed)
print('packaging came through')
