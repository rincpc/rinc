"""Builds the key board's schematic (keyboard.md section 1): the 5 x 15 matrix, a diode a key, a white
reverse-mount LED and its resistor under each switch, one 74HC595 (rows, two indicators) and two 74HC165s
(columns), the backlight's MOSFET, three indicator LEDs, 100 ohm on each signal at the connector, and two
connectors: the production 12-pin JST SH (keyboard.md's pin-out) and, for M1, a right-angle 1x10 2.54 mm
header in the Rinc board's J2 order (a plain 10-way female-female jumper cable between them: no soldering).

  python board.py   (then kicad-cli sch erc keyboard.kicad_sch)

Written with the Rinc board's sheet writer (../board/sheetgen.py, kicadlib.py): every pin a short wire
ending in a global label or power symbol. Sheets: logic, and one per key row."""
import os, sys, uuid as uuidlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'board'))
from kicadlib import Sym, dump  # noqa: E402  (the Rinc board's, reused as they are)
from sheetgen import Sheet, Part, sheet_symbol  # noqa: E402
sys.path.insert(0, HERE)
import layout  # noqa: E402

PROJECT = 'keyboard'
NS = uuidlib.UUID('6f1c8a52-3d1e-4c47-9b0e-4b4559000000')
R0402 = 'Resistor_SMD:R_0402_1005Metric'
C0402 = 'Capacitor_SMD:C_0402_1005Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
LED_REV = 'keyboard:LED_LiteOn_C230_ReverseMount_1206'
SOIC16 = 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'
SWITCH_FP = 'keyboard:Kailh_Choc_V2_HotSwap_PTH'
# one resistor value for both (fewer BOM lines): the white LTW-C230DS ~2.9 V at 4 mA (its data sheet's Fig. 2;
# 2.8-3.6 V at 20 mA by bin), so (5.0 - 2.9) / 560 = 3.75 mA a key (3.4-4.1 mA over the bins and VBUS
# 5.0-5.25); the yellow-green LTST-C230KGKT ~1.85 V at 2-3 mA, so (3.3 - 1.85) / 560 = 2.6 mA an indicator
BL_R = '560'
IND_R = '560'
BL_LED, IND_LED = 'LTW-C230DS', 'LTST-C230KGKT'

class Numbers:
  def __init__(self, start): self.n = dict(start)
  def __call__(self, kind):
    self.n[kind] += 1; return '%s%d' % (kind, self.n[kind])
num = Numbers({'R': 100, 'C': 0, 'U': 0, 'Q': 0, 'LED': 100})

def R(value, a, b, desc='', fp=R0402):
  return Part(num('R'), 'Device:R', value, fp, {'1': a, '2': b}, desc=desc)

def C(value, a, b='GND', desc='', fp=C0402):
  return Part(num('C'), 'Device:C', value, fp, {'1': a, '2': b}, desc=desc)

def key_parts(k, n):
  """a key's switch, diode, LED and the LED's resistor; its stabilizer's cut-out"""
  row, col = 'ROW%d' % k['row'], 'COL%d' % k['col']
  mid = 'KD%d' % n; lk = 'LK%d' % n
  parts = [
    Part('SW%d' % n, 'Switch:SW_Push', k['legend'], SWITCH_FP, {'1': row, '2': mid},
      desc='%s (row %d, column %d): Choc v2 in a hot-swap socket' % (k['legend'], k['row'], k['col'])),
    Part('D%d' % n, 'Device:D', '1N4148W', 'Diode_SMD:D_SOD-123', {'2': mid, '1': col},
      desc='the key\'s diode: row (driven high) to column (pulled down)'),
    Part('LED%d' % n, 'Device:LED', BL_LED, LED_REV, {'2': 'VBUS', '1': lk},
      desc='backlight: white, reverse-mount (Lite-On LTW-C230DS), under the switch\'s LED window'),
    Part('R%d' % n, 'Device:R', BL_R, R0402, {'1': lk, '2': 'BL_K'}, desc='backlight: ~3.75 mA from 5 V'),
  ]
  if k['stab']:
    parts.append(Part('ST%d' % n, 'Mechanical:MountingHole', 'stab %gu' % k['w'], 'keyboard:Stab_Cutout_%gu' % k['w'], {},
      desc='%s\'s stabilizer: the key board\'s cut-outs for its housings' % k['legend']))
  return parts

def logic():
  q = {'15': 'ROW0', '1': 'ROW1', '2': 'ROW2', '3': 'ROW3', '4': 'ROW4', '5': 'IND_CAPS', '6': 'IND_SD', '7': 'NC',
    '9': 'NC', '12': 'LATCH', '14': 'ROW_DATA', '11': 'CLK', '16': '+3V3', '8': 'GND', '13': 'GND', '10': '+3V3'}
  def sr165(ref, base, ds, q7):
    nets = {'2': 'CLK', '10': ds, '8': 'GND', '9': q7, '16': '+3V3', '15': 'GND', '1': 'LATCH', '7': 'NC'}
    for i, pin in enumerate(('11', '12', '13', '14', '3', '4', '5', '6')):
      c = base + i
      nets[pin] = 'COL%d' % c if c < layout.COLS else 'COL_SPARE'
    return Part(ref, '74xx:74HC165', '74HC165D', SOIC16, nets,
      desc='columns %d-%d in: loaded while LATCH is low, shifted out on CLK' % (base, min(base + 7, layout.COLS - 1)))
  parts = [
    Part('U1', '74xx:74HC595', '74HC595D', SOIC16, q,
      desc='rows 0-4 driven high one at a time, Caps Lock and microSD LEDs; latched on LATCH\'s rising edge'),
    sr165('U2', 0, 'COL_SER', 'COL_Q'), sr165('U3', 8, 'GND', 'COL_SER'),
    C('100n', '+3V3', desc='U1'), C('100n', '+3V3', desc='U2'), C('100n', '+3V3', desc='U3'),
    C('10u', '+3V3', desc='the logic\'s bulk, at the connector', fp=C0603),
    C('10u', 'VBUS', desc='the backlight\'s 5 V, at the connector', fp=C0603),
  ]
  for i in range(4):  # the columns' pull-downs: 10k each, in 4 arrays
    nets = {}
    for j, (a, b) in enumerate((('1', '8'), ('2', '7'), ('3', '6'), ('4', '5'))):
      c = 4 * i + j
      nets[a] = 'COL%d' % c if c < layout.COLS else 'COL_SPARE'; nets[b] = 'GND'
    parts.append(Part(num('R'), 'Device:R_Pack04', '10k', 'Resistor_SMD:R_Array_Convex_4x0603', nets,
      desc='columns pulled down (10k): 0.33 mA a pressed key'))
  # 100 ohm on each signal at the connector (keyboard.md: ESD)
  parts += [R('100', 'CLK_C', 'CLK', 'series, ESD'), R('100', 'LATCH_C', 'LATCH', 'series, ESD'),
    R('100', 'ROW_DATA_C', 'ROW_DATA', 'series, ESD'), R('100', 'COL_DATA_C', 'COL_Q', 'series, ESD'),
    R('100', 'BL_PWM_C', 'BL_PWM', 'series: the MOSFET\'s gate'),
    R('100k', 'BL_PWM', 'GND', 'the backlight dark while the Rinc is off (VBUS still there)')]
  parts.append(Part('Q1', 'Transistor_FET:AO3400A', 'AO3400A', 'Package_TO_SOT_SMD:SOT-23',
    {'1': 'BL_PWM', '2': 'GND', '3': 'BL_K'}, desc='the backlight\'s low side: 68 LEDs, up to ~0.3 A; PWM ~25 kHz from GPIO 28'))
  # indicators (keyboard.md: power from +3V3, Caps and microSD from the '595), reverse-mount like the backlight
  for name, net in (('power', '+3V3'), ('Caps Lock', 'IND_CAPS'), ('microSD', 'IND_SD')):
    a = 'IA_' + name.split()[0].upper()
    parts += [R(IND_R, net, a, 'indicator: %s' % name),
      Part(num('LED'), 'Device:LED', IND_LED, LED_REV, {'2': a, '1': 'GND'},
        desc='indicator: %s; under a light pipe in the top shell\'s back border' % name)]
  jst = {str(p): n for p, n in zip(range(1, 13), ('VBUS', 'VBUS', 'GND', 'GND', '+3V3', 'CLK_C', 'GND', 'LATCH_C',
    'ROW_DATA_C', 'COL_DATA_C', 'BL_PWM_C', 'NC'))}
  jst['MP'] = 'GND'
  parts.append(Part('J1', 'Connector_Generic_MountingPin:Conn_01x12_MountingPin', 'SM12B-SRSS-TB',
    'Connector_JST:JST_SH_SM12B-SRSS-TB_1x12-1MP_P1.00mm_Horizontal', jst,
    desc='production: the Rinc revision\'s 12-pin (keyboard.md\'s pin-out; pin 12, PWR_KEY, unused: no power key here)'))
  parts.append(Part('J2', 'Connector_Generic:Conn_01x10', 'M1 header', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Horizontal',
    {'1': '+3V3', '2': 'CLK_C', '3': 'LATCH_C', '4': 'ROW_DATA_C', '5': 'COL_DATA_C', '6': 'BL_PWM_C', '7': 'NC', '8': 'NC',
     '9': 'VBUS', '10': 'GND'},
    desc='M1: the Rinc board\'s J2 order (1 +3V3, 2 GPIO0, 3 GPIO3, 4 GPIO23, 5 GPIO25, 6 GPIO28, 7 GPIO29, 8 RUN, 9 VBUS, '
      '10 GND), a 10-way female-female jumper cable to a right-angle header fitted there'))
  parts += [Part('#FLG1', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'VBUS'}, desc='VBUS comes in on the connectors'),
    Part('#FLG2', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': '+3V3'}, desc='+3V3 comes in on the connectors'),
    Part('#FLG3', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, desc='GND comes in on the connectors')]
  return 'The scan logic, the backlight switch, indicators and connectors (keyboard.md section 1)', parts

def rows():
  ks = layout.keys()
  out = []
  for r in range(5):
    parts = []
    for n, k in enumerate(ks, start=1):
      if k['row'] == r: parts += key_parts(k, n)
    out.append(('row%d' % r, 'Key row %d: switches, diodes, backlight' % r, parts))
  return out

def root(boxes, root_uuid):
  head = [Sym('kicad_sch'), [Sym('version'), Sym('20260306')], [Sym('generator'), 'eeschema'],
    [Sym('generator_version'), '10.0'], [Sym('uuid'), root_uuid], [Sym('paper'), 'A4'],
    [Sym('title_block'), [Sym('title'), 'Rinc keyboard: key board'], [Sym('date'), '2026-12-27'], [Sym('rev'), 'A'],
      [Sym('company'), 'Context Free LLC'], [Sym('comment'), 1, 'CC0. Written by board.py (keyboard.md)']],
    [Sym('lib_symbols')]]
  tail = [[Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]], [Sym('embedded_fonts'), Sym('no')]]
  return dump(head + boxes + tail) + '\n'

def main():
  root_uuid = str(uuidlib.uuid5(NS, 'root'))
  blocks = [('logic',) + logic()] + rows()
  boxes = []
  for page, (name, title, parts) in enumerate(blocks, start=2):
    su = str(uuidlib.uuid5(NS, name))
    sheet = Sheet(PROJECT, '/%s/%s' % (root_uuid, su), title, paper='A2')
    sheet.text(title)
    for p in parts: sheet.add(p)
    with open(os.path.join(HERE, name + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as f:
      f.write(sheet.dump(str(uuidlib.uuid5(NS, name + '.file'))))
    boxes.append(sheet_symbol(name, name + '.kicad_sch', 20 + (page - 2) * 45, 60, page, PROJECT, root_uuid, su))
  with open(os.path.join(HERE, PROJECT + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(root(boxes, root_uuid))
  for name, body in (('fp-lib-table', '(fp_lib_table\n  (version 7)\n  (lib (name "keyboard") (type "KiCad") (uri "${KIPRJMOD}/keyboard.pretty") (options "") (descr "The keyboard\'s own footprints (footprints.py)")))\n'),):
    with open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n') as f: f.write(body)
  print('wrote keyboard.kicad_sch and', ', '.join(b[0] + '.kicad_sch' for b in blocks))

if __name__ == '__main__':
  main()
