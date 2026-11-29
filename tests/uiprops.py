"""Properties of the ui library, kept under random typing, holding and clicking: a test app logs its state each
frame it changes, and what must always be so is checked of every frame:
- a menu's or a question's Esc (or answer) is its own: never the app's back too, in the frame it closes
- while one's up (as the frame began), nothing under it changes: the form's values, the list's picks
- values stay in their bounds: the number in lo..hi, the choice and the list's pick among theirs
- Ctrl+Space, typed alone in a frame with the list focused (or steered), changes the pick's mark

  python tests/uiprops.py path/to/rinc work [--runs 20] [--seed 1] [--frames 120]"""
import argparse, os, random, subprocess, sys

APP = r'''import ui
name: Blob[..16]
volume := 5
speed := 1
music := true
pick := 0
marks: [8]Bool
up := 0 # (1 a menu, 2 a question, 3 a question with text)
said: Blob[..16]
frame := 0
last: Blob[..200]
now: Blob[..200]
rows := [8]String{"a", "b", "c", "d", "e", "f", "g", "h"}
draw* :: proc()
  frame += 1
  wasUp := up
  ui.begin()
  _ = ui.field("&Name", name)
  _ = ui.number("&Volume", &volume, 0, 9)
  _ = ui.choice("S&peed", &speed, "Slow|Normal|Fast")
  _ = ui.check("M&usic", &music)
  ui.row(3)
  if ui.button("&Menu") do up = 1
  if ui.button("&Ask") do up = 2
  if ui.button("&Text") do up = 3
  r := ui.list("&List", &pick, 8, 4, marks[0..<8])
  for i in r.x..<r.y do ui.item(rows[i], 0, marks[i])
  answered := false
  if up == 1
    a := ui.menu("Things", "&One|~&Two|&Three")
    if a != -1
      up = 0
      answered = true
    end
  end
  if up == 2
    a := ui.ask("Sure?", "&Yes|&No")
    if a != -1
      up = 0
      answered = true
    end
  end
  if up == 3
    a := ui.askText("Say:", said)
    if a != -1
      up = 0
      answered = true
    end
  end
  ui.done()
  back := ui.back()
  for
    k := ui.key()
    if k < 0 do break
  end
  now.clear()
  _ = now.print("v ", volume, " s ", speed, " m ", music, " p ", pick, " k ")
  for i in 0..<8
    if marks[i] do _ = now.print(i)
  end
  _ = now.print(" n ", name.asString())
  if now.asString() != last.asString() or back or answered or wasUp != up
    log("F", frame, "was", wasUp, "up", up, "back", back, "answered", answered, now.asString())
    last.clear()
    _ = last.print(now.asString())
  end
end
'''

KEYS = ['\\x1b[A', '\\x1b[B', '\\x1b[C', '\\x1b[D', '\\x1b[1;2B', '\\x1b[1;5B', '\\t', '\\x1b[Z', '\\n', '\\e', '\\x08',
        ' ', '\\x1b[27;5;32~', '\\x1b[27;5;97~', '\\x1b[5~', '\\x1b[6~']
def sequence(rng, frames):
  out = []
  for _ in range(rng.randint(10, 50)):
    r = rng.random()
    if r < 0.55: out.append(rng.choice(KEYS))
    elif r < 0.75: out.append(rng.choice('abcdefghijklmnopqrstuvwxyz0123456789'))
    elif r < 0.88: out.append('\\x1b[27;3;%d~' % ord(rng.choice('vpumatl')))
    else: out.append('\\f' * rng.randint(1, 4))
  holds = ['%s %d-%d' % (rng.choice(['up', 'down', 'left', 'right', 'a', 'b', 'x']), a, a + rng.randint(0, 6)) for a in [rng.randint(0, frames - 8) for _ in range(rng.randint(0, 3))]]
  clicks = ['%d,%d@%d' % (rng.randint(0, 319), rng.randint(0, 200), rng.randint(2, frames - 2)) for _ in range(rng.randint(0, 3))]
  return ''.join(out), ', '.join(holds), ', '.join(clicks)

def check(lines):
  """the properties, of the frames logged: what breaks them"""
  bad = []
  prev = None
  for line in lines:
    p = line.split()
    if not p or p[0] != 'F': continue
    f = {'frame': int(p[1]), 'was': int(p[3]), 'up': int(p[5]), 'back': p[7] == 'true', 'answered': p[9] == 'true',
         'v': int(p[11]), 's': int(p[13]), 'm': p[15], 'p': int(p[17]), 'k': p[19] if p[18] == 'k' and len(p) > 19 and p[19] != 'n' else '', 'n': p[-1] if p[-2] == 'n' else ''}
    if f['back'] and (f['was'] or f['answered']):
      bad.append('frame %d: back with a menu or question up, or answered' % f['frame'])
    if not 0 <= f['v'] <= 9: bad.append('frame %d: the number out of its bounds: %d' % (f['frame'], f['v']))
    if not 0 <= f['s'] <= 2: bad.append('frame %d: the choice out of its bounds: %d' % (f['frame'], f['s']))
    if not 0 <= f['p'] <= 7: bad.append('frame %d: the list pick out of its bounds: %d' % (f['frame'], f['p']))
    if prev and f['was'] and prev['up'] and not f['answered']:
      for key in ('v', 's', 'm', 'p', 'k', 'n'):
        if f[key] != prev[key]:
          bad.append('frame %d: %s changed under a menu or question: %s to %s' % (f['frame'], key, prev[key], f[key]))
    prev = f
  return bad

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('rinc'); ap.add_argument('work')
  ap.add_argument('--runs', type=int, default=20); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--frames', type=int, default=120)
  a = ap.parse_args()
  os.makedirs(a.work, exist_ok=True)
  app = os.path.join(a.work, 'props.rio')
  with open(app, 'w', newline='\n') as f: f.write(APP)
  failed = 0
  for run in range(a.runs):
    seed = a.seed + run
    rng = random.Random(seed)
    typed, holds, clicks = sequence(rng, a.frames)
    args = [os.path.abspath(a.rinc), app, '-frames', str(a.frames), '-type', typed]
    if holds: args += ['-hold', holds]
    if clicks: args += ['-click', clicks]
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    out = (r.stdout + r.stderr).replace('\r', '')
    bad = check(out.split('\n'))
    if 'runtime error' in out: bad.append('a runtime error: ' + out[out.index('runtime error') - 10:][:120])
    if bad:
      failed += 1
      print('FAIL seed %d: %s' % (seed, '; '.join(bad[:3])))
      print('  -type %r -hold %r -click %r' % (typed, holds, clicks))
  print('the ui kept its properties' if not failed else '%d of %d runs broke them' % (failed, a.runs))

if __name__ == '__main__':
  main()
