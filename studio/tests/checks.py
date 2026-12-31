"""Every studio app's files checked as Edit checks them (pc.checkRio, in the room Edit lends: its formatted
buffer, read from rinc's system/edit), so completion and error marks keep working as the apps grow: each
file whole (its error marks: no error), and cut at the start of a line halfway (completion's: no error, or
only the missing end of the proc it's cut in), then the names offered there. A file Edit can't open (over
its text's 32768 bytes) fails too.

  uv run studio/tests/checks.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)"""
import os, re, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
studio = os.path.join(here, '..')
rinc = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe'))
edit = os.path.join(here, '..', '..', 'system', 'edit', 'parts')
room = int(re.search(r'^formatted: Blob\[(\d+)\]', open(os.path.join(edit, 'editing.rio'), encoding='utf-8').read(), re.M).group(1))
TEXT = 32768 # (Edit's text: system/edit/parts/text.rio)

apps = [a for a in sorted(os.listdir(studio)) if os.path.isfile(os.path.join(studio, a, a + '.rio'))]
files = [] # (app, path in the app's folder)
for a in apps:
  for d, _, fs in os.walk(os.path.join(studio, a)):
    for f in sorted(fs):
      if f.endswith('.rio'): files.append((a, os.path.relpath(os.path.join(d, f), os.path.join(studio, a)).replace('\\', '/')))

work = tempfile.mkdtemp(prefix='studio-checks-')
for a in apps: shutil.copytree(os.path.join(studio, a), os.path.join(work, 'apps', a))
lines = ['room: Blob[%d]' % room, 'src: Blob[..%d]' % TEXT, 'ep: Blob[..200]', 'em: Blob[..200]', 'out: Blob[..8192]',
         'one :: proc(main: String, path: String, cut: Bool, word: String)',
         '  src.clear()',
         '  _ = pc.fileRead(path, src)',
         '  t := src.asString()',
         '  at := t.len()',
         '  if cut',
         '    at = t.len() / 2',
         '    for at > 0 and t[at - 1..<at] != "\\n" do at -= 1',
         '  end',
         '  r := pc.checkRio(main, path, t[0..<at], room[])',
         '  ep.clear()',
         '  em.clear()',
         '  e := pc.appError(ep, em, true)',
         '  lines := 1',
         '  for c in t[0..<at] do lines += (c == 10).toInt()',
         '  out.clear()',
         '  _ = pc.completeRio(word, out)',
         '  offered := 0',
         '  for c in out do offered += (c == 10).toInt()',
         '  log("CHECK", path, cut, r, e.line, lines, offered, ep.asString(), em.asString())',
         'end']
words = {} # (each app's first top-level name, from its main file: completion should offer it)
for a in apps:
  words[a] = re.search(r'^([a-zA-Z_]\w*)\*? *(::|:=|:)', open(os.path.join(studio, a, a + '.rio'), encoding='utf-8').read(), re.M).group(1)
for a, f in files:
  for cut in ('false', 'true'):
    lines.append('one("/apps/%s/%s.rio", "/apps/%s/%s", %s, "%s")' % (a, a, a, f, cut, words[a][:2]))
os.makedirs(os.path.join(work, 'apps', 'checker'))
with open(os.path.join(work, 'apps', 'checker', 'checker.rio'), 'w', newline='\n') as f: f.write('\n'.join(lines) + '\n')
r = subprocess.run([rinc, '-data', work, '-app', 'checker', '-frames', '2'], capture_output=True, text=True, timeout=600)
out = (r.stdout + r.stderr).replace('\r', '')
got = {}
for l in out.split('\n'):
  m = re.match(r'CHECK (\S+) (true|false) (-?\d+) (\d+) (\d+) (\d+) (\S*) ?(.*)$', l)
  if m: got[(m.group(1), m.group(2))] = (int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), m.group(7), m.group(8))
shutil.rmtree(work, ignore_errors=True)

bad = []
for a, f in files:
  path = '/apps/%s/%s' % (a, f)
  size = os.path.getsize(os.path.join(studio, a, f))
  if size > TEXT: bad.append('%s: %d bytes, more than Edit opens (%d)' % (path, size, TEXT))
  for cut in ('false', 'true'):
    res = got.get((path, cut))
    if not res:
      bad.append('%s (%s): not checked' % (path, 'cut' if cut == 'true' else 'whole'))
      continue
    r_, line, cutLines, n, where, msg = res
    atCut = cut == 'true' and where.endswith(path) and line >= cutLines - 1 # (the cut's own: a proc or statement cut short)
    if not (r_ == 0 or atCut) or n == 0:
      bad.append('%s (%s): %d, %s line %d: %s (%d names offered for %r)' % (path, 'cut' if cut == 'true' else 'whole', r_, where, line, msg, n, words[a][:2]))
    else:
      print('ok   %s (%s)' % (path, 'cut' if cut == 'true' else 'whole'))
if bad: sys.exit('FAIL: ' + '\nFAIL: '.join(bad))
print("all %d of the studio apps' files checked as Edit checks them, in %d bytes" % (len(files), room))
