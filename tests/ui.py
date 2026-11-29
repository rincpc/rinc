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
names := [10]String{"a", "b", "c", "d", "e", "f", "g", "h", "i", "j"}
commands := [1]pc.Command{{label = "&Save", keys = "Ctrl+S", key = 's' | pc.CTRL}}
draw* :: proc()
  frame += 1
  ui.begin()
  _ = ui.tabs("&List|M&ore||less", &page)
  if page == 0
    r := ui.list("", &pick, 10, 4)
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
  if frame == 40 do log(page, pick, chose, saved, answered)
end
''')
DOWN, CTRL_PGDN, CTRL_S = B + 'x1b[B', B + 'x1b[6;5~', B + 'x1b[27;5;115~'
pageCases = [
  ('a list: Down, Down, Enter', ['-type', DOWN + W + DOWN + W + B + 'n'], ['0 2 1 0 -1']),
  ('past its end: scrolled, kept to its last', ['-type', (DOWN + W) * 12], ['0 9 0 0 -1']),
  ('a click on a row, then again: chosen', ['-click', '30,38@5, 30,38@10', '-hold', 'y 99-99'], ['0 1 1 0 -1']), # (-hold: no A at the start)
  ("the next page (Ctrl+Page Down), a command's key", ['-type', CTRL_PGDN + W + CTRL_S], ['1 0 0 1 -1']),
  ("a question: an answer's letter", ['-type', CTRL_PGDN + W + alt('d') + W + 'y'], ['1 0 0 0 0']),
  ('a question: Esc, the last', ['-type', CTRL_PGDN + W + alt('d') + W + B + 'e'], ['1 0 0 0 1']),
  ('LB and RB: the pages', ['-hold', 'rb 3-3'], ['1 0 0 0 -1']),
  ("a page's Alt letter", ['-type', alt('o')], ['1 0 0 0 -1']),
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
for name, keys, want in [('many: a move picks one; Shift+Down, a run from the anchor', B + 'x1b[B' + W + SHIFT_DOWN + W + SHIFT_DOWN, ['3 123']),
                         ('many: Ctrl+Space adds the pick, a plain move picks it alone again', B + 'x1b[B' + W + B + 'x1b[1;5B' + W + B + 'x1b[1;5B' + W + CTRL_SPACE, ['3 13']),
                         ('many: Ctrl+A, all of them; a move, the pick alone', CTRL_A + W + B + 'x1b[B', ['1 1']),
                         ('many: Ctrl+A', CTRL_A, ['0 012345'])]:
  r = subprocess.run([rinc, many, '-frames', '31', '-type', keys], capture_output=True, text=True, timeout=60)
  cases.append((name, None, want, [l for l in (r.stdout + r.stderr).replace('\r', '').split('\n') if l.strip()]))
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
