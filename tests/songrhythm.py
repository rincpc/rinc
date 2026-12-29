"""python songrhythm.py path/to/rinc work-folder: a song's rhythm (rinc's songs library and player:
studio/plans/songs-rhythm.md). A pattern's meter (a "meter" line: steps a beat, beats a bar; 4 and 4 without
one) and a placement's start past its step (a 9th number, in 120ths of a step) read, and written back (the
meter only when it isn't 4 and 4, the start only when it isn't 0, its pan then too); a file's placements in
any order, put in order of their starts (as Rinc plays them: one listed after a later one played all the
same); a placement's time in the song and the song's time now, in ticks; played, each placement heard at
its step and part (rinc -wav), and from a step in."""
import os, shutil, subprocess, sys, wave, struct

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
def sound(speed, notes, loop=(0, 0)):
  line = '%02x%02x%02x' % (speed, loop[0], loop[1]) + ''.join('%02x%x%x%x' % n for n in notes)
  return line + '00000' * (32 - len(notes))
notes = 'rinc sound 1\n' + ''.join(s + '\n' for s in [sound(6, [(36, 0, 5, 0)] * 4)] + [sound(1, [])] * 31)
# pattern 0: 12 steps of 10 ticks, 3 steps a beat, its placements out of order (step 4 first; at step 1,
# one 40 parts in, then one on it); used twice round. Pattern 1: 8 steps of 6 (4 and 4: its meter line, when
# written, left out), at 200%
song = ('rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 12 10\nmeter 3 4\n4 0 0 0 8 0 0\n0 0 0 0 8 0 0\n'
        '1 0 0 0 8 0 0 0 40\n1 1 0 0 8 0 0 0 0\npattern 8 6\nmeter 4 4\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 2 -\n1 0 0 8 8 200 1 -\n')
written = ('rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 12 10\nmeter 3 4\n0 0 0 0 8 0 0\n1 1 0 0 8 0 0\n'
           '1 0 0 0 8 0 0 0 40\n4 0 0 0 8 0 0\npattern 8 6\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 2 -\n1 0 0 8 8 200 1 -\n')
put('game/notes.rsound', notes)
put('game/song.rsong', song)
put('game/game.rio', r'''
import songs as s
buf: Blob[2000]
tune := s.Song{buffer = buf[]}
log("meter", tune.load("song.rsong"), tune.patternBeat(0), tune.patternBar(0), tune.patternBeat(1), tune.patternBar(1))
order: Blob[..60]
for i in 0..<tune.places
  fine := order.print(tune.placeStep(i), "+", tune.placeOffset(i), "/", tune.placeChannel(i), " ")
end
log("in order", order.asString())
text: Blob[..s.TEXT]
log("written", tune.write(text), text.asString() == "''' + written.replace('\n', '\\n') + r'''")
log("times", tune.useStart(0), tune.useStart(1), tune.placeTime(0, 0), tune.placeTime(0, 2), tune.placeTime(0, 3), tune.placeTime(0, 2, 1), tune.placeTime(1, 4))
log("not playing", tune.now())
frame := 0
update* :: proc()
  frame += 1
  if frame == 1
    fine := tune.play(0, false)
  end
  if frame == 31 # (30 frames on: 60 ticks)
    log("now", tune.now())
  end
  if frame == 126 # (250 ticks: use 1's tenth, at 200%, 20 of its pattern's 48)
    tune.tick()
    log("now later", tune.now(), tune.playUse)
  end
end
''')
r = subprocess.run([rinc, os.path.join(work, 'game') + '/', '-data', os.path.join(work, 'data'), '-frames', '140'], capture_output=True, text=True, timeout=60)
lines = (r.stdout + r.stderr).replace('\r', '').split('\n')
want = ['meter true 3 4 4 4', 'in order 0+0/0 1+0/1 1+40/0 4+0/0 0+0/0 ', 'written true true',
        'times 0 240 0 13 40 133 240', 'not playing -1']
bad = [w for w in want if w not in lines]
def near(prefix, value, more=''): # (the mixer's ticks and the frames' meet within a tick or two)
  got = [l for l in lines if l.startswith(prefix + ' ')]
  ok = got and abs(int(got[0].split()[len(prefix.split())]) - value) <= 3 and got[0].endswith(more)
  if not ok: bad.append('%s about %d%s' % (prefix, value, more))
near('now', 60)
near('now later', 250, ' 1')
if bad:
  print('FAILED: wanted %r\n%s' % (bad, '\n'.join(lines)))
  sys.exit(1)

# played: steps of 100 ticks (40,000 frames), placements listed out of order (step 2 first), one 60 parts past
# step 1: heard at 0, 1.5 and 2 steps (0, 60,000 and 80,000 frames)
put('timing/notes.rsound', notes)
put('timing/timing.rsong', 'rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 4 100\n2 0 0 0 8 0 0\n0 0 0 0 8 0 0\n1 1 0 0 8 0 0 0 60\nsong\n0 0 0 8 8 100 1 s\n')
put('timing/timing.rio', 'import songs as s\nbuffer: Blob[400]\nt := s.Song{buffer = buffer[]}\nfine := t.load("timing.rsong") and t.play(0, false)\n')
wav = os.path.join(work, 'timing.wav')
r = subprocess.run([rinc, os.path.join(work, 'timing') + '/', '-data', os.path.join(work, 'data'), '-frames', '120', '-wav', wav], capture_output=True, text=True, timeout=60)
starts = []
if os.path.exists(wav):
  w = wave.open(wav); n = w.getnframes(); d = struct.unpack('<%dh' % (n * 2), w.readframes(n))
  quiet = 2400 # (frames of quiet before a start: 50 ms)
  run = quiet
  for f in range(n):
    loud = abs(d[f * 2]) > 300
    if loud and run >= quiet: starts.append(f)
    run = 0 if loud else run + 1
if not (len(starts) == 3 and all(abs(starts[k] - starts[0] - at) <= 600 for k, at in enumerate((0, 60000, 80000)))):
  print('FAILED: heard at 0, 60,000 and 80,000 frames: %r %s' % (starts, (r.stdout + r.stderr).strip()))
  sys.exit(1)

# played from a step in (Songs' cursor: play(use, alone, step)): from step 1, the one at step 0 not heard, the
# one 60 parts past step 1 at once half a step in, step 2's half a step after (20,000 frames)
put('timing/timing.rio', 'import songs as s\nbuffer: Blob[400]\nt := s.Song{buffer = buffer[]}\nfine := t.load("timing.rsong") and t.play(0, true, 1)\n')
r = subprocess.run([rinc, os.path.join(work, 'timing') + '/', '-data', os.path.join(work, 'data'), '-frames', '120', '-wav', wav], capture_output=True, text=True, timeout=60)
starts = []
if os.path.exists(wav):
  w = wave.open(wav); n = w.getnframes(); d = struct.unpack('<%dh' % (n * 2), w.readframes(n))
  run = quiet
  for f in range(n):
    loud = abs(d[f * 2]) > 300
    if loud and run >= quiet: starts.append(f)
    run = 0 if loud else run + 1
if not (len(starts) == 2 and abs(starts[1] - starts[0] - 20000) <= 600):
  print('FAILED: from step 1, heard twice, 20,000 frames apart: %r %s' % (starts, (r.stdout + r.stderr).strip()))
  sys.exit(1)
print('song rhythm came through')
