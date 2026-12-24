"""Writes KiCad sheets from netlists: each part placed on a grid, each pin a short wire ended by a global
label (its net), a power symbol (a power net) or a no-connect flag ('NC'). Readable as a netlist is, and
checked by KiCad's ERC like any sheet. Used by board.py."""
import math, uuid as uuidlib
from kicadlib import Sym, parse, dump, find, one, symbol, pins

POWER = {'GND', '+3V3', 'VBUS', '+1V8', '+1V1'}
STUB = 2.54
GRID = 1.27

_ids = {'seed': uuidlib.UUID(int=0), 'n': 0}

def uid():
  """ids the same on every run (from the sheet's path and a count), so rewriting a sheet changes only what changed"""
  _ids['n'] += 1
  return str(uuidlib.uuid5(_ids['seed'], str(_ids['n'])))

def font(*extra):
  return [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]] + list(extra)

def prop(name, value, x, y, hide=False, angle=0):
  p = [Sym('property'), name, value, [Sym('at'), x, y, angle]]
  if hide: p.append([Sym('hide'), Sym('yes')])
  p.append(font())
  return p

def snap(v):
  return round(round(v / GRID) * GRID, 2)

class Part:
  def __init__(self, ref, lib, value, footprint='', nets=None, dnp=False, desc='', sym=None):
    self.ref, self.lib, self.value, self.footprint = ref, lib, value, footprint
    self.nets, self.dnp, self.desc = dict(nets or {}), dnp, desc
    self.sym = sym  # a symbol's s-expression of our own (else the library's)
    if not footprint:  # the library's own, when it names one (SOT-23 and the like); a part must have one
      self.footprint = next((p[2] for p in find(self.symbol(), 'property') if p[1] == 'Footprint'), '')
    assert self.footprint or ref.startswith('#'), ref + ': no footprint, and its symbol names none'

  def symbol(self):
    if self.sym is not None: return self.sym
    l, n = self.lib.split(':')
    return symbol(l, n)

def pin_dirs(sym):
  """{number: (x, y, angle)} of a flattened symbol's pins (unit 1 and common)"""
  out = {}
  for unit in find(sym, 'symbol'):
    for p in find(unit, 'pin'):
      at = one(p, 'at'); out.setdefault(one(p, 'number')[1], []).append((float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0))
  return out

class Sheet:
  def __init__(self, project, path, title, paper='A3'):
    self.project, self.path, self.title, self.paper = project, path, title, paper
    _ids['seed'], _ids['n'] = uuidlib.uuid5(uuidlib.NAMESPACE_URL, 'rinc-board' + path), 0
    self.items, self.libs = [], {}
    self.x, self.y, self.rowh = 30.0, 40.0, 0.0
    self.width = {'A4': 297, 'A3': 420, 'A2': 594}[paper] - 30

  def embed(self, lib_id, sym):
    if lib_id in self.libs: return
    s = [Sym('symbol'), lib_id] + [x for x in sym[2:]]
    self.libs[lib_id] = s

  pwr = 100  # power symbols' references, unique over every sheet (the root's are below 100)

  def power(self, net, x, y, angle):
    """a power symbol at (x, y), its body away from the pin (angle: the stub's direction)"""
    Sheet.pwr += 1
    lib_id = 'power:' + net
    self.embed(lib_id, symbol('power', net))
    # GND's body is below its pin, the others' above: turn them to point away
    up = net != 'GND'
    rot = ({0: 270, 90: 0, 180: 90, 270: 180} if up else {0: 90, 90: 180, 180: 270, 270: 0})[angle]
    self.items.append([Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), x, y, rot], [Sym('unit'), 1],
      [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
      [Sym('dnp'), Sym('no')], [Sym('uuid'), uid()],
      prop('Reference', '#PWR%d' % Sheet.pwr, x, y, hide=True), prop('Value', net, x, y - 3.81),
      prop('Footprint', '', x, y, hide=True), prop('Datasheet', '', x, y, hide=True),
      [Sym('pin'), '1', [Sym('uuid'), uid()]],
      [Sym('instances'), [Sym('project'), self.project, [Sym('path'), self.path, [Sym('reference'), '#PWR%d' % Sheet.pwr], [Sym('unit'), 1]]]]])

  def label(self, net, x, y, angle):
    """a global label at a stub's end; angle: the stub's direction (the label reads away from the pin)"""
    just = Sym('left') if angle in (0, 90) else Sym('right')
    rot = {0: 0, 90: 90, 180: 180, 270: 270}[angle]
    self.items.append([Sym('global_label'), net, [Sym('shape'), Sym('bidirectional')], [Sym('at'), x, y, rot],
      [Sym('fields_autoplaced'), Sym('yes')], font([Sym('justify'), just]), [Sym('uuid'), uid()],
      [Sym('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [Sym('at'), x, y, 0], font([Sym('justify'), just], [Sym('hide'), Sym('yes')])]])

  def wire(self, x1, y1, x2, y2):
    self.items.append([Sym('wire'), [Sym('pts'), [Sym('xy'), x1, y1], [Sym('xy'), x2, y2]],
      [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), uid()]])

  def add(self, part):
    sym = part.symbol()
    lib_id = part.lib
    self.embed(lib_id, sym)
    ps = pin_dirs(sym)
    xs = [p[0] for v in ps.values() for p in v] or [0]; ys = [p[1] for v in ps.values() for p in v] or [0]
    w = max(xs) - min(xs) + 2 * 25; h = max(ys) - min(ys) + 2 * 8
    if self.x + w > self.width: self.x = 30.0; self.y += self.rowh; self.rowh = 0
    X = snap(self.x - min(xs) + 25); Y = snap(self.y + max(ys) + 8)
    self.x += w; self.rowh = max(self.rowh, h + 6)
    s = [Sym('symbol'), [Sym('lib_id'), lib_id], [Sym('at'), X, Y, 0], [Sym('unit'), 1],
      [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('no' if part.dnp else 'yes')], [Sym('on_board'), Sym('yes')],
      [Sym('dnp'), Sym('yes' if part.dnp else 'no')], [Sym('uuid'), uid()],
      prop('Reference', part.ref, X, snap(Y - max(ys) - 3)), prop('Value', part.value, X, snap(Y + -min(ys) + 3)),
      prop('Footprint', part.footprint, X, Y, hide=True), prop('Datasheet', '', X, Y, hide=True),
      prop('Description', part.desc, X, Y, hide=True)]
    for num in ps: s.append([Sym('pin'), num, [Sym('uuid'), uid()]])
    s.append([Sym('instances'), [Sym('project'), self.project, [Sym('path'), self.path, [Sym('reference'), part.ref], [Sym('unit'), 1]]]])
    self.items.append(s)
    missing = set(ps) - set(part.nets)
    assert not missing, (part.ref, sorted(missing))
    extra = set(part.nets) - set(ps)
    assert not extra, (part.ref, sorted(extra))
    for num, places in ps.items():
      net = part.nets[num]
      for px, py, ang in places:
        x, y = snap(X + px), snap(Y - py)
        if net == 'NC':
          self.items.append([Sym('no_connect'), [Sym('at'), x, y], [Sym('uuid'), uid()]]); continue
        # the pin points into the body at ang (symbol coords, y up); outward is the opposite, in sheet coords
        out = (ang + 180) % 360
        dx, dy = {0: (STUB, 0), 180: (-STUB, 0), 90: (0, -STUB), 270: (0, STUB)}[out]
        ex, ey = snap(x + dx), snap(y + dy)
        self.wire(x, y, ex, ey)
        if net in POWER: self.power(net, ex, ey, out)
        else: self.label(net, ex, ey, out)

  def text(self, words):
    self.items.append([Sym('text'), words, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), 30, 25, 0],
      font([Sym('justify'), Sym('left')]), [Sym('uuid'), uid()]])

  def dump(self, sheet_uuid):
    head = [Sym('kicad_sch'), [Sym('version'), Sym('20260306')], [Sym('generator'), 'eeschema'],
      [Sym('generator_version'), '10.0'], [Sym('uuid'), sheet_uuid], [Sym('paper'), self.paper],
      [Sym('title_block'), [Sym('title'), self.title]],
      [Sym('lib_symbols')] + list(self.libs.values())]
    return dump(head + self.items + [[Sym('embedded_fonts'), Sym('no')]]) + '\n'

def sheet_symbol(name, file, x, y, page, project, root_uuid, sheet_uuid):
  """the root's box for a sub-sheet (no pins: the sheets join by global labels and power nets)"""
  w, h = 40, 10
  return [Sym('sheet'), [Sym('at'), x, y], [Sym('size'), w, h], [Sym('exclude_from_sim'), Sym('no')],
    [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')],
    [Sym('fields_autoplaced'), Sym('yes')],
    [Sym('stroke'), [Sym('width'), 0.1524], [Sym('type'), Sym('solid')]], [Sym('fill'), [Sym('color'), 0, 0, 0, 0.0]],
    [Sym('uuid'), sheet_uuid],
    [Sym('property'), 'Sheetname', name, [Sym('at'), x, y - 0.7, 0], font([Sym('justify'), Sym('left'), Sym('bottom')])],
    [Sym('property'), 'Sheetfile', file, [Sym('at'), x, y + h + 0.6, 0], font([Sym('justify'), Sym('left'), Sym('top')])],
    [Sym('instances'), [Sym('project'), project, [Sym('path'), '/' + root_uuid, [Sym('page'), str(page)]]]]]

def box_symbol(name, pins_, desc='', footprint=''):
  """a plain rectangle symbol of our own: pins_ [(number, name, type, side)], side 'L' or 'R'"""
  left = [p for p in pins_ if p[3] == 'L']; right = [p for p in pins_ if p[3] == 'R']
  n = max(len(left), len(right)); h = (n + 1) * 2.54; w = 30.48
  top = snap(h / 2)
  body = [Sym('symbol'), name + '_0_1', [Sym('rectangle'), [Sym('start'), -w / 2, top], [Sym('end'), w / 2, snap(top - h)],
    [Sym('stroke'), [Sym('width'), 0.254], [Sym('type'), Sym('default')]], [Sym('fill'), [Sym('type'), Sym('background')]]]]
  unit = [Sym('symbol'), name + '_1_1']
  for side, ps in (('L', left), ('R', right)):
    for i, (num, pname, ptype, _) in enumerate(ps):
      y = snap(top - 2.54 * (i + 1))
      x = -w / 2 - 2.54 if side == 'L' else w / 2 + 2.54
      unit.append([Sym('pin'), Sym(ptype), Sym('line'), [Sym('at'), x, y, 0 if side == 'L' else 180], [Sym('length'), 2.54],
        [Sym('name'), pname, font()], [Sym('number'), num, font()]])
  return [Sym('symbol'), name, [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
    prop('Reference', 'U', 0, top + 2.54), prop('Value', name, 0, snap(top - h - 2.54)),
    prop('Footprint', footprint, 0, 0, hide=True), prop('Datasheet', '', 0, 0, hide=True), prop('Description', desc, 0, 0, hide=True),
    body, unit, [Sym('embedded_fonts'), Sym('no')]]
