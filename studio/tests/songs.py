"""Songs' keys, each case typed into a fresh Songs, checked in the song and state it stashes (3 seconds
after a change: so 250 frames); then a version 1 song file opened (as Files would: "open /its/path") with
its sounds, saved back as version 2, and played (rinc -wav): a use that stops the song ends it; and the
room a game needs, shown at the top right.

  uv run studio/tests/songs.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)

The state's bytes (parts/files.rio, remember): view, use, (none), pattern, its use, step, pitch, ... The song
is checked as: 'patterns' (each (steps, speed, name, [placements: (step, channel, sound, shift, volume,
speed, hold)])), 'uses' (each (pattern, shift, shift at end, volume, volume at end, speed, times, marks)),
'levers' (shift, volume, speed); 'tracks' (each use's track, from 0, in the file's order); 'version' (its
first line); 'pans' (each use's pan and pan at its end); 'placePans' (each placement's, in order); 'parts' (each
placement's start past its step, in 120ths of one); 'meters' (each pattern's steps a beat and beats a bar)."""
import os, shutil, struct, subprocess, sys, tempfile, wave

here = os.path.dirname(os.path.abspath(__file__))
music = os.path.join(here, '..', 'songs')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')

RIGHT, LEFT, UP, DELETE, SHIFT_DELETE = '\\x1b[C', '\\x1b[D', '\\x1b[A', '\\x1b[3~', '\\x1b[3;2~'
CTRL_UP, CTRL_DOWN, CTRL_RIGHT = '\\x1b[1;5A', '\\x1b[1;5B', '\\x1b[1;5C'
CTRL_MINUS = '\\x1b[27;5;45~'
SHIFT_ENTER = '\\x1b[27;2;13~'
SHIFT_RIGHT, SHIFT_LEFT, ALT_RIGHT, ALT_LEFT, ALT_UP = '\\x1b[1;2C', '\\x1b[1;2D', '\\x1b[1;3C', '\\x1b[1;3D', '\\x1b[1;3A'
COPY, CUT, PASTE, ALL = '\\x03', '\\x18', '\\x16', '\\x01'
UNDO, REDO, LIST, ESC = '\\x1a', '\\x19', '\\sp', '\\e'
VIEW, USE, PATTERN, CS, CP = 0, 1, 3, 5, 6
def alt(letter): return '\\x1b[27;3;%d~' % ord(letter) # (Alt and a setting's letter: to it)

def parse(text):
  """a version 2 or 3 song's text: its levers, patterns and uses (and each use's track)"""
  got, pats, uses, tracks, section, track, pans, placePans, parts, meters = {}, [], [], [], None, 0, [], [], [], []
  got['version'] = text.split('\n')[0]
  for l in text.split('\n')[2:]:
    w = l.split()
    if not w: continue
    if w[0] == 'levers': got['levers'] = tuple(int(x) for x in w[1:4])
    elif w[0] == 'pattern':
      pats.append((int(w[1]), int(w[2]), ' '.join(w[3:]), [])); section = 'p'; meters.append((4, 4))
    elif w[0] == 'meter': meters[-1] = (int(w[1]), int(w[2]))
    elif w[0] == 'song': section = 'u'
    elif w[0] == 'track': track = int(w[1]) - 1
    elif section == 'p': pats[-1][3].append(tuple(int(x) for x in w[:7])); placePans.append(int(w[7]) if len(w) > 7 else 0); parts.append(int(w[8]) if len(w) > 8 else 0)
    elif section == 'u':
      uses.append(tuple(int(x) for x in w[:7]) + (w[-1],)); tracks.append(track)
      pans.append((int(w[7]), int(w[8])) if len(w) > 9 else (0, 0))
  got['patterns'], got['uses'], got['tracks'], got['pans'], got['placePans'], got['parts'], got['meters'] = pats, uses, tracks, pans, placePans, parts, meters
  return got

def stashed(data):
  path = os.path.join(data, 'stash', 'songs')
  if not os.path.exists(os.path.join(path, 'song')): return None
  got = parse(open(os.path.join(path, 'song')).read())
  got.update(dict(enumerate(open(os.path.join(path, 'state'), 'rb').read())))
  return got

NEW = (32, 8, '', [])
PLAIN = (0, 0, 0, 8, 8, 100, 1, '-')
def use(p=0, shift=0, end=0, vol=8, volEnd=8, speed=100, times=1, marks='-'): return (p, shift, end, vol, volEnd, speed, times, marks)
def merge(a, b):
  d = dict(a); d.update(b); return d
def placed(*ps): return {'patterns': [(32, 8, '', list(ps))]}
S0 = (0, 0, 0, 0, 8, 0, 0) # (sound 0 at step 0, at its own note)
cases = [
  ('a new song: a pattern of 32 steps of 8, used once', '\\n' + ESC, {'patterns': [NEW], 'uses': [PLAIN], 'levers': (0, 8, 100), VIEW: 0}),
  ('Enter: the roll; Enter again: a sound placed at the cursor', '\\n\\n', merge(placed(S0), {VIEW: 1})),
  ("a melody on one channel: the next step's sound on the brush's channel, ending the one before", '\\n\\n' + RIGHT + '\\n', placed(S0, (1, 0, 0, 0, 8, 0, 0))),
  ('a melody, a step on and a semitone up: on the brush\'s channel too', '\\n\\n' + RIGHT + UP + '\\n', placed(S0, (1, 0, 0, 1, 8, 0, 0))),
  ('Enter where a sound starts picks it (nothing placed)', '\\n\\n\\n', placed(S0)),
  ('a chord: a second sound at the same step on the next free channel', '\\n\\n' + UP + '\\n', placed(S0, (0, 1, 0, 1, 8, 0, 0))),
  ('the cursor moved, then a sound placed there (2 steps on, 2 up)', '\\n' + RIGHT * 2 + UP * 2 + '\\n', merge(placed((2, 0, 0, 2, 8, 0, 0)), {CS: 2, CP: 62})),
  ('Delete takes it out', '\\n\\n' + DELETE, placed()),
  ('Alt+Right moves it a step, the cursor too', '\\n\\n' + ALT_RIGHT, merge(placed((1, 0, 0, 0, 8, 0, 0)), {CS: 1})),
  ('Alt+Up moves it a semitone', '\\n\\n' + ALT_UP, merge(placed((0, 0, 0, 1, 8, 0, 0)), {CP: 61})),
  ('Alt+V to its volume, Left: a step down', '\\n\\n' + alt('v') + LEFT, placed((0, 0, 0, 0, 7, 0, 0))),
  ('Alt+S, Right on its sound: the next sound', '\\n\\n' + alt('s') + RIGHT, placed((0, 0, 1, 0, 8, 0, 0))),
  ('on nothing, a setting changes what Enter places (Alt+R back to the roll)', '\\n' + alt('v') + LEFT + alt('r') + '\\n', placed((0, 0, 0, 0, 7, 0, 0))),
  ('the piano: Z places at the cursor\'s C, and the cursor moves on; X, its D', '\\nzx', placed(S0, (1, 0, 0, 2, 8, 0, 0))),
  ('the piano keeps its octave while notes are typed: Q, then Q again, the same C (not climbing)', '\\nqq', placed((0, 0, 0, 12, 8, 0, 0), (1, 0, 0, 12, 8, 0, 0))),
  ('> moves the piano an octave up: Z, the C above the cursor\'s; Q, the one above that', '\\n>zq', placed((0, 0, 0, 12, 8, 0, 0), (1, 0, 0, 24, 8, 0, 0))),
  ('< an octave down', '\\n<z', placed((0, 0, 0, -12, 8, 0, 0))),
  (', and . too (down twice, up once); moving across keeps the piano where it is', '\\n,,.' + RIGHT + 'z', merge(placed((1, 0, 0, -12, 8, 0, 0)), {CS: 2})),
  ('placed where its channel plays already: on a free one', '\\n\\n' + UP + '\\n', placed(S0, (0, 1, 0, 1, 8, 0, 0))),
  ("the pattern's steps (Alt+P): Right, four more", '\\n' + alt('p') + RIGHT, {'patterns': [(36, 8, '', [])]}),
  ('its digits typed: any', '\\n' + alt('p') + '33', {'patterns': [(33, 8, '', [])]}),
  ("placed past the pattern's end: it grows, to the next 4 steps", '\\n' + RIGHT * 33 + '\\n', {'patterns': [(36, 8, '', [(33, 0, 0, 0, 8, 0, 0)])], CS: 33}),
  ('moved past it: the same', '\\n' + RIGHT * 31 + '\\n' + ALT_RIGHT, {'patterns': [(36, 8, '', [(32, 0, 0, 0, 8, 0, 0)])]}),
  ('Shift and an arrow select; Ctrl+C copies (the cursor then at its top left); Ctrl+V pastes at the cursor', '\\n\\n' + SHIFT_RIGHT + COPY + RIGHT * 4 + PASTE, placed(S0, (4, 0, 0, 0, 8, 0, 0))),
  ("pasted where its channel starts a sound already (a chord): on the next free one, as placing it does (else one of the two is silent: a channel plays one at a time)", '\\n\\n' + COPY + UP + PASTE, placed(S0, (0, 1, 0, 1, 8, 0, 0))),
  ("moved onto the start of another on its channel (Alt+Right): on the next free one too", '\\n\\n' + RIGHT + UP + '\\n' + LEFT + '\\x1b[B' + ALT_RIGHT, placed((1, 1, 0, 0, 8, 0, 0), (1, 0, 0, 1, 8, 0, 0))),
  ('copied, the cursor at the top left of what was selected (from the bottom right), still selected', '\\n' + RIGHT * 3 + '\\n' + SHIFT_LEFT * 2 + '\\x1b[1;2B' + COPY + DELETE, {CS: 1, CP: 60, 'patterns': [(32, 8, '', [])]}),
  ('Ctrl+X cuts the selection', '\\n\\n' + SHIFT_RIGHT + CUT, placed()),
  ('Delete empties the selection', '\\n\\n' + UP + '\\n' + SHIFT_RIGHT + DELETE, placed(S0)),
  ('Ctrl+A selects all of the pattern', '\\n\\n' + UP + '\\n' + ALL + DELETE, placed()),
  ('Esc lets a selection go, the roll stays', '\\n' + SHIFT_RIGHT + ESC, {VIEW: 1}),
  ('Esc: back to the song', '\\n' + ESC, {VIEW: 0}),
  ('N: a new pattern, used after this use', 'n', {'patterns': [NEW, NEW], 'uses': [PLAIN, use(1)], USE: 1}),
  ("T: a new track, its first use a new pattern's (saved as version 3)", 't', {'patterns': [NEW, NEW], 'uses': [PLAIN, use(1)], 'tracks': [0, 1], USE: 1, 'version': 'rinc music 3'}),
  ('Up: the track above; N there, its new use in that track', 't' + UP + 'n', {'uses': [PLAIN, use(2), use(1)], 'tracks': [0, 0, 1], USE: 1}),
  ("Down: the track below; D there, in it", 't' + UP + '\\x1b[B' + 'd', {'uses': [PLAIN, use(1), use(1)], 'tracks': [0, 1, 1], USE: 2}),
  ("a use copied in one track, pasted in another: it's that one's", 't' + CTRL_UP + COPY + CTRL_DOWN + PASTE, {'uses': [PLAIN, use(1), PLAIN], 'tracks': [0, 1, 1]}),
  ("a track's only use taken out: the track goes (one track: version 2 again)", 't' + SHIFT_DELETE, {'uses': [PLAIN], 'tracks': [0], 'version': 'rinc music 2'}),
  ('Right stays in its track (the next use is in another)', 't' + CTRL_UP + RIGHT, {USE: 0}),
  ("D: this use's pattern used again", 'd', {'patterns': [NEW], 'uses': [PLAIN, PLAIN], USE: 1}),
  ("C: this use's pattern copied, the use playing the copy", '\\n\\n' + ESC + 'c', {'patterns': [placed(S0)['patterns'][0], (32, 8, "'", [S0])], 'uses': [use(1)]}),
  ('Alt+M: the pattern named', alt('m') + 'verse\\n', {'patterns': [(32, 8, 'verse', [])]}),
  ('Shift+Delete takes a use out', 'd' + SHIFT_DELETE, {'uses': [PLAIN], USE: 0}),
  ('uses selected, copied, pasted after the cursor: their own patterns', 'n' + SHIFT_LEFT + COPY + PASTE, {'patterns': [NEW, NEW], 'uses': [use(0), use(0), use(1), use(1)]}),
  ('uses cut', 'dd' + SHIFT_LEFT + CUT, {'uses': [PLAIN]}),
  ('uses selected, Delete', 'dd' + SHIFT_LEFT + DELETE, {'uses': [PLAIN]}),
  ('Alt+Left: a use moved before the one before it', 'n' + ALT_LEFT, {'uses': [use(1), use(0)], USE: 0}),
  ('B, E, S: its marks', 'bes', {'uses': [use(marks='bes')]}),
  ('S twice: off again', 'ss', {'uses': [PLAIN]}),
  ("a use's shift (Alt+H), its end's with it", alt('h') + RIGHT, {'uses': [use(shift=1, end=1)]}),
  ("its end's own (Alt+T): a ramp", alt('h') + RIGHT + alt('t') + RIGHT, {'uses': [use(shift=1, end=2)]}),
  ('volume, then its end (Alt+V, Alt+O): a fade', alt('v') + LEFT + alt('o') + LEFT, {'uses': [use(vol=7, volEnd=6)]}),
  ('its speed (Alt+E), ten percent a step', alt('e') + RIGHT, {'uses': [use(speed=110)]}),
  ('its speed typed: 50 (5 under its lowest, 10, on the way: not held to 10 and made 100)', alt('e') + '50', {'uses': [use(speed=50)]}),
  ('its speed typed: 5 alone, held to its lowest, 10', alt('e') + '5', {'uses': [use(speed=10)]}),
  ('its times (Alt+I): played over', alt('i') + RIGHT * 2, {'uses': [use(times=3)]}),
  ("the song's shift lever (Alt+F)", alt('f') + RIGHT, {'levers': (1, 8, 100)}),
  ("a use's pan (Alt+N): Right a step right, its end's with it (pans written then)", alt('n') + RIGHT, {'uses': [use()], 'pans': [(1, 1)]}),
  ("its end's own (Tab to it): a sweep", alt('n') + LEFT + '\\t' + RIGHT * 2, {'pans': [(-1, 1)]}),
  ("the roll: on nothing, its pan (Alt+N) what Enter places", '\\n' + alt('n') + LEFT * 2 + alt('r') + '\\n' + RIGHT + '\\n', {'placePans': [-2, -2]}),
  ("a placed sound's pan: that sound's alone", '\\n\\n' + RIGHT + '\\n' + alt('n') + RIGHT, {'placePans': [0, 1]}),
  ("a setting's digits typed (its end's with it)", alt('h') + '5', {'uses': [use(shift=5, end=5)]}),
  ('Ctrl+Z undoes', '\\n\\n' + UNDO, placed()),
  ('Ctrl+Y redoes', '\\n\\n' + UNDO + REDO, placed(S0)),
  ('Ctrl+Shift+Z redoes too', '\\n\\n' + UNDO + '\\x1b[27;6;122~', placed(S0)),
  # undo and redo show what they change first: a change made in another view, switched to (the cursor where it was), then undone
  ("undo in the song, of a change in a pattern's roll: the roll shown, then undone", '\n\n' + ESC + UNDO, merge(placed(), {VIEW: 1})),
  ("redo in the song: the roll shown, then redone", '\n\n' + UNDO + ESC + REDO, merge(placed(S0), {VIEW: 1})),
  ("undo in a roll, of a change in the song: the song shown, at its use", 'n\n' + UNDO, {VIEW: 0, 'uses': [PLAIN], USE: 0}),
  ("undo in one pattern's roll, of a change in another's: that roll shown, its cursor where the change was", 'n\n' + RIGHT * 2 + '\n' + ESC + LEFT + '\n' + RIGHT + UNDO, {VIEW: 1, PATTERN: 1, CS: 2, 'patterns': [NEW, NEW]}),
  # undo kept on the card (undolog: the stash's "undo"): undone in the next run, redone in the one after
  ('undone in the next run', ('\\n\\n', UNDO), placed()),
  ('redone in the run after that', ('\\n\\n', UNDO, REDO), placed(S0)),
  ('20 changes, 20 undone', (alt('h') + RIGHT * 20, UNDO * 20), {'uses': [PLAIN]}),
  ('copied in one run, pasted in the next (kept in the stash): at the cursor, still on step 1', ('\\n\\n' + SHIFT_RIGHT + COPY + RIGHT, ESC + 'n\\n' + PASTE), {'patterns': [placed(S0)['patterns'][0], (32, 8, '', [(1, 0, 0, 0, 8, 0, 0)])]}),
  ("the brush's pan, kept for the next run (it restarted: placed with it)", ('\\n' + alt('n') + RIGHT * 2, '\\n'), {'placePans': [2]}),
  ('copied, then a change undone, then pasted: the copy (undo works in its room: the paste takes it from the clipboard again)', COPY + 'n' + UNDO + PASTE, {'uses': [PLAIN, PLAIN], 'patterns': [NEW]}),
  ('the setting focused, kept for the next run: Left changes it there', ('\\n' + alt('v'), LEFT + alt('r') + '\\n'), placed((0, 0, 0, 0, 7, 0, 0))),
  ('the command list (Sys+P): a command by name', LIST + 'loop begins\\n', {'uses': [use(marks='b')]}),
  # rhythm (plans/songs-rhythm.md): the meter, note values, triplets, zoom, uses copied at once
  ("the pattern's steps a beat (Alt+B): 3 (a meter line written)", '\\n' + alt('b') + LEFT, {'meters': [(3, 4)]}),
  ("its beats a bar (Alt+A): 3", '\\n' + alt('a') + LEFT, {'meters': [(4, 3)]}),
  ("placed past the end, at 3 steps a beat: it grows to the next beat", '\\n' + alt('b') + LEFT + alt('r') + RIGHT * 32 + '\\n', {'patterns': [(33, 8, '', [(32, 0, 0, 0, 8, 0, 0)])]}),
  ("its steps (Alt+P) a beat at a time: at 3 a beat, 3 more", '\\n' + alt('b') + LEFT + alt('p') + RIGHT, {'patterns': [(35, 8, '', [])]}),
  ("a new pattern (N): the cursor's meter, two bars", '\\n' + alt('b') + LEFT + alt('r') + ESC + 'n', {'patterns': [NEW, (24, 8, '', [])], 'meters': [(3, 4), (3, 4)]}),
  ("] the hold a note value longer (a 16th, an 8th, a dotted 8th), [ shorter: what Enter places", '\\n]]][\\n', placed((0, 0, 0, 0, 8, 0, 2))),
  ("at 3 steps a beat, ] an 8th triplet, a quarter triplet, a quarter", '\\n' + alt('b') + LEFT + alt('r') + ']]]\\n', {'patterns': [(32, 8, '', [(0, 0, 0, 0, 8, 0, 3)])]}),
  ("[ on a sound's hold: the next shorter, then none (all of it)", '\\n\\n' + alt('h') + '4' + alt('r') + '[[[[[', placed((0, 0, 0, 0, 8, 0, 0))),
  ("Shift+Enter: the beat in three, a third of it each (40 120ths of a step past steps 1 and 2), the cursor on a beat", '\\n' + RIGHT + SHIFT_ENTER, merge(placed(S0, (1, 0, 0, 0, 8, 0, 0), (2, 0, 0, 0, 8, 0, 0)), {'parts': [0, 40, 80], CS: 4})),
  ("Shift+Enter again on that beat: its sounds at that pitch made the triplet again (not added to)", '\\n' + SHIFT_ENTER + '\\x1b[D' * 4 + SHIFT_ENTER, {'parts': [0, 40, 80]}),
  ("a triplet copied and pasted a beat on: its parts kept", '\\n' + SHIFT_ENTER + '\\x1b[D' * 4 + SHIFT_RIGHT * 3 + COPY + RIGHT * 4 + PASTE, {'parts': [0, 40, 80, 0, 40, 80]}),
  ("Ctrl+Right: to the next beat", '\\n' + RIGHT + CTRL_RIGHT, {CS: 4}),
  ("- zooms the roll out (kept), + in", '\\n---+', {23: 2}),
  ("Ctrl+minus zooms it out, Ctrl+= and Ctrl+Shift+= in, as every app zooms", '\\n' + CTRL_MINUS * 3 + '\\x1b[27;5;61~\\x1b[27;6;43~', {23: 1}),
  ("Ctrl+0: as it fits", '\\n---' + '\\x1b[27;5;48~', {23: 0}),
  ("Ctrl+minus from a setting (its steps): zoomed, the setting as it was, Ctrl+1 not typed there", '\\n' + alt('p') + '\\x1b[27;5;49~' + CTRL_MINUS, {23: 1, 'patterns': [NEW]}),
  ("D on uses selected: all of them again, after them, selected", 'n' + SHIFT_LEFT + 'd', {'uses': [use(0), use(1), use(0), use(1)], USE: 3}),
  ("C on uses selected: their patterns copied (one used twice, one copy), the uses playing the copies", 'd' + SHIFT_LEFT + 'c', {'patterns': [NEW, (32, 8, "'", [])], 'uses': [use(1), use(1)]}),
]

failed = 0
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

library = os.path.join(here, '..', '..', 'library')
def withLibrary(data): # (rinc's library, as every Rinc has it: /lib/undolog.rio, songs.rio)
  os.makedirs(os.path.join(data, 'lib'), exist_ok=True)
  for name in ('undolog.rio', 'songs.rio'):
    shutil.copy(os.path.join(library, name), os.path.join(data, 'lib'))
for name, typed, want in cases:
  data = tempfile.mkdtemp(prefix='music-test-')
  withLibrary(data)
  try:
    said = ''
    for each in (typed if isinstance(typed, tuple) else (typed,)): # (a tuple: a run each, undo kept between them)
      r = subprocess.run([rinc, music, '-data', data, '-frames', '250', '-type', each], capture_output=True, text=True, timeout=60)
      said += (r.stdout + r.stderr).strip()
    got = stashed(data)
  finally:
    shutil.rmtree(data, ignore_errors=True)
  if said or got is None or any(got.get(k) != v for k, v in want.items()):
    failed += 1
    print('FAIL %s: wanted %s, got %s %s' % (name, want, {k: got.get(k) for k in want} if got else None, said))
  else:
    print('ok   %s' % name)

# a version 1 song file, opened as Files would, with its sounds: saved back as version 2, its sounds' path
# from the song's folder (../sound/t.rsound: each song an island; the playing below reads it so) (each of its
# patterns a pattern of its sounds from step 0, its step its longest sound's speed); played, its first
# use heard, and nothing after it (it stops the song), though the next has a sound too
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
def put(path, text):
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
line = '10' + '0000' + '24050' * 4 + '00000' * 28 # (speed 16, no loop: 4 notes of C4, 36, triangle, volume 5: about half a second)
put('save/sound/t.rsound', 'rinc sound 1\r\n' + (line + '\r\n') * 32) # (Windows' line breaks, as a file edited there might have: read all the same)
song = 'rinc music 1\nsounds /save/sound/t.rsound\n00 -- -- -- s\n00 01 -- -- -\n'
put('save/songs/s.rsong', song)
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/s.rsong")\nend\n')
wav = os.path.join(data, 'out.wav')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '150', '-type', ' \\x13', '-wav', wav], capture_output=True, text=True, timeout=60)
saved = open(os.path.join(data, 'save', 'songs', 's.rsong')).read()
want = ('rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 4 16\n0 0 0 0 8 0 0\npattern 4 16\n0 0 0 0 8 0 0\n'
        '0 1 1 0 8 0 0\nsong\n0 0 0 8 8 100 1 s\n1 0 0 8 8 100 1 -\n')
def loudest(start, end): # (the loudest sample, from start to end seconds)
  with wave.open(wav) as f:
    rate, n = f.getframerate(), f.getnchannels()
    f.setpos(int(start * rate)); raw = f.readframes(int((end - start) * rate))
  return max(abs(v) for v in struct.unpack('<%dh' % (len(raw) // 2), raw)) if raw else 0
heard, after = loudest(0.1, 0.4), loudest(0.8, 1.2)
ok = saved == want and heard > 1000 and after < 100
print(('ok   ' if ok else 'FAIL ') + 'a version 1 song opened with its sounds, saved as version 2, played: its first use, then stopped there%s' % ('' if ok else ': %r heard %d after %d %s' % (saved, heard, after, (r.stdout + r.stderr).strip())))
failed += not ok

# in the roll, Space plays its use from the cursor's step: from step 0 its sound's heard; from step 2 (past
# where the sound starts) it isn't
for steps, loud in ((0, True), (2, False)):
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '90', '-type', '\\n' + RIGHT * steps + ' ', '-wav', wav], capture_output=True, text=True, timeout=60)
  heard = loudest(0.0, 1.4)
  ok = (heard > 1000) == loud
  print(('ok   ' if ok else 'FAIL ') + 'the roll, Space: its use from the cursor, step %d: %s%s' % (steps, 'heard' if loud else 'not heard', '' if ok else ': %d %s' % (heard, (r.stdout + r.stderr).strip())))
  failed += not ok

# playing, the song's row scrolls with the playhead: the song above, with 4 new patterns (each 32 steps of
# 16: 120 pixels a block) after its first use, its stop mark taken off (S), played from the start. Early on the playhead's where it
# is (the row not scrolled yet: in the first block, near the left); 10 seconds on, it's kept in the
# middle of the tracks' rows (x 165: they're 294 pixels from x 18), the row moving under it. The playhead:
# the one column lit down the song's box, below its one track's blocks (y 80: its frame's columns, at its
# edges, left out)
def playhead(frames):
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  shot = os.path.join(data, 'play.ppm')
  subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', str(frames), '-type', 'nnnn\\x1b[Hs ', '-o', shot], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  row = [pixels[(80 * 320 + x) * 3:(80 * 320 + x) * 3 + 3] for x in range(10, 310)]
  back = max(set(row), key=row.count)
  return [x + 10 for x in range(len(row)) if row[x] != back]
early, middle = playhead(30), playhead(600)
ok = len(early) == 1 and early[0] < 50 and len(middle) == 1 and abs(middle[0] - 165) <= 2
print(('ok   ' if ok else 'FAIL ') + 'playing, the row scrolls under the playhead, kept in the middle%s' % ('' if ok else ': %s %s' % (early, middle)))
failed += not ok

# the song's blocks cut at its box as it scrolls (pc.clip): uses of patterns of 5 to 31 steps, so blocks
# start at many places, some just inside the box's right edge (a block's number and marks there showed
# past it); the cursor moved along, nothing drawn right of the box's frame
saved = data
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32)
pats = ''.join('pattern %d 8\n' % n for n in range(5, 32, 2))
put('save/songs/b.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\n' + pats + 'song\n' + ''.join('%d 0 0 8 8 100 1 b\n' % (i % 14) for i in range(40)))
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/b.rsong")\nend\n')
worst = 0
for n in range(0, 40, 3):
  shot = os.path.join(data, 'shot.ppm')
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-type', '\\x1b[C' * n, '-o', shot], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  at = lambda x, y: pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
  right = max(x for x in range(200, 320) if at(x, 60) == at(5, 60)) # (the box's frame: its color at its left)
  worst = max(worst, sum(1 for y in range(36, 128) for x in range(right + 1, 320) if at(x, y) != at(319, 60)))
ok = worst == 0
print(('ok   ' if ok else 'FAIL ') + 'scrolling, the blocks and their words cut at the song box%s' % ('' if ok else ': %d pixels past it' % worst))
failed += not ok
shutil.rmtree(data, ignore_errors=True)
data = saved

# at the top right, the Blob a game gives the song (Song's buffer): the sounds' notes and the song's room
# together: a new song's, Blob[15] (one pattern, one use: 8 characters); the song above with sound 1f on
# its second pattern's fourth channel, Blob[4252] (4096 for its sounds, 0 to 1f; 156 for the song: its
# tables, 60, and the speeds and loops of the 32 sounds it plays, 96: 10 characters)
def shown(args):
  shot = os.path.join(data, 'shot.ppm')
  subprocess.run([rinc, '-data', data] + args + ['-frames', '30', '-o', shot], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  bar = pixels[0:3]
  lit = [x for x in range(320) if any(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != bar for y in range(8, 18))] # (the title's line)
  if not lit: return None
  x = lit[-1] # (the text at the right: back from its end, to a gap of more than two characters')
  while any(x - d in lit for d in range(1, 14)): x -= min(d for d in range(1, 14) if x - d in lit)
  return x
put('save/songs/s.rsong', song.replace('00 01 -- -- -', '00 01 -- 1f -'))
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
wide = shown(['-app', 'caller'])
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
new = shown([os.path.join(data, 'apps', 'songs', 'songs.rio')])
ok = wide == 315 - 10 * 6 and new == 315 - 8 * 6 # (its text ends at the page's right margin, x 314: its first letter's lit from a pixel in)
print(('ok   ' if ok else 'FAIL ') + 'the Blob a game gives it, at the top right: Blob[4252] for sound 1f, Blob[15] new%s' % ('' if ok else ': %s %s' % (wide, new)))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# a pattern's own file of sounds: Ctrl+T in its roll picks it (Files, here a stand-in giving its path back),
# its sounds then placed at that file's own notes (o.rsound's sound 0 is C6, 60: placed there, no shift),
# saved with the pattern's sounds line (from the song's folder); picked again as the song's own file, the
# line goes
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32)
low = '10' + '0000' + '3c050' * 4 + '00000' * 28 # (4 notes of 60, C6)
put('save/sound/o.rsound', 'rinc sound 1\n' + (low + '\n') * 32)
put('save/songs/b.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\nsong\n0 0 0 8 8 100 1 -\n')
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/b.rsong")\nend\n')
def picking(path):
  put('apps/files/files.rio', 'pc.done("%s")\n' % path) # (Files, as it would: the file picked)
picking('/save/sound/o.rsound')
said = ''
for typed, app in (('\\n\\x14', 'caller'), ('\\n\\x13', 'songs')):
  r = subprocess.run([rinc, '-data', data, '-app', app, '-frames', '120', '-type', typed], capture_output=True, text=True, timeout=60)
  said += (r.stdout + r.stderr).strip()
saved = open(os.path.join(data, 'save', 'songs', 'b.rsong')).read()
ok = 'pattern 32 8\nsounds ../sound/o.rsound\n0 0 0 0 8 0 0\n' in saved
print(('ok   ' if ok else 'FAIL ') + "^T in the roll: the pattern's own file of sounds, placed at its notes, saved%s" % ('' if ok else ': %r %s' % (saved, said)))
failed += not ok
# a new track (T, in the song) from there: its pattern goes on with the sounds of the one it was made from,
# not the song's (2026-12-18: a new track went back to another file)
aside = data + '-track'
shutil.rmtree(aside, ignore_errors=True)
shutil.copytree(data, aside)
r = subprocess.run([rinc, '-data', aside, '-app', 'songs', '-frames', '120', '-type', '\\et\\x13'], capture_output=True, text=True, timeout=60)
track = open(os.path.join(aside, 'save', 'songs', 'b.rsong')).read()
ok = track.count('sounds ../sound/o.rsound') == 2 and 'track 2' in track
print(('ok   ' if ok else 'FAIL ') + "a new track: its pattern's sounds those of the pattern it was made from%s" % ('' if ok else ': %r %s' % (track, (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(aside, ignore_errors=True)
# Ctrl+N: a new song with no sounds file, not the last song's (2026-12-18: a new song kept another project's,
# heard in Songs, so a game's load of it failed)
shutil.copytree(data, aside)
r = subprocess.run([rinc, '-data', aside, '-app', 'songs', '-frames', '250', '-type', '\\x0e'], capture_output=True, text=True, timeout=60)
lines = open(os.path.join(aside, 'stash', 'songs', 'song')).read().split('\n')
ok = len(lines) > 1 and lines[1].strip() == 'sounds'
print(('ok   ' if ok else 'FAIL ') + "Ctrl+N: a new song, no sounds file till one's picked%s" % ('' if ok else ': %r' % lines[:3]))
failed += not ok
shutil.rmtree(aside, ignore_errors=True)
# a project's song naming another project's sounds: saved, and said that a game there can't read them
other = tempfile.mkdtemp(prefix='songs-test-')
withLibrary(other)
shutil.copytree(music, os.path.join(other, 'apps', 'songs'))
for f, text in (('projects/b/b.rsound', open(os.path.join(data, 'save', 'sound', 'o.rsound'), newline='').read()),
                ('projects/a/a.rsong', 'rinc music 2\nsounds ../b/b.rsound\nlevers 0 8 100\npattern 32 8\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n'),
                ('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /projects/a/a.rsong")\nend\n')):
  os.makedirs(os.path.dirname(os.path.join(other, f)), exist_ok=True)
  open(os.path.join(other, f), 'w', newline='').write(text)
r = subprocess.run([rinc, '-data', other, '-app', 'caller', '-frames', '90', '-type', '\\x13'], capture_output=True, text=True, timeout=60)
ok = 'its sounds are outside its project' in r.stdout + r.stderr
print(('ok   ' if ok else 'FAIL ') + "a project's song with another project's sounds: saved, and said%s" % ('' if ok else ': %r' % (r.stdout + r.stderr)))
failed += not ok
shutil.rmtree(other, ignore_errors=True)
picking('/save/sound/t.rsound')
said = ''
for typed in ('\\x14', '\\x13'):
  r = subprocess.run([rinc, '-data', data, '-app', 'songs', '-frames', '120', '-type', typed], capture_output=True, text=True, timeout=60)
  said += (r.stdout + r.stderr).strip()
saved = open(os.path.join(data, 'save', 'songs', 'b.rsong')).read()
ok = 'sounds ../sound/o.rsound' not in saved and 'pattern 32 8\n0 0 0 0 8 0 0\n' in saved
print(('ok   ' if ok else 'FAIL ') + "the song's own file picked again: the pattern's line gone%s" % ('' if ok else ': %r %s' % (saved, said)))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# from the roll to Sound and back: Ctrl+E opens Sound at the sound at the cursor (its file, at it); Up there
# raises its first note a semitone; Esc saves it and comes back to Songs, in the roll, which takes keys again
# (a sound placed a step on, the song saved)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32)
put('save/songs/b.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\nsong\n0 0 0 8 8 100 1 -\n')
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
shutil.copytree(os.path.join(here, '..', 'sound'), os.path.join(data, 'apps', 'sound'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/b.rsong")\nend\n')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '200', '-type', '\\n\\n\\x05' + '\\w' * 3 + UP + '\\w' + ESC + '\\w' * 3 + RIGHT + '\\n\\x13'], capture_output=True, text=True, timeout=60)
snd = open(os.path.join(data, 'save', 'sound', 't.rsound')).read().split('\n')[1]
saved = open(os.path.join(data, 'save', 'songs', 'b.rsong')).read()
ok = snd.startswith('10' + '0000' + '25050' + '24050') and 'pattern 32 8\n0 0 0 24 8 0 0\n1 0 0 24 8 0 0\n' in saved # (its first note C#4, from C4; placed at the cursor's C6: 24 up from the sound's own)
print(('ok   ' if ok else 'FAIL ') + "Ctrl+E in the roll: the sound edited in Sound, Esc back (saved), Songs' keys again%s" % ('' if ok else ': %r %r %s' % (snd[:20], saved, (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# Ctrl+Up typed as a keyboard types it: the arrow held down as it's typed (and Ctrl with it), as on the
# board: the track above, and no more (not the field a step too, as a held arrow alone does)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
r = subprocess.run([rinc, music, '-data', data, '-frames', '250', '-hold', 'up 30-45', '-ctrl', '50', '-type', 't' + '\\f' * 32 + CTRL_UP], capture_output=True, text=True, timeout=60)
got = stashed(data)
ok = got is not None and got.get(USE) == 0 and got.get('uses') == [PLAIN, use(1)]
print(('ok   ' if ok else 'FAIL ') + "Ctrl+Up with the arrow held (a keyboard's): the track above, nothing else%s" % ('' if ok else ': %s %s' % (got and (got.get(USE), got.get('uses')), (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# rhythm: a song with a meter and sounds started past their steps (a triplet), opened and saved: the same
# (each such sound's pan written, 0, before its part); in its roll, a sound held 16 steps (a whole note), its
# sound heard 8: drawn 16 long (its bar, then a line on to its hold's end)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32) # (4 notes of 16 ticks: 8 steps of 8)
rhythm = ('rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\nmeter 3 4\n0 0 0 0 8 0 16\n16 1 0 2 8 0 0\n'
          '17 1 0 2 8 0 0 0 40\n18 1 0 2 8 0 0 0 80\nsong\n0 0 0 8 8 100 1 -\n')
put('save/songs/r.rsong', rhythm)
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/r.rsong")\nend\n')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60', '-type', '\\x13'], capture_output=True, text=True, timeout=60)
saved = open(os.path.join(data, 'save', 'songs', 'r.rsong')).read()
ok = saved == rhythm
print(('ok   ' if ok else 'FAIL ') + "a song's meter and its sounds' parts of a step, opened and saved the same%s" % ('' if ok else ': %r %s' % (saved, (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
shot = os.path.join(data, 'shot.ppm')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-type', '\\n', '-o', shot], capture_output=True, timeout=60)
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
red = [x for x in range(320) if any(pixels[(y * 320 + x) * 3] > 200 and pixels[(y * 320 + x) * 3 + 1] < 80 and pixels[(y * 320 + x) * 3 + 2] < 120 for y in range(70, 210))] # (channel 1's color)
ok = len(red) >= 16 * 8 - 4 and red[-1] - red[0] < 16 * 8 + 4 # (8 pixels a step)
print(('ok   ' if ok else 'FAIL ') + 'a sound held longer than it sounds, drawn as long as its hold%s' % ('' if ok else ': %d columns, %s' % (len(red), red[:1] + red[-1:])))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# a held note let go: its sound loops (note 0) and has a tail (notes 1 and 2), a note a step; held 4 steps,
# it's heard round its loop while another time round and the tail fit (twice), then through its tail, as
# Rinc plays it: drawn 4 steps long, ending with its hold (its tail past it, 6, as it was let go late)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + ('080001' + '24050' * 3 + '00000' * 29 + '\n') * 32)
put('save/songs/h.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\n0 0 0 0 8 0 4\nsong\n0 0 0 8 8 100 1 -\n')
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/h.rsong")\nend\n')
shot = os.path.join(data, 'shot.ppm')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-type', '\\n', '-o', shot], capture_output=True, text=True, timeout=60)
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
red = [x for x in range(320) if any(pixels[(y * 320 + x) * 3] > 200 and pixels[(y * 320 + x) * 3 + 1] < 80 and pixels[(y * 320 + x) * 3 + 2] < 120 for y in range(70, 210))] # (channel 1's color)
ok = len(red) >= 4 * 8 - 4 and red[-1] - red[0] < 4 * 8 + 4 # (8 pixels a step)
print(('ok   ' if ok else 'FAIL ') + 'a held note let go, drawn as heard: its loop, then its tail%s' % ('' if ok else ': %d columns, %s %s' % (len(red), red[:1] + red[-1:], (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# zoomed out (-, 3 times: a pixel a step), the roll's rows shorter too (2 pixels: the sharps' stripes down a
# column inside the pattern, 2 high), so more octaves show, each C still named at the left (5 at least)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
shot = os.path.join(data, 'shot.ppm')
r = subprocess.run([rinc, music, '-data', data, '-frames', '40', '-type', '\\n---', '-o', shot], capture_output=True, text=True, timeout=60)
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
at = lambda x, y: pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
runs, y = [], 76
while y < 208: # (the column's runs of one color, from the roll's top to near its bottom)
  n = 1
  while at(36, y + n) == at(36, y): n += 1
  runs.append(n); y += n
gutter = [at(x, y) for x in range(8, 28) for y in range(76, 208)]
back = max(set(gutter), key=gutter.count)
inked = lambda y: any(at(x, y) != back for x in range(8, 28))
names = [y for y in range(76, 208) if inked(y) and not inked(y - 1)] # (the names' tops, at the left)
ok = max(set(runs), key=runs.count) == 2 and len(runs) >= 40 and len(names) >= 5
print(('ok   ' if ok else 'FAIL ') + 'zoomed out, the rows shorter too, more octaves shown, each C named%s' % ('' if ok else ': runs %s, names at %s %s' % (runs[:12], names, (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# a sound pasted before one placed already (after it, in the pattern's list) plays at its step: placed at step
# 20, copied, pasted at step 0, the use played (Space): heard at both, 20 steps of 8 apart (160 ticks: 64,000
# frames), the first sound over long before the second (it lasts 64 ticks)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
put('save/sound/t.rsound', 'rinc sound 1\n' + (line + '\n') * 32)
put('save/songs/b.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\nsong\n0 0 0 8 8 100 1 -\n')
shutil.copytree(music, os.path.join(data, 'apps', 'songs'))
put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/b.rsong")\nend\n')
wav = os.path.join(data, 'out.wav')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '240', '-type', '\\n' + RIGHT * 20 + '\\n' + COPY + '\\x1b[H' + PASTE + ' ', '-wav', wav], capture_output=True, text=True, timeout=60)
starts = []
with wave.open(wav) as f:
  raw = f.readframes(f.getnframes())
d = struct.unpack('<%dh' % (len(raw) // 2), raw)
run = 2400
for k in range(len(d) // 2):
  loud = abs(d[k * 2]) > 300
  if loud and run >= 2400: starts.append(k)
  run = 0 if loud else run + 1
ok = len(starts) == 2 and abs(starts[1] - starts[0] - 64000) <= 800
print(('ok   ' if ok else 'FAIL ') + 'a sound pasted before one placed already: heard at its step%s' % ('' if ok else ': heard at %s %s' % (starts, (r.stdout + r.stderr).strip())))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# a sound's name (Sound's, after its notes), shown where it's picked: the roll's Sound setting ("Sound 0
# kick", further right than "Sound 0") and its bars ("kick/1" where it fits, further right than "0/1"); a name
# too long for its bar, its number there, as with none (sound 2's, held a step)
def roll_shot(names):
  folder = tempfile.mkdtemp(prefix='music-test-')
  withLibrary(folder)
  try:
    for f, text in (('save/sound/t.rsound', 'rinc sound 1\n' + ''.join(line + (' ' + n if n else '') + '\n' for n in names + [''] * (32 - len(names)))),
                    ('save/songs/n.rsong', 'rinc music 2\nsounds ../sound/t.rsound\nlevers 0 8 100\npattern 32 8\n0 0 0 0 8 0 0\n16 1 2 0 8 0 1\nsong\n0 0 0 8 8 100 1 -\n'),
                    ('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("songs", "open /save/songs/n.rsong")\nend\n')):
      os.makedirs(os.path.dirname(os.path.join(folder, f)), exist_ok=True)
      open(os.path.join(folder, f), 'w', newline='').write(text)
    shutil.copytree(music, os.path.join(folder, 'apps', 'songs'))
    shot = os.path.join(folder, 'shot.ppm')
    r = subprocess.run([rinc, '-data', folder, '-app', 'caller', '-frames', '40', '-type', '\\n', '-o', shot], capture_output=True, text=True, timeout=60)
    return open(shot, 'rb').read()[-320 * 240 * 3:], (r.stdout + r.stderr).strip()
  finally:
    shutil.rmtree(folder, ignore_errors=True)
def bar_words(pixels, color): # (the bar of a channel's color: how far right the words on it go, and its rows' pixels)
  at = lambda x, y: pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
  ys = [y for y in range(60, 220) if sum(1 for x in range(320) if color(at(x, y))) > 5]
  xs = [x for x in range(320) if ys and color(at(x, ys[0]))]
  if not ys: return None, b''
  words = [x for y in ys for x in range(xs[0], xs[-1] + 1) if not color(at(x, y)) and at(x, y) != at(xs[0] - 1, y)]
  return max(words, default=0), b''.join(pixels[(y * 320 + xs[0]) * 3:(y * 320 + xs[-1] + 1) * 3] for y in ys)
def setting_end(pixels): # (the Sound setting's words, at the top: how far right, short of Channel)
  bar = pixels[(30 * 320 + 2) * 3:(30 * 320 + 2) * 3 + 3]
  return max((x for y in range(22, 34) for x in range(150) if pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != bar), default=0)
red = lambda p: p[0] > 200 and p[1] < 80 and p[2] < 120 # (channel 1's color)
orange = lambda p: p[0] > 200 and 100 < p[1] < 210 and p[2] < 80 # (channel 2's)
(plain, said1), (named, said2) = roll_shot([]), roll_shot(['kick', '', 'a_rather_long_n'])
kick, kickWas = bar_words(named, red)[0], bar_words(plain, red)[0]
longRows, longWas = bar_words(named, orange)[1], bar_words(plain, orange)[1]
ok = setting_end(named) >= setting_end(plain) + 18 and kick is not None and kickWas is not None and kick >= kickWas + 15 and longRows and longRows == longWas
print(('ok   ' if ok else 'FAIL ') + "a sound's name shown in the roll: its Sound setting, its bars where it fits%s" % ('' if ok else ': setting %d %d, bar %s %s, long name as the number: %s %s %s' % (setting_end(named), setting_end(plain), kick, kickWas, bool(longRows), longRows == longWas, said1 + said2)))
failed += not ok
# a name that fits its bar on its own but not with its channel ("snaredrum", 57 of 63 pixels; with "/1",
# 69): the number and channel, as with none ("0/1"), not the name with the channel cut off
(squeezed, said3) = roll_shot(['snaredrum'])
ok = bar_words(plain, red)[1] and bar_words(squeezed, red)[1] == bar_words(plain, red)[1]
print(('ok   ' if ok else 'FAIL ') + "a name too long for its bar with its channel: its number and channel there%s" % ('' if ok else ': ' + said3))
failed += not ok

# the roll's notes named as music names them (0 is C1, 36 C4, middle C): its top, B9 (107), the synth's
# highest, with C9 (96) named under it; it went to 96, named C8
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
shot = os.path.join(data, 'shot.ppm')
subprocess.run([rinc, '-data', data, os.path.join(music, 'songs.rio'), '-frames', '60', '-type', '\\n' + CTRL_UP * 6, '-o', shot], capture_output=True, timeout=60)
pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
ok = printed(pixels, 'C9', (0, 20, 60, 230)) and not printed(pixels, 'C10', (0, 20, 60, 230))
print(('ok   ' if ok else 'FAIL ') + 'the roll named as music names it: up to B9, C9 named')
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# the roll's piano, small, at the right of its label line: its two octaves named (C6 to B7: the cursor's,
# then > an octave up, C7 to B8), the note at the cursor lit (C6, its first white key; C#6, Up, a black
# key, shorter; above the piano's octaves, none)
data = tempfile.mkdtemp(prefix='music-test-')
withLibrary(data)
shot = os.path.join(data, 'shot.ppm')
strips = {}
for keys in ('', UP, '>'):
  subprocess.run([rinc, '-data', data, os.path.join(music, 'songs.rio'), '-frames', '40', '-type', '\\n' + keys, '-o', shot], capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  strips[keys] = ([(x, y, pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]) for y in range(70, 86) for x in range(244, 316)], printed(pixels, 'C6 to B7', (120, 70, 320, 86)), printed(pixels, 'C7 to B8', (120, 70, 320, 86)))
unlit = set(c for x, y, c in strips['>'][0])
lit = {k: [(x, y) for x, y, c in strips[k][0] if c not in unlit] for k in ('', UP)}
ok = (strips[''][1] and strips['>'][2] and lit[''] and lit[UP] and min(x for x, y in lit['']) < min(x for x, y in lit[UP])
      and max(y for x, y in lit[UP]) < max(y for x, y in lit['']))
print(('ok   ' if ok else 'FAIL ') + "the roll's piano: its octaves named, the cursor's note lit%s" % ('' if ok else ': %r %r' % ([v[1:] for v in strips.values()], lit)))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

print('%d of %d failed' % (failed, len(cases) + 21) if failed else "all %d of Songs' cases came through" % (len(cases) + 21))
sys.exit(1 if failed else 0)
