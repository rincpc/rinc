"""The tutorials' code still compiles: each whole program in a tutorial's pages (a code block that starts
with the game's own first comment, "# Gem Hunt: ...", as each step that gives the whole file does, and
whole-game.md's) checked as Edit checks it (pc.checkRio), in its project's folder. The steps that give
only lines to add are in the whole game. A tutorial's README's steps must link pages that are there, too.

  python tutorials.py path/to/rinc work-folder   (moved from Studio with the site, 2026-12-22)"""
import os, re, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
tutorials = os.path.join(here, '..', 'tutorials')
rinc, work = (os.path.abspath(a) for a in sys.argv[1:3])
edit = os.path.join(here, '..', 'system', 'edit', 'parts')
room = int(re.search(r'^formatted: Blob\[(\d+)\]', open(os.path.join(edit, 'editing.rio'), encoding='utf-8').read(), re.M).group(1))

bad = []
programs = [] # (tutorial, page, the program's file name, its text)
for t in sorted(os.listdir(tutorials)):
  folder = os.path.join(tutorials, t)
  if not os.path.isfile(os.path.join(folder, 'README.md')): continue
  readme = open(os.path.join(folder, 'README.md'), encoding='utf-8').read()
  for link in re.findall(r'\]\(([\w.-]+\.md)\)', readme):
    if not os.path.isfile(os.path.join(folder, link)): bad.append('%s/README.md links %s, not there' % (t, link))
  game = re.search(r'^# (.+)$', readme, re.M).group(1) # (the game's name: the README's title)
  file = re.search(r'`(\w+)\.rio`', readme).group(1) # (its code's file: the first .rio the README names)
  for page in sorted(os.listdir(folder)):
    if not page.endswith('.md'): continue
    text = open(os.path.join(folder, page), encoding='utf-8').read()
    for block in re.findall(r'```rio\n(.*?)```', text, re.S):
      if block.startswith('# %s:' % game): programs.append((t, page, file, block))

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
lines = ['room: Blob[%d]' % room, 'src: Blob[..32768]', 'ep: Blob[..200]', 'em: Blob[..200]',
         'one :: proc(path: String)',
         '  src.clear()',
         '  _ = pc.fileRead(path, src)',
         '  r := pc.checkRio(path, path, src.asString(), room[])',
         '  ep.clear()',
         '  em.clear()',
         '  e := pc.appError(ep, em, true)',
         '  log("CHECK", path, r, e.line, ep.asString(), em.asString())',
         'end']
paths = []
for i, (t, page, file, block) in enumerate(programs):
  folder = os.path.join(work, 'projects', 'p%d' % i)
  os.makedirs(folder)
  with open(os.path.join(folder, file + '.rio'), 'w', encoding='utf-8', newline='\n') as f: f.write(block)
  paths.append('/projects/p%d/%s.rio' % (i, file))
  lines.append('one("%s")' % paths[-1])
os.makedirs(os.path.join(work, 'apps', 'checker'))
with open(os.path.join(work, 'apps', 'checker', 'checker.rio'), 'w', newline='\n') as f: f.write('\n'.join(lines) + '\n')
r = subprocess.run([rinc, '-data', work, '-app', 'checker', '-frames', '2'], capture_output=True, text=True, timeout=600)
out = (r.stdout + r.stderr).replace('\r', '')
shutil.rmtree(work, ignore_errors=True)
got = {}
for l in out.split('\n'):
  m = re.match(r'CHECK (\S+) (-?\d+) (\d+) (\S*) ?(.*)$', l)
  if m: got[m.group(1)] = (int(m.group(2)), int(m.group(3)), m.group(5))

for (t, page, file, block), path in zip(programs, paths):
  res = got.get(path)
  if not res: bad.append('%s/%s: not checked (%s)' % (t, page, out.strip()[-300:]))
  elif res[0] != 0: bad.append('%s/%s, its line %d: %s' % (t, page, res[1], res[2]))
  else: print('ok   %s/%s' % (t, page))
for t in ('gem-hunt', 'mountain-king', 'star-run'): # (each has its whole game, at least)
  if not any(p[0] == t and p[1] == 'whole-game.md' for p in programs): bad.append('%s: no whole game found' % t)
if bad: sys.exit('FAIL: ' + '\nFAIL: '.join(bad))
print("all %d of the tutorials' whole programs compile" % len(programs))
