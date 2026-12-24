"""An EAGLE schematic's nets, each part.pin with the part's value (as the Fruit Jam's, in Adafruit's repo):
python -I eaglenets.py board.sch [net regex]"""
import re, sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
pat = re.compile(sys.argv[2] if len(sys.argv) > 2 else '.')
parts = {p.get('name'): ((p.get('value') or '') + ' ' + (p.get('deviceset') or '')).strip() for p in root.iter('part')}
gates = {}
for pr in root.iter('pinref'): gates.setdefault(pr.get('part'), set()).add(pr.get('gate'))
nets = {}
for net in root.iter('net'):
  for pr in net.iter('pinref'):
    gate = '(%s)' % pr.get('gate') if len(gates[pr.get('part')]) > 1 else ''  # a part of several gates (a resistor pack)
    nets.setdefault(net.get('name'), set()).add('%s.%s%s' % (pr.get('part'), pr.get('pin'), gate))
for name in sorted(nets):
  if pat.search(name):
    print(name + ': ' + '  '.join(sorted('%s[%s]' % (n, parts.get(n.split('.')[0], '')) for n in nets[name])))
