"""python fitsame.py path/to/fitsame rio-dir work-folder -Dsetting...: a program compiled as Rinc compiles an app,
by fitsame.c built for this machine (a desktop's: 64-bit, the settings CMake gives Rio) and for wasm32 with the same
settings (a 32-bit machine, as the board is, and the web's): how near its limits it came, the same on both, line for
line, the compiler's room and its tables included. So an app that compiles on one compiles on all, as tightly
(the desktop's compiler header, bigger with its pointers, once took the board's string pool's room: an app could
compile on the board and not on the desktop). Without zig or node: 77, skipped."""
import os, shutil, subprocess, sys

exe, rio, work = (os.path.abspath(a) for a in sys.argv[1:4])
settings = sys.argv[4:]
here = os.path.dirname(os.path.abspath(__file__))

def fail(why): sys.exit('fit the same: ' + why)

# a program a good size, of many procs (packed as they end, and made short again), globals, strings and constants
lines = ['total: Int', 'kept: [64]Int']
for i in range(260):
  lines += ['p%d :: proc(x: Int) -> Int' % i, '  y := x * %d + total' % (i + 3), '  s := "the %dth proc\'s text"' % i,
            '  if y > %d do y = y - %d' % (i * 7, i), '  kept[%d] = y' % (i % 64), '  total = total + y', '  return y', 'end']
lines += ['v := 0'] + ['v = p%d(v)' % i for i in range(260)]
program = '\n'.join(lines) + '\n'

def run(cmd):
  r = subprocess.run(cmd, input=program, capture_output=True, text=True, timeout=300)
  if r.returncode: fail('%s: %s' % (cmd[-1], r.stdout + r.stderr))
  return r.stdout

desktop = run([exe])
if 'compiled' not in desktop or 'free' not in desktop: fail("the program didn't compile on the desktop:\n" + desktop)
zig, node = shutil.which('zig'), shutil.which('node')
if not zig or not node:
  print('fit the same: compiled on the desktop, not on wasm (no %s)' % ('zig' if not zig else 'node'))
  sys.exit(77)
os.makedirs(work, exist_ok=True)
wasm = os.path.join(work, 'fitsame.wasm')
core = sorted(f for f in os.listdir(os.path.join(rio, 'src')) if f.endswith('.c') and f not in ('main.c', 'aot.c', 'header.c')) # (as tools/web.py takes them)
subprocess.run([zig, 'cc', '-target', 'wasm32-wasi', '-O2'] + settings + ['-I' + os.path.join(rio, 'src'), '-o', wasm, os.path.join(here, 'fitsame.c')] +
               [os.path.join(rio, 'src', f) for f in core], check=True)
web = run([node, os.path.join(here, 'wasirun.mjs'), wasm])
if web != desktop:
  a, b = desktop.splitlines(), web.splitlines()
  fail('the desktop and a 32-bit machine differ:\n' + '\n'.join('  %-40s | %s' % (x, y) for x, y in zip(a, b) if x != y))
print('fit the same: the desktop and a 32-bit machine, line for line (%d lines)' % len(desktop.splitlines()))
