"""The ui library in other fonts: its measuring the same as pc.textSize's (Rinc's own, whole and compact, and
cloudlamp's dialog font, proportional), fits exact (what fits does, the next character not), a widget as high
as its font's line, and ui.next's font the next widget's alone.

  python tests/uifonts.py path/to/rinc work-folder"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(work, exist_ok=True)
shutil.copy(os.path.join(here, 'apps', 'cloudlamp', 'dialog.png'), work)
app = os.path.join(work, 'fonts.rio')
with open(app, 'w', newline='\n') as f:
  f.write('''import ui
room: Blob[..3070]
dialog := pc.fontRead("dialog.png", room)
words := [5]String{"Hello, wide World", "iiii WWWW mmm", "a", "", "café ño"}
check :: proc(name: String, font: static pc.Font, line: Int)
  ui.style.font = font
  wrong := 0
  for s in words
    how := pc.Text{font = font}
    if font.cell.x == 0 and font.line == 0 do how.font.line = 12
    if ui.measure(s) != pc.textSize(s, how).x do wrong += 1
    for w in 0..<120
      n := ui.fits(s, w)
      if ui.measure(s[0..<n]) > w do wrong += 1
      if n < s.len() and ui.measure(s[0..<n + 1]) <= w and s[n] < 128 do wrong += 1
    end
  end
  log(name, "wrong", wrong, "line", ui.lineHeight() == line)
end
check("whole", {}, 12)
check("compact", {line = 9}, 9)
check("cloud", dialog, 6)
ui.style.font = {}
ui.fonts[0] = dialog # (ui.next's font 1)
frame := 0
draw* :: proc()
  frame += 1
  ui.begin()
  ui.next({font = 1})
  _ = ui.button("Small")
  a := ui.last()
  _ = ui.button("Whole")
  b := ui.last()
  ui.done()
  if frame == 2 do log("heights", a.size.y, b.size.y)
end
''')
r = subprocess.run([rinc, app, '-frames', '3'], capture_output=True, text=True, timeout=60)
got = [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]
want = ['whole wrong 0 line true', 'compact wrong 0 line true', 'cloud wrong 0 line true', 'heights 6 12']
failed = 0
for w in want:
  if w in got: print('ok   ' + w)
  else:
    failed += 1
    print('FAIL wanted %r' % w)
if failed: print('got:', got)
print('the ui came through in its fonts' if not failed else '%d failed' % failed)
