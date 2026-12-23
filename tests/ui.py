"""The ui library (library/ui.rio), driven as a person would: the keyboard (typing, Tab, the arrows, Enter,
Space), Alt letters, a controller (the d-pad, A), the pointer (a click), and Esc left to the app
(ui.back), and the keys the ui didn't use to the app (ui.key). Each run logs the app's values at the end.

  python tests/ui.py path/to/rinc work-folder"""
import os, subprocess, sys

rinc, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
app = os.path.join(work, 'form.rio')
with open(app, 'w', newline='\n') as f:
  f.write('''import ui
name: Blob[..24]
volume := 5
speed := 1
music := true
saved := 0
frame := 0
draw* :: proc()
  frame += 1
  pc.cls(pc.theme(.bg))
  ui.begin()
  ui.title("Options")
  _ = ui.field("&Name", name)
  _ = ui.number("&Volume", &volume, 0, 10)
  _ = ui.choice("S&peed", &speed, "Slow|Normal|Fast")
  _ = ui.check("&Music", &music)
  ui.row(2)
  if ui.button("&Save") do saved += 1
  if ui.button("&Reset") do volume = 5
  if ui.button("Salt && P&epper") do log("pepper")
  ui.done()
  if ui.back() do log("back")
  for
    k := ui.key()
    if k < 0 do break
    log("key", k)
  end
  if frame == 40 do log(name.asString(), volume, speed, music, saved)
end
''')

def run(*more):
  r = subprocess.run([rinc, app, '-frames', '41'] + list(more), capture_output=True, text=True, timeout=60)
  return [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]

B = '\\'
W, RIGHT, LEFT = '\\w', '\\x1b[C', '\\x1b[D'
def alt(letter): return '\\x1b[27;3;%d~' % ord(letter)
cases = [
  ('a field: Left, then typed in place; Shift+Home, typed over it', ['-type', 'Ann' + LEFT + 'x' + B + 'x1b[1;2H' + 'Jo'], ['Jon 5 1 true 0']),
  ('typed, Tab, Left and Right, Space, Enter', ['-type', 'Ann\\t' + W + RIGHT + W + RIGHT + W + '\\t' + W + LEFT + W + '\\t' + W + ' ' + W + '\\t' + W + '\\n'],
   ['Ann 7 0 false 1']),
  ('Alt letters: a value focused, a button pressed', ['-type', alt('v') + W + RIGHT + W + alt('s') + W + alt('s')], [' 6 1 true 2']),
  ('a controller: the d-pad and A', ['-hold', 'down 3-3, right 6-6, right 9-9, down 12-12, down 15-15, down 18-18, a 21-21'],
   [' 7 1 true 1']),
  ('a click: the check, then Reset', ['-type', RIGHT + W + RIGHT, '-click', '64,63@10, 240,76@20'], [' 5 1 false 0']),
  ('typed at once: each key where focus is as it comes (after the Tab, not the field)', ['-type', 'Ann' + B + 'tq'], ['key 113', 'Ann 5 1 true 0']),
  ("a check's or a choice's letter: focused, not changed; Space then", ['-type', alt('m') + W + alt('p') + W + RIGHT + W + alt('m') + W + ' '], [' 5 2 false 0']),
  ('a plain letter, no field focused: its widget, as with Alt', ['-type', B + 't' + W + 's'], [' 5 1 true 1']),
  ('&& an & shown, the letter after it its own', ['-type', alt('e')], ['pepper', ' 5 1 true 0']),
  ('Esc to the app, and the keys the ui left', ['-type', '\\t' + W + 'q\\e'], ['key 113', 'back', ' 5 1 true 0']),
]
# step 2's: pages (tabs), a list, a question, a toast, a command
pages = os.path.join(work, 'pages.rio')
with open(pages, 'w', newline='\n') as f:
  f.write('''import ui
page := 0
pick := 0
chose := 0
saved := 0
asking := false
answered := -1
frame := 0
from := 0
pc.pointer(pc.Pointer.ui) # (a pointer app's, as Home: the right stick scrolls, as a wheel)
names := [10]String{"a", "b", "c", "d", "e", "f", "g", "h", "i", "j"}
commands := [1]pc.Command{{label = "&Save", keys = "Ctrl+S", key = 's' | pc.CTRL}}
draw* :: proc()
  frame += 1
  ui.begin()
  _ = ui.tabs("&List|M&ore||less", &page)
  if page == 0
    r := ui.list("", &pick, 10, 4)
    from = r.x
    for i in r.x..<r.y do ui.item(names[i])
    if ui.chosen() do chose += 1
  else
    if ui.command(commands[0]) do saved += 1
    if ui.button("&Delete") do asking = true
  end
  if asking
    a := ui.ask("Sure?", "&Yes|&No")
    if a >= 0
      answered = a
      asking = false
    end
  end
  ui.done()
  if frame == 40 do log(page, pick, chose, saved, answered, from)
end
''')
DOWN, CTRL_PGDN, CTRL_S = B + 'x1b[B', B + 'x1b[6;5~', B + 'x1b[27;5;115~'
pageCases = [
  ('a list: Down, Down, Enter', ['-type', DOWN + W + DOWN + W + B + 'n'], ['0 2 1 0 -1 0']),
  ('past its end: scrolled, kept to its last', ['-type', (DOWN + W) * 12], ['0 9 0 0 -1 6']),
  ('a click on a row, then again: chosen', ['-click', '30,38@5, 30,38@10', '-hold', 'y 99-99'], ['0 1 1 0 -1 0']), # (-hold: no A at the start)
  ("the next page (Ctrl+Page Down), a command's key", ['-type', CTRL_PGDN + W + CTRL_S], ['1 0 0 1 -1 0']),
  ("a question: an answer's letter", ['-type', CTRL_PGDN + W + alt('d') + W + 'y'], ['1 0 0 0 0 0']),
  ('a question: Esc, the last', ['-type', CTRL_PGDN + W + alt('d') + W + B + 'e'], ['1 0 0 0 1 0']),
  ('LB and RB: the pages', ['-hold', 'rb 3-3'], ['1 0 0 0 -1 0']),
  ('the wheel (the right stick, the pointer hidden): scrolled, the pick kept', ['-hold', 'rsdown 3-30'], ['0 0 0 0 -1 6']),
  ('scrolled away, then Down (the d-pad): the pick moved, brought back into view', ['-hold', 'rsdown 2-24, down 30-30'], ['0 1 0 0 -1 1']),
  ("a page's Alt letter", ['-type', alt('o')], ['1 0 0 0 -1 0']),
]
dup = os.path.join(work, 'dup.rio') # (two widgets with one letter: said in the log, once)
with open(dup, 'w', newline='\n') as f:
  f.write('import ui\ndraw* :: proc()\n  ui.begin()\n  _ = ui.button("&Go")\n  _ = ui.button("&Get")\n  ui.done()\nend\n')
r = subprocess.run([rinc, dup, '-frames', '5'], capture_output=True, text=True, timeout=60)
cases.append(('a letter two widgets have: said once', None, ['ui: two widgets with the letter Get (Alt and its letter, or the letter alone, reach the first)'],
              [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
# a menu (an item's letter; one that can't be done, dim, not picked; Esc), a question with a line of text
# (part of it selected as it's shown, typed over; Enter), text viewed (End: its last lines)
dialogs = os.path.join(work, 'dialogs.rio')
with open(dialogs, 'w', newline='\n') as f:
  f.write('''import ui
mode := 0
name: Blob[..24]
top := 0
lines: Blob[..400]
for i in 0..<30 do _ = lines.print("line ", i, "\\n")
frame := 0
draw* :: proc()
  frame += 1
  ui.begin()
  if ui.button("&Menu") do mode = 1
  if ui.button("&Name")
    mode = 2
    name.clear()
    _ = name.print("name.txt")
  end
  ui.view("", lines.asString(), &top, 5)
  if mode == 1
    r := ui.menu("Things", "&Apple|~&Banana|&Cherry")
    if r != -1
      log("menu", r)
      mode = 0
    end
  end
  if mode == 2
    r := ui.askText("Rename to:", name, 0, 4)
    if r != -1
      log("asked", r, name.asString())
      mode = 0
    end
  end
  ui.done()
  if frame == 40 do log("top", top)
end
''')
dialogCases = [
  ("a menu: an item's letter", B + 'f' + 'm' + W + 'c', ['menu 2', 'top 0']),
  ("a menu: one that can't be done isn't picked; Esc closes it", B + 'f' + 'm' + W + 'b' + W + B + 'e', ['menu -2', 'top 0']),
  ('a question with text: its part selected, typed over; Enter', B + 'f' + 'n' + W + 'x' + W + B + 'n', ['asked 0 x.txt', 'top 0']),
  ('text viewed: End, its last lines; Home, its first', B + 'f' + B + 't' + W + B + 't' + W + B + 'x1b[F', ['top 25']),
]
for name, keys, want in dialogCases:
  r = subprocess.run([rinc, dialogs, '-frames', '41', '-type', keys], capture_output=True, text=True, timeout=60)
  cases.append((name, None, want, [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
wrapped = os.path.join(work, 'wrapped.rio') # (a long line broken over rows: 200 characters, 50 a row, 4 rows; 2 shown, End: row 2)
with open(wrapped, 'w', newline='\n') as f:
  f.write('import ui\nlong: Blob[..256]\nfor i in 0..<200 do _ = long.push(\'a\' + i % 26)\ntop := 0\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  ui.view("", long.asString(), &top, 2, true)\n  ui.done()\n  if frame == 20 do log("top", top)\nend\n')
r = subprocess.run([rinc, wrapped, '-frames', '21', '-type', B + 'f' + B + 'x1b[F'], capture_output=True, text=True, timeout=60)
cases.append(('text wrapped: its rows, End to the last of them', None, ['top 2'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
many = os.path.join(work, 'many.rio') # (a list picking many: a mark a row, the app's)
with open(many, 'w', newline='\n') as f:
  f.write('import ui\npick := 0\nmarks: [6]Bool\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  r := ui.list("", &pick, 6, 6, marks[0..<6])\n  for i in r.x..<r.y do ui.item("row")\n  ui.done()\n  if frame == 30\n    out: Blob[..16]\n    for i in 0..<6\n      if marks[i] do _ = out.push(\'0\' + i)\n    end\n    log(pick, out.asString())\n  end\nend\n')
SHIFT_DOWN, CTRL_SPACE, CTRL_A = B + 'x1b[1;2B', B + 'x1b[27;5;32~', B + 'x1b[27;5;97~'
for name, keys, want in [('many: Shift+Down, a run from where the last move left the anchor', B + 'x1b[B' + W + SHIFT_DOWN + W + SHIFT_DOWN, ['3 123']),
                         ('many: a move picks none; Ctrl+Down moves alone; Ctrl+Space picks there', B + 'x1b[B' + W + CTRL_SPACE + W + B + 'x1b[1;5B' + W + B + 'x1b[1;5B' + W + CTRL_SPACE, ['3 13']),
                         ('many: Ctrl+A, all of them; a move, none', CTRL_A + W + B + 'x1b[B', ['1 ']),
                         ('many: Ctrl+A', CTRL_A, ['0 012345'])]:
  r = subprocess.run([rinc, many, '-frames', '31', '-type', keys], capture_output=True, text=True, timeout=60)
  cases.append((name, None, want, [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
# the screen as it's drawn (rinc -o): a toast in the bottom line alone, covering nothing of the app's; the
# hints cut where a word ends, not in one
def screen(path):
  data = open(path, 'rb').read()
  head = data.split(b'\n', 1)[0].split()
  w, h = int(head[1]), int(head[2])
  body = data[data.index(b'255\n') + 4:]
  return w, h, lambda x, y: body[(y * w + x) * 3:(y * w + x) * 3 + 3]
toast = os.path.join(work, 'toast.rio')
with open(toast, 'w', newline='\n') as f:
  f.write('import ui\nframe := 0\ndraw* :: proc()\n  frame += 1\n  pc.cls(8)\n  ui.begin()\n  if frame == 2 do ui.toast("A toast, its words long enough to reach well across the screen")\n  ui.done()\n  ui.hints()\nend\n')
shot = os.path.join(work, 'toast.ppm')
subprocess.run([rinc, toast, '-frames', '30', '-o', shot], capture_output=True, text=True, timeout=60)
w, h, px = screen(shot)
red = px(5, 5)
covered = sum(1 for y in range(h - 12) for x in range(0, w, 3) if px(x, y) != red)
lit = sum(1 for x in range(0, w, 2) if px(x, h - 6) != red)
cases.append(('a toast: in the bottom line alone', None, ['0 over the app', 'the bottom line its'], ['%d over the app' % covered, 'the bottom line its' if lit > 0 else 'nothing in the bottom line']))
hinted = os.path.join(work, 'hint.rio')
with open(hinted, 'w', newline='\n') as f:
  f.write('import ui\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  ui.done()\n  ui.hint("' + 'x' * 40 + ' ' + 'y' * 20 + '")\n  ui.hints()\nend\n')
shot = os.path.join(work, 'hint.ppm')
subprocess.run([rinc, hinted, '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60)
w, h, px = screen(shot)
bar = px(w - 1, h - 2)
xs = sum(1 for x in range(6, 6 + 40 * 6) for y in range(h - 12, h) if px(x, y) != bar)
ys = sum(1 for x in range(6 + 41 * 6, w) for y in range(h - 12, h) if px(x, y) != bar)
cases.append(('hints too long: cut where a word ends', None, ['its words', 'nothing of the cut word'], ['its words' if xs > 0 else 'no words', 'nothing of the cut word' if ys == 0 else '%d pixels of it' % ys]))
edge = os.path.join(work, 'edge.rio') # (the focus highlight: the widget's box, nothing of it past a field's edge)
with open(edge, 'w', newline='\n') as f:
  f.write('import ui\nname: Blob[..8]\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  _ = ui.field("&Name", name)\n  ui.done()\nend\n')
shot = os.path.join(work, 'edge.ppm')
subprocess.run([rinc, edge, '-frames', '20', '-o', shot], capture_output=True, text=True, timeout=60)
w, h, px = screen(shot)
back = px(w - 1, 3)
past = sum(1 for y in range(0, 30) for x in range(w - 6, w) if px(x, y) != back)
cases.append(("the focus highlight: nothing of it past the widget's edge", None, ['0 past it'], ['%d past it' % past]))
strips = [] # (a list's row too long for it: its words cut at the row's box, pc.clip; past it, as with a short one)
for word in ['a', 'w' * 60]:
  longRow = os.path.join(work, 'longrow.rio')
  with open(longRow, 'w', newline='\n') as f:
    f.write('import ui\npick := 0\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  r := ui.list("Files", &pick, 2, 2)\n'
      '  for i in r.x..<r.y do ui.item("' + word + '")\n  edge := ui.last().corner().x\n  ui.done()\n  log("edge", edge)\nend\n')
  shot = os.path.join(work, 'longrow.ppm')
  out = subprocess.run([rinc, longRow, '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60).stdout
  w, h, px = screen(shot)
  edge = int(out.split('edge')[-1].split()[0])
  strips.append([px(x, y) for y in range(h) for x in range(edge, w)])
past = sum(1 for p, q in zip(strips[0], strips[1]) if p != q)
cases.append(("a list's row too long: its words cut at its box", None, ['0 past it'], ['%d past it' % past]))
escMenu = os.path.join(work, 'escmenu.rio') # (Esc closing a menu: its own, not the app's too)
with open(escMenu, 'w', newline='\n') as f:
  f.write('import ui\nup := false\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  if ui.button("&Menu") do up = true\n  if up and ui.menu("Things", "&One|&Two") != -1 do up = false\n  ui.done()\n  if ui.back() do log("back too")\n  if frame == 20 do log("menu up", up)\nend\n')
r = subprocess.run([rinc, escMenu, '-frames', '21', '-type', B + 'f' + 'm' + W + B + 'e'], capture_output=True, text=True, timeout=60)
cases.append(("Esc closing a menu: not the app's back too", None, ['menu up false'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
rowAtApp = os.path.join(work, 'rowat.rio') # (rowAt below a list's last row, in its box: none, not a row past its count)
with open(rowAtApp, 'w', newline='\n') as f:
  f.write('import ui\npick := 0\nonce := false\nnames := [3]String{"a", "b", "c"}\ndraw* :: proc()\n  ui.begin()\n  r := ui.list("&List", &pick, 3, 8)\n  for i in r.x..<r.y do ui.item(names[i])\n  b := ui.last()\n  ui.done()\n  if not once do log("rows", ui.rowAt(b.pos + {4, 4}), ui.rowAt(b.pos + {4, 40}))\n  once = true\nend\n')
r = subprocess.run([rinc, rowAtApp, '-frames', '3'], capture_output=True, text=True, timeout=60)
cases.append(("rowAt: its last row, and none below it", None, ['rows 2 -1'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
fitApp = os.path.join(work, 'fitted.rio') # (ui.fitted: cut where a word ends, the comma before it left off; what fits, whole)
with open(fitApp, 'w', newline='\n') as f:
  f.write('import ui\nlog(ui.fitted("one two, three", 60), "|", ui.fitted("short", 60), "|", ui.fitted("abcdefghijklmno", 60), "|")\n')
r = subprocess.run([rinc, fitApp, '-frames', '1'], capture_output=True, text=True, timeout=60)
cases.append(("fitted: cut at a word, its comma left off", None, ['one two | short | abcdefghij |'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
fillApp = os.path.join(work, 'fill.rio') # (ui.rowsLeft: a list of that many ends a gap above the hints' line)
with open(fillApp, 'w', newline='\n') as f:
  f.write('import ui\npick := 0\nonce := false\ndraw* :: proc()\n  ui.begin()\n  ui.title("Things")\n  _ = ui.list("", &pick, 40, ui.rowsLeft())\n  b := ui.last()\n  ui.done()\n  if not once do log("room", pc.screenSize().y - 12 - (b.pos.y + b.size.y))\n  once = true\nend\n')
r = subprocess.run([rinc, fillApp, '-frames', '2'], capture_output=True, text=True, timeout=60)
got = [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]
room = int(got[0].split()[1]) if got and got[0].startswith('room ') else -99
cases.append(("rowsLeft: a list down to a gap above the hints", None, ['a gap of 1 to 12'], ['a gap of 1 to 12' if 1 <= room <= 12 else 'a gap of %d' % room]))
for findText, wantText in (('', False), ('zz', True)): # (an empty list after a find: says nothing matches, something typed; else nothing)
  noneApp = os.path.join(work, 'none%d.rio' % len(findText))
  with open(noneApp, 'w', newline='\n') as f:
    f.write('import ui\npick := 0\nq: Blob[..8]\n_ = q.print("' + findText + '")\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  _ = ui.find("&Find", q)\n  _ = ui.list("", &pick, 0, 5)\n  ui.done()\nend\n')
  shot = os.path.join(work, 'none%d.ppm' % len(findText))
  subprocess.run([rinc, noneApp, '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60)
  w, h, px = screen(shot)
  bar = px(w // 2, 60)
  lit = sum(1 for y in range(28, 42) for x in range(6, 120) if px(x, y) != bar)
  cases.append(("an empty list after a find%s: %s" % (' with text' if findText else '', 'nothing matches, said' if wantText else 'nothing said'), None, ['ok'], ['ok' if (lit > 0) == wantText else '%d pixels of words' % lit]))
viewApp = os.path.join(work, 'viewfocus.rio') # (a view focused: a frame of the pick's color around it, as it has no pick)
with open(viewApp, 'w', newline='\n') as f:
  f.write('import ui\ntop := 0\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  ui.view("", "some words", &top, 5)\n  b := ui.last()\n  ui.done()\n  log("box", b.pos.x, b.pos.y, b.size.x, b.size.y, "pick", pc.theme(.pick))\nend\n')
shot = os.path.join(work, 'viewfocus.ppm')
r = subprocess.run([rinc, viewApp, '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60)
line = [l for l in r.stdout.replace('\r', '').split('\n') if l.startswith('box ')][-1].split()
bx, by, bw, bh = int(line[1]), int(line[2]), int(line[3]), int(line[4])
w, h, px = screen(shot)
edge = [px(x, by) for x in range(bx + 2, bx + bw - 2)] + [px(bx, y) for y in range(by + 2, by + bh - 2)]
inside = px(bx + bw // 2, by + bh - 4)
cases.append(("a view focused: a frame around it", None, ['framed'], ['framed' if len(set(edge)) == 1 and edge[0] != inside else 'no frame']))
twoApp = os.path.join(work, 'unlabeled.rio') # (two widgets with no label: each its own, focus going from one to the other)
with open(twoApp, 'w', newline='\n') as f:
  f.write('import ui\na: Blob[..8]\nb: Blob[..8]\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  _ = ui.field("", a)\n  _ = ui.field("", b)\n  ui.done()\n  if frame == 20 do log("[" , a.asString(), "|", b.asString(), "]")\nend\n')
r = subprocess.run([rinc, twoApp, '-frames', '21', '-type', 'a\\t\\wb'], capture_output=True, text=True, timeout=60)
cases.append(("two fields with no label: each its own", None, ['[ a | b ]'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
areaApp = os.path.join(work, 'area.rio') # (ui.area: its keys the app's while focused; typing, plain letters too; Alt still jumps)
with open(areaApp, 'w', newline='\n') as f:
  f.write('''import ui
n := 0
x := 0
y := 0
typed: Blob[..16]
frame := 0
draw* :: proc()
  frame += 1
  ui.begin()
  _ = ui.number("&Number", &n, 0, 9)
  _ = ui.area("&Chart", 40, true)
  if ui.hasFocus()
    m := ui.areaMove()
    x += m.x
    y += m.y
    for
      k := ui.areaKey()
      if k < 0 do break
      _ = typed.push(k & 255)
    end
  end
  ui.done()
  if frame == 30 do log("n", n, "x", x, "y", y, "typed", typed.asString())
end
''')
for name, keys, want in (
    ("an area: Tab to it, its arrows and letters the app's (Up and Down too, not moving focus)", '\\t' + B + 'x1b[C' + B + 'x1b[C' + B + 'x1b[B' + 'nab', ['n 0 x 2 y 1 typed nab']),
    ("an area: Alt and a letter still jumps (to the number, which then changes)", '\\tq' + B + 'x1b[27;3;110~' + B + 'x1b[C', ['n 1 x 0 y 0 typed q'])):
  r = subprocess.run([rinc, areaApp, '-frames', '31', '-type', keys], capture_output=True, text=True, timeout=60)
  cases.append((name, None, want, [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
flexAreaApp = os.path.join(work, 'flexarea.rio') # (an area as a flex down the page: its label a line above, as a list's; its box all the width and its share of the height; a fixed one's label beside it)
with open(flexAreaApp, 'w', newline='\n') as f:
  f.write('import ui\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  a := ui.area("&Lane", 20)\n  ui.next({flex = 1})\n  b := ui.area("&Roll", 20)\n  ui.done()\n  ui.hints()\n  if frame == 5\n    log("lane", a.pos.x > 20, a.size.y)\n    log("roll", b.pos.x < 10, b.pos.y - (a.pos.y + a.size.y) > 10, b.size.x > 300, b.size.y > 100)\n  end\nend\n')
r = subprocess.run([rinc, flexAreaApp, '-frames', '6'], capture_output=True, text=True, timeout=60)
cases.append(("an area as a flex: its label above, its box the width and its share of the height (a fixed one's label beside it)", None, ['lane true 20', 'roll true true true true'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
digitsApp = os.path.join(work, 'digits.rio') # (a number's digits typed, frame after frame, with another number on the page: they add up, the other not starting them afresh)
with open(digitsApp, 'w', newline='\n') as f:
  f.write('import ui\na := 0\nn := 32\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  _ = ui.number("&Alpha", &a, 0, 9)\n  _ = ui.number("Ste&ps", &n, 1, 64)\n  ui.done()\n  if frame == 30 do log(a, n)\nend\n')
r = subprocess.run([rinc, digitsApp, '-frames', '31', '-type', '\\t' + W + '3' + W + '3'], capture_output=True, text=True, timeout=60)
cases.append(("a number's digits typed a frame apart, another number on the page: 33", None, ['0 33'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
areaAtApp = os.path.join(work, 'areaat.rio') # (ui.areaAt: areas at boxes the app lays out, side by side: the box as given; Tab between them, Alt and a letter to one; each's arrows its own)
with open(areaAtApp, 'w', newline='\n') as f:
  f.write('import ui\nax := 0\nbx := 0\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  a := ui.areaAt("&Left", pc.Rect.of({4, 20}, {100, 80}))\n  if ui.hasFocus() do ax += ui.areaMove().x\n  b := ui.areaAt("&Right", pc.Rect.of({120, 20}, {100, 80}))\n  if ui.hasFocus() do bx += ui.areaMove().x\n  ui.done()\n  if frame == 40 do log(a.pos.x, b.pos.x, b.size.y, ax, bx)\nend\n')
r = subprocess.run([rinc, areaAtApp, '-frames', '41', '-type', W + B + 'x1b[C' + W + '\\t' + W + B + 'x1b[C' + W + B + 'x1b[C' + W + alt('l') + W + B + 'x1b[C'], capture_output=True, text=True, timeout=60)
cases.append(("areas at the app's boxes: as given; Tab, an Alt letter and the arrows as an area's", None, ['4 120 80 2 2'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
tipsApp = os.path.join(work, 'tips.rio') # (key tips: while Alt's held, a badge with each widget's letter at its corner, an area at the app's box too; ui.tip, the app's own, where it says)
with open(tipsApp, 'w', newline='\n') as f:
  f.write('import ui\nn := 0\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  _ = ui.number("&Number", &n, 0, 9)\n  _ = ui.number("Count &x", &n, 0, 9)\n  _ = ui.areaAt("&Chart", pc.Rect.of({120, 100}, {80, 60}))\n  ui.done()\n  if ui.tipsShown() do ui.tip("Pencil P", {40, 180})\nend\n')
tipShots = {}
for name, more in (('alt', ['-alt', '10']), ('none', [])):
  shot = os.path.join(work, 'tips%s.ppm' % name)
  subprocess.run([rinc, tipsApp, '-frames', '5', '-o', shot] + more, capture_output=True, text=True, timeout=60)
  tipShots[name] = open(shot, 'rb').read()[-320 * 240 * 3:]
def px(name, x, y): return tipShots[name][(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
def badge(x, y): return 'badge' if any(px('alt', x + dx, y + dy) != px('none', x + dx, y + dy) for dx in range(6) for dy in range(8)) else 'none'
cases.append(("key tips while Alt's held: on a labeled widget, an area at the app's box, and the app's own (ui.tip)", None, ['badge', 'badge', 'badge'],
  [badge(6, 14), badge(120, 100), badge(40, 180)]))
cases.append(("key tips while Alt's held: the label's letter in the badge only, not underlined in it (Count &x: its x, far from the badge)", None, ['none'],
  ['none' if all(px('alt', x, y) == px('none', x, y) for x in range(30, 90) for y in range(22, 60)) else 'changed']))
focusApp = os.path.join(work, 'focusat.rio') # (focusOn: a widget by its label, to start at; focusId and focusAt: one kept and put back; keys from the first frame for it)
with open(focusApp, 'w', newline='\n') as f:
  f.write('import ui\na := 0\nb := 0\nc := 0\nframe := 0\nkept := 0\nui.focusOn("&Beta")\ndraw* :: proc()\n  frame += 1\n  if frame == 10 do ui.focusAt(kept)\n  ui.begin()\n  _ = ui.number("&Alpha", &a, 0, 9)\n  _ = ui.number("&Beta", &b, 0, 9)\n  _ = ui.number("&Gamma", &c, 0, 9)\n  ui.done()\n  if frame == 3\n    kept = ui.focusId()\n    ui.focusOn("&Gamma")\n  end\n  if frame == 20 do log(a, b, c)\nend\n')
r = subprocess.run([rinc, focusApp, '-frames', '21', '-type', B + 'x1b[C' + W + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'f' + B + 'x1b[C'], capture_output=True, text=True, timeout=60)
cases.append(("focusOn, from the first frame (its keys waiting for it); focusId kept, focusAt back to it", None, ['0 2 0'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
shots = {} # (a number's words: its lowest values shown as them, the rest as digits)
for name, value, words in (('w0', 0, ', "off"'), ('d0', 0, ''), ('w1', 1, ', "off"'), ('d1', 1, '')):
  wordApp = os.path.join(work, 'words%s.rio' % name)
  with open(wordApp, 'w', newline='\n') as f:
    f.write('import ui\nn := %d\nb := false\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  _ = ui.check("&Box", &b)\n  _ = ui.number("&Loop", &n, 0, 9%s)\n  ui.done()\nend\n' % (value, words))
  shot = os.path.join(work, 'words%s.ppm' % name)
  subprocess.run([rinc, wordApp, '-frames', '3', '-o', shot], capture_output=True, text=True, timeout=60)
  shots[name] = open(shot, 'rb').read()
cases.append(("a number's words: its lowest value as a word, the rest as digits", None, ['the word differs', 'digits alike'],
  ['the word differs' if shots['w0'] != shots['d0'] else 'the same as its digit', 'digits alike' if shots['w1'] == shots['d1'] else 'digits differ']))
toastShots = {} # (a toast's words copied: the app's message written over after, it shows them still, as the same words given outright do)
for name, call in (('copy', '    _ = message.print("Saved the tune")\n    ui.toast(message.asString())\n    message.clear()\n    _ = message.print("XXXXXXXXXXXXXXXX")\n'), ('same', '    ui.toast("Saved the tune")\n'), ('none', '    ui.toast("")\n')):
  toastApp = os.path.join(work, 'toast%s.rio' % name)
  with open(toastApp, 'w', newline='\n') as f:
    f.write('import ui\nframe := 0\nmessage: Blob[..32]\ndraw* :: proc()\n  frame += 1\n  pc.cls(8)\n  ui.begin()\n  ui.done()\n  if frame == 2\n' + call + '  end\n  ui.hints()\nend\n')
  shot = os.path.join(work, 'toast%s.ppm' % name)
  subprocess.run([rinc, toastApp, '-frames', '30', '-o', shot], capture_output=True, text=True, timeout=60)
  toastShots[name] = open(shot, 'rb').read()
cases.append(("a toast's words copied: shown though the app's message was written over", None, ['as given outright', 'not empty'],
  ['as given outright' if toastShots['copy'] == toastShots['same'] else 'not as given', 'not empty' if toastShots['copy'] != toastShots['none'] else 'empty']))
escApp = os.path.join(work, 'firstesc.rio') # (Esc typed in the first frame: the app's back, a frame later)
with open(escApp, 'w', newline='\n') as f:
  f.write('import ui\nframe := 0\ndraw* :: proc()\n  frame += 1\n  ui.begin()\n  _ = ui.button("&Go")\n  ui.done()\n  if ui.back() do log("back")\nend\n')
r = subprocess.run([rinc, escApp, '-frames', '5', '-type', B + 'e'], capture_output=True, text=True, timeout=60)
cases.append(("Esc in the first frame: the app's back", None, ['back'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
listApp = os.path.join(work, 'listing.rio') # (the command list, opened by the app on a key from a typing area: every key typed after, the list's; none read ahead, the first frame's keys waiting a frame though)
with open(listApp, 'w', newline='\n') as f:
  f.write('''import ui
cmds := [2]pc.Command{{label = "lum", keys = "", key = 4001}, {label = "plum", keys = "", key = 4002}}
commandList* :: proc() -> []pc.Command do return cmds[0..<2]
ui.focusOn("&Keys")
draw* :: proc()
  ui.begin()
  _ = ui.area("&Keys", 20, true)
  for
    k := ui.areaKey()
    if k < 0 do break
    if k == 'l' | pc.CTRL do pc.showCommands()
    if k >= 4000 and k < 5000 do log("picked", k)
    if k == 'q' do log("q, typed in the first frame: the area's")
  end
  ui.done()
  for
    k := ui.key()
    if k < 0 do break
    if k >= 4000 and k < 5000 do log("picked", k)
  end
end
''')
r = subprocess.run([rinc, listApp, '-frames', '30', '-type', 'q' + B + 'x0c' + W + 'plum' + B + 'n'], capture_output=True, text=True, timeout=60)
cases.append(("a typing area from the first frame; the command list opened on its key: every key typed after it the list's", None, ["q, typed in the first frame: the area's", 'picked 4002'], [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
plainColors = {} # (ui.next plain: a list on the screen's own background, focused or not; else on a panel)
for name, plainCall in (('plain', '  ui.next({plain = true})\n'), ('panel', '')):
  plainApp = os.path.join(work, '%s.rio' % name)
  with open(plainApp, 'w', newline='\n') as f:
    f.write('import ui\npick := 0\ntop := 0\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n' + plainCall + '  _ = ui.list("", &pick, 1, 6)\n' + plainCall + '  ui.view("", "words", &top, 4)\n  ui.done()\nend\n')
  shot = os.path.join(work, '%s.ppm' % name)
  subprocess.run([rinc, plainApp, '-frames', '20', '-type', '\\t\\w', '-o', shot], capture_output=True, text=True, timeout=60)
  w, h, px = screen(shot)
  plainColors[name] = (px(w // 2, 6 + 12 * 4), px(w // 2, 6 + 12 * 6 + 3 + 12 * 3), px(1, 1), px(6, 6 + 12 * 3)) # (inside the list, below its row; inside the view, below its words; the screen; the list's left edge, it not focused)
inList, inView, back, listEdge = plainColors['plain']
pList, pView, _, _ = plainColors['panel']
cases.append(("ui.next plain: the list and the view (focused) on the screen's background, the list not focused unframed; else on a panel", None, ['plain', 'unframed', 'panels'],
  ['plain' if inList == back and inView == back else 'not plain', 'unframed' if listEdge == back else 'framed', 'panels' if pList != back and pView != back else 'no panels']))
bars = {} # (a dialog's hints, as it's laid out: a menu's Up Down, a question's Left Right, text's Type)
for kind, call in (('menu', 'ui.menu("Things", "&One|&Two")'), ('ask', 'ui.ask("Sure?", "&Yes|&No")'), ('text', 'ui.askText("Say:", said)')):
  hintApp = os.path.join(work, 'hint%s.rio' % kind)
  with open(hintApp, 'w', newline='\n') as f:
    f.write('import ui\nsaid: Blob[..8]\ndraw* :: proc()\n  pc.cls(1)\n  ui.begin()\n  _ = ' + call + '\n  ui.done()\n  ui.hints()\nend\n')
  shot = os.path.join(work, 'hint%s.ppm' % kind)
  subprocess.run([rinc, hintApp, '-frames', '4', '-o', shot], capture_output=True, text=True, timeout=60)
  w, h, px = screen(shot)
  bars[kind] = b''.join(px(x, y) for y in range(h - 12, h) for x in range(0, w))
cases.append(("each dialog's hints, its own", None, ['3 kinds'], ['%d kinds' % len(set(bars.values()))]))
for name, args, want in pageCases:
  r = subprocess.run([rinc, pages, '-frames', '41'] + args, capture_output=True, text=True, timeout=60)
  got = [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]
  cases.append((name, None, want, got))
failed = 0
for case in cases:
  name, args, want = case[0], case[1], case[2]
  got = case[3] if len(case) > 3 else run(*args)
  if got != want:
    failed += 1
    print('FAIL %s: wanted %s, got %s' % (name, want, got))
  else:
    print('ok   %s' % name)
print('the ui came through' if not failed else '%d failed' % failed)
