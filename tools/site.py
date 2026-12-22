"""Rinc's web site (rincpc.com: .github/workflows/pages.yml), made into one folder:

  index.html, shots/   the front page, site/ as written (edit it there)
  demos.html           the demos (tools/demosite.py's DEMOS: Studio's download carries the same), each a
                       page, and the whole Rinc (rinc.html, as tools/demosite.py makes it, without Studio's
                       apps)
  tutorials/           the tutorials as a book (mdbook): with --book, the book's source, to build there
  docs/, rio/          Rinc's docs and Rio's: the workflow builds them there (mdbook)

(No Studio in the browser for now: its front page's "try" goes to Rinc's demos.)

  python tools/site.py --rinc path/to/rinc --out site-out [--book book]

--rinc: a rinc with the web players built in (Rinc's tools/web.py, then RINC_WEB_WASM: as its pages
workflow builds it)."""
import argparse, html, json, os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # (rinc's checkout)
sys.path.insert(0, os.path.join(here, 'tools'))
import demosite
def run(cmd):
  r = subprocess.run(cmd, capture_output=True, text=True)
  if r.returncode: sys.exit('site: %s\n%s%s' % (' '.join(cmd), r.stdout, r.stderr))

def tutorialsBook(book, rio):
  """the tutorials as an mdbook's source: each tutorial's pages in its README's order (every link there to a
  page of its own, as a list gives it or a sentence: numbered, its number kept), then any page it doesn't
  link, so none is left out of the book (mdbook makes only the pages its summary names). Links to a
  README point at its page as the book makes it (index.html), and Rio's code is colored as Rio colors it
  (Rio's docs/rio-highlight.js, as Rio's and Rinc's docs have it)"""
  src = os.path.join(here, 'tutorials')
  shutil.rmtree(book, ignore_errors=True)
  shutil.copytree(src, book)
  shutil.copy(os.path.join(here, 'site', 'sharp.js'), book) # (its pictures' pixels sharp, as the front page's)
  js = ['sharp.js']
  if os.path.isfile(os.path.join(rio, 'docs', 'rio-highlight.js')):
    shutil.copy(os.path.join(rio, 'docs', 'rio-highlight.js'), book); js.append('rio-highlight.js')
  def title(path): return re.match(r'#\s*(.*)', open(path, encoding='utf-8').readline()).group(1).strip()
  lines = ['# Summary', '', '[Tutorials](README.md)', '']
  for name, folder in re.findall(r'^- \[([^\]]+)\]\(([\w-]+)/README\.md\)', open(os.path.join(src, 'README.md'), encoding='utf-8').read(), re.M):
    lines.append('- [%s](%s/README.md)' % (name, folder))
    pages = []
    for line in open(os.path.join(src, folder, 'README.md'), encoding='utf-8').read().split('\n'):
      number = re.match(r'^(\d+)\. ', line)
      for text, page in re.findall(r'\[([^\]]+)\]\(([\w-]+\.md)\)', line):
        if page != 'README.md' and page not in [p for _, p in pages]:
          pages.append(('%s. %s' % (number.group(1), text) if number and not text.startswith(number.group(1) + '.') else text, page))
    for f in sorted(os.listdir(os.path.join(src, folder))): # (a page its README doesn't link: still in the book)
      if f.endswith('.md') and f != 'README.md' and f not in [p for _, p in pages]: pages.append((title(os.path.join(src, folder, f)), f))
    lines += ['  - [%s](%s/%s)' % (text, folder, page) for text, page in pages]
  open(os.path.join(book, 'SUMMARY.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
  for d, _, fs in os.walk(book): # (a link to a README: to index.md, the page mdbook makes of it, index.html)
    for f in fs:
      if f.endswith('.md') and f != 'SUMMARY.md':
        path = os.path.join(d, f)
        text = open(path, encoding='utf-8').read()
        fixed = re.sub(r'\]\(((?:[^)\s]*/)?)README\.md(#[^)\s]*)?\)', lambda m: '](%sindex.md%s)' % (m.group(1), m.group(2) or ''), text)
        if fixed != text: open(path, 'w', encoding='utf-8', newline='\n').write(fixed)
  open(os.path.join(book, 'book.toml'), 'w', encoding='utf-8', newline='\n').write(
    '[book]\ntitle = "Rinc Studio tutorials"\nsrc = "."\nlanguage = "en"\n\n[output.html]\n'
    'git-repository-url = "https://github.com/rincpc/rinc"\nsite-url = "/tutorials/"\nadditional-js = %s\n'
    'no-section-label = true\n' % json.dumps(js)) # (the steps' titles have their own numbers: 1. Sounds, in Sound)

def demoPath(name):
  """a demo's main file in apps/: a file of its own, or a folder's"""
  folder = os.path.join(here, 'apps', name)
  return os.path.join(folder, name + '.rio') if os.path.isdir(folder) else folder + '.rio'

def main():
  a = argparse.ArgumentParser()
  a.add_argument('--rinc', required=True)
  a.add_argument('--out', required=True)
  a.add_argument('--book')
  a.add_argument('--rio', help="Rio's checkout, for its docs' highlighting (by default the Rinc source's lib/rio)")
  o = a.parse_args()
  rinc, src, out = os.path.abspath(o.rinc), here, os.path.abspath(o.out)
  os.makedirs(out, exist_ok=True)
  demosite.wholeRinc(rinc, os.path.join(out, 'rinc.html'))
  items = []
  for name in demosite.DEMOS:
    path = demoPath(name)
    run([rinc, path, '-web', os.path.join(out, name + '.html')])
    title, _, about = open(path, encoding='utf-8').readline().lstrip('#').strip().partition(': ') # ("Fly: a ship flying ...")
    about = re.split(r'\. |; | \(', about)[0].rstrip('.,') # (its first clause: the line may go on)
    items.append('<li><a href="%s.html">%s</a>: %s</li>' % (name, html.escape(title), html.escape(about, quote=False)))
  page = open(os.path.join(here, 'site', 'demos.html'), encoding='utf-8').read().replace('<!-- (the demos: tools/site.py) -->', '\n'.join(items))
  shutil.copytree(os.path.join(here, 'site'), out, dirs_exist_ok=True)
  open(os.path.join(out, 'demos.html'), 'w', encoding='utf-8', newline='\n').write(page)
  for size in (32, 64): shutil.copy(os.path.join(src, 'docs', 'logo', 'rinc-icon-%d.png' % size), out)
  if o.book: tutorialsBook(os.path.abspath(o.book), os.path.abspath(o.rio or os.path.join(src, 'lib', 'rio')))
  for f in sorted(os.listdir(out)):
    if os.path.isfile(os.path.join(out, f)): print('%10d %s' % (os.path.getsize(os.path.join(out, f)), f))

if __name__ == '__main__':
  main()
