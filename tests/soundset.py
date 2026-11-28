"""pc.soundSet's rate, volume and pan, as mixed (rinc -wav): a square wave looped, at 400 Hz, centered;
then, a second in, set to half volume, right only, at twice the rate. After: the left silent, the right
about half as loud as before, and twice as many crossings.

  python tests/soundset.py path/to/rinc out-folder"""
import os, struct, subprocess, sys, wave

rinc, folder = sys.argv[1], sys.argv[2]
os.makedirs(folder, exist_ok=True)
app, out = os.path.join(folder, 'soundset.rio'), os.path.join(folder, 'soundset.wav')
with open(app, 'w', newline='\n') as f:
  f.write('''data: Blob[3200] # a square wave: 20 samples up, 20 down, 16-bit
for k in 0..<1600
  if (k / 20) % 2 == 0
    data[k * 2] = 0x40
    data[k * 2 + 1] = 0x1F
  else
    data[k * 2] = 0xC0
    data[k * 2 + 1] = 0xE0
  end
end
pc.sound(0, data[], {})
pc.soundLoop(0, 0, 1600)
frame := 0
update* :: proc()
  frame += 1
  if frame == 60
    pc.soundSet(0, .volume, 0.5)
    pc.soundSet(0, .pan, 1.0)
    pc.soundSet(0, .rate, 32000.0)
  end
end
''')
r = subprocess.run([rinc, app, '-frames', '120', '-wav', out], capture_output=True, text=True, timeout=60)
if r.returncode:
  sys.exit('rinc failed:\n' + r.stdout + r.stderr)
w = wave.open(out)
rate, n = w.getframerate(), w.getnframes()
frames = struct.unpack('<%dh' % (n * 2), w.readframes(n))
def window(a, b): # (seconds): the left's and right's peaks, and the right's crossings a second
  l = frames[int(a * rate) * 2:int(b * rate) * 2:2]
  rr = frames[int(a * rate) * 2 + 1:int(b * rate) * 2 + 1:2]
  cross = sum(1 for i in range(1, len(rr)) if (rr[i - 1] < 0) != (rr[i] < 0))
  return max(abs(x) for x in l), max(abs(x) for x in rr), cross / (b - a)
before, after = window(0.2, 0.8), window(1.3, 1.9)
print('before: left %d, right %d, %.0f crossings a second' % before)
print('after:  left %d, right %d, %.0f crossings a second' % after)
ok = before[0] > 1000 and before[1] > 1000 and after[0] < 50 and 0.35 < after[1] / before[1] < 0.65 and 1.8 < after[2] / before[2] < 2.2
print('soundSet: rate, volume and pan heard' if ok else 'FAIL: soundSet not heard as set')
