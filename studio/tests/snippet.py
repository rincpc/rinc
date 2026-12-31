"""Snippet (studio/snippet): the code a game needs to load a file of studio's, in a file of its stash
opened in Edit. For each of Cloudlamp's files (a map, a sheet with flags, a font, a song, sounds),
Snippet is called for it; its file (/stash/snippet/<name>-<ext>.rio) must be what Edit opened, and that
text is pasted into a game beside the file and run: each load must come through, a map's layers by
their enum straight into maps's calls. Then each size it gave, made a byte smaller: that load must
fail (so the sizes are just what the file needs). Sys+Q in Edit: back in the app that called Snippet.

  uv run studio/tests/snippet.py [path/to/rinc.exe]     (by default build-desktop/Release/rinc.exe)"""
import os, re, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
snippet = os.path.join(here, '..', 'snippet')
library = os.path.join(here, '..', '..', 'library')
cloudlamp = os.path.join(here, '..', '..', 'apps', 'cloudlamp')
rinc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', '..', 'build-desktop', 'Release', 'rinc.exe')
ENTER, ESC = '\\n', '\\e'

failed = count = 0
def check(name, ok, why):
  global failed, count
  count += 1
  if not ok:
    failed += 1
    print('FAILED: %s\n  %s' % (name, why))

def put(data, path, text):
  path = os.path.join(data, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='\n') as f: f.write(text)
def fresh():
  data = tempfile.mkdtemp(prefix='code-test-')
  shutil.copytree(snippet, os.path.join(data, 'apps', 'snippet'))
  shutil.copytree(os.path.join(library, '..', 'system', 'edit'), os.path.join(data, 'apps', 'edit')) # (where Snippet's code opens)
  shutil.copytree(library, os.path.join(data, 'lib')) # (rinc's library, as every Rinc has it)
  shutil.copytree(cloudlamp, os.path.join(data, 'projects', 'game'))
  os.remove(os.path.join(data, 'projects', 'game', 'cloudlamp.rio'))
  return data
def stashed(data, name):
  """Snippet's file for the game's file name ('' for none), and whether it's what Edit last opened"""
  key = name.replace('.', '-') + '.rio'
  path = os.path.join(data, 'stash', 'snippet', key)
  last = os.path.join(data, 'save', 'edit', 'last')
  opened = os.path.exists(last) and ('/stash/snippet/' + key) in open(last).read()
  return (open(path).read() if os.path.exists(path) else ''), opened
def copied(data, name, typed=''):
  """Snippet, called for the game's file name (then typed): its file's text ('' for none), as Edit opened it"""
  put(data, 'apps/caller/caller.rio', 'out: Blob[..8]\nif pc.fileRead("stash:called", out) < 0\n  _ = pc.fileWrite("stash:called", "1")\n  pc.call("snippet", "for /projects/game/%s")\nelse\n  log("back in caller")\nend\n' % name)
  shutil.rmtree(os.path.join(data, 'stash', 'caller'), ignore_errors=True)
  shutil.rmtree(os.path.join(data, 'stash', 'snippet'), ignore_errors=True)
  shutil.rmtree(os.path.join(data, 'save', 'edit'), ignore_errors=True)
  r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '40', '-type', typed], capture_output=True, text=True, timeout=60)
  text, opened = stashed(data, name)
  said = (r.stdout + r.stderr).strip()
  return (text if opened else ''), said
def runs(data, game):
  """the game (a pasted code, then its checks), run: what it said"""
  put(data, 'projects/game/game.rio', game)
  r = subprocess.run([rinc, os.path.join(data, 'projects', 'game'), '-data', data, '-frames', '1'], capture_output=True, text=True, timeout=60)
  return (r.stdout + r.stderr).strip()
def asserted(text):
  """the code, each "_ = load" in it checked: it must come through (a count: not -1)"""
  def one(m):
    call = m.group(1)
    return 'assert(%s%s, "loads")' % (call, ' >= 0' if 'imageSpriteFlags' in call else '')
  return re.sub(r'^_ = (.*)$', one, text, flags=re.M)
def smaller(text, at):
  """the code, the at'th Blob size in it a byte smaller"""
  sizes = list(re.finditer(r'Blob\[(\.\.)?(\d+)\]', text))
  m = sizes[at]
  return text[:m.start(2)] + str(int(m.group(2)) - 1) + text[m.end(2):], len(sizes)

data = fresh()
CASES = [ # the file, what's checked after the code runs (it must hold), and each Blob's own check
  ('cloudlamp.rmap', 'assert(level.sheetCount == 1 and level.count == 2 and level.at(Layer.folk, {0, 0}).x >= -1, "the map, loaded")\n'
                    'assert(level.flagsAt(Layer.ground, {0, 14}) & SOLID != 0, "its flags, by name; its layers, by the enum")'),
  ('cloudlamp.png', 'assert(cloudlamp.size.x == 64 and cloudlamp.pixels.len() == 64 * 8, "the sheet, read")\n'
                    'solid := 0\nfor i in 0..<8\n  k := cloudlampFlags[i]\n'
                    '  if k > 0 and cloudlampFlags.getInt(8 + (k - 1) * 4, 32) & SOLID != 0 do solid += 1\nend\n'
                    'assert(cloudlampFlags.len() == 12 and solid > 0 and solid < 8, "its flags: an index of 8, then the one value its 2 sprites share (4 bytes)")'),
  ('title.png', 'assert(title.cell.x == 6 and title.glyphs.len() > 0, "the font, read")'),
  ('cloudlamp.rsong', 'assert(cloudlamp.playing, "the song, playing")'),
  ('cloudlamp.rsound', 'assert(cloudlamp.sounds == 9 and cloudlamp.notesOf(8) > 0, "the sounds, read")'),
]
for name, checks in CASES:
  text, said = copied(data, name)
  check('%s: its code, a file opened in Edit' % name, text.count('\n') >= 3 and '"%s"' % name in text, '%r %s' % (text, said))
  if not text:
    continue
  loads = asserted(text) # (each load: it must come through)
  said = runs(data, loads + checks + '\nlog("came through")\n')
  check('%s: its code, pasted into a game, loads it' % name, 'came through' in said, '%s\n%s' % (said, loads))
  n = len(re.findall(r'Blob\[', text))
  for at in range(n):
    less, _ = smaller(loads, at)
    said = runs(data, less + checks + '\nlog("came through")\n')
    check('%s: Blob %d of %d, a byte smaller: no room' % (name, at + 1, n), 'came through' not in said, less)

text, said = copied(data, 'cloudlamp.rmap')
check('the map: its layers always an enum', 'Layer :: enum\n  ground\n  folk\nend\n' in text and 'GROUND ::' not in text, '%r %s' % (text, said))
check('the map: its example names its first layer', 'level.at(Layer.ground, cell)' in text, '%r %s' % (text, said))
lone = os.path.join(data, 'projects', 'game')
with open(os.path.join(lone, 'cloudlamp.rmap'), 'rb') as f: kept = f.read()
with open(os.path.join(lone, 'cloudlamp.rmap'), 'wb') as f: f.write(kept.replace(b'ground', b'grassy'))
text, said = copied(data, 'cloudlamp.rmap')
check('a map without a ground layer: its example names its own first', 'level.at(Layer.grassy, cell)' in text and 'Layer.ground' not in text, '%r %s' % (text, said))
with open(os.path.join(lone, 'cloudlamp.rmap'), 'wb') as f: f.write(kept)
text, said = copied(data, 'cloudlamp.rmap', '\\w\\sq')
check('Sys+Q in Edit: back in the app that called Snippet', 'back in caller' in said, said)

# a file's sounds named (Sound's: a space and its name after its notes): the code for it, and for a song of
# them, gives an enum of their names, in order, each its number (sound(-1, Sounds.lead)); a sound without one,
# or one Rio can't take (one of its words, a capital first, another's again), is sound and its number, with _
# after it if a sound's named that; none past the last named (the song's: of the sounds it reads)
snd = os.path.join(data, 'projects', 'game', 'cloudlamp.rsound')
with open(snd, newline='') as f: plainSounds = f.read()
names = ['kick', '', 'end', 'lead', 'kick', 'sound1', 'Bad']
lines = plainSounds.split('\n')
with open(snd, 'w', newline='') as f: f.write('\n'.join([lines[0]] + [l + (' ' + names[k - 1] if 0 < k <= len(names) else '') for k, l in enumerate(lines) if k > 0]))
enum = 'Sounds :: enum\n  kick\n  sound1_\n  sound2\n  lead\n  sound4\n  sound1\n  sound6\nend\n'
for name, checks in (('cloudlamp.rsound', 'assert(Sounds.kick.toInt() == 0 and Sounds.sound1_.toInt() == 1 and Sounds.lead.toInt() == 3 and Sounds.sound1.toInt() == 5 and Sounds.sound6.toInt() == 6, "its names, their numbers")\n'
                                       'assert(cloudlamp.soundNamed("lead") == 3 and cloudlamp.soundName(5) == "sound1" and cloudlamp.soundName(6) == "Bad", "the library\'s")\n'
                                       'cloudlamp.sound(-1, Sounds.lead)'),
                     ('cloudlamp.rsong', 'assert(Sounds.kick.toInt() == 0 and Sounds.lead.toInt() == 3 and cloudlamp.soundNamed("lead") == Sounds.lead.toInt(), "its sounds\' names, their numbers")')):
  text, said = copied(data, name)
  check('%s: its sounds named, an enum of them' % name, enum in text and 'cloudlamp.sound(-1, Sounds.kick)' in text, '%r %s' % (text, said))
  said = runs(data, asserted(text) + checks + '\nlog("came through")\n')
  check('%s: its sounds named, the code pasted into a game: by name' % name, 'came through' in said, '%s\n%s' % (said, text))
with open(snd, 'w', newline='') as f: f.write(plainSounds)
text, said = copied(data, 'cloudlamp.rsound')
check('sounds without names: no enum', text and 'enum' not in text, '%r %s' % (text, said))

# from each app, its command (Sys+P, by name): the file it opened, its code opened in Edit
for app, name, sign in (('maps', 'cloudlamp.rmap', 'level.load("cloudlamp.rmap")'), ('paint', 'cloudlamp.png', 'pc.imageSpriteFlags("cloudlamp.png", 8, 8'),
                        ('songs', 'cloudlamp.rsong', 'cloudlamp.loop("cloudlamp.rsong")'), ('sound', 'cloudlamp.rsound', 'cloudlamp.loadSounds("cloudlamp.rsound")')):
  shutil.copytree(os.path.join(here, '..', app), os.path.join(data, 'apps', app), dirs_exist_ok=True)
  put(data, 'apps/caller/caller.rio', 'out: Blob[..8]\nif pc.result(out) < 0\n  pc.call("%s", "open /projects/game/%s")\nend\n' % (app, name))
  shutil.rmtree(os.path.join(data, 'stash', 'snippet'), ignore_errors=True)
  shutil.rmtree(os.path.join(data, 'save', 'edit'), ignore_errors=True)
  r = subprocess.run([rinc, '-data', data, '-app', 'caller', '-frames', '60', '-type', '\\sp' + 'code snippet' + ENTER], capture_output=True, text=True, timeout=60)
  text, opened = stashed(data, name)
  check('%s: "Open a code snippet", from its command list: opened in Edit' % app, opened and sign in text, '%r %s' % (text, (r.stdout + r.stderr).strip()))

shutil.rmtree(data, ignore_errors=True)
print('%d of %d failed' % (failed, count) if failed else "all %d of Snippet's cases came through" % count)
sys.exit(1 if failed else 0)
