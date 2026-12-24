"""Routes rinc-board.kicad_pcb with Freerouting, after place.py: once, as a start for checking by hand
(a routed board is marked, the text variable RINC_ROUTED, and refused after).
Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" route.py [passes] [--hdmi-only]

- The inner layers made planes (In1 GND, In2 +3V3: power layers, so the router reaches them by vias);
  net classes: power wider (VBUS 0.5 mm, the 3.3 and 1.8 V 0.4), the rest 0.2 mm, 0.15 apart.
- The board out as Specctra DSN, Freerouting on it (Java 25 and its jar, found under ~/.local), its
  session back in, the planes refilled, saved.

Needs ~/.local/jdk-25*/bin/java.exe (Freerouting 2.6 is built for Java 25) and
~/.local/freerouting/freerouting-*.jar."""
import glob, os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'rinc-board.kicad_pcb')
HOME = os.path.expanduser('~')
POWER = {'VBUS': 0.5, 'VBUS_A': 0.5, 'VBUS_B': 0.5, 'HDMI_5V': 0.3, '+3V3': 0.4, '+1V8': 0.4, '+1V1': 0.4, 'GND': 0.4}

def tool(pattern):
  found = sorted(glob.glob(os.path.join(HOME, '.local', pattern)))
  assert found, 'not found: ~/.local/' + pattern
  return found[-1]

def hdmi(board):
  """HDMI's eight lines drawn first and locked (Freerouting keeps them): chip -> resistor pack ->
  connector, each pair side by side on the top layer, no vias; and the fuse's feed. The chip (turned) gives
  its HSTX pins in HDMI's order, D2 D1 left of its crystal pins, D0 CK right, so nothing crosses: each line
  goes up, across, up; the right group's turns stacked so the rightmost turns first, the left's mirrored;
  RN1's outputs cross above the crystal in a channel under the connector, the leftmost lowest."""
  x0, y0 = 100.0, 80.0
  fp = {f.GetReference(): f for f in board.GetFootprints()}
  def pad(ref, key, by_net=False):
    for p in fp[ref].Pads():
      if (p.GetNetname() if by_net else p.GetNumber()) == key:
        q = p.GetPosition(); return pcbnew.ToMM(q.x) - x0, pcbnew.ToMM(q.y) - y0, p
    raise KeyError((ref, key))
  drawn = []
  def via(x, y, netname):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + x), pcbnew.FromMM(y0 + y)))
    v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(board.FindNet(netname)); v.SetLocked(True)
    board.Add(v); drawn.append(v)
  def line(points, netname, width=0.2):
    n = board.FindNet(netname)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
      if (ax, ay) == (bx, by): continue
      t = pcbnew.PCB_TRACK(board)
      t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + ax), pcbnew.FromMM(y0 + ay)))
      t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + bx), pcbnew.FromMM(y0 + by)))
      t.SetWidth(pcbnew.FromMM(width)); t.SetLayer(pcbnew.F_Cu); t.SetNet(n); t.SetLocked(True)
      board.Add(t); drawn.append(t)
  hy = pad('J3', 'TMDS_CK+', True)[1]
  # right: D0+ D0- CK+ CK- (left to right at the chip, RN1's inputs 1-4, its outputs 8-5, and HDMI)
  right = ['D0+', 'D0-', 'CK+', 'CK-']
  for k, s in enumerate(reversed(right)):
    cx, cy, _ = pad('U1', 'HSTX_' + s, True)
    rx, ry, _ = pad('RN1', str(4 - k))
    ty = cy - 0.8 - 0.4 * k
    line([(cx, cy), (cx, ty), (rx, ty), (rx, ry)], 'HSTX_' + s)
  for i, s in enumerate(right):
    ox, oy, _ = pad('RN1', str(8 - i))
    hx = pad('J3', 'TMDS_' + s, True)[0]
    ch = 11.75 - 0.45 * i
    line([(ox, oy), (ox, ch), (hx, ch), (hx, hy)], 'TMDS_' + s)
  # left: D2+ (a pin on the chip's side) D2- D1+ D1-
  left = ['D2+', 'D2-', 'D1+', 'D1-']
  for i, s in enumerate(left):
    cx, cy, _ = pad('U1', 'HSTX_' + s, True)
    rx, ry, _ = pad('RN2', str(i + 1))
    top = pad('U1', 'HSTX_D2-', True)[1]
    # D2+ (the side pin) out left and up round a pocket for C16, the rest up over it
    if i == 0: line([(cx, cy), (rx - 0.55, cy), (rx - 0.55, top - 1.85), (rx, top - 1.85), (rx, ry)], 'HSTX_' + s)
    else: line([(cx, cy), (cx, top - 1.85 - 0.4 * i), (rx, top - 1.85 - 0.4 * i), (rx, ry)], 'HSTX_' + s)
  for i, s in enumerate(left):
    ox, oy, _ = pad('RN2', str(8 - i))
    hx = pad('J3', 'TMDS_' + s, True)[0]
    d = abs(hx - ox)
    line([(ox, oy), (ox, 12.5 + d), (hx, 12.5), (hx, hy)] if d > 0.01 else [(ox, oy), (hx, hy)], 'TMDS_' + s)
  # the fuse: HDMI's +5 V pin under the channel to F1
  px, py, _ = pad('J3', 'HDMI_5V', True)
  fx, fy, _ = pad('F1', 'HDMI_5V', True)
  line([(px, py), (px, 9.8), (fx, 9.8), (fx, fy)], 'HDMI_5V', 0.25)
  # the two IOVDD pins inside the pairs, to their caps (place.py's BLOCK_MOVES); the caps' GND by vias
  for pin, cap in (('20', 'C18'), ('30', 'C16')):
    ux, uy, _ = pad('U1', pin)
    cx, cy, _ = pad(cap, '1')
    gx, gy, _ = pad(cap, '2')
    line([(ux, uy), (ux, cy), (cx, cy)], '+3V3')
    vy = gy - 0.7 if cap == 'C18' else gy + 0.85
    line([(gx, gy), (gx, vy)], 'GND'); via(gx, vy, 'GND')
  # the block's copper in their way: gone (Freerouting redoes it; the GND vias were to the plane)
  gap = pcbnew.FromMM(0.15)
  mine = set(id(d) for d in drawn)
  for t in list(board.GetTracks()):
    if id(t) in mine or t.IsLocked(): continue
    if any(d.GetNetCode() != t.GetNetCode() and t.GetEffectiveShape(pcbnew.F_Cu).Collide(d.GetEffectiveShape(pcbnew.F_Cu), gap)
      for d in drawn) and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == pcbnew.F_Cu):
      board.Remove(t)

def main():
  passes = next((a for a in sys.argv[1:] if a.isdigit()), '10')
  java, jar = tool('jdk-25*/bin/java.exe'), tool('freerouting/freerouting-*.jar')
  board = pcbnew.LoadBoard(BOARD)
  props = board.GetProperties()
  assert 'RINC_ROUTED' not in dict(props), 'already routed: the hand\'s work isn\'t to be thrown away'
  board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
  board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
  ds = board.GetDesignSettings()
  classes = ds.m_NetSettings
  default = classes.GetDefaultNetclass()
  default.SetTrackWidth(pcbnew.FromMM(0.2)); default.SetClearance(pcbnew.FromMM(0.15))
  default.SetViaDiameter(pcbnew.FromMM(0.6)); default.SetViaDrill(pcbnew.FromMM(0.3))
  for width in sorted(set(POWER.values())):
    name = 'Power%.0f' % (width * 100)
    nc = pcbnew.NETCLASS(name)
    nc.SetTrackWidth(pcbnew.FromMM(width)); nc.SetClearance(pcbnew.FromMM(0.15))  # Raspberry Pi's block is laid out at 0.15
    nc.SetViaDiameter(pcbnew.FromMM(0.8)); nc.SetViaDrill(pcbnew.FromMM(0.4))
    classes.SetNetclass(name, nc)
    for net, w in POWER.items():
      if w == width: classes.SetNetclassPatternAssignment(net, name)
  board.SynchronizeNetsAndNetClasses(True)
  hdmi(board)
  if '--hdmi-only' in sys.argv:
    board.Save(BOARD); print('HDMI drawn only'); return
  dsn, ses = os.path.join(HERE, 'route.dsn'), os.path.join(HERE, 'route.ses')
  assert pcbnew.ExportSpecctraDSN(board, dsn), 'DSN export failed'
  print('routing, up to %s passes...' % passes, flush=True)
  try:
    # Java's memory capped: ~0.8 GB seen; uncapped it may take a quarter of RAM
    r = subprocess.run([java, '-Xmx2g', '-jar', jar, '-de', dsn, '-do', ses, '-mp', passes, '--gui.enabled=false'],
      capture_output=True, text=True)
    print('\n'.join((r.stdout + r.stderr).strip().splitlines()[-15:]))
    assert os.path.exists(ses), 'no session from Freerouting'
    assert pcbnew.ImportSpecctraSES(board, ses), 'SES import failed'
  finally:
    for f in (dsn, ses):
      if os.path.exists(f): os.remove(f)
  pcbnew.ZONE_FILLER(board).Fill(board.Zones())
  props['RINC_ROUTED'] = 'freerouting'
  board.SetProperties(props)
  board.Save(BOARD)
  print('routed: %d tracks and vias' % len(board.GetTracks()))

if __name__ == '__main__':
  main()
