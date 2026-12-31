"""Paint's keys and a controller's buttons, each case typed (or held) into a fresh Paint, checked in the
state and the sheet it stashes (3 seconds after a change: so 250 frames).

  uv run studio/tests/paint.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)

The state's bytes (parts/files.rio, remember): color, tool, cursor x and y, calling, grid, changed,
sprite size, sprite (low, high), how many recent colors, then those. A pixel of the sheet is checked as
(x, y): its color; 'saved': the size it's saved at (the stash has it as it's saved)."""
import os, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
paint = os.path.join(here, '..', 'paint')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')

RIGHT, DOWN, LEFT, BACK_TAB = '\\x1b[C', '\\x1b[B', '\\x1b[D', '\\x1b[Z'
F = '\\f' # (a frame's wait, in rinc -type)
ALT_RIGHT, ALT_LEFT, CTRL_SHIFT_P, LIST = '\\x1b[1;3C', '\\x1b[1;3D', '\\x1b[27;6;112~', '\\sp' # (\sp: the system key with P; \w: wait for what's typed to be taken)
COLOR, TOOL, CX, CY, GRID, SPRITE = 0, 1, 2, 3, 5, 8
UNDO, REDO = '\\x1a', '\\x19'
library = os.path.join(here, '..', '..', 'library')
def withLibrary(data): # (rinc's library, as every Rinc has it: /lib/undolog.rio; and Files, with a .rramp file to pick)
  os.makedirs(os.path.join(data, 'lib'), exist_ok=True)
  shutil.copy(os.path.join(library, 'undolog.rio'), os.path.join(data, 'lib'))
  os.makedirs(os.path.join(data, 'save', 'ramp'), exist_ok=True)
  with open(os.path.join(data, 'save', 'ramp', 's.rramp'), 'w', newline='') as f:
    f.write('rinc ramp 1\nsunset: 1 2 8 9 10\nwater: 1 12 7 28 6\n')
  if not os.path.isdir(os.path.join(data, 'apps', 'files')):
    shutil.copytree(os.path.join(library, '..', 'system', 'files'), os.path.join(data, 'apps', 'files'))
    shutil.copytree(os.path.join(here, '..', 'ramps'), os.path.join(data, 'apps', 'ramps')) # (Ctrl+E's)
# Ctrl+Shift+O, Files' list (.., s.rramp): the file picked, waited for each way
OPEN_RAMP = '\\x1b[27;6;111~' + '\\f' * 8 + '\\x1b[B\\n' + '\\f' * 8
SHIFT_RIGHT, DEL, CTRL_A, CTRL_C, CTRL_X, CTRL_V = '\\x1b[1;2C', '\\x1b[3~', '\\x01', '\\x03', '\\x18', '\\x16'
ESC = '\\e'
WHOLE = '\\x1b[13;5u\\w' # (Ctrl+Enter: the part focused expanded; the sheet's, the whole picture)

cases = [ # (what, typed, wanted, and buttons held, as rinc -hold takes them)
  # [ and ] step through PICO-8's colors in their places at the right (4 a row, each of 0 to 15 over
  # its partner), not by number, which skipped rows there
  ('[ from 8: the one before it, 7 (the panel: 0 to 31 in order, 8 a row)', '[', {COLOR: 7}),
  ('[ ] ]: back to 8, then 9', '[]]', {COLOR: 9}),
  ('] 23 times from 8: 31, the panel\'s last', ']' * 23, {COLOR: 31}),
  ('] once more: on to 32', ']' * 24, {COLOR: 32}),
  ('[ from 0: round to 255', '[' * 9, {COLOR: 255}),
  # Tab moves the arrows on: the sheet's sprites, the colors, the tools, then back to the sprite
  ('the cursor, at first', RIGHT + DOWN, {CX: 1, CY: 1, COLOR: 8}),
  ('Tab: the sprites', '\\t' + RIGHT + RIGHT + LEFT, {SPRITE: 1, CX: 0}),
  ('Tab twice: the colors (16 a row: right 9, down 25)', '\\t\\t' + RIGHT + DOWN, {COLOR: 25}),
  ('Tab three times: the tools', '\\t\\t\\t' + RIGHT + RIGHT, {TOOL: 2}),
  ('Tab five times: the sprite again (sprite, sheet, colors, tools, flags)', '\\t' * 5 + RIGHT, {CX: 1}),
  ('Shift+Tab twice: the tools (once: the flags)', BACK_TAB * 2 + RIGHT, {TOOL: 1, CX: 0}),
  ('Enter: back to the sprite', '\\t\\t\\n' + RIGHT, {CX: 1, COLOR: 8}),
  # a controller, the pointer hidden: A uses the tool at the cursor, held as a mouse button is; X picks
  # up the color there (the d-pad steps once a press, then every 3 frames after 12 held)
  ('A held while the cursor moves: a stroke', '', {(0, 0): 8, (1, 0): 8, (2, 0): 0}, 'a 5-30, right 10-12'),
  # Space held as the cursor moves (pc.keyHeld): a stroke too, from where it was pressed
  ('Space held while the cursor moves: a stroke', ' ', {(0, 0): 8, (1, 0): 8, (2, 0): 8, (3, 0): 0}, 'space 0-40, right 10-12, right 25-27'),
  ('Space let go before the cursor moves: just the one pixel', ' ', {(0, 0): 8, (1, 0): 0}, 'space 0-5, right 10-12'),
  ('A held for a line: its ends where pressed and let go', 'l', {(0, 0): 8, (4, 0): 8, (5, 0): 0, (2, 1): 0},
   'a 5-40, right 10-34'), # (held: a step, then one after 15 frames, then each 4th, as btnp has it: 4 by 34)
  ('A pressed twice for a line: its ends', 'l', {(0, 0): 8, (1, 0): 8, (2, 0): 8, (3, 0): 0},
   'a 5-6, right 10-12, right 30-32, a 50-51'),
  ('X picks up the color at the cursor', '[', {COLOR: 0}, 'x 5-6'),
  ('A coming back from the colors: no drawing', '\\t\\t', {(0, 0): 0, CX: 1}, 'a 5-8, right 20-22'),
  # undo kept on the card (undolog: the stash's "undo"): undone in the next run, redone in the one after;
  # as far back as it goes (not 16 steps now); a new sheet, a log of its own
  ('undone in the next run', (' ' + RIGHT + ' ', UNDO), {(0, 0): 8, (1, 0): 0}),
  ('redone in the run after that', (' ' + RIGHT + ' ', UNDO, REDO), {(0, 0): 8, (1, 0): 8}),
  ('20 changes, 20 undone', ((' ' + RIGHT) * 7 + ' ' + DOWN + (' ' + LEFT) * 7 + ' ' + DOWN + (' ' + RIGHT) * 3 + ' ', UNDO * 20),
   {(0, 0): 0, (7, 0): 0, (0, 1): 0, (3, 2): 0}),
  ('a new sheet (Ctrl+N, unsaved: Enter): nothing of the last one to undo', (' ', '\\x0e\\w\\n', UNDO), {(0, 0): 0}),
  ('a new sheet, kept: coming back, still new', (' ', '\\x0e\\w\\n'), {(0, 0): 0}),
  ('Ctrl+N, unsaved, then Esc: kept as it was', ' \\x0e\\w\\x1b[27u', {(0, 0): 8}),
  ('Ctrl+N, nothing changed: no question, a new sheet at once (Space draws in it)', '\\x0e\\w ', {(0, 0): 8}),
  # the pencil on a pixel of its own color: an erasing stroke, of just that color (the others left);
  # Delete erases the pixel under the cursor (held, as it moves), Ctrl+A then Delete clears the sprite;
  # Shift and the arrows select, Ctrl+C copies (with nothing selected, the sprite), Ctrl+X cuts, Ctrl+V
  # pastes at the cursor (a whole sprite's copy, at its corner)
  ('the pencil on its own color: erasing it', '  ', {(0, 0): 0}),
  ('Ctrl+Z, then Ctrl+Shift+Z: redone', ' ' + 'BSx1a' + '\\x1b[27;6;122~', {(0, 0): 8}),
  ('an erasing stroke: just its color', F.join([' ', RIGHT, ' ', RIGHT, ']', ' ', '[', LEFT, LEFT]) + F * 30 + ' ', {(0, 0): 0, (1, 0): 0, (2, 0): 9}, # (8 8 9 typed, a key a frame; then Space held on the first 8, moving right)
   'space 30-90, right 45-70'),
  ('Delete: the pixel under the cursor erased', ' ' + RIGHT + ' ' + DEL, {(0, 0): 8, (1, 0): 0}),
  ('Delete held as the cursor moves: each pixel erased', ' ' + RIGHT + ' ' + RIGHT + ' ' + LEFT + LEFT + DEL, {(0, 0): 0, (1, 0): 0, (2, 0): 0},
   'delete 0-60, right 15-40'),
  ('Ctrl+A, Delete: the sprite cleared', ' ' + RIGHT + ' ' + CTRL_A + DEL, {(0, 0): 0, (1, 0): 0}),
  ('selected, copied, picked up (Ctrl+V), stamped at the cursor', ' ' + SHIFT_RIGHT + CTRL_C + DOWN + CTRL_V + ' ', {(0, 0): 8, (1, 1): 8, (2, 1): 0}),
  ('selected, cut', ' ' + RIGHT + ' ' + LEFT + SHIFT_RIGHT + CTRL_X, {(0, 0): 0, (1, 0): 0}),
  ('the sheet view: Ctrl+V pastes a whole sprite at its corner, its 0s too', ' ' + CTRL_C + ESC + RIGHT + ' ' + '\\t' + CTRL_V, {(0, 0): 8, (1, 0): 0}),
  # the brush (plans/sheets.md, step 4): Ctrl+C holds what it copied, Space stamps it (its 0s see-through),
  # again and again, each stamp undone on its own; Esc puts it down; H, V and T flip and turn it, any
  # shape; K, the brushes copied lately
  ('Ctrl+C holds it: Space stamps it, twice', ' ' + CTRL_C + RIGHT + RIGHT + ' ' + DOWN + ' ', {(0, 0): 8, (1, 0): 0, (2, 0): 8, (2, 1): 8}),
  ('a stamp undone on its own', (' ' + CTRL_C + RIGHT + ' ' + RIGHT + ' ', UNDO), {(0, 0): 8, (1, 0): 8, (2, 0): 0}),
  ("its 0s see-through: what's under them kept", ' ' + CTRL_C + ESC + RIGHT + ']' + ' ' + LEFT + CTRL_V + ' ', {(0, 0): 8, (1, 0): 9}),
  ('Esc puts it down: Space draws again', ' ' + CTRL_C + ESC + RIGHT + RIGHT + ' ', {(1, 0): 0, (2, 0): 8}),
  ('H flips the brush held, not the sprite', ' ' + SHIFT_RIGHT + CTRL_C + 'h' + DOWN + ' ', {(0, 0): 8, (1, 1): 0, (2, 1): 8}),
  ('T turns a 2x1 brush: 1x2, the cursor on the same pixel of it', RIGHT + ' ' + LEFT + SHIFT_RIGHT + CTRL_C + 't' + DOWN + ' ', {(1, 1): 8, (2, 1): 0, (1, 2): 0}),
  ('Ctrl+C keeps where it was: the brush over what it copied, the cursor where it is', ' ' + SHIFT_RIGHT + CTRL_C + ' ' + RIGHT + ' ',
   {(0, 0): 8, (1, 0): 8, (2, 0): 0, CX: 2}),
  ('K: the brush before, picked up', ' ' + RIGHT + ' ' + CTRL_C + ESC + SHIFT_RIGHT + CTRL_C + 'k' + RIGHT + '\\n' + DOWN + DOWN + ' ',
   {(2, 2): 8, (3, 2): 8}),
  # Alt and an arrow shifts the sprite that way, round; and the command list (the system key with P, or
  # Ctrl+Shift+P here) does any command by name
  ('Alt+Right: the sprite shifted right', ' ' + ALT_RIGHT, {(0, 0): 0, (1, 0): 8}),
  ('Alt+Left at the edge: round to the other', ' ' + ALT_LEFT, {(0, 0): 0, (7, 0): 8}),
  ('the list (Sys+P): a command by name', ' ' + LIST + 'shift the sprite down\\n', {(0, 0): 0, (0, 1): 8}),
  ('Ctrl+Shift+P: the list too', CTRL_SHIFT_P + '\\w' + 'grid\\n', {GRID: 0}),
  ('the list: a tool, by name', LIST + 'rectangle\\n', {TOOL: 4}),
  ('the list: the oval, by name', LIST + 'oval\\n', {TOOL: 6}),
  ('O: an oval (drawn by pc into the sprite): its outline, round, its corners and middle left', 'o ' + RIGHT * 7 + DOWN * 7 + ' ',
   {(2, 0): 8, (5, 0): 8, (0, 3): 8, (7, 4): 8, (3, 7): 8, (0, 0): 0, (7, 7): 0, (3, 3): 0}),
  ('D: a gradient, left to right, from the color picked before (1) to this one (8), through the palette\'s between (2, ...)',
   'd ' + RIGHT * 7 + ' ', {(0, 0): 1, (0, 7): 1, (7, 0): 8, (7, 7): 8, (2, 0): 2, (3, 0): 2}),
  ('R R: the rectangle filled (one tool, its icon the filled one)', 'rr ' + RIGHT * 2 + DOWN * 2 + ' ', {(1, 1): 8, (0, 0): 8, (3, 3): 0, TOOL: 4}),
  ('B: the rectangle, filled, at once', 'b ' + RIGHT * 2 + DOWN * 2 + ' ', {(1, 1): 8, (0, 0): 8, (3, 3): 0, TOOL: 4}),
  ('B, then R: its outline again', 'br ' + RIGHT * 2 + DOWN * 2 + ' ', {(1, 1): 0, (0, 0): 8, TOOL: 4}),
  ('D in an area: just the area of one color it starts in, as the bucket fills (a box, then the gradient from inside it)',
   'b ' + RIGHT * 3 + DOWN * 3 + ' d ' + RIGHT * 4 + ' ', {(0, 0): 1, (3, 3): 1, (4, 0): 0, (5, 5): 0, (7, 3): 0, (0, 4): 0}),
  ('O O: the oval filled', 'oo ' + RIGHT * 7 + DOWN * 7 + ' ', {(3, 3): 8, (1, 1): 8, (0, 0): 0, (7, 7): 0}),
  ('D D: the gradient radial, from the first point out to the second', 'dd ' + RIGHT * 7 + ' ', {(0, 0): 1, (7, 7): 8, (0, 7): 8, (2, 2): 2}),
  ('W: the words tool', 'w', {TOOL: 8}),
  ('Shift+D: the gradient by noise', 'D ' + RIGHT * 7 + ' ', {(0, 0): 1, (7, 0): 8, (3, 0): 210, (3, 1): 2, (4, 2): 210}),
  ('W: words typed, Enter: drawn into the sprite at the point', 'w ' + 'HI\\n', {(0, 0): 8, (4, 0): 8, (2, 0): 0, (2, 3): 8, (6, 0): 8, (7, 6): 8, (1, 7): 0}),
  ('W, Esc: nothing drawn', 'w ' + 'HI\\x1b', {(0, 3): 0, (6, 3): 0}),
  ('D, then undo: the sprite as it was', 'd ' + RIGHT * 7 + ' ' + UNDO, {(0, 0): 0, (7, 0): 0, (3, 3): 0}),
  # the size it's saved at: what's drawn, out to whole sprites, from the corner (one, at least)
  ('nothing drawn: one sprite', RIGHT, {'saved': (8, 8)}),
  ('drawn in the third sprite: three across', '== ', {'saved': (24, 8), (0, 0): 0}),
  ('drawn in the second row: two down', '\\t' + DOWN + '\\n ', {'saved': (8, 16)}),
  ('drawn, then erased: one sprite again', '== e ', {'saved': (8, 8)}),
  ('sprites of 16: whole ones', 'z= ', {'saved': (32, 16), 7: 16}),
  ('copied (Ctrl+C), then pasted into the next sprite in a later run: the clipboard every app shares, on the card', (' \\x03', '=\\x16 '), {'saved': (16, 8)}),
  # ramps, from a .rramp file (Ramps makes them): a row of colors under PICO-8's, and the gradient's
  ('^Shift+O: a .rramp file, through Files; >: its next ramp; D: the gradient its colors, end to end',
   OPEN_RAMP + '>d ' + RIGHT * 7 + ' ', {(0, 0): 1, (0, 7): 1, (3, 0): 7, (3, 7): 7}),
  ('the arrows into the ramp\'s row (the colors, then down past PICO-8\'s two): its colors',
   OPEN_RAMP + '>\\t\\t' + DOWN + DOWN + LEFT, {COLOR: 28}),
  ('a color from PICO-8\'s after the ramp: the gradient between the two picked again',
   OPEN_RAMP + '>\\t\\t' + RIGHT + '\\nd ' + RIGHT * 7 + ' ', {(0, 0): 8, (7, 0): 9}),
  ('the ramp kept (the stash), Paint started again: its gradient still', (OPEN_RAMP + '>', 'd ' + RIGHT * 7 + ' '), {(0, 0): 1, (3, 0): 7}),
  ('the colors picked lately: a row of their own under PICO-8\'s, the arrows down to it',
   ']' * 24 + ' x[\\t\\t' + DOWN + DOWN, {COLOR: 32}),
  ('^E: the ramps in Ramps, at the one picked (water: ] its first color, 1 to 2); Esc: back, saved, read again',
   OPEN_RAMP + '>\\x05' + '\\f' * 8 + ']\\e' + '\\f' * 8 + 'd ' + RIGHT * 7 + ' ', {(0, 0): 2, (3, 0): 7}),
  ('^E with no ramps: nothing called, said so (still Paint: D draws)', '\\x05d ' + RIGHT * 7 + ' ', {(0, 0): 1, (7, 0): 8}),
  ('Shift+D twice: the gradient not dithered, a band of each color', 'DD ' + RIGHT * 7 + ' ',
   {(0, 0): 1, (1, 0): 200, (2, 0): 200, (3, 0): 2, (4, 0): 210, (5, 0): 24, (7, 0): 8, (1, 1): 200, (4, 5): 210}),
  ('Shift+D three times: dithered by the pattern again', 'DDD ' + RIGHT * 7 + ' ', {(0, 0): 1, (7, 0): 8, (2, 0): 2, (3, 0): 2}),
  # the sheet (Tab): Delete clears the sprite picked, whole; Ctrl+X cuts it (copied, cleared), Ctrl+V pastes
  ('Delete in the sheet: the sprite picked cleared, whole', ' ' + RIGHT + ' \\t' + DEL, {(0, 0): 0, (1, 0): 0}),
  ('Delete in the sheet, then undo: as it was', ' ' + RIGHT + ' \\t' + DEL + UNDO, {(0, 0): 8, (1, 0): 8}),
  ('Ctrl+X in the sheet: cleared; the next sprite, Ctrl+V: pasted there', ' \\t' + CTRL_X + RIGHT + CTRL_V, {(0, 0): 0, 'saved': (16, 8)}),
  ("Ctrl+N, Y: a new sheet, its sprites 8 by 8 (not the last one's 16)", 'z\\x0ey', {7: 8}),
  # the whole picture (the sheet, Tab, expanded: Ctrl+Enter): the tools in the sheet's pixels, across sprites
  ('whole picture: a line across sprites', '\\t' + WHOLE + 'l ' + RIGHT * 12 + ' ', {(0, 0): 8, (7, 0): 8, (0, 1): 0, 'saved': (16, 8)}),
  ('whole picture: a fill of the whole (empty) picture, undone: its area kept as a file, read back', '\\t' + WHOLE + 'f ' + UNDO, {(0, 0): 0, 'saved': (8, 8)}),
  ('whole picture: that fill, undone, then redone (the file traded with the sheet each way)', '\\t' + WHOLE + 'f ' + UNDO + REDO, {(0, 0): 8, 'saved': (320, 240)}),
  ('whole picture: the line, undone (both sprites it was in)', '\\t' + WHOLE + 'l ' + RIGHT * 12 + ' ' + UNDO, {(0, 0): 0, (7, 0): 0, 'saved': (8, 8)}),
  ("whole picture: Ctrl+Right, a sprite's width", '\\t' + WHOLE + 'l \\x1b[1;5C ', {(0, 0): 8, (7, 0): 8, 'saved': (16, 8)}),
  ('whole picture: the fill, inside a rectangle across sprites', '\\t' + WHOLE + 'r ' + RIGHT * 11 + DOWN * 5 + ' ]f' + '\\x1b[A' * 4 + LEFT * 10 + ' ',
   {(0, 0): 8, (1, 1): 9, (7, 4): 9, (0, 5): 8, (1, 6): 0, 'saved': (16, 8)}),
  ("whole picture: the fill of an empty sheet stops at the screen's 240 rows", '\\t' + WHOLE + 'f ', {(0, 0): 8, 'saved': (320, 240)}),
  ("picture size, exact: 160x120 typed, saved that size (a pixel drawn)", ' ' + LIST + 'picture size\\n\\w' + '\\x08' * 4 + '160x120\\n', {(0, 0): 8, 'saved': (160, 120)}),
  ("picture size, exact; the whole picture's fill stops there", '\\t' + WHOLE + LIST + 'picture size\\n\\w' + '\\x08' * 4 + '160x120\\n\\wf ', {(0, 0): 8, 'saved': (160, 120)}),
  ("picture size: exact, then auto again: as drawn", ' ' + LIST + 'picture size\\n\\w' + '\\x08' * 4 + '160x120\\n\\w' + LIST + 'picture size\\n\\w' + '\\x08' * 8 + 'auto\\n', {(0, 0): 8, 'saved': (8, 8)}),
  ('whole picture: a gradient inside it, across sprites', '\\t' + WHOLE + 'r ' + RIGHT * 11 + DOWN * 5 + ' d' + LEFT * 10 + '\x1b[A' * 4 + ' ' + RIGHT * 9 + ' ',
   {(0, 0): 8, (1, 1): 1, (1, 4): 1, (0, 5): 8, (1, 6): 0, 'saved': (16, 8)}),
  ('M: the sheet seen twice as big', 'm', {'zoom': 2}),
  ('M, M, M: four times, then as it fits again', 'mmm', {'zoom': 1}),
  # zoomed as every app zooms: Ctrl+plus (Ctrl+= or Ctrl+Shift+=), Ctrl+minus, Ctrl+0 (- and + alone: the sprites')
  ('Ctrl+=, Ctrl+Shift+=: the sheet four times as big; Ctrl+minus: twice', '\\x1b[27;5;61~\\x1b[27;6;43~\\x1b[27;5;45~', {'zoom': 2}),
  ('Ctrl+0: the sheet as it fits again', 'm\\x1b[27;5;48~', {'zoom': 1}),
  ('Ctrl+minus is not minus: the sprite picked stays (and Ctrl+1 not a digit)', '=m\\x1b[27;5;45~\\x1b[27;5;49~', {'zoom': 1, SPRITE: 1}),
]

def state(typed, hold):
  data = tempfile.mkdtemp(prefix='paint-test-')
  withLibrary(data)
  try:
    for each in (typed if isinstance(typed, tuple) else (typed,)): # (a tuple: a run each, Paint's undo kept between them)
      run = [rinc, paint, '-data', data, '-frames', '250']
      if each: run += ['-type', each]
      if hold: run += ['-hold', hold]
      r = subprocess.run(run, capture_output=True, text=True, timeout=60)
      if r.returncode != 0 or r.stdout.strip() or r.stderr.strip():
        return None, (r.stdout + r.stderr).strip()
    with open(os.path.join(data, 'stash', 'paint', 'state'), 'rb') as f:
      got = dict(enumerate(f.read()))
    with open(os.path.join(data, 'stash', 'paint', 'sheet'), 'rb') as f:
      sheet = f.read()
    sw, sh = sheet[0] + sheet[1] * 256, sheet[2] + sheet[3] * 256
    got['saved'] = (sw, sh)
    zoomed = os.path.join(data, 'stash', 'paint', 'sheetZoom')
    got['zoom'] = open(zoomed, 'rb').read()[0] if os.path.exists(zoomed) else 1
    for y in range(8):
      for x in range(8):
        got[(x, y)] = sheet[4 + y * sw + x] if x < sw and y < sh else 0
    return got, ''
  except OSError as e:
    return None, str(e)
  finally:
    shutil.rmtree(data, ignore_errors=True)

def screen(typed):
  """the screen after typing, as rows of RGB bytes (a P6 PPM, 320 by 240)"""
  data = tempfile.mkdtemp(prefix='paint-test-')
  withLibrary(data)
  try:
    out = os.path.join(data, 'screen.ppm')
    subprocess.run([rinc, paint, '-data', data, '-frames', '30', '-type', typed, '-o', out], capture_output=True, timeout=60)
    with open(out, 'rb') as f:
      return f.read()[len(b'P6 320 240 255\n'):]
  finally:
    shutil.rmtree(data, ignore_errors=True)

def region(rgb, x0, y0, w, h):
  return b''.join(rgb[(y * 320 + x0) * 3:(y * 320 + x0 + w) * 3] for y in range(y0, y0 + h))

# the sheet scrolled past what's saved: the saved area's edge (a line) stays in the sheet's view, so the
# sprite being drawn (two empty ones here: 1, and 16, where the old edge landed in the sprite) looks the same either way
scrolled = '\\t' + RIGHT * 16
near = screen(' \\t' + RIGHT)
far = screen(' ' + scrolled)
draw = (29, 15, 130, 130)  # (the big sprite and its frame)
lineOk = region(near, *draw) == region(far, *draw)

# a see-through pixel is checkered within itself (two grays in one of the big sprite's pixels), so it
# can't be mistaken for a pixel painted in one of the checker's grays; each pixel the same way
fresh = screen('')
z = 16  # (an 8-pixel sprite, 128 across)
def at(x, y): return fresh[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
px = (30 + z, 16 + z)  # (pixel 1, 1: clear of the cursor's frame)
subOk = at(px[0] + 2, px[1] + 2) != at(px[0] + z // 2 + 2, px[1] + 2) and at(px[0] + 2, px[1] + 2) == at(px[0] + z + 2, px[1] + 2)

CTRL_ENTER = '\\x1b[13;5u'
plain, big, again, esc = screen(''), screen(CTRL_ENTER), screen(CTRL_ENTER + '\\w' + CTRL_ENTER), screen(CTRL_ENTER + '\\w\\e')
def pix(shot, x, y): return shot[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
expandOk = pix(big, 240, 180) != pix(plain, 240, 180) and again == plain and esc == plain
listedOk = screen(LIST + 'full screen\\n') == big # (full screen from the command list: as Ctrl+Enter)
# the brushes' kit (K) over the sprite: nothing from under it through it (the sprite's focus frame, at x 157;
# the flags' frame, just left of it): those columns the kit's empty inside's, at x 250
kit = screen(' ' + CTRL_C + ESC + 'k')
kitOk = all(pix(kit, x, y) == pix(kit, 250, y) for x in (28, 157) for y in range(100, 160, 4))
# drawing across sprites: the sheet expanded (Alt+H, Ctrl+Enter), the pencil dragged along it: a line through
# several sprites, the first's pixels and the third's both drawn (at 1 to 1: x 5 and x 20, 20 down)
def dragged():
  data = tempfile.mkdtemp(prefix='paint-test-')
  withLibrary(data)
  try:
    out = os.path.join(data, 'screen.ppm')
    clicks = ', '.join('%d,20@%d' % (4 + i * 5, 30 + i) for i in range(14))
    subprocess.run([rinc, paint, '-data', data, '-frames', '60', '-type', '\\w\\x1b[27;3;104~\\w' + CTRL_ENTER, '-click', clicks, '-o', out], capture_output=True, timeout=60)
    subprocess_plain = os.path.join(data, 'plain.ppm')
    shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
    subprocess.run([rinc, paint, '-data', data, '-frames', '60', '-type', '\\w\\x1b[27;3;104~\\w' + CTRL_ENTER, '-o', subprocess_plain], capture_output=True, timeout=60)
    return open(out, 'rb').read()[len(b'P6 320 240 255\n'):], open(subprocess_plain, 'rb').read()[len(b'P6 320 240 255\n'):]
  finally:
    shutil.rmtree(data, ignore_errors=True)
drew, undrawn = dragged()
acrossOk = pix(drew, 5, 20) != pix(undrawn, 5, 20) and pix(drew, 20, 20) != pix(undrawn, 20, 20) # (the first sprite and the third: x 20, clear of the grid's lines at each 8th)

failed = 0
if not expandOk:
  failed += 1
  print('FAIL Ctrl+Enter: the sprite the whole screen; again, or Esc, back')
else:
  print('ok   Ctrl+Enter: the sprite the whole screen; again, or Esc, back')
if not kitOk:
  failed += 1
  print('FAIL the brushes\' kit: what\'s under it shows through (a focus frame)')
else:
  print('ok   the brushes\' kit: over all, nothing under it through it')
if not listedOk:
  failed += 1
  print('FAIL the command list\'s full screen: as Ctrl+Enter')
else:
  print('ok   the command list\'s full screen: as Ctrl+Enter')
if not acrossOk:
  failed += 1
  print('FAIL the sheet expanded: the pencil draws across its sprites')
else:
  print('ok   the sheet expanded: the pencil draws across its sprites')
if not subOk:
  failed += 1
  print('FAIL a see-through pixel: checkered within itself')
else:
  print('ok   a see-through pixel: checkered within itself')
if not lineOk:
  failed += 1
  print('FAIL the saved area\'s edge, scrolled out of view: drawn into the sprite being drawn')
else:
  print('ok   the saved area\'s edge, scrolled out of view, stays out of the sprite being drawn')
for name, typed, want, *hold in cases:
  got, said = state(typed, hold[0] if hold else '')
  if got is None or any(got.get(k) != v for k, v in want.items()):
    failed += 1
    print('FAIL %s: wanted %s, got %s %s' % (name, want, {k: got.get(k) for k in want} if got else None, said))
  else:
    print('ok   %s' % name)
def shown(app, data, typed, x0): # (where the text at the top right starts, from x0 on: the first pixel not the bar's)
  shot = os.path.join(data, 'shot.ppm')
  run = [rinc, app, '-data', data, '-frames', '30', '-o', shot] + (['-type', typed] if typed else [])
  subprocess.run(run, capture_output=True, timeout=60)
  pixels = open(shot, 'rb').read()[-320 * 240 * 3:]
  bar = pixels[0:3]
  lit = [x for x in range(x0, 320) if any(pixels[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != bar for y in range(2, 10))]
  return lit[0] if lit else None
# a sheet's PNG with its notes and flags (rinc's docs/spec/apps.md#sprite-flags), opened (as Files would:
# "open /its/path"), a pixel drawn, saved: its pixels changed, its notes and flags as they were (a stranded
# one too); a sheet of 9 by 9 sprites (a size Paint doesn't draw in) saved with its size as it was. PNGs
# made here with Rinc's palette (from one Rinc wrote), read back here: pixels, notes and flags compared
import struct, zlib
def chunk(kind, body): return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
def chunks(png):
  i, out = 8, {}
  while i < len(png):
    n, kind = struct.unpack('>I4s', png[i:i + 8])
    out[kind] = out.get(kind, b'') + png[i + 8:i + 8 + n]
    i += 12 + n
  return out
palette = None
def pngFile(w, h, sprite, pixels, names, records, more=''):
  notes = ('sprite %s\n' % sprite + ''.join('flag %d %s\n' % nf for nf in names) + more).encode()
  rows = b''.join(b'\0' + bytes(pixels[y * w:(y + 1) * w]) for y in range(h))
  flags = b''.join(struct.pack('>HHB', x, y, f) for x, y, f in records)
  return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0)) + chunk(b'PLTE', palette) +
          chunk(b'tRNS', b'\0') + chunk(b'tEXt', b'Rinc\0' + notes) + (chunk(b'rnFg', flags) if flags else b'') +
          chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
def sheetOf(png): # (its size, pixels (Rinc's colors), notes and flags, as Paint saved them: rows of filter 0,
  # as Rinc writes; at 1, 2 or 4 bits, each pixel an index into the file's own palette, each Rinc's color)
  c = chunks(png)
  w, h = struct.unpack('>II', c[b'IHDR'][:8])
  depth = c[b'IHDR'][8]
  rows = zlib.decompress(c[b'IDAT'])
  rowBytes = (w * depth + 7) // 8
  own = c[b'PLTE']
  rinc = {palette[i * 3:i * 3 + 3]: i for i in range(256)} # (Rinc's colors, by their RGB)
  out = bytearray()
  for y in range(h):
    row = rows[y * (rowBytes + 1) + 1:(y + 1) * (rowBytes + 1)]
    for x in range(w):
      bit = x * depth
      i = row[bit // 8] >> (8 - depth - bit % 8) & ((1 << depth) - 1) if depth < 8 else row[x]
      out.append(i if depth == 8 else rinc.get(own[i * 3:i * 3 + 3], 0) if i else 0)
  pixels = bytes(out)
  f = c.get(b'rnFg', b'')
  return (w, h, pixels, c.get(b'tEXt', b''), [struct.unpack('>HHB', f[i:i + 5]) for i in range(0, len(f), 5)])
data = tempfile.mkdtemp(prefix='paint-test-')
withLibrary(data)
os.makedirs(os.path.join(data, 'save', 'paint'))
os.makedirs(os.path.join(data, 'apps', 'caller'))
shutil.copytree(paint, os.path.join(data, 'apps', 'paint'))
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('one: Blob[1]\n_ = pc.imageWrite("/save/paint/ref.png", {pixels = one[], size = {1, 1}})\n')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '1'], capture_output=True, timeout=60)
palette = chunks(open(os.path.join(data, 'save', 'paint', 'ref.png'), 'rb').read())[b'PLTE']
def openThen(name, typed):
  with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
    f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/%s")\nend\n' % name)
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '120', '-type', typed], capture_output=True, timeout=60)
  return sheetOf(open(os.path.join(data, 'save', 'paint', name), 'rb').read())
flags = [(0, 'solid'), (7, 'water')]
records = [(8, 0, 0x81), (3, 3, 4)]
before = pngFile(16, 8, '8x8', [5] * 128, flags, records)
open(os.path.join(data, 'save', 'paint', 'f.png'), 'wb').write(before)
after = openThen('f.png', ' \x13') # (Space draws at the cursor; Ctrl+S saves)
was = sheetOf(before)
ok = after[:2] == was[:2] and after[2] != was[2] and after[3:] == was[3:]
print(('ok   ' if ok else 'FAIL ') + "a sheet's PNG opened, drawn in, saved: its notes and flags kept%s" % ('' if ok else ': %r' % (after[3:],)))
failed += not ok
odd = pngFile(18, 9, '9x9', [6] * 162, [], [(9, 0, 1)])
open(os.path.join(data, 'save', 'paint', 'odd.png'), 'wb').write(odd)
# 32 flags: the 9th (the flags, Tab four times; the second page, Right 8 times) set on sprite 0 and saved:
# the PNG's flags in an rnF4 chunk, 32 bits a record, as a game reads them
open(os.path.join(data, 'save', 'paint', 'f9.png'), 'wb').write(pngFile(8, 8, '8x8', [5] * 64, [], []))
openThen('f9.png', '\\t\\t\\t\\t' + '\x1b[C' * 8 + ' \x13')
c = chunks(open(os.path.join(data, 'save', 'paint', 'f9.png'), 'rb').read())
ok = c.get(b'rnF4', b'') == struct.pack('>HHI', 0, 0, 0x100) and b'rnFg' not in c
print(('ok   ' if ok else 'FAIL ') + "the 9th flag set and saved: an rnF4 record, its flags 32 bits%s" % ('' if ok else ': %r' % (c.keys(),)))
failed += not ok
after = openThen('odd.png', ' \x13')
ok = after[:2] == (18, 9) and after[3] == b'Rinc\0sprite 9x9\n' and after[4] == [(9, 0, 1)]
print(('ok   ' if ok else 'FAIL ') + 'a sheet of 9 by 9 sprites saved with its sprites as they were%s' % ('' if ok else ': %r' % (after[:2] + after[3:],)))
failed += not ok
# a whole sheet (320 by 256, as big as Paint's are: read into the sheet itself, its rows spread, gathered
# to save) opened and saved: every pixel where it was, but the one drawn
whole = [1 + (x * 7 + y * 3) % 15 for y in range(256) for x in range(320)]
open(os.path.join(data, 'save', 'paint', 'whole.png'), 'wb').write(pngFile(320, 256, '8x8', whole, [], []))
after = openThen('whole.png', ' \x13')
diff = [i for i in range(320 * 256) if after[2][i] != whole[i]] if after[:2] == (320, 256) else None
ok = diff is not None and len(diff) <= 1
print(('ok   ' if ok else 'FAIL ') + 'a whole sheet (320 by 256) opened and saved: each pixel where it was%s' % ('' if ok else ': %r %r' % (after[:2], diff and diff[:5])))
failed += not ok
# a sheet opened, then Paint started again (its sheet from its stash; its notes and flags from its file,
# not its pixels: they'd land over the sheet), saved: every pixel and flag as it was
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
open(os.path.join(data, 'save', 'paint', 'again.png'), 'wb').write(pngFile(64, 16, '8x8', [1 + i % 7 for i in range(1024)], flags, records)) # (more than a row of the sheet's 320, read tight)
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/again.png")\nend\n')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60'], capture_output=True, timeout=60)
subprocess.run([rinc, '-data', data, '-app', 'paint', '-frames', '60', '-type', '\\x13'], capture_output=True, timeout=60)
after = sheetOf(open(os.path.join(data, 'save', 'paint', 'again.png'), 'rb').read())
ok = after[:2] == (64, 16) and list(after[2]) == [1 + i % 7 for i in range(1024)] and after[4] == records
print(('ok   ' if ok else 'FAIL ') + 'a sheet as the stash kept it, saved again: each pixel and flag as it was%s' % ('' if ok else ': %r %r' % (list(after[2][:16]), after[4])))
failed += not ok
# a file that isn't a picture, and one too big, opened over a sheet: refused, the sheet as it was (read
# into the sheet only once it's known to fit)
open(os.path.join(data, 'save', 'paint', 'bad.png'), 'w').write('not a picture at all, but long enough to look at\n')
open(os.path.join(data, 'save', 'paint', 'big.png'), 'wb').write(pngFile(330, 8, '8x8', [3] * (330 * 8), [], []))
for bad in ('bad.png', 'big.png'):
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  for name in ('f.png', bad):
    with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
      f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/%s")\nend\n' % name)
    subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60'], capture_output=True, timeout=60)
  kept = open(os.path.join(data, 'stash', 'paint', 'sheet'), 'rb').read()
  want = sheetOf(open(os.path.join(data, 'save', 'paint', 'f.png'), 'rb').read())
  ok = kept[:4] == bytes([16, 0, 8, 0]) and list(kept[4:4 + 128]) == list(want[2])
  print(('ok   ' if ok else 'FAIL ') + '%s opened over a sheet: refused, the sheet as it was%s' % (bad, '' if ok else ': %r' % (kept[:12],)))
  failed += not ok
# its flags, changed: each case from the same sheet (flags 1 "solid" and 8 "water"; a record at 8,0 with
# both, a stranded one at 3,3 with flag 3), saved, the file as worked out here: 1 sets flag 1 of the sprite
# picked (sprite 0: a record added); = then 1, the next sprite's flag 1 cleared (flag 8 left); Space in
# the flags' boxes (Tab to them) sets the one picked; undone, as it was; a flag named (Enter in the boxes);
# the stranded taken out, or snapped to their sprite (the commands, from the list); and set, not saved,
# then saved in the next run (kept in the stash)
LIST = '\\sp'
SAVE = '\\x13'
def withRecords(rs, names=flags): return sheetOf(pngFile(16, 8, '8x8', [5] * 128, names, rs))
flagCases = [
  ('1: flag 1 set, for the sprite picked', '1' + SAVE, withRecords(records + [(0, 0, 1)])),
  ('= then 1: the next sprite\'s flag 1 cleared', '=1' + SAVE, withRecords([(8, 0, 0x80), (3, 3, 4)])),
  ('Space in the flags\' boxes: the one picked set', '\\t' * 4 + ' ' + SAVE, withRecords(records + [(0, 0, 1)])),
  ('undone: as it was', '1\\x1a' + SAVE, sheetOf(before)),
  ('a flag named: Enter in the boxes', '\\t' * 4 + '\\nlava\\n' + SAVE, withRecords(records, [(0, 'lava'), (7, 'water')])),
  ('the stranded taken out', LIST + 'taken out\\n' + SAVE, withRecords([(8, 0, 0x81)])),
  ('the stranded snapped to their sprite', LIST + 'snapped\\n' + SAVE, withRecords([(8, 0, 0x81), (0, 0, 4)])),
]
for name, typed, want in flagCases:
  open(os.path.join(data, 'save', 'paint', 'f.png'), 'wb').write(before)
  got = openThen('f.png', typed)
  print(('ok   ' if got == want else 'FAIL ') + 'flags: ' + name + ('' if got == want else ': %r' % (got[3:],)))
  failed += got != want
open(os.path.join(data, 'save', 'paint', 'f.png'), 'wb').write(before)
# a font's notes (another program's too), kept as they were through a save; and a sheet made a font
# (the command list's Make it a font): its notes say so
fontNotes = 'font 65 68' + chr(10) + 'proportional' + chr(10) + 'gap 2' + chr(10)
open(os.path.join(data, 'save', 'paint', 'font.png'), 'wb').write(pngFile(16, 8, '8x8', [5] * 128, [], [], fontNotes))
got = openThen('font.png', ' ' + SAVE)
ok = got[3] == b'Rinc' + bytes([0]) + ('sprite 8x8' + chr(10) + fontNotes).encode()
print(('ok   ' if ok else 'FAIL ') + "a font's notes kept through a save" + ('' if ok else ': %r' % got[3]))
failed += not ok
open(os.path.join(data, 'save', 'paint', 'f.png'), 'wb').write(before)
got = openThen('f.png', LIST + 'make it a font' + '\\n' + SAVE)
ok = got[3].endswith(('font 32 126' + chr(10) + 'across 16' + chr(10) + 'proportional' + chr(10)).encode())
print(('ok   ' if ok else 'FAIL ') + 'made a font: its notes say so' + ('' if ok else ': %r' % got[3]))

# a font made fixed width (the command list's "Font: fixed width"): its notes' proportional line gone
got = openThen('f.png', LIST + 'make it a font' + '\\n' + LIST + 'fixed width' + '\\n' + SAVE)
ok = got[3].endswith(('font 32 126' + chr(10) + 'across 16' + chr(10)).encode()) and b'proportional' not in got[3]
print(('ok   ' if ok else 'FAIL ') + 'a font made fixed width: proportional left out of its notes' + ('' if ok else ': %r' % got[3]))
failed += not ok
open(os.path.join(data, 'save', 'paint', 'f.png'), 'wb').write(before) # (as it was, for the next)
# a font saved keeps its layout: 16 across of 5x11 cells, 32 characters (two rows), only its first cell
# drawn in: saved 80 wide and 22 high, not trimmed to the one cell (its characters would move)
px = [0] * (80 * 22)
px[0] = 7
open(os.path.join(data, 'save', 'paint', 'ft.png'), 'wb').write(pngFile(80, 22, '5x11', px, [], [], 'font 32 63' + chr(10) + 'across 16' + chr(10)))
got = openThen('ft.png', ' ')
ok = got[0] == 80 and got[1] == 22
print(('ok   ' if ok else 'FAIL ') + "a font saved its across's cells wide, its rows high" + ('' if ok else ': %r' % (got[:2],)))
failed += not ok
# a font's cells stepped in its characters' order (=, 16 a row), not the sheet's whole width; and no
# further than its last: = 20 times draws in character 52's cell (row 1, column 4); 40 times, its last's
open(os.path.join(data, 'save', 'paint', 'ft.png'), 'wb').write(pngFile(80, 22, '5x11', [0] * (80 * 22), [], [], 'font 32 63' + chr(10) + 'across 16' + chr(10)))
got = openThen('ft.png', '=' * 20 + ' ' + '=' * 20 + ' ')
inked = [i for i, v in enumerate(got[2]) if v]
ok = got[0] == 80 and inked == [11 * 80 + 4 * 5, 11 * 80 + 15 * 5]
print(('ok   ' if ok else 'FAIL ') + "a font's cells stepped in its characters' order, to its last" + ('' if ok else ': %r %r' % (got[:2], inked)))
failed += not ok
# the picked cell's character with its code point in hex, as Unicode tables give it: its status line,
# lit where Rinc's font prints "... '4' U+0034" (a reference printed by an app of its own, compared)
def band(shot, x0, n): # (which pixels differ from the row's ground just before the text, along the status line)
  px = open(shot, 'rb').read()[-320 * 240 * 3:]
  at = lambda x, y: px[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3]
  return [[at(x, y) != at(x0 - 3, y) for x in range(x0, x0 + n)] for y in range(2, 11)]
open(os.path.join(data, 'save', 'paint', 'ft.png'), 'wb').write(pngFile(80, 22, '5x11', [0] * (80 * 22), [], [], 'font 32 63' + chr(10) + 'across 16' + chr(10)))
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/ft.png")\nend\n')
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
shot = os.path.join(data, 'status.ppm')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60', '-type', '=' * 20, '-o', shot], capture_output=True, timeout=60)
want = "4,1 '4' U+0034" # (in the title line, after the file's name, ft.png: at 39 + 6 * 6 + 12)
ref = os.path.join(data, 'ref.rio')
with open(ref, 'w', newline='') as f: f.write('pc.cls(0)\npc.print("%s", {87, 2}, 7)\n' % want)
refShot = os.path.join(data, 'ref.ppm')
subprocess.run([rinc, ref, '-data', data, '-frames', '1', '-o', refShot], capture_output=True, timeout=60)
ok = os.path.exists(shot) and os.path.exists(refShot) and band(shot, 87, 6 * len(want) + 6) == band(refShot, 87, 6 * len(want) + 6)
print(('ok   ' if ok else 'FAIL ') + "a font's character and its code point, U+0034, in the status line")
failed += not ok
# past 127 too (Latin-1: é, 233), the character as print reads it, UTF-8
open(os.path.join(data, 'save', 'paint', 'ft.png'), 'wb').write(pngFile(80, 154, '5x11', [0] * (80 * 154), [], [], 'font 32 255' + chr(10) + 'across 16' + chr(10)))
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '400', '-type', '=' * 201, '-o', shot], capture_output=True, timeout=60)
want = "9,12 'é' U+00E9"
with open(ref, 'w', newline='', encoding='utf-8') as f: f.write('pc.cls(0)\npc.print("%s", {87, 2}, 7)\n' % want)
subprocess.run([rinc, ref, '-data', data, '-frames', '1', '-o', refShot], capture_output=True, timeout=60)
ok = os.path.exists(shot) and band(shot, 87, 6 * len(want) + 6) == band(refShot, 87, 6 * len(want) + 6)
print(('ok   ' if ok else 'FAIL ') + "a font's character past 127, U+00E9, in the status line (UTF-8)")
failed += not ok
# the font's line under the sprite, its glyph looked at again when a pixel's drawn in it (Space: not the
# whole sheet read again): a pixel drawn in the first glyph (space's), by A well after it started, shows there as that pixel (not the empty font's words)
open(os.path.join(data, 'save', 'paint', 'ft.png'), 'wb').write(pngFile(80, 22, '5x11', [0] * (80 * 22), [], [], 'font 32 63' + chr(10) + 'across 16' + chr(10) + 'proportional' + chr(10)))
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60', '-type', '\t' * 5, '-hold', 'a 30-31', '-o', shot], capture_output=True, timeout=60)
px = open(shot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(shot) else b''
lit = [(x, y) for y in range(216, 227) for x in range(320) if px and px[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != px[(y * 320 + 318) * 3:(y * 320 + 318) * 3 + 3]]
ok = lit == [(30, 216)] # (the font's line, under the flags)
print(('ok   ' if ok else 'FAIL ') + "a glyph drawn shows in the font's line (its glyph looked at again)" + ('' if ok else ': %r' % lit[:6]))
failed += not ok
# any size of sprites (the command list's "Set the sprites' size"): 6x9 typed, a pixel drawn at the cursor
# moved past the sprite's far corner (it stops at 5, 8), saved: its notes say 6x9, the pixel there; and
# the size kept in the stash across a run (set, not saved, then saved in the next run)
SIZE = LIST + "set the sprites" + '\\n\\w' + '\\x08' * 5 + '6x9\\n\\w'
open(os.path.join(data, 'save', 'paint', 'c.png'), 'wb').write(pngFile(16, 16, '8x8', [0] * 256, [], []))
got = openThen('c.png', SIZE + RIGHT * 9 + DOWN * 12 + ' ' + SAVE)
ok = got[3].startswith(b'Rinc\x00sprite 6x9\n') and got[2][8 * got[0] + 5] != 0 and got[2].count(0) == len(got[2]) - 1
print(('ok   ' if ok else 'FAIL ') + "sprites 6x9: the cursor to its far corner, saved so" + ('' if ok else ': %r %r' % (got[3], [i for i, v in enumerate(got[2]) if v])))
failed += not ok
open(os.path.join(data, 'save', 'paint', 'c.png'), 'wb').write(pngFile(16, 16, '8x8', [0] * 256, [], []))
openThen('c.png', SIZE) # (set, not saved: kept in the stash as Paint gives way)
subprocess.run([rinc, '-data', data, '-app', 'paint', '-frames', '60', '-type', SAVE], capture_output=True, timeout=60)
got = sheetOf(open(os.path.join(data, 'save', 'paint', 'c.png'), 'rb').read())
ok = got[3].startswith(b'Rinc\x00sprite 6x9\n')
print(('ok   ' if ok else 'FAIL ') + "sprites 6x9, kept in the stash, saved in the next run" + ('' if ok else ': %r' % got[3]))
failed += not ok
# a font's characters (the command list's "Set the font's characters"): 65 90 typed, saved as its notes'
# font line, the rest of its notes kept; backwards (90 65), refused, the line as it was
FONT_NOTES = 'font 32 126\nacross 2\nproportional\n'
RANGE = LIST + "set the font" + '\\n\\w' + '\\x08' * 9
for typed, want, what in (('65 90', b'font 65 90\n', '65 to 90'), ('90 65', b'font 32 126\n', 'backwards: refused')):
  open(os.path.join(data, 'save', 'paint', 'r.png'), 'wb').write(pngFile(16, 8, '8x8', [0] * 128, [], [], FONT_NOTES))
  got = openThen('r.png', RANGE + typed + '\\n\\w' + SAVE)
  ok = want in got[3] and got[3].count(b'font ') == 1 and b'proportional\n' in got[3] and b'across 2\n' in got[3]
  print(('ok   ' if ok else 'FAIL ') + "a font's characters set: " + what + ('' if ok else ': %r' % got[3]))
  failed += not ok
# each cell's character, over the sheet: a font's (with the grid, as Paint starts; zoomed in, M, so a cell
# has room for one), and not another sheet's
def shotOf(name, typed):
  with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
    f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/%s")\nend\n' % name)
  shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
  out = os.path.join(data, 'shot.ppm')
  subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60', '-type', typed, '-o', out], capture_output=True, timeout=60)
  return open(out, 'rb').read()[len(b'P6 320 240 255\n'):]
open(os.path.join(data, 'save', 'paint', 'a.png'), 'wb').write(pngFile(32, 16, '8x8', [0] * 512, [], [], 'font 64 71\nacross 4\n'))
open(os.path.join(data, 'save', 'paint', 'b.png'), 'wb').write(pngFile(32, 16, '8x8', [0] * 512, [], []))
font, plain = shotOf('a.png', 'm'), shotOf('b.png', 'm') # (M: the sheet twice as big, its cells 16 pixels, room for a character)
sheetArea = (138, 14, 128, 128) # (the sheet's view)
ok = region(font, *sheetArea) != region(plain, *sheetArea) and region(font, 0, 14, 130, 136) == region(plain, 0, 14, 130, 136) # (the big sprite the same: under the title, which names each file)
print(('ok   ' if ok else 'FAIL ') + "a font's cells: each one's character over the sheet")
failed += not ok
openThen('f.png', '1') # (set, not saved: kept in the stash as Paint gives way)
subprocess.run([rinc, '-data', data, '-app', 'paint', '-frames', '60', '-type', SAVE], capture_output=True, timeout=60)
got = sheetOf(open(os.path.join(data, 'save', 'paint', 'f.png'), 'rb').read())
ok = got == withRecords(records + [(0, 0, 1)])
print(('ok   ' if ok else 'FAIL ') + 'flags: set, then saved in the next run (kept in the stash)' + ('' if ok else ': %r' % (got[3:],)))
failed += not ok
shutil.rmtree(data, ignore_errors=True)

# at the top right, the room a game needs to read the sheet (its pixels, and a byte for each sprite's flags
# after them; while it's read, a byte more a row): a new sheet's, one sprite, Blob[..72] (10 characters);
# drawn in the third sprite, 24 by 8, Blob[..200] (11)
data = tempfile.mkdtemp(prefix='paint-test-')
withLibrary(data)
new = shown(paint, data, '', 200)
shutil.rmtree(os.path.join(data, 'stash'), ignore_errors=True)
wide = shown(paint, data, '== ', 200)
shutil.rmtree(data, ignore_errors=True)
if new == 317 - 14 * 6 and wide == 317 - 16 * 6: # ("8x8 Blob[..72]", "24x8 Blob[..200]": what it saves as, then the room)
  print('ok   the room the sheet needs, at the top right: Blob[..72] new, Blob[..200] three sprites across')
else:
  failed += 1
  print('FAIL the room the sheet needs, at the top right: %s %s' % (new, wide))
# the title line: a long name and a big sheet (128 by 96, a pixel at its far corner: "128x96 Blob[..12384]": no flags, so its rows as they come,
# from x 197), the sprite's info between them, as much as fits: nothing runs into the room's text (from x 190
# on, just its pixels, as printed alone), and the info's still there
data = tempfile.mkdtemp(prefix='paint-test-')
withLibrary(data)
os.makedirs(os.path.join(data, 'save', 'paint'), exist_ok=True)
open(os.path.join(data, 'save', 'paint', 'rinc12345678.png'), 'wb').write(pngFile(128, 96, '8x8', [0] * (128 * 96 - 1) + [8], [], []))
shutil.copytree(paint, os.path.join(data, 'apps', 'paint'))
os.makedirs(os.path.join(data, 'apps', 'caller'))
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/rinc12345678.png")\nend\n')
shot = os.path.join(data, 'title.ppm')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-o', shot], capture_output=True, timeout=60)
px = open(shot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(shot) else b''
lit = lambda x: px and any(px[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != px[(y * 320 + 318) * 3:(y * 320 + 318) * 3 + 3] for y in range(2, 11))
ref = os.path.join(data, 'titleref.rio') # (the room's text alone, where Paint puts it: its pixels, compared)
with open(ref, 'w', newline='') as f: f.write('pc.cls(0)\npc.print("128x96 Blob[..12384]", {197, 2}, 7)\n')
refShot = os.path.join(data, 'titleref.ppm')
subprocess.run([rinc, ref, '-data', data, '-frames', '1', '-o', refShot], capture_output=True, timeout=60)
rp = open(refShot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(refShot) else b''
mask = lambda b: [[b[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != b[(y * 320 + 318) * 3:(y * 320 + 318) * 3 + 3] for x in range(190, 318)] for y in range(2, 11)]
ok = bool(px) and bool(rp) and mask(px) == mask(rp) and any(lit(x) for x in range(140, 190)) # (just the room's text from x 190 on, and the info before it)
print(('ok   ' if ok else 'FAIL ') + "the title line: a long name, a big sheet, the info between fitted, not over the room's text")
failed += not ok
shutil.rmtree(data, ignore_errors=True)
# the room with flags: three sprites flagged, two the same, so two values kept (a game's index, 8 bytes, and
# 4 a value): 64x8 Blob[..528] (each kept apart, it'd be 532)
data = tempfile.mkdtemp(prefix='paint-test-')
withLibrary(data)
os.makedirs(os.path.join(data, 'save', 'paint'), exist_ok=True)
open(os.path.join(data, 'save', 'paint', 'vals.png'), 'wb').write(pngFile(64, 8, '8x8', [5] * 512, [], [(0, 0, 1), (8, 0, 1), (16, 0, 2)]))
shutil.copytree(paint, os.path.join(data, 'apps', 'paint'))
os.makedirs(os.path.join(data, 'apps', 'caller'))
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /save/paint/vals.png")\nend\n')
shot = os.path.join(data, 'title.ppm')
subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-o', shot], capture_output=True, timeout=60)
px = open(shot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(shot) else b''
ref = os.path.join(data, 'titleref.rio')
with open(ref, 'w', newline='') as f: f.write('pc.cls(0)\npc.print("64x8 Blob[..528]", {221, 2}, 7)\n')
refShot = os.path.join(data, 'titleref.ppm')
subprocess.run([rinc, ref, '-data', data, '-frames', '1', '-o', refShot], capture_output=True, timeout=60)
rp = open(refShot, 'rb').read()[-320 * 240 * 3:] if os.path.exists(refShot) else b''
near = lambda b: [row[10:] for row in mask(b)] # (from x 200: the colour's info ends before it)
ok = bool(px) and bool(rp) and near(px) == near(rp)
print(('ok   ' if ok else 'FAIL ') + "the room with flags: each different value kept once (64x8 Blob[..528])")
failed += not ok
shutil.rmtree(data, ignore_errors=True)
# Ctrl+Shift+O, ramps for a picture that has none yet: Files starts in the picture's own folder
# (2026-12-18: in /save/ramp, Ramps', wherever the picture was)
data = tempfile.mkdtemp(prefix='paint-test-')
os.makedirs(os.path.join(data, 'apps', 'files'))
with open(os.path.join(data, 'apps', 'files', 'files.rio'), 'w', newline='') as f:
  f.write('a: Blob[..96]\nn := pc.args(a)\nlog("files:", a.asString())\n')
withLibrary(data)
shutil.copytree(paint, os.path.join(data, 'apps', 'paint'))
os.makedirs(os.path.join(data, 'projects', 'p'))
with open(os.path.join(data, 'projects', 'p', 'p.png'), 'wb') as f: f.write(pngFile(16, 8, '8x8', [5] * 128, [], []))
os.makedirs(os.path.join(data, 'apps', 'caller'))
with open(os.path.join(data, 'apps', 'caller', 'caller.rio'), 'w', newline='') as f:
  f.write('out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("paint", "open /projects/p/p.png")\nend\n')
r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '120', '-type', '\\x1b[27;6;111~'], capture_output=True, text=True, timeout=60)
ok = 'files: pick /projects/p' in r.stdout
print(('ok   ' if ok else 'FAIL ') + 'ramps picked for a picture without: from its folder' + ('' if ok else ': ' + r.stdout[-200:]))
failed += not ok
shutil.rmtree(data, ignore_errors=True)
print('%d of %d failed' % (failed, len(cases) + 35) if failed else 'all %d passed' % (len(cases) + 35))
sys.exit(1 if failed else 0)
