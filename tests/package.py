"""python package.py path/to/rinc work-folder: a release's downloads (tools/package.py), as CI makes them,
from this build's rinc (its tools after it) standing in for every system's. Each has that system's rinc
at its top, slim, and runners/ beside it: every system's program, slim, runnable (a tar's modes; a zip's
too, for unzipping on Linux or macOS), the web players (runners/web/) and the Fruit Jam's firmware, a
.uf2 to drop on its drive, and card's files (runners/boards/). This system's, unpacked: its rinc makes
pages and sets up a card from runners/, and moved away alone, says where it looked; -export -for takes a
system's slim runner from runners/ beside rinc (a link to rinc followed, off Windows), or from -runners
folder, and says which when a name fits two (linux), or when there's none; -export -tools puts the tools
in the program it makes, from runners/ (a game that sets up a card alone), and without it they're left out."""
import filecmp, gzip, os, re, shutil, subprocess, sys, tarfile, zipfile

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
signed = bool(shutil.which('codesign')) # (on macOS: the app signed, its seal and its program's signature in it)

for s in systems:
  top = 'rinc-vtest-' + s
  tools = ['runners/web/rinc.wasm.gz', 'runners/web/rinc-full.wasm.gz', 'runners/web/page.html', 'runners/boards/rinc-fruitjam.uf2', 'runners/boards/rinc-card.zip']
  want = sorted([exe(s)] + ['runners/%s/%s' % (o, exe(o)) for o in systems] + tools)
  if s.startswith('macos'): # (an app, runners inside it, and links beside it: rinc and runners)
    members = {i.name[len(top) + 1:]: i for i in tarfile.open(os.path.join(work, 'dist', top + '.tar.gz')).getmembers()}
    app = 'Rinc.app/Contents/'
    wantMac = sorted([app + 'MacOS/rinc', app + 'Info.plist', app + 'Resources/rinc.icns'] + [app + 'Resources/' + n for n in want if n != 'rinc']
                     + ([app + '_CodeSignature/CodeResources'] if signed else []))
    code = tarfile.open(os.path.join(work, 'dist', top + '.tar.gz')).extractfile(top + '/' + app + 'MacOS/rinc').read()
    check(b'RINCTLS1' not in code[-16:] and b'RINCBUN1' not in code[-16:], "macos-arm64: the app's program its code alone (a signature covers it whole)")
    gotMac = sorted(n for n, i in members.items() if i.isfile())
    links = {n: i.linkname for n, i in members.items() if i.issym()}
    plist = tarfile.open(os.path.join(work, 'dist', top + '.tar.gz')).extractfile(top + '/' + app + 'Info.plist').read().decode()
    check(gotMac == wantMac and members[app + 'MacOS/rinc'].mode & 0o111 and links == {'rinc': app + 'MacOS/rinc', 'runners': app + 'Resources/runners'}
          and '<key>CFBundleExecutable</key><string>rinc</string>' in plist,
          "macos-arm64: Rinc.app (no terminal from Finder), runners inside it, links rinc and runners beside it", '%s vs %s; %s' % (gotMac, wantMac, links))
    continue
  if s.startswith('windows'):
    names = {i.filename: i.external_attr >> 16 for i in zipfile.ZipFile(os.path.join(work, 'dist', top + '.zip')).infolist()}
  else:
    names = {i.name: i.mode for i in tarfile.open(os.path.join(work, 'dist', top + '.tar.gz')).getmembers() if i.isfile()}
  at = '' if s.startswith('windows') else top + '/' # (the zip's files at its top: Windows unzips into a folder of its own)
  got = sorted(n[len(at):] for n in names if n.startswith(at))
  check(len(got) == len(names) and got == want and all(names[at + n] & 0o111 for n in got if n not in tools), "%s: its rinc, every system's runner, runnable, and the web's and the board's%s" % (s, '' if at else ', at the zip\'s top'), '%s vs %s' % (sorted(names), want))

# this system's, unpacked
mine = os.path.join(work, 'mine')
archive = os.path.join(work, 'dist', 'rinc-vtest-' + me + ('.zip' if windows else '.tar.gz'))
(zipfile.ZipFile(archive) if windows else tarfile.open(archive)).extractall(mine)
if not windows: mine = os.path.join(mine, 'rinc-vtest-' + me)
top = os.path.join(mine, exe(me))
if signed and me.startswith('macos'): # (its bytes the signature's own: no section after them, and the app's seal holds)
  code, out = run('codesign', '--verify', '--deep', '--strict', os.path.join(mine, 'Rinc.app'))
  mineCode = open(top, 'rb').read()
  check(code == 0 and b'RINCTLS1' not in mineCode[-16:] and b'RINCBUN1' not in mineCode[-16:], 'its rinc: slim, the program alone, Rinc.app signed (codesign --verify)', out)
else:
  check(open(top, 'rb').read() == slim(data), 'its rinc: slim, the program alone (%d bytes)' % len(slim(data)))
uf2 = open(os.path.join(mine, 'runners', 'boards', 'rinc-fruitjam.uf2'), 'rb').read()
check(uf2[:4] == b'UF2\n' and len(uf2) % 512 == 0 and len(uf2) > 100000, 'runners/boards/rinc-fruitjam.uf2: the firmware, as a .uf2 (%d bytes)' % len(uf2))
wasm = gzip.decompress(open(os.path.join(mine, 'runners', 'web', 'rinc.wasm.gz'), 'rb').read())
check(wasm[:4] == b'\0asm', 'runners/web/rinc.wasm.gz: the web player (%d bytes)' % len(wasm))
runners = {s: open(os.path.join(mine, 'runners', s, exe(s)), 'rb').read() for s in systems}
check(all(not r.endswith(b'RINCTLS1') and b'RINCTLS1' not in r[-16:] for r in runners.values()) and runners[me] == slim(data),
      'the runners: slim, the program alone (%d bytes)' % len(runners[me]))

# its rinc, in its folder: pages and cards from runners/
app = os.path.join(work, 'game', 'game.rio')
os.makedirs(os.path.dirname(app))
open(app, 'w').write('draw* :: proc()\n  pc.cls(3)\nend\n')
code, out = run(top, '-setup-board', '-to', os.path.join(work, 'card'))
check(code == 0 and len(files(os.path.join(work, 'card'))) > 50, "-setup-board -to puts the card's files, from runners/boards/ (%d)" % len(files(os.path.join(work, 'card'))), out)
code, out = run(top, app, '-web', os.path.join(work, 'game.html'))
check(code == 0 and os.path.getsize(os.path.join(work, 'game.html')) > 100000, '-web makes the page, from runners/web/', out)
page = os.path.join(mine, 'runners', 'web', 'page.html')
check(open(page, 'rb').read() == open(os.path.join(root, 'src', 'web', 'page.html'), 'rb').read(), "runners/web/page.html: the page's template, as built in")
open(page, 'ab').write(b'<!-- changed here -->\n')
code, out = run(top, app, '-web', os.path.join(work, 'changed.html'))
check(code == 0 and b'<!-- changed here -->' in open(os.path.join(work, 'changed.html'), 'rb').read(), '-web uses runners/web/page.html: a change there is in the page made', out)

# moved away alone: no runners/, and it says where they'd be
alone = os.path.join(work, 'alone')
os.makedirs(alone)
shutil.copy2(top, alone)
moved = os.path.join(alone, exe(me))
code, out = run(moved, app, '-web', os.path.join(work, 'alone.html'))
check(code != 0 and 'runners/web' in out, 'moved alone: -web says where the player would be', out)
code, out = run(moved, '-setup-board', '-to', os.path.join(work, 'card-alone'))
check(code != 0 and 'runners/boards' in out, 'moved alone: -setup-board says where the firmware would be', out)
code, out = run(moved, app, '-export', os.path.join(work, 'alone-game'), '-for', 'linux-x86_64')
check(code != 0 and 'runners' in out, '-for, moved alone (no runners/ beside it): says where it looked', out)

# in a macOS app (X.app/Contents/MacOS/rinc): its runners inside it, Contents/Resources/runners (a downloaded app
# opened where it's unpacked runs from a copy of the .app alone). Off Windows (its paths, backslashes)
if not windows:
  inApp = os.path.join(work, 'Inside.app', 'Contents')
  os.makedirs(os.path.join(inApp, 'MacOS'))
  shutil.copy2(top, os.path.join(inApp, 'MacOS', exe(me)))
  shutil.copytree(os.path.join(mine, 'runners'), os.path.join(inApp, 'Resources', 'runners'))
  code, out = run(os.path.join(inApp, 'MacOS', exe(me)), app, '-web', os.path.join(work, 'inapp.html'))
  check(code == 0 and os.path.getsize(os.path.join(work, 'inapp.html')) > 100000, 'in an app: -web finds the player in Contents/Resources/runners', out)
  # an export made an app (Studio's: package.py --app): its code in MacOS/, its bundle in Resources/<name>.rinc
  game, gameApp = os.path.join(work, 'appgame'), os.path.join(work, 'appgame-src', 'appgame.rio')
  os.makedirs(os.path.dirname(gameApp))
  open(gameApp, 'w').write('frames := 0\ndraw* :: proc()\n  frames += 1\n  if frames == 1 do log("the app game ran")\n  pc.cls(3)\nend\n')
  code, out = run(top, gameApp, '-export', game)
  sys.path.insert(0, os.path.join(root, 'tools'))
  import package
  versions = {v: re.search(r'CFBundleShortVersionString</key><string>([^<]*)', package.plist('R', 'r', 'org.example.r', v).decode()).group(1)
              for v in ('v0.1.0', '202612231530Z', 'nightly')}
  check(versions == {'v0.1.0': '0.1.0', '202612231530Z': '0.0.0', 'nightly': '0.0.0'},
        "a Mac app's version: a tag's numbers; a nightly's time built (its files' names) none, 0.0.0", str(versions))
  made = os.path.join(work, 'madeapp')
  package.writeTree(made, package.macApp('Game', 'game', 'org.example.game', 'v1', open(game, 'rb').read(), []))
  inGame = os.path.join(made, 'Game.app', 'Contents')
  code2, out2 = run(os.path.join(inGame, 'MacOS', 'game'), '-frames', '3', '-o', os.path.join(work, 'appgame.ppm'))
  check(code == 0 and code2 == 0 and os.path.isfile(os.path.join(inGame, 'Resources', 'game.rinc')) and 'the app game ran' in out2
        and b'RINCBUN1' not in open(os.path.join(inGame, 'MacOS', 'game'), 'rb').read()[-16:],
        "an export as an app: its code alone, its bundle in Resources/game.rinc, and it runs from there", out + out2)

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
      "-export -tools: the game carries the tools, from runners/ (it sets up a card, alone)", out + out2)
code, out = run(tooled, app, '-web', os.path.join(work, 'tooled.html'))
check(code == 0 and os.path.getsize(os.path.join(work, 'tooled.html')) > 100000, '-export -tools: the game makes pages, alone', out)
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
