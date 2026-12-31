"""Rinc Studio's downloads from one of Rinc's GitHub releases, unpacked into a folder a system, ready to push to
itch.io (rincpc.itch.io/studio) with butler; prints the commands. The ci workflow makes the downloads
(its studio job) and publishes them with Rinc's own; it pushes them to itch itself only when the repository
has an itch key (ci.yml's top says how).

  python tools/studio-fetch.py [--tag nightly] [--out itch] [--game rincpc/studio]
  python tools/studio-fetch.py --from dist --out itch       (downloads already here: the ci workflow's)

--tag is the release's tag: by default the latest release (not the nightly prerelease: --tag nightly for
that). It makes --out/windows, mac, linux and linux-arm64 (itch's channels), each a download's folder as
it unpacks, and --out/version.txt (the downloads' stamp: a tag, or a nightly's time). On Windows, the Mac
and Linux folders lose their programs' executable bits and the Mac app's links: push those from macOS,
Linux or WSL."""
import argparse, json, os, re, shutil, sys, tarfile, urllib.request, zipfile

SYSTEMS = {'windows-x86_64': 'windows', 'macos-arm64': 'mac', 'linux-x86_64': 'linux', 'linux-arm64': 'linux-arm64'}
NAME = re.compile(r'rinc-studio-(.+)-(%s)\.(zip|tar\.gz)$' % '|'.join(SYSTEMS))


def get(url, accept='application/vnd.github+json'):
  req = urllib.request.Request(url, headers={'Accept': accept, 'User-Agent': 'rinc-studio-fetch'})
  return urllib.request.urlopen(req, timeout=120)


def download(repo, tag, to):
  """the release's Studio downloads into to/: their paths"""
  url = 'https://api.github.com/repos/%s/releases/%s' % (repo, 'tags/' + tag if tag else 'latest')
  release = json.load(get(url))
  os.makedirs(to, exist_ok=True)
  got = []
  for asset in release['assets']:
    if NAME.match(asset['name']):
      path = os.path.join(to, asset['name'])
      print('getting', asset['name'])
      with get(asset['url'], 'application/octet-stream') as r, open(path, 'wb') as f: shutil.copyfileobj(r, f)
      got.append(path)
  if not got: sys.exit('no Rinc Studio downloads in %s\'s release %s' % (repo, release.get('tag_name')))
  return got


def unpackTar(path, to):
  """a .tar.gz's one folder's contents into to/ (its links and executable bits kept, where the system can)"""
  def strip(m, dest):
    m = tarfile.tar_filter(m, dest) if hasattr(tarfile, 'tar_filter') else m
    name = m.name.split('/', 1)[1] if '/' in m.name else ''
    if not name: return None
    link = m.linkname.split('/', 1)[1] if m.islnk() and '/' in m.linkname else m.linkname
    return m.replace(name=name, linkname=link, deep=False)
  with tarfile.open(path) as t:
    if hasattr(tarfile, 'tar_filter'): t.extractall(to, filter=strip)
    else: t.extractall(to, [m for m in (strip(m, to) for m in t.getmembers()) if m])


def unpackZip(path, to):
  """a zip's files (at its top) into to/"""
  with zipfile.ZipFile(path) as z:
    for n in z.namelist():
      if os.path.isabs(n) or '..' in n.replace('\\', '/').split('/'): sys.exit('a bad path in %s: %s' % (path, n))
    z.extractall(to)


def main():
  a = argparse.ArgumentParser()
  a.add_argument('--tag')
  a.add_argument('--repo', default='rincpc/rinc')
  a.add_argument('--from', dest='local', help='a folder with the downloads already in it')
  a.add_argument('--out', default='itch')
  a.add_argument('--game', default='rincpc/studio')
  o = a.parse_args()
  out = os.path.abspath(o.out)
  files = ([os.path.join(o.local, f) for f in sorted(os.listdir(o.local)) if NAME.match(f)] if o.local
           else download(o.repo, o.tag, os.path.join(out, 'downloads')))
  stamps, done = set(), set()
  for f in files:
    stamp, system, kind = NAME.match(os.path.basename(f)).groups()
    channel = SYSTEMS[system]
    to = os.path.join(out, channel)
    shutil.rmtree(to, ignore_errors=True)
    os.makedirs(to)
    (unpackZip if kind == 'zip' else unpackTar)(f, to)
    stamps.add(stamp)
    done.add(channel)
  missing = set(SYSTEMS.values()) - done
  if missing: sys.exit('no download for: %s' % ', '.join(sorted(missing)))
  if len(stamps) != 1: sys.exit('downloads from different builds: %s' % ', '.join(sorted(stamps)))
  stamp = stamps.pop()
  with open(os.path.join(out, 'version.txt'), 'w', newline='\n') as f: f.write(stamp + '\n')
  print('ready in %s (%s). To post to itch:' % (out, stamp))
  for channel in SYSTEMS.values():
    print('  butler push "%s" %s:%s --userversion %s' % (os.path.join(out, channel), o.game, channel, stamp))


if __name__ == '__main__':
  main()
