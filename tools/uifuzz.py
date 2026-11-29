"""Fuzzing the ui library's apps on the desktop: each run an app on a fresh test card, typed at, held and
clicked at random (a seed's worth), and what goes wrong said: a runtime error, rinc stopping, a doubled
letter, a screen left blank. Each run's screen saved (work/shots), to look through for what looks wrong.

  python tools/uifuzz.py path/to/rinc work [--runs 40] [--seed 1] [--apps home,files,...] [--frames 150]

A failure prints its seed and its keys: rinc -data <card> -app <app> -type ... -hold ... -click ... again."""
import argparse, os, random, shutil, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = ['uidemo', 'home', 'themes', 'files', 'colors', 'log']

def card(work):
  """the test card: the system apps the ui runs, the demo, Rinc's themes, some saves and logs"""
  base = os.path.join(work, 'card')
  shutil.rmtree(base, ignore_errors=True)
  for app in ('home', 'themes', 'files', 'colors', 'log', 'console', 'edit', 'help'):
    shutil.copytree(os.path.join(ROOT, 'system', app), os.path.join(base, 'apps', app))
  os.makedirs(os.path.join(base, 'apps', 'uidemo'))
  shutil.copy(os.path.join(ROOT, 'apps', 'uidemo.rio'), os.path.join(base, 'apps', 'uidemo', 'uidemo.rio'))
  shutil.copytree(os.path.join(ROOT, 'system', 'rinc', 'themes'), os.path.join(base, 'apps', 'rinc', 'themes'))
  def put(path, text):
    p = os.path.join(base, *path.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', newline='\n') as f: f.write(text)
  for i in range(24):
    put('save/many/file%02d.txt' % i, 'line %d\n' % i * (i + 1))
  put('save/notes/readme.md', '# Notes\n\nSome words, and a long line that goes on past the screen\'s width to see it cut or wrapped.\n')
  put('projects/tune/tune.rio', '# Tune: a project\nlog("tune")\n')
  put('cache/tune/log', '-- started\ntune\nan error, here\n' + 'a long log line that goes on and on past the width of the screen, to wrap\n' * 3)
  put('cache/uidemo/log', '-- started\n')
  return base

KEYS = ['\\x1b[A', '\\x1b[B', '\\x1b[C', '\\x1b[D', '\\x1b[1;2A', '\\x1b[1;2B', '\\x1b[1;5A', '\\x1b[1;5B', '\\t', '\\x1b[Z',
        '\\n', '\\e', '\\x08', '\\x1b[3~', '\\x1b[H', '\\x1b[F', '\\x1b[5~', '\\x1b[6~', '\\x1b[OQ', ' ', '\\x1b[27;5;32~']
LETTERS = 'abcdefghijklmnopqrstuvwxyz0123456789.-_'
BUTTONS = ['left', 'right', 'up', 'down', 'a', 'b', 'x', 'y', 'lb', 'rb', 'lt', 'rt']

def sequence(rng, frames):
  """keys typed (the -type text), buttons held (-hold), clicks (-click)"""
  typed = []
  for _ in range(rng.randint(5, 40)):
    r = rng.random()
    if r < 0.45:
      typed.append(rng.choice(KEYS))
    elif r < 0.7:
      typed.append(''.join(rng.choice(LETTERS) for _ in range(rng.randint(1, 6))))
    elif r < 0.8:
      typed.append('\\x1b[27;3;%d~' % ord(rng.choice('abcdefghijklmnopqrstuvwxyz'))) # (Alt+letter)
    elif r < 0.87:
      typed.append('\\x1b[27;5;%d~' % ord(rng.choice('acnpvxz'))) # (Ctrl+letter)
    elif r < 0.95:
      typed.append('\\f' * rng.randint(1, 8)) # (frames pass)
    else:
      typed.append('\\w')
  holds = []
  for _ in range(rng.randint(0, 4)):
    a = rng.randint(0, frames - 10)
    holds.append('%s %d-%d' % (rng.choice(BUTTONS), a, a + rng.randint(0, 12)))
  clicks = ['%d,%d@%d' % (rng.randint(0, 319), rng.randint(0, 239), rng.randint(2, frames - 2)) for _ in range(rng.randint(0, 4))]
  return ''.join(typed), ', '.join(holds), ', '.join(clicks)

def blank(ppm):
  """a screen of one color only"""
  try:
    data = open(ppm, 'rb').read()
  except OSError:
    return False
  body = data[data.index(b'255\n') + 4:]
  return len(set(body[i:i + 3] for i in range(0, len(body), 3 * 97))) <= 1

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('rinc'); ap.add_argument('work')
  ap.add_argument('--runs', type=int, default=40); ap.add_argument('--seed', type=int, default=1)
  ap.add_argument('--apps', default=','.join(APPS)); ap.add_argument('--frames', type=int, default=150)
  a = ap.parse_args()
  rinc = os.path.abspath(a.rinc)
  os.makedirs(a.work, exist_ok=True)
  base = card(a.work)
  shots = os.path.join(a.work, 'shots')
  os.makedirs(shots, exist_ok=True)
  apps = a.apps.split(',')
  found = 0
  warned = set()
  for run in range(a.runs):
    seed = a.seed + run
    rng = random.Random(seed)
    app = apps[run % len(apps)]
    typed, holds, clicks = sequence(rng, a.frames)
    d = os.path.join(a.work, 'run')
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    shot = os.path.join(shots, '%s-%d.ppm' % (app, seed))
    args = [rinc, '-data', d, '-app', app, '-frames', str(a.frames), '-type', typed, '-o', shot]
    if holds: args += ['-hold', holds]
    if clicks: args += ['-click', clicks]
    try:
      r = subprocess.run(args, capture_output=True, text=True, timeout=120)
      out, code = (r.stdout + r.stderr).replace('\r', ''), r.returncode
    except subprocess.TimeoutExpired:
      out, code = 'timed out', -1
    problems = []
    if code != 0: problems.append('rinc stopped (%d)' % code)
    for line in out.split('\n'):
      l = line.lower()
      if 'runtime error' in l or 'error:' in l or 'out of memory' in l: problems.append(line.strip())
      if line.startswith('ui: two widgets') and (app, line) not in warned:
        warned.add((app, line))
        problems.append(line.strip())
    if code == 0 and blank(shot): problems.append('the screen left blank')
    if problems:
      found += 1
      print('FAIL %s seed %d: %s' % (app, seed, '; '.join(problems[:3])))
      print('  -type %r -hold %r -click %r' % (typed, holds, clicks))
  print('%d runs, %d with problems; shots in %s' % (a.runs, found, shots))

if __name__ == '__main__':
  main()
