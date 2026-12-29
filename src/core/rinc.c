#include <stdio.h>
#include <stdlib.h>
#include <ctype.h>
#include <string.h>
#include <math.h>
#include "rinc.h"
#include "pc_host.h" /* (pc.rio as C, its source, structs and sigs: rinc -H src/core/pc_host.h src/core/pc.rio) */
#include "core_host.h" /* (Rio's core.rio, its source, for pc.moduleSource: rinc -H src/core/core_host.h lib/rio/src/core.rio) */
#ifdef rinc_INTERP
#include "hardware/interp.h" /* (the RP2350's interpolators: a transformed blit's rows, rinc_blitTm) */
#endif

_Alignas(4) uint8_t rinc_screen[rinc_H][rinc_W]; /* (aligned for DMA) */
int rinc_zoom, rinc_appW = rinc_W, rinc_appH = rinc_H;
/* where an app draws (pc.clip): [x0, x1) across, [y0, y1) down, inside its screen; the whole of it as each app
   starts, and as its screen's size changes */
int rinc_clipX0, rinc_clipY0, rinc_clipX1 = rinc_W, rinc_clipY1 = rinc_H;
uint8_t *rinc_tgt = &rinc_screen[0][0];
int rinc_tgtStride = rinc_W, rinc_tgtW = rinc_W, rinc_tgtH = rinc_H;
static int rinc_tgtOn; /* (an image: pc.target's) */
const uint8_t *rinc_shade;
uint32_t rinc_shadeKeys;
int rinc_shadeFirst;
void rinc_clipReset(void) { rinc_clipX0 = rinc_clipY0 = 0; rinc_clipX1 = rinc_tgtW; rinc_clipY1 = rinc_tgtH; }
void rinc_setZoom(int zoom) {
  if (zoom < 0 || zoom > 2) zoom = 0;
  rinc_zoom = zoom; rinc_appW = rinc_W >> zoom; rinc_appH = rinc_H >> zoom;
  if (!rinc_tgtOn) rinc_tgtW = rinc_appW, rinc_tgtH = rinc_appH;
  rinc_clipReset();
}
/* pc.gradient: its colours (n), where it runs (from, in 24.8 fixed point; along d, its length squared l2,
   or, radial, out to r: k takes a distance, 24.8, to a place on the colours), dithered or banded. A pixel's
   place on the colours is f, 16.16 (its whole part a colour's index): worked out in whole numbers (and a
   rounded sqrt), so every machine picks the same colours. A span steps f along by stepX */
typedef struct { const int32_t *col; int n, radial, banded, ax, ay; uint32_t noise; int64_t fx, fy, dx, dy, l2, stepX, cx, cy; float k; } rinc_Grad; /* (ax, ay: where its pattern and noise start, from's pixel: they move with it, a view scrolled; noise: its seed, 0 the ordered pattern) */ /* (radial: its middle, cx, cy, in 16ths of a pixel; k takes a distance in 16ths to a place) */
static rinc_Grad rinc_grad;
int rinc_gradOn;
static const uint8_t rinc_bayer[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5}; /* (4 by 4, ordered) */
static int64_t rinc_gradF(int x, int y) {
  int64_t px = (int64_t)x * 256 + 128 - rinc_grad.fx, py = (int64_t)y * 256 + 128 - rinc_grad.fy; /* (the pixel's middle) */
  if (rinc_grad.radial) { /* (in 16ths: as a row steps it, the same sums) */
    int64_t qx = (int64_t)x * 16 + 8 - rinc_grad.cx, qy = (int64_t)y * 16 + 8 - rinc_grad.cy;
    return (int64_t)(sqrtf((float)(qx * qx + qy * qy)) * rinc_grad.k);
  }
  if (!rinc_grad.l2) return 0;
  return (px * rinc_grad.dx + py * rinc_grad.dy) * (int64_t)(rinc_grad.n - 1) * 65536 / rinc_grad.l2;
}
/* the colour at f, for pixel x, y: between two colours, the next one where f's past the pattern's threshold
   there (banded: past halfway) */
/* a pixel's threshold from the noise: a hash of where it is (from the pattern's start) and the seed, 16 bits */
static inline int rinc_gradNoise(int x, int y, int ax, int ay, uint32_t seed) {
  uint32_t h = (uint32_t)(x - ax) * 0x9E3779B1u ^ (uint32_t)(y - ay) * 0x85EBCA77u ^ seed;
  h ^= h >> 16; h *= 0x7FEB352Du; h ^= h >> 15; h *= 0x846CA68Bu; h ^= h >> 16;
  return (int)(h & 0xFFFF);
}
static int rinc_gradPick(int64_t f, int x, int y) {
  int n = rinc_grad.n, i, frac;
  if (f <= 0) return rinc_grad.col[0] & 255;
  i = (int)(f >> 16); frac = (int)(f & 0xFFFF);
  if (i >= n - 1) return rinc_grad.col[n - 1] & 255;
  if (frac > (rinc_grad.banded ? 0x7FFF : rinc_grad.noise ? rinc_gradNoise(x, y, rinc_grad.ax, rinc_grad.ay, rinc_grad.noise)
                                  : rinc_bayer[((y - rinc_grad.ay) & 3) * 4 + ((x - rinc_grad.ax) & 3)] * 4096 + 2048)) i++;
  return rinc_grad.col[i] & 255;
}
int rinc_gradAt(int x, int y) { return rinc_gradPick(rinc_gradF(x, y), x, y); }
/* the screen drawn on again, all of it, no colour table, no gradient: each app's start and each frame's */
static void rinc_drawReset(void) {
  rinc_tgtOn = 0; rinc_tgt = &rinc_screen[0][0]; rinc_tgtStride = rinc_W; rinc_tgtW = rinc_appW; rinc_tgtH = rinc_appH;
  rinc_shade = 0; rinc_shadeKeys = 0; rinc_shadeFirst = 0; rinc_gradOn = 0;
  rinc_clipReset();
}
/* n pixels from x, of rows y on, in c (through the colour table, if there's one): the target and table read
   once (a byte written could be any global, so read in the loop they'd be read again each time) */
static void rinc_fillBox(int x, int y, int n, int rows, uint8_t c) {
  uint8_t *p = rinc_ROW(y) + x;
  size_t stride = (size_t)rinc_tgtStride;
  const uint8_t *sh = rinc_shade;
  uint32_t k = (uint32_t)(c - rinc_shadeFirst), i;
  if (sh && k >= rinc_shadeKeys) sh = 0; /* (a colour past the table's: as it is) */
  for (; rows > 0; rows--, p += stride)
    if (!sh) memset(p, c, (size_t)n);
    else for (i = 0; i < (uint32_t)n; i++) p[i] = sh[k * 256 + p[i]];
}
/* the app's image, rinc_appW by rinc_appH at the top left, made full size in place (a pixel each of the 2x2
   or 4x4 it's shown as: from the end back, so each is read before it's written over), or back (each
   2x2's or 4x4's top left, from the start) */
static void rinc_zoomOut(int z) {
  int x, y;
  for (y = rinc_H - 1; y >= 0; y--) for (x = rinc_W - 1; x >= 0; x--) rinc_screen[y][x] = rinc_screen[y >> z][x >> z];
}
static void rinc_zoomIn(int z) {
  int x, y;
  for (y = 0; y < rinc_H >> z; y++) for (x = 0; x < rinc_W >> z; x++) rinc_screen[y][x] = rinc_screen[y << z][x << z];
}
uint16_t rinc_palette[256], rinc_color0;
double (*rinc_time)(void);

/* ------------------------------------------------------------------ board speed (plans/board-speed.md) */

/* On the desktop and the web (rio_METER), an app runs no faster than on the Fruit Jam: rio counts each
   instruction it runs (by op; apart, those in code the board's JIT would compile), and the drawing and
   file calls count theirs (rinc_charge: a call, and its pixels or bytes). boardcost.h, which
   tools/boardspeed.py makes from the board's measurements, says what each costs there. A frame's cost
   is how many 60ths of a second it takes on the board; the ones past its first are frames skipped
   (rinc_gameFrame), as the board would still be busy, and pc.appTime reads the board's clock. */
int rinc_boardSpeed, rinc_boardWanted; /* (on: the platform's choice, but the turbo setting's) */
double rinc_boardSlack = 1;
enum { rinc_COST_KINDS(rinc_COST_ENUM) rinc_Cost_count };
#ifdef rio_METER
#include "boardcost.h"
static const char *const rinc_costNames[] = {rinc_COST_KINDS(rinc_COST_NAME)};
uint64_t rinc_meterOps[512];
static uint64_t rinc_meterKinds[rinc_Cost_count][2]; /* (calls, and their pixels or bytes) */
static uint8_t *rinc_meterNative; static uint32_t rinc_meterNativeCap;
int rinc_meterJit = 1; /* (-nojit: nothing counted as native) */
void (*rinc_meterOut)(const char *line); /* (-meter's: the counts, each time pc.appTime's asked, for tools/boardspeed.py) */
uint32_t rinc_glyphWalked;
void rinc_charge(int kind, uint32_t units) { rinc_meterKinds[kind][0]++; rinc_meterKinds[kind][1] += units; }
/* everything counted so far, in the board's nanoseconds */
static double rinc_meterNs(void) {
  double ns = 0; int i;
  for (i = 0; i < 512; i++) if (rinc_meterOps[i]) ns += (double)rinc_meterOps[i] * rinc_groupNs[rinc_opGroup[i]];
  for (i = 0; i < rinc_Cost_count; i++) ns += (double)rinc_meterKinds[i][0] * rinc_kindNs[i][0] + (double)rinc_meterKinds[i][1] * rinc_kindNs[i][1];
  return ns;
}
static void rinc_meterWrite(const char *what) { /* (a line: what, then each count) */
  static char line[512 * 24 + rinc_Cost_count * 48];
  int i, n = snprintf(line, sizeof line, "%s", what);
  for (i = 0; i < 512; i++) if (rinc_meterOps[i]) n += snprintf(line + n, sizeof line - (size_t)n, " o%d=%lu", i, (unsigned long)rinc_meterOps[i]);
  for (i = 0; i < rinc_Cost_count; i++) if (rinc_meterKinds[i][0]) n += snprintf(line + n, sizeof line - (size_t)n, " %s=%lu,%lu", rinc_costNames[i], (unsigned long)rinc_meterKinds[i][0], (unsigned long)rinc_meterKinds[i][1]);
  rinc_meterOut(line);
}
/* an app's vm counted from now on, its code the board would compile marked (rinc_native's, here) */
static int rinc_meterApp(rio_Vm *vm) {
  if (vm->codeLen > rinc_meterNativeCap) {
    uint8_t *m = (uint8_t *)realloc(rinc_meterNative, vm->codeLen);
    if (!m) { rio_meter(vm, rinc_meterOps, 0); return 0; }
    rinc_meterNative = m; rinc_meterNativeCap = vm->codeLen;
  }
  if (rinc_meterJit && rio_jitPlan(vm, rinc_meterNative) >= 0) rio_meter(vm, rinc_meterOps, rinc_meterNative);
  else rio_meter(vm, rinc_meterOps, 0);
  return 0;
}
static double rinc_boardTicks, rinc_meterAtTick; /* (the board's clock: whole frames, then what's been counted since) */
static int rinc_boardOwe; /* (frames still to skip: the last one's board time past its own) */
static double rinc_boardNow(void) { return rinc_boardTicks / 60.0 + (rinc_meterNs() - rinc_meterAtTick) / 1e9; }
/* a frame's end: its board time in frames (at least 1), the clock moved on that much */
static void rinc_boardFrameEnd(void) {
  double now, ticks;
  int whole;
  if (rinc_meterOut) rinc_meterWrite("frame"); /* (-meter: each frame's counts too, a line "frame") */
  now = rinc_meterNs(); ticks = (now - rinc_meterAtTick) / (1e9 / 60) / rinc_boardSlack;
  whole = ticks <= 1 ? 1 : (int)ticks + (ticks > (int)ticks);
  if (whole > 600) whole = 600; /* (10 s: a hang's not waited out) */
  rinc_boardOwe = whole - 1;
  rinc_boardTicks += whole;
  rinc_meterAtTick = now;
}
#else
#define rinc_charge(kind, units) ((void)0)
#endif
/* the time an app sees, and its frames are timed by: the board's, with board speed */
static double rinc_clock(void) {
#ifdef rio_METER
  if (rinc_boardSpeed) return rinc_boardNow();
#endif
  return rinc_time ? rinc_time() : 0;
}
/* a mouse's full reports (the report protocol), as its report descriptor lays them out: where its buttons,
   X, Y and wheel are, in bits, into m; 1 if it has all three (the boot protocol has no wheel: a board
   switches a mouse that has one to full reports) */
int rinc_hidMouseLayout(const uint8_t *d, uint32_t len, rinc_MouseLayout *m) {
  uint32_t page = 0, size = 0, count = 0, id = 0, at = 0, usages[4], nUsages = 0, min = 0, max = 0, i, k, v;
  memset(m, 0, sizeof *m);
  for (i = 0; i < len; i += 1 + k) {
    uint8_t item = d[i]; k = item & 3; k = k == 3 ? 4 : k;
    if (item == 0xfe) { k = i + 1 < len ? 2u + d[i + 1] : 0; continue; } /* (a long item: skipped) */
    if (i + k >= len) break;
    v = k == 0 ? 0 : k == 1 ? d[i + 1] : k == 2 ? (uint32_t)(d[i + 1] | d[i + 2] << 8) : (uint32_t)(d[i + 1] | d[i + 2] << 8 | d[i + 3] << 16 | (uint32_t)d[i + 4] << 24);
    switch (item & 0xfc) {
      case 0x04: page = v; break;                                 /* (usage page) */
      case 0x74: size = v; break;                                 /* (report size, bits) */
      case 0x94: count = v; break;                                /* (report count) */
      case 0x84: if (m->xSize) i = len; else { id = v; at = 8; } break; /* (a report id: its fields after the id's byte; after X's, the end) */
      case 0x08: if (nUsages < 4) usages[nUsages++] = v; break;   /* (a usage) */
      case 0x18: min = v; break;                                  /* (usage minimum) */
      case 0x28: max = v; break;                                  /* (usage maximum) */
      case 0x80: {                                                /* (an input: count fields of size bits) */
        uint32_t f;
        if (!(v & 1)) /* (not a constant: padding) */
          for (f = 0; f < count; f++) {
            uint32_t u = f < nUsages ? usages[f] : nUsages ? usages[nUsages - 1] : min + f <= max ? min + f : 0;
            if (page == 9 && u == 1 && size == 1) { m->buttonAt = (uint16_t)(at + f); m->buttons = (uint8_t)(count < 3 ? count : 3); }
            else if (page == 1 && u == 0x30 && size <= 16) { m->xAt = (uint16_t)(at + f * size); m->xSize = (uint8_t)size; m->id = (uint8_t)id; }
            else if (page == 1 && u == 0x31 && size <= 16) { m->yAt = (uint16_t)(at + f * size); m->ySize = (uint8_t)size; }
            else if (page == 1 && u == 0x38 && size <= 16) { m->wheelAt = (uint16_t)(at + f * size); m->wheelSize = (uint8_t)size; }
          }
        at += size * count;
        nUsages = min = max = 0;
        break;
      }
      case 0x90: case 0xb0: case 0xa0: case 0xc0: nUsages = min = max = 0; break; /* (an output, a feature, a collection: its usages used up) */
    }
  }
  return m->xSize && m->ySize && m->wheelSize;
}
/* a field of a full report: size bits at bit at, signed (0 past the report's end) */
int rinc_hidField(const uint8_t *r, uint32_t len, uint32_t at, uint32_t size) {
  uint32_t v = 0, i;
  if (!size || size > 32 || (at + size + 7) / 8 > len) return 0;
  for (i = 0; i < size; i++) v |= (uint32_t)(r[(at + i) / 8] >> ((at + i) % 8) & 1) << i;
  return size == 32 ? (int)v : (int)(v << (32 - size)) >> (32 - size);
}
int rinc_hidShifted(int key, int shift, int capsLock) { return !shift != !(capsLock && key >= 4 && key <= 29); }
float rinc_msSince(double t0) { return (float)((rinc_clock() - t0) * 1000.0); }
uint16_t rinc_buttons;
int16_t rinc_axes[6];
uint16_t rinc_playerButtons[rinc_PLAYERS];
int16_t rinc_playerAxes[rinc_PLAYERS][6];
uint8_t rinc_padsOn;
static void (*rinc_put)(const char *s, int n);

static uint16_t rinc_rgb565(int r, int g, int b) { return (uint16_t)((r >> 3) << 11 | (g >> 2) << 5 | b >> 3); }

/* color i of the palette as 0xRRGGBB (docs/spec/screen.md#the-palette): shown at 16 bits a pixel, RGB565,
   and written as it is in PNG files. palette.h is tools/palette.py's */
#include "palette.h"
uint32_t rinc_rgb(int i) { return rinc_colors[i & 255]; }
static void rinc_initPalette(void) {
  int i;
  for (i = 0; i < 256; i++) {
    uint32_t c = rinc_rgb(i);
    rinc_palette[i] = rinc_rgb565((int)(c >> 16), (int)(c >> 8 & 255), (int)(c & 255));
  }
  rinc_color0 = rinc_palette[0];
}

/* host procs: arguments arrive in a[], a result goes in a[0]. Drawing outside the screen is clipped */
static void rinc_hostCls(rio_Vm *v, rio_Val *a) {
  int y;
  (void)v;
  rinc_charge(rinc_Cost_cls, (uint32_t)(rinc_tgtW * rinc_tgtH));
  if (!rinc_zoom && !rinc_tgtOn) { memset(rinc_screen, (uint8_t)a[0].i, sizeof rinc_screen); return; }
  rinc_charge(rinc_Cost_clsRows, (uint32_t)rinc_tgtH); /* (a row at a time) */
  for (y = 0; y < rinc_tgtH; y++) memset(rinc_ROW(y), (uint8_t)a[0].i, (size_t)rinc_tgtW); /* (the target's: all of it, not clipped) */
}
/* colorList(colors: static []Int, from?, to?: [2]Float): colour 0, as the app draws it, shown in colors
   (0xRRGGBB): spread evenly from from to to (the app's pixels; neither, or the same: down the screen's 240
   rows, top edge to bottom), each a band, exactly (nothing blended), the first before and the last past;
   none: colour 0 again. Kept, not copied (it's static:
   the app's for good), so changing it shows at once. Where each pixel is in it, worked out here, once */
rinc_ColorList rinc_colorList;
volatile int rinc_colorListOn;
void (*rinc_videoStats)(char *said, size_t cap);
static int rinc_colorListWanted; /* (the app's: rinc_colorListOn is it, but not while the command list's up) */
static void rinc_hostColorList(rio_Vm *v, rio_Val *a) {
  const int32_t *c = (const int32_t *)rio_sliceBytes(v, a);
  int n = c ? (int)(a[1].u < 16384 ? a[1].u : 16384) : 0, s = 1 << rinc_zoom; /* (past 16384: unused, so a pixel's p fits) */
  double fx = a[2].f * s, fy = a[3].f * s, dx = a[4].f * s - fx, dy = a[5].f * s - fy, len2, k;
  if (dx * dx + dy * dy < 1.0 / 65536) { fx = fy = dx = 0; dy = rinc_H; } /* (down the screen, all of it) */
  len2 = dx * dx + dy * dy; k = rinc_LIST_STEPS * 65536.0 / len2; /* (along it, a pixel: k * its step's share) */
  if (fabs(dx * k) < 0.5) k = n * 65536.0 / len2; /* (down the screen: in colours, not steps) */
  rinc_colorListOn = 0; /* (off while it changes: the board's video reads it) */
  rinc_colorList.c = c; rinc_colorList.n = n;
  { /* (steps of 8 colours a pixel at most, and p0 no further out than all a screen's pixels past the list's
       ends: p, anywhere on it, fits) */
    double most = 1 << 19, spread = most * (rinc_W + rinc_H), p0 = ((0.5 - fx) * dx + (0.5 - fy) * dy) * k; /* (a pixel's middle) */ /* (no fmin, fmax: on the board, they'd take RAM) */
    dx = dx * k < -most ? -most : dx * k > most ? most : dx * k;
    dy = dy * k < -most ? -most : dy * k > most ? most : dy * k;
    p0 = p0 < -spread ? -spread : p0 > 16383.0 * 65536 + spread ? 16383.0 * 65536 + spread : p0; /* (16383: the most there are of either) */
    rinc_colorList.dx = (int32_t)floor(dx + 0.5); rinc_colorList.dy = (int32_t)floor(dy + 0.5); rinc_colorList.p0 = (int32_t)floor(p0 + 0.5);
  }
  rinc_colorListOn = rinc_colorListWanted = n > 0; /* (the app's drawing: the command list isn't up) */
}
/* screen(mode): the app's screen full (0), half (1: 160x120) or quarter (2: 80x60), each pixel shown 2 or
   4 times as big; screenSize() -> [2]Int: its size now */
static void rinc_hostScreen(rio_Vm *v, rio_Val *a) { (void)v; rinc_setZoom(a[0].i); }
/* gradient(g?): shapes, lines, pset and text in g's colours from now on (none, or no colours: their own) */
static void rinc_hostGradient(rio_Vm *v, rio_Val *a) {
  pc_Gradient g; float r2;
  memset(&g, 0, sizeof g);
  rio_getStruct(v, a, &g, sizeof g);
  rinc_grad.col = (const int32_t *)rio_viewBytes(v, g.colors);
  rinc_grad.n = rinc_grad.col ? (int)g.colors.len : 0;
  rinc_gradOn = rinc_grad.n > 0;
  if (!rinc_gradOn) return;
  rinc_grad.radial = g.radial != 0; rinc_grad.banded = g.banded != 0; rinc_grad.noise = (uint32_t)g.noise;
  rinc_grad.ax = (int)floorf(g.from[0]); rinc_grad.ay = (int)floorf(g.from[1]);
  rinc_grad.fx = (int64_t)lroundf(g.from[0] * 256.0f); rinc_grad.fy = (int64_t)lroundf(g.from[1] * 256.0f);
  rinc_grad.dx = (int64_t)lroundf(g.to[0] * 256.0f) - rinc_grad.fx; rinc_grad.dy = (int64_t)lroundf(g.to[1] * 256.0f) - rinc_grad.fy;
  rinc_grad.l2 = rinc_grad.dx * rinc_grad.dx + rinc_grad.dy * rinc_grad.dy;
  rinc_grad.stepX = rinc_grad.l2 ? 256 * rinc_grad.dx * (int64_t)(rinc_grad.n - 1) * 65536 / rinc_grad.l2 : 0;
  rinc_grad.cx = (int64_t)lroundf(g.from[0] * 16.0f); rinc_grad.cy = (int64_t)lroundf(g.from[1] * 16.0f);
  r2 = sqrtf((float)rinc_grad.l2) / 16.0f; /* (radial: out to as far as to is, in 16ths) */
  rinc_grad.k = r2 > 0 ? (float)(rinc_grad.n - 1) * 65536.0f / r2 : 0;
}
/* target(image?): drawing into image (8 bits a pixel: its pixels, size.x a row) from now on, the clip its
   whole; none (or one it can't draw into): the screen again */
static void rinc_hostTarget(rio_Vm *v, rio_Val *a) {
  pc_Image im; uint8_t *px;
  memset(&im, 0, sizeof im);
  rio_getStruct(v, a, &im, sizeof im);
  px = (uint8_t *)rio_viewBytes(v, im.pixels);
  rinc_tgtOn = px && im.size[0] > 0 && im.size[1] > 0 && (im.depth == 0 || im.depth == 8) && (uint64_t)im.size[0] * (uint64_t)im.size[1] <= im.pixels.len;
  if (rinc_tgtOn) { rinc_tgt = px; rinc_tgtStride = rinc_tgtW = im.size[0]; rinc_tgtH = im.size[1]; }
  else { rinc_tgt = &rinc_screen[0][0]; rinc_tgtStride = rinc_W; rinc_tgtW = rinc_appW; rinc_tgtH = rinc_appH; }
  rinc_clipReset();
}
/* shade(table?, first?): every pixel drawn in colour c from first on, over colour u, drawn as
   table[(c - first) * 256 + u] (256 bytes a colour); other colours as they are. None: no table */
static void rinc_hostShade(rio_Vm *v, rio_Val *a) {
  rinc_shade = (const uint8_t *)rio_sliceBytes(v, a);
  rinc_shadeKeys = rinc_shade ? a[1].u / 256 : 0;
  rinc_shadeFirst = a[2].i;
  if (!rinc_shadeKeys) rinc_shade = 0;
}
/* clip(r?) -> Rect: drawing only inside r and the screen from now on (none, or a size of 0: all of the
   screen); the clip before, back */
static void rinc_hostClip(rio_Vm *v, rio_Val *a) {
  pc_Rect r, was;
  rio_getStruct(v, a + 2, &r, sizeof r); /* (after where its result goes: a[0], a[1]) */
  was.pos[0] = rinc_clipX0; was.pos[1] = rinc_clipY0; was.size[0] = rinc_clipX1 - rinc_clipX0; was.size[1] = rinc_clipY1 - rinc_clipY0;
  rinc_clipReset();
  if (r.size[0] > 0 && r.size[1] > 0) { /* (inside the screen: an empty one, nothing drawn) */
    if (r.pos[0] > rinc_clipX0) rinc_clipX0 = r.pos[0] < rinc_appW ? r.pos[0] : rinc_appW;
    if (r.pos[1] > rinc_clipY0) rinc_clipY0 = r.pos[1] < rinc_appH ? r.pos[1] : rinc_appH;
    if ((int64_t)r.pos[0] + r.size[0] < rinc_clipX1) rinc_clipX1 = r.pos[0] + r.size[0] > rinc_clipX0 ? r.pos[0] + r.size[0] : rinc_clipX0;
    if ((int64_t)r.pos[1] + r.size[1] < rinc_clipY1) rinc_clipY1 = r.pos[1] + r.size[1] > rinc_clipY0 ? r.pos[1] + r.size[1] : rinc_clipY0;
  }
  rio_putStruct(v, a, &was, sizeof was);
}
static void rinc_hostScreenSize(rio_Vm *v, rio_Val *a) { (void)v; a[0].i = rinc_appW; a[1].i = rinc_appH; }
int rinc_frameHeld;
static int rinc_holdAsked;
static void rinc_hostHoldFrame(rio_Vm *v, rio_Val *a) { (void)v; (void)a; rinc_holdAsked = 1; }
/* the shapes' transform and helpers (below, with the shapes) */
static int rinc_tmOn;
static float rinc_tm[6];
static void rinc_tmPoint(float *x, float *y);
static int64_t rinc_px(float v);
static int rinc_tptsArc(int k, float cx, float cy, float rx, float ry, float a0, float sweep, int m);
static void rinc_tptsDraw(int n, int outline, int corners, uint8_t c);
static void rinc_hostPset(rio_Vm *v, rio_Val *a) {
  uint32_t x = a[0].u, y = a[1].u;
  (void)v;
  if (rinc_tmOn) { float fx = (float)a[0].i, fy = (float)a[1].i; rinc_tmPoint(&fx, &fy); x = (uint32_t)(int32_t)floorf(fx + 0.5f); y = (uint32_t)(int32_t)floorf(fy + 0.5f); }
  rinc_charge(rinc_Cost_pset, 0);
  if ((int32_t)x >= rinc_clipX0 && (int32_t)x < rinc_clipX1 && (int32_t)y >= rinc_clipY0 && (int32_t)y < rinc_clipY1) rinc_ROW(y)[x] = rinc_shaded(rinc_gradOn ? rinc_gradAt((int)x, (int)y) : a[2].i, rinc_ROW(y)[x]);
}
static void rinc_hostRgb(rio_Vm *v, rio_Val *a) {
  (void)v;
  a[0].i = (int32_t)rinc_rgb((int)a[0].i);
}
static void rinc_hostPget(rio_Vm *v, rio_Val *a) {
  uint32_t x = a[0].u, y = a[1].u;
  (void)v;
  rinc_charge(rinc_Cost_pget, 0);
  a[0].i = x < (uint32_t)rinc_tgtW && y < (uint32_t)rinc_tgtH ? rinc_ROW(y)[x] : 0; /* (the target's) */
}
/* a picture as drawing reads it (pc.Image): a byte a pixel (depth 0 or 8), or 1, 2 or 4 bits, its rows packed
   and its palette after them (index -> Rinc's color); and a map, if one's given (Blit.map: index -> color,
   0 or less see-through), instead of its palette */
typedef struct { const uint8_t *px, *pal; const int32_t *map; int w, h, depth, row, npal, nmap; } rinc_Pic;
static int rinc_picOf(rio_Vm *v, const pc_Image *im, const rio_View *map, rinc_Pic *q) {
  uint32_t rows;
  memset(q, 0, sizeof *q);
  q->px = (const uint8_t *)rio_viewBytes(v, im->pixels); q->w = im->size[0]; q->h = im->size[1];
  q->depth = im->depth == 1 || im->depth == 2 || im->depth == 4 ? im->depth : 8;
  if (!q->px || q->w <= 0 || q->h <= 0) return 0;
  q->row = q->depth == 8 ? q->w : (q->w * q->depth + 7) / 8;
  rows = (uint32_t)q->row * (uint32_t)q->h;
  if ((uint64_t)q->row * (uint32_t)q->h > im->pixels.len) return 0;
  if (q->depth < 8) { q->pal = q->px + rows; q->npal = (int)(im->pixels.len - rows); }
  if (map && map->len) { q->map = (const int32_t *)rio_viewBytes(v, *map); q->nmap = q->map ? (int)map->len : 0; } /* (its length: Ints) */
  return 1;
}
/* the color drawn for pixel x, y of q (0: see-through) */
static int rinc_picAt(const rinc_Pic *q, int x, int y) {
  int i;
  if (q->depth == 8) i = q->px[y * q->row + x];
  else { int bit = x * q->depth; i = q->px[y * q->row + bit / 8] >> (8 - q->depth - bit % 8) & ((1 << q->depth) - 1); }
  if (q->map) return i < q->nmap && q->map[i] > 0 ? q->map[i] & 255 : 0;
  if (q->pal) return i < q->npal ? q->pal[i] : 0;
  return i;
}
/* a picture's part (sx, sy, w by h of q), as blit places it (x0, y0, each pixel kx by ky, flipped as
   it says), drawn through the transform: each screen pixel's center taken back through the transform's
   inverse to the picture's pixel there. A row at a time: the span the picture covers worked out from its
   edges (no test a pixel), then the picture's pixel stepped along in 16.16 fixed point, two adds a pixel */
/* what blitTm reads: pixel u, v of its w by h (0: see-through) */
typedef int (*rinc_TmRead)(const void *ud, int u, int v);
typedef struct { const rinc_Pic *q; int sx, sy; } rinc_TmPic;
static int rinc_tmPicAt(const void *ud, int u, int v) { const rinc_TmPic *t = (const rinc_TmPic *)ud; return rinc_picAt(t->q, t->sx + u, t->sy + v); }
static void rinc_blitTm(const rinc_Pic *q, int plain, int sx, int sy, int w, int h, int x0, int y0, int kx, int ky, int flipX, int flipY, rinc_TmRead read, const void *ud) {
  float *m = rinc_tm, det = m[0] * m[3] - m[1] * m[2], ia, ib, ic, id, ie, iff, lo = 1e30f, hi = -1e30f;
  float bx = (float)x0 - 0.5f, by = (float)y0 - 0.5f, fw = (float)(w * kx), fh = (float)(h * ky); /* (its rect, untransformed: from its first pixel's edge) */
  int k, y, top, bottom, fastable = plain && q && q->row >= 2 && q->row <= 1024 && !(q->row & (q->row - 1)); uint32_t drawn = 0, fastPx = 0, rows = 0;
#ifdef rinc_INTERP
  /* the board: a row whose first and last pixels are both inside the picture (so all between them are)
     stepped by interp0, each pixel one read of its result, the pixel's address (base + v * row + u: lane 0
     u, lane 1 v times the row, from 16.16 steps); for a picture of a byte a pixel, its rows a power of two
     bytes (a sheet: 64, 128, 256 wide); mirrored too (u from its far side, stepped back), and through a
     colour table. Else as below, a pixel at a time */
  int fast = fastable, wb = 0, hb = 0;
  if (fast) {
    interp_config cfg;
    while ((1 << wb) < q->row) wb++;
    while ((1 << hb) < q->h) hb++;
    if (hb < 1) hb = 1;
    cfg = interp_default_config();
    interp_config_set_add_raw(&cfg, true);
    interp_config_set_shift(&cfg, 16);
    interp_config_set_mask(&cfg, 0, (uint)wb - 1);
    interp_set_config(interp0, 0, &cfg);
    interp_config_set_shift(&cfg, 16 - (uint)wb);
    interp_config_set_mask(&cfg, (uint)wb, (uint)(wb + hb) - 1);
    interp_set_config(interp0, 1, &cfg);
    interp0->base[2] = (uintptr_t)(q->px + sy * q->row + sx);
  }
#endif
  if (w <= 0 || h <= 0 || det == 0) return;
  ia = m[3] / det; ib = -m[1] / det; ic = -m[2] / det; id = m[0] / det; /* (the inverse: screen to untransformed) */
  ie = -(ia * m[4] + ic * m[5]); iff = -(ib * m[4] + id * m[5]);
  for (k = 0; k < 4; k++) { /* (its rows: its corners', transformed) */
    float cx = bx + (k & 1 ? fw : 0), cy = by + (k & 2 ? fh : 0);
    rinc_tmPoint(&cx, &cy);
    if (cy < lo) lo = cy;
    if (cy > hi) hi = cy;
  }
  top = lo < (float)rinc_clipY0 ? rinc_clipY0 : (int)ceilf(lo); bottom = hi >= (float)rinc_clipY1 ? rinc_clipY1 - 1 : (int)floorf(hi);
  for (y = top; y <= bottom; y++) {
    /* untransformed, at screen x: u = (ia x + ic y + ie - bx) / kx across the part, v = (ib x + id y + iff - by) / ky down it */
    float u0 = (ic * (float)y + ie - bx) / (float)kx, du = ia / (float)kx, v0 = (id * (float)y + iff - by) / (float)ky, dv = ib / (float)ky;
    float xa = (float)rinc_clipX0, xb = (float)rinc_clipX1; /* (the clip's x where 0 <= u < w and 0 <= v < h) */
    int x, xe, shade; int32_t fu, fv, fdu, fdv; uint8_t *out;
    if (du != 0) { float e0 = -u0 / du, e1 = ((float)w - u0) / du; if (e0 > e1) { float t = e0; e0 = e1; e1 = t; } if (e0 > xa) xa = e0; if (e1 < xb) xb = e1; }
    else if (u0 < 0 || u0 >= (float)w) continue;
    if (dv != 0) { float e0 = -v0 / dv, e1 = ((float)h - v0) / dv; if (e0 > e1) { float t = e0; e0 = e1; e1 = t; } if (e0 > xa) xa = e0; if (e1 < xb) xb = e1; }
    else if (v0 < 0 || v0 >= (float)h) continue;
    x = (int)ceilf(xa); xe = (int)ceilf(xb);
    if (x < rinc_clipX0) x = rinc_clipX0;
    if (xe > rinc_clipX1) xe = rinc_clipX1;
    if (x >= xe) continue;
    fu = (int32_t)((u0 + du * (float)x) * 65536.0f); fv = (int32_t)((v0 + dv * (float)x) * 65536.0f);
    fdu = (int32_t)(du * 65536.0f); fdv = (int32_t)(dv * 65536.0f);
    out = rinc_ROW(y); /* (and the table's there or not: read once a row, as a byte written could be any global) */
    shade = rinc_shade != 0;
    drawn += (uint32_t)(xe - x); rows++;
    if (fastable) { /* (the board's interpolator: a row inside the picture. Elsewhere, drawn below, the same) */
      int64_t ue = (int64_t)fu + (int64_t)fdu * (xe - 1 - x), ve = (int64_t)fv + (int64_t)fdv * (xe - 1 - x);
      if (fu >= 0 && fv >= 0 && ue >= 0 && ve >= 0 && (fu >> 16) < w && (fv >> 16) < h && (ue >> 16) < w && (ve >> 16) < h) {
        fastPx += (uint32_t)(xe - x);
#ifdef rinc_INTERP
        /* (mirrored: w - 1 - u is ((w << 16) - 1 - fu) >> 16, stepped by -fdu) */
        interp0->accum[0] = flipX ? (uint32_t)((w << 16) - 1 - fu) : (uint32_t)fu; interp0->base[0] = (uint32_t)(flipX ? -fdu : fdu);
        interp0->accum[1] = flipY ? (uint32_t)((h << 16) - 1 - fv) : (uint32_t)fv; interp0->base[1] = (uint32_t)(flipY ? -fdv : fdv);
        if (!shade)
          for (; x < xe; x++) { uint8_t c = *(const uint8_t *)interp0->pop[2]; if (c) out[x] = c; }
        else {
          const uint8_t *sh = rinc_shade; uint32_t keys = rinc_shadeKeys; int first = rinc_shadeFirst;
          for (; x < xe; x++) {
            uint8_t c = *(const uint8_t *)interp0->pop[2];
            uint32_t k = (uint32_t)(c - first);
            if (c) out[x] = k < keys ? sh[k * 256 + out[x]] : c;
          }
        }
        continue;
#endif
      }
    }
    for (; x < xe; x++, fu += fdu, fv += fdv) {
      int iu = fu >> 16, iv = fv >> 16, c;
      if (iu < 0) iu = 0; else if (iu >= w) iu = w - 1; /* (its edges, as rounding leaves them) */
      if (iv < 0) iv = 0; else if (iv >= h) iv = h - 1;
      if (flipX) iu = w - 1 - iu;
      if (flipY) iv = h - 1 - iv;
      c = plain ? q->px[(sy + iv) * q->row + sx + iu] : read(ud, iu, iv); /* (a byte a pixel, as it is: straight) */
      if (c) out[x] = shade ? rinc_shaded(c, out[x]) : (uint8_t)c;
    }
  }
  rinc_charge(rinc_Cost_tm, rows);
  rinc_charge(rinc_Cost_tmFast, fastPx);
  rinc_charge(plain ? rinc_Cost_tmSlow : rinc_Cost_tmRead, drawn - fastPx);
  if (rinc_shade) rinc_charge(rinc_Cost_shadeBlit, drawn);
}
/* blit(image, at, b: Blit): a picture (pc.Image: its pixels row by row, a byte each or packed, as its depth
   says, and its width and height), or b.size of it from b.from (a 0 in size: the rest of it that way),
   drawn at at, each pixel b.scale wide and high (0: 1; negative: mirrored that way); color 0 is
   see-through. b left out: all zeros */
/* blitRows(image, top, rows, wrap?): screen row top + i drawn from rows[i] = {u, v, du, dv}: the picture's
   point at the screen's left edge, and its step a pixel right (a floor in perspective, wavy rows, a tilted
   plane, each row its own). Wrapped: the picture tiled; else, outside it, nothing. Color 0 see-through;
   through the clip, the target and the colour table. In 16.16 steps, as a transformed blit's; on the board,
   a picture of a byte a pixel whose rows are a power of two wide, a row at a time through interp0 (wrapped:
   its height a power of two too, the lanes' masks the wrapping; else the row's ends inside it) */
static void rinc_hostBlitRows(rio_Vm *v, rio_Val *a) {
  pc_Image im; rinc_Pic q; const float *rows = (const float *)rio_sliceBytes(v, a + 3);
  int n = (int)a[4].u, top = a[2].i, wrap = a[5].i != 0, i, cx0 = rinc_clipX0, cx1 = rinc_clipX1, plain, pw, ph;
  uint8_t *base = rinc_tgt; size_t stride = (size_t)rinc_tgtStride; uint32_t drawn = 0, fastPx = 0, done = 0;
  int fastable;
  memset(&im, 0, sizeof im);
  rio_getStruct(v, a, &im, sizeof im);
  if (!rows || n <= 0 || cx0 >= cx1 || !rinc_picOf(v, &im, 0, &q)) return;
  plain = q.depth == 8 && !q.map; pw = q.w; ph = q.h;
  fastable = plain && q.row >= 2 && q.row <= 1024 && !(q.row & (q.row - 1)) && (!wrap || (q.row == pw && !(ph & (ph - 1))));
#ifdef rinc_INTERP
  int fast = fastable, wb = 0, hb = 0;
  if (fast) {
    interp_config cfg;
    while ((1 << wb) < q.row) wb++;
    while ((1 << hb) < ph) hb++;
    if (hb < 1) hb = 1;
    cfg = interp_default_config();
    interp_config_set_add_raw(&cfg, true);
    interp_config_set_shift(&cfg, 16);
    interp_config_set_mask(&cfg, 0, (uint)wb - 1);
    interp_set_config(interp0, 0, &cfg);
    interp_config_set_shift(&cfg, 16 - (uint)wb);
    interp_config_set_mask(&cfg, (uint)wb, (uint)(wb + hb) - 1);
    interp_set_config(interp0, 1, &cfg);
    interp0->base[2] = (uintptr_t)q.px;
  }
#endif
  for (i = 0; i < n; i++) {
    int y = top + i, x;
    const float *r = rows + i * 4;
    int32_t fu, fv, fdu, fdv;
    uint8_t *out;
    if (y < rinc_clipY0 || y >= rinc_clipY1) continue;
    fdu = (int32_t)(r[2] * 65536.0f); fdv = (int32_t)(r[3] * 65536.0f);
    fu = (int32_t)(r[0] * 65536.0f) + fdu * cx0; fv = (int32_t)(r[1] * 65536.0f) + fdv * cx0; /* (from the clip's left edge) */
    out = base + (size_t)y * stride;
    drawn += (uint32_t)(cx1 - cx0); done++;
    if (fastable) { /* (the board's interpolator: wrapped, or a row inside the picture. Elsewhere, drawn below, the same) */
      int64_t ue = (int64_t)fu + (int64_t)fdu * (cx1 - 1 - cx0), ve = (int64_t)fv + (int64_t)fdv * (cx1 - 1 - cx0);
      if (wrap || (fu >= 0 && fv >= 0 && ue >= 0 && ve >= 0 && (fu >> 16) < pw && (fv >> 16) < ph && (ue >> 16) < pw && (ve >> 16) < ph)) {
        fastPx += (uint32_t)(cx1 - cx0);
#ifdef rinc_INTERP
        int shade = rinc_shade != 0;
        interp0->accum[0] = (uint32_t)fu; interp0->base[0] = (uint32_t)fdu;
        interp0->accum[1] = (uint32_t)fv; interp0->base[1] = (uint32_t)fdv;
        for (x = cx0; x < cx1; x++) {
          uint8_t c = *(const uint8_t *)interp0->pop[2];
          if (c) out[x] = shade ? rinc_shaded(c, out[x]) : c;
        }
        continue;
#endif
      }
    }
    for (x = cx0; x < cx1; x++, fu += fdu, fv += fdv) {
      int iu = fu >> 16, iv = fv >> 16, c; /* (>> of a negative: floor, as the interpolator's mask takes it) */
      if (wrap) { iu %= pw; if (iu < 0) iu += pw; iv %= ph; if (iv < 0) iv += ph; }
      else if (iu < 0 || iv < 0 || iu >= pw || iv >= ph) continue;
      c = plain ? q.px[iv * q.row + iu] : rinc_picAt(&q, iu, iv);
      if (c) out[x] = rinc_shaded(c, out[x]);
    }
  }
  rinc_charge(rinc_Cost_rows, done);
  rinc_charge(rinc_Cost_rowsFast, fastPx);
  rinc_charge(wrap ? rinc_Cost_rowsWrap : rinc_Cost_rowsSlow, drawn - fastPx);
  if (rinc_shade) rinc_charge(rinc_Cost_shadeBlit, drawn);
}
static void rinc_hostBlit(rio_Vm *v, rio_Val *a) {
  pc_Image im; pc_Blit b; const uint8_t *p; rinc_Pic q;
  int pw, ph, sx, sy, w, h, x0, y0, kx, ky, flipX, flipY, i, j, plain;
  memset(&im, 0, sizeof im); memset(&b, 0, sizeof b);
  rio_getStruct(v, a, &im, sizeof im);
  rio_getStruct(v, a + 4, &b, sizeof b);
  if (!rinc_picOf(v, &im, &b.map, &q)) return;
  p = q.px; pw = q.w; ph = q.h;
  plain = q.depth == 8 && !q.map; /* (a byte a pixel, as it is: read straight) */
  sx = b.from[0]; sy = b.from[1]; w = b.size[0]; h = b.size[1]; x0 = a[2].i; y0 = a[3].i;
  flipX = b.scale[0] < 0; flipY = b.scale[1] < 0;
  kx = flipX ? -b.scale[0] : b.scale[0] ? b.scale[0] : 1; ky = flipY ? -b.scale[1] : b.scale[1] ? b.scale[1] : 1;
  if (w <= 0) w = pw - (sx > 0 ? sx : 0); /* (0: the rest of the picture) */
  if (h <= 0) h = ph - (sy > 0 ? sy : 0);
  if (sx < 0) { w += sx; x0 -= sx * kx; sx = 0; } /* (the part that's in the picture) */
  if (sy < 0) { h += sy; y0 -= sy * ky; sy = 0; }
  if (w > pw - sx) w = pw - sx;
  if (h > ph - sy) h = ph - sy;
  if (rinc_tmOn) { rinc_TmPic t = {&q, sx, sy}; rinc_blitTm(&q, plain, sx, sy, w, h, x0, y0, kx, ky, flipX, flipY, rinc_tmPicAt, &t); return; } /* (transformed) */
  if (kx == 1 && ky == 1 && !flipX) { /* (the usual: a pixel for a pixel, a row at a time; a map's tiles are many) */
    int i0 = x0 < rinc_clipX0 ? rinc_clipX0 - x0 : 0, i1 = x0 + w > rinc_clipX1 ? rinc_clipX1 - x0 : w;
#ifdef rio_METER
    { int r0 = y0 < rinc_clipY0 ? rinc_clipY0 - y0 : 0, r1 = y0 + h > rinc_clipY1 ? rinc_clipY1 - y0 : h; /* (the pixels drawn, for board speed) */
      rinc_charge(plain ? rinc_Cost_blit : q.depth == 8 ? rinc_Cost_blitMapped : rinc_Cost_blitPacked, i1 > i0 && r1 > r0 ? (uint32_t)((i1 - i0) * (r1 - r0)) : 0);
      if (rinc_shade) rinc_charge(rinc_Cost_shadeBlit, i1 > i0 && r1 > r0 ? (uint32_t)((i1 - i0) * (r1 - r0)) : 0); }
#endif
    /* (the rows the clip leaves, and the target, read once: a byte written could be any global) */
    int j0 = y0 < rinc_clipY0 ? rinc_clipY0 - y0 : 0, j1 = y0 + h > rinc_clipY1 ? rinc_clipY1 - y0 : h, fast = plain && !rinc_shade;
    uint8_t *base = rinc_tgt; size_t stride = (size_t)rinc_tgtStride;
    for (j = j0; j < j1; j++) {
      int y = y0 + j, ry = sy + (flipY ? h - 1 - j : j);
      const uint8_t *row = p + ry * pw + sx;
      uint8_t *out = base + (size_t)y * stride;
      if (fast) {
        for (i = i0; i < i1; i++)
          if (row[i]) out[x0 + i] = row[i];
      } else
        for (i = i0; i < i1; i++) {
          int c = plain ? row[i] : rinc_picAt(&q, sx + i, ry);
          if (c) out[x0 + i] = rinc_shaded(c, out[x0 + i]);
        }
    }
    return;
  }
  rinc_charge(rinc_Cost_blitScaled, w > 0 && h > 0 ? (uint32_t)(w * h) : 0); /* (its pixels, each drawn as a block: below) */
  for (j = 0; j < h; j++) {
    int ry = sy + (flipY ? h - 1 - j : j); /* (mirrored: the rows from the bottom) */
    const uint8_t *row = p + ry * pw + sx;
    int y = y0 + j * ky, ya = y < rinc_clipY0 ? rinc_clipY0 : y, yb = y + ky > rinc_clipY1 ? rinc_clipY1 : y + ky;
    if (ya >= yb) continue;
    for (i = 0; i < w; i++) {
      int x = x0 + i * kx, xa = x < rinc_clipX0 ? rinc_clipX0 : x, xb = x + kx > rinc_clipX1 ? rinc_clipX1 : x + kx, ix = flipX ? w - 1 - i : i;
      uint8_t c = plain ? row[ix] : (uint8_t)rinc_picAt(&q, sx + ix, ry);
      if (!c || xa >= xb) continue;
      rinc_charge(rinc_Cost_blitBlocks, (uint32_t)((xb - xa) * (yb - ya))); /* (a block drawn: see-through ones cost little) */
      rinc_fillBox(xa, ya, xb - xa, yb - ya, c);
    }
  }
}
/* shapes: rect, ellipse, triangle (filled, or with how.outline their edge a pixel wide; rect's corners
   rounded by how.radius) and line. Each is drawn a row at a time, a span of pixels a row (as rect fills),
   clipped to the screen: a pixel's drawn if its center is inside. Charged as rect is: its pixels, its rows */
static uint32_t rinc_shapePx, rinc_shapeRows;
/* the transform (pc.transform): a, b, c, d, e, f; rinc_tmOn when it isn't plain (then shapes go through it,
   rects and ellipses as polygons; plain, each as before, fast). Plain again at each frame's start, each app's */
static float rinc_tm[6] = {1, 0, 0, 1, 0, 0}, rinc_tmApp[6] = {1, 0, 0, 1, 0, 0};
static int rinc_tmOn;
/* the app's transform is of the plane its pixels tile (pixel x, y the square x to x + 1, y to y + 1: an
   image's or a rect's area turned, scaled, as a whole); drawing's points name pixels (their centers, a half
   in), so rinc_tm is the app's around that half: T(p + 0.5) - 0.5 */
static void rinc_tmSet(const float *m) {
  memcpy(rinc_tmApp, m, sizeof rinc_tmApp);
  memcpy(rinc_tm, m, sizeof rinc_tm);
  rinc_tm[4] = m[4] + 0.5f * (m[0] + m[2]) - 0.5f;
  rinc_tm[5] = m[5] + 0.5f * (m[1] + m[3]) - 0.5f;
  rinc_tmOn = !(m[0] == 1 && m[1] == 0 && m[2] == 0 && m[3] == 1 && m[4] == 0 && m[5] == 0);
}
static void rinc_tmReset(void) { static const float plain[6] = {1, 0, 0, 1, 0, 0}; rinc_tmSet(plain); }
static void rinc_tmPoint(float *x, float *y) { float px = *x, py = *y; *x = rinc_tm[0] * px + rinc_tm[2] * py + rinc_tm[4]; *y = rinc_tm[1] * px + rinc_tm[3] * py + rinc_tm[5]; }
static void rinc_hostTransformBy(rio_Vm *v, rio_Val *a);
static void rinc_hostTransform(rio_Vm *v, rio_Val *a) { /* (m; by: m put under the one there) */
  float m[6]; int i;
  if (a[6].i) { rinc_hostTransformBy(v, a); return; }
  for (i = 0; i < 6; i++) m[i] = a[i].f;
  for (i = 0; i < 6; i++) a[i].f = rinc_tmApp[i];
  rinc_tmSet(m);
}
static void rinc_hostTransformBy(rio_Vm *v, rio_Val *a) { /* (the one there times m: m's first) */
  float m[6], t[6], *o = rinc_tmApp; int i;
  (void)v;
  for (i = 0; i < 6; i++) m[i] = a[i].f;
  t[0] = o[0] * m[0] + o[2] * m[1]; t[1] = o[1] * m[0] + o[3] * m[1];
  t[2] = o[0] * m[2] + o[2] * m[3]; t[3] = o[1] * m[2] + o[3] * m[3];
  t[4] = o[0] * m[4] + o[2] * m[5] + o[4]; t[5] = o[1] * m[4] + o[3] * m[5] + o[5];
  for (i = 0; i < 6; i++) a[i].f = rinc_tmApp[i];
  rinc_tmSet(t);
}
/* a rect's or an ellipse's points, made while it's drawn transformed (as a polygon): rinc_TPTS at most
   (an ellipse's 64: within a sixth of a pixel of it, the screen's size); RAM's short on the board */
#define rinc_TPTS 64
static float rinc_tpts[rinc_TPTS * 2];
/* a shape's n pixels from x, rows y on: its colour, or the gradient's (each pixel's, stepped along a row) */
static void rinc_shapeBox(int x, int y, int n, int rows, uint8_t c) {
  /* (all it reads, read once: a byte written could be any global; a row's pattern thresholds once a row) */
  if (!rinc_gradOn) { /* (the usual: first, nothing else read) */
    if (rinc_shade && (uint32_t)(c - rinc_shadeFirst) < rinc_shadeKeys) rinc_charge(rinc_Cost_shade, (uint32_t)(n * rows));
    rinc_fillBox(x, y, n, rows, c);
    return;
  }
  const int32_t *col = rinc_grad.col; const uint8_t *sh = rinc_shade; uint8_t *base = rinc_tgt;
  int r, i, last = rinc_grad.n - 1, first = rinc_shadeFirst; uint32_t keys = rinc_shadeKeys; size_t stride = (size_t)rinc_tgtStride;
  for (r = 0; r < rows; r++) {
    int yy = y + r, thr[4], k;
    uint8_t *out = base + (size_t)yy * stride + x;
    int64_t f0 = rinc_gradF(x, yy), f1 = f0 + rinc_grad.stepX * n;
    int64_t qx = (int64_t)x * 16 + 8 - rinc_grad.cx, qy = (int64_t)yy * 16 + 8 - rinc_grad.cy, qe = qx + (int64_t)n * 16;
    if (sh) rinc_charge(rinc_Cost_shade, (uint32_t)n);
    if (!sh && !rinc_grad.radial && !rinc_grad.dy && !rinc_grad.noise && r >= 4) { memcpy(out, out - 4 * stride, (size_t)n); rinc_charge(rinc_Cost_gradRepeat, (uint32_t)n); continue; } /* (across: its rows repeat, 4 apart) */
    for (k = 0; k < 4; k++) thr[k] = rinc_grad.banded ? 0x7FFF : rinc_bayer[((yy - rinc_grad.ay) & 3) * 4 + ((x + k - rinc_grad.ax) & 3)] * 4096 + 2048;
    if (rinc_grad.radial ? (qx < -11000 || qx > 11000 || qe < -11000 || qe > 11000 || qy < -11000 || qy > 11000)
                         : (f0 < -0x40000000 || f0 > 0x40000000 || f1 < -0x40000000 || f1 > 0x40000000)) {
      for (i = 0; i < n; i++) out[i] = rinc_shaded(rinc_gradAt(x + i, yy), out[i]); /* (far off: 64-bit sums, a pixel at a time) */
      rinc_charge(rinc_Cost_gradPoint, (uint32_t)n);
      continue;
    }
    {
      int32_t f = (int32_t)f0, step = (int32_t)rinc_grad.stepX, px = (int32_t)qx, d2 = (int32_t)(qx * qx + qy * qy);
      float kk = rinc_grad.k;
      int radial = rinc_grad.radial, ax = rinc_grad.ax, ay = rinc_grad.ay;
      uint32_t seed = rinc_grad.banded ? 0 : rinc_grad.noise; /* (noise: each pixel's threshold its own) */
#define rinc_GRAD_PIXEL /* (f's colour, through the table if there's one, into out[i]) */         { int j, v;           if (f <= 0) v = col[0];           else if ((j = f >> 16) >= last) v = col[last];           else v = col[(f & 0xFFFF) > (seed ? rinc_gradNoise(x + i, yy, ax, ay, seed) : thr[i & 3]) ? j + 1 : j];           v &= 255;           if (sh) { uint32_t kd = (uint32_t)(v - first); out[i] = kd < keys ? sh[kd * 256 + out[i]] : (uint8_t)v; }           else out[i] = (uint8_t)v; }
      if (radial) {
        for (i = 0; i < n; i++) { f = (int32_t)(sqrtf((float)d2) * kk); d2 += 32 * px + 256; px += 16; rinc_GRAD_PIXEL } /* ((px + 16)^2 - px^2) */
        rinc_charge(rinc_Cost_gradRadial, (uint32_t)n);
      } else if (!step && !sh && !seed && n > 4) { /* (down: the row's one place, its pattern 4 pixels, repeated) */
        for (i = 0; i < 4; i++) rinc_GRAD_PIXEL
        for (; i < n; i++) out[i] = out[i - 4];
        rinc_charge(rinc_Cost_gradRepeat, (uint32_t)n);
      } else {
        for (i = 0; i < n; i++, f += step) rinc_GRAD_PIXEL
        rinc_charge(seed ? rinc_Cost_gradNoise : rinc_Cost_gradLinear, (uint32_t)n);
      }
#undef rinc_GRAD_PIXEL
    }
  }
}
static void rinc_span(int y, int x0, int x1, uint8_t c) { /* (x0 to x1, both drawn) */
  if (y < rinc_clipY0 || y >= rinc_clipY1) return;
  if (x0 < rinc_clipX0) x0 = rinc_clipX0;
  if (x1 >= rinc_clipX1) x1 = rinc_clipX1 - 1;
  if (x0 > x1) return;
  rinc_shapeBox(x0, y, x1 - x0 + 1, 1, c);
  rinc_shapePx += (uint32_t)(x1 - x0 + 1); rinc_shapeRows++;
}
static void rinc_shapeCharge(void) { /* (a shape's spans, filled as a rect's rows are; and its rows walked, its edges worked out) */
  if (!rinc_shapeRows) return;
  rinc_charge(rinc_Cost_rect, rinc_shapePx);
  rinc_charge(rinc_Cost_rectRows, rinc_shapeRows);
  rinc_charge(rinc_Cost_shape, rinc_shapeRows);
  rinc_shapePx = rinc_shapeRows = 0;
}
/* row y of a rectangle (rounded by r) or an ellipse (round: 1) in x, y, w, h: its first and last pixel; 0
   if the row has none */
static int rinc_rowOf(int round, int x, int y0, int w, int h, int r, int y, int *lo, int *hi) {
  float yc = (float)y + 0.5f;
  if (y < y0 || y >= y0 + h || w <= 0 || h <= 0) return 0;
  if (round) {
    float a = (float)w * 0.5f, b = (float)h * 0.5f, t = (yc - ((float)y0 + b)) / b, hw;
    if (t <= -1.0f || t >= 1.0f) return 0;
    hw = a * sqrtf(1.0f - t * t);
    *lo = (int)ceilf((float)x + a - hw - 0.5f); *hi = (int)floorf((float)x + a + hw - 0.5f);
  } else {
    float d = 0, hw;
    *lo = x; *hi = x + w - 1;
    if (r <= 0) return 1;
    if (yc < (float)(y0 + r)) d = (float)(y0 + r) - yc;
    else if (yc > (float)(y0 + h - r)) d = yc - (float)(y0 + h - r);
    else return 1;
    hw = d >= (float)r ? 0.0f : sqrtf((float)(r * r) - d * d);
    *lo = (int)ceilf((float)(x + r) - hw - 0.5f); *hi = (int)floorf((float)(x + w - r) + hw - 0.5f);
  }
  return *lo <= *hi;
}
/* a rectangle or an ellipse, drawn: filled, or its outline (each row's ends, reaching to the next row's
   and the one before's, so the edge has no gaps; the first and last rows whole). Each row's worked out
   once: the one before and this one kept as it goes on */
static void rinc_roundShape(int round, int x, int y0, int w, int h, int r, int outline, uint8_t c) {
  int y = y0 < rinc_clipY0 ? rinc_clipY0 : y0, end = y0 + h > rinc_clipY1 ? rinc_clipY1 : y0 + h, lo, hi, plo = 0, phi = 0, nlo = 0, nhi = 0, hasP, hasN, has;
  if (!round) { if (r > w / 2) r = w / 2; if (r > h / 2) r = h / 2; }
  if (!outline) {
    for (; y < end; y++) if (rinc_rowOf(round, x, y0, w, h, r, y, &lo, &hi)) rinc_span(y, lo, hi, c);
    return;
  }
  hasP = rinc_rowOf(round, x, y0, w, h, r, y - 1, &plo, &phi);
  has = rinc_rowOf(round, x, y0, w, h, r, y, &lo, &hi);
  for (; y < end; y++, plo = lo, phi = hi, hasP = has, lo = nlo, hi = nhi, has = hasN) {
    int l, rr;
    hasN = rinc_rowOf(round, x, y0, w, h, r, y + 1, &nlo, &nhi);
    if (!has) continue;
    if (!hasP || !hasN) { rinc_span(y, lo, hi, c); continue; }
    l = (plo > nlo ? plo : nlo) - 1; rr = (phi < nhi ? phi : nhi) + 1;
    if (l < lo) l = lo;
    if (rr > hi) rr = hi;
    if (l >= rr - 1) { rinc_span(y, lo, hi, c); continue; }
    rinc_span(y, lo, l, c); rinc_span(y, rr, hi, c);
  }
}
static void rinc_hostRect(rio_Vm *v, rio_Val *a) {
  pc_Shape how;
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 5, &how, sizeof how);
  if (rinc_tmOn) { /* (transformed, a polygon: filled, its area's edge; outlined, through its edge pixels; its corners rounded as quarter ellipses) */
    float in = how.outline ? 0 : 0.5f, x0 = (float)a[0].i - in, y0 = (float)a[1].i - in, x1 = (float)a[0].i + (float)a[2].i - 1 + in, y1 = (float)a[1].i + (float)a[3].i - 1 + in, r = (float)how.radius; int k = 0;
    if (a[2].i <= 0 || a[3].i <= 0) return;
    if (r > (float)a[2].i / 2) r = (float)a[2].i / 2;
    if (r > (float)a[3].i / 2) r = (float)a[3].i / 2;
    if (r <= 0) {
      rinc_tpts[0] = x0; rinc_tpts[1] = y0; rinc_tpts[2] = x1; rinc_tpts[3] = y0; rinc_tpts[4] = x1; rinc_tpts[5] = y1; rinc_tpts[6] = x0; rinc_tpts[7] = y1; k = 4;
    } else {
      int m = (int)r + 2; float q = r - 0.5f + in;
      if (m > rinc_TPTS / 4) m = rinc_TPTS / 4;
      k = rinc_tptsArc(k, x1 - q, y0 + q, q, q, -1.5707963f, 1.5707963f, m);
      k = rinc_tptsArc(k, x1 - q, y1 - q, q, q, 0, 1.5707963f, m);
      k = rinc_tptsArc(k, x0 + q, y1 - q, q, q, 1.5707963f, 1.5707963f, m);
      k = rinc_tptsArc(k, x0 + q, y0 + q, q, q, 3.1415927f, 1.5707963f, m);
    }
    rinc_tptsDraw(k, how.outline, 0, (uint8_t)a[4].i);
    return;
  }
  if (!how.outline && how.radius <= 0) { /* (as ever: rows filled) */
    int x0 = a[0].i, y0 = a[1].i, x1 = x0 + a[2].i, y1 = y0 + a[3].i;
    if (x0 < rinc_clipX0) x0 = rinc_clipX0;
    if (y0 < rinc_clipY0) y0 = rinc_clipY0;
    if (x1 > rinc_clipX1) x1 = rinc_clipX1;
    if (y1 > rinc_clipY1) y1 = rinc_clipY1;
    rinc_charge(rinc_Cost_rect, x1 > x0 && y1 > y0 ? (uint32_t)((x1 - x0) * (y1 - y0)) : 0);
    rinc_charge(rinc_Cost_rectRows, x1 > x0 && y1 > y0 ? (uint32_t)(y1 - y0) : 0);
    rinc_charge(rinc_Cost_rectNarrow, x1 > x0 && y1 > y0 ? (uint32_t)((x1 - x0 < 8 ? x1 - x0 : 8) * (y1 - y0)) : 0);
    if (x0 < x1 && y0 < y1) rinc_shapeBox(x0, y0, x1 - x0, y1 - y0, (uint8_t)a[4].i);
    return;
  }
  rinc_roundShape(0, a[0].i, a[1].i, a[2].i, a[3].i, how.radius, how.outline, (uint8_t)a[4].i);
  rinc_shapeCharge();
}
static void rinc_hostEllipse(rio_Vm *v, rio_Val *a) {
  pc_Shape how;
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 5, &how, sizeof how);
  if (rinc_tmOn) { /* (transformed: a polygon around it, a point a few pixels along) */
    float rx = (float)a[2].i * 0.5f, ry = (float)a[3].i * 0.5f; int m;
    if (a[2].i <= 0 || a[3].i <= 0) return;
    m = (int)((rx + ry) * 1.6f) + 8;
    if (m > rinc_TPTS) m = rinc_TPTS;
    float in = how.outline ? 0.5f : 0;
    rinc_tptsArc(0, (float)a[0].i + rx - 0.5f, (float)a[1].i + ry - 0.5f, rx - in, ry - in, 0, 6.2831853f * (float)(m - 1) / (float)m, m);
    rinc_tptsDraw(m, how.outline, 0, (uint8_t)a[4].i);
    return;
  }
  rinc_roundShape(1, a[0].i, a[1].i, a[2].i, a[3].i, 0, how.outline, (uint8_t)a[4].i);
  rinc_shapeCharge();
}
/* a line from x0, y0 to x1, y1 (both drawn): clipped to the screen first (Cohen-Sutherland, so a line far
   off it costs nothing), then a pixel a step (Bresenham) */
static int rinc_outcode(int64_t x, int64_t y) {
  return (x < rinc_clipX0) | (x >= rinc_clipX1) << 1 | (y < rinc_clipY0) << 2 | (y >= rinc_clipY1) << 3;
}
static void rinc_line(int64_t x0, int64_t y0, int64_t x1, int64_t y1, uint8_t c) {
  int c0 = rinc_outcode(x0, y0), c1 = rinc_outcode(x1, y1), k;
  int64_t W = rinc_clipX1 - 1, H = rinc_clipY1 - 1, X0 = rinc_clipX0, Y0 = rinc_clipY0;
  int dx, dy, sx, sy, err, n = 0, stride = rinc_tgtStride, shade = rinc_shade != 0, grad = rinc_gradOn;
  uint8_t *base = rinc_tgt; /* (read once: a byte written could be any global) */
  for (k = 0; k < 8 && (c0 | c1); k++) {
    int out = c0 ? c0 : c1; int64_t x, y;
    if (c0 & c1) return;
    if (out & 8) { x = x0 + (x1 - x0) * (H - y0) / (y1 - y0); y = H; }
    else if (out & 4) { x = x0 + (x1 - x0) * (Y0 - y0) / (y1 - y0); y = Y0; }
    else if (out & 2) { y = y0 + (y1 - y0) * (W - x0) / (x1 - x0); x = W; }
    else { y = y0 + (y1 - y0) * (X0 - x0) / (x1 - x0); x = X0; }
    if (out == c0) { x0 = x; y0 = y; c0 = rinc_outcode(x0, y0); } else { x1 = x; y1 = y; c1 = rinc_outcode(x1, y1); }
  }
  if (c0 | c1) return;
  dx = (int)(x1 > x0 ? x1 - x0 : x0 - x1); dy = -(int)(y1 > y0 ? y1 - y0 : y0 - y1);
  sx = x0 < x1 ? 1 : -1; sy = y0 < y1 ? 1 : -1; err = dx + dy;
  for (;;) {
    { uint8_t *p = base + y0 * stride + x0, k = grad ? (uint8_t)rinc_gradAt((int)x0, (int)y0) : c; *p = shade ? rinc_shaded(k, *p) : k; } n++;
    if (x0 == x1 && y0 == y1) break;
    int e2 = 2 * err; /* (before either step: both judged by it) */
    if (e2 >= dy) { err += dy; x0 += sx; }
    if (e2 <= dx) { err += dx; y0 += sy; }
  }
  rinc_charge(rinc_Cost_line, (uint32_t)n);
  if (grad) rinc_charge(rinc_Cost_gradPoint, (uint32_t)n);
  if (shade) rinc_charge(rinc_Cost_shade, (uint32_t)n);
}
static void rinc_hostLine(rio_Vm *v, rio_Val *a) {
  (void)v;
  if (rinc_tmOn) {
    float x0 = (float)a[0].i, y0 = (float)a[1].i, x1 = (float)a[2].i, y1 = (float)a[3].i;
    rinc_tmPoint(&x0, &y0); rinc_tmPoint(&x1, &y1);
    rinc_line(rinc_px(x0), rinc_px(y0), rinc_px(x1), rinc_px(y1), (uint8_t)a[4].i);
    rinc_shapeCharge();
    return;
  }
  rinc_line(a[0].i, a[1].i, a[2].i, a[3].i, (uint8_t)a[4].i);
  rinc_shapeCharge();
}
/* a point's pixel: the one its position's nearest (far off the screen: far off it, still) */
static int64_t rinc_px(float v) { return v > 1e9f ? 1000000000 : v < -1e9f ? -1000000000 : (int64_t)floorf(v + 0.5f); }
/* curve(from, c1, c2, to, c): a cubic Bezier, as lines between points along it, enough that each is a few
   pixels at most (its control points' path long: more); the points by forward differences (adds alone, a
   point), each rounded to the nearest pixel, the last its end exactly */
static void rinc_hostCurve(rio_Vm *v, rio_Val *a) {
  float q[8]; int k;
  for (k = 0; k < 8; k++) q[k] = a[k].f;
  if (rinc_tmOn) for (k = 0; k < 4; k++) rinc_tmPoint(&q[k * 2], &q[k * 2 + 1]); /* (a curve transformed: its points transformed) */
  float x0 = q[0], y0 = q[1], x1 = q[2], y1 = q[3], x2 = q[4], y2 = q[5], x3 = q[6], y3 = q[7]; /* (its points: between pixels too) */
  float len = fabsf(x1 - x0) + fabsf(y1 - y0) + fabsf(x2 - x1) + fabsf(y2 - y1) + fabsf(x3 - x2) + fabsf(y3 - y2), h, h2, h3;
  float ax = -x0 + 3 * x1 - 3 * x2 + x3, ay = -y0 + 3 * y1 - 3 * y2 + y3, bx = 3 * x0 - 6 * x1 + 3 * x2, by = 3 * y0 - 6 * y1 + 3 * y2, cx = 3 * (x1 - x0), cy = 3 * (y1 - y0);
  float px, py, dx, dy, ddx, ddy, dddx, dddy;
  int n = (int)(len / 4) + 1, i, drew = 0; int64_t lx = rinc_px(x0), ly = rinc_px(y0), ex = rinc_px(x3), ey = rinc_px(y3);
  uint8_t c = (uint8_t)a[8].i;
  (void)v;
  if (n > 512) n = 512; /* (a curve far off the screen: its lines cut off there, cheaply) */
  h = 1.0f / (float)n; h2 = h * h; h3 = h2 * h;
  px = x0; py = y0;
  dx = ax * h3 + bx * h2 + cx * h; dy = ay * h3 + by * h2 + cy * h;
  ddx = 6 * ax * h3 + 2 * bx * h2; ddy = 6 * ay * h3 + 2 * by * h2;
  dddx = 6 * ax * h3; dddy = 6 * ay * h3;
  for (i = 1; i <= n; i++) {
    int64_t nx, ny;
    px += dx; py += dy; dx += ddx; dy += ddy; ddx += dddx; ddy += dddy;
    nx = i == n ? ex : rinc_px(px); ny = i == n ? ey : rinc_px(py);
    if (nx == lx && ny == ly) continue;
    rinc_line(lx, ly, nx, ny, c);
    lx = nx; ly = ny; drew = 1;
  }
  if (!drew) rinc_line(lx, ly, lx, ly, c); /* (a curve of no length: its pixel) */
  rinc_shapeCharge();
}
/* polygon(points, c, how?): its corners in order, the last joined to the first. Filled: each row, where
   its edges cross it (at most rinc_CROSSINGS a row: past that, the rest left out), sorted, filled where the
   edges wind around (non-zero: one crossing itself or another still filled), a flat edge on a row drawn
   whole; nothing kept between rows, so no room's needed. Outlined: its edges, as line draws them */
#define rinc_CROSSINGS 64
/* a polygon's points (n of them, x and y each), drawn: filled (non-zero), or (stroke) its edges, the last
   to the first if it's closed */
/* point i of pt, through the transform if tm */
static void rinc_ptAt(const float *pt, int i, int tm, float *x, float *y) { *x = pt[i * 2]; *y = pt[i * 2 + 1]; if (tm) rinc_tmPoint(x, y); }
static void rinc_polyStroke(const float *pt, int n, int closed, int tm, uint8_t c) {
  int i;
  for (i = 0; i < (closed ? (n == 2 ? 1 : n) : n - 1); i++) { /* (two points: one line, not there and back) */
    float x0, y0, x1, y1;
    rinc_ptAt(pt, i, tm, &x0, &y0); rinc_ptAt(pt, (i + 1) % n, tm, &x1, &y1);
    rinc_line(rinc_px(x0), rinc_px(y0), rinc_px(x1), rinc_px(y1), c);
  }
}
/* a band of rinc_BAND rows' crossings, from one walk of a path's or polygon's edges (a walk a row made a
   ring's arcs, or a turned ellipse's points, again for each row): rinc_BANDX a row (the stack's small); a row with more, over, and the band walked a row at a
   time instead */
#define rinc_BAND 8
#define rinc_BANDX 12
typedef struct { int y, n, over; uint8_t c; uint8_t k[rinc_BAND]; float xs[rinc_BAND][rinc_BANDX]; int8_t dirs[rinc_BAND][rinc_BANDX]; } rinc_PathBand;
static void rinc_bandCross(float x0, float y0, float x1, float y1, void *ud) {
  rinc_PathBand *b = (rinc_PathBand *)ud; int r, r0, r1, j;
  if (y0 == y1) { /* (flat: its span, on its row, as a row at a time draws it) */
    if (y0 == floorf(y0) && y0 >= (float)b->y && y0 < (float)(b->y + b->n)) rinc_span((int)y0, (int)ceilf(fminf(x0, x1) - 0.0001f), (int)floorf(fmaxf(x0, x1) + 0.0001f), b->c);
    return;
  }
  r0 = (int)ceilf(fminf(y0, y1)) - b->y; r1 = (int)ceilf(fmaxf(y0, y1)) - b->y; /* (the rows yy with min <= yy < max) */
  if (r0 < 0) r0 = 0;
  if (r1 > b->n) r1 = b->n;
  for (r = r0; r < r1; r++) {
    float yy = (float)(b->y + r), x = x0 + (yy - y0) * (x1 - x0) / (y1 - y0);
    if (b->k[r] >= rinc_BANDX) { b->over = 1; continue; }
    for (j = b->k[r]; j > 0 && b->xs[r][j - 1] > x; j--) { b->xs[r][j] = b->xs[r][j - 1]; b->dirs[r][j] = b->dirs[r][j - 1]; }
    b->xs[r][j] = x; b->dirs[r][j] = (int8_t)(y1 > y0 ? 1 : -1); b->k[r]++;
  }
}
/* a polygon's row y: its edges' crossings, filled between where they wind around */
static void rinc_polyRow(const float *pt, int n, int tm, int y, uint8_t c) {
  float xs[rinc_CROSSINGS]; int8_t dirs[rinc_CROSSINGS]; int i;
  {
    int k = 0, j, w = 0;
    float x0, y0, x1, y1, yy = (float)y;
    rinc_ptAt(pt, n - 1, tm, &x1, &y1);
    for (i = 0; i < n; i++) { /* (each edge: the point before to this one) */
      x0 = x1; y0 = y1;
      rinc_ptAt(pt, i, tm, &x1, &y1);
      if (y0 == y1) { if (y0 == yy) rinc_span(y, (int)ceilf(fminf(x0, x1) - 0.0001f), (int)floorf(fmaxf(x0, x1) + 0.0001f), c); continue; } /* (flat, on this row: whole) */
      if (yy < fminf(y0, y1) || yy >= fmaxf(y0, y1)) continue; /* (each edge from its top row, not its bottom one: a corner crossed once) */
      if (k < rinc_CROSSINGS) {
        float x = x0 + (yy - y0) * (x1 - x0) / (y1 - y0); int8_t d = y1 > y0 ? 1 : -1;
        for (j = k; j > 0 && xs[j - 1] > x; j--) { xs[j] = xs[j - 1]; dirs[j] = dirs[j - 1]; } /* (in order, as they come: few a row) */
        xs[j] = x; dirs[j] = d; k++;
      }
    }
    for (j = 0; j + 1 < k; j++) {
      w += dirs[j];
      if (w) rinc_span(y, (int)ceilf(xs[j] - 0.0001f), (int)floorf(xs[j + 1] + 0.0001f), c);
    }
  }
}
static void rinc_polyFill(const float *pt, int n, int tm, int corners, uint8_t c) {
  float lo, hi, px, py; int i, y, top, bottom;
  if (n < 3) { rinc_polyStroke(pt, n, 1, tm, c); return; }
  rinc_ptAt(pt, 0, tm, &px, &py);
  lo = hi = py;
  for (i = 1; i < n; i++) { rinc_ptAt(pt, i, tm, &px, &py); if (py < lo) lo = py; if (py > hi) hi = py; }
  top = lo < (float)rinc_clipY0 ? rinc_clipY0 : (int)ceilf(lo); bottom = hi >= (float)rinc_clipY1 ? rinc_clipY1 - 1 : (int)floorf(hi);
  if (top <= bottom) rinc_charge(rinc_Cost_edges, (uint32_t)n * (uint32_t)((bottom - top) / rinc_BAND + 1)); /* (each band walks every edge) */
  for (y = top; y <= bottom; y += rinc_BAND) { /* (a band of rows a walk of its edges; a row with too many crossings: a row a walk) */
    rinc_PathBand band; int r, last = y + rinc_BAND - 1 > bottom ? bottom : y + rinc_BAND - 1;
    float x0, y0, x1, y1;
    band.y = y; band.n = last - y + 1; band.over = 0; band.c = c; memset(band.k, 0, sizeof band.k);
    rinc_ptAt(pt, n - 1, tm, &x1, &y1);
    for (i = 0; i < n; i++) {
      x0 = x1; y0 = y1;
      rinc_ptAt(pt, i, tm, &x1, &y1);
      if (fmaxf(y0, y1) >= (float)y && fminf(y0, y1) <= (float)last) rinc_bandCross(x0, y0, x1, y1, &band);
    }
    for (r = 0; r < band.n; r++) {
      int j, w = 0;
      if (band.over) { rinc_polyRow(pt, n, tm, y + r, c); continue; } /* (as before: flat edges drawn again, the same) */
      for (j = 0; j + 1 < band.k[r]; j++) {
        w += band.dirs[r][j];
        if (w) rinc_span(y + r, (int)ceilf(band.xs[r][j] - 0.0001f), (int)floorf(band.xs[r][j + 1] + 0.0001f), c);
      }
    }
  }
  for (i = 0; i < n && corners; i++) { /* (its corners, pixels: each in, as a triangle's) */
    int64_t cx, cy;
    rinc_ptAt(pt, i, tm, &px, &py);
    cx = rinc_px(px); cy = rinc_px(py);
    rinc_span((int)(cy < -1 ? -1 : cy > rinc_H ? rinc_H : cy), (int)(cx < -1 ? -1 : cx > rinc_W ? rinc_W : cx), (int)(cx < -1 ? -1 : cx > rinc_W ? rinc_W : cx), c); /* (rinc_span clips it) */
  }
}
/* the points kept (rinc_tpts, n of them), transformed, drawn as a polygon: filled, or its outline */
static void rinc_tptsDraw(int n, int outline, int corners, uint8_t c) {
  if (outline) rinc_polyStroke(rinc_tpts, n, 1, 1, c); else rinc_polyFill(rinc_tpts, n, 1, corners, c);
  rinc_shapeCharge();
}
/* an ellipse's points (or, a quarter each, a rounded rect's corners) into rinc_tpts from k: center cx, cy,
   radii rx, ry, from angle a0 over sweep, m of them; where it got to */
static int rinc_tptsArc(int k, float cx, float cy, float rx, float ry, float a0, float sweep, int m) {
  int j;
  for (j = 0; j < m && k < rinc_TPTS; j++, k++) {
    float t = a0 + sweep * (float)j / (float)(m > 1 ? m - 1 : 1);
    rinc_tpts[k * 2] = cx + rx * cosf(t); rinc_tpts[k * 2 + 1] = cy + ry * sinf(t);
  }
  return k;
}
static void rinc_hostPolygon(rio_Vm *v, rio_Val *a) {
  const float *pt = (const float *)rio_sliceBytes(v, a); int n = (int)a[1].u; /* (its points: x, y each, between pixels too) */
  uint8_t c = (uint8_t)a[2].i; pc_Shape how;
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 3, &how, sizeof how);
  if (!pt || n <= 0) return;
  if (how.outline || n < 3) rinc_polyStroke(pt, n, 1, rinc_tmOn, c); else rinc_polyFill(pt, n, rinc_tmOn, 1, c); /* (transformed: each point as it's read) */
  rinc_shapeCharge();
}
/* path(points, kinds, c, how?): Path's points, each with its kind (M a part's start; L a line to it; c c C
   a curve, its pulls and its end; a r A an arc, its center, its radii, its angles; Z closed). Walked a
   flat piece at a time (curves and arcs as lines a few pixels long), each piece handed to seg; with rows
   lo to hi asked for, a curve or arc wholly outside them isn't flattened (just its end taken) */
typedef void (*rinc_Seg)(float x0, float y0, float x1, float y1, void *ud);
static void rinc_pathWalk(const float *pt, const char *kd, int n, float lo, float hi, int closeAll, rinc_Seg seg, void *ud) {
  float cx = 0, cy = 0, sx = 0, sy = 0; int has = 0, i;
  for (i = 0; i < n; i++) {
    char k = kd[i]; float px = pt[i * 2], py = pt[i * 2 + 1];
    if (k == 'M') {
      if (closeAll && has && (cx != sx || cy != sy)) seg(cx, cy, sx, sy, ud);
      cx = sx = px; cy = sy = py; has = 1;
    } else if (k == 'L') {
      if (has) seg(cx, cy, px, py, ud); else { sx = px; sy = py; has = 1; }
      cx = px; cy = py;
    } else if (k == 'c' && i + 2 < n && kd[i + 1] == 'c' && kd[i + 2] == 'C') {
      float x1 = px, y1 = py, x2 = pt[i * 2 + 2], y2 = pt[i * 2 + 3], x3 = pt[i * 2 + 4], y3 = pt[i * 2 + 5];
      if (!has) { sx = cx = x1; sy = cy = y1; has = 1; }
      if (!(fmaxf(fmaxf(cy, y1), fmaxf(y2, y3)) < lo || fminf(fminf(cy, y1), fminf(y2, y3)) > hi)) {
        float len = fabsf(x1 - cx) + fabsf(y1 - cy) + fabsf(x2 - x1) + fabsf(y2 - y1) + fabsf(x3 - x2) + fabsf(y3 - y2);
        float ax = -cx + 3 * x1 - 3 * x2 + x3, ay = -cy + 3 * y1 - 3 * y2 + y3, bx = 3 * cx - 6 * x1 + 3 * x2, by = 3 * cy - 6 * y1 + 3 * y2, ex = 3 * (x1 - cx), ey = 3 * (y1 - cy);
        int m = (int)(len / 4) + 1, j; float h, h2, h3, qx = cx, qy = cy, dx, dy, ddx, ddy, dddx, dddy;
        if (m > 256) m = 256;
        h = 1.0f / (float)m; h2 = h * h; h3 = h2 * h;
        dx = ax * h3 + bx * h2 + ex * h; dy = ay * h3 + by * h2 + ey * h;
        ddx = 6 * ax * h3 + 2 * bx * h2; ddy = 6 * ay * h3 + 2 * by * h2; dddx = 6 * ax * h3; dddy = 6 * ay * h3;
        for (j = 1; j <= m; j++) {
          float nx = j == m ? x3 : qx + dx, ny = j == m ? y3 : qy + dy;
          seg(qx, qy, nx, ny, ud);
          qx = nx; qy = ny; dx += ddx; dy += ddy; ddx += dddx; ddy += dddy;
        }
      }
      cx = x3; cy = y3; i += 2;
    } else if (k == 'a' && i + 2 < n && kd[i + 1] == 'r' && kd[i + 2] == 'A') {
      float ox = px, oy = py, rx = fabsf(pt[i * 2 + 2]), ry = fabsf(pt[i * 2 + 3]), a0 = pt[i * 2 + 4], a1 = pt[i * 2 + 5];
      float bx = ox + rx * cosf(a0), by = oy + ry * sinf(a0), ex = ox + rx * cosf(a1), ey = oy + ry * sinf(a1);
      if (has) seg(cx, cy, bx, by, ud); else { sx = bx; sy = by; has = 1; }
      if (!(oy + ry < lo || oy - ry > hi)) {
        float sweep = a1 - a0, r = rx > ry ? rx : ry; int m = (int)(fabsf(sweep) * r / 3) + 2, j; float qx = bx, qy = by;
        float cs, sn, ux = cosf(a0), uy = sinf(a0);
        if (m > 256) m = 256;
        cs = cosf(sweep / (float)m); sn = sinf(sweep / (float)m); /* (each step a turn by the same angle: no sin or cos a
                                                                      point, as a filled path walks it again each row) */
        for (j = 1; j <= m; j++) {
          float tx = ux * cs - uy * sn, nx, ny;
          uy = ux * sn + uy * cs; ux = tx;
          nx = j == m ? ex : ox + rx * ux; ny = j == m ? ey : oy + ry * uy;
          seg(qx, qy, nx, ny, ud);
          qx = nx; qy = ny;
        }
      }
      cx = ex; cy = ey; i += 2;
    } else if (k == 'Z') {
      if (has && (cx != sx || cy != sy)) seg(cx, cy, sx, sy, ud);
      cx = sx; cy = sy;
    }
  }
  if (closeAll && has && (cx != sx || cy != sy)) seg(cx, cy, sx, sy, ud);
}
typedef struct { int y, k; uint8_t c; float xs[rinc_CROSSINGS]; int8_t dirs[rinc_CROSSINGS]; } rinc_PathRow;
static void rinc_pathCross(float x0, float y0, float x1, float y1, void *ud) { /* (a piece crossing the row: where, which way) */
  rinc_PathRow *r = (rinc_PathRow *)ud; float yy = (float)r->y, x; int j;
  if (y0 == y1) { if (y0 == yy) rinc_span(r->y, (int)ceilf(fminf(x0, x1) - 0.0001f), (int)floorf(fmaxf(x0, x1) + 0.0001f), r->c); return; }
  if (yy < fminf(y0, y1) || yy >= fmaxf(y0, y1) || r->k >= rinc_CROSSINGS) return;
  x = x0 + (yy - y0) * (x1 - x0) / (y1 - y0);
  for (j = r->k; j > 0 && r->xs[j - 1] > x; j--) { r->xs[j] = r->xs[j - 1]; r->dirs[j] = r->dirs[j - 1]; }
  r->xs[j] = x; r->dirs[j] = (int8_t)(y1 > y0 ? 1 : -1); r->k++;
}
static void rinc_pathLine(float x0, float y0, float x1, float y1, void *ud) { rinc_line(rinc_px(x0), rinc_px(y0), rinc_px(x1), rinc_px(y1), *(uint8_t *)ud); }
typedef struct { rinc_Seg seg; void *ud; } rinc_TmSeg; /* (a piece, transformed, then handed on) */
static void rinc_tmSeg(float x0, float y0, float x1, float y1, void *ud) {
  rinc_TmSeg *t = (rinc_TmSeg *)ud;
  rinc_tmPoint(&x0, &y0); rinc_tmPoint(&x1, &y1);
  t->seg(x0, y0, x1, y1, t->ud);
}
static void rinc_hostPath(rio_Vm *v, rio_Val *a) {
  const float *pt = (const float *)rio_sliceBytes(v, a); const char *kd = (const char *)rio_sliceBytes(v, a + 2);
  int n = (int)a[1].u, i, y, top, bottom; uint8_t c = (uint8_t)a[4].i; pc_Shape how; float lo = 1e30f, hi = -1e30f;
  rinc_PathRow row;
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 5, &how, sizeof how);
  if (!pt || !kd || n <= 0) return;
  if ((int)a[3].u < n) n = (int)a[3].u;
  if (how.outline) {
    rinc_TmSeg t = {rinc_pathLine, &c};
    if (rinc_tmOn) rinc_pathWalk(pt, kd, n, -1e30f, 1e30f, 0, rinc_tmSeg, &t); else rinc_pathWalk(pt, kd, n, -1e30f, 1e30f, 0, rinc_pathLine, &c);
    rinc_shapeCharge();
    return;
  }
  for (i = 0; i < n; i++) { /* (its rows: its points', an arc's its center's give or take its radius; transformed, its box's corners') */
    float px = pt[i * 2], py = pt[i * 2 + 1], r = 0, rr = 0; int k;
    if (kd[i] == 'r' || kd[i] == 'A') continue;
    if (kd[i] == 'a' && i + 1 < n) { rr = fabsf(pt[i * 2 + 2]); r = fabsf(pt[i * 2 + 3]); }
    for (k = 0; k < 4; k++) {
      float qx = px + (k & 1 ? rr : -rr), qy = py + (k & 2 ? r : -r);
      if (rinc_tmOn) rinc_tmPoint(&qx, &qy);
      if (qy < lo) lo = qy;
      if (qy > hi) hi = qy;
    }
  }
  top = lo < (float)rinc_clipY0 ? rinc_clipY0 : (int)ceilf(lo); bottom = hi >= (float)rinc_clipY1 ? rinc_clipY1 - 1 : (int)floorf(hi);
  if (top <= bottom) rinc_charge(rinc_Cost_edges, (uint32_t)n * (uint32_t)((bottom - top) / rinc_BAND + 1)); /* (each band walks every edge) */
  row.c = c;
  for (y = top; y <= bottom; y += rinc_BAND) { /* (a band of rows a walk; a row with too many crossings: a row a walk) */
    rinc_PathBand band; int r, last = y + rinc_BAND - 1 > bottom ? bottom : y + rinc_BAND - 1;
    band.y = y; band.n = last - y + 1; band.over = 0; band.c = c; memset(band.k, 0, sizeof band.k);
    if (rinc_tmOn) { rinc_TmSeg t = {rinc_bandCross, &band}; rinc_pathWalk(pt, kd, n, -1e30f, 1e30f, 1, rinc_tmSeg, &t); } /* (its rows in its own space aren't the screen's) */
    else rinc_pathWalk(pt, kd, n, (float)y, (float)last, 1, rinc_bandCross, &band);
    for (r = 0; r < band.n; r++) {
      int j, w = 0, yy = y + r;
      const float *xs = band.xs[r]; const int8_t *dirs = band.dirs[r]; int k = band.k[r];
      if (band.over) { /* (as before: this row walked alone, its crossings all kept; flat pieces drawn again, the same) */
        row.y = yy; row.k = 0;
        if (rinc_tmOn) { rinc_TmSeg t = {rinc_pathCross, &row}; rinc_pathWalk(pt, kd, n, -1e30f, 1e30f, 1, rinc_tmSeg, &t); }
        else rinc_pathWalk(pt, kd, n, (float)yy, (float)yy, 1, rinc_pathCross, &row);
        xs = row.xs; dirs = row.dirs; k = row.k;
      }
      for (j = 0; j + 1 < k; j++) {
        w += dirs[j];
        if (w) rinc_span(yy, (int)ceilf(xs[j] - 0.0001f), (int)floorf(xs[j + 1] + 0.0001f), c);
      }
    }
  }
  rinc_shapeCharge();
}
/* a triangle: filled, each row the span between its edges (a pixel's drawn if it's between them, its
   corners' pixels in); or its outline, three lines */
static void rinc_hostTriangle(rio_Vm *v, rio_Val *a) {
  pc_Shape how; int i, y, top, bottom; uint8_t c = (uint8_t)a[6].i;
  float px[3], py[3];
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 7, &how, sizeof how);
  for (i = 0; i < 3; i++) { px[i] = (float)a[i * 2].i; py[i] = (float)a[i * 2 + 1].i; }
  if (rinc_tmOn) { /* (transformed: a polygon of three) */
    for (i = 0; i < 3; i++) { rinc_tpts[i * 2] = px[i]; rinc_tpts[i * 2 + 1] = py[i]; }
    rinc_tptsDraw(3, how.outline, 1, c);
    return;
  }
  if (how.outline) {
    for (i = 0; i < 3; i++) rinc_line(a[i * 2].i, a[i * 2 + 1].i, a[(i + 1) % 3 * 2].i, a[(i + 1) % 3 * 2 + 1].i, c);
    rinc_shapeCharge();
    return;
  }
  top = (int)ceilf(fminf(py[0], fminf(py[1], py[2]))); bottom = (int)floorf(fmaxf(py[0], fmaxf(py[1], py[2])));
  if (top < rinc_clipY0) top = rinc_clipY0;
  if (bottom >= rinc_clipY1) bottom = rinc_clipY1 - 1;
  float slope[3]; /* (each edge's x a row: worked out once) */
  for (i = 0; i < 3; i++) slope[i] = py[i] == py[(i + 1) % 3] ? 0 : (px[(i + 1) % 3] - px[i]) / (py[(i + 1) % 3] - py[i]);
  for (y = top; y <= bottom; y++) {
    float lo = 1e30f, hi = -1e30f, yy = (float)y;
    for (i = 0; i < 3; i++) {
      float xa = px[i], ya = py[i], xb = px[(i + 1) % 3], yb = py[(i + 1) % 3], x;
      if (ya == yb) { if (ya == yy) { lo = fminf(lo, fminf(xa, xb)); hi = fmaxf(hi, fmaxf(xa, xb)); } continue; }
      if (yy < fminf(ya, yb) || yy > fmaxf(ya, yb)) continue;
      x = xa + (yy - ya) * slope[i];
      lo = fminf(lo, x); hi = fmaxf(hi, x);
    }
    if (lo <= hi) rinc_span(y, (int)ceilf(lo - 0.0001f), (int)floorf(hi + 0.0001f), c);
  }
  rinc_shapeCharge();
}
/* print(s, pos, c, how?) and textSize(s, how?): text laid out (rinc_textLay), 6 pixels a character and
   how.font.line a line (0: its cell's height; Rinc's own, 9), a newline starting one, and with how.width (pc.Text) lines broken to fit it: at the last
   space that fits (the space itself not drawn), or, for a word longer than a line, where it must. Drawn
   (draw: at x, y in color c), or just measured: its widest line's width (a character 5 wide, the last
   one's gap not counted) and its height, into size */
#define rinc_CHAR_W 6
#define rinc_LINE_H 9
/* a font, as print uses it (pc.Font, its views read): none (font.px NULL) for Rinc's own, 5x11 in 6x12, compact
   unless the line asks for more: a line of 9 (the default) leaves out its glyphs' top 3 rows (above every ASCII
   glyph: the accents over capitals), a line of 12 has them all (top: the rows left out; rows: those drawn) */
typedef struct { const uint8_t *px, *glyphs; int pw, ph, cw, ch, first, last, line, gap, space, colors, across, nglyphs, top, rows; rinc_Pic pic; } rinc_Font;
static void rinc_fontOf(rio_Vm *v, const pc_Font *f, rinc_Font *u) {
  int lh, cut;
  memset(u, 0, sizeof *u);
  u->line = f->line; /* (Rinc's own font's line spacing too: {font = {line = 12}}) */
  lh = u->line > 0 ? u->line : rinc_LINE_H; cut = rinc_fontHeight() + 1 - lh;
  u->top = cut < 0 ? 0 : cut > rinc_fontTopRows() ? rinc_fontTopRows() : cut;
  u->rows = rinc_fontHeight() - u->top;
  if (f->cell[0] <= 0 || f->cell[1] <= 0 || f->last < f->first || f->image.size[0] <= 0) return;
  if (!rinc_picOf(v, &f->image, 0, &u->pic)) return; /* (its picture: any depth) */
  u->px = u->pic.px;
  u->pw = f->image.size[0]; u->ph = f->image.size[1]; u->cw = f->cell[0]; u->ch = f->cell[1];
  u->first = f->first; u->last = f->last; u->line = f->line; u->gap = f->gap; u->space = u->cw / 2; u->colors = f->colors;
  u->across = f->across > 0 ? f->across : u->pw / u->cw > 0 ? u->pw / u->cw : 1;
  u->glyphs = f->glyphs.len ? (const uint8_t *)rio_viewBytes(v, f->glyphs) : 0;
  u->nglyphs = u->glyphs ? (int)f->glyphs.len / 2 : 0;
}
/* a button, as text names it: a circled capital (U+24B6 Ⓐ to U+24CF Ⓩ: Ⓐ Ⓑ Ⓧ Ⓨ for the buttons), drawn as a
   badge, its letter cut out of a rounded box (docs/spec/screen.md#buttons): the letter, or 0. In a font of one
   width (Rinc's own, or an app's fixed one) it's 2 characters wide, as Edit and Help count it (2 columns), the
   letter in its middle; in a proportional font, its letter's width and 2 pixels each side */
static int rinc_badgeOf(int c) { return c >= 0x24B6 && c <= 0x24CF ? 'A' + c - 0x24B6 : 0; }
#define rinc_BADGE_PAD 2 /* (a proportional font's: its box past its letter, each side) */
/* how far a character moves on (its glyph's width and the gap after it), and the gap past a line's last */
static int rinc_advance(const rinc_Font *u, int c) {
  int g;
  if (rinc_badgeOf(c)) /* (a badge: 2 characters; proportional, its letter's and its box's sides) */
    return !u->px || !u->glyphs ? 2 * rinc_advance(u, rinc_badgeOf(c)) : rinc_advance(u, rinc_badgeOf(c)) + 2 * rinc_BADGE_PAD;
  if (!u->px) return rinc_CHAR_W;
  if (!u->glyphs) return u->cw + u->gap; /* (fixed: its cell, and its gap: negative, closer) */
  g = c - u->first;
  if (g < 0 || g >= u->nglyphs) return u->space + u->gap; /* (none: as a space) */
  return u->glyphs[g * 2 + 1] + u->gap;
}
static int rinc_trailing(const rinc_Font *u) { return !u->px ? 1 : u->gap; }
/* a glyph's pixel, transformed (rinc_blitTm's read): the font's (Rinc's own: its bits, from its top row) */
typedef struct { const rinc_Font *u; int c, gx, gy, color; } rinc_TmGlyph;
static int rinc_tmGlyphAt(const void *ud, int i, int j) {
  const rinc_TmGlyph *t = (const rinc_TmGlyph *)ud; int p;
  if (!t->u->px) return rinc_fontBit(t->c, i, t->u->top + j - rinc_fontTopRows()) ? t->color : 0;
  if (t->gx + i >= t->u->pw || t->gy + j >= t->u->ph) return 0;
  p = rinc_picAt(&t->u->pic, t->gx + i, t->gy + j);
  return p ? (t->u->colors ? p : t->color) : 0;
}
/* a badge's pixel (rinc_badge): its box, but its rounded corners and its letter's pixels (where it's cut out) */
typedef struct { rinc_TmGlyph letter; int w, h, dy, pad; } rinc_TmBadge;
static int rinc_badgeAt(const void *ud, int i, int j) {
  const rinc_TmBadge *b = (const rinc_TmBadge *)ud;
  if ((i == 0 || i == b->w - 1) && (j == 0 || j == b->h - 1)) return 0;
  if (i >= b->pad && i < b->w - b->pad && rinc_tmGlyphAt(&b->letter, i - b->pad, j - b->dy)) return 0;
  return b->letter.color;
}
/* letter as a badge at x, y (where its line's glyphs start): Rinc's own font, a box round its capitals' rows
   and a row each side (where a compact line leaves no row above, it and the letter a row down); a font of
   the app's, its cell's height. Its colour's the text's (a font's own colours aside) */
static void rinc_badge(const rinc_Font *u, int letter, int x, int y, int color) {
  static int capTop = -1, capEnd; /* (Rinc's own font's capitals: their rows, compact) */
  rinc_TmBadge b; int top, i, j, cx0 = rinc_clipX0, cx1 = rinc_clipX1, shade = rinc_shade != 0, grad = rinc_gradOn;
  memset(&b, 0, sizeof b);
  b.letter.u = u; b.letter.c = letter; b.letter.color = color;
  b.w = rinc_advance(u, 0x24B6 + letter - 'A') - rinc_trailing(u); /* (its advance but the gap after it) */
  b.pad = (b.w - (rinc_advance(u, letter) - rinc_trailing(u))) / 2; /* (the letter in its middle) */
  if (!u->px) {
    int r0;
    if (capTop < 0)
      for (capTop = 99, capEnd = 0, i = 'A'; i <= 'Z'; i++)
        for (j = 0; j < rinc_fontHeight(); j++)
          for (int k = 0; k < rinc_CHAR_W; k++)
            if (rinc_fontBit(i, k, j)) { if (j < capTop) capTop = j; if (j > capEnd) capEnd = j; }
    r0 = capTop - u->top + rinc_fontTopRows(); /* (the capitals' first row, as drawn) */
    top = r0 >= 1 ? r0 - 1 : 0; /* (the box's first row; none above: it and the letter a row down) */
    b.dy = (r0 >= 1 ? 0 : 1) - top; /* (box row j: the letter's row j - dy) */
    b.h = capEnd - capTop + 3;
  } else {
    int g = letter - u->first, left = 0;
    if (g < 0 || letter > u->last || (u->glyphs && g >= u->nglyphs)) return;
    if (u->glyphs) left = u->glyphs[g * 2];
    b.letter.gx = g % u->across * u->cw + left; b.letter.gy = g / u->across * u->ch;
    top = 0; b.h = u->ch;
  }
  if (rinc_tmOn) { rinc_blitTm(0, 0, 0, 0, b.w, b.h, x, y + top, 1, 1, 0, 0, rinc_badgeAt, &b); return; }
  for (j = 0; j < b.h; j++) {
    int py = y + top + j;
    uint8_t *out;
    if (py < rinc_clipY0 || py >= rinc_clipY1) continue;
    out = rinc_ROW(py); /* (once a row: a byte written could be any global) */
    for (i = 0; i < b.w; i++) {
      int px = x + i, k;
      if (px < cx0 || px >= cx1 || !(k = rinc_badgeAt(&b, i, j))) continue;
      if (grad && !(u->px && u->colors)) k = rinc_gradAt(px, py);
      out[px] = shade ? rinc_shaded(k, out[px]) : (uint8_t)k;
    }
  }
}
static void rinc_glyph(const rinc_Font *u, int c, int x, int y, int color) {
  int g = c - u->first, gx, gy, left = 0, w = u->cw, i, j;
#ifdef rio_METER
  if (!rinc_tmOn) { /* (a badge, any of its rows inside the clip; a sheet font's glyph it has, its rows inside the clip by its width) */
    int h = u->px ? u->ch : rinc_fontHeight(), r0 = y < rinc_clipY0 ? rinc_clipY0 - y : 0, r1 = y + h > rinc_clipY1 ? rinc_clipY1 - y : h;
    if (rinc_badgeOf(c)) { if (r1 > r0) rinc_charge(rinc_Cost_badge, 0); }
    else if (g >= 0 && c <= u->last && (!u->glyphs || g < u->nglyphs) && r1 > r0)
      rinc_charge(rinc_Cost_printFont, (uint32_t)((r1 - r0) * (u->glyphs ? u->glyphs[g * 2 + 1] : u->cw)));
  }
#endif
  if (rinc_badgeOf(c)) { rinc_badge(u, rinc_badgeOf(c), x, y, color); return; }
  if (rinc_tmOn && !u->px) { /* (transformed, Rinc's own font: its cell) */
    rinc_TmGlyph t = {u, c, 0, 0, color};
    rinc_blitTm(0, 0, 0, 0, rinc_CHAR_W, u->rows, x, y, 1, 1, 0, 0, rinc_tmGlyphAt, &t);
    return;
  }
  if (!u->px) { /* (an app's text: clipped; for board speed, the pixels its rows walked) */
#ifdef rio_METER
    uint32_t was = rinc_glyphWalked;
#endif
    rinc_charRows(c, x, y, color, -1, u->top, u->rows | rinc_CLIPPED);
#ifdef rio_METER
    rinc_charge(rinc_Cost_print, rinc_glyphWalked - was);
#endif
    return;
  }
  if (g < 0 || c > u->last) return;
  if (u->glyphs) { if (g >= u->nglyphs) return; left = u->glyphs[g * 2]; w = u->glyphs[g * 2 + 1]; }
  gx = g % u->across * u->cw + left; gy = g / u->across * u->ch;
  if (rinc_tmOn) { rinc_TmGlyph t = {u, c, gx, gy, color}; rinc_blitTm(0, 0, 0, 0, w, u->ch, x, y, 1, 1, 0, 0, rinc_tmGlyphAt, &t); return; }
  for (j = 0; j < u->ch; j++) {
    int sy = gy + j, py = y + j, cx0 = rinc_clipX0, cx1 = rinc_clipX1, shade = rinc_shade != 0, grad = rinc_gradOn;
    uint8_t *out;
    if (sy >= u->ph || py < rinc_clipY0 || py >= rinc_clipY1) continue;
    out = rinc_ROW(py); /* (once a row: a byte written could be any global) */
    for (i = 0; i < w; i++) {
      int sx = gx + i, px = x + i, p;
      if (sx >= u->pw || px < cx0 || px >= cx1) continue;
      if ((p = rinc_picAt(&u->pic, sx, sy)) != 0) {
        int k = u->colors ? p : grad ? rinc_gradAt(px, py) : color; /* (a font of its own colours keeps them) */
        out[px] = shade ? rinc_shaded(k, out[px]) : (uint8_t)k;
      }
    }
  }
}
/* the code point at s[*i] (UTF-8), *i past it: a byte that isn't UTF-8's, U+FFFD (drawn as the font's
   missing ones are) */
static int rinc_utf8(const char *s, int n, int *i) {
  int b = (unsigned char)s[*i], more = b >= 0xF0 && b < 0xF8 ? 3 : b >= 0xE0 ? 2 : b >= 0xC0 ? 1 : 0, c = b & (0x3F >> more), k;
  if (b < 0x80 || !more) { (*i)++; return b < 0x80 ? b : 0xFFFD; }
  for (k = 1; k <= more; k++) {
    if (*i + k >= n || ((unsigned char)s[*i + k] & 0xC0) != 0x80) { (*i)++; return 0xFFFD; }
    c = c << 6 | ((unsigned char)s[*i + k] & 0x3F);
  }
  *i += more + 1;
  return c;
}
static void rinc_textLay(const char *s, int n, int width, int lineH, const rinc_Font *u, int draw, int x, int y, int c, int size[2]) {
  int lh = lineH > 0 ? lineH : !u->px ? rinc_LINE_H : u->line > 0 ? u->line : u->ch, glyphH = !u->px ? u->rows : u->ch;
  int trail = rinc_trailing(u), wraps = width > 0 && width >= (u->px ? u->cw : rinc_CHAR_W) - trail, i = 0, line = 0, widest = 0;
  while (i < n) {
    int end = i, k, take, w = 0, lastSpace = -1, j, px; /* (this line: i to take, then on from k) */
    while (end < n && s[end] != '\n') {
      int at = end, a = rinc_advance(u, rinc_utf8(s, n, &at));
      if (wraps && end > i && w + a - trail > width) break; /* (it doesn't fit: the line ends before it) */
      if (s[end] == ' ') lastSpace = end;
      w += a; end = at;
    }
    take = end; k = end;
    if (end < n && s[end] == '\n') k = end + 1;
    else if (end < n) { /* (full: at a space there, or back to the last one; else the word broken here) */
      if (s[end] == ' ') k = end + 1;
      else if (lastSpace > i) { take = lastSpace; k = lastSpace + 1; }
    }
    for (j = i, px = 0; j < take;) { /* (drawn, and measured: the gap past its last character not counted) */
      int ch = rinc_utf8(s, take, &j);
      if (draw) rinc_glyph(u, ch, x + px, y + line * lh, c);
      px += rinc_advance(u, ch);
    }
    if (take > i && px - trail > widest) widest = px - trail;
    line++;
    i = k;
    if (i == n && n > 0 && s[n - 1] == '\n') line++; /* (a newline at the end: an empty line after it) */
  }
  size[0] = widest;
  size[1] = line ? (line - 1) * lh + glyphH : 0;
}
static void rinc_hostPrint(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a); pc_Text how; rinc_Font u; int size[2];
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 5, &how, sizeof how);
  rinc_fontOf(v, &how.font, &u);
  rinc_charge(rinc_Cost_textSize, s ? a[1].u : 0); /* (laid out as textSize does; each glyph drawn, rinc_glyph's) */
  if (s) rinc_textLay(s, (int)a[1].u, how.width, u.line, &u, 1, a[2].i, a[3].i, a[4].i & 255, size);
}
static void rinc_hostTextSize(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a); pc_Text how; rinc_Font u; int size[2] = {0, 0};
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 2, &how, sizeof how);
  rinc_fontOf(v, &how.font, &u);
  rinc_charge(rinc_Cost_textSize, s ? a[1].u : 0);
  if (s) rinc_textLay(s, (int)a[1].u, how.width, u.line, &u, 0, 0, 0, 0, size);
  a[0].i = size[0]; a[1].i = size[1];
}
/* key() -> Int: the next key typed, or -1 when there's none waiting (docs/spec/input.md#typed-text):
   text typed, a character (its code point) at a time, 13 Enter, 8 Backspace, 9 Tab, 27 Esc, the keys that
   type none as rinc_Key_* and Ctrl+letter as the letter, each with the modifiers held (rinc_Mod_*). The keys also press
   buttons as they're held: an app reads whichever it wants. A nested session (pc.rioStart) has a queue
   of its own, which its app fills with pc.rioType */
#define rinc_TEXT_CAP 64
typedef struct { int32_t q[rinc_TEXT_CAP]; int head, tail, esc, escn, escp[3], event, utf, utfMore; } rinc_Text; /* (utf: a character's bits so far, utfMore bytes to come) */
static rinc_Text rinc_typed, rinc_nestTyped;
/* the modifiers locked (tapped twice: rinc_systemKey), as rinc_Mod_* bits; what they do to a key typed:
   Shift capitalizes letters, Ctrl makes a letter Ctrl+letter, and on a key that isn't a character each
   adds its bit (as held ones do: Enter and Backspace take no Shift, Esc nothing) */
static int rinc_locks;
static int rinc_locked(int c) {
  int lowered = c >= 'A' && c <= 'Z' ? c + 32 : c;
  if (!rinc_locks || c == 27) return c;
  if ((rinc_locks & (rinc_Mod_ctrl | rinc_Mod_alt)) && rinc_modded(c, rinc_locks)) return rinc_modded(c, rinc_locks); /* (Ctrl or Alt locked: a character with it, as Ctrl or Alt held gives it) */
  if (lowered >= 'a' && lowered <= 'z' && c < 128) return rinc_locks & rinc_Mod_shift ? lowered - 32 : c;
  if (c >= 32 && c < rinc_Key_base) return c; /* (other characters: as typed) */
  if ((c & rinc_KEY_MASK) == 13 || (c & rinc_KEY_MASK) == 8) return c | (rinc_locks & ~rinc_Mod_shift);
  return c | rinc_locks;
}
static int rinc_pointerOn; /* (the pointer's, below) */
#define rinc_KEY_LIST (rinc_Key_base + 0xFF00) /* (Ctrl+Shift+P, typed: the command list, never the app's) */
static void rinc_queue(rinc_Text *t, int c) {
  int next = (t->head + 1) % rinc_TEXT_CAP;
  if (t == &rinc_typed) { c = rinc_locked(c); rinc_pointerOn = rinc_pointerOnScreen = 0; } /* (typing hides the pointer) */
  if (t == &rinc_typed && (c & (rinc_Mod_ctrl | rinc_Mod_shift | rinc_Mod_alt)) == (rinc_Mod_ctrl | rinc_Mod_shift) &&
      ((c & rinc_KEY_MASK) | 32) == 'p') c = rinc_KEY_LIST; /* Ctrl+Shift+P: the command list, as Sys+P, in every app: in the typing, so
                                                                what came before is the app's first (rinc_hostKey, rinc_frame) */
  if (next != t->tail) { t->q[t->head] = c; t->head = next; }
}
static int rinc_dequeue(rinc_Text *t) {
  int c;
  if (t->tail == t->head) return -1;
  c = t->q[t->tail]; t->tail = (t->tail + 1) % rinc_TEXT_CAP;
  return c;
}
int rinc_textMods(int shift, int ctrl, int alt) { return (shift ? rinc_Mod_shift : 0) | (ctrl ? rinc_Mod_ctrl : 0) | (alt ? rinc_Mod_alt : 0); }
/* a character typed with Ctrl or Alt (not AltGr's, whose characters are typed), as key() gives it: the
   character as typed without them, with their bits; a letter small, with Shift's bit too (Ctrl+Shift+Z:
   'z' | Ctrl | Shift), any other as Shift made it, without Shift's (Ctrl+Shift+=: '+' | Ctrl). 0: not a character */
int rinc_modded(int ch, int mods) {
  if (ch >= 'A' && ch <= 'Z') ch += 32;
  if (ch < 32 || ch == 127 || (ch >= 0x80 && ch < 0xA0) || ch >= rinc_Key_base || (ch >= 0xD800 && ch <= 0xDFFF)) return 0;
  return ch | (ch >= 'a' && ch <= 'z' ? mods : mods & ~rinc_Mod_shift);
}
/* a terminal's bytes: ESC [ (or ESC O) and a letter, or numbers and ~, is an editing key. Numbers are
   separated by ; and a key's modifiers are its second (1 + 1 Shift, 2 Alt, 4 Ctrl), as xterm sends
   them: ESC [ 1 ; 5 C is Ctrl+right, ESC [ 3 ; 2 ~ Shift+Delete, and ESC [ 27 ; m ; k ~ key k (Tab,
   Enter, Esc, Backspace, a letter, a space or /) with modifiers m (Esc so, or kitty's ESC [ 27 u: Esc
   whole, not a lone ESC waiting on what comes next, as a tool typing over serial wants): Ctrl+H, Ctrl+I and Ctrl+M too, which a byte
   alone can't tell from Backspace, Tab and Enter, and Alt with a letter (the letter, with Alt's bit). A byte from 1 to 26 (but those three) is Ctrl with a
   letter: the letter, with rinc_Mod_ctrl ('s' | Ctrl for 19).
   ESC [ Z is Shift+Tab. A NUL byte (a terminal's Ctrl+Space) is Ctrl+Space, 32 with rinc_Mod_ctrl, and
   31 (its Ctrl+/, as Ctrl+_) is Ctrl+/, 47 with it. ESC [ 57361 u is Print Screen (as kitty's keyboard
   protocol sends it): the screen saved (rinc_shotAsk), not typed. And kitty's presses and releases, a
   key's modifiers then :1 or :3 (ESC [ 1 ; 1 : 1 C, right pressed; ESC [ 1 ; 1 : 3 C, let go; ESC [ 118 ;
   1 : 1 u, V), hold a game's buttons as a controller would (rinc_typedButtons): the arrows, and V, C,
   X, Z (A, B, X, Y); a press is typed too, a release isn't. A terminal sends none of them unasked:
   they're for a developer's tools, to play a game over serial */
static int rinc_shotWanted;
int rinc_typedButtons;
void rinc_shotAsk(void) { rinc_shotWanted = 1; }
void rinc_textPush(int c) {
  rinc_Text *t = &rinc_typed;
  if (t->esc == 1) {
    if (c == '[' || c == 'O') { t->esc = 2; t->escn = 0; t->escp[0] = t->escp[1] = t->escp[2] = 0; t->event = 0; return; }
    t->esc = 0; rinc_queue(t, 27); /* (a lone ESC: Esc itself, then c) */
  } else if (t->esc == 2) {
    int n = t->escp[0], m = t->escp[1] > 1 ? t->escp[1] - 1 : 0, mods = rinc_textMods(m & 1, m & 4, m & 2), k = t->escp[2], c0;
    if (c >= '0' && c <= '9') { if (t->escp[t->escn] < 100000) t->escp[t->escn] = t->escp[t->escn] * 10 + c - '0'; return; }
    if (c == ';') { if (t->escn < 2) t->escn++; return; }
    if (c == ':') { t->event = 1; t->escp[2] = 0; t->escn = 2; return; } /* (the event: after the modifiers, as escp[2]) */
    t->esc = 0;
    c0 = c;
    if (c == 'u' && n == 57361) { rinc_shotWanted = 1; return; }
    if (t->event) { /* (a press or a release: a button's) */
      int ev = t->escp[2], b = c == 'A' ? rinc_Button_up : c == 'B' ? rinc_Button_down : c == 'C' ? rinc_Button_right : c == 'D' ? rinc_Button_left :
        c != 'u' ? 0 : n == 'v' ? rinc_Button_a : n == 'c' ? rinc_Button_b : n == 'x' ? rinc_Button_x : n == 'z' ? rinc_Button_y : 0;
      t->event = 0;
      if (ev == 3) { rinc_typedButtons &= ~b; return; }
      rinc_typedButtons |= b;
      if (c == 'u') { if (n >= 'a' && n <= 'z') rinc_queue(t, n); return; }
    }
    if (c == 'u') { k = n; n = 27; c = '~'; } /* (kitty's ESC [ code ; m u: as xterm's ESC [ 27 ; m ; code ~, below) */
    if (c == '~' && n == 27) { /* (xterm's modifyOtherKeys: a key with its modifiers) */
      c = k == 9 || k == 13 || k == 27 ? k : k == 8 || k == 127 ? 8 : 0;
      if (!c && k >= 32 && (k < 0xE000 || k > 0xF8FF)) { /* (a character: with Ctrl or Alt, as rinc_modded has it; else typed. Not kitty's keys of its own, in the private use area) */
        if (mods & (rinc_Mod_ctrl | rinc_Mod_alt)) c = rinc_modded(k, mods);
        else c = (mods & rinc_Mod_shift) && k >= 'a' && k <= 'z' ? k - 32 : k;
        mods = 0;
      }
    } else
      c = c == 'A' ? rinc_Key_up : c == 'B' ? rinc_Key_down : c == 'C' ? rinc_Key_right : c == 'D' ? rinc_Key_left :
          c == 'H' ? rinc_Key_home : c == 'F' ? rinc_Key_end : c == 'Z' ? 9 | rinc_Mod_shift : c != '~' ? 0 :
          n == 1 || n == 7 ? rinc_Key_home : n == 4 || n == 8 ? rinc_Key_end : n == 3 ? rinc_Key_delete :
          n == 5 ? rinc_Key_pageUp : n == 6 ? rinc_Key_pageDown : 0;
    if (c0 >= 'P' && c0 <= 'S') c = rinc_Key_f1 + c0 - 'P'; /* (F1 to F4: ESC O P to S, or ESC [ 1 ; m P with modifiers) */
    if (c0 == '~' && n >= 11 && n <= 24 && n != 16 && n != 22) c = rinc_Key_f1 + (n <= 15 ? n - 11 : n <= 21 ? n - 12 : n - 13); /* (F1 to F12: n ~, as xterm and the console send them) */
    if (c) rinc_queue(t, c | mods);
    return;
  }
  if (c >= 0x80) { /* (UTF-8: a character's bytes, put together; one that isn't, dropped) */
    if (c >= 0xC0 && c < 0xF8) { t->utfMore = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : 1; t->utf = c & (0x3F >> t->utfMore); return; }
    if (c < 0xC0 && t->utfMore) { t->utf = t->utf << 6 | (c & 0x3F); if (--t->utfMore) return; c = t->utf; }
    else { t->utfMore = 0; return; }
    if (c >= 0xA0 && c < rinc_Key_base && (c < 0xD800 || c > 0xDFFF)) rinc_queue(t, c); /* (not C1's controls, nor half a pair) */
    return;
  }
  t->utfMore = 0;
  if (c == 27) { t->esc = 1; return; }
  if (c == '\n') c = 13;
  if (c == 127) c = 8;
  if (c == 0) c = 32 | rinc_Mod_ctrl; /* (a terminal's Ctrl+Space) */
  if (c == 31) c = '/' | rinc_Mod_ctrl; /* (and its Ctrl+/, as Ctrl+_) */
  if (c >= 1 && c <= 26 && c != 8 && c != 9 && c != 13) c = ('a' + c - 1) | rinc_Mod_ctrl; /* (Ctrl with a letter: the letter, and Ctrl) */
  if (c == 8 || c == 9 || c == 13 || (c >= 32 && c < 127) || (c & rinc_Mod_ctrl)) rinc_queue(t, c);
}
void rinc_textKey(int key) { rinc_typed.esc = 0; if (key > 0 && key < (rinc_Key_command << 1)) rinc_queue(&rinc_typed, key); }
int rinc_textRoom(void) { return rinc_TEXT_CAP - 1 - (rinc_typed.head - rinc_typed.tail + rinc_TEXT_CAP) % rinc_TEXT_CAP; }
/* apps, for home: apps(out) -> Int looks again, in storage and in the bundle, and adds a line each to out,
   its name, a tab and its description (its source's first line, the comment marker left off: "Title: what
   it does"): how many (home aside). launch(name) asks the platform to switch to an app, after this frame */
const rinc_Fs *rinc_fs;
static const uint8_t *rinc_bundle; static int rinc_bundleCount; /* (read where it is: on the Fruit Jam, flash) */
static char rinc_bundleStorage[33], rinc_bundleHome[33] = "home";
int rinc_launch; char rinc_launchName[rinc_REF];
#define rinc_QUIET 4 /* (frames a button's let go before it's free again: past a worn one's bounce) */
static int rinc_cmdWanted, rinc_cmdSettle; /* the command list: asked for (Sys+P, pc.showCommands); just closed, the buttons and pointer held then not the app's (below) */
/* the bundle format (little-endian): "RINCBUN1", the file count (4 bytes), the storage folder's name and
   the home app's name (32 bytes each, 0-padded), then each file's entry: its path (96 bytes, 0-padded,
   as in storage without /rinc/: apps/chord/chord.rio), and where its bytes are (4, from the bundle's
   start) and how many (4); then the bytes */
#define rinc_BUNDLE_HEAD 76
#define rinc_BUNDLE_ENTRY 104
static uint32_t rinc_le32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }
static void rinc_put32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }
static void rinc_text(char *out, const uint8_t *in, int n) { memcpy(out, in, (size_t)n); out[n] = 0; }
int rinc_bundleRead(const void *bundle, uint32_t size) {
  const uint8_t *b = (const uint8_t *)bundle; uint32_t n, i;
  if (size < rinc_BUNDLE_HEAD || memcmp(b, rinc_BUNDLE_MAGIC, 8) || (n = rinc_le32(b + 8)) > (size - rinc_BUNDLE_HEAD) / rinc_BUNDLE_ENTRY) return -1;
  for (i = 0; i < n; i++) {
    const uint8_t *e = b + rinc_BUNDLE_HEAD + i * rinc_BUNDLE_ENTRY; uint32_t at = rinc_le32(e + 96), len = rinc_le32(e + 100);
    if (at > size || len > size - at) return -1;
  }
  rinc_text(rinc_bundleStorage, b + 12, 32);
  rinc_text(rinc_bundleHome, b + 44, 32);
  rinc_bundle = b;
  rinc_bundleCount = (int)n;
  return 0;
}
static void rinc_fill(uint8_t *out, const char *s, size_t n) { size_t k = strlen(s); memcpy(out, s, k < n ? k : n); } /* (the rest stays 0) */
uint32_t rinc_bundleSize(const rinc_File *files, int n) {
  uint64_t at = rinc_BUNDLE_HEAD + (uint64_t)n * rinc_BUNDLE_ENTRY; int i;
  for (i = 0; i < n; i++) at += files[i].len;
  return n < 0 || at > 0xFFFFFFFFu ? 0 : (uint32_t)at;
}
uint32_t rinc_bundleWrite(uint8_t *out, uint32_t cap, const char *name, const char *home, const rinc_File *files, int n) {
  uint32_t at; int i;
  if (n < 0 || (uint64_t)n * rinc_BUNDLE_ENTRY > cap - rinc_BUNDLE_HEAD || cap < rinc_BUNDLE_HEAD) return 0;
  at = rinc_BUNDLE_HEAD + (uint32_t)n * rinc_BUNDLE_ENTRY;
  memset(out, 0, at);
  memcpy(out, rinc_BUNDLE_MAGIC, 8); rinc_put32(out + 8, (uint32_t)n);
  rinc_fill(out + 12, name, 32); rinc_fill(out + 44, home, 32);
  for (i = 0; i < n; i++) {
    uint8_t *e = out + rinc_BUNDLE_HEAD + i * rinc_BUNDLE_ENTRY;
    if (files[i].len > cap - at) return 0;
    if (strlen(files[i].path) >= 96) return 0; /* (paths end with a 0 in the bundle) */
    rinc_fill(e, files[i].path, 96);
    rinc_put32(e + 96, at); rinc_put32(e + 100, files[i].len);
    memcpy(out + at, files[i].data, files[i].len);
    at += files[i].len;
  }
  return at;
}
const char *rinc_bundleName(void) { return rinc_bundleStorage; }
/* the app home means: the session's (rinc_setHome: the desktop's rinc whatever), else a bundle's home
   app (one that carries apps: an exported game, a web page), else the home setting, else home */
static char rinc_homeOver[rinc_REF], rinc_homeSet[rinc_REF];
static int rinc_readFile(const char *path, char *buf, uint32_t cap, uint32_t *total);
/* a builder argument, Blob[..] (where its length is, where its bytes start, its capacity): rinc_into finds
   its end, where more go, and the room past it (0 for a bad one); rinc_outAdd counts n more bytes in it */
uint8_t *rinc_into(rio_Vm *v, const rio_Val *b, rinc_Out *o) {
  rio_Val at[2]; const uint8_t *l; uint32_t n;
  o->len[0] = b[0]; o->len[1].u = 4; o->end = 0; o->room = 0;
  if (!(l = (const uint8_t *)rio_sliceBytes(v, o->len))) return 0;
  memcpy(&n, l, 4);
  at[0] = b[1]; at[1] = b[2];
  if (n > b[2].u || !(o->end = (uint8_t *)rio_sliceBytes(v, at))) return o->end = 0;
  o->end += n; o->room = b[2].u - n;
  return o->end;
}
void rinc_outAdd(rio_Vm *v, rinc_Out *o, uint32_t n) {
  uint8_t *l = (uint8_t *)rio_sliceBytes(v, o->len); uint32_t k;
  if (!l || !o->end || n > o->room) return;
  memcpy(&k, l, 4); k += n; memcpy(l, &k, 4);
  o->end += n; o->room -= n;
}
/* n bytes of s added to a builder, as many as fit: n */
static int rinc_addOut(rio_Vm *v, const rio_Val *b, const char *s, int n) {
  rinc_Out o; uint32_t k;
  if (n > 0 && rinc_into(v, b, &o)) { k = (uint32_t)n < o.room ? (uint32_t)n : o.room; memcpy(o.end, s, k); rinc_outAdd(v, &o, k); }
  return n;
}
/* a read into a builder: as much as fits, added; its whole length, or -1 */
static int32_t rinc_readOut(rio_Vm *v, const rio_Val *b, const char *path) {
  rinc_Out o; uint32_t total;
  if (!rinc_into(v, b, &o) || rinc_readFile(path, (char *)o.end, o.room, &total)) return -1;
  rinc_charge(rinc_Cost_fileRead, total < o.room ? total : o.room);
  rinc_outAdd(v, &o, total < o.room ? total : o.room);
  return (int32_t)total;
}
static int rinc_refOk(const char *s, int n);
void rinc_setHome(const char *name) { snprintf(rinc_homeOver, sizeof rinc_homeOver, "%s", name ? name : ""); }
const char *rinc_homeName(void) {
  uint32_t n;
  if (rinc_homeOver[0]) return rinc_homeOver;
  if (rinc_bundleCount) return rinc_bundleHome;
  if (!rinc_readFile("/rinc/settings/home", rinc_homeSet, sizeof rinc_homeSet - 1, &n) && n < sizeof rinc_homeSet) {
    while (n && (rinc_homeSet[n - 1] == '\n' || rinc_homeSet[n - 1] == '\r' || rinc_homeSet[n - 1] == ' ')) n--; /* (as an editor saves it) */
    rinc_homeSet[n] = 0;
    if (rinc_refOk(rinc_homeSet, (int)n)) return rinc_homeSet;
  }
  return "home";
}
const char *rinc_appFor(const char *name) { return strcmp(name, "home") ? name : rinc_homeName(); }
static char rinc_appNow[33] = "app"; /* the app running, for its stash (a project's is its app's) */
static char rinc_appRef[rinc_REF] = "app"; /* and as it was started: chord, or its project, chord+ */
static int rinc_appProject; /* (it's a project: its own save space) */
void rinc_setAppName(const char *name) {
  size_t n = strlen(name);
  rinc_typedButtons = 0; /* (a release lost over serial: not held into the next app) */
  if (n >= sizeof rinc_appRef) n = sizeof rinc_appRef - 1;
  memcpy(rinc_appRef, name, n); rinc_appRef[n] = 0;
  if (strchr(rinc_appRef, '/')) n = (size_t)(strchr(rinc_appRef, '/') - rinc_appRef); /* (another of its files, run as it: edit/test is edit) */
  rinc_appProject = n > 1 && name[n - 1] == rinc_PROJECT;
  if (rinc_appProject) n--;
  if (n >= sizeof rinc_appNow) n = sizeof rinc_appNow - 1;
  memcpy(rinc_appNow, name, n); rinc_appNow[n] = 0;
}
static const char *rinc_entryPath(int i) { return (const char *)rinc_bundle + rinc_BUNDLE_HEAD + i * rinc_BUNDLE_ENTRY; }
/* pc.rio, as the firmware has it (pc_SOURCE: the source apps compile against), read only, at
   /sys/pc/<part>.rio: a part a section of it (from each "# ----" heading), so the editor, which holds
   32 KB, opens each, and help can show them. Nothing kept but where each starts */
#define rinc_PC_PARTS 8
static const char *const rinc_pcNames[rinc_PC_PARTS] = {"screen", "input", "data", "sound", "apps", "files", "rio", "field"};
#ifndef rio_NO_COMPILER
static const char rinc_pcText[] = pc_SOURCE;
static uint32_t rinc_pcAt[rinc_PC_PARTS + 1]; /* (each part's start, then the end; all 0: not found yet) */
static int rinc_pcParts(void) { /* (how many: rinc_PC_PARTS, or 0 if the headings aren't as many) */
  uint32_t i, n = (uint32_t)sizeof rinc_pcText - 1; int k = 0;
  if (rinc_pcAt[rinc_PC_PARTS]) return rinc_PC_PARTS;
  for (i = 0; i + 20 < n; i++)
    if ((i == 0 || rinc_pcText[i - 1] == '\n') && !memcmp(rinc_pcText + i, "# ----------", 12)) {
      if (k == rinc_PC_PARTS) return 0;
      rinc_pcAt[k] = i; /* (before the first: pc.rio's opening words, /sys/pc.rio) */
      k++;
    }
  if (k != rinc_PC_PARTS) return 0;
  rinc_pcAt[rinc_PC_PARTS] = n;
  return rinc_PC_PARTS;
}
#else
static int rinc_pcParts(void) { return 0; }
#endif
/* part k's path (rinc_PC_PARTS: pc.rio itself, its opening words), and where it is in the text */
static const char *rinc_pcPath(int k) {
  static char path[32];
  if (k == rinc_PC_PARTS) return "sys/pc.rio";
  snprintf(path, sizeof path, "sys/pc/%s.rio", rinc_pcNames[k]);
  return path;
}
#define rinc_VERSION_PATH "sys/version.txt"
#ifndef rinc_VERSION_ROOM
#define rinc_VERSION_ROOM 512 /* (the board's 0: no exports there, so no maker's lines, and its RAM kept) */
#endif
const char *rinc_versionText(void) { /* (this build's, then the bundle's own version.txt: an export's maker, say Studio) */
#if rinc_VERSION_ROOM
  static char text[rinc_VERSION_ROOM]; const rinc_File *own = rinc_bundleFile("version.txt");
  int n;
  if (!own) return rinc_version;
  n = snprintf(text, sizeof text, "%s", rinc_version);
  if (n >= 0 && n < (int)sizeof text) snprintf(text + n, sizeof text - (size_t)n, "%.*s", (int)own->len, own->data);
  return text;
#else
  return rinc_version;
#endif
}
const rinc_File *rinc_bundleFile(const char *path) {
  static rinc_File f; int i;
  if (!strcmp(path, rinc_VERSION_PATH)) { /* (/sys/version.txt: where this build came from) */
    const char *t = rinc_versionText();
    f.path = rinc_VERSION_PATH; f.data = t; f.len = (uint32_t)strlen(t);
    return &f;
  }
#ifndef rio_NO_COMPILER
  if (!strncmp(path, "sys/pc", 6) && rinc_pcParts())
    for (i = 0; i <= rinc_PC_PARTS; i++)
      if (!strcmp(path, rinc_pcPath(i))) {
        uint32_t from = i == rinc_PC_PARTS ? 0 : rinc_pcAt[i], to = i == rinc_PC_PARTS ? rinc_pcAt[0] : rinc_pcAt[i + 1];
        f.path = rinc_pcPath(i); f.data = rinc_pcText + from; f.len = to - from;
        return &f;
      }
#endif
  for (i = 0; i < rinc_bundleCount; i++)
    if (!strncmp(rinc_entryPath(i), path, 96)) {
      const uint8_t *e = (const uint8_t *)rinc_entryPath(i);
      f.path = (const char *)e; f.data = (const char *)rinc_bundle + rinc_le32(e + 96); f.len = rinc_le32(e + 100);
      return &f;
    }
  return 0;
}
/* app name in the bundle: apps/name/name.rio (a source), or apps/name/name.rioi (an image, its
   description in apps/name/name.info) */
const rinc_App *rinc_bundled(const char *name) {
  static rinc_App a; char path[96]; const rinc_File *f, *info; uint32_t k; const char *data; uint32_t len;
  if (strlen(name) > 32) return 0;
  snprintf(path, sizeof path, "apps/%s/%s.rio", name, name);
  a.image = !(f = rinc_bundleFile(path));
  if (a.image) {
    snprintf(path, sizeof path, "apps/%s/%s.rioi", name, name);
    if (!(f = rinc_bundleFile(path))) return 0;
  }
  data = f->data; len = f->len; /* (before the next lookup, which reuses f) */
  snprintf(a.name, sizeof a.name, "%s", name);
  a.data = data; a.len = len; a.info[0] = 0;
  snprintf(path, sizeof path, "apps/%s/%s.info", name, name);
  if (a.image && (info = rinc_bundleFile(path))) {
    for (k = 0; k < info->len && k < sizeof a.info - 1 && info->data[k] != '\n' && info->data[k] != '\r'; k++) a.info[k] = info->data[k];
    a.info[k] = 0;
  }
  return &a;
}
static uint32_t rinc_appLen(const rinc_App *a) { return a->len; }
/* a name for an app (letters, digits, _ and -) or, with dots, for a file in a save space (not starting
   with one): 1 to 32 of them */
static int rinc_nameOk(const char *s, int n, int dots) {
  int i;
  if (!s || n < 1 || n > 32 || (dots && s[0] == '.')) return 0;
  for (i = 0; i < n; i++)
    if (!((s[i] >= 'a' && s[i] <= 'z') || (s[i] >= 'A' && s[i] <= 'Z') || (s[i] >= '0' && s[i] <= '9') || s[i] == '_' || s[i] == '-' || (dots && s[i] == '.'))) return 0;
  return 1;
}
/* an app's name, or its project's (a + after it) */
static int rinc_refOk(const char *s, int n) { return n > 1 && s[n - 1] == rinc_PROJECT ? rinc_nameOk(s, n - 1, 0) : rinc_nameOk(s, n, 0); }
static char rinc_appNames[64][rinc_REF], rinc_appHome[rinc_REF]; static int rinc_appCount;
static void rinc_appAdd(const char *name) {
  size_t n = strlen(name); int i;
  if (!rinc_refOk(name, (int)n) || !strcmp(name, rinc_appHome) || rinc_appCount >= 64) return; /* (home: where this list is shown) */
  for (i = 0; i < rinc_appCount; i++) if (!strcmp(rinc_appNames[i], name)) return;
  memcpy(rinc_appNames[rinc_appCount++], name, n + 1);
}
static void rinc_appFound(const char *name, int dir, void *ud) {
  char ref[rinc_REF];
  if (!dir || strlen(name) > 32) return;
  snprintf(ref, sizeof ref, "%s%s", name, ud ? "+" : ""); /* (ud: projects) */
  rinc_appAdd(ref);
}
static int rinc_lowerCmp(const char *a, const char *b) {
  for (;; a++, b++) {
    int x = *a >= 'A' && *a <= 'Z' ? *a + 32 : *a, y = *b >= 'A' && *b <= 'Z' ? *b + 32 : *b;
    if (x != y || !x) return x - y;
  }
}
/* the apps, in storage and in the bundle, and the projects (chord+), in order of name (ignoring case,
   each project after its app): how many */
static int rinc_exists(const char *path);
static int rinc_findApps(void) {
  int i, j;
  rinc_appCount = 0;
  snprintf(rinc_appHome, sizeof rinc_appHome, "%s", rinc_homeName()); /* (read first: storage has one file open at a time) */
  if (rinc_fs) { rinc_fs->list("/rinc/apps", rinc_appFound, 0); rinc_fs->list("/rinc/projects", rinc_appFound, (void *)1); }
  for (i = j = 0; i < rinc_appCount; i++) { /* (a folder is an app if its main file is there, and it isn't Rinc's own, which holds themes) */
    char path[112], *dot; int n = (int)strlen(rinc_appNames[i]), project = rinc_appNames[i][n - 1] == rinc_PROJECT;
    if (project) n--;
    snprintf(path, sizeof path, "/rinc/%s/%.*s/%.*s.rio", project ? "projects" : "apps", n, rinc_appNames[i], n, rinc_appNames[i]);
    dot = path + strlen(path) - 4;
    if (!project && !strcmp(rinc_appNames[i], *rinc_bundleStorage ? rinc_bundleStorage : "rinc")) continue; /* (the system's own: its themes) */
    if (!rinc_exists(path)) { memcpy(dot, ".rioi", 6); if (!rinc_exists(path)) continue; }
    if (!rinc_platformProcs) { /* (a desktop app, desktop.txt in its folder: listed only where the desktop module is) */
      snprintf(path, sizeof path, "/rinc/%s/%.*s/desktop.txt", project ? "projects" : "apps", n, rinc_appNames[i]);
      if (rinc_exists(path)) continue;
    }
    if (i != j) memcpy(rinc_appNames[j], rinc_appNames[i], sizeof rinc_appNames[0]);
    j++;
  }
  rinc_appCount = j;
  for (i = 0; i < rinc_bundleCount; i++) { /* (apps/name/name.rio or .rioi) */
    const char *q = rinc_entryPath(i), *slash; char name[33]; size_t k;
    if (strncmp(q, "apps/", 5) || !(slash = strchr(q + 5, '/')) || (k = (size_t)(slash - q - 5)) > 32) continue;
    memcpy(name, q + 5, k); name[k] = 0;
    if (!strncmp(slash + 1, name, k) && (!strcmp(slash + 1 + k, ".rio") || !strcmp(slash + 1 + k, ".rioi"))) rinc_appAdd(name);
  }
  for (i = 1; i < rinc_appCount; i++) /* (a few dozen at most: insertion) */
    for (j = i; j > 0 && rinc_lowerCmp(rinc_appNames[j - 1], rinc_appNames[j]) > 0; j--) {
      char t[sizeof rinc_appNames[0]]; memcpy(t, rinc_appNames[j], sizeof t); memcpy(rinc_appNames[j], rinc_appNames[j - 1], sizeof t); memcpy(rinc_appNames[j - 1], t, sizeof t);
    }
  return rinc_appCount;
}
/* a file in storage, into buf as far as it fits: 0 (*total: its whole length), or -1 */
/* a file the bundle carries, by its storage path (/rinc/apps/...): as rinc_readFile reads one */
static int rinc_readBundled(const char *path, char *buf, uint32_t cap, uint32_t *total) {
  const rinc_File *f = strncmp(path, "/rinc/", 6) ? 0 : rinc_bundleFile(path + 6);
  if (!f) return -1;
  if (buf) memcpy(buf, f->data, f->len < cap ? f->len : cap);
  *total = f->len;
  return 0;
}
/* one of the app's own files (/rinc/apps/<app>/...) when it runs from the host's (rinc game/: its files
   beside it, there): where it is there, into out; 0 if it isn't the app's own, or the app isn't the host's */
int rinc_hostOwn(const char *path, char *out, uint32_t cap) {
#ifdef rio_NO_COMPILER
  (void)path; (void)out; (void)cap;
  return 0;
#else
  size_t n = strlen(rinc_appNow);
  if (!rinc_hostFolder[0] || rinc_appProject || strncmp(path, "/rinc/apps/", 11) || strncmp(path + 11, rinc_appNow, n) || path[11 + n] != '/') return 0;
  return snprintf(out, cap, "%s/%s", rinc_hostFolder, path + 12 + n) < (int)cap;
#endif
}
/* a file, from the bundle, else storage: as much as fits in buf (cap), and its whole length (total). The
   bundle's first: its apps, library and help a set made to go together, so what an older install left in
   storage under the same names doesn't take their place (an exported game just works). But a setting's
   from storage first: a bundle's settings are defaults (an export's -turbo), the player's own win */
static int rinc_readFile(const char *path, char *buf, uint32_t cap, uint32_t *total) {
  char chunk[256]; int got; int32_t size, setting = !strncmp(path, "/rinc/settings/", 15);
  *total = 0;
  if (!setting && !rinc_readBundled(path, buf, cap, total)) return 0;
  if (!rinc_fs || rinc_fs->open(path, 0)) return setting ? rinc_readBundled(path, buf, cap, total) : -1;
  if ((size = rinc_fs->size()) >= 0) { /* (its size, from storage: only what fits read, straight into buf; none
                                         read just to be measured, as Files' plans measure every file) */
    uint32_t want = buf ? ((uint32_t)size < cap ? (uint32_t)size : cap) : 0, at = 0;
    while (at < want && (got = rinc_fs->read(buf + at, (int)(want - at))) > 0) at += (uint32_t)got;
    rinc_fs->close();
    *total = (uint32_t)size;
    return at < want ? -1 : 0;
  }
  while ((got = rinc_fs->read(chunk, sizeof chunk)) > 0) {
    if (buf && *total < cap) memcpy(buf + *total, chunk, (size_t)got < cap - *total ? (size_t)got : cap - *total);
    *total += (uint32_t)got;
  }
  rinc_fs->close();
  return got < 0 ? -1 : 0;
}
/* a file from byte at on, from the bundle, else storage (the bundle's first, as rinc_readFile's): as much
   as fits in buf (cap), how much that was (got), and its whole length, or -1 */
static int32_t rinc_fileFrom(const char *path, uint32_t at, char *buf, uint32_t cap, uint32_t *got) {
  int32_t size; int k;
  const rinc_File *f = strncmp(path, "/rinc/", 6) ? 0 : rinc_bundleFile(path + 6);
  *got = 0;
  if (f) {
    if (at < f->len) { *got = f->len - at < cap ? f->len - at : cap; memcpy(buf, f->data + at, *got); }
    return (int32_t)f->len;
  }
  if (!rinc_fs || rinc_fs->open(path, rinc_READ)) return -1;
  if ((size = rinc_fs->size()) >= 0 && at < (uint32_t)size && cap) {
    if (rinc_fs->seek(at)) size = -1;
    while (size >= 0 && *got < cap && (k = rinc_fs->read(buf + *got, (int)(cap - *got))) != 0) {
      if (k < 0) size = -1; else *got += (uint32_t)k;
    }
  }
  rinc_fs->close();
  rinc_charge(rinc_Cost_fileRead, *got);
  return size;
}
/* n bytes written over a file from byte at on (-1: at its end; past its end, no), the file made if it
   isn't there (its folders too), and closed again, so it's all on the card: where they went, or -1 */
static int32_t rinc_fileOver(const char *path, int32_t at, const char *data, int n) {
  int32_t size; int bad;
  if (!rinc_fs || n < 0 || (n && !data) || rinc_fs->open(path, rinc_UPDATE)) return -1;
  rinc_charge(rinc_Cost_fileWrite, (uint32_t)n);
  size = rinc_fs->size();
  if (at == -1) at = size;
  bad = size < 0 || at < 0 || at > size || rinc_fs->seek((uint32_t)at) || (n && rinc_fs->write(data, n) != n);
  return rinc_fs->close() || bad ? -1 : at;
}
/* an app's source, or its project's (chord+) */
static int rinc_appPath(const char *name, char *path, size_t cap) {
  int n = (int)strlen(name), project = n > 1 && name[n - 1] == rinc_PROJECT;
  if (!rinc_refOk(name, n)) return 0;
  if (project) n--;
  return snprintf(path, cap, "/rinc/%s/%.*s/%.*s.rio", project ? "projects" : "apps", n, name, n, name) < (int)cap;
}
/* what name runs: an app's main file, or app/file, another file in its folder run as the app; or
   app/dev/file, one in its dev folder (edit+/dev/test: /rinc/projects/edit/dev/test.rio, its tests, the
   app's own files included from its folder); app: the app's name */
static int rinc_runPath(const char *name, char *app, size_t appCap, char *path, size_t cap) {
  const char *slash = strchr(name, '/'); int n, project;
  if (!slash) return snprintf(app, appCap, "%s", name) < (int)appCap && rinc_appPath(name, path, cap);
  n = (int)(slash - name);
  { const char *file = !strncmp(slash + 1, rinc_DEV "/", 4) ? slash + 5 : slash + 1; /* (its dev folder's, dev/test) */
    if (!rinc_refOk(name, n) || !rinc_nameOk(file, (int)strlen(file), 0) || n >= (int)appCap) return 0; }
  memcpy(app, name, (size_t)n); app[n] = 0;
  project = name[n - 1] == rinc_PROJECT;
  return snprintf(path, cap, "/rinc/%s/%.*s/%s.rio", project ? "projects" : "apps", project ? n - 1 : n, name, slash + 1) < (int)cap;
}
int rinc_readApp(const char *name, char *buf, uint32_t cap) {
  char path[96], app[rinc_REF]; uint32_t total;
  if (!rinc_runPath(name, app, sizeof app, path, sizeof path) || rinc_readFile(path, buf, cap, &total)) return -1;
  return total > cap ? -2 : (int)total;
}
void rinc_cacheDrop(const char *name); /* (compiled apps: below) */
/* help texts, for a help app: each app's own, in its help folder (/rinc/apps/<app>/help/..., named
   <app>/...), and those that are no app's (Rinc's and Rio's docs), in /rinc/help (named by their path
   there), and each project's (/rinc/projects/<app>/help/..., named with the +, chord+ then /...); in storage, and in the
   bundle the same way (apps/<app>/help/..., help/...). An app lists their names with dir("help:") (.md left
   off: rinc/spec/apps; rinc_findHelps, here) and reads one as help:name (rinc_helpArea) */
static char *rinc_helpOut; static int rinc_helpCap, rinc_helpUsed, rinc_helpCount; /* (the names, in the app's own memory) */
static char rinc_helpDirs[16][96]; static int rinc_helpDirCount, rinc_helpDirNow; /* (folders to look through, in storage) */
/* a help text's name: letters, digits, _, - and dots, in parts split by /, none starting with a dot (and
   a project's +, chord+, ending the first) */
static int rinc_helpNameOk(const char *s, int n) {
  int i;
  if (!s || n < 1 || n > 47 || s[0] == '/' || s[n - 1] == '/') return 0;
  for (i = 0; i < n; i++) {
    char c = s[i];
    if (c == '.' && (i == 0 || s[i - 1] == '/')) return 0;
    if (c == '/' && s[i - 1] == '/') return 0;
    if (c == rinc_PROJECT && (i == 0 || i + 1 >= n || s[i + 1] != '/' || memchr(s, '/', (size_t)i))) return 0;
    if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-' || c == '.' || c == '/' || c == rinc_PROJECT)) return 0;
  }
  return 1;
}
/* a name, into its place in order among those in rinc_helpOut (once) */
static void rinc_helpAdd(const char *name, int n) {
  char *p = rinc_helpOut, *e = rinc_helpOut + rinc_helpUsed, held[48];
  if (!rinc_helpNameOk(name, n) || !p) return;
  memcpy(held, name, (size_t)n); held[n] = 0;
  while (p < e) { /* (each name ends with 10) */
    char *end = memchr(p, 10, (size_t)(e - p)), was[48]; int k = (int)(end - p), c;
    memcpy(was, p, (size_t)(k < 47 ? k : 47)); was[k < 47 ? k : 47] = 0;
    if (!(c = strcmp(was, held))) return;
    if (rinc_lowerCmp(was, held) > 0 || (!rinc_lowerCmp(was, held) && c > 0)) break;
    p = end + 1;
  }
  if (rinc_helpUsed + n + 1 > rinc_helpCap) return;
  memmove(p + n + 1, p, (size_t)(e - p));
  memcpy(p, name, (size_t)n); p[n] = 10;
  rinc_helpUsed += n + 1; rinc_helpCount++;
}
/* a folder of help texts to look through, in storage */
static void rinc_helpDir(const char *path) {
  if (rinc_helpDirCount < 16 && strlen(path) < sizeof rinc_helpDirs[0]) memcpy(rinc_helpDirs[rinc_helpDirCount++], path, strlen(path) + 1);
}
/* the names a folder's texts start with: /rinc/help/a/b is a/b, and /rinc/apps/chord/help/a is chord/a */
static void rinc_helpPrefix(const char *dir, char *out, size_t cap) {
  const char *h;
  if (!strncmp(dir, "/rinc/help", 10)) snprintf(out, cap, "%s", dir[10] == '/' ? dir + 11 : "");
  else if (!strncmp(dir, "/rinc/apps/", 11) && (h = strstr(dir + 11, "/help")))
    snprintf(out, cap, "%.*s%s", (int)(h - dir - 11), dir + 11, h + 5);
  else if (!strncmp(dir, "/rinc/projects/", 15) && (h = strstr(dir + 15, "/help"))) /* (a project's: its +, then /a) */
    snprintf(out, cap, "%.*s+%s", (int)(h - dir - 15), dir + 15, h + 5);
  else out[0] = 0;
}
static void rinc_helpFound(const char *found, int dir, void *ud) {
  char in[96], name[64], path[160]; int n;
  (void)ud;
  if (found[0] == '.') return;
  rinc_helpPrefix(rinc_helpDirs[rinc_helpDirNow], in, sizeof in);
  n = snprintf(name, sizeof name, "%s%s%s", in, *in ? "/" : "", found);
  if (n < 0 || n >= (int)sizeof name) return;
  if (dir) {
    snprintf(path, sizeof path, "%.95s/%.63s", rinc_helpDirs[rinc_helpDirNow], found);
    rinc_helpDir(path);
  } else if (n > 3 && !strcmp(name + n - 3, ".md")) rinc_helpAdd(name, n - 3);
}
/* a folder of help texts, and the folders in it (16 in all: deeper ones left out), listed */
static void rinc_helpScan(const char *dir) {
  rinc_helpDirCount = 0;
  rinc_helpDir(dir);
  for (rinc_helpDirNow = 0; rinc_fs && rinc_helpDirNow < rinc_helpDirCount; rinc_helpDirNow++) /* (storage: a folder at a time) */
    rinc_fs->list(rinc_helpDirs[rinc_helpDirNow], rinc_helpFound, 0);
}
static int rinc_findHelps(char *out, int cap) {
  int i, apps = rinc_findApps(); char path[96];
  rinc_helpOut = out; rinc_helpCap = cap; rinc_helpUsed = rinc_helpCount = 0;
  rinc_helpScan("/rinc/help");
  for (i = 0; i <= apps; i++) { /* (each app's help folder, and each project's, each on its own (so however many apps there
                                    are); and, last, home's, which the list leaves out) */
    const char *a = i < apps ? rinc_appNames[i] : rinc_appHome; int n = (int)strlen(a), project = n && a[n - 1] == rinc_PROJECT;
    if (!n) continue;
    snprintf(path, sizeof path, "/rinc/%s/%.*s/help", project ? "projects" : "apps", project ? n - 1 : n, a);
    rinc_helpScan(path);
  }
  for (i = 0; i < rinc_bundleCount; i++) { /* (help/name.md, apps/app/help/name.md) */
    const char *q = rinc_entryPath(i), *h; int n = (int)strnlen(q, 96); char name[64];
    if (n < 4 || strcmp(q + n - 3, ".md")) continue;
    if (!strncmp(q, "help/", 5) && n > 8) rinc_helpAdd(q + 5, n - 8);
    else if (!strncmp(q, "apps/", 5) && (h = strstr(q + 5, "/help/")) && h - q - 5 <= 32 &&
             snprintf(name, sizeof name, "%.*s/%.*s", (int)(h - q - 5), q + 5, (int)(q + n - 3 - (h + 6)), h + 6) < (int)sizeof name)
      rinc_helpAdd(name, (int)strlen(name));
  }
  rinc_helpOut = 0;
  return rinc_helpCount;
}
/* one app calling another (docs/spec/apps.md#calling-an-app): call(name, args) starts app name (after
   this frame) with args, which it reads with args(out) -> Int (how long: 0 for none), and remembers who
   called; done(result) goes back to the caller (or the app before, if there's none), this app left out
   of the recent apps, and the caller, starting again, reads result(out) -> Int (how long, or -1 for none;
   taken) */
static char rinc_callArgs[256], rinc_callResult[256], rinc_caller[rinc_REF], rinc_callee[rinc_REF];
static int rinc_callArgsLen, rinc_callResultLen = -1, rinc_calling;
static void rinc_hostCall(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a), *t = (const char *)rio_sliceBytes(v, a + 2); int n = (int)a[1].u, m = (int)a[3].u;
  if (!s || n < 1 || n >= (int)sizeof rinc_launchName || m < 0 || m > (int)sizeof rinc_callArgs) return;
  memcpy(rinc_launchName, s, (size_t)n); rinc_launchName[n] = 0;
  if (m) memcpy(rinc_callArgs, t, (size_t)m);
  rinc_callArgsLen = m;
  rinc_calling = 1; rinc_launch = 1;
}
static void rinc_hostArgs(rio_Vm *v, rio_Val *a) { a[0].i = rinc_addOut(v, a, rinc_callArgs, rinc_callArgsLen); }
static void rinc_hostResult(rio_Vm *v, rio_Val *a) {
  int n = rinc_callResultLen;
  a[0].i = n < 0 ? -1 : rinc_addOut(v, a, rinc_callResult, n);
  rinc_callResultLen = -1;
}
static const char *rinc_recentBefore(void); /* (the recent apps: below) */
static void rinc_hostDone(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a), *before = rinc_recentBefore(); int n = (int)a[1].u;
  if (n < 0 || n > (int)sizeof rinc_callResult) n = 0;
  if (rinc_caller[0]) {
    if (s && n) memcpy(rinc_callResult, s, (size_t)n);
    rinc_callResultLen = s ? n : 0;
    snprintf(rinc_launchName, sizeof rinc_launchName, "%s", rinc_caller);
  } else snprintf(rinc_launchName, sizeof rinc_launchName, "%s", before);
  rinc_launch = 1;
}
/* each app's start: a call's args and its caller kept for it; anything else starts without */
static void rinc_callStart(const char *name) {
  if (rinc_calling && !strcmp(name, rinc_launchName)) {
    snprintf(rinc_caller, sizeof rinc_caller, "%s", rinc_callee[0] ? rinc_callee : "home");
  } else if (strcmp(name, rinc_caller)) { rinc_caller[0] = 0; rinc_callArgsLen = 0; rinc_callResultLen = -1; } /* (the caller, starting again, keeps its result) */
  else { rinc_caller[0] = 0; rinc_callArgsLen = 0; }
  rinc_calling = 0;
}
static void rinc_hostLaunch(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a); int n = (int)a[1].u;
  if (!s || n < 1 || n >= (int)sizeof rinc_launchName) return;
  memcpy(rinc_launchName, s, (size_t)n); rinc_launchName[n] = 0; rinc_launch = 1;
}
void rinc_textEsc(void) { rinc_typed.esc = 0; rinc_queue(&rinc_typed, 27); }
static rio_Vm rinc_nest; static int rinc_nestOn, rinc_nestTried; /* (below: Rio inside an app) */
static char rinc_nestApp[rinc_REF]; /* (the app the session's own paths start in: "" for none) */
/* key(): the app reads what's typed. Two frames in a row it doesn't ask in, what's typed isn't kept for it
   (rinc_frame): so a game reading no keys collects none, and one that starts to reads only what came since;
   one frame's not enough (a library reading what it kept from the last frame first, the ui's, needn't
   read ahead to keep the rest) */
static int rinc_keyAsked, rinc_keyIdle;
static void rinc_cmdAsk(int typedTo); /* (the command list asked for: below) */
static void rinc_hostKey(rio_Vm *v, rio_Val *a) {
  if (v != &rinc_nest) rinc_keyAsked = 1;
  a[0].i = v == &rinc_nest ? rinc_dequeue(&rinc_nestTyped) : rinc_cmdWanted ? -1 : rinc_dequeue(&rinc_typed); /* (the command list asked for: the rest is its) */
  if (v != &rinc_nest && a[0].i == rinc_KEY_LIST) { rinc_cmdAsk(rinc_typed.tail); a[0].i = -1; } /* (Ctrl+Shift+P, reached: what came before read) */
}
extern int rinc_pointerMode; /* (below) */
static int rinc_cmdOn; /* (the command list's up: below) */
uint8_t rinc_keysHeld[32];
/* the buttons and keys held as this app started (the Enter or A that started it from home, say): not its
   till each is let go (btn, btnp, keyHeld), each frame's let go taken out */
static uint16_t rinc_startButtons, rinc_startOthers[rinc_PLAYERS]; /* (player 1's, then the others') */
static uint8_t rinc_startKeys[32];
int rinc_keysKnown;
void rinc_keyHold(int k, int down) {
  if (k < 0) { memset(rinc_keysHeld, 0, sizeof rinc_keysHeld); return; }
  if (k >= rinc_Key_base && k < rinc_Key_base + 128) k = 128 + k - rinc_Key_base; /* (a named key: its place, past the characters) */
  if (k >= 'A' && k <= 'Z') k += 32;
  if (k > 255) return;
  if (down) rinc_keysHeld[k >> 3] |= (uint8_t)(1 << (k & 7));
  else rinc_keysHeld[k >> 3] &= (uint8_t)~(1 << (k & 7));
}
/* pc.keyHeld: 1 while key k is held, 0 if not (nor while a system combination's held, or a command settles), -1: it can't tell */
static void rinc_hostKeyHeld(rio_Vm *v, rio_Val *a) {
  int k = a[0].i;
  (void)v;
  if (k >= 'A' && k <= 'Z') k += 32;
  k = k >= rinc_Key_base && k < rinc_Key_base + 128 ? 128 + k - rinc_Key_base : k < 128 ? k : -1; /* (the table's place: see rinc_keyHold) */
  a[0].i = !rinc_keysKnown ? -1 : k < 0 || k > 255 || rinc_cmdSettle || rinc_systemHeld() ? 0 : (rinc_keysHeld[k >> 3] & ~rinc_startKeys[k >> 3]) >> (k & 7) & 1;
}
static void rinc_hostModsHeld(rio_Vm *v, rio_Val *a) { /* (as key() adds them: rinc_Mod_*, a locked one too; -1: it can't tell) */
  int m = rinc_modsHeld, pad = rinc_pointerMode == 1 ? (rinc_axes[4] > 16000 ? rinc_Mod_shift : 0) | (rinc_axes[5] > 16000 ? rinc_Mod_ctrl : 0) : 0; /* (in a pointer app, a controller's LT is Shift, RT Ctrl) */
  (void)v;
  a[0].i = m < 0 && !pad ? -1 : (m > 0 ? (m & 1 ? rinc_Mod_shift : 0) | (m & 2 ? rinc_Mod_ctrl : 0) | (m & 4 ? rinc_Mod_alt : 0) : 0) | pad | rinc_locks;
}

/* a name argument (an app's, a save file's), checked and copied: a[0], the name's address, takes the
   result. Apps' sources are files (/apps/<name>/<name>.rio: library/appfiles.rio does them by name), and
   an app's own areas (save:, stash:, cache:, settings:) the file calls', by path: rinc_area, below */
static int rinc_argName(rio_Vm *v, rio_Val *name, char *out, int dots) {
  const char *s = (const char *)rio_sliceBytes(v, name); int n = (int)name[1].u;
  if (!rinc_nameOk(s, n, dots)) return 0;
  memcpy(out, s, (size_t)n); out[n] = 0;
  return 1;
}
/* an app's name, or its project's (chord+), into out (rinc_REF) */
static int rinc_argRef(rio_Vm *v, rio_Val *name, char *out) {
  const char *s = (const char *)rio_sliceBytes(v, name); int n = (int)name[1].u;
  if (!s || !rinc_refOk(s, n)) return 0;
  memcpy(out, s, (size_t)n); out[n] = 0;
  return 1;
}
/* the save space: the app's, /rinc/save/<app>, or a project's own, in its dev folder (its first run
   copies the app's in: rinc_projectSaves), so work on it can't spoil the app's */
static int rinc_saveSpace(char *path, size_t cap) {
  return snprintf(path, cap, rinc_appProject ? "/rinc/projects/%s/" rinc_DEV "/save" : "/rinc/save/%s", rinc_appNow) < (int)cap;
}
/* an app's cache space, /rinc/cache/<app> (a project's: <app>+, its own): what it can make again, which
   may go at any time; Rinc keeps the app's log there (log, below). An app reaches it as cache:name */
static int rinc_cacheSpace(char *path, size_t cap) {
  return snprintf(path, cap, "/rinc/cache/%s%s", rinc_appNow, rinc_appProject ? "+" : "") < (int)cap;
}
/* every file in folder from, copied to the same places in folder to (but not a top-level folder named
   skip): 0, or -1 if any couldn't be. Names gather in rinc_tree as each folder's listed */
/* a folder's entries, a run of them at a time (the room's shared by the folders inside it, as they're
   walked): 'd' or 'f' and each name, or 'x' for one whose name's too long to have a path. A walk skips
   the first skip it's given, and says if there were more than there was room for (full) */
static char rinc_tree[512]; static int rinc_treeUsed, rinc_treeCap = (int)sizeof rinc_tree; /* (cap: where this level's run stops, below) */
typedef struct { int skip, seen, full; } rinc_TreeWalk;
static void rinc_treeFound(const char *name, int dir, void *ud) {
  rinc_TreeWalk *w = (rinc_TreeWalk *)ud; size_t n = strlen(name);
  if (w && (w->seen++ < w->skip || w->full)) return; /* (once one doesn't fit, none after it: a run is unbroken, so the next run starts right after it) */
  if (n > 95) n = 0, dir = 'x'; /* (no path for it: counted, and it can't be done) */
  if (rinc_treeUsed + (int)n + 2 > rinc_treeCap) { if (w) w->full = 1; return; }
  rinc_tree[rinc_treeUsed++] = (char)(dir == 'x' ? 'x' : dir ? 'd' : 'f');
  memcpy(rinc_tree + rinc_treeUsed, name, n); rinc_tree[rinc_treeUsed + (int)n] = 0; rinc_treeUsed += (int)n + 1;
}
#define rinc_TREE_DEEP 12
/* a level's room: half of what's left, so the folders in it have the rest (but one long name, at least) */
static void rinc_treeRoom(int start) {
  int left = (int)sizeof rinc_tree - start, half = left / 2;
  rinc_treeCap = start + (half > 98 ? half : left < 98 ? left : 98);
}
/* the paths being walked, each level's /name added on, and taken off after: here, not on the stack, which
   on a board is small (4 KB, the interpreter's calls too), so a folder 12 deep is no danger */
static char rinc_treeFrom[128], rinc_treeTo[128];
static int rinc_treeAdd(char *path, int len, const char *name) { /* (path/name: its length, or -1 if it's too long) */
  int n = (int)strlen(name);
  if (len + 1 + n >= 128) return -1;
  path[len] = '/'; memcpy(path + len + 1, name, (size_t)n + 1);
  return len + 1 + n;
}
static int rinc_copyAt(int fromLen, int toLen, const char *skip, int depth) {
  int start = rinc_treeUsed, end, at, bad = 0, done = 0; rinc_TreeWalk w;
  if (!rinc_fs || depth > rinc_TREE_DEEP) return -1;
  for (;;) { /* (a run of its entries at a time: those before done, skipped) */
    w.skip = done; w.seen = w.full = 0; rinc_treeUsed = start;
    rinc_treeRoom(start);
    rinc_treeFrom[fromLen] = 0;
    if (rinc_fs->list(rinc_treeFrom, rinc_treeFound, &w)) { rinc_treeUsed = start; rinc_treeCap = (int)sizeof rinc_tree; return -1; }
    end = rinc_treeUsed;
    if (end == start) { bad |= w.full; break; } /* (none, or not even one fits) */
    for (at = start; at < end; at += (int)strlen(rinc_tree + at + 1) + 2, done++) {
      const char *name = rinc_tree + at + 1;
      int f = rinc_tree[at] == 'x' ? -1 : rinc_treeAdd(rinc_treeFrom, fromLen, name), t = f < 0 ? -1 : rinc_treeAdd(rinc_treeTo, toLen, name);
      if (f < 0 || t < 0) bad = 1;
      else if (rinc_tree[at] == 'd') { if (!(skip && !strcmp(name, skip)) && rinc_copyAt(f, t, 0, depth + 1)) bad = 1; }
      else if (rinc_fs->copy(rinc_treeFrom, rinc_treeTo)) bad = 1;
      rinc_treeFrom[fromLen] = rinc_treeTo[toLen] = 0;
      rinc_treeUsed = end;
    }
    if (!w.full) break;
  }
  rinc_treeUsed = start; rinc_treeCap = (int)sizeof rinc_tree;
  return bad ? -1 : 0;
}
static int rinc_copyTree(const char *from, const char *to, const char *skip, int depth) {
  int f = snprintf(rinc_treeFrom, sizeof rinc_treeFrom, "%s", from), t = snprintf(rinc_treeTo, sizeof rinc_treeTo, "%s", to);
  return f < 0 || t < 0 || f >= (int)sizeof rinc_treeFrom || t >= (int)sizeof rinc_treeTo ? -1 : rinc_copyAt(f, t, skip, depth);
}
/* every file and folder in folder dir, and it: 0, or -1 if any couldn't be removed. What's removed is
   gone from the next run's listing, so each run skips just what couldn't be */
static int rinc_removeAt(int len, int depth) {
  int start = rinc_treeUsed, end, at, kept = 0, r; rinc_TreeWalk w;
  if (!rinc_fs || depth > rinc_TREE_DEEP) return -1;
  for (;;) {
    w.skip = kept; w.seen = w.full = 0; rinc_treeUsed = start;
    rinc_treeRoom(start);
    rinc_treeFrom[len] = 0;
    if (rinc_fs->list(rinc_treeFrom, rinc_treeFound, &w)) break;
    end = rinc_treeUsed;
    if (end == start) { kept += w.full; break; }
    for (at = start; at < end; at += (int)strlen(rinc_tree + at + 1) + 2) {
      int f = rinc_tree[at] == 'x' ? -1 : rinc_treeAdd(rinc_treeFrom, len, rinc_tree + at + 1);
      if (f < 0) { kept++; continue; }
      r = rinc_tree[at] == 'd' ? rinc_removeAt(f, depth + 1) : rinc_fs->remove(rinc_treeFrom);
      rinc_treeFrom[len] = 0;
      if (r) kept++;
      rinc_treeUsed = end;
    }
    if (!w.full) break;
  }
  rinc_treeUsed = start; rinc_treeCap = (int)sizeof rinc_tree;
  rinc_treeFrom[len] = 0;
  return rinc_fs->remove(rinc_treeFrom) || kept ? -1 : 0;
}
static int rinc_removeTree(const char *dir, int depth) {
  int n = snprintf(rinc_treeFrom, sizeof rinc_treeFrom, "%s", dir);
  return n < 0 || n >= (int)sizeof rinc_treeFrom ? -1 : rinc_removeAt(n, depth);
}
/* an app's folder, or its project's (chord+): 0 if the name's no good */
static int rinc_appFolder(const char *name, char *out, size_t cap) {
  int n = (int)strlen(name), project = n > 1 && name[n - 1] == rinc_PROJECT;
  if (!rinc_refOk(name, n)) return 0;
  return snprintf(out, cap, "/rinc/%s/%.*s", project ? "projects" : "apps", project ? n - 1 : n, name) < (int)cap;
}
void rinc_cacheDrop(const char *name);
/* app or project name gone: its folder, all of it (its own saves, for a project), and its compiled
   image; the active one no more, if it was. 0, or -1 if there's no such app */
static int rinc_appRemove(const char *name) {
  char path[96], folder[64], active[rinc_REF]; uint32_t total;
  if (!rinc_fs || !rinc_appPath(name, path, sizeof path) || !rinc_appFolder(name, folder, sizeof folder) || rinc_readFile(path, 0, 0, &total)) return -1;
  rinc_removeTree(folder, 0);
  rinc_cacheDrop(name);
  if (!rinc_readFile("/rinc/settings/active", active, sizeof active - 1, &total) && total < sizeof active && (active[total] = 0, !strcmp(active, name)))
    rinc_fs->remove("/rinc/settings/active");
  return 0;
}
/* files by path, for a file browser (docs/spec/apps.md#files): a path is absolute, /rinc/save/chord/best,
   with no . or .. parts. Looking (dir, fileRead) goes anywhere in /rinc, the root (for now); changing
   (fileWrite, fileDelete, fileCopy's to, fileRename) only inside it, never /rinc itself. dir(path, out) -> Int: its entries into out, folders first, then by name, each a line,
   "d name" or "f name", as many as fit: how many, or -1 if it's no folder. fileRead(path, out) -> Int: as
   much as fits, its whole length, or -1; fileWrite(path, data) -> Int; fileDelete(path) -> Int (a folder:
   all of it); fileCopy(from, to) -> Int (a folder: all of it) and fileRename(from, to) -> Int, to a
   name not taken: each 0, or -1 */
static void rinc_writeFile(rio_Vm *v, rio_Val *a, const char *path); /* (below) */
/* an app's path (plans/root.md): / is Rinc's own, storage's /rinc (/save/x, /rinc/save/x there), but for
   the stick, /stick; / itself lists both. Into out, as storage has it: 1, or 0 for no path an app can use */
/* an app's path as storage has it (/save/x is /rinc/save/x; the stick's as it is), into out */
static void rinc_stored(const char *path, char *out, size_t cap) {
  if (path[0] != '/' || (!strncmp(path, "/stick", 6) && (!path[6] || path[6] == '/'))) snprintf(out, cap, "%s", path);
  else snprintf(out, cap, "/rinc%s", path[1] ? path : "");
}
/* storage's path as an app has it (/rinc/save/x is /save/x), to say */
static const char *rinc_shown(const char *path) { return !strncmp(path, "/rinc/", 6) ? path + 5 : !strcmp(path, "/rinc") ? "/" : path; }
/* an app's own areas, by a word and a colon (docs/spec/apps.md#files): save:name, its save space (a
   project's own, in its dev folder); stash:key, its stash (/rinc/stash/<app>); cache:name, its cache; and
   settings:key, the whole Rinc's settings (/rinc/settings), shared by the apps. Then names with / between
   (folders), each 1 to 32 letters, digits, _, - and . (not first); just the word and colon, the area itself
   (looked in, not changed). Into out, storage's path: 1; 0 if it names none; -1 if it's an area's, wrongly */
static int rinc_area(const char *s, int n, char *out, size_t cap, int change) {
  static const char *const words[] = {"save:", "stash:", "cache:", "settings:"};
  char space[64]; int k, w, at, i, len;
  for (w = 0; w < 4; w++) {
    len = (int)strlen(words[w]);
    if (n >= len && !memcmp(s, words[w], (size_t)len)) break;
  }
  if (w == 4) return 0;
  s += len; n -= len;
  if (n > 64 || (!n && change)) return -1;
  for (at = 0, i = 0; n && i <= n; i++)
    if (i == n || s[i] == '/') {
      if (!rinc_nameOk(s + at, i - at, 1)) return -1;
      at = i + 1;
    }
  if (w == 0) { if (!rinc_saveSpace(space, sizeof space)) return -1; }
  else if (w == 1) snprintf(space, sizeof space, "/rinc/stash/%.32s", rinc_appNow);
  else if (w == 2) { if (!rinc_cacheSpace(space, sizeof space)) return -1; }
  else snprintf(space, sizeof space, "/rinc/settings");
  k = n ? snprintf(out, cap, "%s/%.*s", space, n, s) : snprintf(out, cap, "%s", space);
  return k > 0 && k < (int)cap ? 1 : -1;
}
/* help:name, a help text by its name (docs/spec/apps.md#help-texts), as storage has it (or the bundle: a
   read finds its files at the same paths): a project's (chord+/README), in its folder; an app's
   (chord/README), in its own help folder, if it's there; else Rinc's own (/rinc/help/rinc/spec/apps.md).
   Read only. A name whose last part has a dot keeps its own extension, .md not added: a help text's
   picture, beside it (help:tutorials/gem-hunt/maze.png). 1, 0 if it isn't help:, -1 if it's help:, wrongly */
static int rinc_helpArea(const char *s, int n, char *out, size_t cap, int change) {
  char name[64]; const char *slash, *last, *ext = ".md"; int app = 0;
  if (n < 5 || memcmp(s, "help:", 5)) return 0;
  s += 5; n -= 5;
  if (change || n < 1 || n >= (int)sizeof name || !rinc_helpNameOk(s, n)) return -1;
  memcpy(name, s, (size_t)n); name[n] = 0;
  last = strrchr(name, '/');
  if (strchr(last ? last : name, '.')) ext = ""; /* (its own extension: a picture's) */
  if ((slash = strchr(name, '/'))) app = (int)(slash - name);
  if (app > 1 && name[app - 1] == rinc_PROJECT) /* (a project's: in its folder) */
    return rinc_nameOk(name, app - 1, 0) && snprintf(out, cap, "/rinc/projects/%.*s/help/%s%s", app - 1, name, slash + 1, ext) < (int)cap ? 1 : -1;
  if (app && rinc_nameOk(name, app, 0) && snprintf(out, cap, "/rinc/apps/%.*s/help/%s%s", app, name, slash + 1, ext) < (int)cap &&
      (rinc_exists(out) || rinc_bundleFile(out + 6)))
    return 1; /* (an app's own) */
  return snprintf(out, cap, "/rinc/help/%s%s", name, ext) < (int)cap ? 1 : -1;
}
static int rinc_argPath(rio_Vm *v, rio_Val *a, char *out, int change) {
  const char *s = (const char *)rio_sliceBytes(v, a); int n = (int)a[1].u, i, own0 = 0, area;
  char own[96];
  if (s && n >= 1 && (area = rinc_area(s, n, out, 96, change))) return area > 0; /* (the app's own areas: save:best, stash:view) */
  if (s && n >= 1 && (area = rinc_helpArea(s, n, out, 96, change))) return area > 0; /* (a help text: help:rinc/spec/apps) */
  if (s && n >= 1 && s[0] != '/') { /* (one of the app's own files, by its path in its folder: its project's, chord+, or as installed;
                                      a session's, its app's: pc.rioStart) */
    const char *app = rinc_appNow; int an = (int)strlen(app), project = rinc_appProject, k;
    if (v == &rinc_nest) {
      app = rinc_nestApp; an = (int)strlen(app); project = an > 1 && app[an - 1] == rinc_PROJECT;
      if (project) an--;
      if (!an) return 0;
    }
    k = snprintf(own, sizeof own, "/rinc/%s/%.*s/%.*s", project ? "projects" : "apps", an, app, n, s);
    if (change || k < 0 || k >= (int)sizeof own) return 0; /* (read only: an installed app's folder isn't for writing) */
    s = own;
    n = k;
    own0 = 1;
  }
  if (!s || n < 1 || n > (own0 ? 95 : 90) || s[0] != '/' || (n > 1 && s[n - 1] == '/')) return 0;
  for (i = 0; i < n; i++) {
    char c = s[i];
    if (c < 32 || c > 126 || c == '\\' || c == ':') return 0;
    if (c == '/' && i + 1 < n && (s[i + 1] == '/' || (s[i + 1] == '.' && (i + 2 == n || s[i + 2] == '/' || (s[i + 2] == '.' && (i + 3 == n || s[i + 3] == '/')))))) return 0;
  }
  if (own0) { memcpy(out, s, (size_t)n); out[n] = 0; return 1; } /* (the app's own: storage's path already) */
  if (!strncmp(s, "/stick", 6) && (n == 6 || s[6] == '/')) { /* (the stick's: as it is) */
    if (change && n <= 7) return 0;
    memcpy(out, s, (size_t)n); out[n] = 0;
    return 1;
  }
  if (n == 1) { if (change) return 0; out[0] = '/'; out[1] = 0; return 1; } /* (/: looked in, not changed) */
  if (change && !strncmp(s, "/sys", 4) && (n == 4 || s[4] == '/')) return 0; /* (/sys: the system's, read only: pc's parts) */
  memcpy(out, "/rinc", 5); memcpy(out + 5, s, (size_t)n); out[n + 5] = 0; /* (Rinc's own: under /rinc in storage) */
  return 1;
}
static int rinc_exists(const char *path) {
  if (!rinc_fs) return 0;
  if (!rinc_fs->open(path, 0)) { rinc_fs->close(); return 1; }
  if (!rinc_fs->list(path, rinc_treeFound, 0)) { rinc_treeUsed = 0; return 1; }
  rinc_treeUsed = 0;
  return 0;
}
static char *rinc_dirOut; static int rinc_dirCap, rinc_dirUsed, rinc_dirCount;
static void rinc_dirFound(const char *name, int dir, void *ud) { /* (into its place: folders, then names, ignoring case) */
  char *p = rinc_dirOut, *e = rinc_dirOut + rinc_dirUsed; int n = (int)strlen(name);
  (void)ud;
  if (!p || n > 60 || name[0] == 0 || name[0] == '.') return; /* (a name starting with a dot: hidden, a web folder's .folder say) */
  while (p < e) {
    char *end = memchr(p, 10, (size_t)(e - p)), was[64]; int k = (int)(end - p) - 2;
    memcpy(was, p + 2, (size_t)k); was[k] = 0;
    if ((p[0] == 'f' && dir) || ((p[0] == 'd') == (dir != 0) && rinc_lowerCmp(was, name) > 0)) break;
    p = end + 1;
  }
  if (rinc_dirUsed + n + 3 > rinc_dirCap) return;
  memmove(p + n + 3, p, (size_t)(e - p));
  p[0] = dir ? 'd' : 'f'; p[1] = ' '; memcpy(p + 2, name, (size_t)n); p[n + 2] = 10;
  rinc_dirUsed += n + 3; rinc_dirCount++;
}
/* whether the entries found so far have this one */
static int rinc_dirHas(const char *name, int dir) {
  char *p = rinc_dirOut, *e = rinc_dirOut + rinc_dirUsed; size_t n = strlen(name);
  while (p && p < e) {
    char *end = memchr(p, 10, (size_t)(e - p));
    if ((p[0] == 'd') == (dir != 0) && (size_t)(end - p) == n + 2 && !memcmp(p + 2, name, n)) return 1;
    p = end + 1;
  }
  return 0;
}
/* a folder's entries in the bundle (path: /rinc/...), each once, after storage's: whether it has any */
static int rinc_dirBundled(const char *path) {
  const char *rel = !strcmp(path, "/rinc") ? "" : !strncmp(path, "/rinc/", 6) ? path + 6 : 0;
  size_t n; int i, any = 0;
  if (!rel) return 0;
  for (n = strlen(rel); n && rel[n - 1] == '/'; n--) {}
  int parts = rinc_pcParts() ? rinc_PC_PARTS + 1 : 0;
  for (i = 0; i < rinc_bundleCount + parts + 1; i++) { /* (and pc's parts, after: sys/pc/..., sys/pc.rio; and sys/version.txt) */
    const char *e = i < rinc_bundleCount ? rinc_entryPath(i) : i < rinc_bundleCount + parts ? rinc_pcPath(i - rinc_bundleCount) : rinc_VERSION_PATH, *rest, *slash; char name[64]; size_t k, len = strnlen(e, 96);
    if (n && (len <= n || strncmp(e, rel, n) || e[n] != '/')) continue;
    rest = e + (n ? n + 1 : 0);
    slash = memchr(rest, '/', len - (size_t)(rest - e));
    k = slash ? (size_t)(slash - rest) : len - (size_t)(rest - e);
    if (!k || k > 60) continue;
    memcpy(name, rest, k); name[k] = 0;
    any = 1;
    if (!rinc_dirHas(name, slash != 0)) rinc_dirFound(name, slash != 0, 0);
  }
  return any;
}
static void rinc_rootStick(const char *name, int dir, void *ud) { (void)ud; if (dir && !strcmp(name, "stick")) rinc_dirFound(name, 1, 0); } /* (/: the stick, if one's in) */
static int rinc_findHelps(char *out, int cap); /* (help texts: below) */
static void rinc_hostDir(rio_Vm *v, rio_Val *a) { /* (storage's entries, then the bundle's) */
  char path[96]; int named, listed, bundled, root;
  const char *s = (const char *)rio_sliceBytes(v, a);
  if (s && a[1].u == 5 && !memcmp(s, "help:", 5)) { /* (help:, the help texts: each name, "f name", as many whole lines as fit) */
    rinc_Out o; int n, k, lines = 0, all, used; char *p;
    if (!rinc_into(v, a + 2, &o)) { a[0].i = -1; return; }
    p = (char *)o.end;
    n = rinc_findHelps(p, (int)o.room);
    used = rinc_helpUsed;
    for (k = 0; k < used; k++) if (p[k] == '\n') lines++;
    while (lines && used + 2 * lines > (int)o.room) { /* (room for each line's "f ": the last lines left out) */
      for (k = used - 1; k > 0 && p[k - 1] != '\n'; k--) {}
      used = k; lines--;
    }
    all = lines;
    for (k = used; k > 0; lines--) { /* (each line moved on to its place, "f " before it, from the last) */
      int start = k - 1;
      while (start > 0 && p[start - 1] != '\n') start--;
      memmove(p + start + 2 * lines, p + start, (size_t)(k - start));
      p[start + 2 * lines - 2] = 'f'; p[start + 2 * lines - 1] = ' ';
      k = start;
    }
    rinc_outAdd(v, &o, (uint32_t)(used + 2 * all));
    a[0].i = n;
    return;
  }
  named = rinc_argPath(v, a, path, 0); root = named && !strcmp(path, "/");
  if (root) memcpy(path, "/rinc", 6); /* (/: Rinc's own, and then the stick) */
  rinc_Out o;
  if (!rinc_into(v, a + 2, &o)) { a[0].i = -1; return; }
  rinc_dirOut = (char *)o.end; rinc_dirCap = (int)o.room; rinc_dirUsed = rinc_dirCount = 0;
  listed = named && rinc_fs && !rinc_fs->list(path, rinc_dirFound, 0);
  bundled = named && rinc_dirBundled(path);
  if (root && rinc_fs && !rinc_fs->list("/", rinc_rootStick, 0)) listed = 1;
  a[0].i = listed || bundled ? rinc_dirCount : -1;
  rinc_charge(rinc_Cost_dir, (uint32_t)rinc_dirCount);
  rinc_outAdd(v, &o, (uint32_t)rinc_dirUsed);
  rinc_dirOut = 0;
}
static void rinc_hostFileRead(rio_Vm *v, rio_Val *a) {
  char path[96]; int named = rinc_argPath(v, a, path, 0);
  a[0].i = named ? rinc_readOut(v, a + 2, path) : -1;
}
static int rinc_oldStash(const char *path) { /* (a stash from before keys, a file where its folder is: dropped, so writing goes again) */
  char folder[64]; int n = snprintf(folder, sizeof folder, "/rinc/stash/%.32s", rinc_appNow);
  if (!rinc_fs || strncmp(path, folder, (size_t)n) || path[n] != '/' || rinc_fs->open(folder, rinc_READ)) return 0;
  rinc_fs->close();
  return !rinc_fs->remove(folder);
}
static void rinc_hostFileWrite(rio_Vm *v, rio_Val *a) {
  char path[96]; int named = rinc_argPath(v, a, path, 1); rio_Val keep[4];
  if (!named) { a[0].i = -1; return; }
  memcpy(keep, a, sizeof keep); /* (a[0] takes the result: for trying again) */
  rinc_writeFile(v, a, path);
  if (a[0].i < 0 && rinc_oldStash(path)) { memcpy(a, keep, sizeof keep); rinc_writeFile(v, a, path); }
}
/* fileReadAt(path, at, out) -> Int: from byte at on, added to out, as much as fits: its whole length,
   or -1; fileWriteAt(path, at, data) -> Int: data over the file from byte at on (-1: at its end), the
   file made if it isn't there: where it went, or -1 (at past its end, say) */
static void rinc_readAtOut(rio_Vm *v, rio_Val *a, int named, const char *path) { /* (a[2] at, a + 3 out) */
  rinc_Out o; uint32_t got;
  if (!named || a[2].i < 0 || !rinc_into(v, a + 3, &o)) { a[0].i = -1; return; }
  a[0].i = rinc_fileFrom(path, (uint32_t)a[2].i, (char *)o.end, o.room, &got);
  rinc_outAdd(v, &o, got);
}
static void rinc_hostFileReadAt(rio_Vm *v, rio_Val *a) {
  char path[96]; int named = rinc_argPath(v, a, path, 0);
  rinc_readAtOut(v, a, named, path);
}
static void rinc_hostFileWriteAt(rio_Vm *v, rio_Val *a) {
  char path[96]; int named = rinc_argPath(v, a, path, 1);
  a[0].i = named ? rinc_fileOver(path, a[2].i, (const char *)rio_sliceBytes(v, a + 3), (int)a[4].u) : -1;
  if (named && a[0].i < 0 && rinc_oldStash(path)) a[0].i = rinc_fileOver(path, a[2].i, (const char *)rio_sliceBytes(v, a + 3), (int)a[4].u);
}
/* pictures in files (png.c; only PNGs so far): imageLoad(path, pixels) -> [2]Int (pc.imageRead's): the
   picture's pixels, a byte each, row by row, added to pixels; its width and height, or {0, 0} (pixels needs
   room past its length for the PNG's rows as they come: (w + 1) * h for one of the palette's; without it,
   just its size, and a line in the log saying so).
   imageWrite(path, image, o: ImageWrite) -> Int: one, as an indexed PNG (o.format fromName: the path ends
   .png), with the app's notes, o.notes (text; "": none): 0, or -1. imageNotes(path, out) -> Int: those
   notes, added to out: how many bytes, or -1 */
static void rinc_hostImageLoad(rio_Vm *v, rio_Val *a) {
  char path[96], say[160]; rinc_Out o; uint32_t size[2] = {0, 0}, need = 0; int depth = 8, r = -1; pc_ImageRead how; int32_t part[4];
  int named = rinc_argPath(v, a, path, 0);
  memset(&how, 0, sizeof how);
  rio_getStruct(v, a + 5, &how, sizeof how);
  part[0] = how.from[0]; part[1] = how.from[1]; part[2] = how.size[0]; part[3] = how.size[1];
  if (named && rinc_into(v, a + 2, &o)) r = rinc_pngRead(path, o.end, o.room, size, &need, !how.bytes, &depth, how.size[0] > 0 && how.size[1] > 0 ? part : 0);
  if (r < 0 && r != -2) size[0] = size[1] = 0;
  a[0].i = (int32_t)size[0]; a[1].i = (int32_t)size[1]; a[2].i = r > 0 ? depth : 8;
  if (r == -3) {
    snprintf(say, sizeof say, "imageRead: a part of %.96s needs it saved as a sheet, uncompressed (Paint saves so)\r\n", rinc_shown(path));
    rinc_say(say);
  }
  if (r == -2) {
    snprintf(say, sizeof say, "imageRead: %.96s needs %u bytes of room, and has %u\r\n", rinc_shown(path), (unsigned)need, (unsigned)o.room);
    rinc_say(say);
  }
  if (r > 0) rinc_outAdd(v, &o, (uint32_t)r);
  rinc_charge(rinc_Cost_imageLoad, size[0] * size[1]);
}
static void rinc_hostImageWrite(rio_Vm *v, rio_Val *a) {
  char path[96]; pc_Image im; pc_ImageWrite o; const uint8_t *p; int w, h, named = rinc_argPath(v, a, path, 1);
  size_t k = strlen(path);
  memset(&im, 0, sizeof im); memset(&o, 0, sizeof o);
  rio_getStruct(v, a + 2, &im, sizeof im);
  rio_getStruct(v, a + 4, &o, sizeof o);
  p = (const uint8_t *)rio_viewBytes(v, im.pixels); w = im.size[0]; h = im.size[1];
  a[0].i = -1;
  if (!named || !p || w <= 0 || h <= 0 || (uint64_t)w * (uint32_t)h > im.pixels.len || o.notes.len > rinc_PNG_NOTES) return;
  if (!o.format && !(k > 4 && path[k - 4] == '.' && (path[k - 3] | 32) == 'p' && (path[k - 2] | 32) == 'n' && (path[k - 1] | 32) == 'g')) return; /* (fromName) */
  rinc_charge(rinc_Cost_imageWrite, (uint32_t)(w * h));
  a[0].i = rinc_pngWrite(path, p, w, h, (const char *)rio_viewBytes(v, o.notes), (int)o.notes.len, 0,
                         (const int32_t *)rio_viewBytes(v, o.flags), (int)(o.flags.len / 3), o.sheet);
}
/* imageFlags(path, out: []Int), imageSpriteFlags(path, w, h, out: []Int) -> Int: a sprite sheet's flags
   (rinc_pngFlags); imageFlag(path, name) -> Int: a flag's bit, by the name its notes give it ("flag 0 solid") */
static void rinc_hostImageFlags(rio_Vm *v, rio_Val *a) {
  char path[96]; int32_t *out = (int32_t *)rio_sliceBytes(v, a + 2);
  a[0].i = rinc_argPath(v, a, path, 0) ? rinc_pngFlags(path, out, out ? a[3].u : 0, 0, 0, 0, 0) : -1;
}
static void rinc_hostImageSpriteFlags(rio_Vm *v, rio_Val *a) {
  char path[96]; rinc_Out o; uint32_t k = 0; int named = rinc_argPath(v, a, path, 0) && rinc_into(v, a + 4, &o);
  a[0].i = named && a[2].i > 0 && a[3].i > 0 ? rinc_pngFlags(path, 0, o.room, a[2].i, a[3].i, o.end, &k) : -1;
  if (a[0].i >= 0) rinc_outAdd(v, &o, k);
  else if (named && a[2].i > 0 && a[3].i > 0 && rinc_pngFlags(path, 0, 0x7fffffff, a[2].i, a[3].i, 0, &k) >= 0 && k > o.room) {
    char say[160]; /* (the picture's there: no room for its sprites' bytes) */
    snprintf(say, sizeof say, "imageSpriteFlags: %.96s needs %u bytes of room, and has %u\r\n", rinc_shown(path), (unsigned)k, (unsigned)o.room);
    rinc_say(say);
  }
}
static void rinc_hostImageFlag(rio_Vm *v, rio_Val *a) {
  static char notes[rinc_PNG_NOTES];
  char path[96]; const char *name = (const char *)rio_sliceBytes(v, a + 2); uint32_t nameLen = a[3].u;
  int n = rinc_argPath(v, a, path, 0) ? rinc_pngNotes(path, notes, sizeof notes) : -1, i = 0;
  a[0].i = 0;
  while (name && nameLen && i < n) { /* each line: flag k name */
    int end = i, k;
    while (end < n && notes[end] != '\n') end++;
    if (end - i > 5 && !memcmp(notes + i, "flag ", 5)) {
      for (k = i + 5; k < end && notes[k] >= '0' && notes[k] <= '9'; k++) {}
      if (k > i + 5 && k < end && notes[k] == ' ' && (uint32_t)(end - k - 1) == nameLen && !memcmp(notes + k + 1, name, nameLen)) {
        int bit = 0, d;
        for (d = i + 5; d < k; d++) bit = bit * 10 + (notes[d] - '0');
        if (bit < 32) a[0].i = (int32_t)(1u << bit); /* (any of the 32) */
        return;
      }
    }
    i = end + 1;
  }
}
static void rinc_hostImageNotes(rio_Vm *v, rio_Val *a) {
  char path[96]; rinc_Out o; int named = rinc_argPath(v, a, path, 0), n = named && rinc_into(v, a + 2, &o) ? rinc_pngNotes(path, (char *)o.end, o.room) : -1;
  if (n > 0) rinc_outAdd(v, &o, (uint32_t)n < o.room ? (uint32_t)n : o.room);
  a[0].i = n;
}
static void rinc_hostFileDelete(rio_Vm *v, rio_Val *a) {
  char path[96]; int named = rinc_argPath(v, a, path, 1);
  a[0].i = -1;
  if (!named || !rinc_fs || !rinc_exists(path)) return;
  rinc_charge(rinc_Cost_fileWrite, 0); /* (board speed: a delete writes the drive's tables, a write's own cost; not measured apart yet) */
  a[0].i = rinc_fs->remove(path) && rinc_removeTree(path, 0) ? -1 : 0;
}
static void rinc_hostFileCopy(rio_Vm *v, rio_Val *a) {
  char from[96], to[96]; int named = rinc_argPath(v, a, from, 0) && rinc_argPath(v, a + 2, to, 1);
  a[0].i = -1;
  if (!named || !rinc_fs || rinc_exists(to) || (!strncmp(to, from, strlen(from)) && (to[strlen(from)] == '/' || !to[strlen(from)]))) return; /* (not into itself) */
  if (!rinc_fs->list(from, rinc_treeFound, 0)) { rinc_treeUsed = 0; a[0].i = rinc_copyTree(from, to, 0, 0); return; } /* (a folder: everything in it; a file can't tell, everywhere) */
  rinc_treeUsed = 0;
  a[0].i = rinc_fs->copy(from, to) ? -1 : 0;
}
static void rinc_hostDirMake(rio_Vm *v, rio_Val *a) { /* dirMake(path) -> Int: a folder, at a path not taken: 0, or -1 */
  char path[96]; int named = rinc_argPath(v, a, path, 1);
  a[0].i = named && rinc_fs && !rinc_exists(path) && !rinc_fs->mkdir(path) ? 0 : -1;
}
static void rinc_hostFileRename(rio_Vm *v, rio_Val *a) {
  char from[96], to[96]; int named = rinc_argPath(v, a, from, 1) && rinc_argPath(v, a + 2, to, 1);
  int into = named && !strncmp(to, from, strlen(from)) && to[strlen(from)] == '/'; /* (not into itself) */
  a[0].i = named && !into && rinc_fs && !rinc_exists(to) && rinc_exists(from) && !rinc_fs->rename(from, to) ? 0 : -1;
}
/* a project's own save space, the first time it runs: the app's saves, copied in (or its saves from
   before the dev folder, its save folder, moved into it) */
static void rinc_projectSaves(void) {
  char space[64], app[64], old[64];
  if (!rinc_appProject || !rinc_fs || !rinc_saveSpace(space, sizeof space) || !rinc_fs->list(space, rinc_treeFound, 0)) { rinc_treeUsed = 0; return; }
  rinc_treeUsed = 0;
  snprintf(old, sizeof old, "/rinc/projects/%s/save", rinc_appNow);
  if (!rinc_fs->list(old, rinc_treeFound, 0)) { /* (there: moved, as it is) */
    rinc_treeUsed = 0;
    snprintf(app, sizeof app, "/rinc/projects/%s/" rinc_DEV, rinc_appNow);
    if (!rinc_fs->mkdir(app) && !rinc_fs->rename(old, space)) return;
  }
  rinc_treeUsed = 0;
  snprintf(app, sizeof app, "/rinc/save/%s", rinc_appNow);
  rinc_copyTree(app, space, 0, 0); /* (none: nothing to copy) */
}
/* appInstall(name) -> Int: project name+ installed as the app name: its files copied over the app's
   (its dev folder aside: its own saves, its tests): 0, or -1 */
static void rinc_hostAppInstall(rio_Vm *v, rio_Val *a) {
  char name[33], from[64], to[64];
  int named = rinc_argName(v, a, name, 0);
  a[0].i = -1;
  if (!named || !rinc_fs) return;
  snprintf(from, sizeof from, "/rinc/projects/%s", name);
  snprintf(to, sizeof to, "/rinc/apps/%s", name);
  a[0].i = rinc_copyTree(from, to, rinc_DEV, 0);
}
static void rinc_writeFile(rio_Vm *v, rio_Val *a, const char *path) {
  const char *text = (const char *)rio_sliceBytes(v, a + 2); int n = (int)a[3].u, bad;
  a[0].i = -1;
  if (!rinc_fs || rinc_fs->open(path, 1)) return;
  rinc_charge(rinc_Cost_fileWrite, n > 0 ? (uint32_t)n : 0);
  bad = n > 0 && (!text || rinc_fs->write(text, n) != n);
  a[0].i = rinc_fs->close() || bad ? -1 : 0;
}
/* an app's stash, /rinc/stash/<app>/<key>: what it keeps of where it was, for its next start (a place,
   a draft, something slow to make again), under keys of its own, written as it goes. Rinc drops it all,
   where its save space only the app changes (Sys+Q, Sys+R). An app reaches it as stash:key (rinc_area) */
static char rinc_stashGone[96];
static void rinc_stashFound(const char *name, int dir, void *ud) {
  char path[160];
  (void)ud;
  if (dir) return;
  snprintf(path, sizeof path, "%s/%.63s", rinc_stashGone, name);
  rinc_fs->remove(path);
}
void rinc_stashDrop(const char *app) {
  if (!rinc_fs) return;
  snprintf(rinc_stashGone, sizeof rinc_stashGone, "/rinc/stash/%.32s", app);
  rinc_fs->list(rinc_stashGone, rinc_stashFound, 0);
  rinc_fs->remove(rinc_stashGone); /* (the folder, empty now) */
}
/* the system volume, kept (rinc.h): what was last kept, and what it was last seen as, and since when */
static int rinc_volumeSaved = -1, rinc_volumeSeen = -1;
static double rinc_volumeAt;
static int rinc_volumeNow(void) { return rinc_audioStep() * 2 + (rinc_audioLevel() < 0); }
void rinc_volumeRead(void) {
  char b[16]; uint32_t n;
  if (rinc_fs && !rinc_readFile("/rinc/settings/volume", b, sizeof b - 1, &n) && n < sizeof b) {
    b[n] = 0;
    if (b[0] >= '0' && b[0] <= '9') rinc_audioSet(atoi(b), strstr(b, "muted") != 0);
  }
  rinc_volumeSaved = rinc_volumeSeen = rinc_volumeNow();
}
void rinc_volumeKeep(void) {
  int now = rinc_volumeNow(); double t = rinc_time ? rinc_time() : 0;
  if (!rinc_fs) return;
  if (rinc_volumeSaved < 0) rinc_volumeSaved = rinc_volumeSeen = now;
  if (now != rinc_volumeSeen) { rinc_volumeSeen = now; rinc_volumeAt = t; }
  if (now != rinc_volumeSaved && t - rinc_volumeAt >= 1) {
    char b[16]; int k = snprintf(b, sizeof b, "%d%s", now / 2, now & 1 ? " muted" : "");
    if (!rinc_fs->open("/rinc/settings/volume", rinc_REPLACE)) { rinc_fs->write(b, k); rinc_fs->close(); }
    rinc_volumeSaved = now;
  }
}

/* the settings, /rinc/settings/<key>: the whole Rinc's, not an app's, shared by every app (such as
   "active": the app or project being worked on, chord or chord+). An app reaches them as settings:key
   (rinc_area) */
/* appsFor(ext, out) -> Int: the apps that open files ending .ext, as their opens.txt says (a line each:
   the extension, then what such a file is), into out a line each, the app's name and what, in order of
   name: how many. The apps' own folders say, so installing one is all that registers it */
#define rinc_opens rinc_tree /* (an opens.txt, read: into the folder walks' room, which no walk is using now) */
static void rinc_hostAppsFor(rio_Vm *v, rio_Val *a) {
  const char *ext = (const char *)rio_sliceBytes(v, a); int n = (int)a[1].u, i, found = 0; rinc_Out o;
  a[0].i = 0;
  if (!ext || n < 1 || n > 16 || !rinc_into(v, a + 2, &o)) return;
  rinc_findApps();
  for (i = 0; i < rinc_appCount; i++) {
    char path[112]; uint32_t total; const char *p, *end;
    if (strchr(rinc_appNames[i], rinc_PROJECT)) continue; /* (installed apps: a project opens as its app does, once it's installed) */
    snprintf(path, sizeof path, "/rinc/apps/%s/opens.txt", rinc_appNames[i]);
    if (rinc_readFile(path, rinc_opens, sizeof rinc_opens - 1, &total)) continue;
    rinc_opens[total < sizeof rinc_opens - 1 ? total : sizeof rinc_opens - 1] = 0;
    for (p = rinc_opens; *p; p = *end ? end + 1 : end) {
      const char *w = p, *what; int k;
      end = strchr(p, '\n'); if (!end) end = p + strlen(p);
      while (w < end && (*w == ' ' || *w == '.')) w++;
      for (k = 0; k < n && w + k < end && tolower((unsigned char)w[k]) == tolower((unsigned char)ext[k]); k++) {}
      if (k < n || (w + k < end && w[k] != ' ' && w[k] != '\t' && w[k] != '\r')) continue;
      for (what = w + k; what < end && (*what == ' ' || *what == '\t'); what++) {}
      { char line[96]; int len = snprintf(line, sizeof line, "%s %.*s\n", rinc_appNames[i], (int)(end - what - (end > what && end[-1] == '\r')), what);
        if (len > 0 && len < (int)sizeof line && (uint32_t)len <= o.room) { memcpy(o.end, line, (size_t)len); rinc_outAdd(v, &o, (uint32_t)len); } } /* (outAdd moves on past it) */
      found++;
      break;
    }
  }
  a[0].i = found;
}
/* the theme: a color for each role the system apps draw with (pc.Role, in this order), so they look
   alike and a theme changes them all. theme(role) -> Int. The theme setting names one, owner/id: a
   file of an app's, owner/themes/id.theme.rio, in its folder (or the bundle's) or its save space, or a
   project's (owner+); owner/id+ is only the save space's, your copy of a locked one (Rinc's own are
   rinc/slate and so on, in /rinc/apps/rinc/themes). The file is Rio's form of constants, and only that is read, never run: lines of
   name :: number (a star after the name, or not), # comments, and the first line its title. Roles it
   leaves out, or with no theme, are Rinc's own colors, these */
static const char *const rinc_roleNames[] = {"bg", "bar", "text", "soft", "dim", "faint", "accent", "heading", "pick", "select", "link",
                                             "error", "ok", "codeBg", "code", "punct", "keyword", "type", "call", "number", "string", "comment"};
#define rinc_ROLES ((int)(sizeof rinc_roleNames / sizeof rinc_roleNames[0]))
static const uint8_t rinc_roleDefaults[rinc_ROLES] = {235, 234, 255, 238, 237, 236, 10, 26, 147, 129, 165, 37, 134, 234, 7, 239, 166, 119, 71, 54, 26, 237}; /* (Steel: system/rinc/themes/steel.theme.rio) */
static uint8_t rinc_theme[rinc_ROLES]; static int rinc_themeOn; /* (loaded once: before, the defaults) */
/* a theme's file, read into the roles: 0, or -1 (no such file) */
static int rinc_themeRead(const char *owner, int n, const char *id, int m, int copy) {
  static char text[1024]; char path[112]; uint32_t len = 0; int project = owner[n - 1] == rinc_PROJECT, i, found = 0; /* (a theme file is about 640 bytes) */
  const rinc_File *f;
  if (copy && project) return -1;
  snprintf(path, sizeof path, "/rinc/%s/%.*s/themes/%.*s.theme.rio", project ? "projects" : "apps", project ? n - 1 : n, owner, m, id);
  if (!copy && !rinc_readFile(path, text, sizeof text - 1, &len)) found = 1;
  if (!found && !project) {
    snprintf(path, sizeof path, "/rinc/save/%.*s/themes/%.*s.theme.rio", n, owner, m, id);
    if (!rinc_readFile(path, text, sizeof text - 1, &len)) found = 1;
  }
  if (!found && !project && !copy) {
    snprintf(path, sizeof path, "apps/%.*s/themes/%.*s.theme.rio", n, owner, m, id);
    if ((f = rinc_bundleFile(path))) { len = f->len < sizeof text - 1 ? f->len : sizeof text - 1; memcpy(text, f->data, len); found = 1; }
  }
  if (!found) return -1;
  if (len > sizeof text - 1) len = sizeof text - 1;
  text[len] = 0;
  for (i = 0; text[i]; ) { /* (a line: name, a star or not, ::, a number) */
    int a, b, r, v = 0, digits = 0;
    while (text[i] == ' ' || text[i] == '\t') i++;
    a = i;
    while ((text[i] >= 'a' && text[i] <= 'z') || (text[i] >= 'A' && text[i] <= 'Z') || (text[i] >= '0' && text[i] <= '9') || text[i] == '_') i++;
    b = i;
    if (text[i] == '*') i++;
    while (text[i] == ' ' || text[i] == '\t') i++;
    if (b > a && text[i] == ':' && text[i + 1] == ':') {
      i += 2;
      while (text[i] == ' ' || text[i] == '\t') i++;
      while (text[i] >= '0' && text[i] <= '9' && digits < 4) { v = v * 10 + text[i++] - '0'; digits++; }
      for (r = 0; digits && v < 256 && r < rinc_ROLES; r++)
        if ((int)strlen(rinc_roleNames[r]) == b - a && !memcmp(rinc_roleNames[r], text + a, (size_t)(b - a))) rinc_theme[r] = (uint8_t)v;
    }
    while (text[i] && text[i] != '\n') i++;
    if (text[i]) i++;
  }
  return 0;
}
/* turbo (settings:turbo, "on"; an export's bundle may carry it, rinc -export -turbo): on the desktop and
   the web, as fast as the computer goes, not the board (each app's start: a change shows in the next app).
   The platform says whether board speed's wanted at all (rinc_boardWanted): the board itself, never */
void rinc_turboLoad(void) {
  char b[8]; uint32_t n = 0;
  int on = rinc_boardWanted && !rinc_readFile("/rinc/settings/turbo", b, sizeof b, &n) && n >= 2 && !memcmp(b, "on", 2);
  rinc_boardSpeed = rinc_boardWanted && !on;
}
/* the theme the setting names (each app's start: a change shows in the next app) */
void rinc_themeLoad(void) {
  char name[80]; uint32_t len = 0; const char *slash; int n, copy;
  memcpy(rinc_theme, rinc_roleDefaults, sizeof rinc_theme);
  rinc_themeOn = 1;
  rinc_textFg = rinc_theme[2]; /* (the screen console's text) */
  if (rinc_readFile("/rinc/settings/theme", name, sizeof name - 1, &len) || len >= sizeof name) return;
  while (len && (name[len - 1] == '\n' || name[len - 1] == '\r' || name[len - 1] == ' ')) len--;
  name[len] = 0;
  copy = len > 1 && name[len - 1] == '+'; /* (rinc/slate+: your copy of a locked theme, in the save space) */
  if (copy) name[--len] = 0;
  if (!(slash = strchr(name, '/')) || !rinc_refOk(name, n = (int)(slash - name)) || !rinc_nameOk(slash + 1, (int)strlen(slash + 1), 0)) return;
  rinc_themeRead(name, n, slash + 1, (int)strlen(slash + 1), copy);
  rinc_textFg = rinc_theme[2];
}
static void rinc_hostTheme(rio_Vm *v, rio_Val *a) { (void)v; a[0].i = a[0].u < (uint32_t)rinc_ROLES ? rinc_theme[a[0].i] : rinc_theme[2]; }
int rinc_themeColor(int role) { return role < 0 || role >= rinc_ROLES ? rinc_roleDefaults[2] : rinc_themeOn ? rinc_theme[role] : rinc_roleDefaults[role]; }

/* boot() -> Int: how many times this Rinc has started (kept in /save/rinc/boot: Rinc's own save space,
   the top of storage only folders), counted the first time an app asks after each start: so an app can
   tell a restart from just being opened again (0: no storage). One kept at the top (/boot, before
   2026-11-23) is carried over the first time, then taken away */
static int rinc_bootNow = -1;
static void rinc_hostBoot(rio_Vm *v, rio_Val *a) {
  (void)v;
  if (rinc_bootNow < 0) {
    char text[16]; uint32_t total; int k, old = 0;
    rinc_bootNow = 0;
    if (rinc_fs) {
      if (rinc_readFile("/rinc/save/rinc/boot", text, sizeof text - 1, &total) || total >= sizeof text)
        old = !rinc_readFile("/rinc/boot", text, sizeof text - 1, &total) && total < sizeof text; /* (the old place's) */
      else old = -1;
      if (old) {
        text[total] = 0;
        for (k = 0; text[k] >= '0' && text[k] <= '9'; k++) rinc_bootNow = rinc_bootNow * 10 + text[k] - '0';
      }
      rinc_bootNow++;
      k = snprintf(text, sizeof text, "%d", rinc_bootNow);
      (void)rinc_fs->mkdir("/rinc/save/rinc"); /* (there already, mostly) */
      if (rinc_fs->open("/rinc/save/rinc/boot", 1) || rinc_fs->write(text, k) != k || rinc_fs->close()) rinc_bootNow = 0;
      else if (old > 0) (void)rinc_fs->remove("/rinc/boot"); /* (carried over: the old one goes) */
    }
  }
  a[0].i = rinc_bootNow;
}
/* Rio inside an app (docs/spec/rio.md): one session at a time, a REPL in memory the app hands over.
   rioStart(mem, tables, app?) -> Int: a fresh one, its code and data in mem and its compiler's tables in
   tables, its paths from app's folder (0, or -1); rioEval(text) -> Int: compile and run a piece (0 done, 1 unfinished: it needs more,
   -1 an error); rioFrame() -> Int: its update then draw (0, 1 if it has neither, -1 an error);
   rioType(key): a key for its pc.key(); rioError(out) -> Int and rioLog(out) -> Int: the last error, and
   what it has logged since (taken), as text; rioIndent(text) -> Int: the indent steps an unfinished
   input's next line takes. The session has pc too, but not a session of its own */
static char rinc_nestLog[2048]; static int rinc_nestLogLen;
static void rinc_nestLogLine(void *ud, const char *s, int n) {
  (void)ud;
  if (n > (int)sizeof rinc_nestLog - 1 - rinc_nestLogLen) n = (int)sizeof rinc_nestLog - 1 - rinc_nestLogLen; /* (full: the rest is lost) */
  if (n < 0) return;
  memcpy(rinc_nestLog + rinc_nestLogLen, s, (size_t)n); rinc_nestLogLen += n;
  rinc_nestLog[rinc_nestLogLen++] = '\n';
}
#ifdef rio_NO_COMPILER /* (a vm that only runs images, as the web player's: no sessions, nothing to compile) */
static int rinc_noCompiler(void) { return -1; }
#define rio_replBegin(vm, scratch, size, lim) rinc_noCompiler()
#define rio_replEval(vm, src, len) rinc_noCompiler()
#define rio_replIndent(src, len) 0
#define rio_compile(vm, src, len) rinc_noCompiler()
#endif
/* the console's session: its compiler's tables, from the room it gave (a REPL has no slot map, so the
   tables can take that share: Rio's sizes for 9/8 of the room, up to 40 KB of it; past that, the room is
   the string pool's, for an app loaded whole: its strings and line table, as chord's need), with more
   fields, types and params than Rio's shares: pc alone fills Rio's (129 fields of 130), so a struct typed
   in had no room; and a field for each symbol left room for 3 (pc's enums take most), lost to the
   compiler's header growing 32 bytes, so 64 more (768 bytes of the string pool's) */
static const rio_Limits *rinc_nestLimits(uint32_t size) {
#ifdef rio_NO_COMPILER
  (void)size;
  return 0;
#else
  static rio_Limits lim;
  lim = rio_limitsFor((size < 40960 ? size : 40960) / 8 * 9);
  lim.fields = lim.symbols + 64;
  lim.types = lim.symbols / 2;
  lim.params = lim.symbols * 3 / 2;
  lim.code = 0; /* (the code's room: Rio's for the session's memory, not for the tables' room) */
  return &lim;
#endif
}
static int rinc_loader(void *ud, const char *path, int kind, rio_Source *out); /* (pc.rio: below) */
static int rinc_nestEval(const char *s, uint32_t n); /* (below, with the loader) */
static void rinc_hostRioStart(rio_Vm *v, rio_Val *a) {
  uint8_t *mem = (uint8_t *)rio_sliceBytes(v, a), *tables = (uint8_t *)rio_sliceBytes(v, a + 2);
  a[0].i = -1;
  rinc_nestApp[0] = 0;
  if (v != &rinc_nest && a[5].u && !rinc_argRef(v, a + 4, rinc_nestApp)) { rinc_nestApp[0] = 0; return; } /* (app: its folder the session's) */
  rinc_nestOn = rinc_nestLogLen = 0; rinc_nestTried = 1;
  memset(&rinc_nestTyped, 0, sizeof rinc_nestTyped);
  if (v == &rinc_nest || !mem || !tables || rio_init(&rinc_nest, mem, a[1].u, 0, 0)) return;
  rio_setLog(&rinc_nest, rinc_nestLogLine, 0);
  rio_setLoader(&rinc_nest, rinc_loader, 0); /* (pc as in an app: its types too) */
#ifndef rio_NO_COMPILER
  rio_setSourceWindow(&rinc_nest, 1024); /* (its app's files, and the library, read a part at a time) */
#endif
  if (rinc_hostProcs(&rinc_nest) || rio_autoImport(&rinc_nest, "pc") || rio_replBegin(&rinc_nest, tables, a[3].u, rinc_nestLimits(a[3].u))) return;
  rinc_nestOn = 1; a[0].i = 0;
}
static void rinc_hostRioEval(rio_Vm *v, rio_Val *a) {
  const char *s = (const char *)rio_sliceBytes(v, a);
  a[0].i = v != &rinc_nest && rinc_nestOn && s ? rinc_nestEval(s, a[1].u) : -1;
}
static void rinc_hostRioFrame(rio_Vm *v, rio_Val *a) { a[0].i = v != &rinc_nest && rinc_nestOn ? rinc_frame(&rinc_nest) : -1; }
static void rinc_hostRioType(rio_Vm *v, rio_Val *a) { if (v != &rinc_nest && a[0].i > 0 && a[0].i < (rinc_Key_command << 1)) rinc_queue(&rinc_nestTyped, a[0].i); }
static void rinc_hostRioError(rio_Vm *v, rio_Val *a) {
  const char *e = rinc_nestOn || rinc_nestTried ? rio_error(&rinc_nest) : "no session (pc.rioStart starts one)";
  a[0].i = v == &rinc_nest ? 0 : rinc_addOut(v, a, e, (int)strlen(e));
}
static void rinc_hostRioLog(rio_Vm *v, rio_Val *a) {
  rinc_Out o; int n = v == &rinc_nest || !rinc_into(v, a, &o) ? 0 : rinc_nestLogLen < (int)o.room ? rinc_nestLogLen : (int)o.room;
  memcpy(o.end, rinc_nestLog, (size_t)n); if (n) rinc_outAdd(v, &o, (uint32_t)n);
  memmove(rinc_nestLog, rinc_nestLog + n, (size_t)(rinc_nestLogLen - n)); rinc_nestLogLen -= n;
  a[0].i = n;
}
static void rinc_hostRioIndent(rio_Vm *v, rio_Val *a) { const char *s = (const char *)rio_sliceBytes(v, a); a[0].i = s ? rio_replIndent(s, a[1].u) : 0; }
/* a player's index, from pc's player (0 to 3; left out, 0): -1 for none */
static int rinc_playerAt(int32_t player) { return player >= 0 && player < rinc_PLAYERS ? player : -1; }
static uint16_t rinc_playerHeld(int p) { return p == 0 ? (uint16_t)(rinc_buttons & ~rinc_startButtons) : (uint16_t)(rinc_playerButtons[p] & ~rinc_startOthers[p]); }
static const int16_t *rinc_playerSticks(int p) { return p == 0 ? rinc_axes : rinc_playerAxes[p]; }
static void rinc_buttonsTell(rio_Vm *v, int b); /* (below, with the notices) */
static void rinc_hostBtn(rio_Vm *v, rio_Val *a) { int p = rinc_playerAt(a[1].i); rinc_buttonsTell(v, a[0].i); a[0].i = a[0].u < 16 && p >= 0 && !rinc_cmdSettle ? rinc_playerHeld(p) >> a[0].i & 1 : 0; }
/* btnp(b) -> Int: 1 when button b was pressed this frame, and again while it's held, as PICO-8's: after
   15 frames, each 4th (rinc_heldFor: frames each has been held, counted as each frame starts) */
static uint16_t rinc_heldFor[rinc_PLAYERS][16];
static void rinc_hostBtnp(rio_Vm *v, rio_Val *a) {
  int p = rinc_playerAt(a[1].i), h = a[0].u < 16 && p >= 0 && !rinc_cmdSettle && (rinc_playerHeld(p) >> a[0].i & 1) ? rinc_heldFor[p][a[0].i] : 0;
  rinc_buttonsTell(v, a[0].i);
  a[0].i = h == 1 || (h >= 16 && (h - 16) % 4 == 0);
}
static void rinc_hostShowCommands(rio_Vm *v, rio_Val *a) { (void)a; if (v != &rinc_nest) rinc_cmdAsk(rinc_typed.tail); } /* (all the app hasn't read came after its key for it) */
/* stick(i) -> Float: 0 the left stick's x, 1 its y, 2 and 3 the right one's; -1 to 1, + right and down,
   0 when it's near the middle (it gets there on its own only roughly). trigger(i) -> Float: 0 left, 1
   right; 0 to 1 */
#define rinc_DEAD 0.15f
static float rinc_stickOf(const int16_t *axes, int i) {
  float v = (float)axes[i] / 32767.0f, m = v < 0 ? -v : v;
  if (m < rinc_DEAD) return 0;
  m = (m - rinc_DEAD) / (1 - rinc_DEAD);
  return v < 0 ? -(m > 1 ? 1 : m) : (m > 1 ? 1 : m);
}
static float rinc_stickAt(int i) { return rinc_stickOf(rinc_axes, i); }
static void rinc_hostSticks(rio_Vm *v, rio_Val *a) { /* (-> pc.Sticks: where it goes in a[0], a[1]; the player after) */
  pc_Sticks s; int p = rinc_playerAt(a[2].i), i;
  memset(&s, 0, sizeof s);
  if (p >= 0) {
    for (i = 0; i < 2; i++) { s.left[i] = rinc_stickOf(rinc_playerSticks(p), i); s.right[i] = rinc_stickOf(rinc_playerSticks(p), 2 + i); }
    for (i = 0; i < 2; i++) s.triggers[i] = (float)rinc_playerSticks(p)[4 + i] / 32767.0f;
  }
  rio_putStruct(v, a, &s, sizeof s);
}
static void rinc_hostControllers(rio_Vm *v, rio_Val *a) { (void)v; a[0].i = rinc_padsOn; }
static double rinc_appEpoch; /* (pc.appTime's 0: the app's start, or its last reset) */
static void rinc_hostAppTime(rio_Vm *v, rio_Val *a) { /* (reset: from 0 again, after) */
  double now = rinc_clock();
  int reset = a[0].i;
  (void)v;
  a[0].f = (float)(now - rinc_appEpoch);
  if (reset) rinc_appEpoch = now;
#ifdef rio_METER
  if (rinc_meterOut) rinc_meterWrite("time");
#endif
}
/* pc.pressTime's ring: the latest 16 presses, newest first, each its time (microseconds on rinc_clock's
   clock, wrapping: only an age is taken from it), its button (bit 7: a frame has found it held) and its
   player (255: none). 96 bytes */
#define rinc_PRESSES 16
static uint32_t rinc_pressUs[rinc_PRESSES];
static uint8_t rinc_pressButton[rinc_PRESSES], rinc_pressPlayer[rinc_PRESSES];
static uint32_t rinc_usOf(double t) { return (uint32_t)(uint64_t)(t > 0 ? t * 1e6 : 0); }
static void rinc_pressesClear(void) { memset(rinc_pressPlayer, 255, sizeof rinc_pressPlayer); }
static void rinc_pressAdd(int b, int p, double t, int seen) {
  memmove(rinc_pressUs + 1, rinc_pressUs, (rinc_PRESSES - 1) * sizeof rinc_pressUs[0]);
  memmove(rinc_pressButton + 1, rinc_pressButton, rinc_PRESSES - 1); memmove(rinc_pressPlayer + 1, rinc_pressPlayer, rinc_PRESSES - 1);
  rinc_pressUs[0] = rinc_usOf(t); rinc_pressButton[0] = (uint8_t)(b | (seen ? 128 : 0)); rinc_pressPlayer[0] = (uint8_t)p;
}
static int rinc_pressFind(int b, int p) { /* (its latest: -1, none) */
  int k;
  for (k = 0; k < rinc_PRESSES; k++) if (rinc_pressPlayer[k] == p && (rinc_pressButton[k] & 127) == b) return k;
  return -1;
}
void rinc_pressAt(int b, int p, double when) { /* (Back, the command list's, is never an app's) */
  double now = rinc_time ? rinc_time() : when;
  if (b < 0 || b >= 13 || p < 0 || p >= rinc_PLAYERS || rinc_systemHeld() || rinc_cmdOn) return;
  rinc_pressAdd(b, p, rinc_clock() - (now > when ? now - when : 0), 0); /* (put on the app's clock: board speed's too) */
}
void rinc_pressesAt(unsigned was, unsigned now, int p, double when) {
  int b;
  for (b = 0; b < 13; b++) if ((now & ~was) >> b & 1) rinc_pressAt(b, p, when);
}
/* as a frame finds button b newly held: the press stamped as it came, or (none: a stick pushed over, a
   key typed over serial, a press no platform stamps) now */
static void rinc_pressSeen(int b, int p, double now) {
  int k = rinc_pressFind(b, p);
  if (k >= 0 && !(rinc_pressButton[k] & 128)) rinc_pressButton[k] |= 128;
  else rinc_pressAdd(b, p, now, 1);
}
/* pressTime(b, player) -> Float: the app time of b's latest press in the ring, or -1 (none; or before the
   app's time 0) */
static void rinc_hostPressTime(rio_Vm *v, rio_Val *a) {
  int p = rinc_playerAt(a[1].i), k = a[0].u < 16 && p >= 0 ? rinc_pressFind(a[0].i, p) : -1;
  double now = rinc_clock(), t; uint32_t age;
  (void)v;
  if (k < 0) { a[0].f = -1; return; }
  age = rinc_usOf(now) - rinc_pressUs[k];
  if (age > 0x80000000u) age = 0; /* (a moment after now, rounded: now) */
  t = now - rinc_appEpoch - age / 1e6;
  a[0].f = t < 0 ? -1.0f : (float)t;
}
/* fromHex(out, text): bytes from hex digits (pairs; anything else between them, such as spaces and
   line breaks, is skipped) added to out, until it's full. Returns how many. For binary data typed into an
   app: sound, pictures */
static int rinc_hexDigit(int c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
static void rinc_hostFromhex(rio_Vm *v, rio_Val *a) {
  rinc_Out o; uint8_t *out = rinc_into(v, a, &o); const char *t = (const char *)rio_sliceBytes(v, a + 3);
  uint32_t cap = o.room, n = a[4].u, i, k = 0; int hi = -1;
  for (i = 0; out && t && i < n && k < cap; i++) {
    int d = rinc_hexDigit(t[i]);
    if (d < 0) continue;
    if (hi < 0) hi = d; else { out[k++] = (uint8_t)(hi << 4 | d); hi = -1; }
  }
  if (k) rinc_outAdd(v, &o, k);
  a[0].u = k;
}
/* moduleSource(name, out): a built-in module's source (pc's, core's, or one this Rinc adds: the desktop's,
   desktop), added to out, as much as fits, and its whole length (-1: none here, so an app can ask whether
   this Rinc has one) */
static void rinc_hostModulesource(rio_Vm *v, rio_Val *a) {
  const char *name = (const char *)rio_sliceBytes(v, a), *s = 0;
  uint32_t n = 0;
  if (name && a[1].u == 2 && !memcmp(name, "pc", 2)) s = pc_SOURCE, n = sizeof pc_SOURCE - 1;
  if (name && a[1].u == 4 && !memcmp(name, "core", 4)) s = core_SOURCE, n = sizeof core_SOURCE - 1;
#ifndef rio_NO_COMPILER
  for (int i = 0; name && !s && i < v->sourceCount; i++) /* (one the platform added: rinc_platformProcs) */
    if (strlen(v->sources[i].name) == a[1].u && !memcmp(name, v->sources[i].name, a[1].u) && strcmp(v->sources[i].name, "pc")) s = v->sources[i].src, n = v->sources[i].len;
#endif
  a[0].i = s ? rinc_addOut(v, a + 2, s, (int)n) : -1;
}
/* formatRio(out, code): rio_format's (rio fmt's), added to out (nothing, unless it all fits); -2 (left as
   it is) in a build without the compiler, which has no rio_format */
static void rinc_hostFormatrio(rio_Vm *v, rio_Val *a) {
#ifdef rio_NO_COMPILER
  (void)v;
  a[0].i = -2;
#else
  rinc_Out o; const char *code = (const char *)rio_sliceBytes(v, a + 3);
  a[0].i = rinc_into(v, a, &o) && o.room ? rio_format(code ? code : "", code ? a[4].u : 0, (char *)o.end, o.room) : -1;
  if (a[0].i > 0) rinc_outAdd(v, &o, (uint32_t)a[0].i);
#endif
}

int rinc_game, rinc_showLog;
/* what an app logs, and what Rinc says about it: to the platform, and on the screen while rinc_showLog */
/* each app's log: what it logs, and what Rinc says about it, kept in its cache space as log, the newest
   rinc_LOG bytes (whole lines). Held here as it comes, and written at most a second apart while it does
   (rinc_logTick, each frame), and when the app stops or another starts (rinc_logStart): the log app shows
   it (Sys+O) */
#define rinc_LOG 3072
static char rinc_log[rinc_LOG], rinc_logApp[40];
static int rinc_logLen, rinc_logDirty;
static double rinc_logAt;
static void rinc_readerDrop(void); /* (below: a source file being read, let go of, as storage has one file open at a time) */
/* a line logged again and again (an app logging each frame, in a loop) is kept once and counted, so it
   doesn't push all else out of it: its count kept when another line comes, or the app stops
   (rinc_logRepeats), and in the log's file meanwhile. Printed (rinc_put) each time all the same */
static char rinc_logLast[120];
static int rinc_logLastLen = -1, rinc_logMore;
static int rinc_logRepeatsText(char *out, int size) { return rinc_logMore ? snprintf(out, (size_t)size, "(the line above, %d time%s more)", rinc_logMore, rinc_logMore == 1 ? "" : "s") : 0; }
static void rinc_logFlush(void) {
  char path[64], more[48]; int n = rinc_logRepeatsText(more, sizeof more);
  if (!rinc_logDirty || !rinc_logApp[0] || !rinc_fs || snprintf(path, sizeof path, "/rinc/cache/%s/log", rinc_logApp) >= (int)sizeof path) return;
  rinc_logDirty = 0;
  rinc_readerDrop();
  if (rinc_fs->open(path, 1)) return;
  rinc_fs->write(rinc_log, rinc_logLen);
  if (n) { more[n++] = '\n'; rinc_fs->write(more, n); } /* (counted so far: in the file, not yet the log) */
  rinc_fs->close();
}
static void rinc_logAdd(const char *s, int n) {
  int i;
  if (!rinc_logApp[0]) return;
  for (i = 0; i < n; i++) {
    if (s[i] == '\r') continue;
    if (rinc_logLen == rinc_LOG) { /* (full: the oldest quarter goes, to a line's end) */
      int cut = rinc_LOG / 4;
      while (cut < rinc_LOG && rinc_log[cut - 1] != '\n') cut++;
      memmove(rinc_log, rinc_log + cut, (size_t)(rinc_LOG - cut));
      rinc_logLen -= cut;
    }
    rinc_log[rinc_logLen++] = s[i];
  }
  rinc_logDirty = 1;
}
void rinc_logSave(void) { rinc_logFlush(); }
static void rinc_logTick(void) {
  double t = rinc_time ? rinc_time() : 0;
  if (rinc_logDirty && t - rinc_logAt >= 1) { rinc_logFlush(); rinc_logAt = t; }
}
static void rinc_logRepeats(void);
static void rinc_logStart(const char *app) { /* (the last app's written; this one's read back, then a line saying it's started) */
  char path[64]; uint32_t total = 0;
  rinc_logRepeats();
  rinc_logLastLen = -1;
  rinc_logFlush();
  snprintf(rinc_logApp, sizeof rinc_logApp, "%s", app);
  rinc_logLen = 0;
  if (snprintf(path, sizeof path, "/rinc/cache/%s/log", app) < (int)sizeof path && !rinc_readFile(path, rinc_log, rinc_LOG, &total))
    rinc_logLen = total < rinc_LOG ? (int)total : rinc_LOG;
  rinc_logAdd("-- started\n", 11);
}
static char rinc_outEnded = 1; /* (what's put so far ends a line: rinc_back ends it, if not) */
static void rinc_out(const char *s, int n) { rinc_put(s, n); if (rinc_showLog) rinc_consolePut(s, n); rinc_logAdd(s, n); if (n > 0) rinc_outEnded = s[n - 1] == '\n'; }
void rinc_say(const char *s) { rinc_out(s, (int)strlen(s)); }
void rinc_noHome(char *out, int size, const char *how) { /* (wrapped between words, for the screen's width) */
  char text[400]; const char *s = text; int n = 0, col = 0;
  snprintf(text, sizeof text, "No apps here yet: no home app (/rinc/apps/%s).\n\n%s\n\n", rinc_appFor("home"), how);
  while (*s && n < size - 3) {
    int word = 0;
    if (*s == '\n') { out[n++] = '\r'; out[n++] = '\n'; col = 0; s++; continue; }
    while (s[word] && s[word] != ' ' && s[word] != '\n') word++;
    if (col && col + word > rinc_W / 6 - 1) { out[n++] = '\r'; out[n++] = '\n'; col = 0; }
    for (; word && n < size - 3; word--, col++) out[n++] = *s++;
    if (*s == ' ') { if (col) { out[n++] = ' '; col++; } s++; }
  }
  out[n] = 0;
}
int rinc_hasHome(void) { return rinc_readApp(rinc_appFor("home"), 0, 0) != -1 || rinc_bundled(rinc_appFor("home")); }
void rinc_noHomeShow(void (*put)(const char *s, int n), const char *how) {
  char text[600];
  rinc_game = 0; rinc_showLog = 1; rinc_put = put;
  rinc_initPalette(); /* (with no app started yet, it's all black) */
  rinc_themeLoad();
  rinc_consoleClear(rinc_themeColor(0));
  rinc_noHome(text, sizeof text, how);
  rinc_say(text);
}
static void rinc_logRepeats(void) { /* (a line's repeats, counted: kept in the log, and the count started again) */
  char more[48]; int n = rinc_logRepeatsText(more, sizeof more);
  rinc_logMore = 0;
  if (n) { more[n++] = '\n'; rinc_logAdd(more, n); }
}
static void rinc_logLine(void *ud, const char *s, int n) { /* (printed each time, as logged; kept in the log once, counted) */
  (void)ud;
  rinc_put(s, n); rinc_put("\r\n", 2); rinc_outEnded = 1;
  if (rinc_showLog) { rinc_consolePut(s, n); rinc_consolePut("\r\n", 2); }
  if (n == rinc_logLastLen && !memcmp(s, rinc_logLast, (size_t)n)) { rinc_logMore++; rinc_logDirty = 1; return; }
  rinc_logRepeats();
  rinc_logLastLen = n <= (int)sizeof rinc_logLast ? n : -1; /* (a longer line isn't counted) */
  if (rinc_logLastLen >= 0) memcpy(rinc_logLast, s, (size_t)n);
  rinc_logAdd(s, n); rinc_logAdd("\n", 1);
}
/* the way home: on the screen (it's for whoever's looking at it), not in what's printed */
static void rinc_back(void) { /* (stopped: what it said ended as a line, where it's put and logged too: a web page's console has
                                  only whole lines, and an error said last, unended, never reached it) */
  static const char s[] = "\r\n(Sys+Esc: back home)\r\n";
  if (!rinc_outEnded && rinc_put) { rinc_put("\n", 1); rinc_logAdd("\n", 1); rinc_logFlush(); rinc_outEnded = 1; }
  if (rinc_showLog) rinc_consolePut(s, (int)sizeof s - 1);
}

/* the modules and files Rinc has for apps (docs/spec/apps.md#more-files): (pc is pc.rio, registered with
   the host procs: rinc_hostProcs) an app's own files, in its folder, for include "parts/a.rio"
   and import .shapes; and the library's, /rinc/lib, for import tween. The bundle's first (apps/<app>/...,
   lib/...), else storage's. Those from storage (and the host's) are read a part at a time, as the
   compiler wants them, and each from storage is noted, for the app's cached image */
static char rinc_loadApp[rinc_REF]; /* (the app compiling: its folder) */
static int rinc_srcOn; /* (compiling an app: its other files can be read) */
#define rinc_SRC_FILES 32
/* a file read a part at a time: from storage (one file open at a time: this one, opened again whenever
   another was), or the host's (host: path in rinc_hostFolder); hashed as it's read, in order, for the
   cached image (to its end: ended). Its path in a pool the compile's files share (path: where; 0, none),
   so many files take little room: as many as rinc_SRC_FILES, or as the pool holds */
typedef struct { uint16_t path; uint8_t host, ended; uint32_t hashed; uint64_t x; } rinc_Reader;
static rinc_Reader rinc_srcFiles[rinc_SRC_FILES + 1], *rinc_readerOpen; /* (the last: the main file) */
static char rinc_srcPaths[1400]; static int rinc_srcPathsUsed = 1; /* (0: the empty path) */
static const char *rinc_srcPath(const rinc_Reader *r) { return rinc_srcPaths + r->path; }
static const char *rinc_hostRel(const char *p) { /* (a host app's file, as named, apps/<app>/x: x, in its folder; its main file's as it is) */
  const char *slash = strncmp(p, "apps/", 5) ? 0 : strchr(p + 5, '/');
  return slash ? slash + 1 : p;
}
static void rinc_srcReset(void) { rinc_srcPathsUsed = 1; rinc_srcPaths[0] = 0; } /* (a compile's start: the pool empty) */
static void rinc_readerDrop(void) { if (rinc_readerOpen) { rinc_fs->close(); rinc_readerOpen = 0; } } /* (it opens again where it was, as it's next read) */
static int rinc_srcCount, rinc_srcLost; /* (lost: more than were noted) */
static double rinc_readTook; /* (a start's: its source read, compiling; none in a Rinc that runs images only) */
#ifdef rio_NO_COMPILER
static int rinc_loader(void *ud, const char *path, int kind, rio_Source *out) { (void)ud; (void)path; (void)kind; (void)out; return 1; } /* (images only) */
#else
int (*rinc_hostRead)(const char *path, char *buf, uint32_t at, uint32_t n);
char rinc_hostFolder[rinc_HOST_FOLDER];
static int rinc_readAtHere(void *ud, char *buf, uint32_t at, uint32_t n);
static int rinc_readAt(void *ud, char *buf, uint32_t at, uint32_t n) {
  double t = rinc_clock();
  int got = rinc_readAtHere(ud, buf, at, n);
  rinc_readTook += rinc_clock() - t;
  return got;
}
static int rinc_readAtHere(void *ud, char *buf, uint32_t at, uint32_t n) {
  rinc_Reader *r = (rinc_Reader *)ud; int got = 0, k;
  if (r->host) {
    static char full[640]; /* (static, as are the loader's: off the stack, small on a board, which an app's check also loads from: pc.checkRio) */
    snprintf(full, sizeof full, "%s/%s", rinc_hostFolder, rinc_hostRel(rinc_srcPath(r)));
    if (!rinc_hostRead || (got = rinc_hostRead(full, buf, at, n)) < 0) return -1;
  } else {
    if (rinc_readerOpen != r) {
      rinc_readerOpen = 0;
      if (!rinc_fs || rinc_fs->open(rinc_srcPath(r), 0)) return -1;
      rinc_readerOpen = r;
    }
    if (rinc_fs->seek(at)) return -1;
    for (; (uint32_t)got < n; got += k) {
      if ((k = rinc_fs->read(buf + got, (int)(n - (uint32_t)got))) < 0) return -1;
      if (!k) break;
    }
  }
  if (at <= r->hashed && at + (uint32_t)got > r->hashed) { /* (what's new: hashed, FNV-1a, as rinc_hash) */
    uint32_t i;
    for (i = r->hashed - at; i < (uint32_t)got; i++) r->x = (r->x ^ (uint8_t)buf[i]) * 0x100000001b3ull;
    r->hashed = at + (uint32_t)got;
  }
  if (!got && at == r->hashed) r->ended = 1;
  return got;
}
/* a reader, set going on path (from storage, else host's): whether the file's there */
static int rinc_readerStart(rinc_Reader *r, const char *path, int host) {
  char probe; int n = (int)strlen(path), added = 0; uint16_t at = r->path;
  if (!at || at >= rinc_srcPathsUsed || strcmp(rinc_srcPaths + at, path)) { /* (its path in the pool: again, the same place, if it's still the pool's) */
    if (rinc_srcPathsUsed + n + 1 > (int)sizeof rinc_srcPaths) return 0;
    at = (uint16_t)rinc_srcPathsUsed;
    memcpy(rinc_srcPaths + at, path, (size_t)n + 1);
    rinc_srcPathsUsed += n + 1;
    added = 1;
  }
  memset(r, 0, sizeof *r);
  r->path = at;
  r->host = (uint8_t)host;
  r->x = 0xcbf29ce484222325ull;
  if (rinc_readAt(r, &probe, 0, 0) < 0) { /* (not there: its path's room given back, as a library's part looked for on the card first is, each of the compiler's passes) */
    if (added) rinc_srcPathsUsed = at;
    r->path = 0;
    return 0;
  }
  return 1;
}
/* a file from storage (or, host, the host's), read a part at a time: 0, or 1 if it isn't there, or 2 if
   there are too many */
static int rinc_loadFile(const char *path, rio_Source *out, int host) {
  rinc_Reader *r = &rinc_srcFiles[rinc_srcCount];
  int i;
  for (i = 0; i < rinc_srcCount; i++) /* (read before in this compile: Rio compiling again, with room for more, reads it again) */
    if (rinc_srcFiles[i].host == (uint8_t)host && !strcmp(rinc_srcPath(&rinc_srcFiles[i]), path)) {
      r = &rinc_srcFiles[i];
      if (!rinc_readerStart(r, path, host)) return 1;
      out->src = 0; out->len = 0; out->read = rinc_readAt; out->readData = r;
      out->name = host ? rinc_srcPath(r) : rinc_srcPath(r) + 6;
      return 0;
    }
  if (rinc_srcCount == rinc_SRC_FILES || rinc_srcPathsUsed + (int)strlen(path) + 1 > (int)sizeof rinc_srcPaths) return 2;
  r->path = 0;
  if (!rinc_readerStart(r, path, host)) return 1;
  rinc_srcCount++;
  out->src = 0; out->len = 0; out->read = rinc_readAt; out->readData = r;
  out->name = host ? rinc_srcPath(r) : rinc_srcPath(r) + 6;
  return 0;
}
int rinc_importsAppfiles;
static int rinc_loader(void *ud, const char *path, int kind, rio_Source *out) {
  static char base[64], bundleBase[64], tryPath[104], name[640]; const char *last; const rinc_File *f; int n = (int)strlen(rinc_loadApp), project, k, res;
  int host = !(kind & rio_LoadKind_package) && rinc_hostFolder[0]; /* (an app run from the host's files: its own, from there) */
  (void)ud;
  if ((kind & rio_LoadKind_package) && !strcmp(path, "appfiles")) rinc_importsAppfiles = 1;
  if (!rinc_srcOn || strstr(path, "..") || strlen(path) > 48) return 1;
  project = n > 1 && rinc_loadApp[n - 1] == rinc_PROJECT;
  if (kind & rio_LoadKind_package) { snprintf(base, sizeof base, "/rinc/lib/"); snprintf(bundleBase, sizeof bundleBase, "lib/"); }
  else if (host) { snprintf(base, sizeof base, "apps/%s/", rinc_loadApp); bundleBase[0] = 0; } /* (named as it would be installed: apps/<app>/parts/x.rio, so its tables, and its room, are the same as installed; read from the host's folder) */
  else if (n) {
    snprintf(base, sizeof base, "/rinc/%s/%.*s/", project ? "projects" : "apps", project ? n - 1 : n, rinc_loadApp);
    if (project) bundleBase[0] = 0; /* (a project's own files: storage's only) */
    else snprintf(bundleBase, sizeof bundleBase, "apps/%s/", rinc_loadApp);
  } else return 1;
  last = strrchr(path, '/') ? strrchr(path, '/') + 1 : path;
  for (k = 0; k < 2; k++) { /* (a file: that path; a module: path.rio, else its folder's own, path/<last>.rio) */
    if (kind & rio_LoadKind_file) { if (k) break; snprintf(tryPath, sizeof tryPath, "%s", path); }
    else if (!k) snprintf(tryPath, sizeof tryPath, "%s.rio", path);
    else snprintf(tryPath, sizeof tryPath, "%s/%s.rio", path, last);
    int j, builtIn = -1;
    snprintf(name, sizeof name, "%s%s", bundleBase, tryPath); /* (the bundle's first, as rinc_readFile's) */
    if (!host && *bundleBase && (f = rinc_bundleFile(name))) { out->src = f->data; out->len = f->len; out->isDir = k; out->name = f->path; return 0; }
    if (!host && (kind & rio_LoadKind_package)) for (j = 0; rinc_library[j].path; j++) if (!strcmp(rinc_library[j].path + 4, tryPath)) builtIn = j; /* (lib/...) */
    if (builtIn < 0 || !rinc_bundleCount) { /* (the library built in, with a bundle: before a card's, as the runner's own, made to go with it; without one, a card's first, newer, as tools/install.py --lib puts it) */
      snprintf(name, sizeof name, "%s%s", base, tryPath);
      if (!(res = rinc_loadFile(name, out, host))) { out->isDir = k; return 0; }
      if (res == 2) return 1; /* (too many files: as if it isn't there) */
    }
    if (builtIn >= 0) { out->src = rinc_library[builtIn].data; out->len = rinc_library[builtIn].len; out->isDir = k; out->name = rinc_library[builtIn].path; return 0; }
  }
  return 1;
}
#endif

static int rinc_measureOff; /* (an app compiled again, to run, its native procs not measured: rinc_compileSource) */
int rinc_start(rio_Vm *vm, void *mem, uint32_t memsize, void (*put)(const char *s, int n)) {
  rinc_put = put;
  rinc_drawReset(); /* (each app draws on all of its screen, till it clips or targets) */
  rinc_initPalette();
  rinc_themeLoad(); /* (each start: a change of theme shows in the next app) */
  rinc_turboLoad(); /* (and of turbo) */
  if (rio_init(vm, mem, memsize, 0, 0)) return -1; /* no code buffer: the code goes in mem too */
  if (rinc_nativeSetup && !rinc_measureOff && rinc_nativeSetup(vm)) return -1; /* (native procs as machine code, compiling or loading) */
  rinc_audioReset();
  rio_setLog(vm, rinc_logLine, 0);
  rio_setLoader(vm, rinc_loader, 0);
  if (rinc_hostProcs(vm) || rio_autoImport(vm, "pc")) return -1; /* (pc.cls and so on, everywhere) */
  if (!rinc_calling) memset(&rinc_typed, 0, sizeof rinc_typed); /* (typed ahead for an app called: its) */
  rinc_nestOn = rinc_nestTried = 0; /* (a session lives in an app's memory, which is starting over) */
  return 0;
}

static void rinc_noticeSay(const char *what, const char *name); /* (below) */
/* after a compile: each file of the card's library (/rinc/lib) it read that isn't Rinc's own of that
   name (built in: an older copy, or a changed one), said, in the log and on the screen; it's the one
   used (a card's own wins), so it's what to look at when an app that imports it goes wrong */
static void rinc_staleLib(void) {
  int i, j;
  for (i = 0; i < rinc_srcCount; i++) {
    rinc_Reader *r = &rinc_srcFiles[i];
    uint64_t own = 0xcbf29ce484222325ull, card = r->x; uint32_t k;
    if (r->host || strncmp(rinc_srcPath(r), "/rinc/lib/", 10)) continue;
    for (j = 0; rinc_library[j].path && strcmp(rinc_library[j].path, rinc_srcPath(r) + 6); j++) {}
    if (!rinc_library[j].path) continue; /* (none built in of that name: the card's own library) */
    for (k = 0; k < rinc_library[j].len; k++) own = (own ^ (uint8_t)rinc_library[j].data[k]) * 0x100000001b3ull;
    if (!r->ended) { /* (not read to its end: a compile that stopped in it) */
      static char chunk[128]; int got; /* (static: off the stack, small on a board) */
      card = 0xcbf29ce484222325ull;
      if (!rinc_fs || rinc_fs->open(rinc_srcPath(r), 0)) continue;
      while ((got = rinc_fs->read(chunk, sizeof chunk)) > 0)
        for (k = 0; k < (uint32_t)got; k++) card = (card ^ (uint8_t)chunk[k]) * 0x100000001b3ull;
      rinc_fs->close();
    }
    if (card != own) {
      static char said[160];
      int n = snprintf(said, sizeof said, "(the card's %s isn't Rinc's own: an older or changed copy, used instead)", rinc_shown(rinc_srcPath(r)));
      rinc_logLine(0, said, n < (int)sizeof said ? n : (int)sizeof said - 1);
      rinc_noticeSay("Card lib copy: ", rinc_srcPath(r) + 10); /* (15: a name of 32 fits) */
    }
  }
}
/* an app's source compiled (as rinc.h says): in memory (src), or read a part at a time from path (as are
   its other files) */
/* a stack of the board's own for what's deep (its main stack is 4 KB): compiling an app, a check
   (rinc_runCheck); 0 on a desktop, whose stack is big. And the most of it used yet (the board's, for the
   firmware console's frame) */
void (*rinc_onBigStack)(void (*fn)(void *), void *arg);
int rinc_bigStackMost, rinc_bigStackSize;
char rinc_crashText[200]; /* (the board's last crash: said by the firmware console's frame too, as the words at its start go before a terminal's there) */
static int rinc_compileSourceHere(rio_Vm *vm, const char *src, uint32_t len, const char *path, int host);
static struct { rio_Vm *vm; const char *src, *path; uint32_t len; int host, res; } rinc_compiling;
static void rinc_compileOnStack(void *arg) {
  (void)arg;
  rinc_compiling.res = rinc_compileSourceHere(rinc_compiling.vm, rinc_compiling.src, rinc_compiling.len, rinc_compiling.path, rinc_compiling.host);
}
/* an app compiled: on the board's stack for it, if there's one (an app's compile goes deep: the compiler,
   and under it the loader, the card's reader and its file system; Songs' passed the 4 KB) */
static int rinc_compileOnce(rio_Vm *vm, const char *src, uint32_t len, const char *path, int host) {
  if (!rinc_onBigStack) return rinc_compileSourceHere(vm, src, len, path, host);
  rinc_compiling.vm = vm; rinc_compiling.src = src; rinc_compiling.len = len; rinc_compiling.path = path; rinc_compiling.host = host;
  rinc_onBigStack(rinc_compileOnStack, 0);
  return rinc_compiling.res;
}
/* ... where there's no machine code, an app with native procs compiled as the board compiles it, their machine
   code measured (rinc_nativeSetup), its room said as the board's (its rio_Usage), then compiled again,
   without, to run here, in the same app space (vm->mem, as rinc_start set it) */
static int rinc_compileSource(rio_Vm *vm, const char *src, uint32_t len, const char *path, int host) {
  int res = rinc_compileOnce(vm, src, len, path, host);
#ifndef rio_NO_COMPILER
  if (!res && vm->measuring && !vm->ready) {
    rio_Usage *u = vm->usage, measured;
    uint8_t *mem = vm->mem; uint32_t size = vm->memSize;
    if (u) measured = *u;
    rinc_measureOff = 1;
    res = rinc_start(vm, mem, size, rinc_put);
    rinc_measureOff = 0;
    if (res) return -1;
    if (u) rio_trackUsage(vm, u);
    res = rinc_compileOnce(vm, src, len, path, host);
    if (u) *u = measured;
  }
#endif
  return res;
}
static int rinc_compileSourceHere(rio_Vm *vm, const char *src, uint32_t len, const char *path, int host) {
  int res = -1;
#ifdef rio_NO_COMPILER
  (void)vm; (void)src; (void)len; (void)path; (void)host;
#else
  rinc_Reader *top = &rinc_srcFiles[rinc_SRC_FILES]; /* (the main file) */
  rinc_srcCount = rinc_srcLost = 0;
  rinc_srcReset();
  rinc_srcOn = 1;
  rio_setSourceWindow(vm, 2048); /* (every app's compile alike: the window, whether its main file's read so or not) */
  if (!path) res = rio_compile(vm, src, len) ? -1 : 0;
  else {
    if (!rinc_readerStart(top, path, host)) top->path = 0, top->host = 0; /* (not there: Rio says it can't read it) */
    res = rio_compileStream(vm, rinc_readAt, top) ? -1 : 0;
  }
  rinc_srcOn = 0;
  if (rinc_readerOpen) { rinc_fs->close(); rinc_readerOpen = 0; }
  rinc_staleLib();
#endif
  return res;
}
int rinc_compile(rio_Vm *vm, void *space, uint32_t size, const char *src, uint32_t len) {
  (void)space; (void)size; /* (the app space: rinc_start's already) */
  return rinc_compileSource(vm, src, len, 0, 0);
}
/* a session's piece, compiled with its app's files there to read (its includes and imports: rinc_loader, in
   its app's folder, pc.rioStart's) and Rinc's library, as an app's compile has them */
static int rinc_nestEval(const char *s, uint32_t n) {
#ifdef rio_NO_COMPILER
  (void)s; (void)n;
  return -1;
#else
  char was[rinc_REF]; int res;
  memcpy(was, rinc_loadApp, sizeof was);
  snprintf(rinc_loadApp, sizeof rinc_loadApp, "%s", rinc_nestApp);
  rinc_srcCount = rinc_srcLost = 0;
  rinc_srcReset();
  rinc_srcOn = 1;
  res = rio_replEval(&rinc_nest, s, n);
  rinc_srcOn = 0;
  if (rinc_readerOpen) { rinc_fs->close(); rinc_readerOpen = 0; }
  memcpy(rinc_loadApp, was, sizeof was);
  return res;
#endif
}
int rinc_compileFile(rio_Vm *vm, void *space, uint32_t size, const char *path, int host) {
  (void)space; (void)size;
  if (host) { /* (the host's: its name as installed, its main file's (dev/maps.rio: maps), for its files' names: apps/maps/...) */
    const char *name = strrchr(path, '/') ? strrchr(path, '/') + 1 : path, *dot = strrchr(name, '.');
    int n = dot ? (int)(dot - name) : (int)strlen(name);
    snprintf(rinc_loadApp, sizeof rinc_loadApp, "%.*s", n < (int)sizeof rinc_loadApp - 1 ? n : (int)sizeof rinc_loadApp - 1, name);
  }
  return rinc_compileSource(vm, 0, 0, path, host);
}

/* An editor's completion (pc.checkRio, pc.completeRio): its app's main file checked (rio_check) in the
   session's vm, up to the file being edited, whose text (cut at the cursor's line) the editor gives;
   then the names that fit there. The tables stay in the app's memory (room), lent: hashed after the
   check, so a room the app has written over since is seen, and not read */
static int rinc_cplOn; static const uint8_t *rinc_checkRoom; static uint32_t rinc_checkSize, rinc_checkHash;
static const char *rinc_checkPath, *rinc_checkCode; static uint32_t rinc_checkLen;
static uint32_t rinc_roomHash(const uint8_t *p, uint32_t n) { uint32_t h = 2166136261u; while (n--) h = (h ^ *p++) * 16777619u; return h; }
#ifndef rio_NO_COMPILER
static int rinc_checkKept(void) { /* the check's tables, as it left them: the nest's compile still the check's (not a session's since), in the room it was lent, and the app hasn't written over it */
  const uint8_t *at = rinc_nest.compiler ? rinc_nest.compilerRoom : 0;
  return rinc_cplOn && at >= rinc_checkRoom && at < rinc_checkRoom + rinc_checkSize && rinc_roomHash(rinc_checkRoom, rinc_checkSize) == rinc_checkHash;
}
#endif
#ifndef rio_NO_COMPILER
/* references': does a file's text have the name in it at all? If not, nothing in it names it, so its procs'
   bodies are skipped, as a check for completion skips the other files' (far less of the room, and quicker:
   an app's libraries, say, and its files that don't use the name) */
static int rinc_names(const rio_Source *s, const struct rio_Refs *refs) {
  char buf[128]; /* (on the check's own big stack) */
  uint32_t at = 0, k;
  int n = refs ? refs->nameLen : 0, got, total, keep = 0, i;
  if (n <= 0 || n >= (int)sizeof buf / 2) return 1;
  if (s->src) {
    for (k = 0; k + (uint32_t)n <= s->len; k++) if (s->src[k] == refs->name[0] && !memcmp(s->src + k, refs->name, (size_t)n)) return 1;
    return 0;
  }
  if (!s->read) return 1;
  for (;;) { /* (read a part at a time: its last n - 1 bytes kept, for a name across two) */
    if ((got = s->read(s->readData, buf + keep, at, (uint32_t)(sizeof buf - (size_t)keep))) <= 0) return got < 0;
    at += (uint32_t)got;
    total = keep + got;
    for (i = 0; i + n <= total; i++) if (buf[i] == refs->name[0] && !memcmp(buf + i, refs->name, (size_t)n)) return 1;
    keep = total < n - 1 ? total : n - 1;
    memmove(buf, buf + total - keep, (size_t)keep);
  }
}
static int rinc_checkLoader(void *ud, const char *path, int kind, rio_Source *out) { /* (the file being edited: the editor's text) */
  int res = rinc_loader(ud, path, kind, out);
  const char *name = out->name;
  if (res || !name) return res;
  if (out->read == rinc_readAt) name = rinc_srcPath((rinc_Reader *)out->readData); /* (storage's: /rinc/apps/...) */
  if (!strcmp(name, rinc_checkPath) || (!strncmp(rinc_checkPath, "/rinc/", 6) && !strcmp(name, rinc_checkPath + 6))) {
    out->src = rinc_checkCode; out->len = rinc_checkLen; out->read = 0; out->readData = 0;
    out->endsCheck = !rinc_nest.refs; /* (cut at the cursor's line: the check ends with it; references': whole) */
  } else out->declsOnly = !rinc_nest.refs || !rinc_names(out, rinc_nest.refs); /* (the others: their declarations, for completion, not their procs' bodies; references': those that name it, whole) */
  return 0;
}
#endif
/* the check itself: main compiled, from storage, unless it's the file being edited (the editor's text). Deep:
   the compiler, and under it the loader, the SD card's reader and its file system, from inside an app's
   call, so the board runs it on a stack of its own (rinc_onBigStack) */
static struct { const char *main; uint8_t *room; uint32_t size; int result; } rinc_checking;
void (*rinc_inputPoll)(void);
uint8_t rinc_inputCount;
static uint8_t rinc_checkInputs; /* (rinc_inputCount as the check began) */
static int rinc_checkStop(rio_Vm *v) { (void)v; rinc_inputPoll(); return rinc_inputCount != rinc_checkInputs; }
static struct { char path[128], message[rio_ERROR_BUF_SIZE]; int line, col, len; } rinc_checkError; /* (the last check's) */
static void rinc_runCheck(void *arg) {
  (void)arg;
  rinc_checking.result = -1;
#ifndef rio_NO_COMPILER
  if (!strcmp(rinc_checking.main, rinc_checkPath))
    rinc_checking.result = rio_check(&rinc_nest, rinc_checkCode, rinc_checkLen, 0, 0, rinc_checking.room, rinc_checking.size);
  else {
    rinc_Reader *top = &rinc_srcFiles[rinc_SRC_FILES];
    if (!rinc_readerStart(top, rinc_checking.main, 0)) top->path = 0;
    rio_Source s;
    memset(&s, 0, sizeof s);
    s.read = rinc_readAt; s.readData = top;
    rio_checkMainDeclsOnly(&rinc_nest, !rinc_nest.refs || !rinc_names(&s, rinc_nest.refs)); /* (a part's being edited: main's declarations, as the other files', not its bodies; references': whole, if it names it) */
    rinc_checking.result = rio_check(&rinc_nest, 0, 0, rinc_readAt, top, rinc_checking.room, rinc_checking.size);
    rio_checkMainDeclsOnly(&rinc_nest, 0);
  }
#endif
}
/* a check of an app's main file (main, path: the file being edited, its text code, len bytes of it) in the
   room lent, with refs's references to find (0: none), a shareth of the room its constants': rio_check's
   result (-1: not even begun) */
static int rinc_checkBegun; /* (rinc_checkApp got as far as the check: the nest's tables, if any, are its) */
static int rinc_checkApp(rio_Vm *v, const rio_Val *a, const char *code, uint32_t len, uint8_t *room, uint32_t size, struct rio_Refs *refs, uint32_t share) {
  const char *main = (const char *)rio_sliceBytes(v, a), *path = (const char *)rio_sliceBytes(v, a + 2);
  uint32_t constRoom = (size / share < 4096 ? 4096 : size / share) & ~7u; /* (the compiler's room after it aligned, whatever room's size. The constants: ~1000 in 4 KB; a 20th of Edit's 104 KB, Paint's needing just over 4 KB, the rest the compiler's, Songs' needing all but 1 KB of it: studio/tests/checks.py) */
  static char mainPath[100], editPath[100]; /* (off the stack: see rinc_readAt) */
  char host;
  int r;
  rinc_cplOn = rinc_checkBegun = 0;
  if (v == &rinc_nest || !main || !path || !room || a[1].u >= sizeof mainPath || a[3].u >= sizeof editPath || size < constRoom + 4096) return -1;
#ifdef rio_NO_COMPILER
  (void)code; (void)len; (void)refs; (void)host; (void)r;
  return -1;
#else
  { char in[100]; /* (as storage has them) */
    memcpy(in, main, a[1].u); in[a[1].u] = 0; rinc_stored(in, mainPath, sizeof mainPath);
    memcpy(in, path, a[3].u); in[a[3].u] = 0; rinc_stored(in, editPath, sizeof editPath); }
  rinc_nestOn = 0; rinc_nestTried = 1; /* (the session's vm: a session there is over) */
  if (rio_init(&rinc_nest, room, constRoom, 0, 0)) return -1;
  rio_setLoader(&rinc_nest, rinc_checkLoader, 0);
  if (rinc_hostProcs(&rinc_nest) || rio_autoImport(&rinc_nest, "pc")) return -1;
  rinc_checkBegun = 1;
  rinc_checkInputs = rinc_inputCount; /* (input since the frame's own, polled: it stops the check, the app's next) */
  rio_setCheckStop(&rinc_nest, rinc_inputPoll ? rinc_checkStop : 0);
  rio_setReferences(&rinc_nest, refs);
  rinc_checkPath = editPath; rinc_checkCode = code ? code : ""; rinc_checkLen = code ? len : 0;
  { /* (its app: the folder its own files come from, /rinc/apps/name/... or /rinc/projects/name/..., as name+) */
    const char *p = mainPath, *e; int project = !strncmp(p, "/rinc/projects/", 15);
    rinc_loadApp[0] = 0;
    if (project || !strncmp(p, "/rinc/apps/", 11)) {
      p += project ? 15 : 11;
      if ((e = strchr(p, '/')) && e - p < (int)sizeof rinc_loadApp - 1) snprintf(rinc_loadApp, sizeof rinc_loadApp, "%.*s%s", (int)(e - p), p, project ? "+" : "");
    }
  }
  rinc_srcCount = rinc_srcLost = 0;
  rinc_srcReset();
  rinc_srcOn = 1;
  host = rinc_hostFolder[0];
  rinc_hostFolder[0] = 0; /* (storage's files, even for an app run from the host's) */
  rio_setSourceWindow(&rinc_nest, 2048);
  rinc_checking.main = mainPath; rinc_checking.room = room + constRoom; rinc_checking.size = size - constRoom;
  if (rinc_onBigStack) rinc_onBigStack(rinc_runCheck, 0); /* (the board's: a stack of its own) */
  else rinc_runCheck(0);
  rio_setReferences(&rinc_nest, 0);
  r = rinc_checking.result;
  if (r != rio_CHECK_STOPPED) { /* (its error, kept for pc.appError's check: in which file, /rinc/... or main's own; a
                                   check stopped keeps the last one's) */
    rio_Error e = rio_errorInfo(&rinc_nest);
    rinc_checkError.line = r < 0 && e.kind == rio_ErrorKind_compile ? e.line : 0;
    rinc_checkError.col = e.col; rinc_checkError.len = e.len;
    if (!e.file) snprintf(rinc_checkError.path, sizeof rinc_checkError.path, "%s", mainPath);
    else snprintf(rinc_checkError.path, sizeof rinc_checkError.path, "%s%s", e.file[0] == '/' ? "" : "/rinc/", e.file);
    snprintf(rinc_checkError.message, sizeof rinc_checkError.message, "%s", e.msg ? e.msg : "");
  }
  rinc_srcOn = 0;
  rinc_hostFolder[0] = host;
  if (rinc_readerOpen) { rinc_fs->close(); rinc_readerOpen = 0; }
  rinc_checkPath = rinc_checkCode = 0;
  return r;
#endif
}
static void rinc_hostCheckrio(rio_Vm *v, rio_Val *a) {
  uint8_t *room = (uint8_t *)rio_sliceBytes(v, a + 6);
  a[0].i = rinc_checkApp(v, a, (const char *)rio_sliceBytes(v, a + 4), a[5].u, room, a[7].u, 0, 20);
#ifndef rio_NO_COMPILER
  if (!rinc_nest.compiler || v == &rinc_nest) return;
  rinc_cplOn = 1; rinc_checkRoom = room; rinc_checkSize = a[7].u; rinc_checkHash = rinc_roomHash(room, a[7].u);
#endif
}
/* appError(path, message, check) -> pc.AppError: the last check's error (line 0: none), its file and what it
   says, added to path and message */
static void rinc_hostCheckerror(rio_Vm *v, rio_Val *a) {
  pc_AppError r;
  memset(&r, 0, sizeof r);
  if (rinc_checkError.line > 0) {
    r.line = rinc_checkError.line; r.col = rinc_checkError.col; r.len = rinc_checkError.len;
    rinc_addOut(v, a + 2, rinc_shown(rinc_checkError.path), (int)strlen(rinc_shown(rinc_checkError.path)));
    rinc_addOut(v, a + 5, rinc_checkError.message, (int)strlen(rinc_checkError.message));
  }
  rio_putStruct(v, a, &r, sizeof r);
}
typedef struct { char *out; uint32_t cap, n; } rinc_Offers;
static void rinc_offer(void *ud, const char *name, int nameLen, int kind, const char *detail, int detailLen) {
  rinc_Offers *o = (rinc_Offers *)ud;
  if (o->n + (uint32_t)nameLen + (uint32_t)detailLen + 4 > o->cap) return;
  memcpy(o->out + o->n, name, (size_t)nameLen); o->n += (uint32_t)nameLen;
  o->out[o->n++] = '\t'; o->out[o->n++] = "kvctpmfMe"[kind < 9 ? kind : 0]; o->out[o->n++] = '\t';
  memcpy(o->out + o->n, detail, (size_t)detailLen); o->n += (uint32_t)detailLen;
  o->out[o->n++] = '\n';
}
static void rinc_hostCompleterio(rio_Vm *v, rio_Val *a) {
  const char *line = (const char *)rio_sliceBytes(v, a);
  rinc_Offers o; rinc_Out into;
  o.out = (char *)rinc_into(v, a + 2, &into); o.cap = into.room; o.n = 0;
  a[0].i = 0;
  if (v == &rinc_nest || !o.out) return;
#ifdef rio_NO_COMPILER
  (void)line;
#else
  rio_complete(rinc_checkKept() ? &rinc_nest : 0, line ? line : "", line ? a[1].u : 0, rinc_offer, &o); /* (or just the words, and the line's own names) */
#endif
  rinc_outAdd(v, &into, o.n);
  a[0].i = (int32_t)o.n;
}

#ifndef rio_NO_COMPILER
/* a file a check read, as an app names it, into where: pc.rio's, its /sys/pc part (line, and at if not 0, made
   that part's); storage's, the bundle's and the built-in library's, at theirs. Its length (0: the main file) */
static int rinc_appFile(const char *file, int *line, uint32_t *at, char *where, size_t size) {
  where[0] = 0;
  if (file && !strcmp(file, "pc.rio")) {
    int k = rinc_pcParts() - 1, from = 1; uint32_t i;
    if (k < 0) return 0;
    for (; k >= 0; k--) {
      for (from = 1, i = 0; i < rinc_pcAt[k]; i++) from += rinc_pcText[i] == '\n';
      if (from <= *line) break;
    }
    if (k < 0) { k = rinc_PC_PARTS; from = 1; } /* (before the parts: pc.rio's opening words) */
    snprintf(where, size, "/%s", rinc_pcPath(k));
    *line -= from - 1;
    if (at && k < rinc_PC_PARTS) *at -= rinc_pcAt[k];
  } else if (file)
    snprintf(where, size, "%s%s", file[0] == '/' ? "" : !strncmp(file, "lib/", 4) || !strncmp(file, "apps/", 5) || !strncmp(file, "projects/", 9) ? "/" : "/lib/", file);
  return (int)strlen(where);
}
#endif

/* referencesRio(main, path, code, from, at, room, files, out) -> Int: where the name ending at at (in code,
   the file being edited, path) is declared, in main's app, and every place it's named: what it is, from a
   check cut after its line, or else at its start (rio_refsTarget: the text it looks up from from, as
   completion's line), its file files' first line (the main file: main; pc's, its /sys/pc part). out empty:
   its line there. Else the places, from a check of all the app's files (code whole, the others from
   storage), each in out (as many as fit, the first, in order) as file * 8388608 + where in it * 8 + how
   (rio_Ref_*: 0 a use, 1 the declaration, 2 a module named as its file, 3 to 7 a value standing for a
   field: what's put in where); file: its line in files, each added once, as an app names it. How many
   places (even past out), or -1 (an error in the app: appError's check says), -2 (stopped: input came),
   -3 (not a name this app declares) */
#ifndef rio_NO_COMPILER
typedef struct { rio_Vm *v; const rio_Val *files, *main; int32_t *out; uint32_t cap, count; } rinc_Places;
static int rinc_placeFile(rinc_Places *p, const char *file, int *line, uint32_t *at) { /* (its line in files: added if it's not there) */
  char where[112]; rinc_Out o; const char *start, *q, *e; int n, k = 0;
  if (!(n = rinc_appFile(file, line, at, where, sizeof where))) { /* (the main file) */
    const char *m = (const char *)rio_sliceBytes(p->v, p->main);
    n = m && p->main[1].u < sizeof where ? (int)p->main[1].u : 0;
    if (n) memcpy(where, m, (size_t)n);
  }
  if (!n || !rinc_into(p->v, p->files, &o)) return -1;
  start = (const char *)o.end - (p->files[2].u - o.room);
  for (q = start; q < (const char *)o.end; q = e + 1, k++) {
    for (e = q; e < (const char *)o.end && *e != '\n'; e++) {}
    if (e - q == n && !memcmp(q, where, (size_t)n)) return k;
  }
  if (o.room < (uint32_t)n + 1) return -1;
  memcpy(o.end, where, (size_t)n); o.end[n] = '\n';
  rinc_outAdd(p->v, &o, (uint32_t)n + 1);
  return k;
}
static void rinc_place(void *ud, int index, const char *file, uint32_t at, int line, int col, int len, int how) {
  rinc_Places *p = (rinc_Places *)ud; int k; uint32_t i, n; int32_t v;
  (void)col; (void)len;
  if (index == 0) p->count = 0; /* (the program read again, its tables grown: the places again) */
  p->count++;
  if ((k = rinc_placeFile(p, file, &line, &at)) < 0 || k > 255 || at >= 1u << 20) return;
  v = (int32_t)((uint32_t)k << 23 | at << 3 | (uint32_t)how);
  n = p->count - 1 < p->cap ? p->count - 1 : p->cap; /* (in order: put in where it goes, the last dropped if it's full) */
  for (i = n; i > 0 && p->out[i - 1] > v; i--) if (i < p->cap) p->out[i] = p->out[i - 1];
  if (i < p->cap) p->out[i] = v;
}
#endif
#ifndef rio_NO_COMPILER
static int rinc_references(rio_Vm *v, const rio_Val *a) { /* (its result: a[0], the args' too, set after) */
  const char *code = (const char *)rio_sliceBytes(v, a + 4);
  uint32_t len = a[5].u, from = a[6].u, at = a[7].u, lineStart = at, lineEnd = at, i, size = a[9].u, keep;
  uint8_t *room = (uint8_t *)rio_sliceBytes(v, a + 8);
  rio_Refs *refs; rinc_Places *p; int r, found = 0, got = 0, line = 1;
  if (v == &rinc_nest || !code || !room || at > len || from > at) return -3;
  /* (what it keeps, off the board's small stack and out of its RAM: at the room's end, the compile's room short of it) */
  if (size < sizeof(rio_Refs) + sizeof(rinc_Places) + 8) return -1;
  keep = (uint32_t)(((uintptr_t)room + size - sizeof(rio_Refs) - sizeof(rinc_Places)) & 7);
  size -= (uint32_t)(sizeof(rio_Refs) + sizeof(rinc_Places)) + keep;
  refs = (rio_Refs *)(room + size); p = (rinc_Places *)(refs + 1);
  while (lineStart > 0 && code[lineStart - 1] != '\n') lineStart--;
  while (lineEnd < len && code[lineEnd] != '\n') lineEnd++;
  if (lineEnd < len) lineEnd++;
  if (from > lineStart) from = lineStart;
  for (i = 0; i < from; i++) line += code[i] == '\n';
  memset(refs, 0, sizeof *refs);
  for (i = 0; i < 3; i++) { /* (cut after its line: its own declaration's known; else at its start, as completion's; then,
                               if only the first had it, that again, so its tables are the ones its file's named from) */
    r = rinc_checkApp(v, a, code, i == 1 ? lineStart : lineEnd, room, size, 0, 20);
    if (r == rio_CHECK_STOPPED) return -2;
    got = rinc_checkBegun && rinc_nest.compiler ? rio_refsTarget(&rinc_nest, code + from, at - from, line, refs) : 0;
    if (got == 1 || i == 2 || (i == 1 && (got || found != 2))) break;
    found = got;
  }
  if (!got) return -3;
  p->v = v; p->files = a + 10; p->main = a; p->count = 0;
  p->out = (int32_t *)rio_sliceBytes(v, a + 13); p->cap = p->out ? a[14].u : 0;
  { int l = refs->line; uint32_t z = 0; /* (files' first line: the declaration's file) */
    if (rinc_placeFile(p, rio_refsFile(&rinc_nest, refs), &l, &z) != 0) return -1;
    if (!p->cap) return l; } /* (out empty: where it's declared, F12's, all that's wanted) */
  refs->fn = rinc_place; refs->userData = p;
  r = rinc_checkApp(v, a, code, len, room, size, refs, 12); /* (each file that names it whole: Maps', Paint's and Songs' constants
                                                                  want a 12th of the room; if it's filled, procs' bodies the rest) */
  if (r && r != rio_CHECK_STOPPED && refs->found < 0 && !strcmp(rio_error(&rinc_nest), "out of compiler memory")) r = rinc_checkApp(v, a, code, len, room, size, refs, 20);
  return r == rio_CHECK_STOPPED ? -2 : r || refs->found < 0 ? -1 : refs->found;
}
#endif
static void rinc_hostReferencesrio(rio_Vm *v, rio_Val *a) {
#ifdef rio_NO_COMPILER
  (void)v;
  a[0].i = -1;
#else
  a[0].i = rinc_references(v, a);
#endif
}

/* where an app's error is: the file it included or imported, if it was in one (else 0: the app's own) */
const char *rinc_errorPart(rio_Vm *vm) { return rio_errorInfo(vm).file; }
/* where the last app to stop with an error stopped, until an editor takes it (pc.appError): its file
   (the app's main file, else a part's, under /rinc unless it's the host's), and what was wrong */
static struct { char path[128], message[rio_ERROR_BUF_SIZE]; int line, col, len, runtime; } rinc_lastError;
static void rinc_keepError(rio_Vm *vm, const char *name) {
  rio_Error e = rio_errorInfo(vm);
  char app[rinc_REF];
  rinc_lastError.line = 0;
  if (e.kind == rio_ErrorKind_none || e.line <= 0) return;
  if (!e.file) { if (!rinc_runPath(name, app, sizeof app, rinc_lastError.path, sizeof rinc_lastError.path)) return; }
  else if (!strncmp(e.file, "apps/", 5) || !strncmp(e.file, "projects/", 9) || !strncmp(e.file, "lib/", 4))
    snprintf(rinc_lastError.path, sizeof rinc_lastError.path, "/rinc/%s", e.file);
  else snprintf(rinc_lastError.path, sizeof rinc_lastError.path, "%s", e.file);
  snprintf(rinc_lastError.message, sizeof rinc_lastError.message, "%s", e.msg ? e.msg : rio_error(vm));
  rinc_lastError.line = e.line; rinc_lastError.col = e.col; rinc_lastError.len = e.len;
  rinc_lastError.runtime = e.kind == rio_ErrorKind_runtime;
}
static void rinc_hostCheckerror(rio_Vm *v, rio_Val *a);
static void rinc_hostAppError(rio_Vm *v, rio_Val *a) { /* (-> pc.AppError: where it goes in a[0], a[1]; path, message after, added to; check: the last checkRio's) */
  pc_AppError r;
  if (a[8].i) { rinc_hostCheckerror(v, a); return; }
  memset(&r, 0, sizeof r);
  if (rinc_lastError.line > 0) {
    r.line = rinc_lastError.line; r.col = rinc_lastError.col; r.len = rinc_lastError.len; r.runtime = rinc_lastError.runtime;
    rinc_addOut(v, a + 2, rinc_shown(rinc_lastError.path), (int)strlen(rinc_shown(rinc_lastError.path))); /* (as the app has it) */
    rinc_addOut(v, a + 5, rinc_lastError.message, (int)strlen(rinc_lastError.message));
  }
  rinc_lastError.line = 0;
  rio_putStruct(v, a, &r, sizeof r);
}

/* an app's error, after where it is (and kept, for an editor) */
static void rinc_sayError(rio_Vm *vm, const char *name, int image) {
  const char *part = image ? 0 : rinc_errorPart(vm);
  rinc_keepError(vm, name);
  if (part) { rinc_say(part); rinc_say(":"); }
  else { rinc_say(name); rinc_say(image ? ": " : ".rio:"); }
  rinc_say(rio_error(vm));
  rinc_logFlush(); /* (now: it's stopped) */
}

int rinc_atLimit(const char *e) { return strstr(e, "out of") || strstr(e, "too many") || strstr(e, "too complex") || strstr(e, "too deep"); }

static int rinc_systemDown;
int rinc_systemHeld(void) { return rinc_systemDown; }
uint8_t rinc_overlay[rinc_OVERLAY_H][rinc_W];
volatile int rinc_overlayOn;
/* text into the overlay, at pixel x on its row */
static int rinc_overlayText(const char *s, int x, int fg) {
  for (; *s; s++, x += 6) {
    int r, k;
    for (r = 0; r < 8; r++)
      for (k = 0; k < 6 && x + k < rinc_W; k++) if (rinc_fontBit((unsigned char)*s, k, r)) rinc_overlay[2 + r][x + k] = (uint8_t)fg;
  }
  return x;
}
static void rinc_overlayDot(int x, int y, int c) { if (x >= 0 && x < rinc_W && y >= 0 && y < rinc_OVERLAY_H) rinc_overlay[y][x] = (uint8_t)c; }
/* a key, its name in the strip's accent (its edge's yellow), then what it does: where the next goes. (Not as a
   key's cap, filled with the letters cut out: that's a button's badge, Ⓐ, an abstract button, and a key to
   press mustn't look like one) */
static int rinc_overlayKey(const char *key, const char *what, int x) {
  return rinc_overlayText(what, rinc_overlayText(key, x, 10) + 4, 7) + 8;
}

/* recent apps, the latest first (each app's start puts it there): for Sys+Tab and Sys+Q. Kept in rinc's
   own stash (/stash/rinc/recent, as apps see it: a name a line), so they're there after a restart; read
   the first time they're needed, an app that's gone since left out; written as they change */
#define rinc_RECENT 8
#define rinc_RECENT_FILE "/rinc/stash/rinc/recent"
static char rinc_recent[rinc_RECENT][rinc_REF];
static int rinc_recentCount, rinc_recentRead;
static void rinc_recentDrop(int i);
static void rinc_recentKeep(void) {
  char b[rinc_RECENT * rinc_REF]; int i, k = 0;
  if (!rinc_fs) return;
  for (i = 0; i < rinc_recentCount; i++) k += snprintf(b + k, sizeof b - (size_t)k, "%s\n", rinc_recent[i]);
  rinc_fs->mkdir("/rinc/stash/rinc");
  if (!rinc_fs->open(rinc_RECENT_FILE, rinc_REPLACE)) { rinc_fs->write(b, k); rinc_fs->close(); }
}
static void rinc_recentLoad(void) {
  char b[rinc_RECENT * rinc_REF + 1]; uint32_t n = 0; char *at, *end;
  if (rinc_recentRead) return;
  rinc_recentRead = 1;
  if (!rinc_fs || rinc_fs->open(rinc_RECENT_FILE, rinc_READ)) return; /* (none kept: not the bundle's either) */
  rinc_fs->close();
  rinc_readFile(rinc_RECENT_FILE, b, sizeof b - 1, &n);
  b[n < sizeof b - 1 ? n : sizeof b - 1] = 0;
  for (at = b; *at && rinc_recentCount < rinc_RECENT; at = end + 1) {
    const char *app; int last;
    for (end = at; *end && *end != '\n'; end++) {}
    last = !*end;
    *end = 0;
    app = rinc_appFor(at);
    if (end - at > 0 && end - at < rinc_REF && (rinc_readApp(app, 0, 0) != -1 || rinc_bundled(app))) /* (else gone since) */
      snprintf(rinc_recent[rinc_recentCount++], rinc_REF, "%s", at);
    if (last) break;
  }
}
/* this app left out of the recent apps: the one before it (else home) */
static const char *rinc_recentBefore(void) {
  rinc_recentLoad();
  rinc_recentDrop(0);
  rinc_recentKeep();
  return rinc_recentCount ? rinc_recent[0] : "home";
}
static void rinc_recentDrop(int i) {
  for (; i + 1 < rinc_recentCount; i++) memcpy(rinc_recent[i], rinc_recent[i + 1], sizeof rinc_recent[0]);
  if (rinc_recentCount > 0) rinc_recentCount--;
}
static void rinc_recentAdd(const char *name) {
  int i;
  rinc_recentLoad();
  if (strchr(name, '/')) return; /* (an app's other file, its tests say: not one to go back to) */
  for (i = 0; i < rinc_recentCount && strcmp(rinc_recent[i], name); i++) {}
  if (i < rinc_recentCount) rinc_recentDrop(i);
  else if (rinc_recentCount == rinc_RECENT) rinc_recentCount--;
  memmove(rinc_recent[1], rinc_recent[0], sizeof rinc_recent[0] * (size_t)rinc_recentCount);
  snprintf(rinc_recent[0], sizeof rinc_recent[0], "%s", name);
  rinc_recentCount++;
  rinc_recentKeep();
}

/* the performance strip (Sys+P): each frame's time, against the 1/60 s a frame has */
static uint16_t rinc_frameMs[256]; /* (in hundredths of a millisecond: 655 ms at most) */
static int rinc_frameAt, rinc_perfOn;
static void rinc_perfNote(float ms) { rinc_frameMs[rinc_frameAt++ & 255] = (uint16_t)(ms < 0 ? 0 : ms > 655 ? 65500 : ms * 100.0f); }

static int rinc_switching, rinc_pick, rinc_switchHeld; /* the switcher (Sys+Tab) is up, which recent app it's on, and whether the system key's held (letting go switches) */

static int rinc_sysLock; /* Ctrl+Shift tapped: the system key, for the next combination */
int rinc_fullscreen;      /* Sys+Enter asked for the screen to fill the display, or not (rinc.h) */
int rinc_sleeping;        /* Sys+L (rinc.h) */
static int rinc_waking;   /* woken, until every key's let go: what's still down isn't the app's */

/* the locks on, as badges at the bottom right */
/* a notice at the bottom left, over the screen, for a few seconds (no help for this app, say) */
static char rinc_notice[48];
static double rinc_noticeUntil;
static void rinc_noticeSay(const char *what, const char *name) {
  snprintf(rinc_notice, sizeof rinc_notice, "%s%.32s", what, name);
  rinc_noticeUntil = (rinc_time ? rinc_time() : 0) + 3;
}
void rinc_noticeShow(const char *what, const char *name) { rinc_noticeSay(what, name); }
/* the first time on a machine a game reads a face button (A, B, X, Y: 4 to 7) with no controller plugged
   in, a word on which keys they are, and where that's said again (Help's first link, Start here), once:
   /rinc/settings/buttons-told keeps it said. A pointer app's letters type, so not there; nor the console's */
static int rinc_buttonsTold = -1; /* (-1: not looked for yet) */
static void rinc_buttonsTell(rio_Vm *v, int b) {
  if (rinc_buttonsTold == 1 || b < 4 || b > 7 || rinc_padsOn || !rinc_fs || v == &rinc_nest || !rinc_lettersAsButtons()) return;
  if (rinc_buttonsTold < 0 && !rinc_fs->open("/rinc/settings/buttons-told", rinc_READ)) { rinc_fs->close(); rinc_buttonsTold = 1; return; }
  rinc_buttonsTold = 1;
  rinc_noticeSay("Buttons A B X Y: keys V C X Z. Help: Start here", "");
  rinc_noticeUntil += 3; /* (6 seconds: a sentence to read) */
  if (!rinc_fs->open("/rinc/settings/buttons-told", rinc_REPLACE)) { rinc_fs->write("1", 1); rinc_fs->close(); }
}
static int rinc_noticeOn(void) { return rinc_notice[0] && (!rinc_time || rinc_time() < rinc_noticeUntil); }
static void rinc_badges(void) {
  static const char *const names[4] = {"SYS", "ALT", "CTRL", "SHIFT"};
  int on[4], i, x = rinc_W - 2, y;
  on[0] = rinc_sysLock; on[1] = rinc_locks & rinc_Mod_alt; on[2] = rinc_locks & rinc_Mod_ctrl; on[3] = rinc_locks & rinc_Mod_shift;
  for (i = 0; i < 4; i++) {
    int w = (int)strlen(names[i]) * 6 + 3;
    if (!on[i]) continue;
    x -= w;
    for (y = 1; y < rinc_OVERLAY_H; y++) memset(&rinc_overlay[y][x], i ? 2 : 10, (size_t)w);
    rinc_overlayText(names[i], x + 2, i ? 7 : 0);
    x -= 2;
  }
}

/* the overlay: the switcher, else the system key's combinations, else the performance strip (strip: one
   of those, across the bottom), and any locks; where there's no strip, the screen shows through */
static void rinc_overlayDraw(int strip) {
  int x, i;
  memset(rinc_overlay, strip ? 0 : rinc_SEE_THROUGH, sizeof rinc_overlay);
  if (!strip) {
    if (rinc_noticeOn()) { /* (on a box of its own) */
      int w = (int)strlen(rinc_notice) * 6 + 3, y;
      for (y = 1; y < rinc_OVERLAY_H; y++) memset(rinc_overlay[y], 2, (size_t)(w < rinc_W ? w : rinc_W));
      rinc_overlayText(rinc_notice, 2, 7);
    }
  } else if (rinc_switching) {
    memset(rinc_overlay[0], 12, rinc_W); /* (a blue edge) */
    x = rinc_overlayText("SWITCH", 4, 12) + 12;
    for (i = 0; i < rinc_recentCount && x < rinc_W; i++) {
      int end = x + (int)strlen(rinc_recent[i]) * 6, y;
      if (i == rinc_pick)
        for (y = 1; y < rinc_OVERLAY_H; y++) memset(&rinc_overlay[y][x - 2 < 0 ? 0 : x - 2], 2, (size_t)((end + 2 > rinc_W ? rinc_W : end + 2) - (x - 2 < 0 ? 0 : x - 2)));
      x = rinc_overlayText(rinc_recent[i], x, i == rinc_pick ? 7 : 6) + 12;
    }
  } else if (rinc_systemDown) {
    memset(rinc_overlay[0], 10, rinc_W); /* (a yellow edge) */
    static const char *const keys[][2] = {{"Esc", "home"}, {"Tab", "apps"}, {"P", "commands"}, {"H", "help"}, {"O", "log"}, {"L", "sleep"}};
    for (x = 2, i = 0; i < (int)(sizeof keys / sizeof keys[0]); i++) x = rinc_overlayKey(keys[i][0], keys[i][1], x);
  } else { /* the performance strip: the latest frame's time, then a bar a frame, the newest at the right: 8 high is 1/60 s */
    char text[24]; float ms = (float)rinc_frameMs[(rinc_frameAt - 1) & 255] / 100.0f;
    int pct = (int)(ms * 6.0f + 0.5f); /* (of 16.67 ms) */
    memset(rinc_overlay[0], 5, rinc_W);
    if (ms < 10) snprintf(text, sizeof text, "%d.%02dms %d%%", (int)ms, (int)(ms * 100.0f) % 100, pct);
    else snprintf(text, sizeof text, "%d.%dms %d%%", (int)ms, (int)(ms * 10.0f) % 10, pct);
    rinc_overlayText(text, 2, pct < 50 ? 11 : pct <= 100 ? 10 : 8);
    for (x = 90; x < rinc_W - 2; x++) {
      int age = rinc_W - 3 - x, h, y; float f;
      if (age >= rinc_frameAt || age >= 256) continue;
      f = (float)rinc_frameMs[(rinc_frameAt - 1 - age) & 255] * 0.06f; /* (percent of the budget) */
      h = (int)(f * 8.0f / 100.0f + 0.5f);
      if (h > 9) h = 9;
      if (f > 0 && h < 1) h = 1;
      for (y = 0; y < h; y++) rinc_overlayDot(x, rinc_OVERLAY_H - 1 - y, f < 50 ? 11 : f <= 100 ? 10 : 8);
      if (h < 8 && x % 2 == 0) rinc_overlayDot(x, rinc_OVERLAY_H - 9, 5); /* (the budget's line) */
    }
  }
  rinc_badges();
}

/* the system key's combinations and the locks, each frame (rinc.h). A press of modifiers alone (nothing
   else down in it), let go within 0.4 s, is a tap: Shift, Ctrl or Alt tapped twice in a row locks it,
   and a tap unlocks it; Ctrl and Shift tapped together lock the system key, for the next combination */
static int rinc_sysPointer; /* the pointer's system keys held (rinc_SysKey_pointer), for its next frame */
/* an app's own help: its help/README, in storage or the bundle (a help app to show it, too) */
static int rinc_hasHelp(const char *app) {
  char path[96]; uint32_t total; int n = (int)strlen(app), project = n > 1 && app[n - 1] == rinc_PROJECT;
  if (!rinc_bundled("help") && rinc_readApp("help", 0, 0) == -1) return 0; /* (-2, too big for no room: it's there) */
  snprintf(path, sizeof path, "/rinc/%s/%.*s/help/README.md", project ? "projects" : "apps", project ? n - 1 : n, app);
  if (!rinc_readFile(path, 0, 0, &total)) return 1;
  if (project) return 0;
  snprintf(path, sizeof path, "apps/%.32s/help/README.md", app);
  return rinc_bundleFile(path) != 0;
}
int rinc_modsHeld = -1;
static int rinc_sysDo(int pressed, int mods, int held); /* (below) */
static int rinc_forgetting; /* (this app, forgotten as it gives way: no leaving*, rinc_appLeave) */
int rinc_altTabs; /* (Alt+Tab switches apps as Sys+Tab does: the board's, where nothing else takes it; a desktop's
                     own Alt+Tab leaves its window, which mustn't switch Rinc's apps too) */
int rinc_systemKey(int sysDown, int mods, int otherDown, int keys) {
  static int now, down, seen, spoiled, startAt, lastTap, lastTapAt, again, wasKeys, wasOther, altSwitch;
  int pressed = keys & ~wasKeys, otherPressed = otherDown && !wasOther, go = 0, strip;
  now++;
  rinc_modsHeld = mods;
  { /* asleep: once nothing's down, anything wakes it; and until it's all let go, nothing's the app's */
    static int armed;
    int any = sysDown || otherDown || mods || keys;
    if (rinc_sleeping && !any) armed = 1;
    else if (rinc_sleeping && armed) { rinc_sleeping = 0; rinc_waking = 1; armed = 0; }
    else if (rinc_waking && !any) rinc_waking = 0;
    if (rinc_sleeping || rinc_waking) {
      wasKeys = keys; wasOther = otherDown;
      rinc_systemDown = 1;
      return 0;
    }
  }
  wasKeys = keys;
  wasOther = otherDown;
  mods &= 7; /* (1 Shift, 2 Ctrl, 4 Alt) */
  if (rinc_altTabs && !rinc_switching && !sysDown && !rinc_sysLock && (mods & 6) == 4 && (pressed & rinc_SysKey_tab) && rinc_recentCount > 1)
    altSwitch = 1; /* (Alt+Tab: as Sys+Tab, Alt held as the system key, till the switch) */
  if (altSwitch && !rinc_switching && !(mods & 4)) altSwitch = 0;
  if (altSwitch) sysDown = sysDown || (mods & 4);
  if (mods && !down) { down = 1; seen = spoiled = 0; startAt = now; again = lastTap && now - lastTapAt <= 24; }
  if (down) {
    seen |= mods;
    if (otherDown || keys) spoiled = 1;
    if (!mods) { /* let go: a tap? */
      int bit = seen == 1 ? rinc_Mod_shift : seen == 2 ? rinc_Mod_ctrl : seen == 4 ? rinc_Mod_alt : 0;
      down = 0;
      if (spoiled || now - startAt > 24) lastTap = 0;
      else if (seen == 3) { rinc_sysLock = !rinc_sysLock; lastTap = 0; }
      else if (bit && (rinc_locks & bit)) { rinc_locks &= ~bit; lastTap = 0; }
      else if (bit && again && lastTap == seen) { rinc_locks |= bit; lastTap = 0; }
      else { lastTap = bit ? seen : 0; lastTapAt = now; }
    }
  } else if (otherDown || keys) lastTap = 0; /* (typing between taps) */
  if (rinc_switching) { /* Tab and Shift+Tab move; letting go of a held system key, or Enter, switches; Esc doesn't (no time limits) */
    int n = rinc_recentCount;
    if ((pressed & (rinc_SysKey_tab | rinc_SysKey_next | rinc_SysKey_prev)) && n > 0) {
      int back = (pressed & rinc_SysKey_prev) || ((pressed & rinc_SysKey_tab) && (mods & 1));
      rinc_pick = (rinc_pick + (back ? n - 1 : 1)) % n;
    }
    if (pressed & rinc_SysKey_esc) rinc_switching = 0;
    else if ((pressed & rinc_SysKey_enter) || (rinc_switchHeld && !sysDown)) {
      rinc_switching = 0;
      if (rinc_pick > 0 && rinc_pick < n) { snprintf(rinc_launchName, sizeof rinc_launchName, "%s", rinc_recent[rinc_pick]); go = 1; }
    }
  } else if ((sysDown || rinc_sysLock) && pressed && !(pressed & ~rinc_SysKey_pointer)) {
    /* the pointer's keys only: they move and click it (rinc_pointerFrame), and don't use up a locked system key */
  } else if ((sysDown || rinc_sysLock) && pressed) { /* (alone, the system key does nothing, so it isn't pressed by accident) */
    go = rinc_sysDo(pressed, mods, sysDown);
    rinc_sysLock = 0; /* (used up) */
  } else if (rinc_sysLock && otherPressed && !down) rinc_sysLock = 0; /* (another key: no combination) */
  rinc_systemDown = sysDown || rinc_sysLock || rinc_switching;
  rinc_sysPointer = rinc_systemDown && !rinc_switching ? keys & rinc_SysKey_pointer : 0;
  strip = !go && (rinc_systemDown || rinc_perfOn);
  rinc_overlayOn = 0; /* (while it's redrawn) */
  if (strip || rinc_locks || rinc_sysLock || rinc_noticeOn()) { rinc_overlayDraw(strip); rinc_overlayOn = 1; }
  return go;
}
/* what the system key does with keys pressed (rinc_SysKey_* bits; mods: 1 Shift; held: the system key
   is, so letting go of it ends the switcher): 1 to start rinc_launchName. The command list's own
   entries do the same */
static int rinc_sysDo(int pressed, int mods, int held) {
  int go = 0;
  {
    if (pressed & rinc_SysKey_esc) { snprintf(rinc_launchName, sizeof rinc_launchName, "home"); go = 1; }
    else if ((pressed & (rinc_SysKey_tab | rinc_SysKey_next | rinc_SysKey_prev)) && rinc_recentCount > 1) {
      int back = (pressed & rinc_SysKey_prev) || ((pressed & rinc_SysKey_tab) && (mods & 1));
      rinc_switching = 1; rinc_pick = back ? rinc_recentCount - 1 : 1;
      rinc_switchHeld = held;
    } else if ((pressed & rinc_SysKey_q) && (!strcmp(rinc_appRef, "home") || !strcmp(rinc_appRef, rinc_appFor("home")))) {
      /* at home (nothing before it to go back to): home starting again, the recent apps kept (Sys+Shift+R
         there forgets them) */
      snprintf(rinc_launchName, sizeof rinc_launchName, "home");
      go = 1;
    } else if (pressed & rinc_SysKey_q) { /* back to the app before, this one off the recent list; left as ever
                                             (its leaving*, its stash kept: Sys+Shift+R is what wipes a stash) */
      rinc_recentLoad();
      rinc_recentDrop(0);
      rinc_recentKeep();
      snprintf(rinc_launchName, sizeof rinc_launchName, "%s", rinc_recentCount ? rinc_recent[0] : "home");
      go = 1;
    } else if (pressed & rinc_SysKey_r) { /* this app again: as it was left (its leaving*, its stash kept); with
                                             Shift, from scratch, its stash dropped (harder to press by mistake:
                                             it loses what the app kept). Its compiled image kept either way: it's
                                             used only while it's its source's and this build's, so it's as fresh */
      if (mods & 1) { rinc_stashDrop(rinc_appNow); rinc_forgetting = 1; }
      if ((mods & 1) && (!strcmp(rinc_appRef, "home") || !strcmp(rinc_appRef, rinc_appFor("home")))) { /* (at home, from scratch: the recent apps too, rinc's stash of them) */
        rinc_recentLoad();
        rinc_recentCount = 0;
        rinc_recentKeep();
        rinc_noticeSay("Recent apps forgotten", "");
      }
      snprintf(rinc_launchName, sizeof rinc_launchName, "%s", rinc_appRef);
      go = 1;
    } else if (pressed & rinc_SysKey_o) { /* this app's log, in the log app, which comes back here */
      if (strcmp(rinc_appRef, "log")) {
        rinc_logFlush();
        snprintf(rinc_launchName, sizeof rinc_launchName, "log");
        rinc_callArgsLen = snprintf(rinc_callArgs, sizeof rinc_callArgs, "%s", rinc_appRef);
        rinc_calling = 1;
        go = 1;
      }
    } else if (pressed & rinc_SysKey_h) { /* this app's help, if it has any */
      if (rinc_hasHelp(rinc_appRef)) { /* (a project's own: its name with the +, then /README) */
        snprintf(rinc_launchName, sizeof rinc_launchName, "help"); /* (called, as Sys+O calls the log app: the topic its args) */
        rinc_callArgsLen = snprintf(rinc_callArgs, sizeof rinc_callArgs, "%.33s/README", rinc_appRef);
        rinc_calling = 1;
        go = 1;
      } else rinc_noticeSay("No help for ", rinc_appRef);
    } else if (pressed & rinc_SysKey_p) rinc_cmdAsk(rinc_typed.head); /* (the command list: once the app's frame can ask it for its own) */
    else if (pressed & rinc_SysKey_m) rinc_perfOn = !rinc_perfOn;
    else if (pressed & rinc_SysKey_l) rinc_sleeping = 1; /* (asleep: the display rests, until a key) */
    else if (pressed & rinc_SysKey_enter) rinc_fullscreen = !rinc_fullscreen;
  }
  return go;
}

/* the pointer (docs/spec/input.md#the-pointer): a mouse's, and in pointer mode a controller's too (its left
   stick moves it, its right one scrolls, A and B click while it's shown), drawn by Rinc over the screen while it's shown:
   moving it shows it, typing hides it. Modes: 0 (the default, for games) a mouse's only, the left stick
   still the arrows; 1 a pointer app's; 2 none */
int rinc_pointerMode, rinc_pointerAtX = 160, rinc_pointerAtY = 120;
volatile int rinc_pointerOnScreen;
uint8_t rinc_pointerImage[8][8];
static float rinc_pointerX = 160, rinc_pointerY = 120, rinc_scrolled[2];
static int rinc_scrollSteps[2]; /* (this frame's whole steps, taken from rinc_scrolled as it starts: pointerState's) */
static int rinc_mouseHeld, rinc_pointerHeld;
static void rinc_pointerShow(int on) {
  static const char *const arrow[8] = {"K.......", "KK......", "KWK.....", "KWWK....", "KWWWK...", "KWWWWK..", "KWWKKKK.", "KKK....."};
  int x, y;
  if (!rinc_pointerImage[0][7]) /* (the arrow, the first time: K its edge, W its fill) */
    for (y = 0; y < 8; y++) for (x = 0; x < 8; x++) rinc_pointerImage[y][x] = arrow[y][x] == 'K' ? 0 : arrow[y][x] == 'W' ? 7 : rinc_SEE_THROUGH;
  rinc_pointerOn = on && rinc_pointerMode != 2;
  rinc_pointerAtX = (int)rinc_pointerX; rinc_pointerAtY = (int)rinc_pointerY;
  rinc_pointerOnScreen = rinc_pointerOn;
}
void rinc_mouseMove(float x, float y) {
  rinc_pointerX = x < 0 ? 0 : x > rinc_W - 1 ? rinc_W - 1 : x;
  rinc_pointerY = y < 0 ? 0 : y > rinc_H - 1 ? rinc_H - 1 : y;
  rinc_pointerShow(1);
}
int rinc_mouseOver(float x, float y) {
  if ((x < 0 || y < 0 || x >= rinc_W || y >= rinc_H) && !rinc_mouseHeld) { rinc_mouseGone(); return 0; }
  rinc_mouseMove(x, y);
  return 1;
}
void rinc_mouseBy(float dx, float dy) { rinc_mouseMove(rinc_pointerX + dx, rinc_pointerY + dy); }
void rinc_mouseButtons(int held) { if (held & ~rinc_mouseHeld) rinc_pointerShow(1); rinc_mouseHeld = held; } /* (pressing one shows it) */
void rinc_mouseGone(void) { if (!rinc_mouseHeld) rinc_pointerOn = rinc_pointerOnScreen = 0; } /* (not while dragging) */
void rinc_mouseWheel(float dx, float dy) { rinc_scrolled[0] += dx; rinc_scrolled[1] += dy; }
int rinc_lettersAsButtons(void) { return rinc_pointerMode != 1; }
/* each frame: in pointer mode, the controller moves it, scrolls, and clicks */
static void rinc_pointerFrame(void) {
  static int arrows, keyFrames;
  int keyed = rinc_pointerMode == 2 ? 0 : rinc_sysPointer, held = rinc_mouseHeld | (keyed & rinc_SysKey_a ? 1 : 0) | (keyed & rinc_SysKey_b ? 2 : 0), now = rinc_buttons & (rinc_Button_left | rinc_Button_right | rinc_Button_up | rinc_Button_down |
                                                  rinc_Button_start | rinc_Button_back);
  now |= rinc_systemHeld() ? 0x10000 : 0; /* (and the system key: a controller's guide button, Ctrl and Shift) */
  if (now & ~arrows) rinc_pointerOn = rinc_pointerOnScreen = 0; /* (an arrow pressed, the d-pad's too, or a center button: as typing, it hides the pointer) */
  arrows = now;
  if (keyed & (rinc_SysKey_left | rinc_SysKey_right | rinc_SysKey_up | rinc_SysKey_down)) { /* (1 pixel a frame, up to 6 after a second) */
    float step = (float)(1 + (keyFrames < 60 ? keyFrames / 12 : 5));
    keyFrames++;
    rinc_mouseMove(rinc_pointerX + (keyed & rinc_SysKey_right ? step : 0) - (keyed & rinc_SysKey_left ? step : 0),
                   rinc_pointerY + (keyed & rinc_SysKey_down ? step : 0) - (keyed & rinc_SysKey_up ? step : 0));
  } else keyFrames = 0;
  if (held & ~rinc_pointerHeld) rinc_pointerShow(1);
  if (rinc_pointerMode == 1) {
    float lx = rinc_stickAt(0), ly = rinc_stickAt(1), rx = rinc_stickAt(2), ry = rinc_stickAt(3);
    if (lx || ly) { /* (faster the further: up to 5 pixels a frame) */
      rinc_pointerX += lx * (lx < 0 ? -lx : lx) * 5.0f; rinc_pointerY += ly * (ly < 0 ? -ly : ly) * 5.0f;
      rinc_mouseMove(rinc_pointerX, rinc_pointerY);
    }
    rinc_scrolled[0] += rx * 0.3f; rinc_scrolled[1] -= ry * 0.3f; /* (up: scrolled up, as a wheel) */
    /* (A and B click only while the pointer's shown, and a click goes on till it's let go. Hidden, they're
       the controller's buttons, and Enter and Esc too, pressed: a pointer app's keyboard types only, so
       here they're a controller's, rinc_lettersAsButtons) */
    static uint16_t was;
    uint16_t pressed = (uint16_t)(rinc_buttons & ~was);
    if ((rinc_buttons & rinc_Button_a) && (rinc_pointerOn || (rinc_pointerHeld & 1))) held |= 1;
    else if ((pressed & rinc_Button_a) && !rinc_cmdOn) rinc_textKey(13); /* (not while the command list is up: A and B are its own, and an Enter typed too would reach the app it starts, Home's pick launched) */
    if ((rinc_buttons & rinc_Button_b) && (rinc_pointerOn || (rinc_pointerHeld & 2))) held |= 2;
    else if ((pressed & rinc_Button_b) && !rinc_cmdOn) rinc_textEsc();
    was = rinc_buttons;
    if (held & ~rinc_pointerHeld) rinc_pointerShow(1);
  }
  rinc_pointerHeld = held;
  rinc_scrollSteps[0] = (int)rinc_scrolled[0]; rinc_scrolled[0] -= (float)rinc_scrollSteps[0]; /* (whole steps; a trackpad's fractions wait) */
  rinc_scrollSteps[1] = (int)rinc_scrolled[1]; rinc_scrolled[1] -= (float)rinc_scrollSteps[1];
}
/* pointer(mode); pointerState() -> PointerState: where it is, its buttons (primary, secondary, middle),
   shown, and this frame's whole steps scrolled (across, + right; up and down, + up) */
static void rinc_hostPointer(rio_Vm *v, rio_Val *a) { (void)v; rinc_pointerMode = a[0].i < 0 || a[0].i > 2 ? 0 : a[0].i; rinc_pointerShow(rinc_pointerOn); }
static void rinc_hostPointerState(rio_Vm *v, rio_Val *a) { /* (a PointerState: at, in the app's screen's pixels; the buttons; shown; this frame's scrolling) */
  int held = rinc_cmdSettle ? 0 : rinc_pointerHeld; pc_PointerState r;
  r.at[0] = (int32_t)rinc_pointerX >> rinc_zoom; r.at[1] = (int32_t)rinc_pointerY >> rinc_zoom;
  r.primary = held & 1; r.secondary = held >> 1 & 1; r.middle = held >> 2 & 1;
  r.shown = rinc_pointerOnScreen != 0;
  r.scrolled[0] = rinc_scrollSteps[0]; r.scrolled[1] = rinc_scrollSteps[1];
  rio_putStruct(v, a, &r, sizeof r);
}

int (*rinc_platformProcs)(rio_Vm *vm); /* (a platform's own modules: the desktop's, desktop.setup) */
/* pc's source, pc.rio, as pc_host.h has it (rio -H: with the sigs above), for compiling apps against */
static int rinc_pcSource(rio_Vm *vm) {
#ifdef rio_NO_COMPILER
  (void)vm;
  return 0;
#else
  return rio_addSource(vm, "pc", pc_SOURCE, sizeof pc_SOURCE - 1);
#endif
}
int rinc_hostProcs(rio_Vm *vm) {
  return rio_addFfi(vm, "pc.cls", pc_cls_SIG, rinc_hostCls) || rio_addFfi(vm, "pc.clip", pc_clip_SIG, rinc_hostClip) || rio_addFfi(vm, "pc.gradient", pc_gradient_SIG, rinc_hostGradient) || rio_addFfi(vm, "pc.colorList", pc_colorList_SIG, rinc_hostColorList) || rio_addFfi(vm, "pc.blitRows", pc_blitRows_SIG, rinc_hostBlitRows) || rio_addFfi(vm, "pc.target", pc_target_SIG, rinc_hostTarget) || rio_addFfi(vm, "pc.shade", pc_shade_SIG, rinc_hostShade) || rio_addFfi(vm, "pc.pset", pc_pset_SIG, rinc_hostPset) || rio_addFfi(vm, "pc.pget", pc_pget_SIG, rinc_hostPget) || rio_addFfi(vm, "pc.appsFor", pc_appsFor_SIG, rinc_hostAppsFor) || rio_addFfi(vm, "pc.showCommands", pc_showCommands_SIG, rinc_hostShowCommands) || rio_addFfi(vm, "pc.rgb", pc_rgb_SIG, rinc_hostRgb) ||
         rio_addFfi(vm, "pc.rect", pc_rect_SIG, rinc_hostRect) || rio_addFfi(vm, "pc.line", pc_line_SIG, rinc_hostLine) || rio_addFfi(vm, "pc.ellipse", pc_ellipse_SIG, rinc_hostEllipse) || rio_addFfi(vm, "pc.triangle", pc_triangle_SIG, rinc_hostTriangle) || rio_addFfi(vm, "pc.curve", pc_curve_SIG, rinc_hostCurve) || rio_addFfi(vm, "pc.polygon", pc_polygon_SIG, rinc_hostPolygon) || rio_addFfi(vm, "pc.path", pc_path_SIG, rinc_hostPath) || rio_addFfi(vm, "pc.transform", pc_transform_SIG, rinc_hostTransform) || rio_addFfi(vm, "pc.blit", pc_blit_SIG, rinc_hostBlit) || rio_addFfi(vm, "pc.print", pc_print_SIG, rinc_hostPrint) || rio_addFfi(vm, "pc.textSize", pc_textSize_SIG, rinc_hostTextSize) || rio_addFfi(vm, "pc.btn", pc_btn_SIG, rinc_hostBtn) || rio_addFfi(vm, "pc.btnp", pc_btnp_SIG, rinc_hostBtnp) || rio_addFfi(vm, "pc.pressTime", pc_pressTime_SIG, rinc_hostPressTime) || rio_addFfi(vm, "pc.screen", pc_screen_SIG, rinc_hostScreen) || rio_addFfi(vm, "pc.screenSize", pc_screenSize_SIG, rinc_hostScreenSize) || rio_addFfi(vm, "pc.holdFrame", pc_holdFrame_SIG, rinc_hostHoldFrame) || rinc_audioProcs(vm) || rio_addFfi(vm, "pc.appTime", pc_appTime_SIG, rinc_hostAppTime) || 
         rio_addFfi(vm, "pc.fromHex", pc_fromHex_SIG, rinc_hostFromhex) || rio_addFfi(vm, "pc.formatRio", pc_formatRio_SIG, rinc_hostFormatrio) || rio_addFfi(vm, "pc.moduleSource", pc_moduleSource_SIG, rinc_hostModulesource) || rio_addFfi(vm, "pc.sticks", pc_sticks_SIG, rinc_hostSticks) || rio_addFfi(vm, "pc.controllers", pc_controllers_SIG, rinc_hostControllers) ||
         rio_addFfi(vm, "pc.key", pc_key_SIG, rinc_hostKey) || rio_addFfi(vm, "pc.modsHeld", pc_modsHeld_SIG, rinc_hostModsHeld) || rio_addFfi(vm, "pc.keyHeld", pc_keyHeld_SIG, rinc_hostKeyHeld) || rio_addFfi(vm, "pc.launch", pc_launch_SIG, rinc_hostLaunch) ||
         rio_addFfi(vm, "pc.boot", pc_boot_SIG, rinc_hostBoot) ||
         rio_addFfi(vm, "pc.theme", pc_theme_SIG, rinc_hostTheme) ||
         rio_addFfi(vm, "pc.pointer", pc_pointer_SIG, rinc_hostPointer) || rio_addFfi(vm, "pc.appInstall", pc_appInstall_SIG, rinc_hostAppInstall) ||
         rio_addFfi(vm, "pc.call", pc_call_SIG, rinc_hostCall) || rio_addFfi(vm, "pc.args", pc_args_SIG, rinc_hostArgs) ||
         rio_addFfi(vm, "pc.done", pc_done_SIG, rinc_hostDone) || rio_addFfi(vm, "pc.result", pc_result_SIG, rinc_hostResult) ||
         rio_addFfi(vm, "pc.appError", pc_appError_SIG, rinc_hostAppError) ||
         rio_addFfi(vm, "pc.dir", pc_dir_SIG, rinc_hostDir) || rio_addFfi(vm, "pc.fileRead", pc_fileRead_SIG, rinc_hostFileRead) ||
         rio_addFfi(vm, "pc.fileWrite", pc_fileWrite_SIG, rinc_hostFileWrite) || rio_addFfi(vm, "pc.fileReadAt", pc_fileReadAt_SIG, rinc_hostFileReadAt) || rio_addFfi(vm, "pc.fileWriteAt", pc_fileWriteAt_SIG, rinc_hostFileWriteAt) || rio_addFfi(vm, "pc.fileDelete", pc_fileDelete_SIG, rinc_hostFileDelete) || rio_addFfi(vm, "pc.imageLoad", pc_imageLoad_SIG, rinc_hostImageLoad) || rio_addFfi(vm, "pc.imageWrite", pc_imageWrite_SIG, rinc_hostImageWrite) || rio_addFfi(vm, "pc.imageNotes", pc_imageNotes_SIG, rinc_hostImageNotes) || rio_addFfi(vm, "pc.imageFlags", pc_imageFlags_SIG, rinc_hostImageFlags) || rio_addFfi(vm, "pc.imageSpriteFlags", pc_imageSpriteFlags_SIG, rinc_hostImageSpriteFlags) || rio_addFfi(vm, "pc.imageFlag", pc_imageFlag_SIG, rinc_hostImageFlag) ||
         rio_addFfi(vm, "pc.fileCopy", pc_fileCopy_SIG, rinc_hostFileCopy) || rio_addFfi(vm, "pc.dirMake", pc_dirMake_SIG, rinc_hostDirMake) || rio_addFfi(vm, "pc.fileRename", pc_fileRename_SIG, rinc_hostFileRename) || rio_addFfi(vm, "pc.pointerState", pc_pointerState_SIG, rinc_hostPointerState) ||

         rio_addFfi(vm, "pc.rioStart", pc_rioStart_SIG, rinc_hostRioStart) ||
         rio_addFfi(vm, "pc.rioEval", pc_rioEval_SIG, rinc_hostRioEval) || rio_addFfi(vm, "pc.rioFrame", pc_rioFrame_SIG, rinc_hostRioFrame) ||
         rio_addFfi(vm, "pc.rioType", pc_rioType_SIG, rinc_hostRioType) || rio_addFfi(vm, "pc.rioError", pc_rioError_SIG, rinc_hostRioError) ||
         rio_addFfi(vm, "pc.rioLog", pc_rioLog_SIG, rinc_hostRioLog) || rio_addFfi(vm, "pc.rioIndent", pc_rioIndent_SIG, rinc_hostRioIndent) || rio_addFfi(vm, "pc.checkRio", pc_checkRio_SIG, rinc_hostCheckrio) || rio_addFfi(vm, "pc.completeRio", pc_completeRio_SIG, rinc_hostCompleterio) || rio_addFfi(vm, "pc.referencesRio", pc_referencesRio_SIG, rinc_hostReferencesrio) ||
         rinc_pcSource(vm) || (rinc_platformProcs && rinc_platformProcs(vm));
}

/* a game's frame: update then draw */
/* starting an app, the same on every Rinc: rinc_appBegin, then rinc_appRun (its source compiled, read a
   part at a time from its file, or its image loaded). Whatever goes wrong goes on the screen, with the way home
   (and, when it ran out of something, how near each limit it came) */
static rio_Usage rinc_usage;
static uint32_t rinc_memFree, rinc_memNative; static int rinc_memKnown; /* (the running app's memory, as compiled, or as its cached image says: Sys+P's) */
int rinc_appMemory(uint32_t *free, uint32_t *native) { *free = rinc_memFree; *native = rinc_memNative; return rinc_memKnown; }
const rio_Usage *rinc_lastUsage(void) { return rinc_usage.room ? &rinc_usage : 0; }
/* the app running, about to give way to another (docs/spec/apps.md#leaving): its leaving*, if it has
   one, to keep where it is in its stash. Not when it's being forgotten (the system key with Q or R: its
   stash dropped, and staying so) */

void rinc_appLeave(rio_Vm *vm) {
  int fn = rinc_forgetting || vm == &rinc_nest ? -1 : rio_findProc(vm, "leaving");
  rinc_forgetting = 0;
  if (fn >= 0) (void)rio_call(vm, fn); /* (what goes wrong there, it's too late to show: the next app starts) */
}
static void rinc_cmdReset(void); /* (below: the command list closed, for an app starting) */
static double rinc_beganAt, rinc_startTook; /* (an app's start: from its launch to its first frame, compiling included) */
static double rinc_phase[5], rinc_phaseShown[6]; /* (its phases' ends: hashed, compiled, saved, loaded (its cached image), run (top level)) */
static void rinc_phaseAt(int k) { rinc_phase[k] = rinc_clock(); }
int rinc_appBegin(rio_Vm *vm, void *space, uint32_t size, const char *name, void (*put)(const char *s, int n)) {
  if (vm != &rinc_nest) { rinc_beganAt = rinc_clock(); rinc_readTook = 0; memset(rinc_phase, 0, sizeof rinc_phase); rinc_memKnown = 0; } /* (rinc_usage: the last compile's, till another: an image's start leaves it, for the firmware console's memory) */
  rinc_appLeave(vm);
  rinc_audioReset(); /* (its sound stops now, not after the next app's compiled: none heard between) */
  rinc_cmdReset(); /* (a list left open, say by Ctrl-C over serial opening the console: not over the next app) */
  rinc_game = 0;
  rinc_showLog = 1;
  rinc_put = put;
  rinc_themeLoad();
  rinc_consoleClear(rinc_themeColor(0));
  if (rinc_start(vm, space, size, put)) { rinc_say("can't start rio"); rinc_back(); return -1; }
  rinc_logStart(name);
  rinc_callStart(name);
  rinc_setAppName(name);
  snprintf(rinc_callee, sizeof rinc_callee, "%s", name); /* (who'd be the caller, if this calls) */
  rinc_projectSaves();
  rinc_recentAdd(name);
  rinc_tmReset(); rinc_drawReset(); /* (a new app: plain, on the screen) */
  rinc_colorListWanted = rinc_colorListOn = 0; rinc_colorList.c = 0; /* (and colour 0 the palette's) */
  rinc_startButtons = rinc_buttons; memcpy(rinc_startOthers, rinc_playerButtons, sizeof rinc_startOthers); memcpy(rinc_startKeys, rinc_keysHeld, sizeof rinc_startKeys); /* (what's held as it starts, the key that started it, say: not the app's, till let go) */
  rinc_pressesClear(); /* (pc.pressTime: none of the app before's) */
  rinc_pointerMode = 0; rinc_scrolled[0] = rinc_scrolled[1] = 0; rinc_scrollSteps[0] = rinc_scrollSteps[1] = 0; /* (a game's, until it says) */
  return 0;
}
void rinc_appFail(const char *name, const char *why) {
  rinc_say(name); rinc_say(why); rinc_logFlush(); rinc_back();
}
#ifdef rio_METER
int (*rinc_native)(rio_Vm *vm) = rinc_meterApp; /* (here, what the board would compile: only counted) */
#else
int (*rinc_native)(rio_Vm *vm);
#endif
/* native procs as machine code: the board's, made to run (rp2350/main.c); elsewhere, made as the board makes
   it, only to be measured (rio_jitMeasure), so an app's room, and whether it fits, are the board's on every
   Rinc; then compiled again, without, to run (rinc_compileSource) */
int (*rinc_nativeSetup)(rio_Vm *vm) = rio_jitMeasure;
/* an app compiled (its source in memory, else read from path: host, the host's), or its image loaded:
   0, or -1 (said why) */
static int rinc_appLoad(rio_Vm *vm, void *space, uint32_t size, const char *name, const char *src, uint32_t len, const void *image, const char *path, int host) {
  int res;
  if (image) res = rio_loadImage(vm, image, len);
  else {
#ifdef rio_NO_COMPILER
    (void)space; (void)size; (void)src; (void)path; (void)host;
    rinc_appFail(name, ": this Rinc runs compiled apps only");
    return -1;
#else
    if (vm != &rinc_nest) memset(&rinc_usage, 0, sizeof rinc_usage);
    rio_trackUsage(vm, &rinc_usage);
    res = path ? rinc_compileFile(vm, space, size, path, host) : rinc_compile(vm, space, size, src, len);
#endif
  }
  if (!res && !image && rinc_usage.tables && vm != &rinc_nest) { rinc_memFree = rinc_usage.free; rinc_memNative = rinc_usage.native; rinc_memKnown = 1; }
  if (res) {
    rinc_sayError(vm, name, image != 0);
#ifndef rio_NO_COMPILER
    if (!image && rinc_atLimit(rio_error(vm))) {
      char *text = (char *)space; /* (the app's memory: nothing's in it now) */
      int k, m = rio_usageText(&rinc_usage, text, 1024 < size ? 1024 : (int)size);
      rinc_say("\r\n");
      for (k = 0; k < m; k++) rinc_out(text[k] == '\n' ? "\r\n" : text + k, text[k] == '\n' ? 2 : 1);
    }
#endif
    rinc_back();
    return -1;
  }
  return 0;
}
/* an app loaded: its native code made, then its top-level code run, then main; a game from there on */
static int rinc_appStarts; /* (each app's start: the frame command's gaps aren't counted across one) */
static int rinc_appGo(rio_Vm *vm, const char *name) {
  rinc_appStarts++;
  int fn;
  if (rinc_native && rinc_native(vm) < 0) { /* (a native proc without room, say: Rio says so) */
    char why[96]; /* (on the stack: said at once) */
    snprintf(why, sizeof why, ": %s", rio_error(vm)[0] ? rio_error(vm) : "can't set up native code");
    rinc_appFail(name, why);
    return -1;
  }
  rinc_phaseAt(3);
  rinc_appEpoch = rinc_clock(); /* (pc.appTime from 0) */
  if (rio_run(vm) || ((fn = rio_findProc(vm, "main")) >= 0 && rio_call(vm, fn))) {
    rinc_sayError(vm, name, 0); rinc_back();
    return -1;
  }
  if (rio_findProc(vm, "update") >= 0 || rio_findProc(vm, "draw") >= 0) { rinc_game = 1; rinc_showLog = 0; }
  else { rinc_consolePut("\r\n(done)", 8); rinc_back(); }
  return 0;
}
int rinc_appRun(rio_Vm *vm, void *space, uint32_t size, const char *name, const char *src, uint32_t len, const void *image) {
  return rinc_appLoad(vm, space, size, name, src, len, image, 0, 0) || rinc_appGo(vm, name);
}
int rinc_appRunHost(rio_Vm *vm, void *space, uint32_t size, const char *name, const char *path) {
  return rinc_appLoad(vm, space, size, name, 0, 0, 0, path, 1) || rinc_appGo(vm, name);
}

/* compiled apps, cached (docs/spec/apps.md#compiled-apps): /rinc/cache/rinc/apps/<app>.rioi, Rinc's
   header (which build made it, and the length and hash of the source it's from), then Rio's image.
   It's used only while it's still its source's: the source is read and hashed to tell (cheaper by far
   than compiling it), except on a Rinc that trusts what it's checked (rinc_cacheTrust: one where
   storage changes only through Rinc while it runs), which does that once an app, until something
   under /rinc/apps or /rinc/lib changes (rinc_storageChanged) or it starts again.
   An app's image is saved on its first start of new source; a project's (name+, in /rinc/projects) on
   its second: its first writes the header alone (its image's length 0), and a start that finds that
   header saves the image. A project being edited and run again and again (Edit's F5) never pays for
   saving an image (0.1 to 0.9 s on the board); an app, which is just used, is cached at once (the user,
   2026-12-13, 2026-12-28) */
#define rinc_CACHE_MAGIC "RINCIMG3"
enum { rinc_CACHE_HEAD = 8 + 32 + 4 * 7, rinc_CACHE_KEY = 8 + 32 + 4 * 3 }; /* magic, build, source length, its hash (2 words) (the
  key: what's compared), the app's memory free running and its native code's (as compiled: a start from the
  image knows them too), the image's length, how many files more */
/* After the header, each other file the compile read from storage (the app's own, the library's), to
   check too: its length and hash (3 words), then its path (/rinc/ left off), a byte for its length then
   the path, padded to whole words. Then Rio's image */
int rinc_cacheTrust;
static struct { char name[rinc_REF]; uint32_t len, hash[2]; } rinc_checked[8];
static int rinc_checkedCount, rinc_checkedNext;
void rinc_storageChanged(const char *path) {
  if (!strncmp(path, "/rinc/apps/", 11) || !strncmp(path, "/rinc/projects/", 15) || !strncmp(path, "/rinc/lib/", 10)) rinc_checkedCount = 0;
}
static void rinc_hash(const char *s, uint32_t n, uint32_t *h) { /* (FNV-1a, 64 bits) */
  uint64_t x = 0xcbf29ce484222325ull; uint32_t i;
  for (i = 0; i < n; i++) x = (x ^ (uint8_t)s[i]) * 0x100000001b3ull;
  h[0] = (uint32_t)x; h[1] = (uint32_t)(x >> 32);
}
static int rinc_cachePath(const char *name, char *path, size_t cap) { /* (a project's: /rinc/cache/rinc/projects/chord.rioi) */
  int n = (int)strlen(name), project = n > 1 && name[n - 1] == rinc_PROJECT;
  return snprintf(path, cap, "/rinc/cache/rinc/%s/%.*s.rioi", project ? "projects" : "apps", project ? n - 1 : n, name) < (int)cap;
}
void rinc_cacheDrop(const char *name) {
  char path[96]; int i;
  for (i = 0; i < rinc_checkedCount && i < (int)(sizeof rinc_checked / sizeof *rinc_checked); i++) if (!strcmp(rinc_checked[i].name, name)) rinc_checked[i].name[0] = 0;
  if (rinc_fs && rinc_cachePath(name, path, sizeof path)) rinc_fs->remove(path);
}
static int rinc_readAll(void *ud, void *bytes, uint32_t n) {
  char *p = (char *)bytes; int got;
  (void)ud;
  while (n) {
    if ((got = rinc_fs->read(p, n > 0x4000 ? 0x4000 : (int)n)) <= 0) return 1;
    p += got; n -= (uint32_t)got;
  }
  return 0;
}
static int rinc_writeAll(void *ud, const void *bytes, uint32_t n) { (void)ud; return n && rinc_fs->write((const char *)bytes, (int)n) != (int)n; }
static void rinc_cacheHead(uint8_t *head, uint32_t len, const uint32_t *hash, uint32_t imageLen) {
  uint32_t w[7]; w[0] = len; w[1] = hash[0]; w[2] = hash[1]; w[3] = rinc_memFree; w[4] = rinc_memNative; w[5] = imageLen; w[6] = (uint32_t)rinc_srcCount;
  memset(head, 0, rinc_CACHE_HEAD);
  memcpy(head, rinc_CACHE_MAGIC, 8);
  memcpy(head + 8, rinc_buildId, strlen(rinc_buildId) < 32 ? strlen(rinc_buildId) : 32);
  memcpy(head + 40, w, sizeof w);
}
/* a file's length and hash, read a piece at a time: 0, or -1 if it isn't there */
static int rinc_hashFile(const char *path, uint32_t *len, uint32_t *h) {
  uint64_t x = 0xcbf29ce484222325ull; char chunk[128]; int got, i; uint32_t n = 0;
  if (!rinc_fs || rinc_fs->open(path, 0)) return -1;
  while ((got = rinc_fs->read(chunk, sizeof chunk)) > 0) {
    for (i = 0; i < got; i++) x = (x ^ (uint8_t)chunk[i]) * 0x100000001b3ull;
    n += (uint32_t)got;
  }
  rinc_fs->close();
  *len = n; h[0] = (uint32_t)x; h[1] = (uint32_t)(x >> 32);
  return got < 0 ? -1 : 0;
}
/* the app's cached image, if it's this source's (len, hash), loaded: 0; else -1 (nothing loaded, or a
   failed load: the vm needs starting again) or -2 (no image of it: nothing touched). Its other files
   are checked too (into scratch, the app space, which is free: the main source is at its top), unless
   trusted (checked already) */
static int rinc_cacheLoad(rio_Vm *vm, const char *name, uint32_t len, const uint32_t *hash, uint8_t *scratch, uint32_t room, int trusted) {
  char path[96], file[64]; uint8_t want[rinc_CACHE_HEAD], head[rinc_CACHE_HEAD]; uint32_t imageLen, files, i, at = 0, w[3], flen, fh[2]; int res;
  if (!rinc_fs || !rinc_cachePath(name, path, sizeof path) || rinc_fs->open(path, 0)) return -2;
  rinc_srcCount = 0;
  rinc_cacheHead(want, len, hash, 0);
  if (rinc_readAll(0, head, sizeof head) || memcmp(head, want, rinc_CACHE_KEY)) { rinc_fs->close(); return -2; }
  memcpy(&imageLen, head + rinc_CACHE_HEAD - 8, 4);
  if (!imageLen) { rinc_fs->close(); return -3; } /* (this source seen once already: no image yet) */
  memcpy(&files, head + rinc_CACHE_HEAD - 4, 4);
  for (i = 0; i < files; i++) { /* (each other file: noted, in scratch) */
    uint8_t n;
    if (at + 12 + 64 > room || rinc_readAll(0, scratch + at, 12) || rinc_readAll(0, &n, 1) || n > 51 || rinc_readAll(0, scratch + at + 12, (uint32_t)((n + 4) & ~3) - 1)) { rinc_fs->close(); return -2; }
    scratch[at + 12 + n] = 0;
    at += 12 + 64;
  }
  if (!trusted && files) { /* (checked, each against what's there now: one file open at a time) */
    rinc_fs->close();
    for (i = 0; i < files; i++) {
      memcpy(w, scratch + i * 76, 12);
      snprintf(file, sizeof file, "/rinc/%s", (char *)scratch + i * 76 + 12);
      if (rinc_hashFile(file, &flen, fh) || flen != w[0] || fh[0] != w[1] || fh[1] != w[2]) return -2;
    }
    if (rinc_fs->open(path, 0) || rinc_readAll(0, head, sizeof head)) return -2;
    for (i = 0; i < files; i++) { uint8_t n; if (rinc_readAll(0, scratch, 13) || rinc_readAll(0, scratch, (uint32_t)((scratch[12] + 4) & ~3) - 1)) { rinc_fs->close(); return -2; } (void)n; }
  }
  res = rio_readImage(vm, rinc_readAll, 0, imageLen);
  rinc_fs->close();
  if (!res) { memcpy(&rinc_memFree, head + rinc_CACHE_KEY, 4); memcpy(&rinc_memNative, head + rinc_CACHE_KEY + 4, 4); rinc_memKnown = 1; }
  return res ? -1 : 0;
}
/* this source seen: its header alone (no image), so a start of it again saves its image */
static void rinc_cacheSeen(const char *name, uint32_t len, const uint32_t *hash) {
  char path[96]; uint8_t head[rinc_CACHE_HEAD];
  if (!rinc_fs || !rinc_cachePath(name, path, sizeof path) || rinc_fs->open(path, 1)) return;
  rinc_cacheHead(head, len, hash, 0);
  memset(head + rinc_CACHE_HEAD - 4, 0, 4); /* (no files more) */
  if (rinc_writeAll(0, head, sizeof head) | rinc_fs->close()) rinc_fs->remove(path);
}
/* the app just compiled, its image cached: or none (a half-written one taken away) */
static void rinc_cacheSave(rio_Vm *vm, const char *name, uint32_t len, const uint32_t *hash) {
#ifdef rio_NO_COMPILER
  (void)vm; (void)name; (void)len; (void)hash;
#else
  char path[96]; uint8_t head[rinc_CACHE_HEAD], entry[64]; uint32_t imageLen = rio_saveImage(vm, 0, 0); int bad, i;
  for (i = 0; i < rinc_srcCount; i++) /* (each other file: read to its end, hashed, and its path fits) */
    if (rinc_srcFiles[i].host || !rinc_srcFiles[i].ended || strlen(rinc_srcPath(&rinc_srcFiles[i]) + 6) > 51) rinc_srcLost = 1;
  if (!rinc_fs || !imageLen || rinc_srcLost || !rinc_cachePath(name, path, sizeof path) || rinc_fs->open(path, 1)) return; /* (lost: not all its files noted, so none) */
  rinc_cacheHead(head, len, hash, imageLen);
  bad = rinc_writeAll(0, head, sizeof head);
  for (i = 0; i < rinc_srcCount && !bad; i++) { /* (the other files read: /rinc/ left off) */
    const rinc_Reader *r = &rinc_srcFiles[i]; uint32_t w[3]; uint8_t n = (uint8_t)strlen(rinc_srcPath(r) + 6);
    w[0] = r->hashed; w[1] = (uint32_t)r->x; w[2] = (uint32_t)(r->x >> 32);
    memset(entry, 0, sizeof entry); entry[0] = n; memcpy(entry + 1, rinc_srcPath(r) + 6, n);
    bad = rinc_writeAll(0, w, sizeof w) || rinc_writeAll(0, entry, (uint32_t)((n + 4) & ~3));
  }
  bad = bad || rio_writeImage(vm, rinc_writeAll, 0) != imageLen;
  if (rinc_fs->close() || bad) rinc_fs->remove(path);
#endif
}
static void rinc_checkedAdd(const char *name, uint32_t len, const uint32_t *hash) {
  int i;
  for (i = 0; i < rinc_checkedCount && strcmp(rinc_checked[i].name, name); i++) {}
  if (i == rinc_checkedCount) {
    if (rinc_checkedCount < (int)(sizeof rinc_checked / sizeof *rinc_checked)) rinc_checkedCount++;
    else { i = rinc_checkedNext; rinc_checkedNext = (rinc_checkedNext + 1) % rinc_checkedCount; }
  }
  snprintf(rinc_checked[i].name, sizeof rinc_checked[i].name, "%s", name);
  rinc_checked[i].len = len; rinc_checked[i].hash[0] = hash[0]; rinc_checked[i].hash[1] = hash[1];
}

int rinc_appStart(rio_Vm *vm, void *space, uint32_t size, const char *name) {
  char path[96]; const char *src = 0; const rinc_App *b = 0;
  uint32_t hash[2], len = 0; int i, res, stored = 0;
#ifndef rio_NO_COMPILER
  rinc_hostFolder[0] = 0; /* (an app from storage or the bundle: its files from there, not the host's, after an app from the host's) */
  if (strchr(name, '/')) { /* (app/file: its app's files beside it; compiled each time, not cached) */
    if (!rinc_runPath(name, rinc_loadApp, sizeof rinc_loadApp, path, sizeof path) || rinc_readFile(path, 0, 0, &len)) { rinc_appFail(name, ": no file of this name in its app"); return -1; }
    return rinc_appLoad(vm, space, size, name, 0, 0, 0, path, 0) || rinc_appGo(vm, name);
  }
#endif
  snprintf(rinc_loadApp, sizeof rinc_loadApp, "%s", name); /* (its own files: in its folder) */
  if (rinc_cacheTrust)
    for (i = 0; i < rinc_checkedCount; i++)
      if (!strcmp(rinc_checked[i].name, name)) {
        if (!(res = rinc_cacheLoad(vm, name, rinc_checked[i].len, rinc_checked[i].hash, (uint8_t *)space, size, 1))) return rinc_appGo(vm, name);
        if (res == -1 && rinc_start(vm, space, size, rinc_put)) { rinc_appFail(name, ": can't start rio"); return -1; }
        break;
      }
  b = rinc_bundled(name); /* (the bundle's first: one in storage of the same name, an older install's, say, doesn't take its place) */
#ifndef rio_NO_COMPILER /* (no compiler: bundled images only) */
  if (!b) stored = rinc_appPath(name, path, sizeof path) && !rinc_hashFile(path, &len, hash); /* (its source: read through once, to tell its image) */
  rinc_phaseAt(0);
#endif
  if (!stored && !b) { rinc_appFail(name, ": no app of this name"); return -1; }
  if (b && b->image) return rinc_appRun(vm, space, size, name, b->data, b->len, b->data);
  if (b) { src = b->data; len = rinc_appLen(b); rinc_hash(src, len, hash); }
  if (!(res = rinc_cacheLoad(vm, name, len, hash, (uint8_t *)space, size, 0))) {
    rinc_checkedAdd(name, len, hash);
    return rinc_appGo(vm, name);
  }
  if (res == -1 && rinc_start(vm, space, size, rinc_put)) { rinc_appFail(name, ": can't start rio"); return -1; } /* (a load that failed part way) */
  if (rinc_appLoad(vm, space, size, name, src, len, 0, b ? 0 : path, 0)) return -1;
  rinc_phaseAt(1);
  if (!b) { /* (its source changed while it compiled: no image of it) */
    const rinc_Reader *m = &rinc_srcFiles[rinc_SRC_FILES];
    if (!m->ended || m->hashed != len || (uint32_t)m->x != hash[0] || (uint32_t)(m->x >> 32) != hash[1]) return rinc_appGo(vm, name);
  }
  if (res == -3 || name[strlen(name) - 1] != rinc_PROJECT) rinc_cacheSave(vm, name, len, hash); /* (an app, or a project started before, unchanged: its image kept) */
  else rinc_cacheSeen(name, len, hash);
  rinc_phaseAt(2);
  rinc_checkedAdd(name, len, hash);
  return rinc_appGo(vm, name);
}
int rinc_gameFrame(rio_Vm *vm) {
  static uint16_t wasButtons;
  int res;
  double t0;
  uint16_t pressed = (uint16_t)(rinc_buttons & ~wasButtons);
  wasButtons = rinc_buttons;
  if (pressed & rinc_Button_rb) rinc_textKey(9); /* (a controller's RB and LB type Tab and Shift+Tab too) */
  if (pressed & rinc_Button_lb) rinc_textKey(9 | rinc_Mod_shift);
  rinc_pointerFrame();
  rinc_logTick();
  if (!rinc_game) return 1;
#ifdef rio_METER
  if (rinc_boardSpeed && rinc_boardOwe > 0) { rinc_boardOwe--; return 0; } /* (the board, still busy with the frame before) */
#endif
  t0 = rinc_clock();
  rinc_holdAsked = 0;
  res = rinc_frame(vm);
  rinc_frameHeld = rinc_holdAsked && !rinc_frameHeld && res == 0; /* (held: not shown; never two in a row) */
  rinc_perfNote(rinc_msSince(t0)); /* (for the performance strip) */
#ifdef rio_METER
  if (rinc_boardSpeed) rinc_boardFrameEnd();
#endif
  if (res != 0) { /* an error, or no update or draw any more */
    rinc_game = 0; rinc_showLog = 1; rinc_audioReset(); rinc_consoleClear(rinc_themeColor(0));
    if (res < 0) rinc_keepError(vm, rinc_appRef);
    rinc_say(res < 0 ? rio_error(vm) : "nothing to run: define update* or draw*");
    rinc_back();
  }
  return res;
}

/* the command list (docs/spec/apps.md#its-commands): the app's (its commandList*, pc.Command each), then
   Rinc's own, narrowed by what's typed; a pick types its key for the app (or does what the system key
   would). Up and down (and the d-pad, Page Up and Down) move, Enter picks (a controller's A), Esc
   closes (B), a click picks one, and one outside closes it. While it's up, the app waits */
typedef struct { rio_View label, keys; int32_t key; } rinc_Command; /* (pc.Command's layout) */
typedef char rinc_Command_size[sizeof(rinc_Command) == 20 ? 1 : -1];
#define rinc_SYS_SHIFT 0x40000000 /* (a system command's bit with Shift held: Sys+Shift+R) */
static const struct { const char *label, *keys; int bit; } rinc_sysCommands[] = {
  {"Home", "Sys+Esc", rinc_SysKey_esc}, {"Switch apps", "Sys+Tab", rinc_SysKey_tab}, {"This app's help", "Sys+H", rinc_SysKey_h},
  {"This app's log", "Sys+O", rinc_SysKey_o}, {"Back to the app before", "Sys+Q", rinc_SysKey_q},
  {"This app again, as it was left", "Sys+R", rinc_SysKey_r}, {"This app from scratch: what it kept dropped", "Sys+Shift+R", rinc_SysKey_r | rinc_SYS_SHIFT},
  {"Performance strip, shown or not", "Sys+M", rinc_SysKey_m},
  {"Sleep: the display rests", "Sys+L", rinc_SysKey_l}, {"The whole display, or not", "Sys+Enter", rinc_SysKey_enter},
  {"This app's memory: how much is free", "", -3},
  {"The stick: a new, empty one", "", -1}, {"The stick: download it, as a zip", "", -2}}; /* (the stick's: last, where the platform has rinc_stickSave) */
#define rinc_SYS_COMMANDS ((int)(sizeof rinc_sysCommands / sizeof rinc_sysCommands[0])) /* (all: the stick's two shown only with rinc_stickSave) */
void (*rinc_stickSave)(const uint8_t *zip, uint32_t size, const char *name);
void (*rinc_stickStats)(char *said, size_t cap);
/* the stick's commands (plans/drives.md): 1 a new, empty one; 2 it, downloaded as a zip */
static void rinc_stickCommand(int which) {
  uint32_t size; uint8_t *zip; const char *name = rinc_stickIn();
  if (which == 3) { /* (not the stick's: the app's memory, free running, as compiled) */
    char said[64];
    if (!rinc_memKnown) { rinc_noticeSay("Memory: not known for ", rinc_appRef); return; }
    snprintf(said, sizeof said, "%lu bytes free, native %lu", (unsigned long)rinc_memFree, (unsigned long)rinc_memNative);
    rinc_noticeSay("Memory: ", said);
    return;
  }
  if (which == 1) { rinc_stickNew("stick.zip"); rinc_noticeSay("A new, empty stick: ", "/stick"); return; }
  if (!name) { rinc_noticeSay("No stick in", ""); return; }
  if (!(zip = rinc_stickZipped(&size))) { rinc_noticeSay("Can't make the stick's zip", ""); return; }
  rinc_stickSave(zip, size, *name ? name : "stick.zip");
  free(zip);
  rinc_noticeSay("Downloaded: ", *name ? name : "stick.zip");
}
#define rinc_APP_COMMANDS 240 /* (an index of each shown is a byte: these and Rinc's own) */
#define rinc_CMD_ROWS 16
/* the app's, read where it gave them, in its memory, text and all (the app waits while the list is up, so
   they're as it gave them), Rinc's own after them */
static uint32_t rinc_cmdAt;
static rio_Vm *rinc_cmdVm;
static rinc_Command rinc_cmdApp(int i) {
  rinc_Command c;
  memcpy(&c, rinc_cmdVm->mem + rinc_cmdAt + (uint32_t)i * sizeof c, sizeof c);
  return c;
}
static uint8_t rinc_cmdShown[rinc_APP_COMMANDS + rinc_SYS_COMMANDS];
static int rinc_cmdAppCount, rinc_cmdCount, rinc_cmdOn, rinc_cmdNShown, rinc_cmdPick, rinc_cmdFilterLen, rinc_cmdButtons, rinc_cmdRepeat, rinc_cmdClicked;
static char rinc_cmdFilter[24];
/* command i's label or keys (keys: 1), as text and its length, as much as shows (most) */
/* a command's label or keys, at most most long: an app's label as it's shown, its & left out (an Alt
   letter's, the ui library's: "&Save" is Save, and && an &), into a buffer of the list's own */
static char rinc_cmdLabel[64];
static const char *rinc_cmdText(int i, int keys, int most, int *len) {
  const char *s; int n;
  if (i < rinc_cmdAppCount) {
    rinc_Command c = rinc_cmdApp(i);
    rio_View v = keys ? c.keys : c.label;
    s = (const char *)rio_viewBytes(rinc_cmdVm, v); n = s ? (int)v.len : 0;
    if (!keys && s) {
      int k, out = 0;
      for (k = 0; k < n && out < (int)sizeof rinc_cmdLabel; k++) {
        if (s[k] == '&' && k + 1 < n && s[k + 1] == '&') k++; /* (&&: an &) */
        else if (s[k] == '&') continue;
        rinc_cmdLabel[out++] = s[k];
      }
      s = rinc_cmdLabel; n = out;
    }
  } else {
    s = keys ? rinc_sysCommands[i - rinc_cmdAppCount].keys : rinc_sysCommands[i - rinc_cmdAppCount].label; n = (int)strlen(s);
  }
  *len = n < most ? n : most;
  return s;
}
static int rinc_cmdKeyOf(int i) { return i < rinc_cmdAppCount ? (rinc_cmdApp(i).key < 0 ? 0 : rinc_cmdApp(i).key) : -rinc_sysCommands[i - rinc_cmdAppCount].bit; }
static int rinc_cmdHas(int i) { /* (each word typed, anywhere in its label, any case: "delete line" finds "Delete the lines") */
  int n, k, j, w = 0; const char *s = rinc_cmdText(i, 0, 64, &n);
  while (w < rinc_cmdFilterLen) {
    int len, found = 0;
    while (w < rinc_cmdFilterLen && rinc_cmdFilter[w] == ' ') w++;
    for (len = 0; w + len < rinc_cmdFilterLen && rinc_cmdFilter[w + len] != ' '; len++) {}
    if (!len) break;
    for (j = 0; j + len <= n && !found; j++) {
      for (k = 0; k < len && tolower((unsigned char)s[j + k]) == tolower((unsigned char)rinc_cmdFilter[w + k]); k++) {}
      found = k == len;
    }
    if (!found) return 0;
    w += len;
  }
  return 1;
}
static void rinc_cmdNarrow(void) {
  int i;
  rinc_cmdNShown = 0;
  for (i = 0; i < rinc_cmdCount; i++) if (rinc_cmdHas(i)) rinc_cmdShown[rinc_cmdNShown++] = (uint8_t)i;
  if (rinc_cmdPick >= rinc_cmdNShown) rinc_cmdPick = rinc_cmdNShown - 1;
  if (rinc_cmdPick < 0) rinc_cmdPick = 0;
}
static int rinc_cmdZoom; /* (the app's screen mode under it: full while it's up, the app's image made full size) */
static void rinc_cmdClose(void) {
  rinc_cmdOn = 0; rinc_cmdSettle = 1; rinc_colorListOn = rinc_colorListWanted;
  if (rinc_cmdZoom) { rinc_zoomIn(rinc_cmdZoom); rinc_setZoom(rinc_cmdZoom); rinc_cmdZoom = 0; }
}
static void rinc_cmdReset(void) { rinc_cmdOn = 0; rinc_colorListOn = rinc_colorListWanted; rinc_cmdZoom = 0; rinc_cmdWanted = 0; rinc_audioHeld = 0; }
/* the list asked for (the system key with P, a controller's Back, pc.showCommands): opened at the app's
   next frame, or closed if it's up (rinc_frame). What was typed before it was asked for is the app's, the
   rest the list's: typedTo is where in the typing that falls, kept, and as it opens what's waiting from
   before it is set aside. Asked from outside the app's typing (the system key, Back), that's all typed
   so far (a game that reads no keys leaves them waiting); by the app (its own key for it), what it's read */
static int rinc_cmdTypedTo;
static void rinc_cmdAsk(int typedTo) { rinc_cmdWanted = 1; rinc_cmdTypedTo = typedTo; }
static uint16_t rinc_allButtons(void); /* (each player's buttons together: below) */
/* the list opened over the app: what it changes of the app's (its screen mode, what's typed for it) kept
   or set aside here, only as it goes from closed to open, and given back as it closes (rinc_cmdClose) */
static int rinc_cmdOpen(rio_Vm *vm) { /* (the app's, asked now: -1 if that stopped with an error) */
  int fn = rio_findProc(vm, "commandList");
  if (rinc_cmdOn) return 0; /* (open already: nothing kept again, which would keep the list's own) */
  rinc_cmdAppCount = 0; rinc_cmdVm = vm;
  if (fn >= 0) {
    rio_Val *r; uint32_t at, n;
    if (rio_call(vm, fn)) return -1;
    r = rio_procResult(vm, fn); at = r[0].u; n = r[1].u;
    if (n > rinc_APP_COMMANDS) {
      char say[96];
      snprintf(say, sizeof say, "commandList: %u commands, more than the list's %d (the rest left out)\r\n", (unsigned)n, rinc_APP_COMMANDS);
      rinc_say(say);
      n = rinc_APP_COMMANDS;
    }
    if (at <= vm->memSize && n * sizeof(rinc_Command) <= vm->memSize - at) {
      rinc_cmdAt = at;
      rinc_cmdAppCount = (int)n;
    }
  }
  rinc_cmdCount = rinc_cmdAppCount + rinc_SYS_COMMANDS - (rinc_stickSave ? 0 : 2);
  rinc_cmdFilterLen = rinc_cmdPick = 0;
  rinc_cmdNarrow();
  rinc_cmdButtons = rinc_allButtons(); rinc_cmdClicked = rinc_pointerHeld; /* (held already: not presses) */
  { /* (what was typed before it was asked for and is waiting still: the app's, set aside, not the list's) */
    int before = (rinc_cmdTypedTo - rinc_typed.tail + rinc_TEXT_CAP) % rinc_TEXT_CAP, waiting = (rinc_typed.head - rinc_typed.tail + rinc_TEXT_CAP) % rinc_TEXT_CAP;
    if (before <= waiting) rinc_typed.tail = rinc_cmdTypedTo;
  }
  rinc_cmdOn = 1; rinc_colorListOn = 0;
  if ((rinc_cmdZoom = rinc_zoom)) { rinc_zoomOut(rinc_zoom); rinc_setZoom(0); } /* (drawn over at full size) */
  return 0;
}
static void rinc_cmdRun(int i) { /* (a pick: its key typed for the app, or the system key's) */
  int key = rinc_cmdKeyOf(i);
  if (i >= rinc_cmdAppCount && rinc_sysCommands[i - rinc_cmdAppCount].bit < 0) { rinc_cmdClose(); rinc_stickCommand(-rinc_sysCommands[i - rinc_cmdAppCount].bit); return; }
  rinc_cmdClose();
  if (key > 0) { /* (first, before anything typed after it; as it is: no lock adds to it) */
    int before = (rinc_typed.tail + rinc_TEXT_CAP - 1) % rinc_TEXT_CAP;
    if (before != rinc_typed.head) { rinc_typed.q[before] = key; rinc_typed.tail = before; }
  } else if (key < 0 && rinc_sysDo(-key & ~rinc_SYS_SHIFT, -key & rinc_SYS_SHIFT ? 1 : 0, 0)) rinc_launch = 1;
}
static void rinc_cmdMove(int by) {
  rinc_cmdPick += by;
  if (rinc_cmdPick >= rinc_cmdNShown) rinc_cmdPick = rinc_cmdNShown - 1;
  if (rinc_cmdPick < 0) rinc_cmdPick = 0;
}
static void rinc_cmdKey(int c) {
  int k = c & rinc_KEY_MASK;
  if (c == 27) rinc_cmdClose();
  else if (k == 13) { if (rinc_cmdNShown) rinc_cmdRun(rinc_cmdShown[rinc_cmdPick]); }
  else if (k == 8) { if (rinc_cmdFilterLen) rinc_cmdFilterLen--; rinc_cmdNarrow(); }
  else if (c >= 32 && c < 127) { if (rinc_cmdFilterLen < (int)sizeof rinc_cmdFilter - 1) rinc_cmdFilter[rinc_cmdFilterLen++] = (char)c; rinc_cmdPick = 0; rinc_cmdNarrow(); }
  else if (!(c & rinc_Mod_alt) && k == rinc_Key_up && !(rinc_buttons & rinc_Button_up)) rinc_cmdMove(-1); /* (an arrow typed, not held: held, it's a button, below) */
  else if (!(c & rinc_Mod_alt) && k == rinc_Key_down && !(rinc_buttons & rinc_Button_down)) rinc_cmdMove(1);
  else if (k == 9) rinc_cmdMove(c & rinc_Mod_shift ? -1 : 1);
  else if (k == rinc_Key_pageUp) rinc_cmdMove(-(rinc_CMD_ROWS - 1));
  else if (k == rinc_Key_pageDown) rinc_cmdMove(rinc_CMD_ROWS - 1);
  else if (k == rinc_Key_home) rinc_cmdMove(-rinc_cmdNShown);
  else if (k == rinc_Key_end) rinc_cmdMove(rinc_cmdNShown);
}
static void rinc_cmdBox(int x, int y, int w, int h, int c) {
  int j;
  for (j = y; j < y + h && j < rinc_H; j++) if (j >= 0) memset(&rinc_screen[j][x], c, (size_t)w);
}
static void rinc_cmdPrint(const char *s, int n, int x, int y, int c) { /* (n characters of s: what isn't text, as ?) */
  for (; n > 0; s++, n--, x += 6) rinc_char(*s >= 32 && *s < 127 ? (unsigned char)*s : '?', x, y, c, -1);
}
#define rinc_CMD_X 30
#define rinc_CMD_Y 20
#define rinc_CMD_W 260
static void rinc_cmdFrame(void) {
  int c, i, step = 0, from, all = rinc_allButtons(), held = all & (rinc_Button_up | rinc_Button_down), click = rinc_pointerHeld & ~rinc_cmdClicked & 1,
      pressed = all & ~rinc_cmdButtons;
  while (rinc_cmdOn && (c = rinc_dequeue(&rinc_typed)) >= 0) {
    if (c == rinc_KEY_LIST) { rinc_cmdClose(); break; } /* (Ctrl+Shift+P again: closed, as Sys+P) */
    rinc_cmdKey(c);
  }
  if (!rinc_cmdOn) return;
  if (pressed & rinc_Button_b) { rinc_cmdClose(); return; } /* (any controller's: B closes it, A picks) */
  if ((pressed & rinc_Button_a) && rinc_cmdPick < rinc_cmdNShown) { rinc_cmdButtons = all; rinc_cmdRun(rinc_cmdShown[rinc_cmdPick]); return; }
  /* up and down held (the d-pad's too): a step a press, then more while it's held */
  if (held != (rinc_cmdButtons & (rinc_Button_up | rinc_Button_down))) { rinc_cmdRepeat = 15; step = held ? 1 : 0; }
  else if (held && --rinc_cmdRepeat == 0) { rinc_cmdRepeat = 4; step = 1; }
  if (step) rinc_cmdMove(held & rinc_Button_up ? -1 : 1);
  rinc_cmdButtons = all;
  rinc_cmdClicked = rinc_pointerHeld;
  from = rinc_cmdPick - rinc_CMD_ROWS + 1 > 0 ? rinc_cmdPick - rinc_CMD_ROWS + 1 : 0;
  if (click) { /* (a row: picked; outside the box: closed) */
    int px = (int)rinc_pointerX, py = (int)rinc_pointerY, row = (py - (rinc_CMD_Y + 32)) / 10;
    if (px < rinc_CMD_X || px >= rinc_CMD_X + rinc_CMD_W || py < rinc_CMD_Y || py >= rinc_CMD_Y + 36 + rinc_CMD_ROWS * 10) { rinc_cmdClose(); return; }
    if (py >= rinc_CMD_Y + 32 && from + row < rinc_cmdNShown) { rinc_cmdRun(rinc_cmdShown[from + row]); return; }
  }
  { /* drawn over the app's screen, as it was */
    int bar = rinc_themeColor(1), text = rinc_themeColor(2), soft = rinc_themeColor(3), dim = rinc_themeColor(4), accent = rinc_themeColor(6), pick = rinc_themeColor(8), back = rinc_themeColor(0);
    rinc_cmdBox(rinc_CMD_X, rinc_CMD_Y, rinc_CMD_W, 36 + rinc_CMD_ROWS * 10, bar);
    rinc_cmdPrint("Commands (type to narrow):", 26, rinc_CMD_X + 6, rinc_CMD_Y + 4, accent);
    rinc_cmdBox(rinc_CMD_X + 4, rinc_CMD_Y + 14, rinc_CMD_W - 8, 11, back);
    rinc_cmdPrint(rinc_cmdFilter, rinc_cmdFilterLen, rinc_CMD_X + 6, rinc_CMD_Y + 16, text);
    rinc_cmdBox(rinc_CMD_X + 6 + rinc_cmdFilterLen * 6, rinc_CMD_Y + 15, 1, 9, accent);
    for (i = 0; i < rinc_CMD_ROWS && from + i < rinc_cmdNShown; i++) {
      int k = rinc_cmdShown[from + i], y = rinc_CMD_Y + 32 + i * 10, kn, ln, on = from + i == rinc_cmdPick;
      const char *keys = rinc_cmdText(k, 1, 11, &kn), *label = rinc_cmdText(k, 0, (rinc_CMD_W - 16 - (kn ? kn * 6 + 6 : 0)) / 6, &ln);
      if (on) rinc_cmdBox(rinc_CMD_X + 4, y - 2, rinc_CMD_W - 8, 10, pick);
      rinc_cmdPrint(label, ln, rinc_CMD_X + 8, y, on ? text : soft);
      rinc_cmdPrint(keys, kn, rinc_CMD_X + rinc_CMD_W - 8 - kn * 6, y, on ? text : dim);
    }
    if (!rinc_cmdNShown) rinc_cmdPrint("No such command", 15, rinc_CMD_X + 8, rinc_CMD_Y + 32, rinc_themeColor(5));
  }
}

/* Print Screen: the screen as the app drew it, saved as /rinc/shots/<app>-<n>.png (the next n not taken),
   and a notice saying so */
static void rinc_shot(void) {
  char path[96]; int n;
  rinc_shotWanted = 0;
  if (rinc_fs) rinc_fs->mkdir("/rinc/shots");
  for (n = 1; n < 1000; n++) {
    snprintf(path, sizeof path, "/rinc/shots/%s-%d.png", rinc_appNow, n);
    if (!rinc_exists(path)) break;
  }
  rinc_pngStride = rinc_W; /* (the app's screen, as big as it is: its rows in the screen's) */
  rinc_pngTrue = rinc_colorListOn; /* (colour 0's list: in true colour) */
  if (n == 1000 || rinc_pngWrite(path, &rinc_screen[0][0], rinc_appW, rinc_appH, "", 0, 1, 0, 0, 0)) rinc_noticeSay("Can't save ", path + 6);
  else rinc_noticeSay("Saved ", path + 6);
  rinc_pngTrue = 0;
}
/* how long an app's frames take (the firmware console's frame says, since last asked): update's and draw's
   time, in microseconds, summed and at most, over the frames counted */
static double rinc_updSum, rinc_drawSum, rinc_updPeak, rinc_drawPeak, rinc_gapPeak, rinc_lastFrame;
static uint32_t rinc_framesTimed, rinc_framesSlow; /* (slow: update and draw over a 60th of a second) */
static int rinc_framesOf; /* (the app start they're of: rinc_appStarts) */
/* how long the app's frames took since it started or this was last asked (the firmware console's frame;
   rinc -board's, as it ends): a line, and the counts begun again */
void rinc_frameSummary(char *said, size_t cap) {
  int n = rinc_startTook > 0 ? snprintf(said, cap, "start: %lu ms, launch to first frame (hash %lu, compile %lu of which reading %lu, image saved %lu, image loaded %lu, top level %lu)\r\n",
                                        (unsigned long)(rinc_startTook * 1e3), (unsigned long)(rinc_phaseShown[0] * 1e3), (unsigned long)(rinc_phaseShown[1] * 1e3), (unsigned long)(rinc_phaseShown[5] * 1e3),
                                        (unsigned long)(rinc_phaseShown[2] * 1e3), (unsigned long)(rinc_phaseShown[3] * 1e3), (unsigned long)(rinc_phaseShown[4] * 1e3)) : 0;
  said += n; cap -= (size_t)n;
  if (rinc_memKnown) { /* (as compiled, this start or its cached image's: its memory, running) */
    n = snprintf(said, cap, "memory: %lu bytes free running, native code %lu\r\n", (unsigned long)rinc_memFree, (unsigned long)rinc_memNative);
    said += n; cap -= (size_t)n;
  }
  if (!rinc_framesTimed) snprintf(said, cap, "frame: none timed yet\r\n");
  else
    snprintf(said, cap, "frame: update %lu us (at most %lu), draw %lu us (at most %lu), over %lu frames, %lu slow; frames at most %lu us apart\r\n",
             (unsigned long)(rinc_updSum * 1e6 / rinc_framesTimed), (unsigned long)(rinc_updPeak * 1e6), (unsigned long)(rinc_drawSum * 1e6 / rinc_framesTimed), (unsigned long)(rinc_drawPeak * 1e6), (unsigned long)rinc_framesTimed, (unsigned long)rinc_framesSlow, (unsigned long)(rinc_gapPeak * 1e6));
  rinc_updSum = rinc_drawSum = rinc_updPeak = rinc_drawPeak = rinc_gapPeak = rinc_lastFrame = 0; rinc_framesTimed = rinc_framesSlow = 0;
}
/* each player's buttons together: the command list's, which any controller works */
static uint16_t rinc_allButtons(void) {
  uint16_t b = rinc_buttons; int p;
  for (p = 1; p < rinc_PLAYERS; p++) b |= rinc_playerButtons[p];
  return b;
}
/* each frame, before the app's: a controller's Back (a SNES pad's Select), any player's, opens the
   command list (or closes it: a pause, with Rinc's commands, Home first, there for a controller); the
   app doesn't get it, and Start is the app's own, for its pause and its menus */
static void rinc_playersFrame(void) {
  static int was;
  int p, back = (rinc_allButtons() & rinc_Button_back) != 0;
  if (back && !was) rinc_cmdAsk(rinc_typed.head); /* (opened, or closed if it's up: rinc_frame) */
  was = back;
  rinc_buttons &= (uint16_t)~rinc_Button_back;
  for (p = 1; p < rinc_PLAYERS; p++) rinc_playerButtons[p] &= (uint16_t)~rinc_Button_back;
}
int rinc_frame(rio_Vm *vm) {
  int u = rio_findProc(vm, "update"), d = rio_findProc(vm, "draw");
  double t0, t1, t2;
  /* the left stick pushed well over also counts as the arrows, as on PICO-8 (but not in pointer mode:
     there it moves the pointer) */
  if (rinc_pointerMode != 1) {
    if (rinc_axes[0] < -16000) rinc_buttons |= rinc_Button_left;
    if (rinc_axes[0] > 16000) rinc_buttons |= rinc_Button_right;
    if (rinc_axes[1] < -16000) rinc_buttons |= rinc_Button_up;
    if (rinc_axes[1] > 16000) rinc_buttons |= rinc_Button_down;
  }
  { int p; /* (the other players' too) */
    for (p = 1; p < rinc_PLAYERS; p++) {
      const int16_t *x = rinc_playerAxes[p];
      rinc_playerButtons[p] |= (uint16_t)((x[0] < -16000 ? rinc_Button_left : 0) | (x[0] > 16000 ? rinc_Button_right : 0) |
                                          (x[1] < -16000 ? rinc_Button_up : 0) | (x[1] > 16000 ? rinc_Button_down : 0));
    }
  }
  rinc_buttons |= rinc_typedButtons & (rinc_lettersAsButtons() ? 0xff : 15); /* (held over serial: above) */
  if (vm != &rinc_nest) rinc_playersFrame();
  if (vm != &rinc_nest) { /* (what was held as the app started, the press that started it, not its till let go: let go
                             for rinc_QUIET frames, so a worn button's bounce, up a frame and down again, isn't a press) */
    int i; static uint8_t quiet[16];
    for (i = 0; i < 16; i++) {
      quiet[i] = rinc_buttons >> i & 1 ? 0 : (uint8_t)(quiet[i] < 255 ? quiet[i] + 1 : 255);
      if (quiet[i] >= rinc_QUIET) rinc_startButtons &= (uint16_t)~(1 << i);
    }
    for (i = 0; i < 32; i++) rinc_startKeys[i] &= rinc_keysHeld[i];
    for (i = 1; i < rinc_PLAYERS; i++) rinc_startOthers[i] &= rinc_playerButtons[i];
  }
  if (vm != &rinc_nest) { /* (btnp's: each player's buttons, the frames each has been held, counted as each frame starts) */
    int i, p; double now = rinc_clock();
    for (p = 0; p < rinc_PLAYERS; p++) {
      uint16_t b = p ? rinc_playerButtons[p] : rinc_buttons;
      for (i = 0; i < 16; i++) rinc_heldFor[p][i] = b >> i & 1 ? (uint16_t)(rinc_heldFor[p][i] < 60000 ? rinc_heldFor[p][i] + 1 : 60000) : 0;
      for (i = 0; i < 13; i++) if (rinc_heldFor[p][i] == 1 && (rinc_playerHeld(p) >> i & 1) && !rinc_cmdOn) rinc_pressSeen(i, p, now); /* (pc.pressTime's: not one held as the app started) */
    }
  }
  if (u < 0 && d < 0) return 1;
  if (vm != &rinc_nest) { /* (the command list: while it's up, the app waits) */
    if (rinc_cmdWanted) { /* (asked for: opened, or closed if it's up, whatever asks: Sys+P, Back, the app) */
      rinc_cmdWanted = 0;
      if (rinc_cmdOn) rinc_cmdClose();
      else if (rinc_cmdOpen(vm)) return -1;
    }
    rinc_audioHeld = rinc_cmdOn; /* (the app's sound held while the list's up, as the app is) */
    if (rinc_cmdOn) { rinc_cmdFrame(); if (rinc_shotWanted) rinc_shot(); return 0; } /* (Print Screen: the list too) */
    static int settleQuiet; /* (the command list's buttons and click, held as it closed: the app's once all are let go, for rinc_QUIET frames) */
    settleQuiet = rinc_buttons || rinc_pointerHeld ? 0 : settleQuiet + 1;
    if (rinc_cmdSettle && settleQuiet >= rinc_QUIET) rinc_cmdSettle = 0;
  }
  if (vm != &rinc_nest) rinc_tmReset(), rinc_drawReset(); /* (each frame's start: plain, the whole screen, no colour table, so a transform, clip, target or table not put back reaches no further) */
  t0 = rinc_clock();
  if (u >= 0 && rio_call(vm, u)) return -1;
  t1 = rinc_clock();
  if (d >= 0 && rio_call(vm, d)) return -1;
  t2 = rinc_clock();
  if (vm != &rinc_nest) { /* (a frame without key(): what's typed isn't the app's, not kept) */
    if (!rinc_keyAsked && !rinc_cmdWanted) { /* (Ctrl+Shift+P waiting, in an app reading no keys: as Sys+P, at once) */
      int i;
      for (i = rinc_typed.tail; i != rinc_typed.head; i = (i + 1) % rinc_TEXT_CAP)
        if (rinc_typed.q[i] == rinc_KEY_LIST) { rinc_cmdAsk((i + 1) % rinc_TEXT_CAP); break; }
    }
    rinc_keyIdle = rinc_keyAsked || rinc_cmdWanted ? 0 : rinc_keyIdle + 1;
    if (rinc_keyIdle >= 2) rinc_typed.tail = rinc_typed.head;
    rinc_keyAsked = 0;
  }
  if (vm != &rinc_nest) {
    if (rinc_framesOf != rinc_appStarts) { /* (another app: counted from its first frame, after its loading, the app before's left out) */
      rinc_framesOf = rinc_appStarts;
      rinc_startTook = rinc_beganAt > 0 ? t0 - rinc_beganAt : 0;
      { int k; double at = rinc_beganAt; /* (each phase's share; one skipped (a cached image: no compile) counts 0) */
        for (k = 0; k < 4; k++) { rinc_phaseShown[k] = rinc_phase[k] > 0 ? rinc_phase[k] - at : 0; if (rinc_phase[k] > 0) at = rinc_phase[k]; }
        rinc_phaseShown[4] = t0 - at; rinc_phaseShown[5] = rinc_readTook; }
      rinc_updSum = rinc_drawSum = rinc_updPeak = rinc_drawPeak = rinc_gapPeak = rinc_lastFrame = 0; rinc_framesTimed = rinc_framesSlow = 0;
    }
    rinc_updSum += t1 - t0; rinc_drawSum += t2 - t1; rinc_framesTimed++;
    if (t2 - t0 > 1.0 / 60) rinc_framesSlow++;
    if (rinc_lastFrame > 0 && t0 - rinc_lastFrame > rinc_gapPeak) rinc_gapPeak = t0 - rinc_lastFrame; /* (from one frame's start to the next's) */
    rinc_lastFrame = t0;
    if (t1 - t0 > rinc_updPeak) rinc_updPeak = t1 - t0;
    if (t2 - t1 > rinc_drawPeak) rinc_drawPeak = t2 - t1;
  }
  if (rinc_shotWanted) rinc_shot();
  return 0;
}

#ifndef rio_NO_COMPILER /* (a vm that only runs images has no REPL) */
/* the REPL: lines gather until rio has a complete input; a blank line gives up on an unfinished one.
   The line being typed can be edited anywhere: left and right, Home and End (or Ctrl-A, Ctrl-E),
   Backspace and Delete, and up and down go back through the lines typed before. It's in a little
   color as it's typed: keywords, constants (numbers and strings), comments. Each next line of an unfinished input starts
   indented (two spaces a step, as rio_replIndent says), end, else and case go a step back out once
   typed, and Backspace in the indent takes a step.
   Keys arrive as a terminal sends them (ESC [ A and so on: the keyboard sends the same), and the echo
   is in terminal escapes too, which the console understands, so a serial terminal and the screen show
   the same. Typing at the end of the line, the usual case (and all of a pasted app), sends little
   more than what's typed: a word takes its color as soon as it is one (the end of the line ends it,
   for now), recolored as it changes. Edits elsewhere redraw the line. */
/* code's colors, the theme's (pc.Role: keyword, number, string, comment), as palette escapes: a buffer
   each, so a word's color can be told by its pointer (r->wp) */
static const char *rinc_paintOf(int role) {
  static char paints[4][16]; char *p = paints[role == 16 ? 0 : role == 19 ? 1 : role == 20 ? 2 : 3];
  snprintf(p, 16, "\033[38;5;%dm", rinc_themeColor(role));
  return p;
}
#define rinc_PAINT_KEYWORD rinc_paintOf(16)
#define rinc_PAINT_NUMBER rinc_paintOf(19)
#define rinc_PAINT_STRING rinc_paintOf(20)
#define rinc_PAINT_COMMENT rinc_paintOf(21)
#define rinc_PAINT_PLAIN "\033[0m"
enum { rinc_Mode_plain, rinc_Mode_string, rinc_Mode_comment };
static void rinc_puts(rinc_Repl *r, const char *s) { r->put(s, (int)strlen(s)); }
static void rinc_prompt(rinc_Repl *r) { if (!r->loading) r->put(r->n ? ". " : "> ", 2); } /* (as wide: lines line up) */
static int rinc_blank(const rinc_Repl *r) { int i; for (i = r->line0; i < r->n; i++) if (r->acc[i] != ' ') return 0; return 1; }
static int rinc_wordChar(int c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_'; }
/* a word's color, or 0 for none (types too: plain) */
static const char *rinc_wordPaint(const char *w, int n) {
  static const char *const keywords[] = {"proc", "struct", "if", "else", "for", "in", "end", "return", "break", "continue",
    "import", "include", "enum", "union", "switch", "case", "is", "nil", "and", "or", "not", "do", "true", "false"};
  size_t i;
  if (n > 0 && w[0] >= '0' && w[0] <= '9') return rinc_PAINT_NUMBER;
  for (i = 0; i < sizeof keywords / sizeof keywords[0]; i++) if ((int)strlen(keywords[i]) == n && !memcmp(keywords[i], w, (size_t)n)) return rinc_PAINT_KEYWORD;
  return 0;
}
static void rinc_moveLeft(rinc_Repl *r, int k) { char b[16]; if (k > 0) r->put(b, snprintf(b, sizeof b, "\033[%dD", k)); }
/* the line from its start, in color, leaving the paint state as at its end */
static void rinc_paintLine(rinc_Repl *r) {
  int i = r->line0, j;
  rinc_puts(r, rinc_PAINT_PLAIN); /* (from whatever color the cursor was last in: a comment's, say) */
  r->mode = rinc_Mode_plain; r->word = -1; r->numdot = -1; /* (a string ends with its line: none carries over) */
  while (i < r->n) {
    char c = r->acc[i];
    if (r->mode == rinc_Mode_string) {
      for (j = i; j < r->n && r->acc[j] != '"'; j++) if (r->acc[j] == '\\' && j + 1 < r->n) j++;
      if (j < r->n) { r->put(r->acc + i, j + 1 - i); rinc_puts(r, rinc_PAINT_PLAIN); r->mode = rinc_Mode_plain; i = j + 1; }
      else { r->put(r->acc + i, r->n - i); i = r->n; }
    } else if (c == '#') { rinc_puts(r, rinc_PAINT_COMMENT); r->put(r->acc + i, r->n - i); r->mode = rinc_Mode_comment; i = r->n; }
    else if (c == '"') { rinc_puts(r, rinc_PAINT_STRING); r->put(&c, 1); r->mode = rinc_Mode_string; i++; }
    else if (rinc_wordChar(c)) {
      const char *p;
      int dot = 0; /* (a number's one dot, if a digit follows it: 1.5, but 0..<n) */
      for (j = i; j < r->n && (rinc_wordChar(r->acc[j]) || (r->acc[i] >= '0' && r->acc[i] <= '9' && r->acc[j] == '.' && !dot++ &&
                               j + 1 < r->n && r->acc[j + 1] >= '0' && r->acc[j + 1] <= '9')); j++) {}
      if ((p = rinc_wordPaint(r->acc + i, j - i))) { rinc_puts(r, p); r->put(r->acc + i, j - i); rinc_puts(r, rinc_PAINT_PLAIN); }
      else r->put(r->acc + i, j - i);
      if (j == r->n) { r->word = i; r->wp = p; r->numdot = -1; } /* (the last word: still being typed) */
      i = j;
    } else { r->put(&c, 1); i++; }
  }
}
/* redraw the line: back to its start, paint it, blank what's left of the old one, and the cursor back */
static void rinc_redraw(rinc_Repl *r) {
  if (!r->echo) return;
  rinc_moveLeft(r, r->scr);
  rinc_paintLine(r); rinc_puts(r, "\033[J");
  rinc_moveLeft(r, r->n - r->cur); r->scr = r->cur - r->line0;
}
/* the word at the end of the line ended (it's already in its color) */
static void rinc_finishWord(rinc_Repl *r) { r->word = -1; r->wp = 0; r->numdot = -1; }
static void rinc_appendTail(rinc_Repl *r, char c);
/* c typed at the end of the line */
static void rinc_append(rinc_Repl *r, char c) {
  r->acc[r->n++] = c; r->cur = r->n;
  if (!r->echo) return;
  r->scr = r->cur - r->line0;
  if (r->mode == rinc_Mode_comment) r->put(&c, 1);
  else if (r->mode == rinc_Mode_string) {
    int k = 0, i; /* (a quote ends it unless an odd number of backslashes come before) */
    for (i = r->n - 2; i >= r->line0 && r->acc[i] == '\\'; i--) k++;
    r->put(&c, 1);
    if (c == '"' && !(k & 1)) { rinc_puts(r, rinc_PAINT_PLAIN); r->mode = rinc_Mode_plain; }
  } else if (r->numdot >= 0 && r->numdot == r->n - 2 && !(c >= '0' && c <= '9')) { /* (a number's dot, but no digit after: not its dot) */
    rinc_moveLeft(r, 1); rinc_puts(r, rinc_PAINT_PLAIN "."); rinc_finishWord(r);
    r->n--; rinc_appendTail(r, c);
  } else if (rinc_wordChar(c) || (c == '.' && r->word >= 0 && r->acc[r->word] >= '0' && r->acc[r->word] <= '9' && r->numdot < r->word)) {
    const char *p;
    if (c == '.') r->numdot = r->n - 1; /* (for now: if a digit comes next, it's the number's) */
    if (r->word < 0) { r->word = r->n - 1; r->wp = 0; }
    p = rinc_wordPaint(r->acc + r->word, r->n - r->word);
    if (p != r->wp) { /* (its color changed: the whole word again) */
      rinc_moveLeft(r, r->n - 1 - r->word);
      if (p) rinc_puts(r, p);
      r->put(r->acc + r->word, r->n - r->word);
      if (p) rinc_puts(r, rinc_PAINT_PLAIN);
      r->wp = p;
    } else if (p) { rinc_puts(r, p); r->put(&c, 1); rinc_puts(r, rinc_PAINT_PLAIN); }
    else r->put(&c, 1);
  } else {
    r->n--; rinc_finishWord(r); r->n++; /* (the word ended before c) */
    if (c == '"') { rinc_puts(r, rinc_PAINT_STRING); r->mode = rinc_Mode_string; }
    else if (c == '#') { rinc_puts(r, rinc_PAINT_COMMENT); r->mode = rinc_Mode_comment; }
    r->put(&c, 1);
  }
}
static void rinc_appendTail(rinc_Repl *r, char c) { rinc_append(r, c); } /* (append again, after taking back a dot) */
/* the next line's indent, two spaces a step. Spaces typed at its start take its place first (so
   typed or pasted indenting doesn't double it) */
static void rinc_indent(rinc_Repl *r) {
  int k = rio_replIndent(r->acc, (uint32_t)r->n) * 2;
  r->autoind = 0;
  while (k-- > 0 && r->n < (int)sizeof r->acc - 2) { rinc_append(r, ' '); r->autoind++; }
}
/* the line so far is its indent and one word: end, else or case go a step out (if the indent is still
   all there: not when Backspace already took the step) */
static void rinc_outdent(rinc_Repl *r) {
  int s = r->line0, w, i;
  if (r->cur != r->n) return;
  while (s < r->n && r->acc[s] == ' ') s++;
  w = r->n - s;
  for (i = s; i < r->n; i++) if (r->acc[i] == ' ') return;
  if (s - r->line0 < 2 || s - r->line0 < rio_replIndent(r->acc, (uint32_t)r->line0) * 2) return;
  if (!w || !rio_replOutdent(r->acc + s, (uint32_t)w)) return;
  memmove(r->acc + s - 2, r->acc + s, (size_t)w); r->n -= 2; r->cur = r->n;
  rinc_redraw(r);
}
/* the line becomes text (from history): replacing what's typed on it */
static void rinc_setLine(rinc_Repl *r, const char *text, int n) {
  if (n > (int)sizeof r->acc - 2 - r->line0) n = (int)sizeof r->acc - 2 - r->line0;
  memcpy(r->acc + r->line0, text, (size_t)n); r->n = r->cur = r->line0 + n;
  rinc_redraw(r);
}
/* history: past lines, oldest first, each ending in \n; back counts how far up the list we've gone */
static void rinc_remember(rinc_Repl *r) {
  int n = r->n - r->line0, last;
  if (r->loading || rinc_blank(r) || n + 1 > (int)sizeof r->hist) return;
  for (last = r->hlen - 1; last > 0 && r->hist[last - 1] != '\n'; last--) {} /* (the newest, to skip repeats) */
  if (r->hlen && r->hlen - 1 - last == n && !memcmp(r->hist + last, r->acc + r->line0, (size_t)n)) return;
  while (r->hlen + n + 1 > (int)sizeof r->hist) { /* (room: the oldest go) */
    int k = 0; while (k < r->hlen && r->hist[k] != '\n') k++;
    memmove(r->hist, r->hist + k + 1, (size_t)(r->hlen - k - 1)); r->hlen -= k + 1;
  }
  memcpy(r->hist + r->hlen, r->acc + r->line0, (size_t)n); r->hlen += n; r->hist[r->hlen++] = '\n';
}
static void rinc_recall(rinc_Repl *r, int dir) { /* dir 1: older, -1: newer */
  int count = 0, i, k, back = r->back + dir, end;
  for (i = 0; i < r->hlen; i++) count += r->hist[i] == '\n';
  if (back < 0 || back > count) return;
  if (r->back == 0) { r->draftn = r->n - r->line0; if (r->draftn > (int)sizeof r->draft) r->draftn = (int)sizeof r->draft; memcpy(r->draft, r->acc + r->line0, (size_t)r->draftn); }
  r->back = back;
  if (!back) { rinc_setLine(r, r->draft, r->draftn); return; }
  for (end = r->hlen, k = 0; end > 0; ) { /* the back-th line from the end */
    int start = end - 1; while (start > 0 && r->hist[start - 1] != '\n') start--;
    if (++k == back) { rinc_setLine(r, r->hist + start, end - 1 - start); return; }
    end = start;
  }
}

int rinc_replBegin(rinc_Repl *r, rio_Vm *vm, void *scratch, uint32_t size) {
  memset(r, 0, sizeof *r);
  r->vm = vm; r->put = rinc_put; r->echo = 1; r->word = -1; r->numdot = -1;
  if (rio_replBegin(vm, scratch, size, 0)) return -1;
  r->put("Rinc: rio REPL\r\n", 16);
  rinc_prompt(r);
  return 0;
}

void rinc_replStop(rinc_Repl *r, const char *why) {
  r->run = 0;
  rinc_audioReset(); /* a game's sounds stop with it */
  if (why) { r->put(why, (int)strlen(why)); r->put("\r\n", 2); }
  rinc_prompt(r);
}

/* the commands for apps on storage */
static void rinc_replSay(rinc_Repl *r, const char *s) { r->put(s, (int)strlen(s)); }
static int rinc_replAppPath(char *path, size_t cap, const char *name, int n) { /* (an app's, or a project's: chord+) */
  char ref[rinc_REF];
  if (n < 1 || n >= (int)sizeof ref) return 0;
  memcpy(ref, name, (size_t)n); ref[n] = 0;
  return rinc_appPath(ref, path, cap);
}

/* source, fed in as if typed, into a fresh session: from storage (src NULL) or from memory */
static int rinc_feed(rinc_Repl *r, const char *src, int len) {
  char buf[256]; int got, i, echo = r->echo, at = 0;
  if (r->restart && r->restart()) { rinc_replSay(r, "can't start a fresh session\r\n"); return -1; }
  r->loading = 1; r->errors = 0; r->echo = 0; r->n = 0; r->line0 = r->cur = r->scr = 0; r->run = 0;
  r->esc = 0; r->saving = 0; r->hex = 0; /* (nothing half typed carries over: an Esc that began a key's escape, say) */
  for (;;) {
    if (src) { got = len - at < (int)sizeof buf ? len - at : (int)sizeof buf; memcpy(buf, src + at, (size_t)got); at += got; }
    else got = rinc_fs->read(buf, sizeof buf);
    if (got <= 0) break;
    for (i = 0; i < got; i++) rinc_replChar(r, buf[i] == '\n' ? '\r' : buf[i] == '\r' ? -1 : (unsigned char)buf[i]);
  }
  if (r->n) rinc_replChar(r, '\r'); /* (an unfinished last line) */
  r->loading = 0; r->echo = echo; r->n = r->line0 = r->cur = r->scr = 0; r->run = 0;
  return r->errors;
}
static void rinc_load(rinc_Repl *r, const char *name, int n, int run) {
  char path[96]; int errors;
  if (!rinc_replAppPath(path, sizeof path, name, n)) { rinc_replSay(r, "names are letters, digits, _ and -\r\n"); return; }
  if (!rinc_fs || rinc_fs->open(path, 0)) { rinc_replSay(r, rinc_fs ? "can't open " : "no storage: "); rinc_replSay(r, path); rinc_replSay(r, "\r\n"); return; }
  errors = rinc_feed(r, 0, 0);
  rinc_fs->close();
  if (errors < 0) return;
  rinc_replSay(r, errors ? "loaded, with errors: " : "loaded "); rinc_replSay(r, path); rinc_replSay(r, "\r\n");
  if (run && !errors) r->run = 1;
}
int rinc_replApp(rinc_Repl *r, const char *name, int run) { rinc_load(r, name, (int)strlen(name), run); return r->run ? 0 : -1; }
int rinc_replSource(rinc_Repl *r, const char *src, int len) {
  int errors = rinc_feed(r, src, len);
  if (!errors) r->run = 1;
  return errors ? -1 : 0;
}
static void rinc_saveFlush(rinc_Repl *r) { if (r->nout && rinc_fs->write(r->out, r->nout) < 0) r->saving = -1; r->saved += r->nout; r->nout = 0; }
static void rinc_saveChar(rinc_Repl *r, int c) { /* while saving: everything typed goes to the file, until Ctrl-D */
  if (c == 4 || c == 3) {
    rinc_saveFlush(r);
    rinc_replSay(r, rinc_PAINT_PLAIN "\r\n");
    if (rinc_fs->close() || r->saving < 0) rinc_replSay(r, "couldn't save it all\r\n");
    else if (c == 4) { char b[48]; rinc_replSay(r, "saved "); r->put(b, snprintf(b, sizeof b, "%d bytes\r\n", r->saved)); }
    else rinc_replSay(r, "gave up (the file has what came before)\r\n");
    r->saving = 0; r->hex = 0; rinc_prompt(r); return;
  }
  if (r->hex) { /* (put: two hex digits a byte, anything else skipped) */
    int v = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
    if (v < 0) return;
    if (r->half < 0) { r->half = v; return; }
    r->out[r->nout++] = (char)(r->half << 4 | v); r->half = -1;
    if (r->nout == (int)sizeof r->out) rinc_saveFlush(r);
    return;
  }
  if (c == '\n' && r->cr) { r->cr = 0; return; } /* (\r\n: one line break) */
  r->cr = c == '\r';
  if (c == '\r') c = '\n';
  if (c != '\n' && c != '\t' && (c < 32 || c > 126)) return;
  r->out[r->nout++] = (char)c;
  if (r->nout == (int)sizeof r->out) rinc_saveFlush(r);
  if (r->echo) { if (c == '\n') r->put("\r\n", 2); else { char ch = (char)c; r->put(&ch, 1); } }
}
static void rinc_save(rinc_Repl *r, const char *name, int n) {
  char path[96];
  if (!rinc_replAppPath(path, sizeof path, name, n)) { rinc_replSay(r, "names are letters, digits, _ and -\r\n"); return; }
  if (!rinc_fs || rinc_fs->open(path, 1)) { rinc_replSay(r, rinc_fs ? "can't write " : "no storage: "); rinc_replSay(r, path); rinc_replSay(r, "\r\n"); return; }
  rinc_replSay(r, "saving "); rinc_replSay(r, path); rinc_replSay(r, ": type or paste it, then Ctrl-D (Ctrl-C gives up)\r\n");
  r->saving = 1; r->saved = 0; r->nout = 0; r->cr = 0;
}
/* put path: a file anywhere under /rinc (each part of its path a name, dots allowed, not starting
   with one), its bytes as hex */
static void rinc_putFile(rinc_Repl *r, const char *s, int n) {
  char path[112]; int i = 0, j;
  if (n < 1 || n > 100 || s[n - 1] == '/') i = -1;
  while (i >= 0 && i < n) { for (j = i; j < n && s[j] != '/'; j++) {} i = rinc_nameOk(s + i, j - i, 1) ? j + 1 : -1; }
  if (i < 0) { rinc_replSay(r, "a path under /rinc: names of letters, digits, _, - and ., parted by /\r\n"); return; }
  snprintf(path, sizeof path, "/rinc/%.*s", n, s);
  if (!rinc_fs || rinc_fs->open(path, 1)) { rinc_replSay(r, rinc_fs ? "can't write " : "no storage: "); rinc_replSay(r, path); rinc_replSay(r, "\r\n"); return; }
  rinc_replSay(r, "putting "); rinc_replSay(r, path); rinc_replSay(r, ": hex digits, then Ctrl-D (Ctrl-C gives up)\r\n");
  r->saving = 1; r->hex = 1; r->half = -1; r->saved = 0; r->nout = 0;
}
/* get path: a file under /rinc (as put takes it), its bytes as hex, 64 a line, then how many there were
   (a screen saved with Print Screen, say, back to the computer) */
static void rinc_getFile(rinc_Repl *r, const char *s, int n) {
  static const char digits[] = "0123456789abcdef";
  char path[112], chunk[64], line[130], said[48]; int got, i; uint32_t total = 0;
  if (n < 1 || n > 100) { rinc_replSay(r, "a path under /rinc\r\n"); return; }
  snprintf(path, sizeof path, "/rinc/%.*s", n, s);
  if (!rinc_fs || rinc_fs->open(path, 0)) { rinc_replSay(r, "no file "); rinc_replSay(r, path); rinc_replSay(r, "\r\n"); return; }
  while ((got = rinc_fs->read(chunk, sizeof chunk)) > 0) {
    for (i = 0; i < got; i++) { line[i * 2] = digits[(uint8_t)chunk[i] >> 4]; line[i * 2 + 1] = digits[chunk[i] & 15]; }
    line[got * 2] = 13; line[got * 2 + 1] = 10;
    r->put(line, got * 2 + 2);
    total += (uint32_t)got;
  }
  rinc_fs->close();
  snprintf(said, sizeof said, got < 0 ? "couldn't read all of it\r\n" : "got %lu bytes\r\n", (unsigned long)total);
  rinc_replSay(r, said);
}
/* the firmware console's memory: the last compile's usage, a line at a time (its text on the stack it's given: the
   board's big one, whose room's free between frames, not RAM of its own) */
static void rinc_memorySay(void *arg) {
  rinc_Repl *r = (rinc_Repl *)arg;
#ifndef rio_NO_COMPILER
  char text[1024], line[160]; int k, m, from;
  if (!rinc_lastUsage()) { rinc_replSay(r, "memory: no app compiled since the board started (images loaded)\r\n"); return; }
  rinc_replSay(r, "memory: the app compiled last, fitting or not\r\n");
  m = rio_usageText(rinc_lastUsage(), text, sizeof text);
  for (k = from = 0; k <= m; k++)
    if (k == m || text[k] == '\n') { if (k > from) { snprintf(line, sizeof line, "%.*s\r\n", k - from, text + from); rinc_replSay(r, line); } from = k + 1; }
#else
  rinc_replSay(r, "memory: no compiler here\r\n");
#endif
}
/* a command line? (only as a whole input of its own) */
static int rinc_command(rinc_Repl *r) {
  const char *s = r->acc; int n = r->n, w;
  if (r->line0 || r->loading) return 0;
  while (n && s[n - 1] == ' ') n--;
  while (n && *s == ' ') { s++; n--; }
  for (w = 0; w < n && s[w] != ' '; w++) {}
  if (w == 4 && n == 4 && !memcmp(s, "home", 4)) { memcpy(rinc_launchName, "home", 5); rinc_launch = 1; return 1; } /* (the platform goes back to it) */
  if (w == 5 && n == 5 && !memcmp(s, "audio", 5)) { /* how much of the time mixing takes (the board measures it), since last asked */
    char said[160]; uint32_t blocks = rinc_mixBlocks, us = rinc_mixUs, peak = rinc_mixPeak, frames = rinc_mixFrames;
    rinc_mixUs = rinc_mixPeak = rinc_mixBlocks = 0;
    if (!blocks || !frames) rinc_replSay(r, "audio: not measured here\r\n");
    else {
      uint32_t span = (uint32_t)((uint64_t)frames * 1000000u / rinc_RATE); /* (a block's time, in microseconds) */
      snprintf(said, sizeof said, "audio: %d voices; mixing %lu%% of the time (%lu us a block of %lu), at most %lu%%, over %lu blocks\r\n", rinc_VOICES,
               (unsigned long)(us / blocks * 100 / span), (unsigned long)(us / blocks), (unsigned long)span, (unsigned long)(peak * 100 / span), (unsigned long)blocks);
      rinc_replSay(r, said);
    }
    return 1;
  }
  if (w == 5 && n == 5 && !memcmp(s, "video", 5)) { /* the longest a line's pixels took the board to make, since last asked */
    char said[160];
    if (rinc_videoStats) rinc_videoStats(said, sizeof said); else snprintf(said, sizeof said, "video: not measured here\r\n");
    rinc_replSay(r, said);
    return 1;
  }
  if (w == 5 && n == 5 && !memcmp(s, "stick", 5)) { /* the thumb drive's reads, writes and flushes, since last asked */
    char said[200];
    if (rinc_stickStats) rinc_stickStats(said, sizeof said); else snprintf(said, sizeof said, "stick: none here\r\n");
    rinc_replSay(r, said);
    return 1;
  }
  if (w == 5 && n == 5 && !memcmp(s, "frame", 5)) { /* how long the app's frames take, since last asked (a frame is 16.7 ms at 60 a second) */
    char said[448];
    rinc_frameSummary(said, sizeof said);
    if (rinc_bigStackSize) { int n = (int)strlen(said); while (n && (said[n - 1] == '\r' || said[n - 1] == '\n')) n--; snprintf(said + n, sizeof said - (size_t)n, "; big stack (compiling, checks) at most %d of %d bytes\r\n", rinc_bigStackMost, rinc_bigStackSize); }
    rinc_replSay(r, said);
    if (rinc_crashText[0]) rinc_replSay(r, rinc_crashText);
    return 1;
  }
  if (w == 6 && n == 6 && !memcmp(s, "memory", 6)) { /* the last app compiled: how near its limits it came, compiling and running (as rinc -m says it) */
    if (rinc_onBigStack) rinc_onBigStack(rinc_memorySay, r); else rinc_memorySay(r);
    return 1;
  }
  if (w == 3 && (n == 6 || n == 7) && !memcmp(s, "jit", 3)) { /* jit off, jit on: apps started from now on with their native procs as bytecode, or as machine code (tools/boardspeed.py times both) */
    static int (*kept)(rio_Vm *vm);
    if (n == 7 && !memcmp(s + 4, "off", 3) && rinc_nativeSetup) { kept = rinc_nativeSetup; rinc_nativeSetup = 0; }
    if (n == 6 && !memcmp(s + 4, "on", 2) && kept) { rinc_nativeSetup = kept; kept = 0; }
    rinc_replSay(r, rinc_nativeSetup ? "jit: on\r\n" : "jit: off\r\n");
    return 1;
  }
  if (w == 2 && n == 2 && !memcmp(s, "ls", 2)) {
    if (!rinc_fs) rinc_replSay(r, "no storage\r\n");
    else if (rinc_findApps() < 0) rinc_replSay(r, "no apps (or no card): /rinc/apps\r\n");
    else { int i; for (i = 0; i < rinc_appCount; i++) { rinc_replSay(r, rinc_appNames[i]); rinc_replSay(r, "  "); } rinc_replSay(r, rinc_appCount ? "\r\n" : "(none yet)\r\n"); }
    return 1;
  }
  if (n > w + 1 && ((w == 4 && !memcmp(s, "load", 4)) || (w == 3 && !memcmp(s, "run", 3)))) { rinc_load(r, s + w + 1, n - w - 1, w == 3); return 1; }
  if (n > w + 1 && w == 4 && !memcmp(s, "save", 4)) { rinc_save(r, s + w + 1, n - w - 1); return 1; }
  if (n > w + 1 && w == 3 && !memcmp(s, "put", 3)) { rinc_putFile(r, s + w + 1, n - w - 1); return 1; }
  if (n > w + 1 && w == 3 && !memcmp(s, "get", 3)) { rinc_getFile(r, s + w + 1, n - w - 1); return 1; }
  if (n > w + 1 && w == 7 && !memcmp(s, "install", 7)) { /* project name+ as the app name */
    char name[33], from[64], to[64]; int k = n - w - 1;
    if (!rinc_nameOk(s + w + 1, k, 0)) { rinc_replSay(r, "names are letters, digits, _ and -\r\n"); return 1; }
    memcpy(name, s + w + 1, (size_t)k); name[k] = 0;
    snprintf(from, sizeof from, "/rinc/projects/%s", name); snprintf(to, sizeof to, "/rinc/apps/%s", name);
    rinc_replSay(r, rinc_copyTree(from, to, rinc_DEV, 0) ? "couldn't install " : "installed ");
    r->put(name, k); rinc_replSay(r, "\r\n");
    return 1;
  }
  if (n > w + 1 && w == 6 && !memcmp(s, "delete", 6)) {
    char path[96]; const char *name = s + w + 1; int k = n - w - 1;
    if (!rinc_replAppPath(path, sizeof path, name, k)) rinc_replSay(r, "names are letters, digits, _ and -\r\n");
    else { char ref[rinc_REF]; snprintf(ref, sizeof ref, "%.*s", k, name);
      if (rinc_appRemove(ref)) { rinc_replSay(r, "can't delete "); rinc_replSay(r, path); rinc_replSay(r, "\r\n"); return 1; } rinc_replSay(r, "deleted "); r->put(name, k); rinc_replSay(r, "\r\n"); } /* (all of it) */
    return 1;
  }
  return 0;
}

static void rinc_newLine(rinc_Repl *r) { r->line0 = r->n; r->cur = r->n; r->scr = 0; r->mode = rinc_Mode_plain; r->word = -1; r->numdot = -1; r->back = 0; r->autoind = 0; }
static void rinc_key(rinc_Repl *r, int k) { /* an editing key: A up, B down, C right, D left, H home, F end, 3 delete */
  if (k == 'A' || k == 'B') { rinc_recall(r, k == 'A' ? 1 : -1); return; }
  if (k == 'C' && r->cur < r->n) r->cur++;
  else if (k == 'D' && r->cur > r->line0) r->cur--;
  else if (k == 'H') r->cur = r->line0;
  else if (k == 'F') r->cur = r->n;
  else if (k == '3' && r->cur < r->n) { memmove(r->acc + r->cur, r->acc + r->cur + 1, (size_t)(r->n - r->cur - 1)); r->n--; rinc_redraw(r); return; }
  else return;
  if (r->echo) { /* (just the cursor) */
    char b[16]; int d = r->cur - r->line0 - r->scr;
    if (d < 0) rinc_moveLeft(r, -d); else if (d > 0) r->put(b, snprintf(b, sizeof b, "\033[%dC", d));
    r->scr = r->cur - r->line0;
  }
}

void rinc_replChar(rinc_Repl *r, int c) {
  if (c < 0) return;
  if (r->saving) { rinc_saveChar(r, c); return; }
  if (r->esc == 1) { r->esc = c == '[' || c == 'O' ? 2 : 0; r->escn = 0; if (r->esc) return; } /* (else: a lone ESC, then c) */
  else if (r->esc == 2) {
    if (c >= '0' && c <= '9') { r->escn = r->escn * 10 + c - '0'; return; }
    r->esc = 0;
    if (c == '~') rinc_key(r, r->escn == 1 || r->escn == 7 ? 'H' : r->escn == 4 || r->escn == 8 ? 'F' : r->escn == 3 ? '3' : 0);
    else rinc_key(r, c);
    return;
  }
  if (c == 27) { r->esc = 1; return; }
  if (c == '\r' || c == '\n') {
    int res;
    rinc_outdent(r);
    rinc_key(r, 'F'); /* (to the end, then the last word's color, if it's done typing one) */
    if (r->echo) { rinc_finishWord(r); rinc_puts(r, rinc_PAINT_PLAIN "\r\n"); }
    if (r->line0 && rinc_blank(r)) { r->put("(unfinished input dropped)\r\n", 28); r->n = 0; rinc_newLine(r); rinc_prompt(r); return; }
    rinc_remember(r);
    if (!r->line0 && r->n == 3 && !memcmp(r->acc, "run", 3)) { r->n = 0; rinc_newLine(r); r->run = 1; return; } /* the platform takes it from here */
    if (rinc_command(r)) { r->n = 0; rinc_newLine(r); if (!r->saving && !r->run) rinc_prompt(r); return; }
    if (r->n >= (int)sizeof r->acc - 1) { r->put("(input too long)\r\n", 18); r->n = 0; rinc_newLine(r); rinc_prompt(r); return; }
    r->acc[r->n++] = '\n';
    res = rio_replEval(r->vm, r->acc, (uint32_t)r->n);
    if (res == rio_ReplResult_more) { rinc_newLine(r); rinc_prompt(r); rinc_indent(r); return; }
    if (res < 0) { const char *e = rio_error(r->vm); r->errors++; r->put(e, (int)strlen(e)); r->put("\r\n", 2); }
    r->n = 0; rinc_newLine(r);
    rinc_prompt(r);
  } else if (c == 8 || c == 127) { /* backspace (in the indent, a step) */
    r->autoind = 0;
    if (r->cur == r->n) {
      int k = r->n > r->line0 && rinc_blank(r) && r->n - r->line0 >= 2 ? 2 - (r->n - r->line0) % 2 : 1;
      while (k-- > 0 && r->n > r->line0) r->n--;
      r->cur = r->n;
    } else if (r->cur > r->line0) { memmove(r->acc + r->cur - 1, r->acc + r->cur, (size_t)(r->n - r->cur)); r->n--; r->cur--; }
    rinc_redraw(r);
  } else if (c == 1) rinc_key(r, 'H'); /* Ctrl-A, Ctrl-E: the start and end of the line */
  else if (c == 5) rinc_key(r, 'F');
  else if (c == 3) { /* Ctrl-C: drop what's typed */
    r->put(rinc_PAINT_PLAIN "^C\r\n", 8); r->n = 0; rinc_newLine(r); rinc_prompt(r);
  } else if (c >= 32 && c < 127 && r->n < (int)sizeof r->acc - 2) {
    if (c == ' ' && r->autoind > 0 && r->cur == r->n && rinc_blank(r)) { r->autoind--; return; } /* (in place of the auto indent) */
    if (c != ' ') r->autoind = 0;
    if (c == ' ') rinc_outdent(r);
    if (r->cur == r->n) rinc_append(r, (char)c);
    else { memmove(r->acc + r->cur + 1, r->acc + r->cur, (size_t)(r->n - r->cur)); r->acc[r->cur++] = (char)c; r->n++; rinc_redraw(r); }
  }
}
#endif
