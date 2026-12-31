"""Checks that no via is in or touching a pad, so the board orders with plain via covering (tented or none, no
filling). Run with KiCad's Python (as fab.py):

  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/board/viacheck.py [board.kicad_pcb]

For every via (the board's vias, and the small plated holes, under 0.5 mm, that footprints carry as vias) and every
pad of another item on F.Cu or B.Cu: the via's copper ring (its pad on that layer) must not overlap or touch the
pad's copper shape, and must stay MASK_GAP or more from the pad's solder-mask opening (the copper grown by the
pad's mask margin, footprint or board), so the mask over a tented via still covers its ring wherever the mask
lands. Exempt: the big exposed centre pads (over 2 mm^2) of U1, U4 and U12, whose open thermal vias are normal
practice. Prints one line a fault; exits 1 if any."""
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BIG = ('U1', 'U4', 'U12')  # parts whose exposed centre pads may hold vias
VIA_HOLE = 0.5  # mm: plated holes under this in a footprint are vias (as fab.py)
# mm: least distance from a tented via's ring to a pad's mask opening: the mask's alignment tolerance, so a shifted
# mask still covers the ring. Not JLC's 0.10 mm soldermask bridge (green, 1 oz): that's the least web between two
# openings, and a tented via has no opening of its own, so the mask there is one sheet up to the pad's opening.
MASK_GAP = 0.05


def faults(board):
  mm, out = pcbnew.FromMM, []
  vias = []  # (name, centre, radius, owner pad or None)
  for t in board.GetTracks():
    if t.GetClass() == 'PCB_VIA':
      vias.append(('via %s at (%.3f, %.3f)' % (t.GetNetname(), pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)),
                   t.GetPosition(), t.GetWidth(pcbnew.F_Cu) // 2, None))
  pads = []
  for fp in board.GetFootprints():
    for pd in fp.Pads():
      if pd.HasHole() and pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pcbnew.ToMM(pd.GetDrillSize().x) < VIA_HOLE:
        vias.append(('%s pad %s hole' % (fp.GetReference(), pd.GetNumber()), pd.GetPosition(),
                     max(pd.GetSize(pcbnew.F_Cu).x, pd.GetSize(pcbnew.F_Cu).y) // 2, pd))
        continue
      bb = pd.GetBoundingBox()
      if fp.GetReference() in BIG and pcbnew.ToMM(bb.GetWidth()) * pcbnew.ToMM(bb.GetHeight()) > 2: continue
      for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if pd.IsOnLayer(L):
          ps = pcbnew.SHAPE_POLY_SET()
          pd.TransformShapeToPolygon(ps, L, 0, mm(0.002), pcbnew.ERROR_OUTSIDE)
          ML = pcbnew.F_Mask if L == pcbnew.F_Cu else pcbnew.B_Mask
          gap = mm(MASK_GAP) + pd.GetSolderMaskExpansion(ML) if pd.IsOnLayer(ML) else 0
          pads.append(('%s.%s' % (fp.GetReference(), pd.GetNumber()), pd, L, ps, bb, max(0, gap)))
  for name, p, r, own in vias:
    for pname, pd, L, ps, bb, gap in pads:
      if pd is own: continue
      R = r + mm(0.2)
      if not (bb.GetLeft() - R <= p.x <= bb.GetRight() + R and bb.GetTop() - R <= p.y <= bb.GetBottom() + R): continue
      if ps.Contains(p) or ps.Collide(p, int(r)):
        out.append('%s touches pad %s on %s' % (name, pname, board.GetLayerName(L)))
      elif gap and ps.Collide(p, int(r + gap)):
        out.append('%s within %.2f mm of pad %s\'s mask opening on %s' % (name, MASK_GAP, pname, board.GetLayerName(L)))
  return out


if __name__ == '__main__':
  path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'rinc-board.kicad_pcb')
  found = faults(pcbnew.LoadBoard(path))
  for f in found: print(f)
  print('viacheck: %d via%s in, touching or too near pads' % (len(found), '' if len(found) == 1 else 's'))
  sys.exit(1 if found else 0)
