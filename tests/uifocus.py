"""the ui's focus frames drawn as the frame ends (ui.done), over what the app drew after the widget: a
focused list's pick, a box painted over it all after the list, still framed; and an area's frame likewise.

  python tests/uifocus.py path/to/rinc work-folder"""
import os, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
os.makedirs(work, exist_ok=True)
failed = 0
def shot(name, text):
  app, out = os.path.join(work, name + '.rio'), os.path.join(work, name + '.ppm')
  with open(app, 'w', newline='\n') as f: f.write(text)
  r = subprocess.run([rinc, app, '-frames', '6', '-o', out], capture_output=True, text=True, timeout=60)
  log = (r.stdout + r.stderr).strip()
  data = open(out, 'rb').read() if os.path.exists(out) else b''
  return log, data[len(b'P6 320 240 255\n'):]
def covered(rgb, box):
  """the pixels of box (x, y, w, h) that aren't the red painted over it: the frame's"""
  x0, y0, w, h = box
  red = rgb[(y0 + h // 2) * 960 + (x0 + w // 2) * 3:][:3]
  return sum(1 for y in range(y0, y0 + h) for x in range(x0, x0 + w) if rgb[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != red)
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok

# a text view, focused (the first widget: focused at the start), its frame round it; a red box over its
# top after it
log, rgb = shot('viewfocus', '''import ui
top := 0
draw* :: proc()
  pc.cls(1)
  ui.begin()
  ui.view("", "one two three four", &top, 4)
  b := ui.last()
  pc.rect({0, 0}, {320, b.pos.y + 6}, 8) # (the view's top edge, painted over)
  ui.done()
end
''')
check(not log and rgb, 'the view ran', log)
n = covered(rgb, (0, 0, 320, 12)) if rgb else -1
check(n > 20, "a focused view's frame: over the box painted over it after", '%d pixels' % n)

# an area, focused; the app's own drawing over its edge after (as Paint's kit, but before ui.done)
log, rgb = shot('areafocus', '''import ui
draw* :: proc()
  pc.cls(1)
  ui.begin()
  _ = ui.areaAt("&Area", pc.Rect.of({40, 40}, {100, 60}))
  pc.rect({30, 30}, {60, 80}, 8)
  ui.done()
end
''')
check(not log and rgb, 'the area ran', log)
check(rgb and covered(rgb, (30, 30, 60, 80)) > 20, "an area's frame: over the app's drawing after it", '%d pixels' % (covered(rgb, (30, 30, 60, 80)) if rgb else -1))
print('the focus frames came through' if not failed else '%d failed' % failed)
sys.exit(1 if failed else 0)
