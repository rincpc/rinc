"""Draws plans/pcb-sketch.svg: the Rinc board's planned shape, to scale (mm): the top, and the front and
back edges as a case would see them. A sketch for deciding, before the layout: python sketch.py"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'plans', 'pcb-sketch.svg')
S = 7.0  # px a mm
W, D = 70.0, 50.0  # the board: width, depth
HOLES = [(3.5, 3.5), (66.5, 3.5), (3.5, 46.5), (66.5, 29.5)]  # M2.5, the fourth behind the USB-A

# (name, x, y, w, d, height above the board, edge, colour): y from the back edge; edge 'B' or 'F' or ''
PARTS = [
  ('USB-C (power, console)', 6, -1, 9, 7.5, 3.3, 'B', '#9aa'),
  ('HDMI', 19, -1, 15, 11.5, 6.0, 'B', '#9aa'),
  ('3.5 mm jack', 40, -1, 6, 14, 5.0, 'B', '#9aa'),
  ('POWER (side push)', 7.5, 46.5, 6, 3.5, 3.5, 'F', '#d95'),
  ('LED', 15, 48.5, 1.6, 0.8, 0.8, 'F', '#6c6'),
  ('microSD (push-push)', 19, 37, 12, 14, 1.9, 'F', '#9aa'),
  ('USB-A x2', 36, 34, 14, 17.5, 15.6, 'F', '#9aa'),
  ('USB-A x2', 52, 34, 14, 17.5, 15.6, 'F', '#9aa'),
  ('BOOT (side, fingertip slot)', -0.5, 24, 3.5, 6, 3.5, 'L', '#d95'),
  ('RP2350A + flash, crystal, core regulator (Raspberry Pi\'s layout)', 18, 15, 17, 17, 1, '', '#cdb'),
  ('3.3 V, power latch', 4, 10, 10, 9, 1, '', '#cdb'),
  ('hub, 24 MHz', 40, 22, 11, 9, 1, '', '#cdb'),
  ('port power', 54, 22, 8, 9, 1, '', '#cdb'),
  ('DAC', 48, 3, 9, 10, 1, '', '#cdb'),
  ('test header', 60, 5, 2.54, 14, 0, 'T', '#eee'),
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
  ox, oy = 60, 70  # the top view's origin
  out.append(text(ox, 30, 'Rinc board: a sketch to scale (70 x 50 mm, 4 layers), seen from above', 18, 'start', 'bold'))
  out.append(text(ox + W * S / 2, oy - 22, 'BACK: cables plugged in once (power, monitor, speakers)', 12, 'middle', 'bold', '#555'))
  out.append(text(ox + W * S / 2, oy + D * S + 34, 'FRONT: what hands reach for (controllers, keyboard, cards, power)', 12, 'middle', 'bold', '#555'))
  out.append(rect(ox, oy, W * S, D * S, '#2f6b3f', '#143', rx=2 * S))
  for hx, hy in HOLES:
    out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#bb8" stroke-width="3"/>' % (ox + hx * S, oy + hy * S, 1.35 * S))
  for name, x, y, w, d, h, edge, fill in PARTS:
    out.append(rect(ox + x * S, oy + y * S, w * S, d * S, fill, dash='4 3' if fill == '#eee' else ''))
    lines = wrap(name, max(w, 9))
    if name == 'LED': out.append(text(ox + x * S + 4, oy + y * S - 4, name, 10)); continue
    if edge == 'T':
      out.append(text(ox + (x + w / 2) * S, oy + (y + d) * S + 12, 'test header', 10))
      out.append(text(ox + (x + w / 2) * S, oy + (y + d) * S + 24, '(not fitted)', 10)); continue
    if edge == 'L':
      for i, l in enumerate(lines): out.append(text(ox + (x + w) * S + 4, oy + (y + d / 2) * S + i * 12, l, 10, 'start'))
      continue
    cy = oy + (y + d / 2) * S - (len(lines) - 1) * 6.5 + 4
    for i, l in enumerate(lines): out.append(text(ox + (x + w / 2) * S, cy + i * 13, l, 10))
  out.append(text(ox + W * S + 14, oy + 3.5 * S + 4, 'M2.5 holes (4): feet,', 10, 'start'))
  out.append(text(ox + W * S + 14, oy + 3.5 * S + 17, 'or a case\'s posts', 10, 'start'))

  # the edges, as a case's walls see them (the board's top at y0)
  def edge(title, y0, which, mirror):
    out.append(text(ox - 2 * S, y0 - 22 * S - 10, title, 13, 'start', 'bold'))
    out.append(rect(ox - 2 * S, y0 - 22 * S, (W + 4) * S, 26 * S, 'none', '#888', rx=2 * S, dash='6 4'))
    out.append(rect(ox, y0, W * S, 1.6 * S, '#2f6b3f', '#143'))
    for name, x, y, w, d, h, e, fill in PARTS:
      if e != which: continue
      X = (W - x - w) if mirror else x
      out.append(rect(ox + X * S, y0 - h * S, w * S, h * S, fill))
      if name == 'LED': out.append(text(ox + (X + w / 2) * S, y0 - h * S - 6, name, 10)); continue
      for i, l in enumerate(wrap(name, max(w, 10))):
        out.append(text(ox + (X + w / 2) * S, y0 + 1.6 * S + 16 + i * 12, l, 10))
    out.append(text(ox + (W + 3) * S, y0 - 10 * S, 'a case: 74 x 54 x 25 mm', 10, 'start', 'normal', '#666'))
    out.append(text(ox + (W + 3) * S, y0 - 10 * S + 13, '(dashed), its walls cut', 10, 'start', 'normal', '#666'))
    out.append(text(ox + (W + 3) * S, y0 - 10 * S + 26, 'for these', 10, 'start', 'normal', '#666'))
  edge('The front, seen from the front', oy + D * S + 230, 'F', False)
  edge('The back, seen from behind', oy + D * S + 470, 'B', True)
  h = int(oy + D * S + 540)
  w = int(ox + (W + 26) * S)
  svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n' % (w, h, w, h) +
    '<rect width="100%%" height="100%%" fill="#fbfaf7"/>\n' + '\n'.join(out) + '\n</svg>\n')
  open(OUT, 'w', encoding='utf-8', newline='\n').write(svg)
  print('wrote', os.path.normpath(OUT))

if __name__ == '__main__':
  main()
