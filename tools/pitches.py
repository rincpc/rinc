"""Sound's files (.snd, "rinc sound 1") converted to the synth's pitches as they are from 2026-12: every
note's pitch 12 higher, so each sounds as it did.

  python tools/pitches.py file.snd [more.snd | folder ...]

Until then a note's pitch 0 was C2 (65.4 Hz), which Sound and Songs called C0; now it's C1 (32.7 Hz), a
semitone a step as before, so 12 is C2, 36 is C4 (middle C) and 45 is A4 (440 Hz). A sound plays as it
did with every pitch 12 more: this adds them, in place, to every note of each sound with a note heard
(its silent notes too, since a slide starts from the note before and an arpeggio plays its group). A
sound with no note heard is left as it is (it plays nothing). The rest of each line is kept: its speed
and loop, each note's wave, volume and effect, its smoothing and its name, and the file's line breaks
(\\n or \\r\\n). A folder: every .snd in it and its folders.

Run it ONCE on each file: a second time would put its notes another octave up. Song files (.mus) don't
change (a placement's pitch is a shift from its sound's main note), nor does anything else.

A pitch past 243 stays at 255 (the synth plays anything from 107 up as 107)."""
import os
import sys

HEAD = 'rinc sound 1'
LINE = 166  # a sound's line: speed, loop start, loop end (2 hex digits each), then 5 a note, 32 notes
NOTES = 32


def hex_ok(t):
    return all(c in '0123456789abcdefABCDEF' for c in t)


def convert_line(line):
    """a sound's line, its pitches 12 up (a sound with no note heard as it is); None: not a sound's line"""
    if len(line) < LINE or not hex_ok(line[:LINE]):
        return None
    if not any(int(line[6 + n * 5 + 3], 16) % 8 for n in range(NOTES)):
        return line
    out = [line[:6]]
    for n in range(NOTES):
        j = 6 + n * 5
        out.append('%02x' % min(int(line[j:j + 2], 16) + 12, 255) + line[j + 2:j + 5])
    return ''.join(out) + line[LINE:]


def convert_text(text):
    """the file's text converted, or None if it isn't one of Sound's"""
    lines = text.split('\n')
    if lines[0].rstrip('\r') != HEAD:
        return None
    out = [lines[0]]
    for raw in lines[1:]:
        cr = raw.endswith('\r')
        body = raw[:-1] if cr else raw
        if body == '':
            out.append(raw)
            continue
        made = convert_line(body)
        if made is None:
            return None
        out.append(made + ('\r' if cr else ''))
    return '\n'.join(out)


def convert_file(path):
    with open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    made = convert_text(text)
    if made is None:
        print('%s: not a file of Sound\'s ("%s"), left as it is' % (path, HEAD))
        return False
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(made)
    print('%s: converted, every pitch 12 up' % path)
    return True


def main(args):
    if not args or args[0] in ('-h', '-help', '--help'):
        print(__doc__)
        return 2
    paths = []
    for a in args:
        if os.path.isdir(a):
            for root, _, names in os.walk(a):
                paths += [os.path.join(root, n) for n in sorted(names) if n.endswith('.snd')]
        else:
            paths.append(a)
    bad = 0
    for p in paths:
        if not os.path.isfile(p):
            print('%s: no such file' % p)
            bad += 1
        elif not convert_file(p):
            bad += 1
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
