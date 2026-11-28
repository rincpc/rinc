"""Players (pc.btn(b, player) and the rest), and Start: each player's buttons their own (players 1 to 3
held with -hold's p1a and so on; a player past 3, or below 0, has none); Start, player 1's, opens the
command list, which the app waits under, its sound held silent, and Start again (player 0's) closes it,
the app and its sound going on; and the app never sees Start.

  python tests/players.py path/to/rinc out-folder"""
import os, struct, subprocess, sys, wave

rinc, folder = sys.argv[1], sys.argv[2]
os.makedirs(folder, exist_ok=True)
app, out = os.path.join(folder, 'players.rio'), os.path.join(folder, 'players.wav')
with open(app, 'w', newline='\n') as f:
  f.write('''data: Blob[3200] # a square wave, looped, all along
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
  if frame == 5
    log("held:", pc.btn(.x), pc.btn(.a, 1), pc.btn(.b, 2), pc.btn(.lb, 3), pc.btn(.x, 1), pc.btn(.a, 4), pc.btn(.a, -1))
    log("pressed:", pc.btnp(.x), pc.btnp(.a, 1), pc.btnp(.a, 2))
  end
  if pc.btn(.start) + pc.btn(.start, 1) + pc.btnp(.start, 1) > 0 do log("start seen")
  if frame == 21 do log("back")
  if frame == 40 do log("forty")
  if frame == 50 do log("fifty")
end
''')
r = subprocess.run([rinc, app, '-frames', '60', '-wav', out, '-hold', 'x 0-5, p1a 4-5, p2b 0-5, p3lb 0-5, p1start 20-22, start 32-33'],
                   capture_output=True, text=True, timeout=60)
log = (r.stdout + r.stderr).replace('\r', '')
print(log.strip())
lines = log.split('\n')
w = wave.open(out)
rate, n = w.getframerate(), w.getnframes()
frames = struct.unpack('<%dh' % (n * 2), w.readframes(n))
def loud(a, b): # (frames of the app's, 60 a second): the loudest sample then
  return max(abs(x) for x in frames[int(a / 60 * rate) * 2:int(b / 60 * rate) * 2])
quiet = loud(23, 30)
print('sound: before %d, under the list %d, after %d' % (loud(5, 18), quiet, loud(36, 58)))
ok = ('held: 1 1 1 1 0 0 0' in lines and 'pressed: 0 1 0' in lines and 'back' in lines and 'forty' in lines and
      'fifty' not in lines and 'start seen' not in lines and loud(5, 18) > 1000 and quiet == 0 and loud(36, 58) > 1000)
print('players: each their own; Start the command list, the app and its sound held' if ok else 'FAIL: players or Start not as they should be')
