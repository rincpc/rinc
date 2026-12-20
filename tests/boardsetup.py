"""python boardsetup.py path/to/rinc rinc.uf2 rio-dir work-folder: rinc -setup-board, as far as it goes
without a board (src/desktop/board.c). Its card's files, into a card in a reader (-to), the same as
tools/install.py --system writes (Rio's docs from rio-dir, as the build took them); its firmware, onto a
board's bootloader drive (-drive: a folder with its INFO_UF2.TXT), the very rinc.uf2 built in; and a
folder that isn't one refused, nothing written. The rest (finding the board on USB, restarting it into
its bootloader, the files over serial) needs a board: tools/boardplay.py's checks, and by hand."""
import filecmp, os, shutil, subprocess, sys

rinc, uf2, rio, work = (os.path.abspath(a) for a in sys.argv[1:5])
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
failed = 0
def check(ok, what, more=''):
  global failed
  print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else ': ' + more))
  failed += not ok
def files(top):
  return sorted(os.path.relpath(os.path.join(d, f), top).replace(os.sep, '/') for d, _, fs in os.walk(top) for f in fs)

shutil.rmtree(work, ignore_errors=True)
card, want = os.path.join(work, 'card'), os.path.join(work, 'want')
r = subprocess.run([rinc, '-setup-board', '-to', card], capture_output=True, text=True, timeout=120)
subprocess.run([sys.executable, os.path.join(root, 'tools', 'install.py'), '--system', '--to', want], capture_output=True, timeout=120, check=True)
mine, theirs = files(os.path.join(card, 'rinc')), [f for f in files(os.path.join(want, 'rinc')) if not f.startswith('help/rio/')]
theirs += sorted('help/rio/' + f for f in files(os.path.join(rio, 'docs')) if f.endswith('.md'))
same = mine == sorted(theirs) and all(filecmp.cmp(os.path.join(card, 'rinc', f), os.path.join(want, 'rinc', f) if not f.startswith('help/rio/')
                                                  else os.path.join(rio, 'docs', f[9:]), shallow=False) for f in mine)
check(r.returncode == 0 and same, "a card in a reader: the files install.py --system writes, each the same (%d)" % len(mine),
      r.stdout + r.stderr + ' only here: %s; only there: %s' % (sorted(set(mine) - set(theirs))[:5], sorted(set(theirs) - set(mine))[:5]))

drive = os.path.join(work, 'drive')
os.makedirs(drive)
open(os.path.join(drive, 'INFO_UF2.TXT'), 'w').write('UF2 Bootloader v1.1\nModel: Raspberry Pi RP2350\nBoard-ID: RP2350\n')
r = subprocess.run([rinc, '-setup-board', 'flash', '-drive', drive], capture_output=True, text=True, timeout=120)
written = os.path.join(drive, 'rinc.uf2')
check(r.returncode == 0 and os.path.exists(written) and filecmp.cmp(written, uf2, shallow=False), "the firmware onto the bootloader's drive: the rinc.uf2 built in", r.stdout + r.stderr)

other = os.path.join(work, 'other')
os.makedirs(other)
open(os.path.join(other, 'INFO_UF2.TXT'), 'w').write('UF2 Bootloader v3.0\nModel: Raspberry Pi RP2\nBoard-ID: RPI-RP2\n') # (an RP2040's)
r = subprocess.run([rinc, '-setup-board', 'flash', '-drive', other], capture_output=True, text=True, timeout=120)
check(r.returncode != 0 and not os.path.exists(os.path.join(other, 'rinc.uf2')) and 'RP2350' in r.stderr, "another board's drive (an RP2040's): refused, nothing written", r.stdout + r.stderr)

if failed: sys.exit('%d failed' % failed)
print('setting up a board came through')
