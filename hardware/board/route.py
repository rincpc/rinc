"""Routes rinc-board.kicad_pcb with Trouting (or Freerouting), after place.py: once, as a start for
checking by hand (a routed board is marked, in its title block's last comment, and refused after).
Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" route.py [--hdmi-only | --finish]
      [--minutes=60] [--jobs=3] [--engine freerouting [passes]]

- The inner layers made planes (In1 GND, In2 +3V3: power layers, so the router reaches them by vias);
  net classes: power wider (the 5 V trunk 1.0 mm, the 3.3 and 1.8 V 0.4), the rest 0.2 mm, 0.15 apart;
  written to the .kicad_pro too (Trouting reads the rules from there, and pcbnew's Save doesn't write it).
- Rules for the run only, added to the .kicad_dru and taken out after (RUN_RULES): the headphone lines
  kept 0.9 mm from other nets but those whose pins sit beside theirs; the 5 V trunk no narrower than
  0.5 mm where its 1.0 doesn't fit (Trouting routes at the class width, and else narrows to the
  Default's 0.2).
- HDMI's lines drawn and locked (hdmi()); the over-voltage switch's 0.4 mm-pitch lands fanned out and
  locked (ovp_fanout(): no 0.5 mm line fits between them); the RP2354A block's copper is locked by place.py.
- A keep-out (no tracks, no vias, top layer) over the +1V1 ring under U1 while routing: no router models
  a small pour of another net, and each dropped a via in it and split it. Taken out after. (Not one
  over the planes too: Trouting then can't reach them at all.)
- Trouting on the board in place (beside its .kicad_pro and .kicad_dru, so it routes to the real rules),
  the planes priced out (signals keep off In1/In2), no placement suggestions: about an hour here for the
  whole board, 0.6-1 GB a job (as many setups as jobs, the best kept). Then the drills made the fab's,
  the chips' exposed-pad vias, the zones refilled, what dangles gone (its GND stitching vias that join
  nothing), and KiCad's DRC.
- The parts stay where place.py put them: the router moves nothing (the DAC beside the jack, above all).

--finish, on a routed board: each supply pad left unjoined gets a via down to its plane beside it, the
router again for what is still open (keeping what's there), what dangles gone.

--engine freerouting: the old way (the board out as Specctra DSN, Freerouting, its session back in).
Needs ~/.local/jdk-25*/bin/java.exe (Freerouting 2.6 is built for Java 25) and
~/.local/freerouting/freerouting-*.jar; passes as before (10).

Trouting (MIT; v0.5.2, e795e70, as in the bake-off: pcbtool/bakeoff/README.md) is a build-time tool, not
part of the board: a checkout (TROUTING), its C core built once (its own build uses gcc/cc/clang; zig cc
works, or the prebuilt DLL of its release zip), and a Python with numpy, scipy, shapely and Pillow
(TROUTING_PY; it finds KiCad's Python for pcbnew itself). Both can be set in the environment."""
import glob, json, math, os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'rinc-board.kicad_pcb')
PROJECT = os.path.join(HERE, 'rinc-board.kicad_pro')
DRU = os.path.join(HERE, 'rinc-board.kicad_dru')
HOME = os.path.expanduser('~')
TROUTING = os.environ.get('TROUTING', os.path.join(HOME, 'projects', 'tmp', 'bakeoff', 'tools', 'trouting'))
TROUTING_PY = os.environ.get('TROUTING_PY', os.path.join(HOME, 'projects', 'tmp', 'bakeoff', 'venv', 'Scripts', 'python.exe'))
JOBS = 3      # setups, all at once: 0.6-1 GB each (3 peaked at 2.5 GB in all here, 4 at 4.2)
MINUTES = 60  # routing time; checked between rounds, so it runs over by one (a few minutes)
KEEPOUT = 'route-ring-keepout'
# the 5 V trunk: J1 (VBUS_IN) through the fuse (VBUS_F) and the over-voltage switch (VBUS) to the ports'
# switches and their feeds (VBUS_A, VBUS_B): all the board's current, up to 3 A
TRUNK = ('VBUS_IN', 'VBUS_F', 'VBUS', 'VBUS_A', 'VBUS_B')
TRUNK_MIN = 0.5  # where 1.0 doesn't fit (run only: the hand may go under it, as at U14)
POWER = dict({n: 1.0 for n in TRUNK}, **{'HDMI_5V': 0.3, '+3V3': 0.4, '+1V8': 0.4, '+1V1': 0.4, 'GND': 0.4})
# the headphone lines, kept AUDIO_GAP from other nets while routing, but those whose pins sit beside
# theirs (audionear: U12.28/.29/.33 and C43 on +3V3/GND, U12.3 +1V8, U12.31 and R31 DAC_RST, U6.4
# USB_PWR_EN and U6.5 VBUS beside C47; the reset and the enable static) and pins on no net
AUDIO = ('HP_L', 'HP_R', 'JACK_T', 'JACK_R')
AUDIO_GAP = 0.9
AUDIO_EXEMPT = ('GND', '+3V3', '+1V8', 'VBUS', 'DAC_RST', 'USB_PWR_EN', 'unconnected-*')

def run_rules():
  """the .kicad_dru's rules for the run only (Trouting evaluates them as KiCad's DRC does)"""
  either = lambda side, nets: '(%s)' % ' || '.join("%s.NetName == '%s'" % (side, n) for n in nets)
  return ('\n# route.py, for the run only (taken out after)\n'
    '(rule "audio apart (run only)"\n  (constraint clearance (min %gmm))\n  (condition "%s && %s"))\n'
    '(rule "5 V trunk wide (run only)"\n  (constraint track_width (min %gmm))\n  (condition "%s"))\n') % (
    AUDIO_GAP, either('A', AUDIO), ' && '.join("B.NetName != '%s'" % n for n in AUDIO + AUDIO_EXEMPT),
    TRUNK_MIN, either('A', TRUNK))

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
    if pin == '20':  # between XIN and D0+: thin, nudged right within its pad (crystal() makes XIN room)
      line([(ux + 0.06, uy), (ux + 0.06, cy), (cx, cy)], '+3V3', 0.15)
    else: line([(ux, uy), (ux, cy), (cx, cy)], '+3V3')
    vy = gy - 0.7 if cap == 'C18' else gy + 0.85
    line([(gx, gy), (gx, vy)], 'GND'); via(gx, vy, 'GND')
  crystal(board, pad, line)
  # the block's copper in their way: gone (Freerouting redoes it; the GND vias were to the plane)
  gap = pcbnew.FromMM(0.15)
  mine = set(id(d) for d in drawn)
  for t in list(board.GetTracks()):
    if id(t) in mine: continue  # the block's, locked by place.py, gives way to HDMI's
    if any(d.GetNetCode() != t.GetNetCode() and t.GetEffectiveShape(pcbnew.F_Cu).Collide(d.GetEffectiveShape(pcbnew.F_Cu), gap)
      for d in drawn) and (t.GetClass() == 'PCB_VIA' or t.GetLayer() == pcbnew.F_Cu):
      board.Remove(t)

def crystal(board, pad, line):
  """XIN redrawn beside C18's stub: up off its pin, a nudge right, straight up into C3's pad (the
  block's jogged right where the stub now runs); its old copper between gone. XOUT and R2 stay: R2
  moved left crowds a +1V1 via"""
  ux, uy, _ = pad('U1', '/XIN', True)
  cx, cy, _ = pad('C3', '/XIN', True)
  old = [t for t in board.GetTracks() if t.GetNetname() == '/XIN' and t.GetClass() != 'PCB_VIA'
    and min(pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().y)) - 80.0 > cy + 0.2]
  for t in old: board.Remove(t)
  x = ux + 0.14
  assert abs(x - cx) < 0.2, 'XIN straight up ends inside C3\'s pad'
  line([(ux, uy), (ux, uy - 0.65), (x, uy - 0.79), (x, cy)], '/XIN', 0.15)

def ovp_fanout(board):
  """U14's 0.23 mm lands, 0.4 mm apart (its IN on VBUS_F, its OUT on VBUS, three each): no trunk line fits
  between them, so each net's three joined at 0.2 mm, then out from between the two on the package's
  edge, 0.3 mm wide, then 0.6, for the router's wide lines to meet (as drawn by hand on the board); locked"""
  f = board.FindFootprintByReference('U14')
  c = f.GetPosition()
  for net in ('VBUS', 'VBUS_F'):
    ps = [p.GetPosition() for p in f.Pads() if p.GetNetname() == net]
    assert len(ps) == 3, 'U14: three lands on %s' % net
    far = lambda q: (q - c).EuclideanNorm()
    ps.sort(key=far)
    inner, edge = ps[0], ps[1:]  # the two on the package's edge, the third beside one of them
    beside = min(edge, key=lambda q: (q - inner).EuclideanNorm())
    mid = pcbnew.VECTOR2I((edge[0].x + edge[1].x) // 2, (edge[0].y + edge[1].y) // 2)
    d = mid - c
    n = math.hypot(d.x, d.y)
    at = lambda mm: pcbnew.VECTOR2I(int(mid.x + d.x / n * pcbnew.FromMM(mm)), int(mid.y + d.y / n * pcbnew.FromMM(mm)))
    for a, b, w in ((edge[0], edge[1], 0.2), (inner, beside, 0.2), (mid, at(0.3), 0.3), (at(0.3), at(0.6), 0.6)):
      t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(pcbnew.F_Cu)
      t.SetNet(board.FindNet(net)); t.SetLocked(True); board.Add(t)

PLANES = ('GND', '+3V3')  # In1 and In2
MARK = 8  # the title block's ninth comment: in the board's own file (a text variable lives in the .kicad_pro,
          # which pcbnew's Save doesn't write, so a mark there was lost)

def routed(board): return board.GetTitleBlock().GetComment(MARK)

def mark(board, text):
  """before any removal: after one, KiCad's Python objects (even a fresh board's) can't give a title block"""
  board.GetTitleBlock().SetComment(MARK, text)

def save(board):
  board.Save(BOARD)
  check = subprocess.run([sys.executable, '-c', 'import pcbnew; print(pcbnew.LoadBoard(%r).GetTitleBlock().GetComment(%d))'
    % (BOARD, MARK)], capture_output=True, text=True).stdout.strip()
  assert check.startswith('routed'), 'the routed mark wasn\'t saved: %r' % check

def drc(board):
  """KiCad's DRC report (JSON) on the board as it is"""
  path, out = os.path.join(HERE, 'route-drc.kicad_pcb'), os.path.join(HERE, 'route-drc.json')
  board.Save(path)
  try:
    subprocess.run([os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe'), 'pcb', 'drc', '--severity-all', '--format', 'json',
      '-o', out, path], capture_output=True)
    return json.load(open(out, encoding='utf-8'))
  finally:
    for f in (path, out, path.replace('.kicad_pcb', '.kicad_prl'), path.replace('.kicad_pcb', '.kicad_pro')):
      if os.path.exists(f): os.remove(f)

def by_uuid(board):
  items = {}
  for t in board.GetTracks(): items[t.m_Uuid.AsString()] = t
  for f in board.GetFootprints():
    for p in f.Pads(): items[p.m_Uuid.AsString()] = p
  return items

def fab_drills(board):
  """a via's ring 0.15 mm, its drill no less than the fab's 0.25: Freerouting's 0.6/0.4 vias left 0.1,
  and their holes too close"""
  n = 0
  for v in board.GetTracks():
    if v.GetClass() != 'PCB_VIA': continue
    drill = max(pcbnew.FromMM(0.25), min(v.GetDrillValue(), v.GetWidth(pcbnew.F_Cu) - pcbnew.FromMM(0.3)))
    if drill != v.GetDrillValue(): v.SetDrill(drill); n += 1
  return n

def plane_vias(board):
  """each supply pad left unjoined: a short track and a via to its plane, at the nearest free spot"""
  items = by_uuid(board)
  pads = []
  for u in drc(board).get('unconnected_items', []):
    for it in u['items']:
      x = items.get(it['uuid'])
      if x and x.GetClass() == 'PAD' and x.GetNetname() in PLANES and all(x is not p for p in pads): pads.append(x)
  gap = pcbnew.FromMM(0.15)
  copper = [(t, t.GetNetCode()) for t in board.GetTracks()] + [(p, p.GetNetCode()) for f in board.GetFootprints() for p in f.Pads()]
  def clear(thing, layers):
    return not any(net != thing.GetNetCode() and any(o.IsOnLayer(l) and
      thing.GetEffectiveShape(l).Collide(o.GetEffectiveShape(l), gap) for l in layers) for o, net in copper)
  added = 0
  for p in pads:
    c, f = p.GetPosition(), p.GetParentFootprint().GetPosition()
    out = math.atan2(c.y - f.y, c.x - f.x) if c != f else 0.0
    done = False
    for dist in [0.6 + 0.15 * k for k in range(10)]:
      for k in range(13):
        ang = out + (k + 1) // 2 * (math.pi / 12) * (1 if k % 2 else -1)
        at = pcbnew.VECTOR2I(int(c.x + pcbnew.FromMM(dist) * math.cos(ang)), int(c.y + pcbnew.FromMM(dist) * math.sin(ang)))
        v = pcbnew.PCB_VIA(board); v.SetPosition(at); v.SetWidth(pcbnew.FromMM(0.5)); v.SetDrill(pcbnew.FromMM(0.25))
        v.SetNet(p.GetNet())
        t = pcbnew.PCB_TRACK(board); t.SetStart(c); t.SetEnd(at); t.SetWidth(pcbnew.FromMM(0.25)); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(p.GetNet())
        if clear(v, (pcbnew.F_Cu, pcbnew.B_Cu)) and clear(t, (pcbnew.F_Cu,)):
          board.Add(v); board.Add(t); copper += [(v, v.GetNetCode()), (t, t.GetNetCode())]; added += 1; done = True; break
      if done: break
    if not done: print('no room for a plane via: %s %s' % (p.GetParentFootprint().GetReference(), p.GetNumber()))
  return added

def pad_vias(board):
  """each chip's exposed pad on GND (the hub's and the DAC's: their only ground, "multiple vias" in both
  datasheets) a 2 x 2 of vias to the plane where clear; the RP2354A's has the reference's own"""
  gap = pcbnew.FromMM(0.15)
  copper = [(t, t.GetNetCode()) for t in board.GetTracks()] + [(p, p.GetNetCode()) for f in board.GetFootprints() for p in f.Pads()]
  def clear(thing, layers):
    return not any(net != thing.GetNetCode() and any(o.IsOnLayer(l) and
      thing.GetEffectiveShape(l).Collide(o.GetEffectiveShape(l), gap) for l in layers) for o, net in copper)
  added = 0
  for f in board.GetFootprints():
    if not f.GetReference().startswith('U') or f.GetReference() == 'U1': continue
    for p in f.Pads():
      size = p.GetSize(pcbnew.F_Cu)
      if p.GetNetname() != 'GND' or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or min(size.x, size.y) < pcbnew.FromMM(3): continue
      c = p.GetPosition()
      for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        v = pcbnew.PCB_VIA(board); v.SetWidth(pcbnew.FromMM(0.5)); v.SetDrill(pcbnew.FromMM(0.25)); v.SetNet(p.GetNet())
        v.SetPosition(pcbnew.VECTOR2I(c.x + dx * pcbnew.FromMM(0.9), c.y + dy * pcbnew.FromMM(0.9)))
        if clear(v, (pcbnew.F_Cu, pcbnew.B_Cu)):
          board.Add(v); copper.append((v, v.GetNetCode())); added += 1
  return added

def unhang(board):
  """tracks and vias left hanging (the router's, and the block's stubs it cut off): gone"""
  n = 0
  items = by_uuid(board)  # once: KiCad's lists can't be read again after a removal
  while True:
    loose = {it['uuid'] for v in drc(board).get('violations', []) if v['type'] in ('track_dangling', 'via_dangling')
      for it in v['items'][:1] if it['uuid'] in items and not items[it['uuid']].IsLocked()}
    if not loose: return n
    for u in loose: board.Remove(items.pop(u))
    n += len(loose)

def freeroute(board, passes):
  java, jar = tool('jdk-25*/bin/java.exe'), tool('freerouting/freerouting-*.jar')
  dsn, ses = os.path.join(HERE, 'route.dsn'), os.path.join(HERE, 'route.ses')
  assert pcbnew.ExportSpecctraDSN(board, dsn), 'DSN export failed'
  print('routing, up to %s passes...' % passes, flush=True)
  try:
    # Java's memory capped: ~0.8 GB seen; uncapped it may take a quarter of RAM
    r = subprocess.run([java, '-Xmx4g', '-jar', jar, '-de', dsn, '-do', ses, '-mp', passes, '--gui.enabled=false'],
      capture_output=True, text=True)
    print('\n'.join((r.stdout + r.stderr).strip().splitlines()[-3:]))
    assert os.path.exists(ses), 'no session from Freerouting'
    assert pcbnew.ImportSpecctraSES(board, ses), 'SES import failed'
  finally:
    for f in (dsn, ses):
      if os.path.exists(f): os.remove(f)
  pcbnew.ZONE_FILLER(board).Fill(board.Zones())

def ring_zone(board):
  """the +1V1 pour under U1 (joining the core supply's four vias): found before any removal"""
  return [z for z in board.Zones() if z.GetNetname() == '+1V1' and pcbnew.ToMM(z.GetBoundingBox().GetWidth()) > 4][0]

def keepout(board, ring):
  """no tracks, no vias on the top layer over the ring, its outline's: for the router only"""
  k = pcbnew.ZONE(board)
  k.SetIsRuleArea(True); k.SetZoneName(KEEPOUT); k.SetLayer(pcbnew.F_Cu)
  k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowPads(False)
  k.SetDoNotAllowZoneFills(False); k.SetDoNotAllowFootprints(False)
  o = k.Outline(); o.NewOutline()
  ol = ring.Outline().COutline(0)
  for i in range(ol.PointCount()):
    p = ol.CPoint(i); o.Append(p.x, p.y)
  board.Add(k)

def project_classes():
  """the net classes into the .kicad_pro, where Trouting reads them (other classes kept)"""
  p = json.load(open(PROJECT, encoding='utf-8'))
  ns = p.setdefault('net_settings', {})
  classes = ns.setdefault('classes', [])
  base = next(c for c in classes if c['name'] == 'Default')
  base.update(track_width=0.2, clearance=0.15, via_diameter=0.5, via_drill=0.25)
  for width in sorted(set(POWER.values())):
    name = 'Power%.0f' % (width * 100)
    c = next((c for c in classes if c['name'] == name), None)
    if not c: c = dict(base, name=name); classes.append(c)
    c.update(track_width=width, clearance=0.15, via_diameter=0.6, via_drill=0.3)
  pats = [q for q in ns.get('netclass_patterns') or [] if q['pattern'] not in POWER]
  ns['netclass_patterns'] = pats + [{'netclass': 'Power%.0f' % (w * 100), 'pattern': n} for n, w in POWER.items()]
  json.dump(p, open(PROJECT, 'w', encoding='utf-8', newline='\n'), indent=2)

def troute(board, ring, keep):
  """Trouting on the board, the ring kept out and the run's rules in: saved, routed in place, loaded again;
  the rules and the keep-out taken out, the drills made the fab's, the exposed pads' vias, the zones
  refilled, saved. keep: route only what's missing (else only locked copper stays)"""
  script = os.path.join(TROUTING, 'trouting.py')
  assert os.path.exists(script), 'no Trouting at %s (set TROUTING)' % TROUTING
  assert os.path.exists(TROUTING_PY), 'no Python for Trouting at %s (set TROUTING_PY: numpy, scipy, shapely, Pillow)' % TROUTING_PY
  keepout(board, ring)
  board.Save(BOARD)
  minutes = next((a.split('=')[1] for a in sys.argv if a.startswith('--minutes=')), MINUTES)
  jobs = next((a.split('=')[1] for a in sys.argv if a.startswith('--jobs=')), JOBS)
  cmd = [TROUTING_PY, script, BOARD, '--plane-cost', '1000', '--plane-layers', 'In1.Cu,In2.Cu', '--no-suggest',
    '--jobs', str(jobs), '--tries', str(jobs), '--max-minutes', str(minutes)] + (['--keep-tracks'] if keep else [])
  print('routing, %s minutes, %s jobs...' % (minutes, jobs), flush=True)
  rules = open(DRU, encoding='utf-8', newline='').read()
  open(DRU, 'w', encoding='utf-8', newline='\n').write(rules.rstrip('\n') + '\n' + run_rules())
  try: r = subprocess.run(cmd)
  finally: open(DRU, 'w', encoding='utf-8', newline='').write(rules)  # the run's rules out again
  if os.path.exists(BOARD + '.trouting-bak'): os.remove(BOARD + '.trouting-bak')
  assert r.returncode == 0, 'Trouting failed (%d)' % r.returncode
  board = pcbnew.LoadBoard(BOARD)
  print('drills made the fab\'s: %d vias' % fab_drills(board))
  print('exposed pads\' vias: %d' % pad_vias(board))
  # lists read before the removal: KiCad's can't be read again after one
  zones = [z for z in board.Zones() if not (z.GetIsRuleArea() and z.GetZoneName() == KEEPOUT)]
  for z in [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName() == KEEPOUT]: board.Remove(z)
  pcbnew.ZONE_FILLER(board).Fill(zones)
  save(board)

def tidy():
  """what dangles gone, the zones refilled, saved; the unconnected left counted (a fresh board: one
  removal pass per process)"""
  board = pcbnew.LoadBoard(BOARD)
  zones = list(board.Zones())
  print('hanging, gone: %d' % unhang(board))
  pcbnew.ZONE_FILLER(board).Fill(zones)
  save(board)
  left = drc(board).get('unconnected_items', [])
  print('unconnected left: %d' % len(left))
  return len(left)

def finish(passes):
  board = pcbnew.LoadBoard(BOARD)
  assert routed(board).startswith('routed'), 'not routed by route.py yet'
  if '--engine' in sys.argv:
    mark(board, 'routed (Freerouting), finished')
    print('drills made the fab\'s: %d vias' % fab_drills(board))
    print('plane vias: %d' % plane_vias(board))
    freeroute(board, passes)
    print('drills made the fab\'s: %d vias' % fab_drills(board))
    print('hanging, gone: %d' % unhang(board))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    save(board)
    left = drc(board)
    print('unconnected left: %d' % len(left.get('unconnected_items', [])))
    return
  mark(board, 'routed (Trouting), finished')
  ring = ring_zone(board)
  print('plane vias: %d' % plane_vias(board))
  if drc(board).get('unconnected_items'): troute(board, ring, keep=True)
  else: save(board)
  tidy()

def main():
  engine = sys.argv[sys.argv.index('--engine') + 1] if '--engine' in sys.argv else 'trouting'
  assert engine in ('trouting', 'freerouting'), 'engines: trouting, freerouting'
  passes = next((a for a in sys.argv[1:] if a.isdigit()), '10')
  if '--finish' in sys.argv: return finish(passes)
  board = pcbnew.LoadBoard(BOARD)
  assert not routed(board), 'already routed: the hand\'s work isn\'t to be thrown away'
  mark(board, 'routed (%s)' % engine.capitalize())
  ring = ring_zone(board)
  board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
  board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
  ds = board.GetDesignSettings()
  classes = ds.m_NetSettings
  default = classes.GetDefaultNetclass()
  default.SetTrackWidth(pcbnew.FromMM(0.2)); default.SetClearance(pcbnew.FromMM(0.15))
  # 0.5/0.25 (Raspberry Pi's own drill): between the chip's 0.4 mm pins, they fan out where 0.6 wouldn't
  default.SetViaDiameter(pcbnew.FromMM(0.5)); default.SetViaDrill(pcbnew.FromMM(0.25))
  for width in sorted(set(POWER.values())):
    name = 'Power%.0f' % (width * 100)
    nc = pcbnew.NETCLASS(name)
    nc.SetTrackWidth(pcbnew.FromMM(width)); nc.SetClearance(pcbnew.FromMM(0.15))  # Raspberry Pi's block is laid out at 0.15
    nc.SetViaDiameter(pcbnew.FromMM(0.6)); nc.SetViaDrill(pcbnew.FromMM(0.3))
    classes.SetNetclass(name, nc)
    for net, w in POWER.items():
      if w == width: classes.SetNetclassPatternAssignment(net, name)
  board.SynchronizeNetsAndNetClasses(True)
  hdmi(board)
  if '--hdmi-only' in sys.argv:
    mark(board, ''); board.Save(BOARD); print('HDMI drawn only'); return
  ovp_fanout(board)
  if engine == 'freerouting':
    print('exposed pads\' vias: %d' % pad_vias(board))
    freeroute(board, passes)
    fab_drills(board)
    save(board)
    print('routed: %d tracks and vias' % len(board.GetTracks()))
    return
  project_classes()
  troute(board, ring, keep=False)
  tidy()

if __name__ == '__main__':
  main()
