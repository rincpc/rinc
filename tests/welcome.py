"""Home's welcome, the first time on a machine: quick tips on the keys (the buttons, the system key, the
command list), once. Enter or Esc (OK) closes it, and settings:welcomed keeps it from showing again; Home's
command list has it again ("Welcome message"). And Help's contents start with Start here, and Start here
with the way out. docs/spec/apps.md#home

  python tests/welcome.py path/to/rinc path/to/system work-folder"""
import os, shutil, subprocess, sys

rinc, system, work = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
failed = 0
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok
def fresh():
  shutil.rmtree(work, ignore_errors=True)
  for app in ('home', 'help'):
    shutil.copytree(os.path.join(system, app), os.path.join(work, 'apps', app))
def run(typed='', frames=60, app='home'):
  out = os.path.join(work, 'shot.ppm')
  subprocess.run([rinc, '-data', work, '-app', app, '-frames', str(frames), '-o', out] + (['-type', typed] if typed else []),
                 capture_output=True, timeout=60)
  data = open(out, 'rb').read()
  return data[data.index(b'255\n') + 4:]
welcomed = lambda: os.path.exists(os.path.join(work, 'settings', 'welcomed'))
def place(): # (Help's last place, from its stash)
  p = os.path.join(work, 'stash', 'help', 'place')
  return open(p).read().strip().split('\n')[-1].split(' ', 1)[-1] if os.path.exists(p) else ''

fresh()
first = run()
check(not welcomed(), 'the first start: the welcome up, nothing kept yet')
run('\\n', 120) # (Enter, at once: OK; not the list's, under it)
check(welcomed() and place() == '', 'Enter: closed, the welcome kept from showing again, no app started', '%s, %r' % (welcomed(), place()))
again = run()
check(again != first, 'the next start: no welcome')
shown = run('\\sp\\wwelcome\\n\\w', 120) # (the system key with P: Home's own command, "Welcome message")
check(shown == first, "Home's command list: the welcome again")

fresh()
run('\\e', 60) # (Esc: OK)
check(welcomed() and place() == '', 'Esc: closed, kept from showing again, no Help', '%s, %r' % (welcomed(), place()))

fresh()
run('st\\w\\n', 90, 'help') # (Help's contents: its first link Start here, typed to)
check(place() == 'home/start', "Help's contents: Start here, its first link", place())

# Start here, at its top: the way out (Help's back and up, and home), before anything else to read
top = open(os.path.join(system, 'home', 'help', 'start.md'), encoding='utf-8').read().split('\n\n')[1]
check(all(k in top for k in ('Alt+Left', 'Alt+Up', 'Esc', 'home')), "Start here's first words: the way out", top)

if failed: sys.exit('%d failed' % failed)
print('the welcome came through')
