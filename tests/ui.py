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

W, RIGHT, LEFT = '\\w', '\\x1b[C', '\\x1b[D'
def alt(letter): return '\\x1b[27;3;%d~' % ord(letter)
cases = [
  ('typed, Tab, Left and Right, Space, Enter', ['-type', 'Ann\\t' + W + RIGHT + W + RIGHT + W + '\\t' + W + LEFT + W + '\\t' + W + ' ' + W + '\\t' + W + '\\n'],
   ['Ann 7 0 false 1']),
  ('Alt letters: a value focused, a button pressed', ['-type', alt('v') + W + RIGHT + W + alt('s') + W + alt('s')], [' 6 1 true 2']),
  ('a controller: the d-pad and A', ['-hold', 'down 3-3, right 6-6, right 9-9, down 12-12, down 15-15, down 18-18, a 21-21'],
   [' 7 1 true 1']),
  ('a click: the check, then Reset', ['-type', RIGHT + W + RIGHT, '-click', '64,63@10, 240,76@20'], [' 5 1 false 0']),
  ('Esc to the app, and the keys the ui left', ['-type', '\\t' + W + 'q\\e'], ['back', 'key 113', ' 5 1 true 0']),
]
failed = 0
for name, args, want in cases:
  got = run(*args)
  if got != want:
    failed += 1
    print('FAIL %s: wanted %s, got %s' % (name, want, got))
  else:
    print('ok   %s' % name)
print('the ui came through' if not failed else '%d failed' % failed)
