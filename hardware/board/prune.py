"""Deletes parts from a KiCad sheet by reference, then whatever only they held up: wires left with a loose
end, and the labels, junctions, no-connect flags and power symbols left touching nothing.
python prune.py sheet.kicad_sch REF..."""
import sys
from kicadlib import parse, dump, find, one, placed_pins

def ref(sym):
  for p in find(sym, 'property'):
    if p[1] == 'Reference': return p[2]

def point(at):
  return (round(float(at[1]), 3), round(float(at[2]), 3))

def on(p, a, b):
  """p on the segment a-b (wires are straight: horizontal or vertical, or any)"""
  (x, y), (x1, y1), (x2, y2) = p, a, b
  if (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) != 0: return False
  return min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2)

def prune(sheet, refs):
  gone = [x for x in sheet if isinstance(x, list) and x[0] == 'symbol' and ref(x) in refs]
  assert len(gone) == len(refs), (len(gone), refs)
  for x in gone: sheet.remove(x)
  while True:
    items = [x for x in sheet if isinstance(x, list) and x[0] in ('wire', 'label', 'global_label', 'junction', 'no_connect', 'symbol')]
    pins = {}
    for x in items:
      if x[0] == 'symbol': pins[id(x)] = [(px, py) for _, px, py in placed_pins(sheet, x)]
      elif x[0] == 'wire': pins[id(x)] = [point(p) for p in find(one(x, 'pts'), 'xy')]
      else: pins[id(x)] = [point(one(x, 'at'))]
    wires = [pins[id(x)] for x in items if x[0] == 'wire']
    def touching(p, me):
      n = 0
      for x in items:
        if x is me: continue
        if x[0] == 'wire':
          if on(p, *pins[id(x)]): n += 1
        elif p in pins[id(x)]: n += 1
      return n
    touched = lambda p, me: touching(p, me) > 0
    drop = []
    for x in items:
      if x[0] == 'symbol':
        if (ref(x) or '').startswith('#PWR') and not any(touched(p, x) for p in pins[id(x)]): drop.append(x)
      elif x[0] == 'wire':
        if not all(touched(p, x) for p in pins[id(x)]): drop.append(x)
      elif x[0] == 'junction':  # a junction joins three or more: fewer, and it only props up what's left
        if touching(pins[id(x)][0], x) < 2: drop.append(x)
      elif not touched(pins[id(x)][0], x): drop.append(x)
    if not drop: return gone
    for x in drop: sheet.remove(x)

if __name__ == '__main__':
  path = sys.argv[1]
  sheet = parse(open(path, encoding='utf-8').read())
  prune(sheet, set(sys.argv[2:]))
  open(path, 'w', encoding='utf-8', newline='\n').write(dump(sheet) + '\n')
