# models.py: placeholder VRML models (CC0) for footprints with none: boxes from the datasheets' outlines.
# Coordinates in mm, KiCad's model axes (x right, y toward the footprint's -y, z up from the board).
import os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rinc.3dshapes')
U = 1 / 2.54  # KiCad reads VRML in 0.1 inch; coordinates are scaled here, not by a Transform (KiCad applied that twice)
METAL = (0.78, 0.78, 0.80)
BLACK = (0.08, 0.08, 0.08)
WHITE = (0.85, 0.85, 0.82)

def box(lo, hi, rgb, shiny=0.2):
    # an explicit mesh: KiCad's VRML reader mis-sizes Box nodes
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
           (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    spec = tuple(min(1, c * 0.5 + shiny * 0.5) for c in rgb)
    return ("Shape {\n appearance Appearance { material Material { diffuseColor %.2f %.2f %.2f"
            " specularColor %.2f %.2f %.2f ambientIntensity 0.3 shininess %.2f } }\n"
            " geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [ %s ] }\n"
            "  coordIndex [ %s ] } }\n") % (
        *rgb, *spec, shiny,
        ', '.join('%.4f %.4f %.4f' % tuple(v * U for v in p) for p in pts),
        ', '.join('%d, %d, %d, %d, -1' % f for f in faces))

def write(name, shapes, note):
    with open(os.path.join(OUT, name), 'w', newline='\n') as f:
        f.write('#VRML V2.0 utf8\n# %s\n# Placeholder drawn for the Rinc board, CC0.\n' % note)
        f.write('Group { children [\n')
        f.write(''.join(shapes))
        f.write('] }\n')

# Amphenol UE27AC54100 (drawing P-UE27-ACX4-X0X rev H): shell 13.10 wide, 13.85 deep, 6.90 high;
# mouth 12.50 x 5.12; the mouth 10.28 in front of the shell legs (footprint origin).
W, D, H, front = 13.10, 13.85, 6.90, 10.28
back = front - D
mw, mh = 12.50, 5.12
side = (W - mw) / 2
lid = (H - mh) / 2
usb = [
    box((-W/2, back, 0), (W/2, front, lid), METAL, 0.6),                  # bottom
    box((-W/2, back, H - lid), (W/2, front, H), METAL, 0.6),             # top
    box((-W/2, back, lid), (-W/2 + side, front, H - lid), METAL, 0.6),   # left
    box((W/2 - side, back, lid), (W/2, front, H - lid), METAL, 0.6),     # right
    box((-mw/2, back, lid), (mw/2, back + 2.0, H - lid), BLACK),         # housing at the back
    box((-5.5, back + 2.0, 3.6), (5.5, front - 0.6, 5.5), BLACK),        # tongue
] + [box((x - 0.5, back + 3.0, 3.45), (x + 0.5, front - 1.2, 3.6), (0.85, 0.7, 0.3), 0.8)
     for x in (-3.5, -1.0, 1.0, 3.5)]                                    # contacts under the tongue
write('USB_A_Amphenol_UE27AC54100_Horizontal.wrl', usb, 'Amphenol UE27AC54100 USB-A, right angle')

# Awinic AW32901 FCQFN-12, 1.3 x 1.8 x 0.55 mm (the former over-voltage switch: its footprint stays in rinc.pretty)
qfn = [box((-0.9, -0.65, 0), (0.9, 0.65, 0.55), BLACK),
       box((-0.8, 0.35, 0.55), (-0.6, 0.55, 0.56), WHITE)]  # pin-1 dot
write('Awinic_FCQFN-12_1.3x1.8mm_P0.4mm.wrl', qfn, 'Awinic FCQFN-12 1.3 x 1.8 mm')

# CUI SJ-3523-SMT jack (KiCad's footprint outline; KiCad 10 ships no model): body 6.1 wide, 14.6 long,
# 5 high; the nose 5.1 square reaching the board edge; footprint y -8.55 is the edge (model y +8.55).
jack = [box((-3.05, -8.55, 0), (3.05, 6.05, 5.0), BLACK),
        box((-2.55, 6.05, 0), (2.55, 8.55, 5.0), BLACK),
        box((-1.8, 8.55, 0.7), (1.8, 8.6, 4.3), (0.35, 0.35, 0.35))]  # the plug hole, roughly
write('Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal.wrl', jack, 'CUI SJ-3523-SMT 3.5 mm jack')

# SOT-89-5 (KiCad 10 ships SOT-89-3 only): body 4.5 x 2.5 x 1.5 as the footprint's outline
sot = [box((-1.25, -2.25, 0), (1.25, 2.25, 1.5), BLACK)]
write('SOT-89-5.wrl', sot, 'SOT-89-5 package')
