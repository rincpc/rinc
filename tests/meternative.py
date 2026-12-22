"""python meternative.py path/to/rinc rio-dir work-folder: board speed counts native code as the board
runs it (rio_jitPlan, rinc -meter). A native proc calling another (a call's operand is the proc's index,
not its entry: both were once counted as bytecode, the caller's loop and call at bytecode's cost) and a
native loop drawing, its vectors and structs passed a word at a time (rio's movn: native since
2026-12-21), each counted native: no bytecode call or ffi in them."""
import os, re, subprocess, sys

rinc, rio, work = (os.path.abspath(a) for a in sys.argv[1:4])
os.makedirs(work, exist_ok=True)
src = open(os.path.join(rio, 'src', 'internal.h'), encoding='utf-8').read()
def body(name): return re.search(r'#define ' + name + r'\(X\)(.*?)(?=\n#define|\n\n|\ntypedef|\nenum)', src, re.S).group(1)
ops = dict(enumerate(re.findall(r'X\((\w+)\)', body('rio_OPS')))) # (and the short forms, 128 on: as their wide op, as tools/boardspeed.py names them)
short = [n for n in re.findall(r'X\((\w+),\s*"', body('rio_SHORT_OPS'))] + [w for _, w in re.findall(r'X\((\w+),\s*(\w+),\s*"', body('rio_SHORT_MORE'))]
ops.update({128 + k: w for k, w in enumerate(short)})
app = os.path.join(work, 'meternative.rio')
open(app, 'w').write('''sheetPixels: Blob[64 * 64]
inner :: native proc(x: Int) -> Int do return x * 3 + 1
outer :: native proc() -> Int
  a := 0
  for i in 0..<1000 do a += inner(i)
  return a
end
drawn :: native proc(sheet: pc.Image) -> Int
  for i in 0..<1000
    pc.rect({i % 280, i % 200}, {8, 8}, 3)
    pc.blit(sheet, {i % 300, i % 220}, {from = {i % 8 * 8, 0}, size = {8, 8}})
  end
  return 0
end
sheet := pc.Image{pixels = sheetPixels[], size = {64, 64}}
t := pc.appTime()
_ = outer()
t = pc.appTime()
t = pc.appTime()
_ = drawn(sheet)
t = pc.appTime()
''')
meter = os.path.join(work, 'meter.txt')
r = subprocess.run([rinc, app, '-frames', '1', '-meter', meter], capture_output=True, text=True, timeout=120)
if r.returncode: sys.exit('FAIL: ' + r.stdout + r.stderr)
snaps = []
for line in open(meter):
  if line.startswith('time'):
    snaps.append({int(k[1:]): int(v) for k, v in (f.split('=') for f in line.split()[1:]) if k.startswith('o')})
def counted(a, b): # (op name, native or not) -> count, between two snaps
  out = {}
  for k, v in snaps[b].items():
    n = v - snaps[a].get(k, 0)
    if n: out[(ops.get(k % 256, '?'), k >= 256)] = n
  return out
calls, drawing = counted(0, 1), counted(2, 3)
failed = 0
def check(ok, what, more):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + str(more)))
  failed += not ok
check(calls.get(('call', True), 0) >= 1000 and not any(not native for (_, native) in calls if calls[(_, native)] >= 1000),
      'a native proc calling another: its loop and calls counted native', calls)
check(drawing.get(('ffi', True), 0) >= 2000 and not any(not native for (_, native) in drawing if drawing[(_, native)] >= 1000),
      'a native loop drawing (rect, blit: vectors and structs passed): counted native', drawing)
if failed: sys.exit('%d failed' % failed)
print('native code counted native')
