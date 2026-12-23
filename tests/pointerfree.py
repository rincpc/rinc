"""python pointerfree.py: the mouse is never held in by Rinc, on the desktop or on the web, full screen or not:
it leaves Rinc's screen at its edges as any pointer does (the OS's menu bar, dock, other screens, the way
out of full screen stay reachable). The desktop once kept it on Rinc's screen in full screen
(SDL_SetWindowMouseRect), and the web page locked it to the page on a click there (requestPointerLock); a
headless run can't feel the OS's mouse, so the sources are read for any way of holding it."""
import os, re, sys

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HOLDS = {
  'src/desktop/main.c': r'SDL_SetWindowMouseRect|SDL_SetWindowMouseGrab|SDL_SetWindowRelativeMouseMode|SDL_CaptureMouse\(true|SDL_WarpMouse',
  'src/web/page.html': r'requestPointerLock|pointerLockElement',
}
failed = 0
for path, pattern in HOLDS.items():
  text = open(os.path.join(root, path), encoding='utf-8').read()
  for m in re.finditer(pattern, text):
    line = text.count('\n', 0, m.start()) + 1
    print('FAIL %s:%d: %s holds the mouse in' % (path, line, m.group(0))); failed += 1
if failed: sys.exit(1)
print('the pointer goes free')
