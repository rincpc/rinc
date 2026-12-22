"""python site.py path/to/rinc work-folder: the web site (tools/site.py, moved from Studio 2026-12-22), made
into a work folder: the front page's and the demos page's links and pictures each there (docs/, rio/ and
tutorials/ the workflow builds with mdbook: the tutorials book's source checked instead, each of its pages
there), the demos page linking each demo and the whole Rinc, and no Studio page (not in the browser for
now). The demo pages themselves are played by tests/demosite.py. rinc: one with the web players built in."""
import os, re, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
rincSrc = os.path.join(here, '..')
rinc, work = (os.path.abspath(a) for a in sys.argv[1:3])

def fail(why): sys.exit('site: ' + why)
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
out, book = os.path.join(work, 'site'), os.path.join(work, 'book')
r = subprocess.run([sys.executable, os.path.join(rincSrc, 'tools', 'site.py'), '--rinc', rinc, '--out', out, '--book', book], capture_output=True, text=True)
if r.returncode: fail('not made: ' + r.stdout + r.stderr)
links = []
for page in ('index.html', 'demos.html'):
  found = re.findall(r'(?:href|src)="([^"#:]+)"', open(os.path.join(out, page), encoding='utf-8').read()) # (the site's own: not https:, not #)
  if len(found) < 6: fail('%s links only %s' % (page, found))
  links += found
for link in links:
  if link.startswith(('docs/', 'rio/')): continue # (Rinc's docs and Rio's: mdbook, in the workflow)
  if link.startswith('tutorials/'):
    page = os.path.join(book, link[len('tutorials/'):], 'README.md') if link.endswith('/') else os.path.join(book, link[len('tutorials/'):])
    if not os.path.isfile(page): fail('%s: no %s in the tutorials book' % (link, page))
    continue
  if not os.path.isfile(os.path.join(out, link)): fail('the front page links %s, not made' % link)
summary = open(os.path.join(book, 'SUMMARY.md'), encoding='utf-8').read()
pages = re.findall(r'\]\(([^)]+\.md)\)', summary)
for page in pages:
  if not os.path.isfile(os.path.join(book, page)): fail('the tutorials book lists %s, not there' % page)
if len(pages) < 10: fail('the tutorials book has only %d pages' % len(pages))
for d, _, fs in os.walk(os.path.join(rincSrc, 'tutorials')): # (every page of each tutorial in the book: mdbook makes only those listed)
  for f in fs:
    rel = os.path.relpath(os.path.join(d, f), os.path.join(rincSrc, 'tutorials')).replace(os.sep, '/')
    if f.endswith('.md') and rel != 'README.md' and rel not in pages: fail("the tutorials book doesn't list %s (it'd 404)" % rel)
for d, _, fs in os.walk(book): # (a README's page is index.html: a link to README.md would 404)
  for f in fs:
    if f.endswith('.md') and f != 'SUMMARY.md' and re.search(r'\]\([^)\s]*README\.md', open(os.path.join(d, f), encoding='utf-8').read()):
      fail('%s links a README.md (its page is index.html)' % os.path.relpath(os.path.join(d, f), book))
toml = open(os.path.join(book, 'book.toml'), encoding='utf-8').read()
if os.path.isfile(os.path.join(rincSrc, 'lib', 'rio', 'docs', 'rio-highlight.js')) and 'rio-highlight.js' not in toml:
  fail("the tutorials book doesn't color Rio (Rio's docs/rio-highlight.js)")
if os.path.exists(os.path.join(out, 'studio.html')): fail('a Studio page made: not in the browser for now')
sys.path.insert(0, os.path.join(rincSrc, 'tools'))
import demosite
for name in demosite.DEMOS + ["rinc"]:
  if name + '.html' not in links: fail("the demos page doesn't link %s.html" % name)
print("the site came through: %d links on its front and demos pages, %d tutorial pages" % (len(links), len(pages)))
