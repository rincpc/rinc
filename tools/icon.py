"""python tools/icon.py: Rinc's icon (docs/logo/rinc-icon-16.png, sprite 2,2 of the logo's sheet, made in
Paint on a Rinc) everywhere a program shows one, each scaled up by whole pixels so it stays crisp:
  src/desktop/icon.h      32x32, its pixels (RGBA), for the desktop window's icon (SDL_SetWindowIcon)
  src/desktop/rinc.ico    16, 32, 48, 64 and 256, for rinc.exe (and exported games) in Windows' Explorer
  src/desktop/rinc.icns   16 to 512, for Rinc.app on macOS (tools/package.py)
                          and taskbar, through src/desktop/rinc.rc
  src/web/page.html       its favicon, 32x32 (between the icon's markers)
Run again after the icon changes."""
import base64, os, re, struct, sys, zlib

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

def readPng(path):
  """an RGBA PNG's width, height and pixels (rows of 4 bytes each)"""
  d = open(path, 'rb').read(); i = 8; chunks = []
  while i < len(d):
    n = struct.unpack('>I', d[i:i + 4])[0]; chunks.append((d[i + 4:i + 8], d[i + 8:i + 8 + n])); i += 12 + n
  w, h, depth, kind = struct.unpack('>IIBB', dict(chunks)[b'IHDR'][:10])
  if depth != 8 or kind != 6: sys.exit('icon: %s is not 8-bit RGBA' % path)
  raw = zlib.decompress(b''.join(c for t, c in chunks if t == b'IDAT')); stride = w * 4; rows = []; prev = bytearray(stride); p = 0
  for y in range(h):
    f = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
    for x in range(stride):
      a = line[x - 4] if x >= 4 else 0; b = prev[x]; c = prev[x - 4] if x >= 4 else 0
      if f == 1: line[x] = (line[x] + a) & 255
      elif f == 2: line[x] = (line[x] + b) & 255
      elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
      elif f == 4:
        pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
        line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
    rows.append(bytes(line)); prev = line
  return w, h, rows

def scaled(w, rows, n):
  """the icon at n by n pixels, each of its pixels a block (n a whole multiple of its size)"""
  k = n // w
  return [b''.join(rows[y // k][(x // k) * 4:(x // k) * 4 + 4] for x in range(n)) for y in range(n)]

def png(rows):
  n = len(rows)
  def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
  return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 6, 0, 0, 0)) +
          chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r for r in rows), 9)) + chunk(b'IEND', b''))

def write(path, data):
  full = os.path.join(root, path)
  old = open(full, 'rb').read() if os.path.exists(full) else None
  if old != data: open(full, 'wb').write(data); print('wrote', path)

w, h, rows = readPng(os.path.join(root, 'docs', 'logo', 'rinc-icon-16.png'))
if w != h: sys.exit('icon: not square')

big = scaled(w, rows, 32)
write('src/desktop/icon.h', ('/* icon.h: Rinc\'s icon, 32x32, RGBA, row by row (tools/icon.py makes it, from\n'
                             '   docs/logo/rinc-icon-16.png): the desktop window\'s */\n'
                             'static const unsigned char rinc_icon[32 * 32 * 4] = {\n' +
                             ',\n'.join('  ' + ', '.join('0x%02x' % b for b in r) for r in big) + '\n};\n').encode())

sizes = [16, 32, 48, 64, 256]
images = [png(scaled(w, rows, n)) for n in sizes]
at = 6 + 16 * len(sizes); entries = b''
for n, im in zip(sizes, images):
  entries += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(im), at); at += len(im)
write('src/desktop/rinc.ico', struct.pack('<HHH', 0, 1, len(sizes)) + entries + b''.join(images))
# macOS: Rinc.app's icon (tools/package.py puts it in the bundle), each size a PNG
icns = b''.join(t + struct.pack('>I', 8 + len(im)) + im for t, im in
                ((t, png(scaled(w, rows, n))) for t, n in ((b'icp4', 16), (b'icp5', 32), (b'icp6', 64), (b'ic07', 128), (b'ic08', 256), (b'ic09', 512))))
write('src/desktop/rinc.icns', b'icns' + struct.pack('>I', 8 + len(icns)) + icns)
write('src/desktop/rinc.rc', b'// rinc.rc: rinc.exe\'s icon in Windows (tools/icon.py makes rinc.ico)\n1 ICON "rinc.ico"\n')

page = os.path.join(root, 'src', 'web', 'page.html')
s = open(page, encoding='utf-8', newline='').read()
link = ('<link rel="icon" type="image/png" href="data:image/png;base64,%s"><!-- (tools/icon.py) -->'
        % base64.b64encode(png(big)).decode())
t = re.sub(r'(<link rel="icon"[^\n]*\n)+', link + '\n', s, count=1)
if t != s: open(page, 'w', encoding='utf-8', newline='').write(t); print('wrote src/web/page.html')
