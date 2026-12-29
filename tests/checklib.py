"""python checklib.py path/to/rinc work-folder: Edit's check (pc.checkRio, which completion and error marks
rely on) of an app importing a library as big as maps, in the room Edit lends (94,208 bytes): the
library's declarations are taken (its procs' bodies skipped), so the check fits, completion after a
library value offers its fields and methods, and an error in the app's own file is marked at its line;
and a part, cut where it's edited, ends the check (the main file after it uses the part's names past the
cut). And references (pc.referencesRio, Edit's F2 and Shift+F12) of an app's own name fit the room Edit
lends them (106,496 bytes): a whole check, but of the files that name it only (the library's, and an app's
big parts that don't, have their declarations taken), a 12th of the room its constants' (an app's
globals, as many as Maps' or Paint's), the rest the compiler's: its tables grown as they fill (procs' bodies
wanting most of it), the program read once."""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]

GAME = '''import maps as m

level: m.Map
count := 3
_ = level.load("map.rmap")
include "parts/late.rio"
log(early + later)
count += level.layers.len()
'''
LATE = 'early :: 1\nlater :: 2\n'
PARTS = 4 # (big apps' parts, none naming count. big's: 1000 globals, and 24 procs, 48 KB in all; bodies': its constants, and
            # 40 procs of 60 lines, 100 KB)
BIG = 'import maps as m\nimport ui\n\nlevel: m.Map\ncount := 3\n' + ''.join('include "parts/p%d.rio"\n' % k for k in range(PARTS)) + 'log(count)\ncount += level.layers.len()\n'
def bigPart(k, values, procs, lines, globals):
  out = [''.join(('c%d_%d := %d\n' % (k, i, k * 10000 + i)) if globals else ('c%d_%d :: %d\n' % (k, i, i)) for i in range(values))]
  for p in range(procs):
    body = ''.join('  v%d := a + c%d_%d\n  if v%d > %d do log("part %d proc %d line %d", v%d)\n' % (j, k, j, j, j, k, p, j, j) for j in range(lines))
    out.append('p%d_%d :: proc(a: Int) -> Int\n%s  return a\nend\n' % (k, p, body))
  return ''.join(out)

CHECKER = '''room: Blob[94208]
out: Blob[..8192]
ep: Blob[..200]
em: Blob[..200]
game := "/apps/game/game.rio"
code :: "import maps as m\\n\\nlevel: m.Map\\ncount := 3\\n"
r := pc.checkRio(game, game, code, room[])
e := pc.appError(ep, em, true)
log("CUT", r, e.line, em.asString())
n := pc.completeRio("_ = level.", out)
_ = pc.fileWrite("/save/items.txt", out.asString())
bad :: "import maps as m\\n\\nlevel: m.Map\\ncount: Int = \\"three\\"\\n"
r = pc.checkRio(game, game, bad, room[])
e = pc.appError(ep, em, true)
log("BAD", r, e.line, em.asString())
part := "/apps/game/parts/late.rio"
r = pc.checkRio(game, part, "early :: 1\\n", room[])
ep.clear()
em.clear()
e = pc.appError(ep, em, true)
log("PART", r, e.line, em.asString())
whole: Blob[1024]
got: Blob[..] = whole[]
n = pc.fileRead(game, got)
text := whole[0..<n].asString()
files: Blob[..512]
places: [16]Int
big: Blob[106496]
r = pc.referencesRio(game, game, text, 31, 36, big[], files, places[])
log("REFS", r, files.asString().len())
bigApp := "/apps/big/big.rio"
again: Blob[..] = whole[]
n = pc.fileRead(bigApp, again)
text = whole[0..<n].asString()
files.clear()
r = pc.referencesRio(bigApp, bigApp, text, %d, %d, big[], files, places[])
log("BIG", r)
bodiesApp := "/apps/bodies/bodies.rio"
third: Blob[..] = whole[]
n = pc.fileRead(bodiesApp, third)
text = whole[0..<n].asString()
files.clear()
r = pc.referencesRio(bodiesApp, bodiesApp, text, %d, %d, big[], files, places[])
log("BODIES", r)
''' % ((BIG.index('count := '), BIG.index('count := ') + 5) * 2)

shutil.rmtree(work, ignore_errors=True)
for app, text in (('game', GAME), ('checker', CHECKER), ('big', BIG), ('bodies', BIG)):
  os.makedirs(os.path.join(work, 'apps', app))
  with open(os.path.join(work, 'apps', app, app + '.rio'), 'w', newline='') as f:
    f.write(text)
os.makedirs(os.path.join(work, 'apps', 'game', 'parts'))
with open(os.path.join(work, 'apps', 'game', 'parts', 'late.rio'), 'w', newline='') as f:
  f.write(LATE)
for app, args in (('big', (250, 6, 20, True)), ('bodies', (350, 10, 30, False))):
  os.makedirs(os.path.join(work, 'apps', app, 'parts'))
  for k in range(PARTS):
    with open(os.path.join(work, 'apps', app, 'parts', 'p%d.rio' % k), 'w', newline='') as f:
      f.write(bigPart(k, *args))
r = subprocess.run([rinc, '-data', work, '-app', 'checker', '-frames', '2'], capture_output=True, text=True, timeout=60)
out = (r.stdout + r.stderr).replace('\r', '')
lines = out.split('\n')
bad = []
cut = [l for l in lines if l.startswith('CUT ')]
if cut != ['CUT 0 0 ']: bad.append('the check, cut before the line: %r' % cut)
with open(os.path.join(work, 'save', 'items.txt'), encoding='utf-8') as f:
  items = [l.split('\t')[0] for l in f.read().split('\n')]
for want in ('layers', 'sheets', 'load', 'draw'):
  if want not in items: bad.append('%s not offered after level.' % want)
badLine = [l for l in lines if l.startswith('BAD ')]
if len(badLine) != 1 or not badLine[0].startswith('BAD -1 4 ') or 'mismatch' not in badLine[0]:
  bad.append("an error in the app's own file: %r" % badLine)
part = [l for l in lines if l.startswith('PART ')]
if part != ['PART 0 0 ']: bad.append("a part checked, cut where it's edited (the main file after it uses its names past the cut): %r" % part)
refs = [l for l in lines if l.startswith('REFS ')]
if refs != ['REFS 2 20']: bad.append("references of the app's count, in Edit's room (the library's bodies skipped, room for constants): %r" % refs)
bigLine = [l for l in lines if l.startswith('BIG ')]
if bigLine != ['BIG 3']: bad.append("references of a big app's count, in Edit's room (its parts that don't name it, their bodies skipped; a 12th of the room for its globals): %r" % bigLine)
bodies = [l for l in lines if l.startswith('BODIES ')]
if bodies != ['BODIES 3']: bad.append("references of an app with big procs' count, in Edit's room (a 12th of it for constants, the compiler's tables grown into the rest): %r" % bodies)
if bad: sys.exit('a check of an app importing maps: ' + '; '.join(bad) + '\n' + out)
print("a check of an app importing maps fits, completes and marks errors")
