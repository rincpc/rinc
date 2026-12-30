"""The order package: Gerbers and drill files (zipped), placement and BOM files for several assemblers,
for the Rinc board, the key board and its plate. Run with KiCad's own Python (KiCad 10; hardware/board/ORDERING.md):

  Windows:  "C:/Program Files/KiCad/10.0/bin/python.exe" fab.py [rinc] [keyboard] [plate]   (none: all three)
  macOS:    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 fab.py
  Linux:    python3 fab.py   (the system Python that KiCad's package installs pcbnew into)

Writes into out/fab/ beside each board (hardware/board/out/fab, hardware/keyboard/out/fab; out/ is not in git):
  NAME-gerbers.zip    the copper, mask, paste, silk and outline Gerbers (Protel names) and Excellon drill files
  NAME-cpl-jlc.csv    JLCPCB: Designator, Mid X, Mid Y, Layer, Rotation, with JLCPCB's rotation offsets
  NAME-bom-jlc.csv    JLCPCB: Comment, Designator, Footprint, LCSC Part #, fitted parts
  NAME-bom.csv        any turnkey assembler (PCBWay's template columns): Item #, Designator, Qty, Manufacturer,
                      Mfg Part #, Description / Value, Package/Footprint, Type (SMD, THT, SMD+THT, DNS), Digi-Key,
                      LCSC, notes: every line
  NAME-cpl.csv        any assembler: Designator, Footprint, Mid X, Mid Y, Layer, Rotation, Comment in mm, KiCad's
                      rotation (counter-clockwise, seen from the top, no maker's offsets), every fitted part
  NAME.XYRS           MacroFab: tab-separated Designator, X-Loc, Y-Loc (mils from the board's bottom-left corner),
                      Rotation, Side (1 top, 2 bottom), Type (1 SMD, 2 PTH), X-Size, Y-Size (the pads, mils),
                      Value, Footprint, Populate (1, or 0 for DNP), MPN: every part; the column names on a '#'
                      line (MacroFab ignores those, and reads every other line as a part); LF
  NAME-macrofab-bom.xlsx  MacroFab (it takes BOMs only as .xlsx): Designator, Value, Package, Populate, MPN, one
                      row a part, as MacroFab's template; fabcheck.py checks both files as MacroFab reads them
  NAME-bom-us.csv     Item, Qty, Designators, Manufacturer, MPN, Description, Digi-Key, LCSC, DNP: every line
  NAME-summary.txt    the counts, the checks below and the notes for the order

The parts come from parts.csv beside each board: one row a part, its references in `refs` (ranges as
C10-C18). Every footprint that is a part must be in exactly one row (mounting holes, solder jumpers,
pegs and stabilizer holes are not parts), and every reference in parts.csv must be on the board: the
script stops otherwise. DNP: the board's do-not-populate flag or the row's `dnp` column; DNP parts are in
the US BOM (marked) and nowhere else.

Placement: the centre of each part's pads (JLCPCB's parts are centred on their bodies); a footprint whose
SMD pads are all on the other side (the key board's hot-swap sockets: a switch footprint on the top, its
socket's pads underneath) is placed on that side, at those pads' centre. Coordinates are the Gerbers' own
(absolute: x, -y in mm). Rotation: KiCad's, with JLCPCB's offsets for footprints whose library zero
differs (ROTATIONS: the community table JLCKicadTools/kicad-jlcpcb-tools use; JLC_FIX, by LCSC number, ahead
of it: turns and moves to the LCSC part's own EasyEDA footprint, which JLCPCB places; jlccheck.py checks them);
the bottom side as KiBot's JLCPCB setting, 180 - angle + offset. JLCPCB shows each part on the board before it
places it: check the preview for the parts listed in the summary."""
import csv, math, os, re, shutil, subprocess, sys, time, zipfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KB = os.path.join(HERE, '..', 'keyboard')
def find_cli():
  """kicad-cli: beside KiCad's Python (Windows), in the app bundle (macOS) or on the PATH (Linux)"""
  exe = 'kicad-cli.exe' if os.name == 'nt' else 'kicad-cli'
  near = [os.path.join(os.path.dirname(sys.executable), exe)]
  app = sys.executable.split('/Contents/')[0]  # macOS: .../KiCad.app/Contents/Frameworks/Python.framework/...
  if app != sys.executable: near.append(os.path.join(app, 'Contents', 'MacOS', exe))
  return next((p for p in near if os.path.isfile(p)), None) or shutil.which(exe) or near[0]
CLI = find_cli()
BOARDS = {
  'rinc': dict(pcb=os.path.join(HERE, 'rinc-board.kicad_pcb'), parts=os.path.join(HERE, 'parts.csv'), out=os.path.join(HERE, 'out', 'fab'),
    layers='F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
  'keyboard': dict(pcb=os.path.join(KB, 'keyboard.kicad_pcb'), parts=os.path.join(KB, 'parts.csv'), out=os.path.join(KB, 'out', 'fab'),
    layers='F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
  'plate': dict(pcb=os.path.join(KB, 'plate.kicad_pcb'), parts=None, out=os.path.join(KB, 'out', 'fab'),
    layers='F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
}
NOTES = {
  'rinc': ['order: 4 layers, 1.6 mm, stackup JLC04161H-7628 (Specify Stackup; impedance control not needed), OSP or ENIG (not HASL: '
      '0.4 mm QFN), vias epoxy filled and capped (vias in the pads of small parts too, not only U1, U4, U12: never tented or open), '
      '0.12 mm stencil (the microSD); assembly top side only, Economic if the quote offers it, else Standard (ORDERING.md)',
    'through-hole by hand: J5 J6 J9 J10 (USB-A) and the shell legs of J1 (USB-C) and J3 (HDMI)',
    'check in JLC\'s preview: U1 (Raspberry Pi\'s footprint), U4 (QFN-36) and U12 (QFN-32) pin 1 (no table row for them), '
      'Q2 (SOIC +270), the SOT-23s (-90), RN1-RN3 (+90), D1-D4 and the LED D2 polarity, the openings of J1 J3 J5 J6 J8 J9 J10 '
      'at the top edge (J1 shown at all), J7 on its pads, SW1 SW2 plungers to the edge'],
  'keyboard': ['order: 2 layers, 1.6 mm, HASL lead-free; assembly BOTTOM side only (Economic if offered, else Standard): every placed part is underneath '
      '(SW1-SW68 are the hot-swap sockets, placed at their pads under each switch footprint)',
    'through-hole by hand: J2 (the M1 header, 10 joints)',
    'check in JLC\'s preview: SW1-SW68 socket rotation (all alike: one correction fixes all), LED1-LED68 and LED101-LED103 '
      '(reverse-mount, lenses through the cut-outs), D1-D68 polarity, U1-U3 pin 1, R101-R104 (+90)'],
  'plate': ['order: FR4 1.6 (JLC has no 1.5), 2 layers with no copper (the plate.dxf outline and holes), no assembly'],
}
NOT_PARTS = ('MH', 'JP', 'PEG', 'ST', '#')  # holes, solder jumpers, stabilizer holes, power symbols
# JLCPCB rotation offsets by footprint name (JLCKicadTools' cpl_rotations_db.csv, 2026-12-27: the rows for our footprints)
ROTATIONS = [(r'^R_Array_Convex_', 90), (r'^SOT-223', 180), (r'^SOT-23', -90), (r'^SOT-89', 180), (r'^SOIC-', 270),
  (r'^(.*?_|V)?QFN-(16|20|24|28|40)(-|_|$)', 270)]
# JLCPCB's preview and machines use the LCSC part's own EasyEDA footprint, whose zero turn and origin can differ from
# both KiCad's and the table above (even for one package: EasyEDA's SOT-23s marked -BR sit 180 from KiCad's, -BL ones
# -90). Found by laying each LCSC part's EasyEDA footprint over the board's pads and pin numbers (jlccheck.py,
# 2026-12-30). By LCSC number: (turn added, (dx, dy) mm moved, in the footprint's own frame: x right,
# y up at KiCad's zero turn). Takes the place of ROTATIONS for that part. A new LCSC part: check its turn in the preview.
JLC_FIX = {
  'C464564': (180, (0, -0.424)),  # USB-A UE27AC54100: EasyEDA's opening faces the other way
  'C4991872': (-90, (0, 0.15)),  # jack SJ-3523-SMT: EasyEDA's opening faces left
  'C114218': (0, (-0.075, 0.175)),  # microSD DM3AT
  'C3020560': (0, (0, 0.166)),  # USB-C USB4105
  'C160403': (0, (0, 0.062)),  # JST SH 3-pin
  'C14308': (180, (0, 0)), 'C16338': (180, (0, 0)), 'C53444': (180, (0, 0)), 'C701720': (180, (0, 0)),  # SOT-23 -BR
  'C181752': (180, (0, 0)),  # TPS2069C SOT-23-5 -BR (the AP2112K's is -BL: the table's -90)
  'C16251': (-90, (0, 0)),  # USB2514B QFN-36: EasyEDA's pin 1 bottom left
  'C179677': (-90, (0, 0)),  # TLV320DAC3100 QFN-32: as above
  'C326872': (-90, (0, 0)),  # 10k array (its EasyEDA pins match KiCad's at -90; the 220 array's either way)
}
# JLCPCB's fees (its price page, 2026-12-27, as plans/next.md): setup and stencil a side, an extended part's feeder,
# through-hole joints by hand, SMT joints
FEES = dict(setup=25.56, stencil=8.21, extended=1.53, tht_base=3.58, tht_joint=0.0164, smt_joint=0.0016)

def natural(ref):
  m = re.match(r'([A-Za-z#]+)(\d+)', ref)
  return (m.group(1), int(m.group(2))) if m else (ref, 0)

def expand(refs):
  out = []
  for part in re.split(r'[,\s]+', refs.strip()):
    m = re.fullmatch(r'([A-Z]+)(\d+)-(?:[A-Z]+)?(\d+)', part)
    if m: out += ['%s%d' % (m.group(1), i) for i in range(int(m.group(2)), int(m.group(3)) + 1)]
    elif part: out.append(part)
  return out

def read_parts(path):
  """parts.csv rows as dicts with the same keys for both boards' files"""
  rows = []
  with open(path, encoding='utf-8') as f:
    for r in csv.DictReader(f):
      refs = (r.get('refs') or '').strip()
      if not refs or refs.startswith('('): continue  # not on the board (switches, cable, case)
      row = dict(refs=expand(refs), what=r.get('what') or r.get('part') or '', maker=r.get('maker') or '', mpn=r.get('mpn') or '',
        digikey=r.get('digikey') or r.get('digikey_pn') or '', lcsc=(r.get('lcsc') or '').strip(), lcsc_mpn=r.get('lcsc_mpn') or '',
        alt=r.get('alt') or r.get('notes') or '', dnp=(r.get('dnp') or '').strip().upper() == 'DNP')
      if not re.fullmatch(r'\d+-[\w.-]+-ND', row['digikey']): row['digikey'] = ''  # notes, not numbers
      if all(x.startswith(NOT_PARTS) for x in row['refs']): continue
      rows.append(row)
  return rows

def pads_centre(f, pads):
  xs, ys = [], []
  for p in pads:
    bb = p.GetBoundingBox(); xs += [bb.GetLeft(), bb.GetRight()]; ys += [bb.GetTop(), bb.GetBottom()]
  return pcbnew.ToMM((min(xs) + max(xs)) / 2), pcbnew.ToMM((min(ys) + max(ys)) / 2)

def placement(f):
  """(x, y, side, rotation as KiCad's, footprint name) for JLCPCB"""
  smd = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
  side = 'Bottom' if f.IsFlipped() else 'Top'
  pads = [p for p in f.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH] or list(f.Pads())
  if smd:
    sides = {('Bottom' if p.IsOnLayer(pcbnew.B_Cu) and not p.IsOnLayer(pcbnew.F_Cu) else 'Top') for p in smd}
    if len(sides) == 1 and sides != {side}:  # a socket's pads under a top footprint
      side = sides.pop(); pads = smd
  x, y = pads_centre(f, pads)
  return x, y, side, f.GetOrientationDegrees(), f.GetFPID().GetUniStringLibItemName()

def legs(f):
  """a footprint's soldered through-hole pads: numbered, plated, drilled 0.5 mm or more (smaller ones are vias, as U1's)"""
  return [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetNumber() and p.GetDrillSize().x >= pcbnew.FromMM(0.5)]

def mount(f):
  """SMD, THT, or SMD+THT (SMD parts with soldered legs: the USB-C and HDMI shells; the key board's sockets: SMD)"""
  th = bool(legs(f))
  sm = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in f.Pads())
  return 'SMD+THT' if th and sm and not f.GetReference().startswith('SW') else 'THT' if th and not sm else 'SMD'

def jlc_rotation(name, rot, side, lcsc=''):
  off = JLC_FIX[lcsc][0] if lcsc in JLC_FIX else next((o for pat, o in ROTATIONS if re.search(pat, name)), 0)
  r = (180 - rot + off) if side == 'Bottom' else (rot + off)
  return round(r % 360, 2), off

def jlc_shift(lcsc, rot, side):
  """JLC_FIX's move for an LCSC part, turned with the part, in the Gerbers' frame (y up; the bottom seen from the top: x mirrored)"""
  dx, dy = JLC_FIX.get(lcsc, (0, (0, 0)))[1]
  if side == 'Bottom': dx = -dx
  a = math.radians(rot)
  return dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)

def gerbers(spec, name, out):
  g = os.path.join(out, 'gerbers')
  if os.path.isdir(g): shutil.rmtree(g)
  os.makedirs(g)
  run = lambda *a: subprocess.run([CLI] + list(a), check=True, capture_output=True, text=True)
  run('pcb', 'export', 'gerbers', '--layers', spec['layers'], '--check-zones', '--subtract-soldermask', '-o', g + os.sep, spec['pcb'])
  run('pcb', 'export', 'drill', '--format', 'excellon', '--drill-origin', 'absolute', '--excellon-units', 'mm',
    '--excellon-separate-th', '-o', g + os.sep, spec['pcb'])
  z = os.path.join(out, name + '-gerbers.zip')
  with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for fn in sorted(os.listdir(g)): zf.write(os.path.join(g, fn), fn)
  return z, sorted(os.listdir(g))

def write_csv(path, header, rows):
  with open(path, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f); w.writerow(header); w.writerows(rows)

def write_xlsx(path, header, rows):
  """a one-sheet .xlsx (the least of Office Open XML that Excel, LibreOffice and MacroFab read): ints as numbers,
  everything else as text; dated 1980 inside, so the same rows make the same bytes"""
  esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
  col = lambda i: (col(i // 26 - 1) if i >= 26 else '') + chr(65 + i % 26)
  strings, index = [], {}
  def cell(r, i, v):
    if isinstance(v, int): return '<c r="%s%d"><v>%d</v></c>' % (col(i), r, v)
    if v not in index: index[v] = len(strings); strings.append(v)
    return '<c r="%s%d" t="s"><v>%d</v></c>' % (col(i), r, index[v])
  body = ''.join('<row r="%d">%s</row>' % (r, ''.join(cell(r, i, v) for i, v in enumerate(row)))
    for r, row in enumerate([header] + rows, start=1))
  main, rel = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
  ct = 'application/vnd.openxmlformats-officedocument.spreadsheetml.'
  head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
  parts = {
    '[Content_Types].xml': '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/xl/workbook.xml" ContentType="%ssheet.main+xml"/>'
      '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="%sworksheet+xml"/>'
      '<Override PartName="/xl/sharedStrings.xml" ContentType="%ssharedStrings+xml"/></Types>' % (ct, ct, ct),
    '_rels/.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % rel,
    'xl/workbook.xml': '<workbook xmlns="%s" xmlns:r="%s"><sheets><sheet name="BOM" sheetId="1" r:id="rId1"/></sheets></workbook>' % (main, rel),
    'xl/_rels/workbook.xml.rels': '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/>'
      '<Relationship Id="rId2" Type="%s/sharedStrings" Target="sharedStrings.xml"/></Relationships>' % (rel, rel),
    'xl/worksheets/sheet1.xml': '<worksheet xmlns="%s"><sheetData>%s</sheetData></worksheet>' % (main, body),
    'xl/sharedStrings.xml': '<sst xmlns="%s" count="%d" uniqueCount="%d">%s</sst>' % (main, len(strings), len(strings),
      ''.join('<si><t xml:space="preserve">%s</t></si>' % esc(s) for s in strings)),
  }
  with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
    for name, xml in parts.items(): zf.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), head + xml, zipfile.ZIP_DEFLATED)

def package(name):
  spec = BOARDS[name]; out = spec['out']; os.makedirs(out, exist_ok=True)
  zipped, files = gerbers(spec, name, out)
  stamp = lambda t: time.strftime('%Y-%m-%d %H:%M', time.localtime(t))
  lines = ['%s: %s' % (name, os.path.relpath(spec['pcb'], HERE)),
    'made %s from the board saved %s (if the board is newer than this, run fab.py again)' % (stamp(time.time()), stamp(os.path.getmtime(spec['pcb']))),
    'gerbers: %s (%s)' % (os.path.basename(zipped), ', '.join(files))] + NOTES[name]
  if not spec['parts']:
    open(os.path.join(out, name + '-summary.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines)); return
  b = pcbnew.LoadBoard(spec['pcb'])
  fps = {f.GetReference(): f for f in b.GetFootprints()}
  parts = [r for r in fps if not r.startswith(NOT_PARTS)]
  rows = read_parts(spec['parts'])
  seen, errors = {}, []
  for i, row in enumerate(rows):
    for ref in row['refs']:
      if ref not in fps: errors.append('%s in parts.csv is not on the board' % ref)
      if ref in seen: errors.append('%s in two rows of parts.csv' % ref)
      seen[ref] = i
  errors += ['%s (%s) is on the board but in no row of parts.csv' % (r, fps[r].GetValue()) for r in sorted(parts, key=natural) if r not in seen]
  for r, i in seen.items():
    if r in fps and fps[r].IsDNP() != rows[i]['dnp']: errors.append('%s: DNP on the board %s, in parts.csv %s' % (r, fps[r].IsDNP(), rows[i]['dnp']))
  if errors: sys.exit('\n'.join(['%s: parts.csv and the board disagree:' % name] + errors))
  # the BOMs
  jlc_bom, us_bom, any_bom, cpl, any_cpl, xyrs, checks = [], [], [], [], [], [], []
  for n, row in enumerate(sorted(rows, key=lambda r: natural(sorted(r['refs'], key=natural)[0])), start=1):
    refs = sorted(row['refs'], key=natural)
    fpname = fps[refs[0]].GetFPID().GetUniStringLibItemName()
    values = {fps[r].GetValue() for r in refs}
    us_bom.append([n, len(refs), ' '.join(refs), row['maker'], row['mpn'], row['what'],
      row['digikey'] or 'https://www.digikey.com/en/products/result?keywords=' + row['mpn'],
      row['lcsc'], 'DNP' if row['dnp'] else '', row['alt']])
    any_bom.append([n, ','.join(refs), len(refs), row['maker'], row['mpn'], row['what'], fpname,
      'DNS' if row['dnp'] else mount(fps[refs[0]]), row['digikey'], row['lcsc'], row['alt']])
    if row['dnp']: continue
    if not row['lcsc']: checks.append('no LCSC number: ' + ' '.join(refs)); continue
    # the comment: a passive's value, else the part number JLCPCB fits; rows with one LCSC number are one line
    comment = values.pop() if len(values) == 1 and refs[0][0] in 'RCL' else (row['lcsc_mpn'] or row['mpn'])
    same = next((j for j in jlc_bom if j[3] == row['lcsc']), None)
    if same: same[1] = ','.join(sorted(same[1].split(',') + refs, key=natural))
    else: jlc_bom.append([comment, ','.join(refs), fpname, row['lcsc']])
  # placement: every fitted part with an LCSC number
  fitted = {r: row['lcsc'] for row in rows if not row['dnp'] and row['lcsc'] for r in row['refs']}
  review, offsets, sides = [], {}, {'Top': 0, 'Bottom': 0}
  tht_joints = smd_joints = 0
  for ref in sorted(fitted, key=natural):
    f = fps[ref]
    x, y, side, rot, fpn = placement(f)
    lcsc = fitted[ref]
    r, off = jlc_rotation(fpn, rot, side, lcsc)
    sx, sy = jlc_shift(lcsc, rot, side)
    if off or sx or sy:
      label = re.sub(r'_.*', '', fpn) if fpn.startswith(('SOT', 'SOIC', 'QFN')) else fpn
      if lcsc in JLC_FIX: label += ' ' + lcsc
      offsets.setdefault('%s %+d%s' % (label, off, ' moved %.2f mm' % math.hypot(sx, sy) if sx or sy else ''), []).append(ref)
    cpl.append([ref, '%.4fmm' % (x + sx), '%.4fmm' % (-y + sy), side, '%g' % r])
    sides[side] += 1
    th = legs(f)
    sm = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if th and not sm: tht_joints += len(th)  # a through-hole part, soldered by hand
    else: smd_joints += len(sm)
    if th and sm and not ref.startswith('SW'): tht_joints += len(th)  # SMD parts with soldered legs (USB-C, HDMI shells)
  # the other makers' placement: KiCad's rotation, every fitted part (any CSV), every part (MacroFab's XYRS)
  edge = b.GetBoardEdgesBoundingBox()
  left, bottom = pcbnew.ToMM(edge.GetLeft()), pcbnew.ToMM(edge.GetBottom())
  mils = lambda mm: '%.2f' % (mm / 0.0254)
  for ref in sorted((r for r in seen if r in fps), key=natural):
    f, row = fps[ref], rows[seen[ref]]
    x, y, side, rot, fpn = placement(f)
    if not row['dnp']: any_cpl.append([ref, fpn, '%.4fmm' % x, '%.4fmm' % -y, side, '%g' % round(rot % 360, 2), f.GetValue()])
    smd = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    pads = smd if side != ('Bottom' if f.IsFlipped() else 'Top') else [p for p in f.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    bb = [p.GetBoundingBox() for p in pads] or [f.GetBoundingBox()]
    w = pcbnew.ToMM(max(q.GetRight() for q in bb) - min(q.GetLeft() for q in bb))
    h = pcbnew.ToMM(max(q.GetBottom() for q in bb) - min(q.GetTop() for q in bb))
    xyrs.append([ref, mils(x - left), mils(bottom - y), '%g' % round(rot % 360, 2), 2 if side == 'Bottom' else 1,
      2 if mount(f) == 'THT' else 1, mils(w), mils(h), f.GetValue(), fpn, 0 if row['dnp'] else 1, row['mpn']])
  write_csv(os.path.join(out, name + '-cpl-jlc.csv'), ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)
  write_csv(os.path.join(out, name + '-cpl.csv'), ['Designator', 'Footprint', 'Mid X', 'Mid Y', 'Layer', 'Rotation', 'Comment'], any_cpl)
  write_csv(os.path.join(out, name + '-bom.csv'), ['Item #', 'Designator', 'Qty', 'Manufacturer', 'Mfg Part #',
    'Description / Value', 'Package/Footprint', 'Type', 'Digi-Key Part #', 'LCSC Part #', 'Your Instructions / Notes'], any_bom)
  # MacroFab reads every line not starting with '#' as a part: the column names go on a '#' line, as its example.XYRS
  field = lambda v: re.sub(r'\s', ' ', str(v))  # no tabs or line ends inside a field
  with open(os.path.join(out, name + '.XYRS'), 'w', encoding='utf-8', newline='\n') as fx:
    fx.write('#%s placement and parts for MacroFab: mils from the board\'s bottom-left corner, degrees\n' % name)
    fx.write('#' + '\t'.join(['Designator', 'X-Loc', 'Y-Loc', 'Rotation', 'Side', 'Type', 'X-Size', 'Y-Size', 'Value',
      'Footprint', 'Populate', 'MPN']) + '\n')
    fx.writelines('\t'.join(field(v) for v in r) + '\n' for r in xyrs)
  write_xlsx(os.path.join(out, name + '-macrofab-bom.xlsx'), ['Designator', 'Value', 'Package', 'Populate', 'MPN'],
    [[r[0], r[8], r[9], r[10], r[11]] for r in xyrs])
  write_csv(os.path.join(out, name + '-bom-jlc.csv'), ['Comment', 'Designator', 'Footprint', 'LCSC Part #'], jlc_bom)
  write_csv(os.path.join(out, name + '-bom-us.csv'), ['Item', 'Qty', 'Designators', 'Manufacturer', 'MPN', 'Description',
    'Digi-Key (part number, or a search by MPN)', 'LCSC', 'DNP', 'Alternate / notes'], us_bom)
  # checks: every SMD footprint that is a fitted part is in the CPL, once
  smd_fps = [r for r in parts if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in fps[r].Pads())
    and not fps[r].IsDNP()]
  in_cpl = [c[0] for c in cpl]
  missing = sorted(set(smd_fps) - set(in_cpl), key=natural)
  if missing or len(in_cpl) != len(set(in_cpl)): sys.exit('%s: CPL misses %s or repeats a part' % (name, missing))
  kinds = {}
  for ref in in_cpl: kinds[natural(ref)[0]] = kinds.get(natural(ref)[0], 0) + 1
  lines += ['parts.csv lines: %d (%d JLC BOM lines, %d DNP); placed parts: %d (top %d, bottom %d); every SMD part placed: yes'
      % (len(rows), len(jlc_bom), sum(r['dnp'] for r in rows), len(cpl), sides['Top'], sides['Bottom']),
    'by type: ' + ', '.join('%s %d' % kv for kv in sorted(kinds.items())),
    'joints: SMT %d, through-hole (by hand) %d' % (smd_joints, tht_joints),
    'JLC turns and moves applied (JLCKicadTools table; JLC_FIX by LCSC number): ' + ('; '.join('%s: %s' % (k, ' '.join(v)) for k, v in sorted(offsets.items())) or 'none')]
  lines += ['files: JLCPCB %(n)s-gerbers.zip, %(n)s-bom-jlc.csv, %(n)s-cpl-jlc.csv; PCBWay and other assemblers %(n)s-gerbers.zip, '
    '%(n)s-bom.csv, %(n)s-cpl.csv (KiCad rotations: no JLC offsets); MacroFab %(n)s-gerbers.zip, %(n)s.XYRS, %(n)s-macrofab-bom.xlsx' % dict(n=name),
    'other makers: %d placed (every fitted part, through-hole too), %d BOM lines' % (len(any_cpl), len(any_bom))]
  lines += checks
  open(os.path.join(out, name + '-summary.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
  print('\n'.join(lines))

def main():
  want = sys.argv[1:] or list(BOARDS)
  for name in want: package(name)

if __name__ == '__main__':
  main()
