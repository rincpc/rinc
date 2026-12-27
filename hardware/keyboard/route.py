"""Routes keyboard.kicad_pcb with Trouting, after place.py (as the Rinc board's route.py does), then pours
GND on both layers and checks it with KiCad's DRC. Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" route.py [--minutes=50] [--jobs=1] [--pour-only]

- Trouting (MIT; v0.5.2, e795e70, as in pcbtool/bakeoff/README.md) on the board in place, beside its
  .kicad_pro (the net classes: 0.2 mm signals, 0.2 mm apart; VBUS, GND and BL_K 0.5; +3V3 0.3; vias
  0.6/0.3 and 0.7/0.35) with no plane layers (2 layers, no pours while routing), no placement suggestions.
  Its grid is 0.05 mm: this 315 x 110 mm board is ~28 M cells a layer pair, ~2.8 GB a job on Windows, so
  one job (the memory cap is ~4 GB; run it under pcbtool's watch.py to enforce that).
- After: what dangles gone, a GND pour on both layers (0.3 mm from other nets, thermal spokes), stitching
  left to the pours' own joins, the zones filled, the board saved and marked routed (the title block's
  ninth comment), KiCad's DRC with schematic parity written to route-drc.json beside it (kept out of git).

TROUTING (a checkout) and TROUTING_PY (a Python with numpy, scipy, shapely, Pillow) as for the Rinc board."""
import json, os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
BOARD = os.path.join(HERE, 'keyboard.kicad_pcb')
HOME = os.path.expanduser('~')
TROUTING = os.environ.get('TROUTING', os.path.join(HOME, 'projects', 'tmp', 'bakeoff', 'tools', 'trouting'))
TROUTING_PY = os.environ.get('TROUTING_PY', os.path.join(HOME, 'projects', 'tmp', 'bakeoff', 'venv', 'Scripts', 'python.exe'))
MARK = 8
X0, Y0 = layout.PAGE_ORIGIN

def arg(name, default):
  return next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--%s=' % name)), default)

def drc(path, out):
  subprocess.run([os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe'), 'pcb', 'drc', '--severity-all',
    '--schematic-parity', '--refill-zones', '--format', 'json', '-o', out, path], capture_output=True)
  return json.load(open(out, encoding='utf-8'))

def unhang(path):
  """tracks and vias that dangle: gone (one removal pass a process: KiCad's lists can't be read after one)"""
  tmp = os.path.join(HERE, 'route-unhang.json')
  total = 0
  for _ in range(4):
    d = drc(path, tmp)
    board = pcbnew.LoadBoard(path)
    items = {t.m_Uuid.AsString(): t for t in board.GetTracks()}
    loose = {it['uuid'] for v in d.get('violations', []) if v['type'] in ('track_dangling', 'via_dangling')
      for it in v['items'][:1] if it['uuid'] in items}
    if not loose: break
    for u in loose: board.Remove(items[u])
    board.Save(path); total += len(loose)
  if os.path.exists(tmp): os.remove(tmp)
  return total

def pour(path):
  board = pcbnew.LoadBoard(path)
  old = [z for z in board.Zones() if not z.GetIsRuleArea()]   # a re-pour (--pour-only) reuses them: KiCad's
  gnd = board.FindNet('GND')                                     # Python can't add a zone after a Remove
  for i, layer in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)):
    ls = pcbnew.LSET(); ls.AddLayer(layer)
    if i < len(old):
      old[i].SetLayerSet(ls); continue
    z = pcbnew.ZONE(board)
    z.SetLayerSet(ls); z.SetNet(gnd); z.SetIsRuleArea(False)   # (SetLayer leaves a new zone's layer set F.Cu)
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((layout.KB_X0, layout.KB_Y0), (layout.KB_X1, layout.KB_Y0), (layout.KB_X1, layout.KB_Y1), (layout.KB_X0, layout.KB_Y1)):
      o.Append(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
    board.Add(z)
  pcbnew.ZONE_FILLER(board).Fill(board.Zones())
  board.Save(path)

def main():
  board = pcbnew.LoadBoard(BOARD)
  if '--pour-only' not in sys.argv:
    assert not board.GetTitleBlock().GetComment(MARK), 'already routed (or a run was stopped): place.py again first'
    board.GetTitleBlock().SetComment(MARK, 'routed (Trouting)')
    board.Save(BOARD)
    cmd = [TROUTING_PY, os.path.join(TROUTING, 'trouting.py'), BOARD, '--plane-layers', '', '--no-suggest',
      '--jobs', arg('jobs', '1'), '--tries', arg('jobs', '1'), '--max-minutes', arg('minutes', '50')]
    print('routing:', ' '.join(cmd[2:]), flush=True)
    r = subprocess.run(cmd)
    if os.path.exists(BOARD + '.trouting-bak'): os.remove(BOARD + '.trouting-bak')
    assert r.returncode == 0, 'Trouting failed (%d)' % r.returncode
  print('hanging, gone: %d' % unhang(BOARD))
  pour(BOARD)
  d = drc(BOARD, os.path.join(HERE, 'route-drc.json'))
  errors = [v for v in d['violations'] if v['severity'] == 'error']
  print('DRC: %d errors, %d warnings, %d unconnected, %d parity' % (len(errors), len(d['violations']) - len(errors),
    len(d['unconnected_items']), len(d['schematic_parity'])))

if __name__ == '__main__':
  main()
