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
Rinc reads each there (rinc_tool, src/desktop/main.c) when it hasn't them after its program. Each given rinc
is a build's, its tools after it (tools/tools.cmake). See ROADMAP.md (exports for every platform)."""
import argparse, gzip, io, os, sys, tarfile, time, zipfile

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

def main():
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
    files = [(exe(system), programs[system], True)] + [('runners/%s/%s' % (o, exe(o)), programs[o], True) for o in programs]
    files += [(where, data, False) for where, data in toolFiles(toolsOf[system])]
    if system.startswith('windows'):
      path = os.path.join(a.out, top + '.zip')
      with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data, run in files:
          info = zipfile.ZipInfo(name, time.localtime(now)[:6]) # (no folder: Windows' unzip makes one)
          info.external_attr = (0o100755 if run else 0o100644) << 16 # (unzipped on Linux or macOS: still runnable)
          info.compress_type = zipfile.ZIP_DEFLATED
          z.writestr(info, data)
    else:
      path = os.path.join(a.out, top + '.tar.gz')
      with tarfile.open(path, 'w:gz', compresslevel=9) as t:
        for name, data, run in files:
          info = tarfile.TarInfo(top + '/' + name)
          info.size, info.mode, info.mtime = len(data), 0o755 if run else 0o644, int(now)
          t.addfile(info, io.BytesIO(data))
    print('%s: %d bytes' % (path, os.path.getsize(path)))

if __name__ == '__main__': main() # (imported: Studio's tests/export.py, for toolFiles)
