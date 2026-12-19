"""python song.py path/to/rinc work-folder: rinc's songs library (library/songs.rio): a song of Songs' read, and
its sounds (Sound's file, read a line at a time) from the path it names, or of that name beside the song
when that path isn't there (a game's, its files together); a file that isn't a song refused, the song
as it was; the room its sounds and its tables need (a load refused and logged when it needs more, or the
file isn't there or isn't a song); version 1 songs converted (a pattern a line, its step its longest
sound's speed); version 2's levers, patterns of placements (put in step order) and uses read, written back, and
read again; each channel's notes worked out as hand-figured here (shifts, ramps, a slide's repeat, a
placement cut by the next and held a step); the uses played in turn, a loop's end going back to its
start, a stop stopping it; a sounds path from the song's folder (.. and . followed); the song on the voices from its voice on; a sound on its own (a game's
effects); the levers set as it plays; its sounds' names (Sound's: soundName, soundNamed), read from their files
when asked, none kept in their notes, heard as before."""
import os, shutil, subprocess, sys

rinc, work = os.path.abspath(sys.argv[1]), sys.argv[2]
shutil.rmtree(work, ignore_errors=True)
def put(path, text):
  path = os.path.join(work, *path.split('/'))
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, 'w', newline='') as f: f.write(text)
def sound(speed, notes, loop=(0, 0)): # (notes: pitch, wave, volume, effect each; to 32 with silence)
  line = '%02x%02x%02x' % (speed, loop[0], loop[1]) + ''.join('%02x%x%x%x' % n for n in notes)
  return line + '00000' * (32 - len(notes))
sounds = [sound(6, [(36, 0, 5, 0)] * 4), sound(3, [(42, 3, 7, 1), (43, 2, 6, 0)]), sound(9, [(24, 6, 4, 0)] * 3, (1, 3))]
put('game/notes.rsound', 'rinc sound 1\r\n' + ''.join(s + '\r\n' for s in sounds + [sound(1, [])] * (32 - len(sounds))))
put('game/loops.rsong', 'rinc music 1\nsounds /save/sound/elsewhere/notes.rsound\n00 01 -- 02 -\n00 -- -- -- b\n01 -- -- -- e\n')
put('game/stops.rsong', 'rinc music 1\r\nsounds notes.rsound\r\n00 -- -- -- -\r\n01 -- -- -- s\r\n00 -- -- -- -\r\n')
put('game/tune2.rsong', 'rinc music 2\nsounds notes.rsound\nlevers 2 6 150\npattern 8 6\n0 6 1 5 4 6 0\n0 1 1 0 8 12 0\n6 1 0 0 8 0 0\n2 6 0 -3 8 0 1\npattern 4 3\n0 0 2 0 8 0 0\nsong\n0 0 4 8 0 100 b\n1 0 0 8 8 200 2 e\n')
put('game/twice.rsong', 'rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 4 6\n0 0 0 0 8 0 0\nsong\n0 0 8 8 8 100 2 s\n')
put('game/plain.rsong', 'rinc music 1' + chr(10) + 'sounds notes.rsound' + chr(10) + '00 -- -- -- -' + chr(10) + '01 -- -- -- -' + chr(10))
put('game/songs/up.rsong', 'rinc music 2\nsounds ../notes.rsound\npattern 4 6\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n')
put('game/game.rio', r'''
import songs as s
notes: Blob[s.ALL_SOUNDS]
room: Blob[400]
tune := s.Song{notes = notes[], room = room[], voice = 4}
log("loops", tune.load("loops.rsong"), tune.uses, tune.hasSounds, tune.soundsPath.asString(), tune.needs())
log("converted", tune.patterns, tune.uses, tune.places, tune.channels, tune.patternSteps(0), tune.patternSpeed(0), tune.patternSteps(2), tune.patternSpeed(2), tune.useFlags(0), tune.useFlags(1), tune.useFlags(2), tune.roomNeeds())
log("places", tune.placeChannel(0), tune.placeSound(0), tune.placeChannel(1), tune.placeSound(1), tune.placeChannel(2), tune.placeSound(2))
log("sound 1", tune.soundSpeed(1), tune.notesOf(0), tune.notesOf(1), tune.notesOf(2), tune.soundLoop(2).first, tune.soundLoop(2).last + 1, notes[128], notes[129], notes[130], notes[131])
log("not a song", tune.readSong("rinc music 1\nsounds x\n"), tune.readSong("hello"), tune.uses)
few: Blob[2 * s.SOUND_BYTES]
room2: Blob[300]
small := s.Song{notes = few[], room = room2[]}
loaded := [3]Bool{small.load("loops.rsong"), small.load("none.rsong"), small.load("game.rio")}
log("small", loaded[0], loaded[1], loaded[2])
log("two sounds", small.loadSounds("notes.rsound"), small.sounds, small.notesOf(1), small.notesOf(2))
notes2: Blob[s.ALL_SOUNDS]
room3: Blob[200]
tune2 := s.Song{notes = notes2[], room = room3[], voice = 0}
log("v2", tune2.load("tune2.rsong"), tune2.patterns, tune2.uses, tune2.places, tune2.channels, tune2.levers().shift, tune2.levers().volume, tune2.levers().speed, tune2.roomNeeds())
log("place 2", tune2.placeStep(2), tune2.placeChannel(2), tune2.placeSound(2), tune2.placeShift(2), tune2.placeVolume(2), tune2.placeSpeed(2), tune2.placeHold(2)) # (the file's 4th: in step order, the 3rd)
log("uses", tune2.usePattern(0), tune2.useShift(0), tune2.useShiftEnd(0), tune2.useVolume(0), tune2.useVolumeEnd(0), tune2.useSpeed(0), tune2.useFlags(0), tune2.usePattern(1), tune2.useSpeed(1), tune2.useFlags(1), tune2.useTimes(0), tune2.useTimes(1))
log("lengths", (tune2.lengthOf(0) * 1000.0).toInt(), (tune2.lengthOf(1) * 1000.0).toInt())
text: Blob[..s.TEXT]
wrote := tune2.write(text)
log("written", wrote, text.asString() == "rinc music 2\nsounds notes.rsound\nlevers 2 6 150\npattern 8 6\n0 6 1 5 4 6 0\n0 1 1 0 8 12 0\n2 6 0 -3 8 0 1\n6 1 0 0 8 0 0\npattern 4 3\n0 0 2 0 8 0 0\nsong\n0 0 4 8 0 100 1 b\n1 0 0 8 8 200 2 e\n")
again: Blob[200]
tune3 := s.Song{notes = notes2[], room = again[]}
log("read back", tune3.readSong(text.asString()), tune3.places, tune3.placeShift(2), tune3.useVolumeEnd(0), tune3.levers().shift)
short: Blob[100]
tune4 := s.Song{notes = notes2[], room = short[]}
shortLoad := tune4.load("tune2.rsong") # (its log says why, then this)
log("short", shortLoad, tune4.uses)
tiny: Blob[20]
tune5 := s.Song{notes = notes2[], room = tiny[]}
log("tiny", tune3.readSong("hello"), tune3.uses, tune5.readSong(text.asString()), tune5.reason())
room6: Blob[60]
tune6 := s.Song{notes = notes2[], room = room6[], voice = 0}
fine := tune6.load("twice.rsong")
notes7: Blob[s.ALL_SOUNDS]
room7: Blob[200]
tune7 := s.Song{notes = notes7[], room = room7[]}
log("relative", tune7.load("songs/up.rsong"), tune7.hasSounds, tune7.soundsPath.asString(), tune7.notesOf(0))
tune8 := s.Song{notes = notes7[], room = room7[]}
log("relative text", tune8.readSongIn("rinc music 2\nsounds ./sub/../../notes.rsound\npattern 4 6\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n", "songs/"), tune8.hasSounds, tune8.soundsPath.asString())
notes9: Blob[2 * s.SOUND_BYTES]
room9: Blob[200]
tune9 := s.Song{notes = notes9[], room = room9[], voice = 2}
fine = tune9.load("plain.rsong") and tune9.loop() # (round and round: from its start again at its end)
one: Blob[600]
tune10 := s.Song{buffer = one[]}
log("one buffer", tune10.load("twice.rsong"), tune10.notes.len(), tune10.room.len(), tune10.notesOf(0))
log("one buffer again", tune10.load("tune2.rsong"), tune10.notes.len(), tune10.room.len(), tune10.notesOf(2), tune10.roomNeeds())
oneShort: Blob[500]
tune11 := s.Song{buffer = oneShort[]}
shortOne := tune11.load("tune2.rsong") # (its log says why: the whole Blob it needs)
log("one buffer short", shortOne)
rows9: Blob[..40]
was9 := -1
fine = tune.play(0, false)
frame := 0
rep := -1
reps: Blob[..40]
was := -1
rows: Blob[..40]
update* :: proc()
  tune.tick() # (where it's playing: Rinc plays it, one song at a time; tick just tells)
  tune9.tick()
  tune6.tick()
  if tune9.playing and tune9.playUse != was9
    was9 = tune9.playUse
    fine = rows9.print(was9, " ")
  end
  if tune.playing and tune.playUse != was
    was = tune.playUse
    fine = rows.print(was, " ")
  end
  if tune6.playing and tune6.playRep != rep
    rep = tune6.playRep
    fine = reps.print(rep, " ")
  end
  frame += 1
  if frame == 2
    log("voices", pc.soundPlaying(3), pc.soundPlaying(4), pc.soundPlaying(5), pc.soundPlaying(6), pc.soundPlaying(7))
  end
  if frame == 80
    log("loops played", rows.asString())
    tune.stop()
    fine = tune9.loop() # (round and round: from its start again at its end)
  end
  if frame == 160
    log("plain looped", rows9.asString())
    tune9.stop()
    log("plain stopped", tune9.playing, tune9.looping)
    fine = tune.load("stops.rsong") and tune.play(0, false)
    rows.clear()
    was = -1
  end
  if frame == 240
    log("stops played", rows.asString(), tune.playing)
    tune.sound(1, 1)
  end
  if frame == 241
    log("a sound", pc.soundPlaying(1))
  end
  if frame == 243
    fine = tune2.play(0, false)
  end
  if frame == 244
    log("v2 voices", pc.soundPlaying(0), pc.soundPlaying(1), pc.soundPlaying(6))
    tune2.setShift(3)
    tune2.setVolume(4)
    log("levers", tune2.levers().shift, tune2.levers().volume)
  end
  if frame == 246
    tune2.stop()
    fine = tune6.play(0, false)
  end
  if frame == 290
    log("reps", reps.asString(), tune6.playing)
  end
  if frame == 292 # (read and started in one: loop(path))
    looped := tune9.loop("stops.rsong")
    log("loop a path", looped, tune9.playing, tune9.looping, tune9.uses)
  end
end
''')
r = subprocess.run([rinc, os.path.join(work, 'game') + '/', '-data', os.path.join(work, 'data'), '-frames', '300'], capture_output=True, text=True, timeout=60)
out = (r.stdout + r.stderr).replace('\r', '')
lines = out.split('\n')
want = [
  'loops true 3 true notes.rsound 384', # (its sounds: not at the path it names, but beside it; sounds 0 to 2 its patterns')
  'converted 3 3 5 4 4 6 2 3 0 1 2 105', # (version 1: a pattern a line, its step its longest sound's speed)
  'places 0 0 1 1 3 2',
  'sound 1 3 4 2 3 1 3 42 3 7 1',
  'not a song false false 3',
  'loops.rsong: its sounds need notes Blob[384] (has 256)', # (the log says why, room too small)
  'none.rsong: no such file',
  "game.rio: not a song of Songs'",
  'small false false false',
  'two sounds true 2 2 0',             # (as many as its room has: the first two)
  'v2 true 2 2 5 7 2 6 150 88',       # (version 2: levers, a pattern's placements, the song's uses)
  'place 2 2 6 0 -3 8 0 1',
  'uses 0 0 4 8 0 100 1 1 200 2 1 2', # (a use's times: none written, once),
  'lengths 266 33',                    # (8 steps of 6 at 150%; 4 of 3 at 200% of 150%)
  'written true true',
  'read back true 5 -3 0 2',
  'short true 2',
  'tiny false 2 false it needs room Blob[79] at least (has 20)', # (the song as it was, when its tables don't fit)
  'voices 0 1 1 0 1',              # (pattern 0: channels 0, 1 and 3 on voices 4, 5 and 7)
  'stops played 0 1  false',
  'plain stopped false false',         # (loop: round again, until stop)
  'a sound 1',
  'v2 voices 0 1 1',
  'levers 3 4',
  'reps 0 1  false',                  # (played twice over, then its stop mark)
  'loop a path true true true 3',      # (stops.rsong read, and played round)
  'relative true true notes.rsound 4',   # (a path from the song's folder: songs/../notes.rsound)
  'relative text true true notes.rsound',
  'one buffer true 128 472 4',          # (one Blob for both: sound 0's notes, then the room)
  'one buffer again true 384 216 3 88', # (a song with more sounds: split again, sounds 1 and 2 read too)
  'one buffer short true']
bad = [w for w in want if w not in lines]
loops = [l for l in lines if l.startswith('loops played ')]
if not loops or not loops[0].split()[2:7] == ['0', '1', '2', '1', '2']:
  bad.append('loops played 0 1 2 1 2 (on round its loop)')
plain = [l for l in lines if l.startswith('plain looped ')]
if not plain or not plain[0].split()[2:6] == ['0', '1', '0', '1']:
  bad.append('plain looped 0 1 0 1 (loop: from its start again at its end)')

# played by Rinc (pc.songPlay), each placement at its own speed from its step, a tick exact: sounds of
# speeds 6 and 3 under steps of 100 (a common unit of 2 ticks, when each channel's notes were written
# out: 3 KB of room; now the tables, 53 bytes), heard (rinc -wav) starting at 0, 0.833, 1.667 and 2.5 s
put('timing/notes.rsound', open(os.path.join(work, 'game', 'notes.rsound'), newline='').read())
put('timing/timing.rsong', 'rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 4 100\n0 0 0 0 8 0 0\n1 1 1 0 8 0 0\n2 0 0 0 8 0 0\n3 0 1 0 8 0 0\nsong\n0 0 0 8 8 100 1 s\n')
put('timing/timing.rio', 'import songs as s\nbuffer: Blob[400]\nt := s.Song{buffer = buffer[]}\nlog("timing", t.load("timing.rsong"), t.roomNeeds())\nfine := t.play(0, false)\n')
wav = os.path.join(work, 'timing.wav')
r = subprocess.run([rinc, os.path.join(work, 'timing') + '/', '-data', os.path.join(work, 'data'), '-frames', '200', '-wav', wav], capture_output=True, text=True, timeout=60)
said = (r.stdout + r.stderr).replace('\r', '')
import wave, struct
starts = []
if os.path.exists(wav):
  w = wave.open(wav); n = w.getnframes(); d = struct.unpack('<%dh' % (n * 2), w.readframes(n))
  quiet = 2400 # (frames of quiet before a start: 50 ms)
  run = quiet
  for f in range(n):
    loud = abs(d[f * 2]) > 300
    if loud and run >= quiet: starts.append(f)
    run = 0 if loud else run + 1
step = 48000 * 100 // 120 # (a step: 100 ticks, 40,000 frames)
near = len(starts) == 4 and all(abs(starts[k] - starts[0] - k * step) <= 600 for k in range(4)) # (a tick: 400 frames, and the attack's rise)
if 'timing true 59' not in said or not near:
  bad.append('timing: room 59, starts a step (40,000 frames) apart: %r %r' % (said.strip(), starts))

# a held note let go (pc.songPlay's hold): a sound with a loop (note 0, quiet, 12 ticks) and a tail after it
# (notes 1 and 2, loud, 24 ticks), held 6 steps of 12 ticks (0.6 s): round its loop while another time round
# and the tail fit in the hold (till 0.4 s), then on past the loop's end, its tail heard (0.4 to 0.6 s), ending
# with its hold, inside it, then nothing (let go only as the hold was up, its tail rang on to 0.8 s); played
# again at 1 s and stopped at 1.33 s: hushed.
# Then the same sound as a game's (Song.sound, at 1.67 s), let go at 2 s (pc.soundLoop(v, 0, 0)): its tail
put('release/notes.rsound', 'rinc sound 1\n' + sound(12, [(36, 0, 3, 0), (48, 0, 7, 0), (48, 0, 7, 0)], (0, 1)) + '\n' + (sound(1, []) + '\n') * 31)
put('release/held.rsong', 'rinc music 2\nsounds notes.rsound\nlevers 0 8 100\npattern 8 12\n0 0 0 0 8 0 6\nsong\n0 0 0 8 8 100 1 s\n')
put('release/release.rio', 'import songs as s\nbuffer: Blob[400]\nt := s.Song{buffer = buffer[]}\nfine := t.load("held.rsong") and t.play(0, false)\nframe := 0\n'
    'update* :: proc()\n  frame += 1\n  if frame == 60 do fine = t.play(0, false)\n  if frame == 80 do t.stop()\n  if frame == 100 do t.sound(0, 0)\n  if frame == 120 do pc.soundLoop(0, 0, 0)\nend\n')
wav = os.path.join(work, 'release.wav')
r = subprocess.run([rinc, os.path.join(work, 'release') + '/', '-data', os.path.join(work, 'data'), '-frames', '140', '-wav', wav], capture_output=True, text=True, timeout=60)
def loudest(start, end):
  if not os.path.exists(wav): return -1
  w = wave.open(wav); w.setpos(int(start * 48000)); raw = w.readframes(int((end - start) * 48000))
  return max(abs(v) for v in struct.unpack('<%dh' % (len(raw) // 2), raw))
held, tail, after, again, hushed = loudest(0.05, 0.35), loudest(0.42, 0.58), loudest(0.67, 0.95), loudest(1.05, 1.25), loudest(1.42, 1.5)
effect, effectTail = loudest(1.7, 1.95), loudest(2.08, 2.25) # (a game's sound round its loop, let go: its tail too)
if not (1000 < held < 6000 and tail > 8000 and after < 100 and again > 1000 and hushed < 100 and 1000 < effect < 6000 and effectTail > 8000):
  bad.append('a held note let go: its loop, then its tail, then quiet; stopped, hushed; a sound let go: %d %d %d %d %d %d %d %r' % (held, tail, after, again, hushed, effect, effectTail, (r.stdout + r.stderr).strip()))
# Song is a class: an app gives and reads its fields marked * (a literal of them, the rest at zero: nothing
# loaded), and names no other (a compile error)
put('fields/fields.rio', 'import songs as s\nbuffer: Blob[2000]\nt := s.Song{buffer = buffer[], voice = 2, voices = 3}\nz: s.Song\n'
    'log("fields", t.voice, t.voices, t.uses, t.playing, t.levers().volume, z.uses, z.hasSounds, z.notesOf(0), z.play(0, false))\n'
    'fine := t.load("tune2.rsong")\nlog("loaded", t.uses, t.levers().shift, t.levers().volume, t.levers().speed, t.soundLoop(2).first, t.soundLoop(2).last + 1)\n')
put('fields/tune2.rsong', open(os.path.join(work, 'game', 'tune2.rsong'), newline='').read())
put('fields/notes.rsound', open(os.path.join(work, 'game', 'notes.rsound'), newline='').read())
r = subprocess.run([rinc, os.path.join(work, 'fields') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
said = (r.stdout + r.stderr).replace('\r', '')
if 'fields 2 3 0 false 0 0 false 0 false' not in said or 'loaded 2 2 6 150 1 3' not in said:
  bad.append('a Song given its fields marked *, and a zeroed one: %r' % said)
# a song whose sounds file can't be read (a project's song naming another project's sounds): load false,
# and the reason said, not left empty (2026-12-18: a game's song silent, nothing saying why)
put('nosounds/nosounds.rio', 'import songs as s\nbuffer: Blob[4000]\nt := s.Song{buffer = buffer[], voice = 1}\n'
    'log("load", t.load("lost.rsong"), t.reason())\n')
put('nosounds/lost.rsong', open(os.path.join(work, 'game', 'tune2.rsong'), newline='').read().replace('sounds notes.rsound', 'sounds ../elsewhere/notes.rsound'))
r = subprocess.run([rinc, os.path.join(work, 'nosounds') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
said = (r.stdout + r.stderr).replace('\r', '')
if ' false its sounds file, not read' not in said:
  bad.append('a song whose sounds file can\'t be read: false, and why: %r' % said)
# its sounds' names (Sound's: a space and the name after a sound's notes, and its smoothing if it has it), read
# from the file as they're asked for (in any order: on from the line read last, or from the top again), none
# kept in their notes (their effect bytes as the file has them, high bits clear: free for effects to come),
# each as Sound gave it (15 characters at most, to its first that can't be in a name); found by name; a song's
# sounds (those it reads: the song's file's, then a pattern's own file's after them) named too; a sound not
# read, none; the file changed after it's read, the names as it says now. Played, a named sound is heard just
# as it is without its name
named = [sound(6, [(36, 0, 5, 3)] * 2) + ' kick', sound(3, [(42, 3, 7, 1)]) + '01 lead_2', sound(4, [(24, 6, 4, 0)]),
         sound(4, [(24, 6, 4, 7)] * 32) + ' abcdefghijklmnopq', sound(4, [(24, 6, 4, 0)]) + ' hi-hat', sound(4, [(75, 0, 4, 0), (80, 0, 4, 0)])]
put('names/named.rsound', 'rinc sound 1\r\n' + ''.join(l + '\r\n' for l in named + [sound(1, [])] * (32 - len(named))))
put('names/other.rsound', 'rinc sound 1\n' + sound(6, [(36, 0, 5, 0)]) + ' bell\n' + (sound(1, []) + '\n') * 31)
put('names/two.rsong', 'rinc music 2\nsounds named.rsound\nlevers 0 8 100\npattern 4 6\n0 0 1 0 8 0 0\npattern 4 6\nsounds other.rsound\n0 0 0 0 8 0 0\nsong\n0 0 0 8 8 100 1 -\n1 0 0 8 8 100 1 -\n')
put('names/names.rio', '''import songs as s
notes: Blob[s.ALL_SOUNDS]
sfx := s.Song{notes = notes[]}
fine := sfx.loadSounds("named.rsound")
log("names", sfx.soundName(0), sfx.soundName(1), sfx.soundName(2).len(), sfx.soundName(3), sfx.soundName(4), sfx.soundName(40).len(), sfx.soundName(-1).len())
log("named", sfx.soundNamed("kick"), sfx.soundNamed("lead_2"), sfx.soundNamed("hi"), sfx.soundNamed("abcdefghijklmno"), sfx.soundNamed("nothing"), sfx.soundNamed(""))
log("effects", notes[3], notes[7], notes[128 + 3], notes[3 * 128 + 31 * 4 + 3], notes[2 * 128 + 3], notes[4 * 128 + 3])
log("top", notes[5 * 128], notes[5 * 128 + 4], s.TOP_NOTE) # (D#7, Sound's highest: past it, it)
log("any order", sfx.soundName(4), sfx.soundName(1), sfx.soundName(0), sfx.soundName(3), sfx.soundName(1))
buffer: Blob[2000]
tune := s.Song{buffer = buffer[]}
log("song", tune.load("two.rsong"), tune.sounds, tune.soundName(1), tune.soundName(2), tune.soundNamed("bell"), tune.soundName(3).len())
few: Blob[s.SOUND_BYTES]
one := s.Song{notes = few[]}
fine = one.loadSounds("named.rsound")
log("few", one.soundName(0), one.soundName(1).len(), one.soundNamed("lead_2"))
fine = pc.fileWrite("save:n.rsound", "rinc sound 1\\n''' + sound(6, [(36, 0, 5, 0)]) + ''' first\\n") == 0 and one.loadSounds("save:n.rsound")
was := one.soundName(0)
fine = pc.fileWrite("save:n.rsound", "rinc sound 1\\n''' + sound(6, [(36, 0, 5, 0)]) + ''' second\\n") == 0
log("changed", was, one.soundName(0))
''')
r = subprocess.run([rinc, os.path.join(work, 'names') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
said = (r.stdout + r.stderr).replace('\r', '')
for w in ('names kick lead_2 0 abcdefghijklmno hi 0 0', 'named 0 1 4 3 -1 -1', 'effects 3 3 1 7 0 0', 'top 75 75 75', 'any order hi lead_2 kick abcdefghijklmno lead_2', 'song true 3 lead_2 bell 2 0', 'few kick 0 -1', 'changed first second'):
  if w not in said.split('\n'):
    bad.append('names: %r in %r' % (w, said))
heard = []
for k, tail in enumerate(('', ' kick')):
  put('heard%d/n.rsound' % k, 'rinc sound 1\n' + sound(6, [(36, 2, 6, 2), (43, 3, 7, 5), (40, 6, 5, 6), (52, 1, 4, 3)]) + tail + '\n' + (sound(1, []) + '\n') * 31)
  put('heard%d/heard%d.rio' % (k, k), 'import songs as s\nnotes: Blob[s.SOUND_BYTES]\nt := s.Song{notes = notes[]}\nfine := t.loadSounds("n.rsound")\nt.sound(0, 0)\n')
  wav = os.path.join(work, 'heard%d.wav' % k)
  subprocess.run([rinc, os.path.join(work, 'heard%d' % k) + '/', '-data', os.path.join(work, 'data'), '-frames', '30', '-wav', wav], capture_output=True, timeout=60)
  heard.append(open(wav, 'rb').read() if os.path.exists(wav) else b'')
if not heard[0] or heard[0] != heard[1] or max(heard[0][44:]) == 0:
  bad.append('a named sound heard just as it is without its name: %d and %d bytes, the same %s' % (len(heard[0]), len(heard[1]), heard[0] == heard[1]))
for name, code in (('id', 't := s.Song{id = 1}\n'), ('speeds', 't: s.Song\nlog(t.speeds[0])\n'), ('shift', 't: s.Song\nt.shift = 2\n')):
  put('private/private.rio', 'import songs as s\n' + code)
  r = subprocess.run([rinc, os.path.join(work, 'private') + '/', '-data', os.path.join(work, 'data'), '-frames', '1'], capture_output=True, text=True, timeout=60)
  if "a field of another module's class, not exported" not in r.stdout + r.stderr:
    bad.append('%s, outside songs: not a compile error: %r' % (name, (r.stdout + r.stderr).strip()))
if bad: sys.exit('the songs library: missing %r in:\n%s' % (bad, out))
print('the songs library read, played and looped songs, each placement on its step')
