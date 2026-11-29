"""ui.next's flex: in a row, the widgets without one as wide as they need and a flex's the rest; down the
page, flexes sharing the height left by their flexes (1 and 2: a third and two thirds); a frame laid out by
last frame's sizes, as a label grows, held back (pc.holdFrame), so no frame shown is laid out wrong; and a
layout that never settles said, in the log and the hints.

  python tests/uiflex.py path/to/rinc work-folder"""
import os, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(work, exist_ok=True)
def run(name, text, frames, more=()):
  app = os.path.join(work, name + '.rio')
  with open(app, 'w', newline='\n') as f: f.write(text)
  r = subprocess.run([rinc, app, '-frames', str(frames)] + list(more), capture_output=True, text=True, timeout=60)
  return [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]
cases = []

# a row, and the page: logged once settled (frame 4)
got = run('flex', '''import ui
name: Blob[..16]
a := 0
b := 0
frame := 0
draw* :: proc()
  frame += 1
  ui.begin()
  ui.row(3)
  _ = ui.button("OK")
  x := ui.last()
  ui.next({flex = 1})
  _ = ui.field("", name)
  y := ui.last()
  _ = ui.button("Cancel")
  z := ui.last()
  ui.next({flex = 1})
  r := ui.list("", &a, 40, 1)
  l1 := ui.last()
  ui.next({flex = 2})
  r2 := ui.list("", &b, 40, 1)
  l2 := ui.last()
  ui.done()
  if frame == 4
    log("row", x.size.x == ui.measure("OK") + 8, z.size.x == ui.measure("Cancel") + 8, y.pos.x == x.pos.x + x.size.x + 1, z.pos.x == y.pos.x + y.size.x + 1, z.pos.x + z.size.x == pc.screenSize().x - 6)
    log("page", l2.size.y > l1.size.y * 3 / 2, l2.size.y < l1.size.y * 5 / 2, pc.screenSize().y - 12 - (l2.pos.y + l2.size.y) <= 12 + 1)
  end
end
''', 5)
cases.append(('a row: the buttons as wide as their words, the flex field the rest, edge to edge', ['row true true true true true'], [l for l in got if l.startswith('row')]))
cases.append(('the page: flex 2 twice flex 1, down to the hints', ['page true true true'], [l for l in got if l.startswith('page')]))

# a label grows at frame 6: what's shown is never laid out by the old sizes (the button's right edge and the
# field's left the same gap apart in every frame shown: each frame's -o is what's shown)
growApp = '''import ui
name: Blob[..16]
frame := 0
draw* :: proc()
  frame += 1
  pc.cls(1)
  ui.begin()
  _ = ui.button("Focused, above") # (the focus here: the row below has no highlight)
  ui.row(2)
  label := "Go"
  if frame >= 6 do label = "Go a long way"
  _ = ui.button(label)
  ui.next({flex = 1})
  _ = ui.field("", name)
  ui.done()
end
'''
def rowRuns(shot):
  data = open(shot, 'rb').read()
  w = int(data.split(b'\n', 1)[0].split()[1])
  body = data[data.index(b'255\n') + 4:]
  y = 6 + 12 + 1 + 6 # (the row's middle, below the first button)
  px = [body[(y * w + x) * 3:(y * w + x) * 3 + 3] for x in range(w)]
  back = px[1]
  runs, x = [], 0
  while x < w:
    if px[x] != back:
      s = x
      while x < w and px[x] != back: x += 1
      runs.append((s, x))
    else: x += 1
  return runs
bad = []
gaps = set()
for n in range(3, 10): # (frame 6, the label grown, held: 5's shown; 7's, laid out by 6's sizes, right)
  shot = os.path.join(work, 'grow%d.ppm' % n)
  run('grow', growApp, n, ['-o', shot])
  runs = rowRuns(shot)
  if len(runs) != 2: bad.append('%d: %s' % (n, runs))
  else: gaps.add((runs[1][0] - runs[0][1], runs[1][1]))
if len(gaps) > 1: bad.append('the gap between the button and the field, or where the field ends, changed: %s' % sorted(gaps))
cases.append(('a label growing: no frame shown laid out by the sizes before it', [], bad))

# never settling: a button's words by its own width last frame
got = run('wobble', '''import ui
name: Blob[..16]
wide := false
draw* :: proc()
  ui.begin()
  ui.row(2)
  label := "Short"
  if wide do label = "Much longer words"
  _ = ui.button(label)
  ui.next({flex = 1})
  _ = ui.field("", name)
  wide = ui.last().size.x > 200
  ui.done()
  ui.hints()
end
''', 40)
cases.append(("a layout that won't settle: said once", [1], [len([l for l in got if "doesn't settle" in l])]))

failed = 0
for name, want, got in cases:
  if got != want:
    failed += 1
    print('FAIL %s: wanted %s, got %s' % (name, want, got))
  else:
    print('ok   %s' % name)
print('flex came through' if not failed else '%d failed' % failed)
