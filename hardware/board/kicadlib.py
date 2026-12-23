"""KiCad's files as s-expressions: read (parse), written back (dump), and its symbol libraries' symbols
found (with a derived symbol's "extends" flattened into its parent's units), each pin's name, number,
type and end (where a wire or label connects, in the symbol's own coordinates: y up)."""
import os, re

KICAD = os.environ.get('KICAD_DIR', 'C:/Program Files/KiCad/10.0/share/kicad')

class Sym(str):
  """a bare word (not a quoted string)"""

def parse(text):
  tokens = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
  stack, top = [], []
  for t in tokens:
    if t == '(':
      stack.append(top); top = []
    elif t == ')':
      done = top; top = stack.pop(); top.append(done)
    elif t[0] == '"':
      top.append(t[1:-1].replace('\\"', '"').replace('\\\\', '\\'))
    else:
      top.append(Sym(t))
  return top[0]

def q(s):
  return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'

def dump(e, indent=0):
  if isinstance(e, list):
    if not e: return '()'
    simple = all(not isinstance(x, list) for x in e)
    if simple: return '(' + ' '.join(dump(x) for x in e) + ')'
    pad = '\n' + '  ' * (indent + 1)
    head = [dump(x) for x in e if not isinstance(x, list)]
    out = '(' + ' '.join(head)
    for x in e:
      if isinstance(x, list): out += pad + dump(x, indent + 1)
    return out + ')'
  if isinstance(e, Sym): return str(e)
  if isinstance(e, (int, float)): return ('%g' % e) if isinstance(e, float) else str(e)
  return q(e)

def find(e, head):
  return [x for x in e if isinstance(x, list) and x and x[0] == head]

def one(e, head):
  r = find(e, head)
  return r[0] if r else None

_libs = {}
def library(name):
  if name not in _libs:
    _libs[name] = parse(open(os.path.join(KICAD, 'symbols', name + '.kicad_sym'), encoding='utf-8').read())
  return _libs[name]

def symbol(lib, name):
  """lib:name's symbol, flattened (a derived one's units are its parent's, its own properties kept)"""
  syms = {s[1]: s for s in find(library(lib), 'symbol')}
  s = syms[name]
  ext = one(s, 'extends')
  if not ext: return s
  parent = symbol(lib, ext[1])
  props = {p[1]: p for p in find(s, 'property')}
  out = [Sym('symbol'), name]
  for x in parent[2:]:
    if isinstance(x, list) and x[0] == 'property' and x[1] in props: out.append(props.pop(x[1]))
    elif isinstance(x, list) and x[0] == 'symbol': # (its units, renamed after it)
      out.append([x[0], name + x[1][len(parent[1]):]] + x[2:])
    else: out.append(x)
  out[2:2] = list(props.values())
  return out

def pins(sym):
  """[(number, name, type, x, y, unit)] of a flattened symbol"""
  out = []
  for unit in find(sym, 'symbol'):
    u = int(unit[1].rsplit('_', 2)[-2]) if re.search(r'_\d+_\d+$', unit[1]) else 0
    for p in find(unit, 'pin'):
      at = one(p, 'at'); name = one(p, 'name'); num = one(p, 'number')
      out.append((num[1], name[1], str(p[1]), float(at[1]), float(at[2]), u))
  return out

if __name__ == '__main__':
  import sys
  for arg in sys.argv[1:]:
    lib, name = arg.split(':')
    s = symbol(lib, name)
    fp = [p[2] for p in find(s, 'property') if p[1] == 'Footprint']
    print('==', arg, 'footprint', fp)
    for p in sorted(pins(s), key=lambda p: (p[5], p[1])): print('  %-5s %-22s %-14s %7.2f %7.2f u%d' % p)

# placed symbols on a sheet: each pin's sheet position (y down)
_ROT = {0: (1, 0, 0, -1), 90: (0, -1, -1, 0), 180: (-1, 0, 0, 1), 270: (0, 1, 1, 0)}

def placed_pins(sheet, sym):
  """[(number, x, y)] of a placed symbol, from the sheet's embedded lib_symbols"""
  libs = {s[1]: s for s in find(one(sheet, 'lib_symbols'), 'symbol')}
  at = one(sym, 'at'); x, y, rot = float(at[1]), float(at[2]), int(float(at[3])) % 360
  a, b, c, d = _ROT[rot]
  mirror = one(sym, 'mirror'); unit = one(sym, 'unit'); unit = int(unit[1]) if unit else 1
  out = []
  for num, _, _, px, py, u in pins(libs[one(sym, 'lib_id')[1]]):
    if u not in (0, unit): continue
    if mirror and mirror[1] == 'y': px = -px
    if mirror and mirror[1] == 'x': py = -py
    out.append((num, round(x + a * px + b * py, 3), round(y + c * px + d * py, 3)))
  return out
