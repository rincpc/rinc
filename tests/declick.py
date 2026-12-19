"""python declick.py path/to/rinc work-folder: a voice started again while it's still sounding (a song's next
note on its channel; a game's sound on a voice in use) doesn't click. What it was playing fades out over a
few milliseconds beside what starts, not cut to nothing within a sample: so a low triangle, held and
started again and again, never steps from one sample to the next by more than a little of its height."""
import os, shutil, struct, subprocess, sys, wave

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
def sound(speed, notes, loop=(0, 0)): # (notes: pitch, wave, volume, effect each; to 32 with silence)
  line = '%02x%02x%02x' % (speed, loop[0], loop[1]) + ''.join('%02x%x%x%x' % n for n in notes)
  return line + '00000' * (32 - len(notes))
held = [sound(30, [(12, 0, 7, 0)] * 2, (0, 2)), sound(30, [(19, 0, 7, 0)] * 2, (0, 2))] # (C2 and G2, triangles, held: looped)
put('again/notes.rsound', 'rinc sound 1\n' + ''.join(s + '\n' for s in held + [sound(1, [])] * 30))
put('again/again.rio', 'import songs as s\nnotes: Blob[s.ALL_SOUNDS]\nroom: Blob[400]\nt := s.Song{notes = notes[], room = room[]}\n'
    'fine := t.loadSounds("notes.rsound")\nframe := 0\nt.sound(0, 0)\n'
    'update* :: proc()\n  frame += 1\n  if frame % 7 == 0 do t.sound(0, frame % 2) # (started again, sounding: on the other sound)\nend\n')
wav = os.path.join(work, 'again.wav')
r = subprocess.run([rinc, os.path.join(work, 'again') + '/', '-data', os.path.join(work, 'data'), '-frames', '60', '-wav', wav], capture_output=True, text=True, timeout=60)
if r.returncode or not os.path.exists(wav): sys.exit('declick: failed: ' + (r.stdout + r.stderr).strip())
with wave.open(wav) as w:
  channels = w.getnchannels()
  raw = w.readframes(w.getnframes())
xs = struct.unpack('<%dh' % (len(raw) // 2), raw)[::channels]
peak, step = max(abs(x) for x in xs), max(abs(b - a) for a, b in zip(xs, xs[1:]))
if peak < 2000 or step > peak // 8:
  sys.exit('declick: a voice started again clicks: its biggest step %d, its peak %d' % (step, peak))
print('declick: started again, no click (biggest step %d, peak %d)' % (step, peak))
