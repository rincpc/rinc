"""python soundsmooth.py path/to/rinc work-folder: a sound smoothed, as Sound saves it (two hex digits after its
notes, 01: smoothed; none, as before: not), read by the songs library (Song.soundSmooth, its loop as it was)
and played so, on its own (Song.sound) and in a song (Rinc's player, told by the room): noise, smoothed,
glides from value to value, so no step from one sample to the next is big; plain, it jumps."""
import os, shutil, struct, subprocess, sys, wave

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
def sound(speed, notes, loop=(0, 0), smooth=''): # (notes: pitch, wave, volume, effect each; to 32 with silence)
  line = '%02x%02x%02x' % (speed, loop[0], loop[1]) + ''.join('%02x%x%x%x' % n for n in notes)
  return line + '00000' * (32 - len(notes)) + smooth
noise = [(36, 6, 7, 0)] * 8 # (middle C's noise: 8 values a cycle, 7.6 synth samples each)
lines = [sound(30, noise), sound(30, noise, (1, 3), '01'), sound(30, noise, smooth='00')]
text = 'rinc sound 1\n' + ''.join(s + '\n' for s in lines + [sound(1, [])] * (32 - len(lines)))
bad = []

put('read/notes.rsound', text)
put('read/read.rio', 'import songs as s\nnotes: Blob[s.ALL_SOUNDS]\nroom: Blob[400]\nt := s.Song{notes = notes[], room = room[]}\n'
    'log("read", t.loadSounds("notes.rsound"), t.soundSmooth(0), t.soundSmooth(1), t.soundSmooth(2), t.soundLoop(1).first, t.soundLoop(1).last + 1, t.soundLoop(0).last + 1)\n')
r = subprocess.run([rinc, os.path.join(work, 'read') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
if 'read true false true false 1 3 0' not in r.stdout:
  bad.append('read: sound 1 smoothed, its loop 1 to 3 as it was; 0 and 2 not: %r' % (r.stdout + r.stderr).strip())

def jump(name, game):
  """the biggest step from one sample to the next, 0.1 to 0.5 s in, of what game (its code) plays"""
  put(name + '/notes.rsound', text)
  put(name + '/tune.rsong', 'rinc music 2\nsounds notes.rsound\npattern 4 60\n0 0 %s 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n' % name[-1])
  put(name + '/' + name + '.rio', 'import songs as s\nnotes: Blob[s.ALL_SOUNDS]\nroom: Blob[400]\nt := s.Song{notes = notes[], room = room[]}\nfine := t.load("tune.rsong")\n' + game)
  wav = os.path.join(work, name + '.wav')
  r = subprocess.run([rinc, os.path.join(work, name) + '/', '-data', os.path.join(work, 'data'), '-frames', '40', '-wav', wav], capture_output=True, text=True, timeout=60)
  if r.returncode or not os.path.exists(wav): return 'failed: ' + (r.stdout + r.stderr).strip()
  with wave.open(wav) as w:
    rate, channels = w.getframerate(), w.getnchannels()
    w.setpos(rate // 10)
    raw = w.readframes(rate * 4 // 10)
  xs = struct.unpack('<%dh' % (len(raw) // 2), raw)[::channels]
  return max(abs(b - a) for a, b in zip(xs, xs[1:])), max(abs(x) for x in xs)

for how, game in (('alone', 't.sound(0, %s)\n'), ('in a song', 'fine = t.play(0, false)\n')):
  plain = jump('plain' + how[0] + '0', game % 0 if '%' in game else game)
  smooth = jump('smooth' + how[0] + '1', game % 1 if '%' in game else game)
  if isinstance(plain, str) or isinstance(smooth, str) or not (plain[0] > 3000 and smooth[0] < 1500 and smooth[1] > 2000):
    bad.append('noise %s: plain jumps, smoothed glides (and is heard): %r %r' % (how, plain, smooth))
if bad: sys.exit('smoothed sounds: %r' % bad)
print('smoothed sounds read and played so')
