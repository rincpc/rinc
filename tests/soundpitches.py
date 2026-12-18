"""python soundpitches.py path/to/rinc work-folder: tools/pitches.py, which converts Sound's files (.snd) once
to the synth's pitches from 2026-12 (pitch 0 C1, 32.7 Hz, not C2): every note's pitch 12 up, in each sound
with a note heard (its silent notes too: a slide starts from the note before); a sound with none heard
left as it is; the rest of each line kept (speed, loop, waves, volumes, effects, smoothing, name) and the
file's line breaks; a folder's .snd files all converted; a file that isn't Sound's left alone and said.
Then heard: each converted sound made (pc.synthMake) as the original is with every pitch bent 12 up, the
same (plain notes, to the bit; with effects, to within a little rounding: all but a drop, which falls to C2
whatever the bend, and noise, whose values' timing a rounding moves; tests/synth.rio has the drop's)."""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
tool = os.path.join(here, '..', 'tools', 'pitches.py')
shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, 'game', 'deeper'))
def sound(speed, notes, loop=(0, 0), tail=''): # (notes: pitch, wave, volume, effect each; to 32 with silence)
  line = '%02x%02x%02x' % (speed, loop[0], loop[1]) + ''.join('%02x%x%x%x' % n for n in notes)
  return line + '00000' * (32 - len(notes)) + tail
def text(sounds, brk):
  return 'rinc sound 1' + brk + ''.join(s + brk for s in sounds + [sound(1, [])] * (32 - len(sounds)))
plain = [(24, 3, 7, 0), (31, 2, 6, 0), (0, 0, 7, 0), (63, 1, 5, 0)]
effects = [(24, 2, 6, 2), (0, 0, 0, 0), (31, 3, 7, 1), (28, 5, 5, 6), (40, 1, 4, 4), (12, 0, 7, 5), (30, 4, 7, 7), (35, 6, 5, 3)]
silent = [(5, 2, 0, 1)] * 3 # (none heard: left as it is)
before = [sound(8, plain, (1, 3)), sound(6, effects, tail='01 lead_2'), sound(4, silent, tail=' quiet'), sound(4, [(250, 0, 7, 0)])]
up = lambda notes: [(min(p + 12, 255), w, v, e) for p, w, v, e in notes + [(0, 0, 0, 0)] * (32 - len(notes))] # (its silent notes too)
after = [sound(8, up(plain), (1, 3)), sound(6, up(effects), tail='01 lead_2'), sound(4, silent, tail=' quiet'), sound(4, up([(250, 0, 7, 0)]))]
files = {'game/orig.snd': text(before, '\n'), 'game/a.snd': text(before, '\r\n'), 'game/deeper/b.snd': text(before, '\n'),
         'game/bad.snd': 'not a sound\n', 'game/game.mus': 'rinc music 3\nsounds a.snd\n'}
for p, t in files.items():
  with open(os.path.join(work, *p.split('/')), 'w', newline='') as f: f.write(t)
bad = []
r = subprocess.run([sys.executable, tool, os.path.join(work, 'game', 'a.snd'), os.path.join(work, 'game', 'deeper'), os.path.join(work, 'game', 'bad.snd'), os.path.join(work, 'game', 'none.snd')],
                   capture_output=True, text=True, timeout=60)
said = r.stdout + r.stderr
def read(p):
  with open(os.path.join(work, *p.split('/')), newline='') as f: return f.read()
if read('game/a.snd') != text(after, '\r\n'): bad.append('a.snd: its pitches 12 up, the rest and its \\r\\n kept')
if read('game/deeper/b.snd') != text(after, '\n'): bad.append('a folder: its .snd converted')
if read('game/bad.snd') != 'not a sound\n' or "bad.snd: not a file of Sound's" not in said: bad.append('not a file of Sound\'s: left, and said')
if read('game/game.mus') != 'rinc music 3\nsounds a.snd\n': bad.append('a song: as it was')
if 'none.snd: no such file' not in said or r.returncode != 1: bad.append('a file not there: said, and the run fails (%d)' % r.returncode)
if said.count('converted, every pitch 12 up') != 2: bad.append('each converted said: %r' % said)

# heard: the converted sounds made as the originals are, bent 12 up
game = '''import songs as s
was: Blob[s.ALL_SOUNDS]
now: Blob[s.ALL_SOUNDS]
old := s.Song{notes = was[]}
new := s.Song{notes = now[]}
fine := old.loadSounds("orig.snd") and new.loadSounds("a.snd")
a: Blob[40000]
b: Blob[40000]
made :: proc(into: Blob, from: Blob, n: Int, bend: Float) -> Int
  out: Blob[..] = into
  pc.soundSet(-1, .bend, bend)
  return pc.synthMake(out, from[n * s.SOUND_BYTES..<n * s.SOUND_BYTES + 28], 6) # (to before the drop and noise: below)
end
for n in 0..<2
  k := made(a[], was[], n, 12.0)
  differ := 0
  most := 0
  if made(b[], now[], n, 0.0) != k do differ = -1
  for i in 0..<k
    x := a[i * 2] + a[i * 2 + 1] * 256 # (16-bit, little-endian)
    y := b[i * 2] + b[i * 2 + 1] * 256
    if x >= 32768 do x -= 65536
    if y >= 32768 do y -= 65536
    if x != y do differ += 1
    most = max(most, abs(x - y))
  end
  log("sound", n, k > 1000, differ, most)
end
log("names", new.soundName(1), new.soundName(2), new.soundSmooth(1), new.soundLoop(0).first, new.notes[0], new.notes[3 * 128])
'''
with open(os.path.join(work, 'game', 'game.rio'), 'w', newline='') as f: f.write(game)
r = subprocess.run([rinc, os.path.join(work, 'game') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
heard = (r.stdout + r.stderr).replace('\r', '').split('\n')
if 'sound 0 true 0 0' not in heard: bad.append('plain notes, converted: to the bit as before')
effect = [l for l in heard if l.startswith('sound 1 true ')]
if not effect or int(effect[0].split()[4]) < 0 or int(effect[0].split()[4]) > 64: bad.append('notes with effects, converted: as before, but for rounding')
if 'names lead_2 quiet true 1 36 75' not in heard: bad.append('read back: names, smoothing, loop kept; a pitch past D#7 read as D#7')
if bad: sys.exit('pitches.py: %r\n%s\n%s' % (bad, said, '\n'.join(heard)))
print('sound files converted to the new pitches, heard as before')
