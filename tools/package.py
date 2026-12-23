"""python tools/package.py --version v0.1.0 --out dist windows-x86_64=rinc.exe linux-x86_64=rinc ...

A release's downloads, one a system: for Windows a zip, for the rest a .tar.gz (so the programs stay
runnable). A .tar.gz holds a folder, rinc-<version>-<system>/; the zip holds its files at its top (Windows
unzips into a folder of the zip's name already: a folder in it would nest). At the top, that system's rinc,
slim (the program alone, as an export copies it); beside it runners/, everything it makes things for:
  runners/<system>/rinc (.exe for Windows)   each system's program, slim (rinc -export -for takes it)
  runners/web/rinc.wasm.gz, rinc-full.wasm.gz   the web players (gzipped, as a page carries them)
  runners/web/page.html              the page they go in ({{WASM}}, {{APP}}...: rinc fills it, -web)
  runners/boards/rinc-fruitjam.uf2   the Fruit Jam's firmware (to drop on its drive by hand, or Setup)
  runners/boards/rinc-card.zip       its SD card's files (the system apps, the library, the docs)
Rinc reads each there (rinc_tool, src/desktop/main.c) when it hasn't them after its program. On macOS the
program's an app, Rinc.app (no terminal opened with it), runners/ inside it, and beside it links: rinc
(the command line) and runners (macApp). Each given rinc
is a build's, its tools after it (tools/tools.cmake). See ROADMAP.md (exports for every platform)."""
import argparse, gzip, html, io, os, re, shutil, subprocess, sys, tarfile, tempfile, time, zipfile

TOOLS = [b'WASM', b'WFUL', b'UF2Z', b'CARD'] # (each top rinc's, after its program)

def sections(data):
  """the program alone, and the tools after it ({} if none): an export's bundle and a Rinc's tools left off"""
  end, tools = len(data), {}
  while end >= 16:
    t = data[end - 16:end]
    if t[8:] == b'RINCBUN1':
      end -= 12 + int.from_bytes(t[4:8], 'little')
    elif t[8:] == b'RINCTLS1':
      size = int(t[:8], 16)
      at, stop = end - 16 - size, end - 16
      while at + 12 <= stop:
        name, k = data[at:at + 4], int(data[at + 4:at + 12], 16)
        tools[name] = data[at + 12:at + 12 + k]
        at += 12 + k
      end -= 16 + size
    else:
      break
  if end < 0: sys.exit('package.py: a rinc that ends wrongly')
  return data[:end], tools

# where each tool goes in runners/ (rinc_toolFiles in src/desktop/main.c, which reads them there)
TOOL_FILES = {b'WASM': 'web/rinc.wasm.gz', b'WFUL': 'web/rinc-full.wasm.gz', b'UF2Z': 'boards/rinc-fruitjam.uf2', b'CARD': 'boards/rinc-card.zip'}

PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'web', 'page.html')

def toolFiles(tools):
  """the tools as files in runners/: the firmware unzipped (a .uf2 to drop on the board's drive by hand), and
  the web page's template beside the players (src/web/page.html, as rinc builds it in: rinc uses this one
  when it's there, so it can be changed)"""
  return [('runners/' + TOOL_FILES[n], gzip.decompress(tools[n]) if n == b'UF2Z' else tools[n]) for n in TOOLS] + \
         [('runners/web/page.html', open(PAGE, 'rb').read())]

ICNS = os.path.join(os.path.dirname(PAGE), '..', 'desktop', 'rinc.icns')

def plist(name, exe, ident, version):
  """a macOS app's Info.plist"""
  v = (re.sub(r'[^0-9.]', '', version).strip('.') if version.startswith('v') else '') or '0.0.0' # (v0.1.0: 0.1.0; a nightly's time: 0.0.0)
  keys = [('CFBundleName', name), ('CFBundleDisplayName', name), ('CFBundleExecutable', exe), ('CFBundleIdentifier', ident),
          ('CFBundlePackageType', 'APPL'), ('CFBundleIconFile', 'rinc.icns'), ('CFBundleShortVersionString', v),
          ('CFBundleVersion', v), ('LSMinimumSystemVersion', '11.0'), ('LSApplicationCategoryType', 'public.app-category.developer-tools')]
  body = ''.join('  <key>%s</key><string>%s</string>\n' % (k, html.escape(x)) for k, x in keys)
  return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
          '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0">\n<dict>\n%s'
          '  <key>NSHighResolutionCapable</key><true/>\n</dict>\n</plist>\n' % body).encode()

def macApp(name, exe, ident, version, program, runners):
  """macOS: the program as an app (Name.app: opened from Finder without a terminal), its runners inside it
  (a downloaded app opened where it was unpacked runs from a copy of the .app alone: runners/ beside it
  would be left behind), and beside it two links: exe, for the command line, and runners/, to see them.
  rinc, in a .app's Contents/MacOS, looks in its Contents/Resources/runners (rinc_runners). runners: (path
  under runners/, data, runnable). Each entry: (path, data, runnable, link to or None)"""
  app = name + '.app/Contents/'
  code = sections(program)[0]; after = program[len(code):] # (what's after the code, a bundle, tools: in Resources/<exe>.rinc, so the signature covers the code whole)
  return [(app + 'MacOS/' + exe, code, True, None), (app + 'Info.plist', plist(name, exe, ident, version), False, None),
          (app + 'Resources/rinc.icns', open(ICNS, 'rb').read(), False, None)] + \
         ([(app + 'Resources/' + exe + '.rinc', after, False, None)] if after else []) + \
         [(app + 'Resources/' + where, data, run, None) for where, data, run in runners] + \
         [(exe, b'', True, app + 'MacOS/' + exe), ('runners', b'', False, app + 'Resources/runners')]

def writeTree(folder, entries):
  """entries written into folder: files, runnable ones so, and links as links"""
  for name, data, run, link in entries:
    full = os.path.join(folder, name)
    os.makedirs(os.path.dirname(full) or '.', exist_ok=True)
    if link: os.symlink(link, full); continue
    open(full, 'wb').write(data)
    if run: os.chmod(full, 0o755)

def signApp(app):
  """macOS: the app signed whole, ad hoc (codesign -s -: no Apple ID), its resources sealed. Without it, a
  downloaded app is "damaged and can't be opened"; with it, a first open is right-click, Open (or Open
  Anyway). Only where codesign is (macOS: CI's package job runs there); else said, and left"""
  if not shutil.which('codesign'): print('package.py: no codesign here: %s left unsigned (macOS opens it as "damaged")' % app); return
  r = subprocess.run(['codesign', '--force', '--deep', '--sign', '-', app], capture_output=True, text=True)
  if r.returncode: sys.exit('package.py: codesign %s: %s' % (app, r.stdout + r.stderr))
  r = subprocess.run(['codesign', '--verify', '--deep', '--strict', app], capture_output=True, text=True)
  if r.returncode: sys.exit('package.py: codesign --verify %s: %s' % (app, r.stdout + r.stderr))
  print('signed', app)

def macFolder(folder, name, exe, ident, version, program, runners):
  """the app and its links (macApp) written into folder, and signed"""
  writeTree(folder, macApp(name, exe, ident, version, program, runners))
  signApp(os.path.join(folder, name + '.app'))

def writeTar(path, top, entries, now):
  with tarfile.open(path, 'w:gz', compresslevel=9) as t:
    for name, data, run, link in entries:
      info = tarfile.TarInfo(top + '/' + name)
      if link: info.type, info.linkname, info.mode, info.mtime = tarfile.SYMTYPE, link, 0o755, int(now); t.addfile(info); continue
      info.size, info.mode, info.mtime = len(data), 0o755 if run else 0o644, int(now)
      t.addfile(info, io.BytesIO(data))

def appMain(argv):
  """--app: another program made a macOS app, as Rinc's download is (Studio's release):
  package.py --app "Rinc Studio" --exe rinc-studio --id com.rincpc.studio --version v1 --program path --runners dir --out dir"""
  ap = argparse.ArgumentParser()
  for k in ('--app', '--exe', '--id', '--version', '--program', '--runners', '--out'): ap.add_argument(k, required=True)
  a = ap.parse_args(argv)
  runners = []
  for d, _, fs in os.walk(a.runners, followlinks=True):
    for f in fs:
      full = os.path.join(d, f)
      runners.append(('runners/' + os.path.relpath(full, a.runners).replace(os.sep, '/'), open(full, 'rb').read(), os.access(full, os.X_OK)))
  macFolder(a.out, a.app, a.exe, a.id, a.version, open(a.program, 'rb').read(), runners)
  print('made', os.path.join(a.out, a.app + '.app'))

def main():
  if '--app' in sys.argv: return appMain(sys.argv[1:])
  ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
  ap.add_argument('--version', required=True)
  ap.add_argument('--out', required=True)
  ap.add_argument('rincs', nargs='+', help='system=path, a build\'s rinc each (windows-x86_64, macos-arm64, linux-x86_64, linux-arm64)')
  a = ap.parse_args()
  built, programs, toolsOf = {}, {}, {}
  for arg in a.rincs:
    system, _, path = arg.partition('=')
    if not path: sys.exit('package.py: system=path, not ' + arg)
    built[system] = open(path, 'rb').read()
    programs[system], tools = sections(built[system])
    toolsOf[system] = tools
    missing = [n.decode() for n in TOOLS if n not in tools]
    if missing: sys.exit('package.py: %s hasn\'t its tools (%s): build it with the web players and the board\'s firmware' % (path, ', '.join(missing)))
  os.makedirs(a.out, exist_ok=True)
  now = time.time()
  for system in programs:
    top = 'rinc-%s-%s' % (a.version, system)
    exe = lambda s: 'rinc.exe' if s.startswith('windows') else 'rinc'
    runners = [('runners/%s/%s' % (o, exe(o)), programs[o], True) for o in programs] + [(where, data, False) for where, data in toolFiles(toolsOf[system])]
    files = [(exe(system), programs[system], True)] + runners
    if system.startswith('macos'): # (made in a folder, signed there, then packed: links kept as links)
      path = os.path.join(a.out, top + '.tar.gz')
      if not shutil.which('codesign'): # (not on macOS: packed as it is, unsigned, said)
        print('package.py: no codesign here: Rinc.app left unsigned (macOS opens it as "damaged")')
        writeTar(path, top, macApp('Rinc', 'rinc', 'com.rincpc.rinc', a.version, programs[system], runners), now)
      else:
        with tempfile.TemporaryDirectory() as work:
          macFolder(os.path.join(work, top), 'Rinc', 'rinc', 'com.rincpc.rinc', a.version, programs[system], runners)
          with tarfile.open(path, 'w:gz', compresslevel=9) as t: t.add(os.path.join(work, top), arcname=top)
    elif system.startswith('windows'):
      path = os.path.join(a.out, top + '.zip')
      with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data, run in files:
          info = zipfile.ZipInfo(name, time.localtime(now)[:6]) # (no folder: Windows' unzip makes one)
          info.external_attr = (0o100755 if run else 0o100644) << 16 # (unzipped on Linux or macOS: still runnable)
          info.compress_type = zipfile.ZIP_DEFLATED
          z.writestr(info, data)
    else:
      path = os.path.join(a.out, top + '.tar.gz')
      writeTar(path, top, [(n, d, r, None) for n, d, r in files], now)
    print('%s: %d bytes' % (path, os.path.getsize(path)))

if __name__ == '__main__': main() # (imported: Studio's tests/export.py, for toolFiles)
