"""python padlabels.py: the web page's controllers, each face button as its letter says (as the board and
the desktop have them). The browser's standard layout is by place (0 the bottom: Xbox's A), so a pad with
Nintendo's letters (A on the right) has A and B, X and Y, the other way round: known by its id, as Chrome
and Firefox each write it. The page's own code, run in node (skipped without it, 77)."""
import os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
node = shutil.which('node')
if not node: print('no node: skipped'); sys.exit(77)
page = open(os.path.join(here, '..', 'src', 'web', 'page.html'), encoding='utf-8').read()
code = re.search(r'(  const padBits = [\s\S]*?\n  const bitsFor = [\s\S]*?\n  };)', page).group(1)
# (the bits for the bottom button and the right one: A 16, B 32)
ids = [('Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 02fd)', 'A B'),
       ('Pro Controller (STANDARD GAMEPAD Vendor: 057e Product: 2009)', 'B A'),
       ('057e-2009-Pro Controller', 'B A'),
       ('USB Gamepad (STANDARD GAMEPAD Vendor: 0079 Product: 0011)', 'B A'),
       ('0079-0011-USB Gamepad', 'B A'),
       ('Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 09cc)', 'A B'),
       ('SNES Controller', 'B A')]
js = code + '\nconst n = {16: "A", 32: "B"};\n' + ''.join('console.log(n[bitsFor(%r)[0]] + " " + n[bitsFor(%r)[1]]);\n' % (i, i) for i, _ in ids)
r = subprocess.run([node, '-e', js], capture_output=True, text=True, timeout=60)
got = r.stdout.split('\n')
failed = 0
for (i, want), g in zip(ids, got):
  if g.strip() != want:
    failed += 1
    print('FAIL %s: its bottom and right buttons %s, not %s %s' % (i, g.strip(), want, r.stderr))
print('%d failed' % failed if failed else "each pad's face buttons as their letters say")
sys.exit(1 if failed else 0)
