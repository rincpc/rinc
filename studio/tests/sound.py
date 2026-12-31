"""Sound's keys and a controller's buttons, each case typed (or held) into a fresh Sound, checked in the
state and the sounds it stashes (3 seconds after a change: so 250 frames); then what it plays (rinc -wav),
the WAV files it writes, and its sounds read back from the stash on a second start.

  uv run studio/tests/sound.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)

The state's bytes (parts/files.rio, remember): sound, row, field, area, setting, octave, wave, volume,
calling, changed, quality. A note is checked as (sound, note): (pitch, wave, volume, effect); a sound's speed
and loop as ('speed', sound), ('loop', sound): (start, end); its smoothing ('smooth', sound): 1 or 0; its name
('name', sound): '' for none."""
import os, time, shutil, struct, subprocess, sys, tempfile, wave as wavfile

here = os.path.dirname(os.path.abspath(__file__))
sound = os.path.join(here, '..', 'sound')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')

UP, DOWN, RIGHT, LEFT = '\\x1b[A', '\\x1b[B', '\\x1b[C', '\\x1b[D'
DELETE, UNDO, REDO, COPY, PASTE, WAV = '\\x1b[3~', '\\x1a', '\\x19', '\\x03', '\\x16', '\\x05'
QUALITY_KEY = '\\x12'
SHIFT_DELETE, ALT_UP, ALT_SHIFT_DOWN = '\\x1b[3;2~', '\\x1b[1;3A', '\\x1b[1;4B'
CTRL_SHIFT_P, LIST = '\\x1b[27;6;112~', '\\sp' # (\sp: the system key with P; \w: wait for what's typed to be taken)
SND, ROW, FIELD, AREA, SETTING, OCTAVE, WAVE, VOLUME = range(8)
QUALITY = 10

ALT_P, ALT_V, ALT_W, ALT_F = '\\x1b[27;3;112~', '\\x1b[27;3;118~', '\\x1b[27;3;119~', '\\x1b[27;3;102~' # (the lanes, by their letters)
ALT_S, ALT_E, ALT_L, ALT_T = '\\x1b[27;3;115~', '\\x1b[27;3;101~', '\\x1b[27;3;108~', '\\x1b[27;3;116~' # (the settings)
SHIFT_UP = '\\x1b[1;2A'
SHIFT_LEFT, SHIFT_RIGHT, SHIFT_DOWN = '\\x1b[1;2D', '\\x1b[1;2C', '\\x1b[1;2B'
ALT_M = '\\x1b[27;3;109~' # (Smooth, the sound's setting)
ALT_N = '\\x1b[27;3;110~' # (its Name)

cases = [ # (what, typed, wanted, and buttons held, as rinc -hold takes them)
  # the piano, in the pitch lane (focused at the start): the octave picked (3: C4, middle C), and the one above; a new
  # note's wave and volume the note's before it (none: the triangle, 5)
  ('Z: C4 (middle C, the piano at octave 3 to start), the triangle at 5', 'z', {(0, 0): (36, 0, 5, 0), ROW: 1, FIELD: 0, AREA: 0}),
  ('Q: C an octave up', 'q', {(0, 0): (48, 0, 5, 0)}),
  ('Q, Q, M: C5, C5, B4 (the piano stays where it is as notes are typed)', 'qqm', {(0, 0): (48, 0, 5, 0), (0, 1): (48, 0, 5, 0), (0, 2): (47, 0, 5, 0), OCTAVE: 3}),
  ('2: C# an octave up', '2', {(0, 0): (49, 0, 5, 0)}),
  ('shifted, the same', 'Z', {(0, 0): (36, 0, 5, 0)}),
  ('notes in turn, along the lane', 'zxc', {(0, 1): (38, 0, 5, 0), (0, 2): (40, 0, 5, 0), ROW: 3}),
  ('< then Z: an octave down', '<z', {(0, 0): (24, 0, 5, 0), OCTAVE: 2}),
  ('<<< then Z: C1, the lowest, pitch 0', '<<<z', {(0, 0): (0, 0, 5, 0), OCTAVE: 0}),
  ('>> then Q 2 W 3 E: to D#7, the highest, pitch 75', '>>q2w3e', {(0, 0): (72, 0, 5, 0), (0, 3): (75, 0, 5, 0), (0, 4): (75, 0, 5, 0), OCTAVE: 5}),
  ('D#7, then Up: stays', '>>3' + LEFT + UP, {(0, 0): (75, 0, 5, 0)}),
  ('> five times: octave 5 at most', '>>>>>', {OCTAVE: 5}),
  ('a note after a saw: a saw too', 'z' + LEFT + ALT_W + '2' + ALT_P + 'x', {(0, 1): (38, 2, 5, 0)}),
  # the other lanes, by their letters: 0 to 7 set the value at the cursor, and on
  ('the wave lane: 3', 'z' + LEFT + ALT_W + '3', {(0, 0): (36, 3, 5, 0), FIELD: 1, ROW: 1}),
  ('the volume lane: 7', 'z' + LEFT + ALT_V + '7', {(0, 0): (36, 0, 7, 0), FIELD: 2}),
  ('the effect lane: 4', 'z' + LEFT + ALT_F + '4', {(0, 0): (36, 0, 5, 4), FIELD: 3}),
  ('8 in a lane: nothing', ALT_W + '8', {(0, 0): (0, 0, 0, 0), ROW: 0}),
  ('Tab: the pitch lane, then the volume lane', '\\t7', {FIELD: 2}),
  ('Delete silences the note', 'z' + LEFT + DELETE, {(0, 0): (0, 0, 0, 0)}),
  # Up and Down change the value at the cursor: a pitch a semitone (Shift: an octave), a silent note one entered
  ('Up on a silent note: one entered, where the piano is', UP, {(0, 0): (36, 0, 5, 0)}),
  ('Up twice: up a semitone', UP + UP, {(0, 0): (37, 0, 5, 0)}),
  ('Down from a note: down a semitone', 'z' + LEFT + DOWN, {(0, 0): (35, 0, 5, 0)}),
  ('Shift+Up: up an octave', 'z' + LEFT + SHIFT_UP, {(0, 0): (48, 0, 5, 0)}),
  ('Up in the volume lane: louder', 'z' + LEFT + ALT_V + UP, {(0, 0): (36, 0, 6, 0)}),
  ('Up in the wave lane, from the phaser: round to the triangle', 'z' + LEFT + ALT_W + '7' + LEFT + UP, {(0, 0): (36, 0, 5, 0)}),
  # the whole sound: cleared (Shift+Delete), or moved a semitone (Alt+Up, Down), or with Shift an octave;
  # silent notes stay; and the command list (the system key with P, or Ctrl+Shift+P here) by name
  ('Shift+Delete clears the sound', 'zx' + SHIFT_DELETE, {(0, 0): (0, 0, 0, 0), (0, 1): (0, 0, 0, 0)}),
  ('Alt+Up: the sound a semitone up', 'zx' + ALT_UP, {(0, 0): (37, 0, 5, 0), (0, 1): (39, 0, 5, 0), (0, 2): (0, 0, 0, 0)}),
  ('Alt+Shift+Down: an octave down', 'z' + ALT_SHIFT_DOWN, {(0, 0): (24, 0, 5, 0)}),
  ('the list (Sys+P): a command by name', 'z' + LIST + 'down a semitone\\n', {(0, 0): (35, 0, 5, 0)}),
  ('Ctrl+Shift+P: the list too', 'z' + CTRL_SHIFT_P + '\\w' + 'silence\\n', {(0, 1): (0, 0, 0, 0), (0, 0): (36, 0, 5, 0)}),
  # moving along the notes
  ('Right past the last note: stays', RIGHT * 40, {ROW: 31}),
  ('Left from the first: stays', LEFT, {ROW: 0}),
  # the settings, by their letters: Left and Right change them
  ('Alt+S, Right: the next sound', ALT_S + RIGHT, {SND: 1, AREA: 1}),
  ('Alt+E, Right: speed 17', ALT_E + RIGHT, {('speed', 0): 17}),
  ('the loop: from 1, its end just past it, then on: to 5', ALT_L + RIGHT + ALT_T + RIGHT * 4, {('loop', 0): (1, 5)}),
  ('the loop\'s end from past its start: 7', ALT_L + RIGHT * 5 + ALT_T + RIGHT * 2, {('loop', 0): (5, 7)}),
  ('Alt+S then Alt+P: the pitch lane again', ALT_S + ALT_P + 'z', {(0, 0): (36, 0, 5, 0), AREA: 0}),
  ('- and =: the sound before and after', '-', {SND: 31}),
  ('= then a note: in sound 1', '=z', {(1, 0): (36, 0, 5, 0), (0, 0): (0, 0, 0, 0)}),
  ('= after notes: the next sound from its first note', 'zx=z', {(1, 0): (36, 0, 5, 0), (1, 2): (0, 0, 0, 0)}),
  # undo, redo, copy and paste
  ('Ctrl+Z: the last note gone', 'zx' + UNDO, {(0, 0): (36, 0, 5, 0), (0, 1): (0, 0, 0, 0)}),
  ('Ctrl+Z, Ctrl+Y: back', 'zx' + UNDO + REDO, {(0, 1): (38, 0, 5, 0)}),
  ('Ctrl+Z, Ctrl+Shift+Z: back too', 'zx' + UNDO + '\\x1b[27;6;122~', {(0, 1): (38, 0, 5, 0)}),
  ('Ctrl+Z twice: both gone, in sound 0 though 1 is picked', 'z=' + UNDO, {(0, 0): (0, 0, 0, 0), SND: 0}),
  # undo kept on the card (undolog: the stash's "undo"): undone in the next run, redone in the one after;
  # as far back as it goes (not 16 now); a new file (Ctrl+N, then its Enter), kept, and a log of its own
  ('undone in the next run', ('zx', UNDO), {(0, 0): (36, 0, 5, 0), (0, 1): (0, 0, 0, 0)}),
  ('redone in the run after that', ('zx', UNDO, REDO), {(0, 1): (38, 0, 5, 0)}),
  ('20 notes, 20 undone', ('zxcvbnmzxcvbnmzxcvbn', UNDO * 20), {(0, 0): (0, 0, 0, 0), (0, 19): (0, 0, 0, 0)}),
  ('a new file (Ctrl+N, unsaved: Enter): kept, nothing of the last to undo', ('z', '\\x0e\\w\\n', UNDO), {(0, 0): (0, 0, 0, 0)}),
  ('Ctrl+N, unsaved, then Esc: kept as it was', 'z\\x0e\\w\\x1b[27u', {(0, 0): (36, 0, 5, 0)}),
  ('Ctrl+N, nothing changed: no question, a new file at once (Z enters a note in it)', '\\x0e\\wz', {(0, 0): (36, 0, 5, 0)}),
  ('copied into the next sound', 'z' + COPY + '=' + PASTE, {(1, 0): (36, 0, 5, 0), (0, 0): (36, 0, 5, 0), SND: 1}),
  # on rinc's clipboard (as every app's copy is): there after Sound starts again (another file opened through
  # Files, Sys+Tab, Songs' Ctrl+E): it was Sound's memory only, gone then
  ('copied in one run, pasted in the next', ('z' + COPY, '=' + PASTE), {(1, 0): (36, 0, 5, 0), SND: 1}),
  ('notes selected (Shift+Right), copied, pasted at the cursor: just those, selected then', 'zxc' + LEFT * 3 + SHIFT_RIGHT + COPY + RIGHT * 4 + PASTE,
   {(0, 5): (36, 0, 5, 0), (0, 6): (38, 0, 5, 0), (0, 7): (0, 0, 0, 0), (0, 2): (40, 0, 5, 0), ROW: 6}),
  ('notes pasted near the end: as many as fit', 'zx' + LEFT * 2 + SHIFT_RIGHT + COPY + RIGHT * 30 + PASTE, {(0, 31): (36, 0, 5, 0), (1, 0): (0, 0, 0, 0)}),
  ('nothing copied: Ctrl+V changes nothing', 'z' + LEFT + PASTE, {(0, 0): (36, 0, 5, 0), (0, 1): (0, 0, 0, 0)}),
  # a controller, the pointer hidden: A and B change what's at the cursor in the lane focused
  ('A on a silent note: one, where the piano is', '', {(0, 0): (36, 0, 5, 0)}, 'a 5-6'),
  ('A twice: up a semitone', '', {(0, 0): (37, 0, 5, 0)}, 'a 5-6, a 10-11'),
  ('A then B: back', '', {(0, 0): (36, 0, 5, 0)}, 'a 5-6, a 10-11, b 15-16'),
  ('the d-pad right: the next note', '', {ROW: 1}, 'right 5-6'),
  # Ctrl+R: the quality, kept
  ('Ctrl+R: the next quality', QUALITY_KEY, {QUALITY: 1}),
  ('Ctrl+R four times: round to the first', QUALITY_KEY * 4, {QUALITY: 0}),
  # a run of notes selected, Shift+Left and Right (from where the cursor was): in the pitch and volume lanes, Up
  # and Down move each a step from where it is (a melody keeps its shape; Shift: an octave), each kept in its
  # range (a silent note left so); in the wave and effect lanes, the first's next value for them all, a digit too
  ('Shift+Right twice, Up: three notes a semitone up', 'zxc' + LEFT * 3 + SHIFT_RIGHT * 2 + UP,
   {(0, 0): (37, 0, 5, 0), (0, 1): (39, 0, 5, 0), (0, 2): (41, 0, 5, 0), ROW: 2}),
  ('Shift+Left back, Down: the run from the cursor leftward', 'zxc' + SHIFT_LEFT * 2 + DOWN,
   {(0, 0): (36, 0, 5, 0), (0, 1): (37, 0, 5, 0), (0, 2): (39, 0, 5, 0), (0, 3): (0, 0, 0, 0), ROW: 1}),
  ('Shift+Up: an octave, the top note kept at the top', '>>zu' + LEFT * 2 + SHIFT_RIGHT + SHIFT_UP, {(0, 0): (72, 0, 5, 0), (0, 1): (75, 0, 5, 0)}),
  ('a silent note in the run: left silent', 'z' + RIGHT + 'x' + LEFT * 3 + SHIFT_RIGHT * 2 + UP,
   {(0, 0): (37, 0, 5, 0), (0, 1): (0, 0, 0, 0), (0, 2): (39, 0, 5, 0)}),
  ('volumes: each up a step, the loudest kept at 7', 'zx' + LEFT + ALT_V + '7' + LEFT * 2 + SHIFT_RIGHT + UP + UP,
   {(0, 0): (36, 0, 7, 0), (0, 1): (38, 0, 7, 0)}),
  ('volumes down: quieter, not gone', 'zx' + ALT_V + LEFT + SHIFT_LEFT + DOWN * 6, {(0, 0): (36, 0, 1, 0), (0, 1): (38, 0, 1, 0)}),
  ('waves: Up, the first\'s next, for them all', 'zxc' + ALT_W + LEFT + '4' + LEFT * 3 + SHIFT_RIGHT * 2 + UP,
   {(0, 0): (36, 1, 5, 0), (0, 1): (38, 1, 5, 0), (0, 2): (40, 1, 5, 0)}),
  ('waves: Down from the triangle, round to the phaser, for them all', 'zx' + LEFT + ALT_W + SHIFT_LEFT + DOWN,
   {(0, 0): (36, 7, 5, 0), (0, 1): (38, 7, 5, 0)}),
  ('waves: a digit sets them all, the cursor staying', 'zxc' + ALT_W + SHIFT_LEFT * 2 + '3',
   {(0, 0): (36, 0, 5, 0), (0, 1): (38, 3, 5, 0), (0, 2): (40, 3, 5, 0), ROW: 1}),
  ('effects: Up, the first\'s next, for them all', 'zx' + LEFT + ALT_F + SHIFT_LEFT + UP, {(0, 0): (36, 0, 5, 1), (0, 1): (38, 0, 5, 1), (0, 2): (0, 0, 0, 0)}),
  ('effects: a digit sets them all', 'zx' + ALT_F + LEFT + '5' + LEFT * 2 + SHIFT_RIGHT + '6', {(0, 0): (36, 0, 5, 6), (0, 1): (38, 0, 5, 6), (0, 2): (0, 0, 0, 0)}),
  ('Left alone: the run let go, Up the cursor\'s note alone', 'zx' + SHIFT_LEFT + LEFT + UP, {(0, 0): (37, 0, 5, 0), (0, 1): (38, 0, 5, 0), (0, 2): (0, 0, 0, 0), ROW: 0}),
  ('a run moved, undone in one', 'zx' + SHIFT_LEFT * 2 + UP + UNDO, {(0, 0): (36, 0, 5, 0), (0, 1): (38, 0, 5, 0)}),
  ('another sound: the run let go', 'zx' + SHIFT_LEFT * 2 + '=-' + RIGHT + UP, {(0, 0): (36, 0, 5, 0), (0, 1): (39, 0, 5, 0)}),
  # Smooth, the sound's own (Alt+M, Space): kept, at its line's end (none: as before)
  ('Smooth (Alt+M, Space): the sound smoothed', 'z' + ALT_M + ' ', {('smooth', 0): 1, ('smooth', 1): 0, (0, 0): (36, 0, 5, 0)}),
  ('Smooth twice: not', 'z' + ALT_M + '  ', {('smooth', 0): 0}),
  ('Smooth, then copied into the next sound', 'z' + ALT_M + ' ' + COPY + '=' + PASTE, {('smooth', 1): 1}),
  ('Smooth, undone', 'z' + ALT_M + ' ' + UNDO, {('smooth', 0): 0}),
  # a sound's name (Alt+N, typed): kept at its line's end (none: as before); made one a game's code can say
  # (Snippet's enum): a lowercase letter first, then letters, digits and _
  ('a name (Alt+N): kept', 'z' + ALT_N + '\\wkick', {('name', 0): 'kick', ('name', 1): '', (0, 0): (36, 0, 5, 0)}),
  ('a name and Smooth: both kept', 'z' + ALT_M + ' ' + ALT_N + '\\wlead2', {('name', 0): 'lead2', ('smooth', 0): 1}),
  ('a name typed with a capital first, a - and a space: made kick1', ALT_N + '\\wKick-1 x', {('name', 0): 'kick1x'}),
  ('a name from a digit or _: from its first letter', ALT_N + '\\w2_hit', {('name', 0): 'hit'}),
  ('15 characters at most', ALT_N + '\\wabcdefghijklmnopq', {('name', 0): 'abcdefghijklmno'}),
  ('each sound its own', ALT_N + '\\wkick\\w' + ALT_S + '\\w' + RIGHT + '\\w' + ALT_N + '\\wsnare', {('name', 0): 'kick', ('name', 1): 'snare', SND: 1}),
  ('a name, then Backspace: shorter', ALT_N + '\\wkicks\\w\\x7f', {('name', 0): 'kick'}),
  ('a name, undone', ALT_N + '\\wk\\w' + UNDO, {('name', 0): ''}),
  ('a name copied into the next sound', ALT_N + '\\wkick\\w' + ALT_P + COPY + '=' + PASTE, {('name', 0): 'kick', ('name', 1): 'kick'}),
  ('Shift+Delete clears the notes, the name stays', 'z' + ALT_N + '\\wkick\\w' + ALT_P + SHIFT_DELETE, {('name', 0): 'kick', (0, 0): (0, 0, 0, 0)}),
  ('a new file (Ctrl+N, unsaved: Enter): no names', (ALT_N + '\\wkick\\w' + ALT_P, '\\x0e\\w\\n'), {('name', 0): ''}),
]

def run(data, typed='', hold='', frames=250, extra=()):
  args = [rinc, sound, '-data', data, '-frames', str(frames)]
  if typed: args += ['-type', typed]
  if hold: args += ['-hold', hold]
  r = subprocess.run(args + list(extra), capture_output=True, text=True, timeout=60)
  return (r.stdout + r.stderr).strip() if r.returncode != 0 or r.stdout.strip() or r.stderr.strip() else ''

def stashed(data):
  """the state and sounds Sound stashed"""
  with open(os.path.join(data, 'stash', 'sound', 'state'), 'rb') as f:
    got = dict(enumerate(f.read()))
  with open(os.path.join(data, 'stash', 'sound', 'sounds'), 'rb') as f:
    lines = f.read().decode().split('\n')
  if lines[0] != 'rinc sound 1':
    raise ValueError('not a sound file: ' + lines[0])
  for s in range(32):
    line = lines[1 + s]
    got[('speed', s)] = int(line[0:2], 16)
    got[('loop', s)] = (int(line[2:4], 16), int(line[4:6], 16))
    line, _, got[('name', s)] = line.partition(' ') # (its name, after a space: none, '')
    got[('smooth', s)] = int(line[166:168], 16) if len(line) >= 168 else 0 # (its smoothing, after its notes: none, not)
    if len(line) not in (166, 168): raise ValueError('a sound\'s line, %d long' % len(line))
    for n in range(32):
      d = line[6 + n * 5:11 + n * 5]
      got[(s, n)] = (int(d[0:2], 16), int(d[2], 16), int(d[3], 16), int(d[4], 16))
  return got

library = os.path.join(here, '..', '..', 'library')
def fresh(): # (with rinc's library, as every Rinc has it: /lib/undolog.rio)
  data = tempfile.mkdtemp(prefix='sound-test-')
  os.makedirs(os.path.join(data, 'lib'))
  shutil.copy(os.path.join(library, 'undolog.rio'), os.path.join(data, 'lib'))
  return data

def printed(pixels, text, area):
  """whether text, in pc.print's font, is shown anywhere in area (x0, y0, x1, y1) of a 320x240 shot, in any
  color on any background: lit just where the font's pixels are, the rest of its box one color"""
  probe = tempfile.mkdtemp(prefix='printed-')
  try:
    with open(os.path.join(probe, 'probe.rio'), 'w') as f:
      f.write('draw* :: proc()\n  pc.cls(0)\n  pc.print("%s", {1, 1}, 7)\nend\n' % text)
    shot = os.path.join(probe, 'probe.ppm')
    subprocess.run([rinc, os.path.join(probe, 'probe.rio'), '-data', probe, '-frames', '2', '-o', shot], capture_output=True, timeout=60)
    p = open(shot, 'rb').read()[-320 * 240 * 3:]
  finally:
    shutil.rmtree(probe, ignore_errors=True)
  px = lambda b, x, y: b[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
  lit = {(x, y) for y in range(0, 20) for x in range(0, 120) if px(p, x, y) != px(p, 319, 239)}
  if not lit: return False
  w, h = max(x for x, y in lit) + 1, max(y for x, y in lit) + 1
  box = [(x, y, (x, y) in lit) for y in range(1, h) for x in range(1, w)]
  for y0 in range(area[1], area[3] - h + 2):
    for x0 in range(area[0], area[2] - w + 2):
      back = [px(pixels, x0 + x - 1, y0 + y - 1) for x, y, on in box if not on]
      if any(b != back[0] for b in back): continue
      if all(px(pixels, x0 + x - 1, y0 + y - 1) != back[0] for x, y, on in box if on): return True
  return False

failed = 0
def check(what, ok, why=''):
  global failed
  if not ok:
    failed += 1
    print('FAILED:', what, why)

for case in cases:
  what, typed, wanted = case[:3]
  hold = case[3] if len(case) > 3 else ''
  data = fresh()
  try:
    for each in (typed if isinstance(typed, tuple) else (typed,)): # (a tuple: a run each, undo kept between them)
      err = run(data, each, hold)
      if err:
        break
    if err:
      check(what, False, err)
      continue
    got = stashed(data)
    wrong = {k: got.get(k) for k, v in wanted.items() if got.get(k) != v}
    check(what, not wrong, f'wanted {wanted}, got {wrong}')
  finally:
    shutil.rmtree(data, ignore_errors=True)

# what it plays: Space, with notes in, sounds (rinc -wav: what's mixed); with none, silence. Each note
# typed plays alone, a quarter of a second, so what's checked is after those: the sound's 4 notes at speed
# 16 last 0.53 s, from when Space is typed (a frame a key: 0.08 s in)
def loudest(path, start, end):
  """the loudest sample between two times (seconds)"""
  with wavfile.open(path) as w:
    rate, channels = w.getframerate(), w.getnchannels()
    w.setpos(min(w.getnframes(), int(rate * start)))
    raw = w.readframes(int(rate * (end - start)))
  xs = struct.unpack('<%dh' % (len(raw) // 2), raw)
  return max((abs(x) for x in xs), default=0)

for what, typed, frames, window, loud in [
    ('Space with notes: heard, after the notes typed', 'zxcv ', 120, (0.4, 0.55), True),
    ('and then it ends', 'zxcv ', 120, (0.7, 1.5), False),
    ('Space with none: silence', ' ', 60, (0.0, 0.9), False),
    ('Space twice: stopped at once', 'zxcv  ', 120, (0.4, 1.5), False),
    ('a loop: still heard long after its notes', 'zx' + ALT_T + RIGHT * 2 + ALT_P + ' ', 400, (4.0, 5.0), True)]:
  data = fresh()
  try:
    out = os.path.join(data, 'out.wav')
    err = run(data, typed, frames=frames, extra=['-wav', out])
    if err:
      check(what, False, err)
      continue
    level = loudest(out, *window)
    check(what, (level > 500) == loud, f'loudest {level} from {window[0]} to {window[1]} s')
  finally:
    shutil.rmtree(data, ignore_errors=True)

# Ctrl+E: a WAV file, IMA ADPCM (as pc.soundWav plays it), mono at 16000, as long as the notes (16 a
# speed's 133 samples each) and the synth's fade after them (800); decoded here as Rinc decodes it, for
# its pitch; and played by a game
STEPS = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118,
  130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282,
  1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493,
  10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
MOVES = [-1, -1, -1, -1, 2, 4, 6, 8]
def adpcm(path):
  """a WAV file of Sound's: its format tag, samples a second, and samples, decoded"""
  b = open(path, 'rb').read()
  tag, = struct.unpack('<H', b[20:22])
  rate, = struct.unpack('<I', b[24:28])
  align, = struct.unpack('<H', b[32:34])
  data, out = b[60:], []
  for at in range(0, len(data), align):
    blk = data[at:at + align]
    pred, = struct.unpack('<h', blk[0:2])
    index = blk[2]
    out.append(pred)
    for byte in blk[4:]:
      for code in (byte & 15, byte >> 4):
        step = STEPS[index]
        diff = step >> 3
        if code & 4: diff += step
        if code & 2: diff += step >> 1
        if code & 1: diff += step >> 2
        pred = max(-32768, min(32767, pred - diff if code & 8 else pred + diff))
        index = max(0, min(88, index + MOVES[code & 7]))
        out.append(pred)
  return tag, rate, out

def exported(typed):
  """a fresh Sound, typed into: its WAV file of sound 0 (and the data folder), or why not"""
  data = fresh()
  err = run(data, typed, frames=20)
  path = os.path.join(data, 'save', 'sound', 'sound-00.wav')
  return data, path, err or ('' if os.path.exists(path) else 'no file')

data, path, err = exported('zx' + WAV)
try:
  if err:
    check('Ctrl+E: a WAV file', False, err)
  else:
    tag, rate, xs = adpcm(path)
    n = 2 * 16 * 133 + 800 # (the last block may be short, its last code an empty half)
    check('Ctrl+E: ADPCM, 16000 a second, two notes long', tag == 17 and rate == 16000 and n - 1 <= len(xs) <= n + 1 and max(xs) > 5000,
          f'tag {tag}, rate {rate}, {len(xs)} samples, loudest {max(xs)}')
    game = os.path.join(data, 'game.rio')
    with open(game, 'w') as f:
      f.write('wav: Blob[..20000]\n_ = pc.fileRead("/save/sound/sound-00.wav", wav)\n'
              'log("played", pc.soundWav(0, wav[0..<wav.len()]))\n')
    out = os.path.join(data, 'game.wav')
    r = subprocess.run([rinc, game, '-data', data, '-frames', '20', '-wav', out], capture_output=True, text=True, timeout=60)
    check('a game plays it: pc.soundWav', r.stdout.strip() == 'played 1' and loudest(out, 0.0, 0.3) > 500, (r.stdout + r.stderr).strip())
finally:
  shutil.rmtree(data, ignore_errors=True)

# at the last quality, 48000 a second (smoothed): three times the samples, the fade too
data, path, err = exported('zx' + QUALITY_KEY * 3 + WAV)
try:
  if err:
    check('Ctrl+R then Ctrl+E: 48000 a second', False, err)
  else:
    tag, rate, xs = adpcm(path)
    n = 3 * (2 * 16 * 133 + 800)
    check('Ctrl+R then Ctrl+E: 48000 a second', tag == 17 and rate == 48000 and n - 3 <= len(xs) <= n + 1 and max(xs) > 5000,
          f'tag {tag}, rate {rate}, {len(xs)} samples, loudest {max(xs)}')
finally:
  shutil.rmtree(data, ignore_errors=True)

# its pitch: Z, C4 (pitch 36: C1's 32.7 Hz times 8, middle C), a square wave, rises through the middle
# 261.6 times a second
data, path, err = exported(']]]z' + WAV)
try:
  if err:
    check('C4: its pitch', False, err)
  else:
    xs = adpcm(path)[2][400:2000] # (past its start, where the volume eases in)
    ups = sum(1 for a, b in zip(xs, xs[1:]) if a < 0 <= b)
    hz = ups * 16000 / len(xs)
    check('C4: its pitch, 261.6 Hz', abs(hz - 261.6) < 261.6 * 0.02, f'{hz:.1f} Hz')
finally:
  shutil.rmtree(data, ignore_errors=True)

# saving and opening, through Files (from the Rinc checkout beside this one): Ctrl+S picks where, and
# Ctrl+O, a fresh start, reads it back
files = os.path.join(os.path.dirname(rinc), '..', '..', 'system', 'files')
data = fresh()
try:
  subprocess.run([rinc, '-data', data, '-install', files], capture_output=True, timeout=60)
  subprocess.run([rinc, '-data', data, '-install', sound], capture_output=True, timeout=60)
  r = subprocess.run([rinc, '-data', data, '-app', 'sound', '-frames', '400', '-type', 'zx\\x13tune\\n'], capture_output=True, text=True, timeout=60)
  path = os.path.join(data, 'save', 'sound', 'tune.rsound')
  saved = os.path.exists(path) and open(path).read().split('\n')[1][6:16] == '2405026050'
  check('Ctrl+S: saved where Files picked', saved, (r.stdout + r.stderr).strip() or 'not as wanted')
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  r = subprocess.run([rinc, '-data', data, '-app', 'sound', '-frames', '400', '-type', '\\x0f\\x1b[B\\n'], capture_output=True, text=True, timeout=60)
  got = stashed(data) if os.path.exists(os.path.join(data, 'stash', 'sound', 'sounds')) else {}
  check('Ctrl+O: read back', got.get((0, 1)) == (38, 0, 5, 0), (r.stdout + r.stderr).strip() or str(got.get((0, 1))))
finally:
  shutil.rmtree(data, ignore_errors=True)

# a second start: the sounds read back from the stash (then stashed again, after a change)
data = fresh()
try:
  err = run(data, 'zx' + ALT_E + RIGHT) or run(data, UP + UP + RIGHT) # (at the speed still, as it was left: Up, the name, Up again the sound, then the next)
  got = stashed(data) if not err else {}
  check('a second start: the notes and speed kept', not err and got.get((0, 1)) == (38, 0, 5, 0) and got.get(('speed', 0)) == 17
        and got.get(SND) == 1, err or str({k: got.get(k) for k in [(0, 1), ('speed', 0), SND]}))
finally:
  shutil.rmtree(data, ignore_errors=True)

def shown(app, data, typed, x0): # (where the text at the top right starts, from x0 on: the first pixel not the bar's)
  shot = os.path.join(data, 'shot.ppm')
  run = [rinc, app, '-data', data, '-frames', '30', '-o', shot] + (['-type', typed] if typed else [])
  subprocess.run(run, capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  bar = pixels[0:3]
  lit = [x for x in range(x0, 320) if any(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != bar for y in range(6, 19))] # (the title's line)
  return lit[0] if lit else None
# left of the quality, the room a game needs for the sounds (song's notes: a Blob that big): none yet,
# Blob[0] (7 characters); a note in sound 0, Blob[128] (9): two characters further left
data = fresh()
try:
  none = shown(sound, data, '', 150)
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  one = shown(sound, data, 'z', 150)
  check('the Blob its sounds need, left of the quality: Blob[0], then Blob[128]', none is not None and one == none - 2 * 6, '%s %s' % (none, one))
finally:
  shutil.rmtree(data, ignore_errors=True)

# Smooth heard: four notes of noise round a loop, smoothed (Alt+M, Space), glide from value to value, so no
# step from one sample to the next is big; not smoothed, they jump
def steepest(path, start, end):
  with wavfile.open(path) as w:
    rate, channels = w.getframerate(), w.getnchannels()
    w.setpos(int(rate * start))
    raw = w.readframes(int(rate * (end - start)))
  xs = struct.unpack('<%dh' % (len(raw) // 2), raw)[::channels]
  return max(abs(b - a) for a, b in zip(xs, xs[1:])), max(abs(x) for x in xs)
heard = {}
for smooth in (False, True):
  data = fresh()
  try:
    out = os.path.join(data, 'out.wav')
    err = run(data, 'zzzz' + LEFT * 4 + ALT_W + '6666' + ALT_T + RIGHT * 4 + (ALT_M + ' ' if smooth else '') + ALT_P + ' ', frames=200, extra=['-wav', out])
    heard[smooth] = err or steepest(out, 2.0, 3.0)
  finally:
    shutil.rmtree(data, ignore_errors=True)
check('Smooth heard: noise glides, not smoothed it jumps', not isinstance(heard[False], str) and not isinstance(heard[True], str) and
      heard[False][0] > 3000 and heard[True][0] < 1500 and heard[True][1] > 1500, str(heard))

# a file's smoothing read (its two digits after a sound's notes, its lines' breaks \r\n too), and one without any
# (as before smoothing was kept) read and written as it was: stashed after a change (- then =)
LETTERS = 'abcdefghijklmnopqrstuvwxyzABCDEF'
def sound_line(notes, smooth=''):
  return '100000' + ''.join('%02x%x%x%x' % n for n in notes) + '00000' * (32 - len(notes)) + smooth
for what, lines, brk, wanted in [
    ('a file\'s smoothing read', [sound_line([(36, 6, 5, 0)]), sound_line([(38, 0, 5, 0)], '01')], '\r\n', {('smooth', 0): 0, ('smooth', 1): 1, (1, 0): (38, 0, 5, 0)}),
    ('a file without it: read, and written as it was', [sound_line([(36, 6, 5, 0)])], '\n', {('smooth', 0): 0, ('smooth', 1): 0, (0, 0): (36, 6, 5, 0)}),
    ('a file\'s names read (after its smoothing, or none), and written as they were', [sound_line([(36, 6, 5, 0)], ' kick'), sound_line([(38, 0, 5, 0)], '01 lead_2'), sound_line([])],
     '\n', {('name', 0): 'kick', ('name', 1): 'lead_2', ('name', 2): '', ('smooth', 1): 1, (1, 0): (38, 0, 5, 0)}),
    ('names, every line as long as it gets (Windows\' breaks too): read, written as they were', [sound_line([(36, 6, 5, 0)] * 32, '01 abcdefghijklmn' + LETTERS[k]) for k in range(32)],
     '\r\n', {('name', 0): 'abcdefghijklmna', ('name', 31): 'abcdefghijklmnF', ('smooth', 31): 1, (31, 31): (36, 6, 5, 0)})]:
  data = fresh()
  try:
    os.makedirs(os.path.join(data, 'stash', 'sound'))
    text = 'rinc sound 1\n' + ''.join(l + brk for l in lines + [sound_line([])] * (32 - len(lines)))
    with open(os.path.join(data, 'stash', 'sound', 'sounds'), 'w', newline='') as f: f.write(text)
    err = run(data, '-=')
    got = stashed(data) if not err else {}
    same = open(os.path.join(data, 'stash', 'sound', 'sounds'), newline='').read() == text.replace('\r\n', '\n') if not err else False
    wrong = {k: got.get(k) for k, v in wanted.items() if got.get(k) != v}
    check(what, not err and not wrong and (same or brk == '\r\n'), err or f'wanted {wanted}, got {wrong}, written as it was: {same}')
  finally:
    shutil.rmtree(data, ignore_errors=True)

# the notes selected, shown: lighter behind them down the lanes, the pick's color along each lane's edges (a
# run of three against the cursor alone, there: the lanes' pixels differ, and only within the run's columns)
def lanes(typed):
  data = fresh()
  try:
    shot = os.path.join(data, 'shot.ppm')
    subprocess.run([rinc, sound, '-data', data, '-frames', '20', '-o', shot, '-type', typed], capture_output=True, timeout=60)
    return open(shot, 'rb').read()[-320 * 240 * 3:]
  finally:
    shutil.rmtree(data, ignore_errors=True)
plain, picked = lanes('zxc' + LEFT * 2), lanes('zxc' + SHIFT_LEFT * 2)
differ = [(i // 3 % 320, i // 3 // 320) for i in range(0, len(plain), 3) if plain[i:i + 3] != picked[i:i + 3] and 30 <= i // 3 // 320 < 167] # (the lanes' rows: not the words under them)
xs = sorted(set(x for x, y in differ))
check('the notes selected, shown down the lanes', len(differ) > 300 and xs and xs[-1] - xs[0] < 3 * 7 + 4 and len(set(y for x, y in differ)) > 100,
      f'{len(differ)} pixels differ, columns {xs[:1]} to {xs[-1:]}')

# the sounds' names under them (the pitch lane not focused): a line, lit, once there are some; none before
def names_line(typed):
  data = fresh()
  try:
    shot = os.path.join(data, 'shot.ppm')
    subprocess.run([rinc, sound, '-data', data, '-frames', '20', '-o', shot, '-type', typed], capture_output=True, timeout=60)
    pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
    back = pixels[(200 * 320 + 300) * 3:(200 * 320 + 300) * 3 + 3]
    return sum(1 for y in range(196, 207) for x in range(5, 120) if pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back)
  finally:
    shutil.rmtree(data, ignore_errors=True)
unnamed, named = names_line(ALT_V), names_line(ALT_N + '\\wkick\\w' + ALT_V)
check('the names shown under the sounds', unnamed == 0 and named > 30, f'{unnamed} pixels lit with none, {named} with one')

# Space plays and stops: nothing changed, so nothing stashed (2026-12-18: each Space marked it changed, and
# the stash's save 3 seconds on, 50 to 60 ms on the board, was a stall every 3 s while Space was held)
data = fresh()
run(data, typed='\x1b[A', frames=250)  # (a change, stashed 3 s on)
kept = {f: os.path.getmtime(os.path.join(data, 'stash', 'sound', f)) for f in ('state', 'sounds')}
time.sleep(1.1)
run(data, typed=' ' * 20, frames=250)
check('Space: played, nothing stashed', all(os.path.getmtime(os.path.join(data, 'stash', 'sound', f)) == t for f, t in kept.items()), 'the stash written again')
# the pitch lane: 64 rows of the 76, C1 to D#7, scrolled to the note at the cursor. A sound from C7 to D#7,
# then C1: on D#7 the lane's C labels are C3 to C7 (C2 at its foot, unnamed), on C1 C2 to C6: they differ
def pitch_lane(typed):
  data = fresh()
  try:
    shot = os.path.join(data, 'shot.ppm')
    subprocess.run([rinc, sound, '-data', data, '-frames', '30', '-o', shot, '-type', typed], capture_output=True, timeout=60)
    pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
    return [pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] for y in range(48, 115) for x in range(54, 66)] # (the labels, left of the notes)
  finally:
    shutil.rmtree(data, ignore_errors=True)
high, low = pitch_lane('>>q2w3<<<<<z' + LEFT * 2), pitch_lane('>>q2w3<<<<<z' + LEFT)
check('the pitch lane scrolled to the note at the cursor: D#7, then C1', len(set(high)) > 1 and high != low, 'the labels the same')
# the notes named as music names them (0 is C1, 36 C4, middle C): the pitch lane's C labels, C3 to C7 from
# its start (C2 at its foot), and the note at the cursor in words (C#4: Z, then Up); it was C1 to C5, C#2
data = fresh()
try:
  shot = os.path.join(data, 'shot.ppm')
  subprocess.run([rinc, sound, '-data', data, '-frames', '30', '-o', shot, '-type', 'z' + LEFT + UP], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  lane, words = (52, 46, 70, 116), (0, 166, 160, 186)
  check('notes named as music names them: C7 in the lane, C#4 under it', printed(pixels, 'C7', lane) and printed(pixels, 'C3', lane)
        and not printed(pixels, 'C2', lane) and printed(pixels, 'C#4', words), 'C7 %s, C3 %s, C2 %s, C#4 %s' % (printed(pixels, 'C7', lane),
        printed(pixels, 'C3', lane), printed(pixels, 'C2', lane), printed(pixels, 'C#4', words)))
finally:
  shutil.rmtree(data, ignore_errors=True)
total = len(cases) + 5 + 2 + 1 + 1 + 3 + 1 + 1 + 1 + 2 + 1 + 1 + 1 + 1 + 1
print(f'{total - failed} of {total} came through' if failed else f'all {total} of Sound\'s cases came through')
sys.exit(1 if failed else 0)
