"""Help's pages: a picture (![what](p.png), beside the page, read through help:, its own extension kept)
drawn; Rio's code colored (a block tagged rio), other code not (untagged too); a link picked by typing its
first letters (the same letter again: the next with it), Enter following it; a tutorial's page (under
tutorials/) in taller lines than another's; and the contents listing a set by its README alone.

  python tests/helppages.py path/to/rinc path/to/system work-folder"""
import os, shutil, struct, subprocess, sys, zlib

rinc, system, work = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
shutil.rmtree(work, ignore_errors=True)
os.makedirs(os.path.join(work, 'apps', 'caller'))
shutil.copytree(os.path.join(system, 'help'), os.path.join(work, 'apps', 'help'))
failed = 0
def put(path, text):
  p = os.path.join(work, path)
  os.makedirs(os.path.dirname(p), exist_ok=True)
  open(p, 'w', newline='\n', encoding='utf-8').write(text)
def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b) & 0xffffffff)
RED = bytes([255, 0, 74]) # (Rinc's 8)
def png(w, h): # (one color, Rinc's red: a palette of it alone, a bit a pixel)
  rows = b''.join(b'\0' + bytes((w + 7) // 8) for _ in range(h))
  return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 1, 3, 0, 0, 0)) + chunk(b'PLTE', RED) +
          chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
def shot(name, typed='', frames=30):
  put('apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("help", "%s")\nend\n' % name)
  shutil.rmtree(os.path.join(work, 'stash'), ignore_errors=True)
  out = os.path.join(work, 'shot.ppm')
  r = subprocess.run([rinc, '-data', work, '-app', 'caller', '-frames', str(frames), '-o', out] + (['-type', typed] if typed else []),
                     capture_output=True, text=True, timeout=60)
  data = open(out, 'rb').read()
  return (r.stdout + r.stderr).strip(), data[data.index(b'255\n') + 4:]
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok

CODE = 'step :: proc(d: Int) -> Bool\n  if d > 2 do return true # done\n  return "no" == "x"\nend\n'
put('help/pages/README.md', '# Pages\n\n- [Picture](picture.md)\n')
put('help/pages/picture.md', '# Picture\n\nOver it.\n\n![a red block](red.png)\n\nUnder it.\n')
open(os.path.join(work, 'help', 'pages', 'red.png'), 'wb').write(png(40, 20))
put('help/pages/rio.md', '# Code\n\n```rio\n' + CODE + '```\n')
put('help/pages/text.md', '# Code\n\n```\n' + CODE + '```\n')
put('help/pages/links.md', '# Links\n\n- [Alpha](a.md)\n- [Beta](b.md)\n- [Bravo](c.md)\n- [Charlie](d.md)\n')
for n, t in (('a', 'Alpha'), ('b', 'Beta'), ('c', 'Bravo'), ('d', 'Charlie')): put('help/pages/%s.md' % n, '# %s\n' % t)
para = '# Page\n\n' + 'Words, and more words, to fill a line or two of the page. ' * 12 + '\n'
put('help/tutorials/page.md', para)
put('help/pages/page.md', para)

log, rgb = shot('pages/picture')
reds = sum(1 for i in range(0, len(rgb), 3) if rgb[i:i + 3] == RED)
check(reds >= 40 * 20 - 10, 'a picture beside its page: drawn', '%d of its pixels, %s' % (reds, log))

_, rio = shot('pages/rio')
_, text = shot('pages/text')
colors = lambda rgb: len(set(rgb[i:i + 3] for i in range(12 * 960, 120 * 960, 3)))
check(colors(rio) > colors(text) + 2, "Rio's code colored (keywords, types, numbers, strings, a comment); another language's not",
      '%d colors, and %d' % (colors(rio), colors(text)))
put('help/pages/fragment.md', '# Code\n\n```rio fragment\n' + CODE + '```\n')
_, fragment = shot('pages/fragment')
check(colors(fragment) == colors(rio), 'a block tagged "rio fragment" (rio, then a word): colored as rio', '%d colors, and %d' % (colors(fragment), colors(rio)))

def landed(typed, page='pages/links'):
  shot(page, typed + '\\n', 150)
  place = open(os.path.join(work, 'stash', 'help', 'place')).read()
  last = place.strip().split('\n')[-1].split(' ', 1)
  return last[1] if len(last) > 1 else '(the contents)'
for typed, want, what in (('b', 'pages/b', 'b: the first link starting so'), ('bb', 'pages/c', 'b again: the next with it'),
                          ('br', 'pages/c', 'br: the one starting so'), ('c', 'pages/d', 'c: Charlie')):
  got = landed(typed)
  check(got == want, 'typed %s, Enter: %s' % (typed, what), got)

_, tall = shot('tutorials/page')
_, plain = shot('pages/page')
def lastText(rgb): # (the lowest row with text: a tutorial's lines taller, its text further down)
  back = rgb[(30 * 320 + 318) * 3:(30 * 320 + 318) * 3 + 3]
  return max(y for y in range(12, 228) if any(rgb[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back for x in range(4, 316)))
check(lastText(tall) > lastText(plain) + 6, "a tutorial's page: taller lines (the font whole)", '%d, and %d' % (lastText(tall), lastText(plain)))

# a button's badge (Ⓐ, pc.print's circled capital, 3 bytes of UTF-8): 2 columns, as a wide character is
# (2026-12-19: one a byte, 3), filling them as print draws it (11 pixels, and a letter's gap: 2026-12-20),
# the text after it in line
put('help/pages/badge.md', '# Badge\n\nxⒶx\n')
_, badge = shot('pages/badge')
back = badge[(30 * 320 + 318) * 3:(30 * 320 + 318) * 3 + 3]
ink = lambda x0, x1: sum(1 for y in range(28, 40) for x in range(x0, x1) if badge[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back)
X = 4 + 6 # (Help's text at 4; the badge after one letter)
check(ink(X - 1, X) == 0 and ink(X, X + 1) > 6 and ink(X + 1, X + 10) > 40 and ink(X + 10, X + 11) > 6 and ink(X + 11, X + 12) == 0 and ink(X + 12, X + 17) > 0,
      "a badge: its 2 columns, filled, the next letter after them",
      '%d, %d, %d, %d' % (ink(X, X + 1), ink(X + 1, X + 10), ink(X + 10, X + 12), ink(X + 12, X + 17)))

# rows wrap by columns, not bytes: 40 é's (2 bytes each), a space and 10 x's, 51 columns, fit one row of
# 52; and a table's columns line up past a badge (2 columns) and an é (1)
put('help/pages/wide.md', '# Wide\n\n' + 'é' * 40 + ' xxxxxxxxxx\n\n| key | does |\n|---|---|\n| Ⓐ | jump |\n| Ⓑ Ⓧ | run |\n| é | swim |\n')
_, wide = shot('pages/wide')
back = wide[(30 * 320 + 318) * 3:(30 * 320 + 318) * 3 + 3]
inked = lambda x0, x1, y0, y1: sum(1 for y in range(y0, y1) for x in range(x0, x1) if wide[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back)
check(inked(4 + 41 * 6, 4 + 51 * 6, 28, 40) > 20 and inked(4, 316, 40, 46) == 0, 'é by columns: 51 of them on one row',
      '%d, %d' % (inked(4 + 41 * 6, 4 + 51 * 6, 28, 40), inked(4, 316, 40, 46)))
def leftmost(y0, y1): return min([x for x in range(40, 120) for y in range(y0, y1) if wide[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back] or [-1])
rows = [y for y in range(46, 100) if inked(4, 120, y, y + 1) > 0]
bands = [] # (each table row's top)
for y in rows:
  if not bands or y > bands[-1][1] + 1: bands.append([y, y])
  else: bands[-1][1] = y
starts = [leftmost(b0, b1 + 1) for b0, b1 in bands]
check(len(starts) >= 3 and len(set(starts)) == 1, "a table's second column in line, past badges and an é", str(starts))

# a table whose last column would be narrow (under 24 columns: Edit's keys, 13, 2026-12-20): a list
# instead, its headings' row left out, each row's first cell on a line, the rest under it, indented
put('help/pages/narrow.md', '# Narrow\n\n| keys | does |\n|---|---|\n| arrows, Home, End, Page Up, Page Down | move |\n| Ctrl+W | close |\n')
_, narrow = shot('pages/narrow')
back = narrow[(30 * 320 + 318) * 3:(30 * 320 + 318) * 3 + 3]
nink = lambda x0, x1, y0, y1: sum(1 for y in range(y0, y1) for x in range(x0, x1) if narrow[(y * 320 + x) * 3:(y * 320 + x) * 3 + 3] != back)
lines = [y0 for y0 in range(28, 80, 9) if nink(4, 316, y0, y0 + 8) > 0]
check(len(lines) == 4 and nink(4, 15, lines[1], lines[1] + 8) == 0 and nink(16, 40, lines[1], lines[1] + 8) > 0 and
      nink(4, 10, lines[2], lines[2] + 8) > 0, 'a narrow table: a list, the rest of a row indented under its first cell',
      '%r' % [(y, nink(4, 15, y, y + 8), nink(16, 40, y, y + 8)) for y in lines])

# the contents: a set by its README's title alone (Pages), none of its texts under it: p, then p again,
# comes round to it again
got = landed('pp', '')
check(got == 'pages/README', 'the contents: a set by its title alone, its texts not listed under it', got)

# Alt+Up, a level at a time: a text deep in a set, its folder's README, the folder above's (one with
# neither passed over), then the contents
put('help/deep/README.md', '# Deep\n')
put('help/deep/set/README.md', '# Set\n')
put('help/deep/set/empty/inner/page.md', '# Page\n')
UP = '\\x1b[1;3A\\w'
for ups, want in ((1, 'deep/set/README'), (2, 'deep/README'), (3, '(the contents)')):
  shot('deep/set/empty/inner/page', UP * ups, 150)
  place = open(os.path.join(work, 'stash', 'help', 'place')).read().strip().split('\n')
  at = int(place[0]) + 1
  got = place[at].split(' ', 1)
  got = got[1] if len(got) > 1 else '(the contents)'
  check(got == want, 'Alt+Up %d times: %s' % (ups, want), got)

# find (Ctrl+F): what's typed, found from where it is and scrolled to; Enter, the next one
def topAfter(page, typed):
  shot(page, typed, 150)
  place = open(os.path.join(work, 'stash', 'help', 'place')).read().strip().split('\n')
  return int(place[int(place[0]) + 1].split(' ', 1)[0])
put('help/pages/long.md', '# Long\n\n' + ''.join('Line %d of words.\n\n' % i for i in range(60)) + 'The needle, once.\n\n' +
    ''.join('More %d.\n\n' % i for i in range(60)) + 'The needle, again.\n\n' + ''.join('End %d.\n\n' % i for i in range(30)))
first = topAfter('pages/long', '\\x06needle')
second = topAfter('pages/long', '\\x06needle\\n')
check(first > 50, 'Ctrl+F, typed: the first found, scrolled to', 'top %d' % first)
check(second > first + 50, 'Enter: the next found', 'tops %d, %d' % (first, second))

# bookmarks: Ctrl+D keeps the place (in Help's saves: kept though its stash goes, as each shot drops it);
# Ctrl+B lists them, Enter goes to one; Delete on the list takes the picked one out
shot('pages/b', '\\x04', 60)
got = landed('\\x02\\w\\t', 'pages/a')
check(got == 'pages/b', 'Ctrl+D, then (later, elsewhere) Ctrl+B, Enter: back at the place kept', got)
shot('pages/a', '\\x02\\w\\t\\x1b[3~', 60)
got = landed('\\x02\\w\\t', 'pages/a')
check(got == '*bookmarks', 'Delete on the bookmarks: taken out (none left to go to)', got)

# a search of all of Help (Ctrl+Shift+F): the texts it's in, listed; Enter on one opens it, found there
SEARCH = '\\x1b[27;6;102~needle\\n\\w'
got = landed(SEARCH + '\\t', 'pages/a')
check(got == 'pages/long', "Ctrl+Shift+F, typed, Enter: the texts with it; Enter on one: that text", got)
top = topAfter('pages/a', SEARCH + '\\t\\n')
check(top > 50, 'opened from the search: scrolled to where it is in it', 'top %d' % top)

# back: Alt+Left; Backspace and Esc don't go back (typing to a link or in a search can't by mistake), but
# Esc leaves the bookmarks or a search's results, back where it was
def current(typed, page='pages/links'):
  shot(page, typed, 150)
  place = open(os.path.join(work, 'stash', 'help', 'place')).read().strip().split('\n')
  got = place[int(place[0]) + 1].split(' ', 1)
  return got[1] if len(got) > 1 else '(the contents)'
for typed, want, what in (('a\\n\\w\\x7f\\w', 'pages/a', 'Backspace on a page: stays'),
                          ('a\\n\\w\\x1b[27u\\w', 'pages/a', 'Esc on a page: stays'),
                          ('a\\n\\w\\x1b[1;3D\\w', 'pages/links', 'Alt+Left: back'),
                          ('a\\n\\w\\x02\\w\\x1b[27u\\w', 'pages/a', 'Esc on the bookmarks: back where it was'),
                          ('a\\n\\w' + SEARCH + '\\x1b[27u\\w', 'pages/a', "Esc on a search's results: back where it was"),
                          ('a\\n\\w' + SEARCH + 'zz\\x7f\\x7f\\x7f\\w', '*search', "Backspace on a search's results (typing to a link): stays")):
  got = current(typed)
  check(got == want, what, got)
# the search's results: its words in the title bar
title = lambda rgb: rgb[0:10 * 960]
_, needle = shot('pages/a', SEARCH, 150)
_, noodle = shot('pages/a', SEARCH.replace('needle', 'noodle'), 150)
check(title(needle) != title(noodle), "a search's results: its words in the title", 'the same title bar for two searches')

# Help's own commands in the system's list (Sys+P): narrowed by what's typed, Enter runs one
got = landed('\\sp\\wbookmarks', 'pages/a')
check(got == '*bookmarks', "Sys+P: Help's commands listed (the bookmarks, picked from it)", got)

# the contents, kept in the stash, made again when help texts come or go (not only an app), in one boot
# (each desktop run is a boot of its own, which makes them again anyway): Help's contents made; Sys+Tab to
# an app that adds a help text and opens Help again; the text listed
put('apps/adder/adder.rio', 'got: Blob[..4]\nif pc.fileRead("stash:step", got) < 0\n  _ = pc.fileWrite("stash:step", "1")\n'
    'else\n  _ = pc.fileWrite("/help/zebra/README.md", "# Zebra\\n")\nend\npc.launch("help")\n')
shutil.rmtree(os.path.join(work, 'stash'), ignore_errors=True)
shutil.rmtree(os.path.join(work, 'help', 'zebra'), ignore_errors=True)
r = subprocess.run([rinc, '-data', work, '-app', 'adder', '-frames', '260', '-type', '\\w\\f\\f\\f\\f\\st\\w\\f\\f\\f\\f\\f\\fzebra\\n'],
                   capture_output=True, text=True, timeout=60)
place = open(os.path.join(work, 'stash', 'help', 'place')).read().strip().split('\n')
got = place[int(place[0]) + 1].split(' ', 1)[-1]
check(os.path.exists(os.path.join(work, 'help', 'zebra', 'README.md')) and got == 'zebra/README',
      'the contents: a help text added since (in the same boot), listed: no Sys+Shift+R', got + ' ' + (r.stdout + r.stderr).strip()[:200])
# a scroll bar at the right of a long text: its thumb at the top at the start, at the bottom at the end
_, start = shot('pages/long')
_, end = shot('pages/long', '\\x1b[F')
px = lambda rgb, y: rgb[(y * 320 + 317) * 3:(y * 320 + 317) * 3 + 3]
check(px(start, 14) != px(start, 224) and px(end, 224) == px(start, 14) and px(end, 14) == px(start, 224),
      "a long text's scroll bar: its thumb where the text shown is", '%r %r %r %r' % (px(start, 14), px(start, 224), px(end, 14), px(end, 224)))
# a table's cells in columns (2026-12-18: joined by | as they came): the last row's second cell starts
# where its column does, 10 characters in (aaaaaaaa's 8, and 2 between), nothing between it and c
put('help/tab/README.md', '# Tab\n\n| A | B |\n|---|---|\n| aaaaaaaa | b |\n| c | d |\n')
said, px = shot('tab/README')
W = 320
bg = px[(100 * W + 2) * 3:(100 * W + 2) * 3 + 3]
def lit(x, y): return px[(y * W + x) * 3:(y * W + x) * 3 + 3] != bg
rows = [y for y in range(14, 220) if any(lit(x, y) for x in range(4, 100))]
last = [y for y in rows if y > rows[-1] - 9] # (the last row's pixels: c and d)
cols = [x for x in range(4, 100) if any(lit(x, y) for y in last)]
check(cols and min(cols) < 12 and not [x for x in cols if 12 <= x < 64] and [x for x in cols if 64 <= x < 72],
      'a table in columns', 'lit at %r' % cols)
# the row cut by the area's bottom edge drawn, clipped (2026-12-18: left out, a gap there): a tutorial's
# text rows 12 high and code's 9, so they don't fill the area evenly; the code's background shows to its
# last pixel row, just over the keys' bar
put('help/tutorials/cut.md', 'Intro.\n\n```\n' + ''.join('code %d\n' % i for i in range(40)) + '```\n')
said, px = shot('tutorials/cut')
edge = (12 - 1 + 216 - 1) * W + 160
check(px[edge * 3:edge * 3 + 3] != bg, 'the row cut at the bottom, drawn clipped', 'its last pixel row the page\'s background')
print('the help pages came through' if not failed else '%d failed' % failed)
sys.exit(1 if failed else 0)
