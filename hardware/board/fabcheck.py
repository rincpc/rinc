"""Checks fab.py's MacroFab files the way MacroFab's upload reads them. Run after fab.py, with any Python 3 (no KiCad
needed):

  python hardware/board/fabcheck.py [rinc] [keyboard]   (none: both)

NAME.XYRS (MacroFab's help, "MacroFab Required Design Files", and its example.XYRS in github.com/MacroFab/EDALibraries):
tab-separated; lines starting with '#' are ignored (so the column names go on a '#' line); each other line is
Designator, X-Loc, Y-Loc, Rotation (decimals: mils from the board's bottom-left corner, degrees), Side (1/T/top or
2/B/bot/bottom), Type (1/SMT/SMD, or 2 for PTH), X-Size, Y-Size (decimals, mils), Value, Footprint, then Populate
(a number: 1, or 0 for do not populate) and MPN, both optional. LF line ends, as MacroFab's example.

NAME-macrofab-bom.xlsx (MacroFab's help, "How do I import my Bill of Materials", and its example.xlsx): an .xlsx,
one row a designator (designators unique), columns Designator, Value, Package, Populate, MPN.

Also checks the two files against each other and against NAME-bom.csv: the same designators; through-hole parts
(Type THT in the BOM) are Type 2, every other part 1; DNP parts (DNS) Populate 0. Prints one line a file; exits 1 on
any fault."""
import csv, os, re, sys, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = {'rinc': os.path.join(HERE, 'out', 'fab'), 'keyboard': os.path.join(HERE, '..', 'keyboard', 'out', 'fab')}
DECIMAL = re.compile(r'-?\d+(\.\d+)?$')
SIDES = {'1': 1, 't': 1, 'top': 1, '2': 2, 'b': 2, 'bot': 2, 'bottom': 2}
TYPES = {'1': 1, 'smt': 1, 'smd': 1, '2': 2}
XYRS_COLUMNS = ['Designator', 'X-Loc', 'Y-Loc', 'Rotation', 'Side', 'Type', 'X-Size', 'Y-Size', 'Value', 'Footprint',
  'Populate', 'MPN']
BOM_COLUMNS = ['Designator', 'Value', 'Package', 'Populate', 'MPN']
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def read_xyrs(path, faults):
  """{designator: (side, type, populate)} by MacroFab's rules; faults appended"""
  data = open(path, 'rb').read()
  if b'\r' in data: faults.append('CR in the line ends (MacroFab\'s example is LF)')
  lines = data.decode('utf-8').split('\n')
  if not any(l.lstrip('#').split('\t') == XYRS_COLUMNS for l in lines if l.startswith('#')):
    faults.append('no "#" line with the column names')
  parts = {}
  for n, line in enumerate(lines, start=1):
    line = line.rstrip('\r')
    if not line.strip() or line.startswith('#'): continue
    f = line.split('\t')
    bad = lambda why: faults.append('line %d: %s: %r' % (n, why, line[:80]))
    if not 10 <= len(f) <= 12: bad('%d fields, not 10-12' % len(f)); continue
    ref = f[0].strip()
    if not ref: bad('no designator')
    if ref in parts: bad('designator again')
    for i in (1, 2, 3, 6, 7):
      if not DECIMAL.match(f[i].strip()): bad('%s %r is not a decimal' % (XYRS_COLUMNS[i], f[i]))
    if DECIMAL.match(f[1].strip()) and DECIMAL.match(f[2].strip()) and (float(f[1]) < 0 or float(f[2]) < 0):
      bad('off the board (left of or below its bottom-left corner)')
    side, kind = SIDES.get(f[4].strip().lower()), TYPES.get(f[5].strip().lower())
    if side is None: bad('Side %r is not top/t/1 or bottom/bot/b/2' % f[4])
    if kind is None: bad('Type %r is not smd/smt/1 or 2' % f[5])
    pop = f[10].strip() if len(f) > 10 else '1'
    if pop not in ('0', '1'): bad('Populate %r is not 1 or 0' % pop)
    parts[ref] = (side, kind, pop)
  if not parts: faults.append('no parts')
  return parts

def read_xlsx(path, faults):
  """the first sheet's rows, as lists of strings (numbers as written), from the .xlsx's XML"""
  try: z = zipfile.ZipFile(path)
  except (OSError, zipfile.BadZipFile) as e: faults.append('not a zip: %s' % e); return []
  names = z.namelist()
  for need in ('[Content_Types].xml', '_rels/.rels', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels'):
    if need not in names: faults.append('no ' + need)
  trees = {}
  for name in names:
    if name.endswith(('.xml', '.rels')):
      try: trees[name] = ET.fromstring(z.read(name))
      except ET.ParseError as e: faults.append('%s: bad XML: %s' % (name, e))
  sheet = trees.get('xl/worksheets/sheet1.xml')
  if sheet is None: faults.append('no xl/worksheets/sheet1.xml'); return []
  shared = [''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])) for si in trees['xl/sharedStrings.xml'].findall('m:si', NS)] \
    if 'xl/sharedStrings.xml' in trees else []
  rows = []
  for row in sheet.findall('m:sheetData/m:row', NS):
    cells = {}
    for c in row.findall('m:c', NS):
      col = re.match(r'[A-Z]+', c.get('r')).group(0)
      v, kind = c.find('m:v', NS), c.get('t')
      if kind == 's': text = shared[int(v.text)]
      elif kind == 'inlineStr': text = ''.join(t.text or '' for t in c.iter('{%s}t' % NS['m']))
      else: text = v.text if v is not None else ''
      cells[sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(col))) - 1] = text
    rows.append([cells.get(i, '') for i in range(max(cells) + 1)] if cells else [])
  return rows

def check(name):
  out = OUT[name]
  xyrs_path, xlsx_path, bom_path = (os.path.join(out, name + s) for s in ('.XYRS', '-macrofab-bom.xlsx', '-bom.csv'))
  bad = 0
  faults = []
  parts = read_xyrs(xyrs_path, faults) if os.path.exists(xyrs_path) else faults.append('missing') or {}
  # against the PCBWay-style BOM: Type THT -> 2, DNS -> Populate 0
  with open(bom_path, encoding='utf-8') as f:
    kinds = {ref: r['Type'] for r in csv.DictReader(f) for ref in r['Designator'].split(',')}
  if set(kinds) != set(parts): faults.append('designators differ from %s-bom.csv: %s' % (name, sorted(set(kinds) ^ set(parts))[:8]))
  for ref, (side, kind, pop) in parts.items():
    want = kinds.get(ref)
    if want == 'THT' and kind != 2: faults.append('%s is through-hole: Type 2, not %s' % (ref, kind))
    if want in ('SMD', 'SMD+THT') and kind != 1: faults.append('%s is SMD: Type 1, not %s' % (ref, kind))
    if (want == 'DNS') != (pop == '0'): faults.append('%s: Populate %s, BOM %s' % (ref, pop, want))
  print('%s.XYRS: %d parts, %s' % (name, len(parts), '%d faults' % len(faults) if faults else 'ok'))
  for f in faults[:20]: print('  ' + f)
  bad += len(faults)
  faults = []
  rows = read_xlsx(xlsx_path, faults) if os.path.exists(xlsx_path) else faults.append('missing') or []
  if rows:
    if rows[0] != BOM_COLUMNS: faults.append('columns %s, not %s' % (rows[0], BOM_COLUMNS))
    seen = {}
    for n, r in enumerate(rows[1:], start=2):
      r = (r + [''] * 5)[:5]
      if not r[0]: faults.append('row %d: no designator' % n); continue
      if r[0] in seen: faults.append('row %d: %s again' % (n, r[0]))
      if r[3] not in ('0', '1'): faults.append('row %d: Populate %r is not 1 or 0' % (n, r[3]))
      if r[3] == '1' and not r[4]: faults.append('row %d: %s has no MPN' % (n, r[0]))
      seen[r[0]] = r[3]
    if set(seen) != set(parts): faults.append('designators differ from the XYRS: %s' % sorted(set(seen) ^ set(parts))[:8])
    faults += ['%s: Populate %s, XYRS %s' % (ref, p, parts[ref][2]) for ref, p in seen.items() if ref in parts and parts[ref][2] != p]
  print('%s-macrofab-bom.xlsx: %d rows, %s' % (name, max(len(rows) - 1, 0), '%d faults' % len(faults) if faults else 'ok'))
  for f in faults[:20]: print('  ' + f)
  return bad + len(faults)

def main():
  bad = sum(check(name) for name in (sys.argv[1:] or list(OUT)))
  sys.exit(1 if bad else 0)

if __name__ == '__main__':
  main()
