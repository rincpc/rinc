"""Makes the switch plate: an FR4 board with no copper (plate.kicad_pcb, 1.5 mm), and its outline as DXF
(plate.dxf, for a laser or waterjet shop), from layout.py and switch.py. Run with KiCad's own Python:

  "C:/Program Files/KiCad/10.0/bin/python.exe" plate.py

- The outline: the case's inside less OUTLINE_GAP, its back edge 0.5 mm behind the keys (the indicators'
  light tubes pass behind it), with lobes reaching the back screws and the back peg; holed
  (layout.PLATE_HOLE) where the top shell's spigots pass, holed for the two pegs.
- A switch cut-out (switch.py: 14.0 square, MX) at every key; MX plate-stabilizer cut-outs (switch.py, the
  clip-in stabilizers' plate is 1.5; to check on samples at M0) at the four stabilized keys.
FR4 1.5 is not every fab's stock thickness (JLC lists 1.2 and 1.6): ask for 1.5, or take 1.6, which the
clip-in stabilizers still take (Durock's plate-mount V3: 1.2-1.6).
The plate is clamped by the case's screws (keyboard.md): its tabs between foam washers, the top shell's
boss shoulder above and the bottom shell's tube below (case.py)."""
import os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout  # noqa: E402
from switch import SWITCH  # noqa: E402

BOARD = os.path.join(HERE, 'plate.kicad_pcb')
X0, Y0 = layout.PAGE_ORIGIN

def mm(v): return pcbnew.FromMM(v)

def rect_poly(x0, y0, x1, y1):
  ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
  for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): ps.Append(mm(X0 + x), mm(Y0 + y))
  return ps

def circle_poly(x, y, r, n=48):
  import math
  ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
  for k in range(n):
    a = 2 * math.pi * k / n
    ps.Append(mm(X0 + x + r * math.cos(a)), mm(Y0 + y + r * math.sin(a)))
  return ps

def outline():
  """the plate as one polygon set: outer edges, the cut-outs as holes"""
  p = rect_poly(layout.PLATE_X0, layout.PLATE_Y0, layout.PLATE_X1, layout.PLATE_Y1)
  for sx, sy in layout.SCREWS + layout.PEGS:
    if sy < layout.PLATE_Y0: p.BooleanAdd(rect_poly(sx - 4.5 if sx > 5 else layout.PLATE_X0, layout.KB_Y0, sx + 4.5, layout.PLATE_Y0 + 1))
  for sx, sy in layout.SCREWS: p.BooleanSubtract(circle_poly(sx, sy, layout.PLATE_HOLE / 2))
  for sx, sy in layout.PEGS: p.BooleanSubtract(circle_poly(sx, sy, layout.PEG_HOLE / 2))
  c = SWITCH['plate_cutout'] / 2
  sw, sh, sy0 = SWITCH['stab_plate_cut']
  for k in layout.keys():
    p.BooleanSubtract(rect_poly(k['cx'] - c, k['cy'] - c, k['cx'] + c, k['cy'] + c))
    if k['stab']:
      for sx in (-k['stab'], k['stab']):
        p.BooleanSubtract(rect_poly(k['cx'] + sx - sw / 2, k['cy'] + sy0 - sh / 2, k['cx'] + sx + sw / 2, k['cy'] + sy0 + sh / 2))
  return p

def draw(board, chain):
  n = chain.PointCount()
  for k in range(n):
    a, b = chain.CPoint(k), chain.CPoint((k + 1) % n)
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(a.x, a.y)); s.SetEnd(pcbnew.VECTOR2I(b.x, b.y)); s.SetWidth(mm(0.05)); board.Add(s)

def main():
  board = pcbnew.NewBoard(BOARD)
  board.SetCopperLayerCount(2)
  board.GetDesignSettings().SetBoardThickness(mm(SWITCH['plate_thickness']))
  tb = board.GetTitleBlock()
  tb.SetTitle('Rinc keyboard: switch plate (FR4 %.1f mm, no copper)' % SWITCH['plate_thickness'])
  tb.SetRevision('A'); tb.SetDate('2026-12-27'); tb.SetCompany('Context Free LLC'); tb.SetComment(0, 'CC0. Written by plate.py')
  p = outline()
  p.Simplify()
  holes = 0
  keep = max(range(p.OutlineCount()), key=lambda i: p.Outline(i).Area())  # (corner slivers the screw holes cut off: dropped)
  for i in [keep]:
    draw(board, p.Outline(i))
    for j in range(p.HoleCount(i)): draw(board, p.Hole(i, j)); holes += 1
  t = pcbnew.PCB_TEXT(board); t.SetText('Rinc keyboard plate rev A  CC0'); t.SetLayer(pcbnew.F_SilkS)
  t.SetPosition(pcbnew.VECTOR2I(mm(X0 + 250), mm(Y0 + layout.PLATE_Y0 + 1.6))); t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
  t.SetTextThickness(mm(0.15)); board.Add(t)
  board.Save(BOARD)
  cli = os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe')
  subprocess.run([cli, 'pcb', 'export', 'dxf', '--layers', 'Edge.Cuts', '--output-units', 'mm', '--mode-single', '-o',
    os.path.join(HERE, 'plate.dxf'), BOARD], check=True, capture_output=True)
  bb = p.BBox()
  print('plate: %.1f x %.1f mm, %d outline(s) (1 kept), %d cut-outs; plate.kicad_pcb and plate.dxf' % (
    pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), p.OutlineCount(), holes))

if __name__ == '__main__':
  main()
