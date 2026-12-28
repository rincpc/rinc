"""The order package: Gerbers and drill files (zipped), JLCPCB's placement (CPL) and BOM, and a US BOM
(MPN, maker, Digi-Key) for the Rinc board, the key board and its plate. Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" fab.py [rinc] [keyboard] [plate]   (none: all three)

Writes into out/fab/ beside each board (hardware/board/out/fab, hardware/keyboard/out/fab; out/ is not in git):
  NAME-gerbers.zip    the copper, mask, paste, silk and outline Gerbers (Protel names) and Excellon drill files
  NAME-cpl-jlc.csv    Designator, Mid X, Mid Y, Layer, Rotation (JLCPCB's columns), every fitted part
  NAME-bom-jlc.csv    Comment, Designator, Footprint, LCSC Part # (JLCPCB's columns), fitted parts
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
differs (ROTATIONS: the community table JLCKicadTools/kicad-jlcpcb-tools use); the bottom side as KiBot's
JLCPCB setting, 180 - angle + offset. JLCPCB shows each part on the board before it places it: check the
preview for the parts listed in the summary."""
import csv, math, os, re, shutil, subprocess, sys, zipfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KB = os.path.join(HERE, '..', 'keyboard')
CLI = os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe' if os.name == 'nt' else 'kicad-cli')
BOARDS = {
  'rinc': dict(pcb=os.path.join(HERE, 'rinc-board.kicad_pcb'), parts=os.path.join(HERE, 'parts.csv'), out=os.path.join(HERE, 'out', 'fab'),
    layers='F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
  'keyboard': dict(pcb=os.path.join(KB, 'keyboard.kicad_pcb'), parts=os.path.join(KB, 'parts.csv'), out=os.path.join(KB, 'out', 'fab'),
    layers='F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
  'plate': dict(pcb=os.path.join(KB, 'plate.kicad_pcb'), parts=None, out=os.path.join(KB, 'out', 'fab'),
    layers='F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'),
}
NOTES = {
  'rinc': ['order: 4 layers, 1.6 mm, impedance control JLC04161H-7628, ENIG (or HASL lead-free), vias epoxy filled and capped '
      '(vias in U1, U4, U12 pads), 0.12 mm stencil (the microSD); assembly Standard, top side only',
    'through-hole by hand: J5 J6 J9 J10 (USB-A) and the shell legs of J1 (USB-C) and J3 (HDMI)',
    'check in JLC\'s preview: U1 (Raspberry Pi\'s footprint), U4 (QFN-36) and U12 (QFN-32) pin 1 (no table row for them), '
      'Q2 (SOIC +270), the SOT-23s (-90), RN1-RN3 (+90), D1-D4 and the LED D2 polarity, J1 J3 J7 J8 centres, SW1 SW2'],
  'keyboard': ['order: 2 layers, 1.6 mm, HASL lead-free; assembly Standard, BOTTOM side only: every placed part is underneath '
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

def jlc_rotation(name, rot, side):
  off = next((o for pat, o in ROTATIONS if re.search(pat, name)), 0)
  r = (180 - rot + off) if side == 'Bottom' else (rot + off)
  return round(r % 360, 2), off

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

def package(name):
  spec = BOARDS[name]; out = spec['out']; os.makedirs(out, exist_ok=True)
  zipped, files = gerbers(spec, name, out)
  lines = ['%s: %s' % (name, os.path.relpath(spec['pcb'], HERE)), 'gerbers: %s (%s)' % (os.path.basename(zipped), ', '.join(files))] + NOTES[name]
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
  jlc_bom, us_bom, cpl, checks = [], [], [], []
  extended = []
  for n, row in enumerate(sorted(rows, key=lambda r: natural(sorted(r['refs'], key=natural)[0])), start=1):
    refs = sorted(row['refs'], key=natural)
    fpname = fps[refs[0]].GetFPID().GetUniStringLibItemName()
    values = {fps[r].GetValue() for r in refs}
    us_bom.append([n, len(refs), ' '.join(refs), row['maker'], row['mpn'], row['what'],
      row['digikey'] or 'https://www.digikey.com/en/products/result?keywords=' + row['mpn'],
      row['lcsc'], 'DNP' if row['dnp'] else '', row['alt']])
    if row['dnp']: continue
    if not row['lcsc']: checks.append('no LCSC number: ' + ' '.join(refs)); continue
    # the comment: a passive's value, else the part number JLCPCB fits; rows with one LCSC number are one line
    comment = values.pop() if len(values) == 1 and refs[0][0] in 'RCL' else (row['lcsc_mpn'] or row['mpn'])
    same = next((j for j in jlc_bom if j[3] == row['lcsc']), None)
    if same: same[1] = ','.join(sorted(same[1].split(',') + refs, key=natural))
    else: jlc_bom.append([comment, ','.join(refs), fpname, row['lcsc']])
  # placement: every fitted part with an LCSC number
  fitted = {r for row in rows if not row['dnp'] and row['lcsc'] for r in row['refs']}
  review, offsets, sides = [], {}, {'Top': 0, 'Bottom': 0}
  tht_joints = smd_joints = 0
  for ref in sorted(fitted, key=natural):
    f = fps[ref]
    x, y, side, rot, fpn = placement(f)
    r, off = jlc_rotation(fpn, rot, side)
    if off: offsets.setdefault('%s %+d' % (re.sub(r'_.*', '', fpn) if fpn.startswith(('SOT', 'SOIC', 'QFN')) else fpn, off), []).append(ref)
    cpl.append([ref, '%.4fmm' % x, '%.4fmm' % -y, side, '%g' % r])
    sides[side] += 1
    th = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetNumber()]
    sm = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if th and not sm: tht_joints += len(th)  # a through-hole part, soldered by hand
    else: smd_joints += len(sm)
    if th and sm and not ref.startswith('SW'): tht_joints += len(th)  # SMD parts with soldered legs (USB-C, HDMI shells)
  write_csv(os.path.join(out, name + '-cpl-jlc.csv'), ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)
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
    'rotation offsets applied (JLCKicadTools table): ' + ('; '.join('%s: %s' % (k, ' '.join(v)) for k, v in sorted(offsets.items())) or 'none')]
  lines += checks
  open(os.path.join(out, name + '-summary.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
  print('\n'.join(lines))

def main():
  want = sys.argv[1:] or list(BOARDS)
  for name in want: package(name)

if __name__ == '__main__':
  main()
