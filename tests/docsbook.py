"""Rinc's docs as a book (tools/docsbook.py, as the pages workflows build them), made into a work folder:
every page the summary names there; every built-in app's help, each of its pages, named (mdbook makes only
those, so a page left out 404s); no page linking a README (its page is index.html); and, with Rio's
checkout given (one with it), Rio's code colored (its docs/rio-highlight.js, loaded by book.toml).

  python3 tests/docsbook.py work-folder [rio-checkout]"""
import os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
work = os.path.abspath(sys.argv[1])
rio = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
def fail(why): sys.exit('FAIL docs book: ' + why)
shutil.rmtree(work, ignore_errors=True)
r = subprocess.run([sys.executable, os.path.join(root, 'tools', 'docsbook.py'), work] + (['--rio', rio] if rio else []), capture_output=True, text=True)
if r.returncode: fail('not made: ' + r.stdout + r.stderr)
named = re.findall(r'\]\(([^)]+\.md)\)', open(os.path.join(work, 'SUMMARY.md'), encoding='utf-8').read())
for page in named:
  if not os.path.isfile(os.path.join(work, page)): fail('the summary names %s, not there' % page)
helps = 0
for app in sorted(os.listdir(os.path.join(root, 'system'))):
  folder = os.path.join(root, 'system', app, 'help')
  if not os.path.isdir(folder): continue
  for f in sorted(os.listdir(folder)):
    if f.endswith('.md'):
      helps += 1
      if 'using/%s/%s' % (app, f) not in named: fail("%s's help %s isn't in the book (it'd 404)" % (app, f))
for d, _, fs in os.walk(work):
  for f in fs:
    if f.endswith('.md') and f != 'SUMMARY.md' and re.search(r'\]\([^)\s]*README\.md', open(os.path.join(d, f), encoding='utf-8').read()):
      fail('%s links a README.md (its page is index.html)' % os.path.relpath(os.path.join(d, f), work))
if rio and os.path.isfile(os.path.join(rio, 'docs', 'rio-highlight.js')) and ('rio-highlight.js' not in open(os.path.join(work, 'book.toml'), encoding='utf-8').read() or not os.path.isfile(os.path.join(work, 'rio-highlight.js'))):
  fail("Rio's code isn't colored (docs/rio-highlight.js)")
print('the docs book came through: %d pages, %d of them the apps\' help' % (len(named), helps))
