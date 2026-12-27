"""Exports what case.py and check.py need from the two boards, in case coordinates (layout.py), to
out/boards.json. Run with KiCad's own Python, after place.py (or route.py):

  "C:/Program Files/KiCad/10.0/bin/python.exe" export.py

For each board: its outline's box, its z (the Rinc board flat on its standoffs; the key board's reference
point and slope), every footprint's reference, value, side, position, turn, courtyard boxes and 3D models
(paths resolved, KiCad's offset, rotation and scale), and the Rinc board's mounting holes. case.py and
check.py (build123d's Python) read the models' own extents from the files."""
import json, os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
KICAD_SHARE = os.path.join(os.path.dirname(sys.executable), '..', 'share', 'kicad')
OUT = os.path.join(HERE, 'out')
BOARDS = {
  'rinc': dict(path=os.path.join(HERE, '..', 'board', 'rinc-board.kicad_pcb'), page=(100.0, 80.0),
    at=(layout.RINC_X0, layout.RINC_Y0), z=layout.RINC_Z, slope=0.0, thick=layout.RINC_T),
  'keys': dict(path=os.path.join(HERE, 'keyboard.kicad_pcb'), page=layout.PAGE_ORIGIN, at=(0.0, 0.0),
    z=None, slope=layout.SLOPE, thick=layout.KB_T),
}

def resolve(path, board_dir):
  path = path.replace('${KICAD10_3DMODEL_DIR}', os.path.join(KICAD_SHARE, '3dmodels')).replace('${KIPRJMOD}', board_dir)
  return os.path.normpath(path) if '://' not in path else path

def export(name, spec):
  b = pcbnew.LoadBoard(spec['path'])
  px, py = spec['page']; ax, ay = spec['at']
  def c(v): return round(pcbnew.ToMM(v.x) - px + ax, 4), round(pcbnew.ToMM(v.y) - py + ay, 4)
  def box(bb):
    (x0, y0), (x1, y1) = c(bb.GetOrigin()), c(bb.GetEnd())
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]
  d = os.path.dirname(os.path.abspath(spec['path']))
  out = dict(outline=box(b.GetBoardEdgesBoundingBox()), z=spec['z'], slope=spec['slope'], thick=spec['thick'],
    kb_ref=(layout.KB_REF_Y, layout.KB_REF_Z), parts=[])
  for f in b.GetFootprints():
    crt = {}
    for side, layer in (('F', pcbnew.F_CrtYd), ('B', pcbnew.B_CrtYd)):
      s = f.GetCourtyard(layer)
      if s.OutlineCount(): crt[side] = box(s.BBox())
    models = [dict(file=resolve(m.m_Filename, d), offset=[m.m_Offset.x, m.m_Offset.y, m.m_Offset.z],
      rotate=[m.m_Rotation.x, m.m_Rotation.y, m.m_Rotation.z], scale=[m.m_Scale.x, m.m_Scale.y, m.m_Scale.z])
      for m in f.Models() if m.m_Show]
    x, y = c(f.GetPosition())
    out['parts'].append(dict(ref=f.GetReference(), value=f.GetValue(), fp=f.GetFPID().GetUniStringLibItemName(),
      bottom=f.IsFlipped(), x=x, y=y, rot=f.GetOrientationDegrees(), courtyard=crt, models=models,
      bbox=box(f.GetBoundingBox(False))))
  return out

def main():
  os.makedirs(OUT, exist_ok=True)
  data = {name: export(name, spec) for name, spec in BOARDS.items()}
  data['layout'] = dict(inner=(layout.INNER_W, layout.INNER_D), screws=layout.SCREWS, pegs=layout.PEGS,
    indicators=layout.INDICATORS)
  with open(os.path.join(OUT, 'boards.json'), 'w', encoding='utf-8', newline='\n') as f: json.dump(data, f, indent=1)
  print('wrote out/boards.json: %d Rinc board parts, %d key board parts' % (len(data['rinc']['parts']), len(data['keys']['parts'])))

if __name__ == '__main__':
  main()
