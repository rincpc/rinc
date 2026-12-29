"""python editor.py path/to/rinc path/to/system folder: the editor, on files by path, typed at: it starts
with the active app or project, saves, opens a file through Files (Ctrl+O), saves as through Files
(Ctrl+Shift+S), saves an installed app's file in its project, made first, and does a command from its
list (Ctrl+Shift+P). docs/spec/apps.md#the-editor"""
import os, shutil, subprocess, sys

rinc, system, data = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
SAVE, OPEN, SAVE_AS, ALL, RUN, F5 = '\\x13', '\\x0f', '\\x1b[27;6;115~', '\\x1b[27;6;112~', '\\x1b[15~', '\\x1b[15~' # (RUN: F5; not Ctrl+E, which other apps' edit, nor Ctrl+R, near the system key's R)
DOWN = '\\x1b[B'
CTRL_TAB, CTRL_SHIFT_TAB = '\\x1b[27;5;9~', '\\x1b[27;6;9~'

def put(path, text):
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='', encoding='utf-8') as f: f.write(text)
def get(path):
  path = os.path.join(data, *path.split('/'))
  return open(path, newline='', encoding='utf-8').read() if os.path.exists(path) else None
def typing(keys, frames=120, ctrl=0): # (ctrl: Ctrl held for that many frames first, as pc.modsHeld says; \\u waits for it)
  return subprocess.run([rinc, '-data', data, '-app', 'edit', '-frames', str(frames), '-type', keys] + (['-ctrl', str(ctrl)] if ctrl else []),
                        capture_output=True, text=True, timeout=60).stdout
def check(ok, why):
  if not ok: sys.exit('FAIL: ' + why)

shutil.rmtree(data, ignore_errors=True)
for app in ('edit', 'files'): # (installed: their folders, parts and all)
  shutil.copytree(os.path.join(system, app), os.path.join(data, 'apps', app))
put('projects/demo/demo.rio', 'log(1)\n')
put('projects/demo/parts/a.rio', 'a :: 1\n')
put('apps/live/live.rio', 'log(2)\n')
put('settings/active', 'demo+')

typing('X' + SAVE) # (a capital: typed as itself, though an app's keys match either case)
check(get('projects/demo/demo.rio') == 'Xlog(1)\n', 'the active project, edited and saved: %r' % get('projects/demo/demo.rio'))
typing(OPEN + DOWN + '\\n' + DOWN + '\\n') # (Files: .., parts, demo.rio; then .., a.rio)
typing('y' + SAVE)
check(get('projects/demo/parts/a.rio') == 'ya :: 1\n', 'a file opened through Files, edited and saved: %r' % get('projects/demo/parts/a.rio'))
typing('z' + SAVE_AS + 'b.rio\\n')
check(get('projects/demo/parts/b.rio') == 'yza :: 1\n' and get('projects/demo/parts/a.rio') == 'ya :: 1\n', 'saved as another, through Files')
typing(CTRL_TAB + 'u' + SAVE) # (the file before this one, where it was: a.rio, its cursor after yz, kept as Save As left it)
check(get('projects/demo/parts/a.rio') == 'yau :: 1\n', 'Ctrl+Tab: the file before: %r' % get('projects/demo/parts/a.rio'))
typing(CTRL_SHIFT_TAB + 't' + SAVE) # (the one longest ago: demo.rio, after its x)
check(get('projects/demo/demo.rio') == 'Xtlog(1)\n', 'Ctrl+Shift+Tab: the file longest ago: %r' % get('projects/demo/demo.rio'))
typing(CTRL_TAB + 's' + SAVE) # (back again: a.rio, the one before now)
check(get('projects/demo/parts/a.rio') == 'yaus :: 1\n', 'Ctrl+Tab back: %r' % get('projects/demo/parts/a.rio'))
typing(CTRL_TAB + CTRL_TAB + 'r' + SAVE) # (twice in a row: two back, past demo.rio to b.rio)
check(get('projects/demo/parts/b.rio') == 'yzra :: 1\n', 'Ctrl+Tab twice in a row: two back: %r' % get('projects/demo/parts/b.rio'))
# with Ctrl held (as Rinc can tell, but a terminal can't), Ctrl+Tab lists them: Tab moves the pick, and
# letting go of Ctrl opens it; Esc closes the list, nothing opened
typing(CTRL_TAB + CTRL_TAB + '\\u' + 'p' + SAVE, 150, 40) # (two down the list: b.rio, demo.rio, a.rio)
check(get('projects/demo/parts/a.rio') == 'yausp :: 1\n', 'Ctrl+Tab, Tab, then Ctrl let go: the pick opened: %r' % get('projects/demo/parts/a.rio'))
typing(CTRL_TAB + '\\e' + '\\u' + 'o' + SAVE, 150, 40)
check(get('projects/demo/parts/a.rio') == 'yauspo :: 1\n', 'Ctrl+Tab, then Esc: the list closed, nothing opened: %r' % get('projects/demo/parts/a.rio'))
# Ctrl+W: this file closed: out of the recent list, the latest still in it opened (typed into, saved: it's
# that one, not a.rio); and Ctrl+Tab's list goes on without a.rio
before = {f: get(f) for f in ('projects/demo/parts/a.rio', 'projects/demo/parts/b.rio', 'projects/demo/demo.rio')}
typing('\\x17' + 'q' + SAVE)
after = {f: get(f) for f in before}
changed = [f for f in before if before[f] != after[f]]
check(changed and changed[0] != 'projects/demo/parts/a.rio' and len(changed) == 1 and 'q' in after[changed[0]], 'Ctrl+W: closed, the one before opened: %r' % after)
recent = open(os.path.join(data, 'stash', 'edit', 'recent')).read()
check('/projects/demo/parts/a.rio' not in recent, 'Ctrl+W: out of the recent list: %r' % recent)
put('settings/active', 'live')
typing('w' + SAVE)
check(get('apps/live/live.rio') == 'log(2)\n' and get('projects/live/live.rio') == 'wlog(2)\n', "an installed app's file, saved in its project")
typing('v' + ALL + 'save\\n')
check(get('projects/live/live.rio') == 'wvlog(2)\n', 'a command from the list')
# never over a project's work: its project's file moved on from the app's, a new project (kept2+), the
# other as it was; its project's file still the app's, saved there
put('apps/kept/kept.rio', 'log(3)\n')
put('projects/kept/kept.rio', 'mine\n')
put('settings/active', 'kept')
typing('k' + SAVE)
check(get('projects/kept/kept.rio') == 'mine\n' and get('projects/kept2/kept2.rio') == 'klog(3)\n', "a project that's moved on: a new one beside it: %r %r" % (get('projects/kept/kept.rio'), get('projects/kept2/kept2.rio')))
put('apps/same/same.rio', 'log(4)\n')
put('projects/same/same.rio', 'log(4)\n')
put('settings/active', 'same')
typing('j' + SAVE)
check(get('projects/same/same.rio') == 'jlog(4)\n' and get('projects/same2/same2.rio') is None, "its project's file as the app's: saved there: %r" % get('projects/same/same.rio'))
# F5 runs an app that doesn't compile, and the system key with Tab comes back: the editor at the
# error, in the part it was in, what's wrong selected (so typing replaces it)
put('projects/oops/oops.rio', 'include "parts/b.rio"\nlog(x)\n')
put('projects/oops/parts/b.rio', 'x := 1\ny := missing + 1\n')
put('settings/active', 'oops+')
typing(RUN + '\\st' + 'x' + SAVE, 180)
check(get('projects/oops/parts/b.rio') == 'x := 1\ny := x + 1\n', 'back at the error, in its part: %r' % get('projects/oops/parts/b.rio'))
typing(F5 + '\\st' + 'q' + SAVE, 180) # (F5 runs it too; it runs now: no error to go to, so where it was)
check(get('projects/oops/parts/b.rio') == 'x := 1\ny := xq + 1\n', 'no error: back where it was: %r' % get('projects/oops/parts/b.rio'))
put('projects/oops/parts/b.rio', 'x := 1\ni := 5\nif true\n  zs: [2]Int\n  log(zs[i])\nend\n') # (a runtime error: its line, from its indent)
typing(RUN + '\\st' + '#' + SAVE, 180)
check(get('projects/oops/parts/b.rio') == 'x := 1\ni := 5\nif true\n  zs: [2]Int\n  #log(zs[i])\nend\n', 'back at a runtime error: %r' % get('projects/oops/parts/b.rio'))
# where it was, kept as it goes (not only on saving): another app, then back (a fresh start), finds the
# cursor, the selection and the scroll as they were
put('projects/place/place.rio', ''.join('line%d\n' % i for i in range(100)))
put('settings/active', 'place+')
typing('\\x1b[1;5F' + '\\x1b[A' * 2 + '\\x1b[1;2C' * 3) # (Ctrl+End, up 2: line98's start; Shift+Right 3: "lin")
last = get('save/edit/last') or ''
check(last.startswith('/projects/place/place.rio ') and int(last.split()[2]) > 50, 'its place kept unsaved, scrolled down: %r' % last)
typing('Z' + SAVE)
check(get('projects/place/place.rio').endswith('line97\nZe98\nline99\n'), 'back: the selection as it was, typed over: %r' % get('projects/place/place.rio')[-30:])
# scrolled sideways (the right stick, as a wheel tilted): a long line's far part comes into view, and
# no further than the longest line shown
def screen(hold):
  out = os.path.join(data, 'screen.ppm')
  args = [rinc, '-data', data, '-app', 'edit', '-frames', '90', '-o', out] + (['-hold', hold] if hold else [])
  subprocess.run(args, capture_output=True, timeout=60)
  return open(out, 'rb').read()
put('projects/wide/wide.rio', 'log(1)  # ' + 'x' * 60 + ' far ' + 'y' * 60 + '\n')
put('settings/active', 'wide+')
still = screen('')
scrolled = screen('rsright 5-30')
pushed = screen('rsright 5-85')
check(still != scrolled, 'scrolled sideways: the screen moved')
check(scrolled != pushed and screen('rsright 5-85, rsleft 86-89') != still, 'scrolled further, and back toward the start')
put('projects/wide/wide.rio', 'log(1)\n')
check(screen('rsright 5-85') == screen(''), 'a short line: nothing to scroll to')
# its prompts edit as a text box does (pc.Field): Ctrl+G, 57, left, Backspace, 2: line 27
put('settings/active', 'place+')
typing('\\x07' + '57' + '\\x1b[D' + '\\x08' + '2' + '\\n' + 'Q' + SAVE)
check('\nQline26\n' in get('projects/place/place.rio'), 'Ctrl+G, edited: to line 27')
# text that isn't Rio (a .md file) isn't completed as Rio: Ctrl+Space, then Enter, is just a new line;
# in a .rio file the same keys put a completion in
CTRL_SPACE = '\\x1b[27;5;32~'
for name in ('notes.md', 'code.rio'):
  put('projects/place/' + name, 'pc.')
  put('save/edit/last', '/projects/place/%s 3 0 3 0' % name) # (the editor starts where it was: in it, at its end)
  typing(CTRL_SPACE + '\\n' + SAVE)
check(get('projects/place/notes.md') == 'pc.\n', 'a .md file: no Rio completion: %r' % get('projects/place/notes.md'))
check(get('projects/place/code.rio') != 'pc.\n', 'a .rio file: completed: %r' % get('projects/place/code.rio'))
# Find (Ctrl+F) finds as it's typed: shown and selected before Enter (scrolled to line80, far below; line08
# is on the first screen), and Esc leaves it selected, so Z replaces it; Enter finds the next one
def findShot(keys):
  out = os.path.join(data, 'find.ppm')
  subprocess.run([rinc, '-data', data, '-app', 'edit', '-frames', '90', '-type', keys, '-o', out], capture_output=True, timeout=60)
  return open(out, 'rb').read()
put('projects/place/place.rio', ''.join('line%d\n' % i for i in range(100)))
put('settings/active', 'place+')
put('save/edit/last', '/projects/place/place.rio 0 0 0 0')
w = 320 * 3
far, near = findShot('\\x06line80'), findShot('\\x06line08')
check(far[-240 * w + 12 * w:-240 * w + 200 * w] != near[-240 * w + 12 * w:-240 * w + 200 * w], 'find as typed: scrolled to what it found')
put('save/edit/last', '/projects/place/place.rio 0 0 0 0')
typing('\\x06line80\\eZ' + SAVE)
check('\nline79\nZ\nline81\n' in get('projects/place/place.rio'), 'find as typed, then Esc: selected: %r' % get('projects/place/place.rio')[-60:])
put('projects/place/place.rio', 'ab\nab\nab\n')
put('save/edit/last', '/projects/place/place.rio 0 0 0 0')
typing('\\x06ab\\n\\eZ' + SAVE)
check(get('projects/place/place.rio') == 'ab\nZ\nab\n', 'Enter: the next one: %r' % get('projects/place/place.rio'))
# Replace (Ctrl+H): what, found as it's typed (as Find's, any case), then Enter, what with: Enter replaces
# the one found and finds the next, Down leaves it and finds the next, Ctrl+Enter replaces every one (one
# undo, kept for the next run as every edit's is)
CTRL_H, CTRL_ENTER, UNDO = '\\x1b[27;5;104~', '\\x1b[27;5;13~', '\\x1a'
for keys, want in (('ab\\nxy\\n\\n\\e', 'xy\nxy\nab\n'), ('ab\\nxy\\n' + DOWN + '\\n\\e', 'xy\nAb\nxy\n'), ('zz\\nxy' + CTRL_ENTER, 'ab\nAb\nab\n'),
                   ('b\\nbb' + CTRL_ENTER, 'abb\nAbb\nabb\n'), ('ab\\nxy' + CTRL_ENTER, 'xy\nxy\nxy\n')):
  put('projects/place/place.rio', 'ab\nAb\nab\n')
  put('save/edit/last', '/projects/place/place.rio 0 0 0 0')
  typing(CTRL_H + keys + SAVE)
  check(get('projects/place/place.rio') == want, 'Ctrl+H, %r typed: %r' % (keys, get('projects/place/place.rio')))
typing(UNDO + SAVE) # (the last that changed it, all in one: back)
check(get('projects/place/place.rio') == 'ab\nAb\nab\n', 'Ctrl+H, all replaced, then Ctrl+Z (the next run): all back: %r' % get('projects/place/place.rio'))
# F12: where the name at the cursor is declared: pc's in its /sys/pc part (read only), at the line (its
# place kept as the last: the part's text there starts with the declaration); one in this file, there
F12 = '\\x1b[24~'
put('projects/cpl/cpl.rio', 's := pc.sticks()\n')
put('settings/active', 'cpl+')
put('save/edit/last', '/projects/cpl/cpl.rio 9 0 9 0') # (in "sticks")
typing(F12)
last = get('save/edit/last').split(' ')
peek = os.path.join(data, 'peek.rio')
with open(peek, 'w', newline='\n') as f:
  f.write('b: Blob[..20000]\n_ = pc.fileRead("/sys/pc/input.rio", b)\nlog(b.asString()[%s..<%s + 8])\n' % (last[1], last[1]))
part = subprocess.run([rinc, '-data', data, peek, '-frames', '1'], capture_output=True, text=True, timeout=60).stdout if last[0] == '/sys/pc/input.rio' else ''
check(last[0] == '/sys/pc/input.rio' and 'sticks*' in part, 'F12: pc.sticks in its part: %r %r' % (last, part))
put('projects/cpl/cpl.rio', 'far :: 3\nlog(far)\n')
put('save/edit/last', '/projects/cpl/cpl.rio 14 0 14 0') # (in log(far)'s far)
typing(F12)
check(get('save/edit/last').startswith('/projects/cpl/cpl.rio 0 '), 'F12: in this file: %r' % get('save/edit/last'))
put('projects/cpl/cpl.rio', 'include "parts/b.rio"\nlog(twice(2))\n')
put('projects/cpl/parts/b.rio', 'z :: 0\ntwice :: proc(n: Int) -> Int do return n * 2\n')
put('save/edit/last', '/projects/cpl/cpl.rio 28 0 28 0') # (in twice)
typing(F12)
check(get('save/edit/last').startswith('/projects/cpl/parts/b.rio 7 '), 'F12: in a part of the project: %r' % get('save/edit/last'))
# F2: a name renamed everywhere it's that (as Rio sees each place: a check, then where it's declared), in
# this file and the project's others, after asking (Enter); not a local of the same name, nor a string or a
# comment; another type's field, or a parameter, the same way. Ctrl+Z undoes it all (the other files too),
# Ctrl+Y redoes it, in the runs after
F2, REDO = '\\x1bOQ', '\\x19'
def renaming(main, part, at, name, confirm='\\n'): # (the cursor at main's at, or part's -at; \f: time for the checks)
  shutil.rmtree(os.path.join(data, 'projects', 'ren'), ignore_errors=True)
  put('projects/ren/ren.rio', main)
  if part: put('projects/ren/parts/b.rio', part)
  put('settings/active', 'ren+')
  put('save/edit/last', '/projects/ren/%s %d 0 %d 0' % ('ren.rio' if at >= 0 else 'parts/b.rio', abs(at), abs(at)))
  typing(F2 + '\\w' + name + '\\n' + '\\f' * 200 + confirm + SAVE, 700)
  return get('projects/ren/ren.rio'), part and get('projects/ren/parts/b.rio')
main = 'count := 0\nbump :: proc(by: Int)\n  count += by\nend\ninclude "parts/b.rio"\nshow :: proc()\n  count := 5\n  log(count)\nend\nlog("count", count) # count\n'
part = 'more :: proc()\n  count += 2\nend\n'
renamed = ('total := 0\nbump :: proc(by: Int)\n  total += by\nend\ninclude "parts/b.rio"\nshow :: proc()\n  count := 5\n  log(count)\nend\nlog("count", total) # count\n',
           'more :: proc()\n  total += 2\nend\n')
got = renaming(main, part, 2, 'total')
check(got == renamed, 'F2: renamed in both files, not the local, string or comment: %r' % (got,))
typing(UNDO + SAVE)
check((get('projects/ren/ren.rio'), get('projects/ren/parts/b.rio')) == (main, part), 'F2, then Ctrl+Z: both files as they were')
typing(REDO + SAVE)
check((get('projects/ren/ren.rio'), get('projects/ren/parts/b.rio')) == renamed, 'F2, Ctrl+Z, then Ctrl+Y: renamed again')
got = renaming(main, part, 2, 'total', '\\e')
check(got == (main, part), 'F2, then Esc when asked: nothing renamed: %r' % (got,))
main = 'Point :: struct\n  x: Int\nend\np := Point{x = 1}\nx := 3\nlog(p.x, x)\n'
got = renaming(main, '', main.index('p.x') + 2, 'across')
check(got[0] == main.replace('x: Int', 'across: Int').replace('{x', '{across').replace('p.x', 'p.across'), 'F2 on a field: its uses, not a variable of its name: %r' % (got,))
got = renaming('include "parts/b.rio"\nlog(twice(2))\n', 'twice :: proc(n: Int) -> Int\n  return n * 2\nend\n', -15, 'k')
check(got[1] == 'twice :: proc(k: Int) -> Int\n  return k * 2\nend\n', 'F2 on a parameter, in a part: %r' % (got,))
# found from one check of the app (pc.referencesRio), which a key stops and the next frame does again: x
# typed while it looks (nothing, in its question; \f: time passing in the check) stops it, found the same
main = 'count := 0\nbump :: proc(by: Int)\n  count += by\nend\ninclude "parts/b.rio"\nshow :: proc()\n  count := 5\n  log(count)\nend\nlog("count", count) # count\n'
shutil.rmtree(os.path.join(data, 'projects', 'ren'), ignore_errors=True)
put('projects/ren/ren.rio', main)
put('projects/ren/parts/b.rio', part)
put('save/edit/last', '/projects/ren/ren.rio 2 0 2 0')
typing(F2 + '\\w' + 'total' + '\\n' + ('\\f' * 3 + 'x') * 5 + '\\f' * 200 + '\\n' + SAVE, 700)
check((get('projects/ren/ren.rio'), get('projects/ren/parts/b.rio')) == renamed, 'F2, keys while it looks: renamed the same: %r' % ((get('projects/ren/ren.rio'), get('projects/ren/parts/b.rio')),))
# only the project's own files change (its folder, and the folders in it): a name declared outside it (a
# library's) isn't renamed, nothing changed, the library's file least of all
LIB = 'use* :: proc(w: Int) -> Int do return w + 1\n'
put('lib/zz.rio', LIB)
main = 'import zz\ninclude "parts/b.rio"\nlog(zz.use(2))\n' # (in a part, so the main file would be written)
got = renaming(main, 'log(zz.use(3))\n', -8, 'apply')
check(got[0] == main and get('lib/zz.rio') == LIB, 'F2 on a library proc: not renamed, no file changed: %r %r' % (got, get('lib/zz.rio')))
main = 'import zz\nlog(zz.use(2))\nlog(zz.use(3))\n'
# and a library file can't name a project's (its .shapes is the library's own: there's none), so there's no
# place outside the project to rename: the app doesn't check, and nothing's renamed
put('lib/zz.rio', 'import .shapes\nuse* :: proc() -> Int do return shapes.area(3)\n')
shutil.rmtree(os.path.join(data, 'projects', 'ren'), ignore_errors=True)
put('projects/ren/ren.rio', 'import .shapes\nimport zz\nlog(shapes.area(2), zz.use())\n')
put('projects/ren/shapes.rio', 'area* :: proc(w: Int) -> Int do return w * 2\n')
put('save/edit/last', '/projects/ren/shapes.rio 2 0 2 0')
typing(F2 + '\\w' + 'size' + '\\n' + '\\f' * 200 + SAVE, 700)
check(get('projects/ren/shapes.rio') == 'area* :: proc(w: Int) -> Int do return w * 2\n' and get('lib/zz.rio').startswith('import .shapes\n'),
      "F2 where a library file would name the project's: nothing renamed: %r" % get('projects/ren/shapes.rio'))
# Shift+F12: the places listed, in completion's list (the declaration's file first, here the library's:
# outside the project, by its whole path); Enter goes to the pick, there in its file
SHIFT_F12 = '\\x1b[24;2~'
put('lib/zz.rio', LIB)
shutil.rmtree(os.path.join(data, 'projects', 'ren'), ignore_errors=True)
put('projects/ren/ren.rio', main)
put('save/edit/last', '/projects/ren/ren.rio %d 0 %d 0' % (main.index('use') + 1, main.index('use') + 1))
typing(SHIFT_F12 + '\\f' * 200 + DOWN + DOWN + '\\n', 400)
at = main.rindex('use')
check(get('save/edit/last').startswith('/projects/ren/ren.rio %d ' % at), 'Shift+F12, the third: its place: %r' % get('save/edit/last'))
typing(SHIFT_F12 + '\\f' * 200 + '\\n', 400)
check(get('save/edit/last').startswith('/lib/zz.rio 0 '), "Shift+F12, the first: the library's declaration: %r" % get('save/edit/last'))
os.remove(os.path.join(data, 'lib', 'zz.rio'))
# the hint names the keys as they are (Run: F5; Ctrl+E is other apps' edit, Ctrl+R too near Sys+R)
hints = open(os.path.join(system, 'edit', 'parts', 'files.rio'), encoding='utf-8').read()
check('F5 runs' in hints and '^E runs' not in hints and '^R runs' not in hints, 'the hint: F5 runs')
# completed from what's expected: a name's type from what it's set to (pc.sticks()'s), an enum's .value
# where one's taken (soundSet's setting), a struct's fields in its literal; the first offered, taken
for text, want in (('s := pc.sticks()\ns.', 's := pc.sticks()\ns.left'), ('pc.soundSet(0, .', 'pc.soundSet(0, .rate'),
                   ('s := pc.Sticks{', 's := pc.Sticks{left'),
                   ('pc.blit(\n  i,\n  {0, 0},\n  {from = {0, 0}, ', 'pc.blit(\n  i,\n  {0, 0},\n  {from = {0, 0}, size')): # (a call over lines: blit's Blit)
  put('projects/cpl/cpl.rio', text) # (an app's main file, active: what the check compiles, so s is known)
  put('settings/active', 'cpl+')
  put('save/edit/last', '/projects/cpl/cpl.rio %d 0 %d 0' % (len(text), len(text)))
  typing(CTRL_SPACE + '\\n' + SAVE)
  check(get('projects/cpl/cpl.rio') == want, 'completed as expected: %r' % get('projects/cpl/cpl.rio'))
# fuzzy: the letters typed in order, from the name's first (2026-12-18: only names starting with them)
text = 'patternCount :: 1\npatterns :: 2\nlog(patC'
put('projects/cpl/cpl.rio', text)
put('save/edit/last', '/projects/cpl/cpl.rio %d 0 %d 0' % (len(text), len(text)))
typing(CTRL_SPACE + SAVE)
check(get('projects/cpl/cpl.rio') == 'patternCount :: 1\npatterns :: 2\nlog(patternCount', 'completed, fuzzily: %r' % get('projects/cpl/cpl.rio'))
# undo kept on the card (rinc's undolog, the stash's "undo"): typed and saved in one run, undone (and
# saved) in the next, redone in the one after; an edit left unsaved (a draft) undone after coming back;
# a paste bigger than a step (2000 bytes: in pieces, one group) undone at once, in the next run
UNDO, REDO = '\\x1a', '\\x19'
put('projects/undo/undo.rio', 'a\n')
put('settings/active', 'undo+')
put('save/edit/last', '/projects/undo/undo.rio 0 0 0 0')
typing('bc' + SAVE)
typing(UNDO + SAVE)
check(get('projects/undo/undo.rio') == 'a\n', 'typed and saved, then undone in the next run: %r' % get('projects/undo/undo.rio'))
typing(REDO + SAVE)
check(get('projects/undo/undo.rio') == 'bca\n', 'and redone in the run after that: %r' % get('projects/undo/undo.rio'))
typing('X') # (unsaved: a draft, as the editor's left)
typing(UNDO + SAVE)
check(get('projects/undo/undo.rio') == 'bca\n', 'unsaved, left, then undone on coming back: %r' % get('projects/undo/undo.rio'))
put('projects/undo/undo.rio', 'a\n')
put('save/edit/last', '/projects/undo/undo.rio 0 0 0 0')
put('stash/rinc/clip/1.kind', 'text') # (the clipboard, rinc's clip, as it keeps it: 3000 bytes, two steps' worth)
put('stash/rinc/clip/1.data', 'x' * 3000)
put('stash/rinc/clip/last', '1')
typing('\\x16' + SAVE)
pasted = get('projects/undo/undo.rio')
typing(UNDO + SAVE)
check(pasted is not None and len(pasted) > 2000 and get('projects/undo/undo.rio') == 'a\n',
      'a paste of 3000 bytes (in pieces) undone at once, in the next run: %r %r' % (pasted and len(pasted), get('projects/undo/undo.rio')))
# a file that isn't text (a sheet's raw pixels: a 0, a 13 not before a 10) isn't opened, so saving can't
# change it; a text of UTF-8 (an e with an accent), its line breaks Windows', opens as ever
def putBytes(path, bytes_):
  full = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(full), exist_ok=True)
  open(full, 'wb').write(bytes_)
sheet = b'rinc sheet 1\nsize 2 1\npixels\n\x00\x0d'
putBytes('projects/bin/pic.sheet', sheet)
putBytes('projects/bin/u.txt', 'caf\u00e9\r\nok\n'.encode('utf-8'))
for name in ('pic.sheet', 'u.txt'):
  put('apps/opener/opener.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("edit", "open /projects/bin/%s")\nend\n' % name)
  subprocess.run([rinc, '-data', data, '-app', 'opener', '-frames', '120', '-type', 'x' + SAVE], capture_output=True, text=True, timeout=60)
got = open(os.path.join(data, 'projects', 'bin', 'pic.sheet'), 'rb').read()
check(got == sheet, 'a file not text, opened, typed at and saved: changed: %r' % got)
got = open(os.path.join(data, 'projects', 'bin', 'u.txt'), 'rb').read()
check(got == 'xcaf\u00e9\nok\n'.encode('utf-8'), 'a text of UTF-8 opened and saved: %r' % got)
# the system's library read only, as an installed app's files are: typed at and saved, unchanged
put('lib/mine.rio', 'shared :: 1\n')
put('apps/opener/opener.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("edit", "open /lib/mine.rio")\nend\n')
subprocess.run([rinc, '-data', data, '-app', 'opener', '-frames', '120', '-type', 'x' + SAVE], capture_output=True, text=True, timeout=60)
check(get('lib/mine.rio') == 'shared :: 1\n', 'a library file: read only: %r' % get('lib/mine.rio'))
# a new file, nothing typed in it yet, left (for Help, say: Sys+R leaves and comes back as Sys+Tab does):
# back at the new file, not the file before it; what's typed then is the new file's, the other untouched
put('projects/old/old.rio', 'log(1)\n')
put('save/edit/last', '/projects/old/old.rio 0 0 0 0')
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
if os.path.exists(os.path.join(data, 'settings', 'active')): os.remove(os.path.join(data, 'settings', 'active')) # (none: the last file's the one before)
typing('\\x0e\\w\\sr\\w\\f\\f\\f\\fx' + SAVE, 150)
check(get('projects/old/old.rio') == 'log(1)\n', 'a new file left and come back to: still the new file: %r' % get('projects/old/old.rio'))
# each case below in a folder of its own: the editor fresh, as after an install, opened on one file
def typedInto(name, text, keys, frames=200):
  global data
  data = base + '-' + name
  shutil.rmtree(data, ignore_errors=True)
  for app in ('edit', 'files'):
    shutil.copytree(os.path.join(system, app), os.path.join(data, 'apps', app))
  put('projects/notes/' + name, text)
  put('apps/opener/opener.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("edit", "open /projects/notes/' + name + '")\nend\n')
  subprocess.run([rinc, '-data', data, '-app', 'opener', '-frames', str(frames), '-type', keys + SAVE], capture_output=True, text=True, timeout=60)
  return get('projects/notes/' + name)
base = data

# Ctrl+/ on a blank line: a comment started there, "# " after its indent, the cursor after it (2026-12-18:
# it did nothing); on code, still the code made a comment
COMMENT = '\\x1b[27;5;47~'
got = typedInto('notes.rio', '\n    \nx := 1\n', COMMENT + 'hi' + DOWN + COMMENT + 'yo' + DOWN + COMMENT)
check(got == '# hi\n# yo\n# x := 1\n', 'Ctrl+/ on blank lines, then code: %r' % got)
# a switch typed out (in a text file: a .rio is formatted as it's saved, which would put its indents
# right): its cases in line with it, each case's body a step in, and end back out
got = typedInto('a.txt', '', 'f :: proc()\\nswitch x\\ncase 1\\nlog(1)\\ncase 2\\nlog(2)\\nend\\nend')
want = 'f :: proc()\n  switch x\n  case 1\n    log(1)\n  case 2\n    log(2)\n  end\nend'
check(got in (want, want + '\n'), 'a switch typed: %r' % got)
# one-line cases (the user's Mountain King, 2026-12-18: the first case after `return switch` went a step
# back past it): each case, else and end in line with the switch
got = typedInto('b.txt', '', 'f :: proc() -> Int\\nreturn switch\\ncase x <= 1 do 0\\ncase x <= 3 do 1\\nelse do 3\\nend\\nend')
want = 'f :: proc() -> Int\n  return switch\n  case x <= 1 do 0\n  case x <= 3 do 1\n  else do 3\n  end\nend'
check(got in (want, want + '\n'), 'one-line cases typed: %r' % got)
# Ctrl+Down past the cursor: it moves along, kept on the view's top line (2026-12-18: left above it, out
# of view, so what was typed went where it couldn't be seen)
got = typedInto('c.txt', ''.join('l%d\n' % i for i in range(60)), '\\x1b[1;5B' * 3 + 'X')
check(got.split('\n')[3] == 'Xl3', 'Ctrl+Down: the cursor along: %r' % got[:40])
# Ctrl+N, the file not saved: asked first ("a.txt isn't saved yet." / "Start a new file anyway?"), as every
# app asks; Esc keeps it (Save then saves what was typed), Enter leaves it for a new file (nothing saved)
got = typedInto('d.txt', 'a\n', 'x\\x0e\\w\\e\\w')
check(got == 'xa\n', 'Ctrl+N, then Esc: the file kept: %r' % got)
got = typedInto('e.txt', 'a\n', 'x\\x0e\\w\\n\\wy')
check(got == 'a\n', 'Ctrl+N, then Enter: a new file, the change left unsaved: %r' % got)
# a button typed (Ctrl+Shift+A, B, X, Y): its circled capital, which pc.print draws as a badge (UTF-8, 3
# bytes); a character past ASCII moved over and deleted whole (Right, Backspace, Delete), not a byte at a time
got = typedInto('f.txt', 'ab\n', '\\x1b[C' + '\\x1b[27;6;97~' + '\\x1b[27;6;98~' + '\\x1b[27;6;120~' + '\\x1b[27;6;121~')
check(got == 'aⒶⒷⓍⓎb\n', 'Ctrl+Shift+A, B, X, Y: the buttons typed: %r' % got)
got = typedInto('g.txt', 'Ⓐx\n', '\\x1b[C' + 'y')
check(got == 'Ⓐyx\n', 'Right: past the whole character: %r' % got)
got = typedInto('h.txt', 'Ⓐx\n', '\\x1b[C' + '\\x7f')
check(got == 'x\n', 'Backspace: the whole character: %r' % got)
got = typedInto('i.txt', 'Ⓐx\n', '\\x1b[3~')
check(got == 'x\n', 'Delete: the whole character: %r' % got)
# columns are the screen's, not bytes: a badge is 2 wide (as a Chinese character would be), so up and
# down keep to the column seen (2026-12-19: 3 bytes, 3 columns, Down from past one landed a column late;
# Up into one landed inside its bytes)
R, D, U = '\\x1b[C', '\\x1b[B', '\\x1b[A'
got = typedInto('j.txt', 'Ⓐbc\nwxyz\n', R + R + D + 'Q')
check(got == 'Ⓐbc\nwxyQz\n', 'Down past a badge: the column seen kept: %r' % got)
got = typedInto('k.txt', 'aⒶbc\nwxyz\n', D + R + R + R + U + 'Q')
check(got == 'aⒶQbc\nwxyz\n', 'Up onto a badge line: the column seen, not inside its bytes: %r' % got)
print('the editor came through')
