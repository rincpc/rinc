"""Draws plans/pcb-sketch.svg: the Rinc board's planned shape, to scale (mm): the top, the back edge and
the right end, as a case (or a keyboard's) would see them. A sketch for deciding before the layout, and
the layout's guide: python sketch.py

One edge for cables (the back), one end for hands (the right): the same board alone, or in a keyboard's
back right corner (mirrored, its left)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'plans', 'pcb-sketch.svg')
S = 6.0  # px a mm
W, D = 137.5, 40.0  # the board: along the back edge, and its depth
# M2.5: the corners, the front edge's middle, and one in front of the jack, so the corner where hands
# push and pull (headphones, power, the card) is held close
HOLES = [(3.5, 12), (3.5, 36.5), (54, 36.5), (96.5, 36.5), (125.5, 18.5), (102.5, 7)]

# (name, x, y, w, d, height above the board, edge, colour): x from the left end, y from the back edge;
# edge 'B' (the back), 'R' (the right end), '' inside
PARTS = [
  ('BOOT', 1.5, -0.5, 3.2, 4.2, 3.5, 'B', '#d95'),
  ('USB-C (power, console)', 7, -1, 9, 7.5, 3.3, 'B', '#9aa'),
  ('HDMI', 22, -1, 15, 11.5, 6.0, 'B', '#9aa'),
  ('USB-A', 43.95, -1, 13.1, 14, 7.0, 'B', '#9aa'),  # 20 apart; the last 24 on, for two thumb drives
  ('USB-A', 63.95, -1, 13.1, 14, 7.0, 'B', '#9aa'),
  ('USB-A', 83.95, -1, 13.1, 14, 7.0, 'B', '#9aa'),
  ('USB-A (drive)', 107.95, -1, 13.1, 14, 7.0, 'B', '#9aa'),
  ('jack', 129, -1, 6, 14, 5.0, 'B', '#9aa'),
  ('POWER', 134.8, 15.5, 3.2, 4.2, 3.5, 'R', '#d95'),
  ('LED', 136.1, 21.2, 0.8, 1.6, 0.8, 'R', '#6c6'),
  ('microSD', 123.5, 23.5, 14, 11.4, 1.9, 'R', '#9aa'),
  ('RP2354A, crystal, core regulator (Raspberry Pi\'s layout)', 21, 14, 17, 17, 1, '', '#cdb'),
  ('3.3 V, power latch', 7, 16, 11, 10, 1, '', '#cdb'),
  ('DAC', 104, 20, 9, 9, 1, '', '#cdb'),
  ('hub, 24 MHz', 55, 19, 12, 9, 1, '', '#cdb'),
  ('port power', 80, 19, 12, 9, 1, '', '#cdb'),
  ('test header (not fitted)', 60, 35.5, 25.4, 2.54, 0, '', '#eee'),
]

def rect(x, y, w, h, fill, stroke='#333', rx=0, dash=''):
  d = ' stroke-dasharray="%s"' % dash if dash else ''
  return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" stroke="%s" stroke-width="1.2"%s/>' % (x, y, w, h, rx, fill, stroke, d)

def text(x, y, words, size=11, anchor='middle', weight='normal', fill='#222'):
  return '<text x="%.1f" y="%.1f" font-family="sans-serif" font-size="%d" text-anchor="%s" font-weight="%s" fill="%s">%s</text>' % (x, y, size, anchor, weight, fill, words)

def wrap(words, width_mm):
  per = max(4, int(width_mm * S / 6.2))
  lines, line = [], ''
  for w in words.split():
    if line and len(line) + 1 + len(w) > per: lines.append(line); line = w
    else: line = (line + ' ' + w).strip()
  return lines + [line]

def main():
  out = []
  ox, oy = 50, 80  # the top view's origin
  out.append(text(ox, 30, 'Rinc board: a sketch to scale (137.5 x 40 mm, about 14 mm tall, 4 layers), seen from above', 17, 'start', 'bold'))
  out.append(text(ox, 52, 'Alone, or in a keyboard\'s back right corner (mirrored for the left)', 12, 'start', 'normal', '#555'))
  out.append(text(ox + W * S / 2, oy - 14, 'BACK: every cable (power, monitor, the four USB ports, and sound at the right)', 12, 'middle', 'bold', '#555'))
  out.append(text(ox + W * S / 2, oy + D * S + 22, 'FRONT (toward the keys): no connectors', 12, 'middle', 'bold', '#555'))
  out.append(rect(ox, oy, W * S, D * S, '#2f6b3f', '#143', rx=2 * S))
  for hx, hy in HOLES:
    out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#bb8" stroke-width="3"/>' % (ox + hx * S, oy + hy * S, 1.35 * S))
  for name, x, y, w, d, h, edge, fill in PARTS:
    out.append(rect(ox + x * S, oy + y * S, w * S, d * S, fill, dash='4 3' if fill == '#eee' else ''))
    if edge == 'R' and name != 'microSD':
      out.append(text(ox + x * S - 4, oy + (y + d / 2) * S + 4, name, 10, 'end')); continue
    lines = wrap(name, max(w, 9))
    cy = oy + (y + d / 2) * S - (len(lines) - 1) * 6.5 + 4
    for i, l in enumerate(lines): out.append(text(ox + (x + w / 2) * S, cy + i * 13, l, 10))
  out.append(text(ox + W * S + 10, oy + 14 * S, 'RIGHT END:', 11, 'start', 'bold', '#555'))
  out.append(text(ox + W * S + 10, oy + 14 * S + 14, 'what hands', 11, 'start', 'normal', '#555'))
  out.append(text(ox + W * S + 10, oy + 14 * S + 28, 'reach for', 11, 'start', 'normal', '#555'))
  out.append(text(ox + W * S + 10, oy + 14 * S + 42, '(power, cards)', 11, 'start', 'normal', '#555'))

  def view(title, y0, which, length, along):
    """an edge as seen from outside: along(x, y, w, d) gives the part's place and width on that edge"""
    out.append(text(ox - 2 * S, y0 - 18 * S - 10, title, 13, 'start', 'bold'))
    out.append(rect(ox - 2 * S, y0 - 16 * S, (length + 4) * S, 20 * S, 'none', '#888', rx=2 * S, dash='6 4'))
    out.append(rect(ox, y0, length * S, 1.6 * S, '#2f6b3f', '#143'))
    for name, x, y, w, d, h, e, fill in PARTS:
      if e != which: continue
      X, Wd = along(x, y, w, d)
      out.append(rect(ox + X * S, y0 - h * S, Wd * S, h * S, fill))
      out.append(text(ox + (X + Wd / 2) * S, y0 + 1.6 * S + 15, name, 10))
  view('The back, seen from behind (a case: about 141 x 44 x 16 mm, dashed)', oy + D * S + 175, 'B', W,
    lambda x, y, w, d: (W - x - w, w))
  view('The right end, seen from the right', oy + D * S + 345, 'R', D, lambda x, y, w, d: (y, d))
  h = int(oy + D * S + 400)
  w = int(ox + (W + 22) * S)
  svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n' % (w, h, w, h) +
    '<rect width="100%%" height="100%%" fill="#fbfaf7"/>\n' + '\n'.join(out) + '\n</svg>\n')
  open(OUT, 'w', encoding='utf-8', newline='\n').write(svg)
  print('wrote', os.path.normpath(OUT))

if __name__ == '__main__':
  main()
