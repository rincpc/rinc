"""Rinc's docs as an mdbook's source, in a folder of its own (docs/ as it is, untouched): the docs, then each
built-in app's own help (system/<app>/help) as "Using Rinc", after Rinc's intro: home, help, edit and the
console first, then the rest by name, each with every page of its help (in its README's order, then any
it doesn't link), so none is left out of the book (mdbook makes only the pages its summary names). Links
to a README point at its page as the book makes it (index.html), and Rio's code is colored as Rio colors
it (Rio's docs/rio-highlight.js). The pages workflows (Rinc's and Studio's) build what this makes.

  python3 tools/docsbook.py OUT [--rio RIO]    (RIO: Rio's checkout, by default lib/rio)
  mdbook build OUT --dest-dir ..."""
import argparse, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = ['home', 'help', 'edit', 'console']

def title(path):
  return re.match(r'#\s*(.*)', open(path, encoding='utf-8').readline()).group(1).strip()

def pagesOf(folder):
  """a help's pages but its README: [title, file], in the README's order, then the rest by name"""
  pages = []
  for text, page in re.findall(r'\[([^\]]+)\]\(([\w-]+\.md)\)', open(os.path.join(folder, 'README.md'), encoding='utf-8').read()):
    if page != 'README.md' and os.path.isfile(os.path.join(folder, page)) and page not in [p for _, p in pages]: pages.append((text, page))
  for f in sorted(os.listdir(folder)):
    if f.endswith('.md') and f != 'README.md' and f not in [p for _, p in pages]: pages.append((title(os.path.join(folder, f)), f))
  return pages

def make(out, rio):
  shutil.rmtree(out, ignore_errors=True)
  shutil.copytree(os.path.join(ROOT, 'docs'), out, ignore=shutil.ignore_patterns('book'))
  system = os.path.join(ROOT, 'system')
  apps = sorted(a for a in os.listdir(system) if os.path.isfile(os.path.join(system, a, 'help', 'README.md')))
  apps = [a for a in FIRST if a in apps] + [a for a in apps if a not in FIRST]
  using = ['# Using Rinc', '']
  for app in apps:
    help = os.path.join(system, app, 'help')
    shutil.copytree(help, os.path.join(out, 'using', app))
    using.append('- [%s](using/%s/README.md)' % (title(os.path.join(help, 'README.md')), app))
    using += ['  - [%s](using/%s/%s)' % (text, app, page) for text, page in pagesOf(help)]
  summary = open(os.path.join(out, 'SUMMARY.md'), encoding='utf-8').read().split('\n')
  at = next(i for i, l in enumerate(summary) if l.startswith('[Rinc]')) + 1 # (after Rinc's intro)
  summary[at:at] = [''] + using
  open(os.path.join(out, 'SUMMARY.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(summary))
  for d, _, fs in os.walk(out): # (a link to a README: to index.md, the page mdbook makes of it, index.html)
    for f in fs:
      if f.endswith('.md') and f != 'SUMMARY.md':
        path = os.path.join(d, f)
        text = open(path, encoding='utf-8').read()
        fixed = re.sub(r'\]\(((?:[^)\s]*/)?)README\.md(#[^)\s]*)?\)', lambda m: '](%sindex.md%s)' % (m.group(1), m.group(2) or ''), text)
        if fixed != text: open(path, 'w', encoding='utf-8', newline='\n').write(fixed)
  js = os.path.join(rio, 'docs', 'rio-highlight.js')
  if os.path.isfile(js):
    shutil.copy(js, out)
    with open(os.path.join(out, 'book.toml'), 'a', encoding='utf-8', newline='\n') as f: # ([output.html] is its last table)
      f.write('additional-js = %s\n' % json.dumps(['rio-highlight.js']))
  return apps

if __name__ == '__main__':
  a = argparse.ArgumentParser()
  a.add_argument('out')
  a.add_argument('--rio', default=os.path.join(ROOT, 'lib', 'rio'))
  o = a.parse_args()
  apps = make(os.path.abspath(o.out), os.path.abspath(o.rio))
  print('%s: Rinc\'s docs, and %d apps\' help (%s)' % (o.out, len(apps), ', '.join(apps)))
