"""python cache.py path/to/rinc folder: an app's compiled image is cached (docs/spec/apps.md#compiled-apps),
used while it's still its source's (an image changed by hand shows it's what ran), and made again when
the source changes, or when it's another build's. An app's is saved on its first start of new source; a
project's on its second, the first writing its header alone (a project edited and run again and again
never pays for saving)."""
import os, shutil, subprocess, sys

rinc, data = os.path.abspath(sys.argv[1]), sys.argv[2]
app, img = os.path.join(data, 'apps', 'cached', 'cached.rio'), os.path.join(data, 'cache', 'rinc', 'apps', 'cached.rioi')

def source(text):
  os.makedirs(os.path.dirname(app), exist_ok=True)
  with open(app, 'w') as f: f.write(text)
def image(change):
  with open(img, 'rb') as f: b = f.read()
  with open(img, 'wb') as f: f.write(change(b))
def run(want, why):
  out = subprocess.run([rinc, '-data', data, '-app', 'cached', '-frames', '1'], capture_output=True, text=True, timeout=30).stdout
  if not out.startswith(want): sys.exit('FAIL: %s: got %r, wanted %r' % (why, out, want))

shutil.rmtree(data, ignore_errors=True)
source('log("one")\n')
run('one', 'compiled')
if not os.path.exists(img) or os.path.getsize(img) <= 68: sys.exit("FAIL: an app's first start: no image saved (%r bytes)" % (os.path.getsize(img) if os.path.exists(img) else None))
# a project's: its first start notes the source (the header alone), its second saves the image (2026-12-28)
proj, pimg = os.path.join(data, 'projects', 'cached', 'cached.rio'), os.path.join(data, 'cache', 'rinc', 'projects', 'cached.rioi')
os.makedirs(os.path.dirname(proj), exist_ok=True)
with open(proj, 'w') as f: f.write('log("p")\n')
for start, want in ((1, lambda n: n == 68), (2, lambda n: n > 68)):
  out = subprocess.run([rinc, '-data', data, '-app', 'cached+', '-frames', '1'], capture_output=True, text=True, timeout=30).stdout
  size = os.path.getsize(pimg) if os.path.exists(pimg) else None
  if not out.startswith('p') or size is None or not want(size): sys.exit("FAIL: a project's start %d: %r, its image file %r bytes" % (start, out, size))
image(lambda b: b.replace(b'one', b'uno'))
run('uno', 'the cached image')
source('log("two")\n')
run('two', 'a changed source, compiled again')
run('two', 'its image')
image(lambda b: b.replace(b'two', b'dos')[:8] + b'another build'.ljust(32, b'\0') + b.replace(b'two', b'dos')[40:])
run('two', "another build's image, compiled again")
image(lambda b: b[:len(b) // 2])
run('two', 'a cut-short image, compiled again')
source('f :: callback proc(x: Int) -> Int do return x + 1\ng: proc(x: Int) -> Int = f\nlog("three", g(1))\ndraw* :: proc() do pc.cls(0)\n')
os.remove(img)
run('three 2', 'no image: compiled, its image saved')
run('three 2', 'started again: its image')
# the app's memory (Sys+P's, the board's frame), known from its image too: kept in its header as compiled
# (2026-12-18: known only when compiled)
said = subprocess.run([rinc, '-data', data, '-app', 'cached', '-frames', '10', '-board'], capture_output=True, text=True, timeout=30).stderr
if 'bytes free running' not in said: sys.exit('FAIL: started from its image, its memory known: %r' % said)
# Sys+R, this app afresh: its stash dropped, its image kept (used only while it's its source's and this
# build's, it's as fresh as compiling again, and quicker): the image as it was, untouched
when = os.path.getmtime(img)
r = subprocess.run([rinc, '-data', data, '-app', 'cached', '-frames', '20', '-type', '\\w\\sr'], capture_output=True, text=True, timeout=30)
if r.stdout.count('three 2') < 2: sys.exit('FAIL: Sys+R: the app not started again: %r' % r.stdout)
if os.path.getmtime(img) != when: sys.exit('FAIL: Sys+R: its image made again, not kept')
print('the cache came through')
