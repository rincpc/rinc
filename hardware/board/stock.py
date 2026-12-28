"""Stock and price at 100 for the board's parts: JLCPCB's assembly library (LCSC's stock: China) and
findchips.com's rows (Mouser, Newark, Arrow, TME: US and Europe; Digi-Key isn't there, and its rows vary
from run to run, so a part missing there is unknown, not out). python -I stock.py [what=mpn ...]
(no arguments: every row of parts.csv). basic/ext: JLCPCB's basic parts have no setup fee.
python -I stock.py --links: writes parts-links.md, Digi-Key's and Mouser's search links for each row of
parts.csv, to check by hand (both refuse scripts), and LCSC's page where parts.csv pins its number.
parts.csv: refs (the board's references: fab.py's BOMs), what, maker, mpn (the US part), digikey, lcsc (the
LCSC number, pinned: JLCPCB is searched for it), lcsc_mpn (when JLCPCB fits another maker's part, as its basic
resistors), jlc (the JLCPCB search, if not the MPN), alt (the alternate), dnp."""
import csv, html, json, os, re, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
def parts():
  """parts.csv's rows (what, mpn, the JLCPCB search), or the command line's what=mpn ones"""
  if len(sys.argv) > 1 and sys.argv[1] != '--links': return [(a.split('=')[0], a.split('=')[-1], a.split('=')[-1]) for a in sys.argv[1:]]
  with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts.csv'), encoding='utf-8') as f:
    return [(r['what'], r['mpn'], r.get('lcsc') or r['jlc'] or r['mpn']) for r in csv.DictReader(f)]

def post(url, body):
  req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict(UA, **{'Content-Type': 'application/json'}))
  return json.load(urllib.request.urlopen(req, timeout=60))

def jlc(keyword):
  d = post('https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList',
    {'keyword': keyword, 'currentPage': 1, 'pageSize': 10})
  out = []
  for c in (d.get('data') or {}).get('componentPageInfo', {}).get('list') or []:
    p100 = None
    for p in c.get('componentPrices') or []:
      if p['startNumber'] <= 100: p100 = p['productPrice']
    out.append((c['stockCount'], c['componentModelEn'], c['componentCode'], p100, 'basic' if c['componentLibraryType'] == 'base' else 'ext'))
  return sorted(out, reverse=True)[:2]

def chips(mpn):
  req = urllib.request.Request('https://www.findchips.com/search/' + urllib.parse.quote(mpn, safe=''), headers=UA)
  page = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
  best = {}
  for tr in re.findall(r'<tr [^>]*data-distributor_name="[^>]*>', page):
    a = dict(re.findall(r'data-([a-z_]+)="([^"]*)"', tr))
    dist = next((d for d in ('Mouser', 'Newark', 'Arrow', 'TME', 'Digi-Key', 'DigiKey') if d.lower() in a.get('distributor_name', '').lower()), None)
    if not dist or not a.get('mfrpartnumber', '').upper().startswith(mpn.upper()[:7]): continue
    try: stock = int(a.get('instock', '0'))
    except ValueError: stock = 0
    p100 = None
    try:
      for q, cur, p in sorted(json.loads(html.unescape(a.get('price', '[]'))), key=lambda x: x[0]):
        if cur == 'USD' and q <= 100: p100 = float(p)
    except (ValueError, TypeError): pass
    if dist not in best or stock > best[dist][0]: best[dist] = (stock, p100)
  return best

def alternates():
  with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts.csv'), encoding='utf-8') as f:
    return {r['mpn']: r.get('alt') or '' for r in csv.DictReader(f)}
ALT = alternates()

def money(p): return ('$%.2f' % p) if p else '?'

def links():
  q = lambda mpn: urllib.parse.quote(mpn, safe='')
  out = ['# The board\'s parts at Digi-Key and Mouser', '',
    'From parts.csv by `python -I stock.py --links`. Both sites refuse scripts, so these are checked by hand:',
    'the quantity in stock, and the price at 100. LCSC (JLCPCB\'s stock) where parts.csv pins its number.', '',
    '| Part | MPN | Digi-Key | Mouser | LCSC | Alternate |', '|---|---|---|---|---|---|']
  for what, mpn, kw in parts():
    lcsc = '[%s](https://www.lcsc.com/product-detail/%s.html)' % (kw, kw) if re.fullmatch(r'C\d+', kw) else ''
    alt = ALT.get(mpn, '')
    out.append('| %s | %s | [Digi-Key](https://www.digikey.com/en/products/result?keywords=%s) | [Mouser](https://www.mouser.com/c/?q=%s) | %s | %s |'
      % (what, mpn, q(mpn), q(mpn), lcsc, alt))
  path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts-links.md')
  open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
  print('wrote', path)

if sys.argv[1:] == ['--links']:
  links(); sys.exit()

for what, mpn, kw in parts():
  try: j = jlc(kw)
  except Exception as e: j = [('err', str(e)[:30], '', None, '')]
  try: c = chips(mpn)
  except Exception as e: c = {'err': (0, None)}
  js = '; '.join('%s %s %s %s %s' % (m, code, '{:,}'.format(s) if isinstance(s, int) else s, money(p), t) for s, m, code, p, t in j) or 'none'
  cs = ', '.join('%s %s %s' % (k, '{:,}'.format(v[0]), money(v[1])) for k, v in sorted(c.items())) or 'none'
  print('%-16s JLC: %s\n%-16s US/EU: %s' % (what, js, '', cs)); sys.stdout.flush()
  time.sleep(1.5)
