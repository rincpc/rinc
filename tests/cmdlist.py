"""python cmdlist.py path/to/rinc work-folder: the command list (Sys+P) and what's around it:
- Print Screen while it's up saves the screen (it used to wait for the list to close)
- what's typed narrows it a word at a time, each word anywhere in a label: "delete line" picks "Delete
  the lines" (it used to need the label's own run of letters)
- another app started while it's up (Sys+H here; Ctrl-C over serial starting the console, on a board)
  starts without it: the list closed, not left over the new app taking its typing and its frames
- Ctrl+Shift+P opens it too, in any app, as Sys+P does, and isn't typed to the app (Edit's and Files' own
  had been the only ones)"""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
put('data/apps/game/game.rio', '''list := [1]pc.Command{{label = "Delete the lines", keys = "^K", key = 11}}
commandList* :: proc() -> []pc.Command do return list[]
update* :: proc()
  k := pc.key()
  for k >= 0
    log("key", k)
    k = pc.key()
  end
end
draw* :: proc()
  pc.cls(3)
end
''')
put('data/apps/game/help/README.md', '# game\n')
put('data/apps/help/help.rio', 'frames := 0\nupdate* :: proc()\n  frames += 1\n  if frames == 5 do log("help ran its frames")\nend\n')
def run(typed):
  r = subprocess.run([rinc, '-data', os.path.join(work, 'data'), '-app', 'game', '-frames', '40', '-type', typed], capture_output=True, text=True, timeout=60)
  return (r.stdout + r.stderr).replace('\r', '')
failed = 0
run(r'\sp\w\x1b[57361u')
if not os.path.exists(os.path.join(work, 'data', 'shots', 'game-1.png')):
  print('FAIL: Print Screen with the command list up saved nothing'); failed += 1
out = run(r'\sp\wdelete line\n\w')
if 'key 11' not in out.split('\n'):
  print('FAIL: "delete line" picked nothing (each word, anywhere in a label):\n' + out[-300:]); failed += 1
out = run(r'\sp\w\sh')
if 'help ran its frames' not in out.split('\n'):
  print('FAIL: the app started with the command list up ran no frames (the list left over it):\n' + out[-400:]); failed += 1
out = run(r'\x1b[112;6u\wdelete line\n\w') # (Ctrl+Shift+P: p, with Shift and Ctrl, as a terminal's kitty keys send it)
keys = [l for l in out.split('\n') if l.startswith('key ')]
if keys != ['key 11']:
  print('FAIL: Ctrl+Shift+P opened no command list, or reached the app (wanted only key 11, picked from it): %s\n%s' % (keys, out[-300:])); failed += 1
put('data/apps/still/still.rio', 'draw* :: proc()\n  pc.cls(5)\nend\n') # (an app reading no keys: Ctrl+Shift+P still opens the list)
put('data/apps/still/help/README.md', '# still\n')
r = subprocess.run([rinc, '-data', os.path.join(work, 'data'), '-app', 'still', '-frames', '40', '-type', r'\x1b[27;6;112~\whelp\n\w'], capture_output=True, text=True, timeout=60)
if 'help ran its frames' not in (r.stdout + r.stderr).split('\n'):
  print('FAIL: Ctrl+Shift+P in an app reading no keys opened no list (its help picked from it):\n' + (r.stdout + r.stderr)[-300:]); failed += 1
shutil.rmtree(work, ignore_errors=True)
if failed: sys.exit(1)
print('the command list came through')
