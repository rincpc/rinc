/* Rinc on the desktop: apps in a window (or headless, for tests), a REPL in the terminal, and apps
   bundled into programs (-export) and web pages (-web). rinc -help (about.c) says how. -web gives a page
   the VM-only web player (built in when RINC_WEB_WASM is set), or, if an app runs Rio itself, the one
   with the compiler (RINC_WEB_WASM_FULL).
   The app space is 256 KB, as on the Fruit Jam and the web, so an app that fits one fits all three.
   The window is SDL3, linked in statically (rinc_SDL, on by default). */
#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdarg.h>
#include "rinc.h"
#include "internal.h" /* (rio's instruction set, for -i's list of host procs) */
#ifdef _WIN32
__declspec(dllimport) unsigned long __stdcall GetModuleFileNameA(void *module, char *name, unsigned long size);
__declspec(dllimport) unsigned long __stdcall GetConsoleProcessList(unsigned long *ids, unsigned long count);
__declspec(dllimport) int __stdcall FreeConsole(void);
#else
#include <sys/stat.h>
#endif
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#ifndef rinc_SDL
#define rinc_SDL 0
#endif
#if rinc_SDL
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#include "icon.h"
#endif

static _Alignas(16) uint8_t rinc_appSpace[256 << 10]; /* (aligned, as rio_init starts it: all 256 KB, as on the board and the web) */
static uint8_t rinc_replScratch[1 << 18], rinc_image[512 << 10];
static int16_t rinc_wav[rinc_RATE * 2 * 60]; /* -wav: up to a minute */
static char rinc_src[1 << 20];
static rio_Vm rinc_vm;
static rinc_Repl rinc_repl;

static void rinc_put(const char *s, int n) { fwrite(s, 1, (size_t)n, stdout); }

static uint8_t rinc_shownCopy[rinc_H][rinc_W]; static int rinc_haveShown; /* (-o's: the last frame shown, as a held frame (pc.holdFrame) isn't) */
static void rinc_keepShown(void) {
  int x, y;
  if (rinc_frameHeld) return;
  for (y = 0; y < rinc_H; y++) for (x = 0; x < rinc_W; x++) rinc_shownCopy[y][x] = rinc_appAt(x, y);
  rinc_haveShown = 1;
}
static int rinc_shotOverlay; /* (-o's shot with the overlay over it, as shown: with -hold sys, its strip what's tested) */
static int rinc_savePpm(const char *path) { /* the screen shown through the palette, as 8-bit RGB */
  FILE *f = fopen(path, "wb"); int x, y;
  if (!f) return -1;
  fprintf(f, "P6 %d %d 255\n", rinc_W, rinc_H);
  for (y = 0; y < rinc_H; y++)
    for (x = 0; x < rinc_W; x++) {
      uint16_t c = rinc_sleeping ? rinc_palette[0] : rinc_appColor(rinc_haveShown ? rinc_shownCopy[y][x] : rinc_appAt(x, y), x, y); /* (asleep: black, as it's shown) */
      int over = y - (rinc_H - rinc_OVERLAY_H);
      if (rinc_shotOverlay && rinc_overlayOn && over >= 0 && rinc_overlay[over][x] != rinc_SEE_THROUGH) c = rinc_palette[rinc_overlay[over][x]]; /* (-hold sys's: the strip, as shown) */
      unsigned char rgb[3];
      rgb[0] = (unsigned char)((c >> 11) * 255 / 31); rgb[1] = (unsigned char)((c >> 5 & 63) * 255 / 63); rgb[2] = (unsigned char)((c & 31) * 255 / 31);
      fwrite(rgb, 1, 3, f);
    }
  return fclose(f);
}

/* an app run from files here: its files (and include, import .module) from its file's folder, read a
   part at a time (as from storage) */
static int rinc_hostReadFile(const char *path, char *buf, uint32_t at, uint32_t n) {
  struct stat st; FILE *f; size_t got = 0;
  if (stat(path, &st) || (st.st_mode & S_IFDIR) || !(f = fopen(path, "rb"))) return -1;
  if (n && !fseek(f, (long)at, SEEK_SET)) got = fread(buf, 1, n, f);
  fclose(f);
  return (int)got;
}
/* an app's file's folder, for its other files: the file's name in it (a file in an app's dev folder, its
   tests say, game/dev/test.rio: the app's folder, game, its other files from there, as on a Rinc) */
static const char *rinc_useFolder(const char *app) {
  size_t k = strlen(app), d;
  while (k > 0 && app[k - 1] != '/' && app[k - 1] != '\\') k--;
  for (d = k > 0 ? k - 1 : 0; d > 0 && app[d - 1] != '/' && app[d - 1] != '\\'; d--) {} /* (its folder's name: from d to k - 1) */
  if (k >= 4 && k - 1 - d == strlen(rinc_DEV) && !strncmp(app + d, rinc_DEV, strlen(rinc_DEV))) k = d; /* (dev: the app's, the folder above) */
  if (k > sizeof rinc_hostFolder - 1) k = 0;
  if (k) { memcpy(rinc_hostFolder, app, k - 1); rinc_hostFolder[k - 1] = 0; if (!rinc_hostFolder[0]) strcpy(rinc_hostFolder, "/"); }
  else strcpy(rinc_hostFolder, ".");
  rinc_hostRead = rinc_hostReadFile;
  return app + k;
}
#define rinc_ARGS_APPS 256 /* (apps on one command line) */
/* an app's argument as its main file: a folder (game/, or ., this one) is the app of that folder's name,
   game/game.rio; else the file it names. (Kept: one each, for the bundle's apps) */
static const char *rinc_appArg(const char *arg) {
  static char kept[rinc_ARGS_APPS][1100]; static int nkept; struct stat st; char full[4096], *name; size_t n = strlen(arg), m; /* (realpath's: PATH_MAX) */
  if (stat(arg, &st) || !(st.st_mode & S_IFDIR) || nkept == rinc_ARGS_APPS) return arg;
#ifdef _WIN32
  if (!_fullpath(full, arg, sizeof full)) return arg;
#else
  if (!realpath(arg, full)) return arg;
#endif
  for (m = strlen(full); m > 1 && (full[m - 1] == '/' || full[m - 1] == '\\'); ) full[--m] = 0; /* (no slash at its end) */
  for (name = full + strlen(full); name > full && name[-1] != '/' && name[-1] != '\\'; name--) {}
  while (n > 1 && (arg[n - 1] == '/' || arg[n - 1] == '\\')) n--;
  snprintf(kept[nkept], sizeof kept[0], "%.*s/%s.rio", (int)n, arg, name);
  return kept[nkept++];
}

/* the app in the file app compiled as every Rinc compiles one (rinc_compileFile): 0, or -1 after saying
   why (and, if it ran out of something, how near each of its limits it came) */
static rio_Usage rinc_usage;
static int rinc_compileApp(const char *app) {
  static char text[1024];
  const char *file = rinc_useFolder(app);
  rio_trackUsage(&rinc_vm, &rinc_usage);
  if (!rinc_compileFile(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, file, 1)) return 0;
  fflush(stdout);
  fprintf(stderr, "%s:%s\n", rinc_errorPart(&rinc_vm) ? rinc_errorPart(&rinc_vm) : app, rio_error(&rinc_vm));
  if (rinc_atLimit(rio_error(&rinc_vm))) { rio_usageText(&rinc_usage, text, sizeof text); fputs(text, stderr); }
  return -1;
}

/* the app compiled, as an image in image[]: its size, or 0 after reporting why not. list: print the
   host procs its code calls, one per line */
/* whether an app made runs Rio itself (pc.rio*) or writes apps (it imports Rinc's library appfiles): its
   page needs the compiler, and the bundle carries sources, so its apps can be read and changed too */
static int rinc_nested;
static uint32_t rinc_makeImage(const char *app, int list) {
  uint32_t size, pc, n; uint8_t used[rio_MAX_FFI] = {0}; int k; rio_Instr in;
  rinc_importsAppfiles = 0;
  if (rinc_compileApp(app)) return 0;
  if (rinc_importsAppfiles) rinc_nested = 1;
  for (pc = 0; (n = rio_instrAt(&rinc_vm, pc, &in)) != 0; pc += n) if (in.op == rio_Op_ffi && in.c < rio_MAX_FFI) used[in.c] = 1;
  for (k = 0; k < rinc_vm.ffiCount; k++) {
    if (!used[k]) continue;
    if (list) printf("host %s\n", rinc_vm.ffi[k].name);
    if (!strncmp(rinc_vm.ffi[k].name, "pc.rio", 6) || !strcmp(rinc_vm.ffi[k].name, "pc.checkRio") ||
        !strcmp(rinc_vm.ffi[k].name, "pc.completeRio") || !strcmp(rinc_vm.ffi[k].name, "pc.formatRio"))
      rinc_nested = 1; /* (the compiler's, all of them) */
  }
  if (!(size = rio_saveImage(&rinc_vm, rinc_image, sizeof rinc_image))) fprintf(stderr, "rinc: can't make an image\n");
  return size;
}
static int rinc_writeFile(const char *path, const void *a, size_t an, const void *b, size_t bn, const void *c, size_t cn) {
  FILE *f = fopen(path, "wb"); int bad;
  if (!f) { fprintf(stderr, "rinc: can't write %s\n", path); return 1; }
  bad = fwrite(a, 1, an, f) != an || fwrite(b, 1, bn, f) != bn || fwrite(c, 1, cn, f) != cn;
  if (fclose(f) || bad) { fprintf(stderr, "rinc: can't write %s\n", path); return 1; }
  return 0;
}

/* an app's name from its file: hello for apps/hello.rio */
static void rinc_stem(const char *path, char *out, size_t cap) {
  const char *base = path, *p, *dot; size_t n;
  for (p = path; *p; p++) if (*p == '/' || *p == '\\') base = p + 1;
  dot = strstr(base, ".rio");
  n = dot ? (size_t)(dot - base) : strlen(base);
  if (n >= cap) n = cap - 1;
  memcpy(out, base, n); out[n] = 0;
}

/* -export: this program's own file, with a bundle after it (docs/spec/apps.md#bundles) and then a
   trailer: the bundle's size (4 bytes, little-endian) and its magic again. At startup rinc looks for one,
   and runs its home app in place of the REPL. A Rinc carries its tools after its program the same way
   (tools/tools.cmake: the web players, the board's firmware and card's files): their size (8 hex digits)
   and rinc_TOOLS_MAGIC. Each read back from the file's end; an export copies the program alone, before them */
#define rinc_TOOLS_MAGIC "RINCTLS1"
static uint8_t *rinc_bundleBuf; /* (the bundle made: as big as its files) */
static char *rinc_readAll(const char *path, size_t *len) {
  FILE *f; char *b; long n;
  if (!(f = fopen(path, "rb"))) return 0;
  if (fseek(f, 0, SEEK_END) || (n = ftell(f)) <= 0 || fseek(f, 0, SEEK_SET) || !(b = malloc((size_t)n))) { fclose(f); return 0; }
  if (fread(b, 1, (size_t)n, f) != (size_t)n) { free(b); b = 0; }
  fclose(f); *len = (size_t)n;
  return b;
}
/* this program's file: the real one, a link to it followed (so a release's runners/ is found beside it) */
static int rinc_selfPath(char *path, size_t cap) {
#if defined(_WIN32)
  unsigned long k = GetModuleFileNameA(0, path, (unsigned long)cap);
  return k && k < cap;
#else
  char got[4096], *real; int ok;
#if defined(__APPLE__)
  uint32_t k = (uint32_t)sizeof got;
  if (_NSGetExecutablePath(got, &k)) return 0;
#else
  snprintf(got, sizeof got, "/proc/self/exe");
#endif
  if (!(real = realpath(got, 0))) return 0;
  ok = snprintf(path, cap, "%s", real) < (int)cap;
  free(real);
  return ok;
#endif
}
/* the section whose trailer ends at end in f: where it starts and its size, and whether it's the tools (1)
   or a bundle (0); -1 if none ends there */
static int rinc_sectionAt(FILE *f, long end, long *at, uint32_t *size) {
  char t[16], hex[9];
  if (end < 16 || fseek(f, end - 16, SEEK_SET) || fread(t, 1, 16, f) != 16) return -1;
  if (!memcmp(t + 8, rinc_BUNDLE_MAGIC, 8)) { memcpy(size, t + 4, 4); *at = end - 12 - (long)*size; return *at >= 0 ? 0 : -1; }
  if (memcmp(t + 8, rinc_TOOLS_MAGIC, 8)) return -1;
  memcpy(hex, t, 8); hex[8] = 0;
  *size = (uint32_t)strtoul(hex, 0, 16); *at = end - 16 - (long)*size;
  return *at >= 0 ? 1 : -1;
}
/* the program in f (n long): its length, before what's after it (an export's bundle, a Rinc's tools; with
   tools, the tools kept: up to their end) */
static long rinc_programLength(FILE *f, long n, int tools) {
  long at, keep = -1; uint32_t size; int kind;
  while ((kind = rinc_sectionAt(f, n, &at, &size)) >= 0) { if (kind == 1 && keep < 0) keep = n; n = at; }
  return tools && keep >= 0 ? keep : n;
}
/* what file path carries at its end, malloc'd (the tools: 1; a bundle: 0), its size in *size; or 0 */
static uint8_t *rinc_sectionOf(const char *path, int tools, uint32_t *size) {
  FILE *f; long end, at; int kind; uint8_t *b = 0;
  if (!(f = fopen(path, "rb"))) return 0;
  if (!fseek(f, 0, SEEK_END) && (end = ftell(f)) > 0)
    while ((kind = rinc_sectionAt(f, end, &at, size)) >= 0) {
      if (kind == tools) {
        if ((b = (uint8_t *)malloc(*size ? *size : 1)) && (fseek(f, at, SEEK_SET) || fread(b, 1, *size, f) != *size)) { free(b); b = 0; }
        break;
      }
      end = at;
    }
  fclose(f);
  return b;
}
/* what this program carries after it; or, in a macOS app (X.app/Contents/MacOS/name), what's in its
   Contents/Resources/name.rinc, the same: an app's program is its code alone, so its signature holds
   (tools/package.py's macApp: a signature can't cover what's after the code) */
static uint8_t *rinc_selfSection(int tools, uint32_t *size) {
  char path[4096]; uint8_t *b; size_t k, n;
  if (!rinc_selfPath(path, sizeof path)) return 0;
  if ((b = rinc_sectionOf(path, tools, size))) return b;
  n = strlen(path);
  for (k = n; k > 0 && path[k - 1] != '/'; k--) {}
  if (k < 20 || strncmp(path + k - 20, ".app/Contents/MacOS/", 20) || n + 16 >= sizeof path) return 0;
  { char name[256]; snprintf(name, sizeof name, "%s", path + k);
    snprintf(path + k - 6, sizeof path - (k - 6), "Resources/%s.rinc", name); }
  return rinc_sectionOf(path, tools, size);
}
#ifdef _WIN32
#define rinc_WINDOWS 1
#else
#define rinc_WINDOWS 0
#endif
static int rinc_runners(char *path, size_t cap);
/* where a release keeps each tool, in its runners/ (tools/package.py): files to see and use by hand (the
   firmware's a .uf2 to drop on the board's drive), the program beside them slim like the rest */
static const char *const rinc_toolFiles[][2] = {
  {"WASM", "web/rinc.wasm.gz"}, {"WFUL", "web/rinc-full.wasm.gz"},
  {"UF2Z", "boards/rinc-fruitjam.uf2"}, {"CARD", "boards/rinc-card.zip"}};
/* one of this Rinc's tools, by its name (WASM, WFUL: the web players, gzipped; UF2Z: the board's firmware,
   gzipped, or as a .uf2 from runners/; CARD: its card's files, a zip), its size in *size; or 0, if it
   hasn't that one. Its own first (after its program: a build's), else its runners/ folder's (a release's) */
const uint8_t *rinc_tool(const char *name, uint32_t *size) {
  static uint8_t *tools; static uint32_t n; static int read;
  static char *fromFile[4]; static size_t fileSize[4]; static int looked[4];
  uint32_t at = 0; int k;
  if (!read) { read = 1; tools = rinc_selfSection(1, &n); }
  while (tools && at + 12 <= n) {
    char hex[9]; uint32_t len;
    memcpy(hex, tools + at + 4, 8); hex[8] = 0; len = (uint32_t)strtoul(hex, 0, 16);
    if (len > n - at - 12) break;
    if (!memcmp(tools + at, name, 4)) { *size = len; return tools + at + 12; }
    at += 12 + len;
  }
  for (k = 0; k < 4; k++)
    if (!strcmp(rinc_toolFiles[k][0], name)) {
      char path[4096]; size_t used;
      if (!looked[k] && rinc_runners(path, sizeof path) && (used = strlen(path)) + 1 + strlen(rinc_toolFiles[k][1]) < sizeof path) {
        snprintf(path + used, sizeof path - used, "/%s", rinc_toolFiles[k][1]);
        fromFile[k] = rinc_readAll(path, &fileSize[k]);
      }
      looked[k] = 1;
      if (fromFile[k] && fileSize[k] <= 0xFFFFFFFFu) { *size = (uint32_t)fileSize[k]; return (const uint8_t *)fromFile[k]; }
    }
  *size = 0;
  return 0;
}
/* a release's runners: the folder (-runners, else runners/ beside this program), into path; 0 if this
   program's own path isn't known */
static const char *rinc_runnersAt;
static int rinc_runners(char *path, size_t cap) {
  size_t k;
  if (rinc_runnersAt) return snprintf(path, cap, "%s", rinc_runnersAt) < (int)cap;
  if (!rinc_selfPath(path, cap)) return 0;
  k = strlen(path);
  while (k > 0 && path[k - 1] != '/' && path[k - 1] != '\\') k--;
  if (k >= 20 && !strncmp(path + k - 20, ".app/Contents/MacOS/", 20)) /* (macOS: in an app, its runners are inside it, Contents/Resources: tools/package.py's macApp) */
    return snprintf(path + k - 6, cap - (k - 6), "Resources/runners") < (int)(cap - (k - 6));
  return snprintf(path + k, cap - k, "runners") < (int)(cap - k);
}
/* -for name: a release's slim program for that system, runners/<system>/rinc (.exe for Windows), into
   path: the system whose name starts with name, if just one does (windows, macos, linux-arm64). 0 after
   saying why not */
static int rinc_runnerFor(const char *name, char *path, size_t cap) {
  static const char *const systems[] = {"windows-x86_64", "macos-arm64", "linux-x86_64", "linux-arm64"};
  char dir[4096]; int count = 0, i, at = 0; size_t n = strlen(name); FILE *f;
  for (i = 0; i < 4; i++)
    if (n && !strncmp(systems[i], name, n)) { count++; at = i; }
  if (count != 1) {
    fprintf(stderr, count ? "rinc: -for %s: which? " : "rinc: -for %s: no such system: ", name);
    for (i = 0; i < 4; i++) fprintf(stderr, "%s%s", i ? ", " : "", systems[i]);
    fprintf(stderr, "\n");
    return 0;
  }
  if (!rinc_runners(dir, sizeof dir)) { fprintf(stderr, "rinc: can't find my own program file\n"); return 0; }
  snprintf(path, cap, "%s/%s/rinc%s", dir, systems[at], at ? "" : ".exe");
  if (!(f = fopen(path, "rb"))) {
    fprintf(stderr, "rinc: -for %s: no %s (a release's runners/ beside rinc has each system's; -runners folder names another)\n", name, path);
    return 0;
  }
  fclose(f);
  return 1;
}

/* apps (their .rio files), each compiled to an image, as a bundle in rinc_bundleBuf: home names the app
   home means (by default the only one, or one named home), and name the storage folder (by default the
   home app's). Its size, or 0 after saying why not. A bundle with an app that runs Rio or writes apps
   (rinc_nested) carries the apps' sources instead, which it can compile. And help texts, from -docs
   name=folder: each .md file under the folder, as help/<name>/<its path there> */
int rinc_desktopProcs(rio_Vm *vm); /* (board.c: the desktop module) */
int rinc_walkFolder(const char *folder, void (*each)(const char *path, void *ud), void *ud); /* (files.c) */
/* (any: every file, but skip, not just help texts) */
/* the bundle's files, as many as there are (their paths pointed at once all are in: the lists grow) */
static rinc_File *rinc_bFiles; static char (*rinc_bPaths)[96]; static int rinc_bCount, rinc_bCap, rinc_exportTurbo;
static char rinc_exportVersion[256]; /* (-version-line's, a line each: the bundle's version.txt) */
static int rinc_bAdd(const char *data, uint32_t len) { /* (its path: rinc_bPaths[the index]) */
  if (rinc_bCount == rinc_bCap) {
    int cap = rinc_bCap ? rinc_bCap * 2 : 64; rinc_File *f = (rinc_File *)realloc(rinc_bFiles, (size_t)cap * sizeof *f); char (*p)[96];
    if (f) rinc_bFiles = f;
    if (!f || !(p = (char (*)[96])realloc(rinc_bPaths, (size_t)cap * sizeof *p))) { fprintf(stderr, "rinc: out of memory for the bundle\n"); return -1; }
    rinc_bPaths = p; rinc_bCap = cap;
  }
  rinc_bFiles[rinc_bCount].data = data; rinc_bFiles[rinc_bCount].len = len; rinc_bPaths[rinc_bCount][0] = 0;
  return rinc_bCount++;
}
typedef struct { char prefix[80]; const char *top, *skip; int bad, any; } rinc_DocWalk;
static void rinc_docFound(const char *path, void *ud) {
  rinc_DocWalk *w = (rinc_DocWalk *)ud; size_t n = strlen(path), got = 0; char full[1024], *data; FILE *f; int i;
  if (w->bad || (w->any ? (w->skip && !strcmp(path, w->skip)) || !strncmp(path, rinc_DEV "/", 4) : n < 4 || strcmp(path + n - 3, ".md"))) return; /* (dev/: its maker's, not the app's: its tests, notes) */
  snprintf(full, sizeof full, "%s/%s", w->top, path);
  if (!(data = rinc_readAll(full, &got))) { /* (or it's empty) */
    if (!(f = fopen(full, "rb"))) { fprintf(stderr, "rinc: can't open %s\n", full); w->bad = 1; return; }
    fclose(f); data = ""; got = 0;
  }
  if (got > 0xFFFFFFFFu || (i = rinc_bAdd(data, (uint32_t)got)) < 0) { w->bad = 1; return; }
  if (snprintf(rinc_bPaths[i], 96, "%s/%s", w->prefix, path) >= 96) { fprintf(stderr, "rinc: %s: its name is too long for a bundle\n", path); w->bad = 1; return; }
}
/* the apps, compiled, as a bundle (and their sources, for one that carries those), with help texts
   (docs: name=folder, each folder's .md files as help/name/...) and other files (carry: path=folder,
   all of each folder as path/...) */
static uint32_t rinc_makeBundle(const char *const *apps, int n, const char *home, const char *name, const char *const *docs, int ndocs,
                                const char *const *carry, int ncarry) {
  static rinc_App list[rinc_ARGS_APPS];
  static const char *srcs[rinc_ARGS_APPS]; static uint32_t srcLens[rinc_ARGS_APPS];
  uint32_t size; int i, k;
  for (i = 0; i < n; i++) {
    rinc_App *a = &list[i]; FILE *f = fopen(apps[i], "rb"); size_t len; const char *line;
    if (!f) { fprintf(stderr, "rinc: can't open %s\n", apps[i]); return 0; }
    len = fread(rinc_src, 1, sizeof rinc_src, f); fclose(f);
    rinc_stem(apps[i], a->name, sizeof a->name);
    for (k = 0; k < i; k++) if (!strcmp(list[k].name, a->name)) { fprintf(stderr, "rinc: two apps named %s\n", a->name); return 0; }
    a->info[0] = 0; /* (its description: the first line, without the #) */
    if (len && rinc_src[0] == '#') {
      for (line = rinc_src + 1; *line == ' '; line++) {}
      for (k = 0; k < (int)sizeof a->info - 1 && line + k < rinc_src + len && line[k] != '\n' && line[k] != '\r'; k++) a->info[k] = line[k];
      a->info[k] = 0;
    }
    rinc_setAppName(a->name);
      if (rinc_start(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, rinc_put) || !(size = rinc_makeImage(apps[i], 0))) return 0;
    { /* (its image, and its source, for a bundle that carries those) */
      char *img = (char *)malloc(size), *src = (char *)malloc(len ? len : 1);
      if (!img || !src) { fprintf(stderr, "rinc: out of memory for the bundle\n"); return 0; }
      memcpy(img, rinc_image, size); memcpy(src, rinc_src, len);
      a->data = img; a->len = size; a->image = 1;
      srcs[i] = src; srcLens[i] = (uint32_t)len;
    }
  }
  if (!home) { /* (the only app, or one named home) */
    for (i = 0; i < n && strcmp(list[i].name, "home"); i++) {}
    if (n == 1) home = list[0].name;
    else if (i < n) home = "home";
    else { fprintf(stderr, "rinc: which app is home? (-home name)\n"); return 0; }
  }
  for (i = 0; i < n && strcmp(list[i].name, home); i++) {}
  if (n && i == n) { fprintf(stderr, "rinc: -home %s isn't one of the apps\n", home); return 0; }
  { /* the files: apps/name/name.rioi, and apps/name/name.info for a description (or apps/name/name.rio);
       then the help texts */
    rinc_DocWalk walk;
    walk.bad = 0; walk.any = 0; walk.skip = 0; rinc_bCount = 0;
    for (i = 0; i < n; i++) {
      if (rinc_nested) {
        if ((k = rinc_bAdd(srcs[i], srcLens[i])) < 0) return 0;
        snprintf(rinc_bPaths[k], 96, "apps/%.32s/%.32s.rio", list[i].name, list[i].name);
        continue;
      }
      if ((k = rinc_bAdd(list[i].data, list[i].len)) < 0) return 0;
      snprintf(rinc_bPaths[k], 96, "apps/%.32s/%.32s.rioi", list[i].name, list[i].name);
      if (!list[i].info[0]) continue;
      if ((k = rinc_bAdd(list[i].info, (uint32_t)strlen(list[i].info))) < 0) return 0;
      snprintf(rinc_bPaths[k], 96, "apps/%.32s/%.32s.info", list[i].name, list[i].name);
    }
    for (i = 0; i < n; i++) { /* (an app in a folder of its own name: its other files, apps/<name>/..., help texts and all) */
      char folder[1100], main[48]; size_t k = strlen(apps[i]), d;
      while (k > 0 && apps[i][k - 1] != '/' && apps[i][k - 1] != '\\') k--;
      for (d = k > 0 ? k - 1 : 0; d > 0 && apps[i][d - 1] != '/' && apps[i][d - 1] != '\\'; d--) {}
      if (k == 0 || k - 1 - d != strlen(list[i].name) || strncmp(apps[i] + d, list[i].name, k - 1 - d)) continue;
      snprintf(folder, sizeof folder, "%.*s", (int)(k - 1), apps[i]);
      snprintf(main, sizeof main, "%s.rio", list[i].name);
      snprintf(walk.prefix, sizeof walk.prefix, "apps/%s", list[i].name);
      walk.top = folder; walk.any = 1; walk.skip = main; /* (the main one's in already: an image, or its source) */
      rinc_walkFolder(folder, rinc_docFound, &walk);
      walk.any = 0; walk.skip = 0;
      if (walk.bad) return 0;
    }
    for (i = 0; i < ndocs; i++) { /* (name=folder) */
      const char *eq = strchr(docs[i], '=');
      if (!eq || eq == docs[i] || eq - docs[i] > 32 || !eq[1]) { fprintf(stderr, "rinc: -docs takes name=folder: %s\n", docs[i]); return 0; }
      snprintf(walk.prefix, sizeof walk.prefix, "help/%.*s", (int)(eq - docs[i]), docs[i]);
      walk.top = eq + 1;
      if (rinc_walkFolder(walk.top, rinc_docFound, &walk)) { fprintf(stderr, "rinc: can't read the folder %s\n", walk.top); return 0; }
      if (walk.bad) return 0;
    }
    for (i = 0; i < ncarry; i++) { /* (path=folder) */
      const char *eq = strchr(carry[i], '=');
      int at = eq ? (int)(eq - carry[i]) : 0;
      if (!eq || !eq[1] || at > 64 || strstr(carry[i], "..") || !(!strncmp(carry[i], "apps/", 5) || !strncmp(carry[i], "help/", 5) || !strncmp(carry[i], "lib/", 4))) {
        fprintf(stderr, "rinc: -files takes path=folder, the path under apps/, help/ or lib/: %s\n", carry[i]);
        return 0;
      }
      snprintf(walk.prefix, sizeof walk.prefix, "%.*s", at, carry[i]);
      walk.top = eq + 1; walk.any = 1;
      if (rinc_walkFolder(walk.top, rinc_docFound, &walk)) { fprintf(stderr, "rinc: can't read the folder %s\n", walk.top); return 0; }
      walk.any = 0;
      if (walk.bad) return 0;
    }
    if (rinc_exportVersion[0]) { /* (-version-line: its maker's lines, after Rinc's in /sys/version.txt) */
      if ((i = rinc_bAdd(rinc_exportVersion, (uint32_t)strlen(rinc_exportVersion))) < 0) return 0;
      snprintf(rinc_bPaths[i], 96, "version.txt");
    }
    if (rinc_exportTurbo) { /* (-turbo: the game's turbo setting, a default the player's own setting wins over) */
      if ((i = rinc_bAdd("on", 2)) < 0) return 0;
      snprintf(rinc_bPaths[i], 96, "settings/turbo");
    }
    for (i = 0; i < rinc_bCount; i++) rinc_bFiles[i].path = rinc_bPaths[i];
    size = rinc_bundleSize(rinc_bFiles, rinc_bCount);
    free(rinc_bundleBuf);
    if (!size || !(rinc_bundleBuf = (uint8_t *)malloc(size)) || !(size = rinc_bundleWrite(rinc_bundleBuf, size, name ? name : home, home, rinc_bFiles, rinc_bCount))) { fprintf(stderr, "rinc: too much to bundle\n"); return 0; }
  }
  return size;
}
static int rinc_exportTools; /* (-tools) */
static int rinc_hasTools(const char *prog, long n) { return n >= 16 && !memcmp(prog + n - 8, rinc_TOOLS_MAGIC, 8); }
/* -tools from a slim program (a release's: its tools in runners/): the tools this Rinc finds (rinc_tool: its
   own, else runners/'s) put after prog, as a build carries them; prog realloc'd, *n its new length (0: no room) */
static char *rinc_withTools(char *prog, long *n) {
  static const char *const names[] = {"WASM", "WFUL", "UF2Z", "CARD"};
  uint32_t size, total = 0; const uint8_t *data; char *p, *at; int k;
  for (k = 0; k < 4; k++) if (rinc_tool(names[k], &size)) total += 12 + size;
  if (!(p = (char *)realloc(prog, (size_t)*n + total + 16))) { free(prog); return 0; }
  at = p + *n;
  for (k = 0; k < 4; k++)
    if ((data = rinc_tool(names[k], &size))) {
      char hex[9]; snprintf(hex, sizeof hex, "%08lx", (unsigned long)size);
      memcpy(at, names[k], 4); memcpy(at + 4, hex, 8); memcpy(at + 12, data, size); at += 12 + size;
    }
  { char hex[9]; snprintf(hex, sizeof hex, "%08lx", (unsigned long)total); memcpy(at, hex, 8); memcpy(at + 8, rinc_TOOLS_MAGIC, 8); }
  *n += total + 16;
  return p;
}
static int rinc_exportNative(const char *path, const char *runner, uint32_t size) {
  char self[4096], tail[12], *prog = 0; FILE *f; long n = 0; int r;
  if (!runner && !rinc_selfPath(self, sizeof self)) self[0] = 0;
  if ((f = fopen(runner ? runner : self, "rb"))) { /* (the program alone: not an export's bundle, nor a Rinc's tools) */
    if (!fseek(f, 0, SEEK_END) && (n = rinc_programLength(f, ftell(f), rinc_exportTools)) > 0 && (prog = malloc((size_t)n)) && (fseek(f, 0, SEEK_SET) || fread(prog, 1, (size_t)n, f) != (size_t)n)) { free(prog); prog = 0; }
    fclose(f);
  }
  if (!prog) { fprintf(stderr, runner ? "rinc: can't read %s\n" : "rinc: can't read my own program file\n", runner); return 1; }
  if (rinc_exportTools && !rinc_hasTools(prog, n) && !(prog = rinc_withTools(prog, &n))) { fprintf(stderr, "rinc: no room for the tools\n"); return 1; }
  memcpy(tail, &size, 4); memcpy(tail + 4, rinc_BUNDLE_MAGIC, 8);
  r = rinc_writeFile(path, prog, (size_t)n, rinc_bundleBuf, size, tail, 12);
  free(prog);
#ifndef _WIN32
  if (!r) chmod(path, 0755);
#endif
  return r;
}

#if rinc_WEB
extern const char rinc_webPage[]; /* (the players: rinc's tools, WASM and WFUL) */
#endif
/* base64 of b (n long) into out, which has room for 4 * ((n + 2) / 3) characters */
static size_t rinc_base64(const uint8_t *b, size_t n, char *out) {
  static const char d[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  size_t i, k = 0;
  for (i = 0; i < n; i += 3) {
    uint32_t v = (uint32_t)b[i] << 16 | (i + 1 < n ? (uint32_t)b[i + 1] << 8 : 0) | (i + 2 < n ? b[i + 2] : 0);
    out[k++] = d[v >> 18]; out[k++] = d[v >> 12 & 63];
    out[k++] = i + 1 < n ? d[v >> 6 & 63] : '='; out[k++] = i + 2 < n ? d[v & 63] : '=';
  }
  return k;
}
/* -web: the page, with the title (the home app's name), the player (gzipped: with the compiler if an app
   runs Rio itself) and the bundle in place of {{TITLE}}, {{WASM}} and {{APP}}; and {{EMPTY}}, whether it
   has no apps: a Rinc with nothing installed (rinc_webEmpty), with the compiler, to run what's dropped */
static int rinc_webEmpty;
#if rinc_WEB
/* the page's template: runners/web/page.html, if there (a release's: to see the whole page, and to change
   it), else the one built in (src/web/page.html). {{TITLE}}, {{APP}}, {{WASM}} and {{EMPTY}} filled in */
static const char *rinc_webTemplate(void) {
  static char *got; static int looked;
  char path[4096]; size_t n, used;
  if (!looked) {
    looked = 1;
    if (rinc_runners(path, sizeof path) && (used = strlen(path)) + 16 < sizeof path) {
      snprintf(path + used, sizeof path - used, "/web/page.html");
      if ((got = rinc_readAll(path, &n)) && (got = realloc(got, n + 1))) got[n] = 0;
    }
  }
  return got ? got : rinc_webPage;
}
#endif
static int rinc_exportWeb(const char *path, const char *app, uint32_t size) {
#if rinc_WEB
  const char *p = rinc_webTemplate(), *name = app, *q; char *wasm, *img, title[256]; size_t nw, ni, k = 0; FILE *f; int bad = 0;
  uint32_t nplayer; const uint8_t *player = rinc_tool(rinc_nested ? "WFUL" : "WASM", &nplayer);
  if (!player && rinc_nested) { fprintf(stderr, "rinc: an app runs Rio itself, and no web player here that can (a release has it, runners/web/rinc-full.wasm.gz beside rinc; a build, with RINC_WEB_WASM_FULL)\n"); return 1; }
  if (!player) { fprintf(stderr, "rinc: no web player here (a release has it, runners/web/rinc.wasm.gz beside rinc; a build, after its program)\n"); return 1; }
  if (rinc_webEmpty) name = "Rinc";
  for (q = name; *q; q++) if (*q == '/' || *q == '\\') name = q + 1;
  while (name[k] && name[k] != '.' && k < sizeof title - 1) { title[k] = strchr("<>&\"", name[k]) ? '_' : name[k]; k++; }
  title[k] = 0;
  wasm = malloc(4 * (nplayer / 3 + 1)); img = malloc(4 * (size / 3 + 1));
  if (!wasm || !img || !(f = fopen(path, "wb"))) { free(wasm); free(img); fprintf(stderr, "rinc: can't write %s\n", path); return 1; }
  nw = rinc_base64(player, nplayer, wasm); ni = rinc_base64(rinc_bundleBuf, size, img);
  while (*p) {
    if (!strncmp(p, "{{TITLE}}", 9)) { fputs(title, f); p += 9; }
    else if (!strncmp(p, "{{WASM}}", 8)) { fwrite(wasm, 1, nw, f); p += 8; }
    else if (!strncmp(p, "{{APP}}", 7)) { fwrite(img, 1, ni, f); p += 7; }
    else if (!strncmp(p, "{{EMPTY}}", 9)) { fputs(rinc_webEmpty ? "true" : "false", f); p += 9; }
    else fputc(*p++, f);
  }
  bad = ferror(f); if (fclose(f)) bad = 1;
  free(wasm); free(img);
  if (bad) { fprintf(stderr, "rinc: can't write %s\n", path); return 1; }
  return 0;
#else
  (void)path; (void)app; (void)size;
  fprintf(stderr, "rinc: this rinc was built without the web player (RINC_WEB_WASM)\n");
  return 1;
#endif
}

/* the sound -frames made, as a 16-bit stereo WAV file */
static int rinc_saveWav(const char *path, uint32_t frames) {
  FILE *f = fopen(path, "wb"); uint32_t bytes = frames * 4, v;
  unsigned char h[44] = {'R', 'I', 'F', 'F', 0, 0, 0, 0, 'W', 'A', 'V', 'E', 'f', 'm', 't', ' ', 16, 0, 0, 0, 1, 0, 2, 0,
                         0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 16, 0, 'd', 'a', 't', 'a'};
  if (!f) return -1;
  v = 36 + bytes; memcpy(h + 4, &v, 4); v = rinc_RATE; memcpy(h + 24, &v, 4); v = rinc_RATE * 4; memcpy(h + 28, &v, 4);
  fwrite(h, 1, 40, f); fwrite(&bytes, 4, 1, f); fwrite(rinc_wav, 4, frames, f);
  return fclose(f);
}

/* -type: what to type, as fast as the app takes it (\n Enter, \e Esc, \t Tab, \\ a backslash, and \xHH
   a byte as a terminal sends it: \x13 Ctrl+S, \x1b[1;5C Ctrl+right); and \s with t, e, q, r, l or o, the system
   key with Tab, Esc, Q, R, L or O (held a frame, then let go: the typing waits for what it does); and \u, the
   typing waiting there until -ctrl's Ctrl is let go */
static const char *rinc_typing;
static FILE *rinc_meterFile; /* (-meter's) */
static void rinc_meterLine(const char *line) { fputs(line, rinc_meterFile); fputc('\n', rinc_meterFile); }
static int rinc_ctrlFrames, rinc_shiftFrames, rinc_altFrames, rinc_frameNow; /* (-ctrl n, -shift n, -alt n: Ctrl, Shift or Alt held for the first n frames, as pc.modsHeld says) */
/* the time in a run of -frames: the frames' (60 a second), as its sound is (-wav), however fast they run */
static double rinc_now(void) { return (double)rinc_frameNow / 60.0; }
static int rinc_typedSys, rinc_typedSysShift, rinc_sysFrames; /* (\s: its keys (\sR: Shift too), and the frames left of it: 2 held, 1 let go) */
static int rinc_hex(int c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
static void rinc_typeMore(void) {
  static int room = -1; /* (with nothing waiting: \s waits for what's typed before it to be taken) */
  if (room < 0) room = rinc_textRoom();
  while (rinc_typing && *rinc_typing && rinc_textRoom() > 0 && !rinc_sysFrames && !rinc_launch) {
    int c;
    if (rinc_typing[0] == '\\' && rinc_typing[1] == 's' && rinc_textRoom() < room) return;
    if (rinc_typing[0] == '\\' && rinc_typing[1] == 'w') { /* (until what's typed before it is taken: the rest is for the app's next frame) */
      if (rinc_textRoom() < room) return;
      rinc_typing += 2;
      continue;
    }
    if (rinc_typing[0] == '\\' && rinc_typing[1] == 'f') { /* (a frame passes: for what -hold does meanwhile) */
      static int waited;
      if (!waited) { waited = 1; return; }
      waited = 0;
      rinc_typing += 2;
      continue;
    }
    if (rinc_typing[0] == '\\' && rinc_typing[1] == 'u') { /* (until Ctrl's let go) */
      if (rinc_frameNow < rinc_ctrlFrames) return;
      rinc_typing += 2;
      continue;
    }
    c = (unsigned char)*rinc_typing++;
    if (c == '\\' && *rinc_typing) {
      c = (unsigned char)*rinc_typing++;
      if (c == 'e') { rinc_textEsc(); continue; }
      if (c == 's' && *rinc_typing) {
        c = (unsigned char)*rinc_typing++;
        rinc_typedSysShift = c == 'R';
        rinc_typedSys = c == 't' ? rinc_SysKey_tab : c == 'e' ? rinc_SysKey_esc : c == 'q' ? rinc_SysKey_q : c == 'r' || c == 'R' ? rinc_SysKey_r : c == 'l' ? rinc_SysKey_l : c == 'o' ? rinc_SysKey_o : c == 'p' ? rinc_SysKey_p : c == 'm' ? rinc_SysKey_m : c == 'h' ? rinc_SysKey_h : 0;
        rinc_sysFrames = 2;
        return;
      }
      if (c == 'x' && rinc_hex(rinc_typing[0]) >= 0 && rinc_hex(rinc_typing[1]) >= 0) {
        c = rinc_hex(rinc_typing[0]) * 16 + rinc_hex(rinc_typing[1]);
        rinc_typing += 2;
      } else c = c == 'n' ? 13 : c == 't' ? 9 : c;
    }
    rinc_textPush(c);
  }
}

/* -type's input, during long work (rinc_inputPoll): what's typed next comes as time passes (a \f each poll),
   and stops the work as a key would */
static void rinc_typedInputPoll(void) {
  int room = rinc_textRoom(), sys = rinc_sysFrames;
  rinc_typeMore();
  if (rinc_textRoom() != room || rinc_sysFrames != sys) rinc_inputCount++;
}
#if rinc_SDL
/* a window's input, during long work (rinc_inputPoll), every few milliseconds: any key, mouse or controller
   button event waiting counts (left for the loop, which takes them all each frame: they're new) */
static void rinc_sdlInputPoll(void) {
  static Uint64 at;
  Uint64 now = SDL_GetTicksNS();
  if (now - at < 4000000) return;
  at = now;
  SDL_PumpEvents();
  if (SDL_PeepEvents(0, 0, SDL_PEEKEVENT, SDL_EVENT_KEY_DOWN, SDL_EVENT_KEY_UP) > 0 ||
      SDL_PeepEvents(0, 0, SDL_PEEKEVENT, SDL_EVENT_MOUSE_MOTION, SDL_EVENT_MOUSE_WHEEL) > 0 ||
      SDL_PeepEvents(0, 0, SDL_PEEKEVENT, SDL_EVENT_GAMEPAD_BUTTON_DOWN, SDL_EVENT_GAMEPAD_BUTTON_UP) > 0)
    rinc_inputCount++;
}
/* the keys held (pc.keyHeld), from SDL's keyboard: each one's key as the layout has it, without modifiers */
static void rinc_sdlKeysHeld(const bool *k) {
  static const SDL_Keycode named[] = {SDLK_RETURN, SDLK_KP_ENTER, SDLK_BACKSPACE, SDLK_TAB, SDLK_ESCAPE, SDLK_LEFT, SDLK_RIGHT, SDLK_UP, SDLK_DOWN, SDLK_HOME, SDLK_END, SDLK_DELETE, SDLK_PAGEUP, SDLK_PAGEDOWN,
    SDLK_F1, SDLK_F2, SDLK_F3, SDLK_F4, SDLK_F5, SDLK_F6, SDLK_F7, SDLK_F8, SDLK_F9, SDLK_F10, SDLK_F11, SDLK_F12};
  static const uint8_t codes[] = {13, 13, 8, 9, 27, 128, 129, 130, 131, 132, 133, 134, 135, 136, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151};
  int s, j;
  rinc_keyHold(-1, 0);
  for (s = 0; s < SDL_SCANCODE_COUNT; s++)
    if (k[s]) {
      SDL_Keycode c = SDL_GetKeyFromScancode((SDL_Scancode)s, SDL_KMOD_NONE, false);
      if (c >= 32 && c < 127) rinc_keyHold((int)c, 1);
      for (j = 0; j < (int)(sizeof named / sizeof named[0]); j++)
        if (c == named[j]) rinc_keyHold(codes[j], 1);
    }
  rinc_keysKnown = 1;
}
#endif

/* -hold: buttons held, as a controller would, in frames counted from 0: "a 10-40, right 20-30" (names:
   left right up down a b x y lb rb ls rs start back; and the sticks pushed all the way: lsleft lsright
   lsup lsdown, rsleft rsright rsup rsdown, and the triggers, lt rt, into rinc_axes; and keys, for pc.keyHeld:
   space enter backspace tab esc home end delete pgup pgdn, key and a letter or digit, keyq say, and the
   arrows, as keys too; and another player's buttons, p1 to p3 before the name: p1a, p2start; and sys,
   the system key held alone, rinc_holdingSys): the buttons for frame i */
static const char *rinc_holding;
/* -click: the mouse's left button pressed for a frame at a place, in screen pixels: "100,50@10, 30,80@20"
   (moved there in frame 10 and pressed, let go the frame after) */
static const char *rinc_clicking;
static void rinc_clicks(int frame) {
  const char *s = rinc_clicking; int x, y, f, n, down = 0;
  while (s && *s) {
    while (*s == ' ' || *s == ',') s++;
    if (!*s || sscanf(s, "%d,%d@%d%n", &x, &y, &f, &n) != 3) break;
    s += n;
    if (frame == f) { rinc_mouseMove((float)x, (float)y); down = 1; }
  }
  if (rinc_clicking) rinc_mouseButtons(down);
}
static uint16_t rinc_held(int frame) {
  static const char *names[14] = {"left", "right", "up", "down", "a", "b", "x", "y", "lb", "rb", "ls", "rs", "start", "back"};
  static const char *sticks[8] = {"lsleft", "lsright", "lsup", "lsdown", "rsleft", "rsright", "rsup", "rsdown"};
  static const char *keys[10] = {"space", "enter", "backspace", "tab", "esc", "home", "end", "delete", "pgup", "pgdn"};
  static const uint8_t codes[10] = {32, 13, 8, 9, 27, 132, 133, 134, 135, 136};
  const char *s = rinc_holding;
  uint16_t bits = 0;
  memset(rinc_axes, 0, 6 * sizeof rinc_axes[0]);
  memset(rinc_playerButtons, 0, sizeof rinc_playerButtons);
  rinc_keyHold(-1, 0);
  rinc_keysKnown = 1;
  while (s && *s) {
    char name[12]; int first, last, n = 0, k;
    while (*s == ' ' || *s == ',') s++;
    if (!*s || sscanf(s, "%11[a-z0-9] %d-%d%n", name, &first, &last, &n) != 3) break;
    s += n;
    if (frame < first || frame > last) continue;
    if (name[0] == 'p' && name[1] >= '1' && name[1] <= '3') { /* (another player's) */
      for (k = 0; k < 14; k++) if (!strcmp(name + 2, names[k])) rinc_playerButtons[name[1] - '0'] |= (uint16_t)(1 << k);
      continue;
    }
    for (k = 0; k < 14; k++)
      if (!strcmp(name, names[k])) {
        bits |= (uint16_t)(1 << k);
        if (k < 4) rinc_keyHold(128 + k, 1); /* (the arrows: keys too) */
      }
    for (k = 0; k < 10; k++)
      if (!strcmp(name, keys[k])) rinc_keyHold(codes[k], 1);
    if (!strncmp(name, "key", 3) && name[3] && !name[4]) rinc_keyHold(name[3], 1);
    for (k = 0; k < 8; k++) /* (left stick 0, 1; right 2, 3: x, then y, + right and down) */
      if (!strcmp(name, sticks[k])) rinc_axes[k / 4 * 2 + (k % 4) / 2] = (int16_t)(k % 2 ? 32767 : -32767);
    if (!strcmp(name, "lt") || !strcmp(name, "rt")) rinc_axes[name[0] == 'l' ? 4 : 5] = 32767; /* (the triggers, all the way) */
  }
  return bits;
}

/* -hold's sys: the system key held this frame (alone, its strip shown) */
static int rinc_holdingSys(int frame) {
  const char *s = rinc_holding; int first, last, n;
  while (s && (s = strstr(s, "sys ")) && sscanf(s, "sys %d-%d%n", &first, &last, &n) == 2) {
    if (frame >= first && frame <= last) return 1;
    s += n;
  }
  return 0;
}

/* -hold's presses, stamped as a platform's events are (pc.pressTime): each button whose run starts in this
   frame, as if it came halfway since the frame before, and each after it in the list a thousandth of a
   frame later (so a test can order presses within a frame) */
static void rinc_heldPresses(int frame) {
  static const char *names[13] = {"left", "right", "up", "down", "a", "b", "x", "y", "lb", "rb", "ls", "rs", "start"};
  const char *s = rinc_holding; int order = 0;
  while (s && *s) {
    char name[12]; int first, last, n = 0, k, p = 0;
    while (*s == ' ' || *s == ',') s++;
    if (!*s || sscanf(s, "%11[a-z0-9] %d-%d%n", name, &first, &last, &n) != 3) break;
    s += n;
    if (frame != first) continue;
    if (name[0] == 'p' && name[1] >= '1' && name[1] <= '3') p = name[1] - '0'; /* (another player's) */
    for (k = 0; k < 13; k++)
      if (!strcmp(name + (p ? 2 : 0), names[k])) rinc_pressAt(k, p, (frame - 0.5 + order++ / 1000.0) / 60.0);
  }
}

/* storage (files.c) */
const char *rinc_storageStart(const char *name);
const char *rinc_storageAt(const char *dir);
void rinc_mkdirsFor(const char *file);

/* an app, by name, started as on every Rinc (rinc_appBegin, rinc_appRun): from storage, else the
   bundle; or, for rinc app.rio, that file, which is home for the session (rinc_hostHome: its name, and
   rinc_hostApp: its file). What goes wrong is on the screen (and printed): 0, or -1 */
static const char *rinc_hostApp; static char rinc_hostHome[40];
static int rinc_openApp(const char *name) {
  name = rinc_appFor(name); /* (home: rinc_homeName's) */
  if (rinc_appBegin(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, name, rinc_put)) return -1;
  if (rinc_hostApp && !strcmp(name, rinc_hostHome))
    return rinc_appRunHost(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, name, rinc_useFolder(rinc_hostApp));
  if (rinc_readApp(name, 0, 0) == -1 && !rinc_bundled(name)) { rinc_appFail(name, ": no app of this name (rinc -install its folder, or a bundle with it, such as a release's rinc-system-apps.zip)"); return -1; }
  return rinc_appStart(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, name);
}
/* pc.launch, or the system key: to rinc_launchName */
static void rinc_switch(void) { rinc_launch = 0; rinc_openApp(rinc_launchName); }

/* an installed app's help texts: each .md file under its help folder, copied into its folder in storage */
typedef struct { const char *from, *name; int bad; } rinc_HelpCopy;
static void rinc_helpCopied(const char *path, void *ud);
static void rinc_appFileCopied(const char *path, void *ud) { /* (all of an app's folder: but its dev folder, its maker's) */
  if (strncmp(path, rinc_DEV "/", 4)) rinc_helpCopied(path, ud);
}
static void rinc_helpCopied(const char *path, void *ud) { /* (each file of an app's folder) */
  rinc_HelpCopy *h = (rinc_HelpCopy *)ud; char full[1100], to[256]; size_t got; FILE *f;
  snprintf(full, sizeof full, "%s/%s", h->from, path);
  snprintf(to, sizeof to, "/rinc/apps/%s/%s", h->name, path);
  if (!(f = fopen(full, "rb"))) { h->bad = 1; return; }
  got = fread(rinc_src, 1, sizeof rinc_src, f); fclose(f);
  if (rinc_fs->open(to, 1) || rinc_fs->write(rinc_src, (int)got) != (int)got || rinc_fs->close()) h->bad = 1;
}
/* what installing says: printed (to stderr, if err), and on the screen too while rinc_telling (a drop on
   the window) */
static int rinc_telling;
static void rinc_tell(int err, const char *format, ...) {
  char text[1400]; va_list a;
  va_start(a, format);
  vsnprintf(text, sizeof text, format, a);
  va_end(a);
  fputs(text, err ? stderr : stdout);
  if (rinc_telling) {
    char *line = text, *e;
    for (; *line; line = e) { /* (the screen's line breaks are \r\n) */
      for (e = line; *e && *e != '\n'; e++) {}
      rinc_consolePut(line, (int)(e - line));
      if (*e) { rinc_consolePut("\r\n", 2); e++; }
    }
  }
}

/* a bundle of apps (a zip, such as a release's rinc-system-apps.zip), installed (rinc_zipInstall),
   read from its file. 0, or 1 (said why) */
static FILE *rinc_zip;
static int rinc_zipRead(uint32_t at, uint8_t *buf, uint32_t n) { return fseek(rinc_zip, (long)at, SEEK_SET) ? -1 : (int)fread(buf, 1, n, rinc_zip); }
static void rinc_zipTold(int err, const char *text) { rinc_tell(err, "%s", text); }
static int rinc_installZip(const char *path, const char *root) {
  static rinc_Zip z; long size; int bad;
  if (!(rinc_zip = fopen(path, "rb"))) { rinc_tell(1, "rinc: can't open %s\n", path); return 1; }
  fseek(rinc_zip, 0, SEEK_END); size = ftell(rinc_zip);
  z.size = size > 0 && size < 0x7FFFFFFFL ? (uint32_t)size : 0; z.read = rinc_zipRead; z.name = path; z.tell = rinc_zipTold;
  z.cap = 16u << 20; /* (room for its biggest file) */
  if (!(z.work = (uint8_t *)malloc(z.cap))) { rinc_tell(1, "rinc: no room to install %s\n", path); fclose(rinc_zip); return 1; }
  bad = rinc_zipInstall(&z);
  fclose(rinc_zip); free(z.work);
  if (bad) return 1;
  rinc_tell(0, "installed %d files from %s, in %s:%s\n", z.files, path, root, *z.apps ? z.apps : " no apps");
  return 0;
}

/* -install: an app's .rio file (and, in a folder of its own name, all of that folder but its dev
   folder: a folder argument is its main file, rinc_appArg), or a bundle of apps (a .zip:
   rinc_installZip). Into storage. 0, or 1 (said why) */
static int rinc_install(const char *what0, const char *root) {
  char what[1100], name[40], cmd[1400]; const char *base, *dot; size_t k, n; FILE *f; int got = 0;
  snprintf(what, sizeof what, "%s", what0);
  n = strlen(what);
  if (n > 4 && (!strcmp(what + n - 4, ".zip") || !strcmp(what + n - 4, ".ZIP"))) return rinc_installZip(what, root);
  while (n > 1 && (what[n - 1] == '/' || what[n - 1] == '\\')) what[--n] = 0; /* (a folder, written with a slash) */
  base = strrchr(what, '/');
  base = base ? base + 1 : what;
  if (strrchr(base, '\\')) base = strrchr(base, '\\') + 1;
  dot = strstr(base, ".rio");
  n = dot ? (size_t)(dot - base) : strlen(base);
  if (!dot) {
    rinc_tell(1, "rinc: %s: install an app's .rio file, its folder, or a bundle of apps (a .zip, such as a release's rinc-system-apps.zip)\n", what0);
    return 1;
  }
  for (k = 0; k < n && k < sizeof name - 1; k++) {
    char c = base[k];
    if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-')) { rinc_tell(1, "rinc: %s: names are letters, digits, _ and -\n", what0); return 1; }
    name[k] = c;
  }
  name[k] = 0;
  if (dot) { /* a file of one's own */
    rinc_HelpCopy h; char folder[1100];
    if (!(f = fopen(what, "rb"))) { rinc_tell(1, "rinc: can't open %s\n", what); return 1; }
    got = (int)fread(rinc_src, 1, sizeof rinc_src, f); fclose(f);
    snprintf(cmd, sizeof cmd, "/rinc/apps/%s/%s.rio", name, name);
    if (rinc_fs->open(cmd, 1) || rinc_fs->write(rinc_src, got) != got || rinc_fs->close()) { rinc_tell(1, "rinc: can't write %s\n", name); return 1; }
    snprintf(folder, sizeof folder, "%.*s", (int)(base - what > 0 ? base - what - 1 : 0), what); /* (in a folder of its own name: all of it, but its dev folder) */
    h.from = folder; h.name = name; h.bad = 0;
    k = (size_t)(base - what);
    if (k > n && !strncmp(what + k - 1 - n, name, n) && (k - 1 == n || what[k - 2 - n] == '/' || what[k - 2 - n] == '\\')) {
      rinc_walkFolder(folder, rinc_appFileCopied, &h);
    }
    if (h.bad) { rinc_tell(1, "rinc: can't copy all of %s\n", name); return 1; }
  }

  rinc_tell(0, "installed %s, in %s/apps/%s\n", name, root, name);
  return 0;
}

/* a file dropped on the window (or named by -drop): a bundle (a .zip) or an app (its folder, or its .rio file) installed, as
rinc -install does; then home, if there is one now */
static const char *rinc_root;
static int rinc_stickFrom(const char *path) { /* (a zip, or a folder, as the stick: 0, or -1 said why) */
  size_t n; char *zip; const char *name = path + strlen(path); char dir[600]; struct stat st;
  snprintf(dir, sizeof dir, "%s", path);
  for (n = strlen(dir); n > 1 && (dir[n - 1] == '/' || dir[n - 1] == '\\'); n--) dir[n - 1] = 0;
  for (name = dir + strlen(dir); name > dir && name[-1] != '/' && name[-1] != '\\'; name--) {}
  if (!stat(dir, &st) && (st.st_mode & S_IFDIR)) { /* (a folder: written to as it's changed) */
    rinc_stickFolderSet(dir, name);
    rinc_noticeShow("In, as /stick: ", name);
    rinc_tell(0, "%s is in, as /stick (Files): a folder, changed as it's written to\n", name);
    return 0;
  }
  zip = rinc_readAll(path, &n); name = path + strlen(path);
  while (name > path && name[-1] != '/' && name[-1] != '\\') name--;
  if (!zip || n > 0xFFFFFFFFu || rinc_stickMount((uint8_t *)zip, (uint32_t)n, name)) { free(zip); fprintf(stderr, "rinc: %s isn't a zip Rinc can read\n", path); return -1; }
  rinc_noticeShow("In, as /stick: ", name);
  rinc_tell(0, "%s is in, as /stick (Files)\n", name);
  return 0;
}
/* the stick, downloaded (its command): a zip in the Downloads folder (or -downloads'), under its name,
   with (2), (3)... before .zip when that's taken */
static const char *rinc_downloads;
static void rinc_stickSaveFile(const uint8_t *zip, uint32_t size, const char *name) {
  char dir[1024], path[1200], stem[80]; const char *home = getenv("USERPROFILE"); size_t k = strlen(name); int n; FILE *f;
  if (!home) home = getenv("HOME");
  if (rinc_downloads) snprintf(dir, sizeof dir, "%s", rinc_downloads);
  else snprintf(dir, sizeof dir, "%s/Downloads", home ? home : ".");
  snprintf(stem, sizeof stem, "%.*s", (int)(k > 4 && !strcmp(name + k - 4, ".zip") ? k - 4 : k), name);
  for (n = 1; n < 100; n++) {
    if (n == 1) snprintf(path, sizeof path, "%s/%s.zip", dir, stem);
    else snprintf(path, sizeof path, "%s/%s (%d).zip", dir, stem, n);
    if (!(f = fopen(path, "rb"))) break;
    fclose(f);
  }
  if (!(f = fopen(path, "wb")) || fwrite(zip, 1, size, f) != size) { if (f) fclose(f); rinc_tell(1, "rinc: can't write %s\n", path); return; }
  fclose(f);
  rinc_tell(0, "the stick, downloaded: %s\n", path);
}
static void rinc_drop(const char *path) {
  int bad; size_t n = strlen(path);
  if (rinc_hasHome()) { /* (a Rinc with apps: a zip, or a folder that's no app's, is a stick plugged in: plans/drives.md) */
    struct stat st; const char *app = rinc_appArg(path);
    int folder = !stat(path, &st) && (st.st_mode & S_IFDIR), isApp = folder && app != path && !stat(app, &st); /* (an app's folder: its name.rio in it, installed as before) */
    if ((n > 4 && (!strcmp(path + n - 4, ".zip") || !strcmp(path + n - 4, ".ZIP"))) || (folder && !isApp)) { rinc_stickFrom(path); return; }
  }
  rinc_showLog = 1;
  rinc_telling = 1;
  rinc_consolePut("\r\n", 2);
  bad = rinc_install(rinc_appArg(path), rinc_root);
  rinc_telling = 0;
  rinc_dropped(bad);
}

#if rinc_SDL
static SDL_AudioStream *rinc_audio;
static void rinc_lockAudio(int on) { if (on) SDL_LockAudioStream(rinc_audio); else SDL_UnlockAudioStream(rinc_audio); }
/* SDL wants more sound: mix it (SDL holds the stream's lock meanwhile, as host procs do) */
static void rinc_audioMore(void *ud, SDL_AudioStream *s, int more, int total) {
  static int16_t buf[1024 * 2];
  (void)ud; (void)total;
  while (more > 0) {
    int frames = more / 4 > 1024 ? 1024 : (more + 3) / 4;
    rinc_audioMix(buf, frames);
    SDL_PutAudioStreamData(s, buf, frames * 4);
    more -= frames * 4;
  }
}
static double rinc_sdlNow(void) { return (double)SDL_GetTicksNS() / 1e9; }

/* the controllers (SDL's gamepads: Xbox and the rest), a player's each, in the order they came (each
   keeps its slot while it's there; a new one takes the lowest free): their buttons as Rinc's, their
   sticks and triggers as axes. Player 0's, given back, joins the keyboard's (rinc_axes its axes); the
   others' are rinc_playerButtons and rinc_playerAxes */
static SDL_Gamepad *rinc_pads[rinc_PLAYERS];
static const struct { int sdl; uint16_t rinc; } rinc_padMap[] = {
  {SDL_GAMEPAD_BUTTON_DPAD_LEFT, rinc_Button_left}, {SDL_GAMEPAD_BUTTON_DPAD_RIGHT, rinc_Button_right}, {SDL_GAMEPAD_BUTTON_DPAD_UP, rinc_Button_up},
  {SDL_GAMEPAD_BUTTON_DPAD_DOWN, rinc_Button_down}, {SDL_GAMEPAD_BUTTON_SOUTH, rinc_Button_a}, {SDL_GAMEPAD_BUTTON_EAST, rinc_Button_b},
  {SDL_GAMEPAD_BUTTON_WEST, rinc_Button_x}, {SDL_GAMEPAD_BUTTON_NORTH, rinc_Button_y}, {SDL_GAMEPAD_BUTTON_LEFT_SHOULDER, rinc_Button_lb},
  {SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER, rinc_Button_rb}, {SDL_GAMEPAD_BUTTON_LEFT_STICK, rinc_Button_ls}, {SDL_GAMEPAD_BUTTON_RIGHT_STICK, rinc_Button_rs},
  {SDL_GAMEPAD_BUTTON_START, rinc_Button_start}, {SDL_GAMEPAD_BUTTON_BACK, rinc_Button_back}};
/* SDL's button as Rinc's (its bit; 0: none). A face button as its letter says, as the board and the web
   have it: a Nintendo pad's A on the right; a shape's, or none known, by its place */
static uint16_t rinc_padBit(SDL_Gamepad *pad, int sdl) {
  size_t i;
  for (i = 0; i < sizeof rinc_padMap / sizeof rinc_padMap[0]; i++)
    if (rinc_padMap[i].sdl == sdl) {
      uint16_t r = rinc_padMap[i].rinc;
      if (r & (rinc_Button_a | rinc_Button_b | rinc_Button_x | rinc_Button_y)) {
        SDL_GamepadButtonLabel l = SDL_GetGamepadButtonLabel(pad, (SDL_GamepadButton)sdl);
        r = l == SDL_GAMEPAD_BUTTON_LABEL_A ? rinc_Button_a : l == SDL_GAMEPAD_BUTTON_LABEL_B ? rinc_Button_b : l == SDL_GAMEPAD_BUTTON_LABEL_X ? rinc_Button_x :
            l == SDL_GAMEPAD_BUTTON_LABEL_Y ? rinc_Button_y : r;
      }
      return r;
    }
  return 0;
}
static uint16_t rinc_readOne(SDL_Gamepad *pad, int16_t *out) {
  static const int axes[6] = {SDL_GAMEPAD_AXIS_LEFTX, SDL_GAMEPAD_AXIS_LEFTY, SDL_GAMEPAD_AXIS_RIGHTX, SDL_GAMEPAD_AXIS_RIGHTY,
    SDL_GAMEPAD_AXIS_LEFT_TRIGGER, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER};
  uint16_t b = 0; size_t i;
  memset(out, 0, 6 * sizeof out[0]);
  if (!pad) return 0;
  for (i = 0; i < sizeof rinc_padMap / sizeof rinc_padMap[0]; i++)
    if (SDL_GetGamepadButton(pad, (SDL_GamepadButton)rinc_padMap[i].sdl)) b |= rinc_padBit(pad, rinc_padMap[i].sdl);
  for (i = 0; i < 6; i++) { int v = SDL_GetGamepadAxis(pad, (SDL_GamepadAxis)axes[i]); out[i] = (int16_t)(v < -32767 ? -32767 : v); }
  return b;
}
static uint16_t rinc_readPad(void) {
  int k;
  rinc_padsOn = 0;
  for (k = 0; k < rinc_PLAYERS; k++) if (rinc_pads[k]) rinc_padsOn |= (uint8_t)(1 << k);
  for (k = 1; k < rinc_PLAYERS; k++) rinc_playerButtons[k] = rinc_readOne(rinc_pads[k], rinc_playerAxes[k]);
  return rinc_readOne(rinc_pads[0], rinc_axes);
}

static int rinc_ctrlText; /* (a character with Ctrl or Alt just pressed: the character SDL may type with it isn't typed) */
/* SDL's text, one character, as its code point (-1: not one) */
static int rinc_textChar(const char *t) {
  const unsigned char *u = (const unsigned char *)t; int c, n, i;
  if (!u[0]) return -1;
  if (u[0] < 0x80) return u[1] ? -1 : u[0];
  n = u[0] >= 0xF0 ? 3 : u[0] >= 0xE0 ? 2 : 1; c = u[0] & (0x3F >> n);
  for (i = 1; i <= n; i++) { if ((u[i] & 0xC0) != 0x80) return -1; c = c << 6 | (u[i] & 0x3F); }
  return u[n + 1] ? -1 : c;
}
/* the keypad's characters, by key (SDL gives them keycodes of their own) */
static int rinc_padChar(SDL_Scancode s) {
  return s == SDL_SCANCODE_KP_MINUS ? '-' : s == SDL_SCANCODE_KP_PLUS ? '+' : s == SDL_SCANCODE_KP_MULTIPLY ? '*' : s == SDL_SCANCODE_KP_DIVIDE ? '/' :
         s == SDL_SCANCODE_KP_PERIOD ? '.' : s == SDL_SCANCODE_KP_0 ? '0' : s >= SDL_SCANCODE_KP_1 && s <= SDL_SCANCODE_KP_9 ? '1' + (int)(s - SDL_SCANCODE_KP_1) : 0;
}
/* editing keys, Tab, Enter and Backspace, and any character with Ctrl or Alt (rinc_modded: the character as
   typed without them, with their bits), with the modifiers held, for key() (typing arrives as text). (Enter
   and Backspace don't take Shift: it's too easily held while typing) */
static void rinc_sdlKey(const SDL_KeyboardEvent *k) {
  SDL_Keycode c = k->key;
  int shift = (k->mod & SDL_KMOD_SHIFT) != 0, ctrl = (k->mod & SDL_KMOD_CTRL) != 0, alt = (k->mod & SDL_KMOD_ALT) != 0;
  int altGr = (k->mod & SDL_KMOD_MODE) || ((k->mod & SDL_KMOD_LCTRL) && (k->mod & SDL_KMOD_RALT)); /* (AltGr, as Windows has it: left Ctrl and right Alt; its text comes as text) */
  int code = c == SDLK_LEFT ? rinc_Key_left : c == SDLK_RIGHT ? rinc_Key_right : c == SDLK_UP ? rinc_Key_up : c == SDLK_DOWN ? rinc_Key_down :
             c == SDLK_HOME ? rinc_Key_home : c == SDLK_END ? rinc_Key_end : c == SDLK_DELETE ? rinc_Key_delete :
             c == SDLK_PAGEUP ? rinc_Key_pageUp : c == SDLK_PAGEDOWN ? rinc_Key_pageDown : c == SDLK_TAB ? 9 :
             c >= SDLK_F1 && c <= SDLK_F12 ? rinc_Key_f1 + (int)(c - SDLK_F1) : 0;
  if (c == SDLK_RETURN || c == SDLK_KP_ENTER || c == SDLK_BACKSPACE) { code = c == SDLK_BACKSPACE ? 8 : 13; shift = 0; }
  rinc_ctrlText = 0;
  if (!code && (ctrl || alt) && !altGr) { /* (a character, with Ctrl or Alt: as Shift types it, with their bits; its text, where SDL types it too, not typed) */
    SDL_Keycode t = SDL_GetKeyFromScancode(k->scancode, k->mod & (SDL_KMOD_SHIFT | SDL_KMOD_CAPS), true);
    int ch = t & SDLK_SCANCODE_MASK ? rinc_padChar(k->scancode) : (int)t;
    if (rinc_modded(ch, rinc_textMods(shift, ctrl, alt))) { rinc_textKey(rinc_modded(ch, rinc_textMods(shift, ctrl, alt))); rinc_ctrlText = ch; }
    return;
  }
  if (code) rinc_textKey(code | rinc_textMods(shift, ctrl, alt));
}

/* the screen in a window, scaled up by whole steps; a game gets a frame every 1/60 s */
static int rinc_window(const char *title) {
  SDL_Window *w; SDL_Renderer *r; SDL_Texture *tex; uint64_t next; int running = 1, fullscreen = 0; /* (the mouse never held in: the OS's menu bar, dock, other screens reach it) */
  SDL_AudioSpec spec;
  SDL_SetHint(SDL_HINT_MAC_PRESS_AND_HOLD, "0"); /* (macOS: a key held repeats, as a button; not a menu of its accented letters, C held for B) */
  if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO | SDL_INIT_GAMEPAD)) { fprintf(stderr, "rinc: %s\n", SDL_GetError()); return 1; }
  spec.format = SDL_AUDIO_S16; spec.channels = 2; spec.freq = rinc_RATE;
  if ((rinc_audio = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, rinc_audioMore, 0))) { /* (no sound device: play on silently) */
    rinc_audioLock = rinc_lockAudio;
    SDL_ResumeAudioStreamDevice(rinc_audio);
  }
  if (!SDL_CreateWindowAndRenderer(title, rinc_W * 2, rinc_H * 2, SDL_WINDOW_RESIZABLE, &w, &r)) { fprintf(stderr, "rinc: %s\n", SDL_GetError()); return 1; }
#ifdef _WIN32
  { /* started on its own (a double-click), Windows made a console just for rinc: closed, as the window's
       enough. Only now the window's up: closed first, the front went back to Explorer, and the window
       opened behind what was there (Windows lets a program just started come to the front, while it's
       the front one) */
    unsigned long ids[2];
    if (GetConsoleProcessList(ids, 2) == 1) FreeConsole();
  }
#endif
  { SDL_Surface *icon = SDL_CreateSurfaceFrom(32, 32, SDL_PIXELFORMAT_RGBA32, (void *)rinc_icon, 32 * 4); /* (its bytes R, G, B, A, in that order) */
    if (icon) { SDL_SetWindowIcon(w, icon); SDL_DestroySurface(icon); } }
  SDL_SetRenderLogicalPresentation(r, rinc_W, rinc_H, SDL_LOGICAL_PRESENTATION_INTEGER_SCALE);
  SDL_SetRenderVSync(r, 1);
  SDL_StartTextInput(w);
  SDL_HideCursor(); /* (over the window: Rinc draws its own pointer) */
  tex = SDL_CreateTexture(r, SDL_PIXELFORMAT_RGB565, SDL_TEXTUREACCESS_STREAMING, rinc_W, rinc_H);
  SDL_SetTextureScaleMode(tex, SDL_SCALEMODE_NEAREST);
  rinc_time = rinc_sdlNow;
  rinc_inputPoll = rinc_sdlInputPoll;
  next = SDL_GetTicksNS();
  while (running) {
    SDL_Event e; const bool *k; uint16_t *px; int pitch, x, y;
    while (SDL_PollEvent(&e)) {
      if (e.type == SDL_EVENT_QUIT) running = 0;
      if (e.type == SDL_EVENT_DROP_FILE && e.drop.data) rinc_drop(e.drop.data);
      if (e.type == SDL_EVENT_KEY_UP && e.key.key == SDLK_PRINTSCREEN) { rinc_shotAsk(); continue; } /* (the screen saved; on its release, which Windows always sends) */
      if (e.type == SDL_EVENT_KEY_DOWN && !e.key.repeat && (e.key.key == SDLK_F11 || /* (the window's own: apps get the other F keys) */
          (e.key.key == SDLK_F && (e.key.mod & SDL_KMOD_GUI) && (e.key.mod & SDL_KMOD_CTRL)))) { rinc_fullscreen = !rinc_fullscreen; continue; } /* (Ctrl+Cmd+F: macOS's, its F11 the desktop's) */
      if (e.type == SDL_EVENT_WINDOW_ENTER_FULLSCREEN || e.type == SDL_EVENT_WINDOW_LEAVE_FULLSCREEN) { /* (the window's own way too: macOS's green button) */
        rinc_fullscreen = fullscreen = e.type == SDL_EVENT_WINDOW_ENTER_FULLSCREEN;
      }
      if (rinc_systemHeld() && (e.type == SDL_EVENT_KEY_DOWN || e.type == SDL_EVENT_TEXT_INPUT)) continue; /* (a system combination: not the app's) */
      if (e.type == SDL_EVENT_KEY_DOWN && e.key.key == SDLK_ESCAPE) rinc_textEsc(); /* (Esc is the app's: closing the window quits) */
      if (e.type == SDL_EVENT_TEXT_INPUT && !(rinc_ctrlText && rinc_textChar(e.text.text) == rinc_ctrlText)) { const char *t = e.text.text; while (*t) rinc_textPush((unsigned char)*t++); } /* (key(): typing) */
      if (e.type == SDL_EVENT_TEXT_INPUT) rinc_ctrlText = 0;
      if (e.type == SDL_EVENT_KEY_DOWN) rinc_sdlKey(&e.key);
      if (e.type == SDL_EVENT_KEY_DOWN && !e.key.repeat) { /* (a key that's a button, as it came: pc.pressTime) */
        SDL_Scancode c = e.key.scancode; int letters = rinc_lettersAsButtons();
        int b = c == SDL_SCANCODE_LEFT ? 0 : c == SDL_SCANCODE_RIGHT ? 1 : c == SDL_SCANCODE_UP ? 2 : c == SDL_SCANCODE_DOWN ? 3 :
                !letters ? -1 : c == SDL_SCANCODE_V ? 4 : c == SDL_SCANCODE_C ? 5 : c == SDL_SCANCODE_X ? 6 : c == SDL_SCANCODE_Z ? 7 : -1;
        if (b >= 0) rinc_pressAt(b, 0, (double)e.key.timestamp / 1e9);
      }
      if (e.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN) { /* (a controller's, as it came, its player's: pc.pressTime) */
        int k; for (k = 0; k < rinc_PLAYERS; k++)
          if (rinc_pads[k] && SDL_GetGamepadID(rinc_pads[k]) == e.gbutton.which) rinc_pressesAt(0, rinc_padBit(rinc_pads[k], e.gbutton.button), k, (double)e.gbutton.timestamp / 1e9);
      }
      if (e.type == SDL_EVENT_MOUSE_MOTION || e.type == SDL_EVENT_MOUSE_WHEEL || e.type == SDL_EVENT_MOUSE_BUTTON_DOWN || e.type == SDL_EVENT_MOUSE_BUTTON_UP) {
        int held; /* the mouse: in screen pixels (Rinc draws the pointer, not the desktop) */
        SDL_ConvertEventToRenderCoordinates(r, &e);
        if (e.type == SDL_EVENT_MOUSE_MOTION) { /* (over the margins: the system's pointer, free to go on past Rinc's screen) */
          int ours = rinc_mouseOver(e.motion.x, e.motion.y);
          if (ours != !SDL_CursorVisible()) { if (ours) SDL_HideCursor(); else SDL_ShowCursor(); }
        }
        if (e.type == SDL_EVENT_MOUSE_WHEEL) rinc_mouseWheel(e.wheel.direction == SDL_MOUSEWHEEL_FLIPPED ? -e.wheel.x : e.wheel.x, e.wheel.direction == SDL_MOUSEWHEEL_FLIPPED ? -e.wheel.y : e.wheel.y);
        if (e.type == SDL_EVENT_MOUSE_BUTTON_DOWN || e.type == SDL_EVENT_MOUSE_BUTTON_UP) {
          SDL_MouseButtonFlags b = SDL_GetMouseState(0, 0);
          held = (b & SDL_BUTTON_LMASK ? 1 : 0) | (b & SDL_BUTTON_RMASK ? 2 : 0) | (b & SDL_BUTTON_MMASK ? 4 : 0);
          rinc_mouseButtons(held);
        }
      }
      if (e.type == SDL_EVENT_WINDOW_MOUSE_LEAVE) rinc_mouseGone(); /* (while a button's held, SDL keeps the mouse's motion coming) */
      if (e.type == SDL_EVENT_GAMEPAD_ADDED) { /* (the lowest slot free) */
        int k; for (k = 0; k < rinc_PLAYERS && rinc_pads[k]; k++) {}
        if (k < rinc_PLAYERS) rinc_pads[k] = SDL_OpenGamepad(e.gdevice.which);
      }
      if (e.type == SDL_EVENT_GAMEPAD_REMOVED) {
        int k; for (k = 0; k < rinc_PLAYERS; k++) if (rinc_pads[k] && SDL_GetGamepadID(rinc_pads[k]) == e.gdevice.which) { SDL_CloseGamepad(rinc_pads[k]); rinc_pads[k] = 0; }
      }
    }
    k = SDL_GetKeyboardState(0);
    rinc_sdlKeysHeld(k);
    rinc_buttons = rinc_readPad() | (uint16_t)(k[SDL_SCANCODE_LEFT] * rinc_Button_left | k[SDL_SCANCODE_RIGHT] * rinc_Button_right | k[SDL_SCANCODE_UP] * rinc_Button_up |
      k[SDL_SCANCODE_DOWN] * rinc_Button_down |
      (rinc_lettersAsButtons() ? k[SDL_SCANCODE_V] * rinc_Button_a | k[SDL_SCANCODE_C] * rinc_Button_b | k[SDL_SCANCODE_X] * rinc_Button_x | k[SDL_SCANCODE_Z] * rinc_Button_y : 0)); /* (a game's: a pointer app's keyboard types) */
    { /* the system key: Ctrl and Shift tapped together (the Windows key is the desktop's own), or a
         controller's guide button; and the locks */
      int other = 0, s, mods = (k[SDL_SCANCODE_LSHIFT] || k[SDL_SCANCODE_RSHIFT] ? 1 : 0) | (k[SDL_SCANCODE_LCTRL] || k[SDL_SCANCODE_RCTRL] ? 2 : 0) |
                               (k[SDL_SCANCODE_LALT] || k[SDL_SCANCODE_RALT] ? 4 : 0);
      for (s = 0; s < SDL_SCANCODE_COUNT; s++)
        other |= k[s] && (s < SDL_SCANCODE_LCTRL || s > SDL_SCANCODE_RGUI); /* (all but the modifiers) */
      int keys = (k[SDL_SCANCODE_ESCAPE] || (rinc_pads[0] && SDL_GetGamepadButton(rinc_pads[0], SDL_GAMEPAD_BUTTON_BACK)) ? rinc_SysKey_esc : 0) |
                 (k[SDL_SCANCODE_TAB] ? rinc_SysKey_tab : 0) | (k[SDL_SCANCODE_Q] ? rinc_SysKey_q : 0) | (k[SDL_SCANCODE_P] ? rinc_SysKey_p : 0) | (k[SDL_SCANCODE_R] ? rinc_SysKey_r : 0) | (k[SDL_SCANCODE_H] ? rinc_SysKey_h : 0) | (k[SDL_SCANCODE_L] ? rinc_SysKey_l : 0) | (k[SDL_SCANCODE_O] ? rinc_SysKey_o : 0) | (k[SDL_SCANCODE_M] ? rinc_SysKey_m : 0) |
                 (k[SDL_SCANCODE_RETURN] || k[SDL_SCANCODE_KP_ENTER] ? rinc_SysKey_enter : 0) |
                 (rinc_pads[0] && SDL_GetGamepadButton(rinc_pads[0], SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER) ? rinc_SysKey_next : 0) |
                 (rinc_pads[0] && SDL_GetGamepadButton(rinc_pads[0], SDL_GAMEPAD_BUTTON_LEFT_SHOULDER) ? rinc_SysKey_prev : 0) |
                 rinc_pointerKeys(rinc_buttons); /* (the pointer's: the arrows, V and C, the d-pad, A and B) */
      if (rinc_systemKey(rinc_pads[0] && SDL_GetGamepadButton(rinc_pads[0], SDL_GAMEPAD_BUTTON_GUIDE), mods, other, keys))
        rinc_launch = 1; /* (to rinc_launchName) */
      if (rinc_fullscreen != fullscreen) { /* (Sys+Enter, F11) */
        SDL_SetWindowFullscreen(w, (fullscreen = rinc_fullscreen) != 0);
      }
      if (rinc_systemHeld()) { rinc_buttons = 0; memset(rinc_playerButtons, 0, sizeof rinc_playerButtons); } /* (a system combination: not the app's) */
    }
    while (rinc_game && SDL_GetTicksNS() >= next) { /* 60 frames a second, whatever the display's rate */
      rinc_typeMore();
      rinc_gameFrame(&rinc_vm); /* (an error goes on the screen, as on every Rinc) */
      if (rinc_launch) break;
      next += 1000000000ull / 60;
      if (SDL_GetTicksNS() > next + 100000000ull) next = SDL_GetTicksNS(); /* (fell far behind: skip ahead) */
    }
    if (rinc_launch) { /* pc.launch, or the system key */
      rinc_switch();
      next = SDL_GetTicksNS();
    }
    if (!rinc_frameHeld && SDL_LockTexture(tex, 0, (void **)&px, &pitch)) { /* (a held frame: the last one shown stays) */
      for (y = 0; y < rinc_H; y++)
        for (x = 0; x < rinc_W; x++) px[y * (pitch / 2) + x] = rinc_shownColor(x, y);
      SDL_UnlockTexture(tex);
    }
    SDL_RenderClear(r);
    SDL_RenderTexture(r, tex, 0, 0);
    SDL_RenderPresent(r);
    if (!rinc_game) SDL_Delay(16);
  }
  rinc_appLeave(&rinc_vm); /* (the window closed: the app keeps where it is, as when it gives way) */
  SDL_Quit();
  return 0;
}
#endif

#include "../core/pcjoin.h"
/* -H out.h module.rio: the C for a host of the module's host procs (rio_hostHeader, named for the file: pc.rio's
   pc_Blit, pc_blit_SIG), as src/core/pc_host.h is made from pc.rio */
static int rinc_writeHeader(const char *out, const char *in) {
  static unsigned char mem[1 << 20], scratch[2 << 20];
  static char src[64 << 10], text[256 << 10], prefix[64];
  static rio_Vm vm;
  const char *base = in + strlen(in);
  FILE *f;
  long joined = rinc_joinIncludes(in, src, sizeof src); /* (with its include "x" lines' files: pc.rio's parts) */
  size_t len = joined < 0 ? 0 : (size_t)joined, k = 0;
  uint32_t n;
  if (joined < 0) { fprintf(stderr, "rinc: can't read %s (or a file it includes)\n", in); return 2; }
  while (base > in && base[-1] != '/' && base[-1] != '\\') base--;
  while (base[k] && base[k] != '.' && k < sizeof prefix - 1) prefix[k] = base[k], k++;
  rio_init(&vm, mem, sizeof mem, 0, 0);
  if (!(n = rio_hostHeader(&vm, src, (uint32_t)len, scratch, sizeof scratch, prefix, text, sizeof text))) { fprintf(stderr, "%s:%s\n", in, rio_error(&vm)); return 1; }
  if (!(f = fopen(out, "wb")) || fwrite(text, 1, n, f) != n || fclose(f)) { fprintf(stderr, "rinc: can't write %s\n", out); return 2; }
  return 0;
}

extern const char rinc_help[], rinc_license[]; /* (about.c) */
int rinc_setupBoard(int how, const char *port, const char *drive, const char *to); /* (board.c) */
int main(int argc, char **argv) {
  const char *apps[rinc_ARGS_APPS], *out = 0, *img = 0, *wavout = 0, *exp = 0, *web = 0, *runner = 0, *forSystem = 0, *named = 0, *data = 0, *root = 0, *home = 0, *storage = 0, *app = 0, *drop = 0, *stick = 0;
  const char *installs[32], *docs[8], *carry[8]; int napps = 0, ninstall = 0, ndocs = 0, ncarry = 0, i, frames = 0, memReport = 0, opened = 0, windowed, repl = 0, turbo = 0, board = 0, play = 0; uint32_t size = 0;
  char stem[40], *self = 0;
  atexit(rinc_logSave); /* (the running app's log, written as rinc stops, however it does) */
  for (i = 1; i < argc; i++) { /* (these on their own) */
    if (!strcmp(argv[i], "-help") || !strcmp(argv[i], "--help") || !strcmp(argv[i], "-h")) return fputs(rinc_help, stdout) < 0;
    if (!strcmp(argv[i], "-license") || !strcmp(argv[i], "--license")) return fputs(rinc_license, stdout) < 0;
    if (!strcmp(argv[i], "-version") || !strcmp(argv[i], "--version")) { /* (an export's own bundle read first: its maker's version.txt) */
      uint32_t n; char *self = (char *)rinc_selfSection(0, &n);
      if (self) rinc_bundleRead(self, n);
      return fputs(rinc_versionText(), stdout) < 0;
    }
    if (!strcmp(argv[i], "-H") && i + 2 < argc) return rinc_writeHeader(argv[i + 1], argv[i + 2]);
    if (!strcmp(argv[i], "-setup-board")) { /* (rinc -setup-board [flash|files] [-port P] [-drive D] [-to card]: board.c) */
      const char *port = 0, *drive = 0, *to = 0; int how = 0, k;
      for (k = 1; k < argc; k++) {
        if (!strcmp(argv[k], "-port") && k + 1 < argc) port = argv[++k];
        else if (!strcmp(argv[k], "-drive") && k + 1 < argc) drive = argv[++k];
        else if (!strcmp(argv[k], "-to") && k + 1 < argc) to = argv[++k];
        else if (!strcmp(argv[k], "flash")) how = 1;
        else if (!strcmp(argv[k], "files")) how = 2;
        else if (strcmp(argv[k], "-setup-board")) { fprintf(stderr, "rinc -setup-board: what's %s? (flash, files, -port, -drive, -to)\n", argv[k]); return 2; }
      }
      return rinc_setupBoard(how, port, drive, to);
    }
  }
  for (i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "-o") && i + 1 < argc) out = argv[++i];
    else if (!strcmp(argv[i], "-frames") && i + 1 < argc) frames = atoi(argv[++i]);
    else if (!strcmp(argv[i], "-i") && i + 1 < argc) img = argv[++i];
    else if (!strcmp(argv[i], "-wav") && i + 1 < argc) wavout = argv[++i];
    else if (!strcmp(argv[i], "-export") && i + 1 < argc) exp = argv[++i];
    else if (!strcmp(argv[i], "-web") && i + 1 < argc) web = argv[++i];
    else if (!strcmp(argv[i], "-runner") && i + 1 < argc) runner = argv[++i];
    else if (!strcmp(argv[i], "-for") && i + 1 < argc) forSystem = argv[++i];
    else if (!strcmp(argv[i], "-runners") && i + 1 < argc) rinc_runnersAt = argv[++i];
    else if (!strcmp(argv[i], "-tools")) rinc_exportTools = 1;
    else if (!strcmp(argv[i], "-home") && i + 1 < argc) home = argv[++i];
    else if (!strcmp(argv[i], "-name") && i + 1 < argc) storage = argv[++i];
    else if (!strcmp(argv[i], "-docs") && i + 1 < argc && ndocs < 8) docs[ndocs++] = argv[++i];
    else if (!strcmp(argv[i], "-files") && i + 1 < argc && ncarry < 8) carry[ncarry++] = argv[++i];
    else if (!strcmp(argv[i], "-app") && i + 1 < argc) named = argv[++i];
    else if (!strcmp(argv[i], "-data") && i + 1 < argc) data = argv[++i];
    else if (!strcmp(argv[i], "-install")) while (i + 1 < argc && argv[i + 1][0] != '-' && ninstall < 32) installs[ninstall++] = rinc_appArg(argv[++i]);
    else if (!strcmp(argv[i], "-m")) memReport = 1;
    else if (!strcmp(argv[i], "-repl")) repl = 1;
    else if (!strcmp(argv[i], "-drop") && i + 1 < argc) drop = argv[++i]; /* (as if dropped on the window: for tests) */
    else if (!strcmp(argv[i], "-stick") && i + 1 < argc) stick = argv[++i]; /* (a zip as the stick, /stick, from the start) */
    else if (!strcmp(argv[i], "-downloads") && i + 1 < argc) rinc_downloads = argv[++i]; /* (where the stick's zip goes, downloaded: for tests) */
    else if (!strcmp(argv[i], "-type") && i + 1 < argc) rinc_typing = argv[++i];
    else if (!strcmp(argv[i], "-hold") && i + 1 < argc) rinc_shotOverlay = strstr(rinc_holding = argv[++i], "sys ") != 0;
    else if (!strcmp(argv[i], "-click") && i + 1 < argc) rinc_clicking = argv[++i];
    else if (!strcmp(argv[i], "-ctrl") && i + 1 < argc) rinc_ctrlFrames = atoi(argv[++i]);
    else if (!strcmp(argv[i], "-shift") && i + 1 < argc) rinc_shiftFrames = atoi(argv[++i]);
    else if (!strcmp(argv[i], "-alt") && i + 1 < argc) rinc_altFrames = atoi(argv[++i]);
    else if (!strcmp(argv[i], "-version-line") && i + 1 < argc) { /* (a line each, as many as fit) */
      size_t at = strlen(rinc_exportVersion);
      snprintf(rinc_exportVersion + at, sizeof rinc_exportVersion - at, "%s\n", argv[++i]);
    }
    else if (!strcmp(argv[i], "-turbo")) turbo = 1; /* (as fast as this computer goes, not the board) */
    else if (!strcmp(argv[i], "-play")) play = 1; /* (board speed with an exported game's slack: rinc_boardSlack) */
    else if (!strcmp(argv[i], "-board")) board = 1; /* (-frames: as the board would run them, frames skipped while it's busy) */
    else if (!strcmp(argv[i], "-nojit")) rinc_meterJit = 0; /* (board speed: no code counted as native) */
    else if (!strcmp(argv[i], "-meter") && i + 1 < argc) { if (!(rinc_meterFile = fopen(argv[++i], "w"))) { fprintf(stderr, "rinc: can't write %s\n", argv[i]); return 2; } } /* (what's counted, at each pc.appTime: tools/boardspeed.py) */
    else if (argv[i][0] == '-' || napps == rinc_ARGS_APPS) {
      fprintf(stderr, "usage: rinc [app.rio | -app name] [-m] [-frames n] [-o screen.ppm] [-wav sound.wav] [-type text] [-hold buttons] [-ctrl frames] [-shift frames] [-i app.rioi]\n"
                      "            [-turbo] [-board] [-nojit] [-meter counts.txt]   (board speed: off (with -export or -web: the game's), on with -frames, no JIT counted, the counts)\n"
                      "       rinc app.rio... -export program [-for system [-runners folder] | -runner rinc] [-tools] [-home name] [-name folder] [-docs name=folder]... [-files path=folder]...\n"
                      "       rinc app.rio... -web page.html [-home name]\n"
                      "       rinc -install name|app.rio...      (and -data folder with any of these: storage there)\n"
                      "       rinc -repl\n"
                      "       rinc -H out.h module.rio            (C for its host procs: src/core/pc_host.h from pc.rio)\n"
                      "       rinc -help | -license | -version\n");
      return 2;
    }
    else apps[napps++] = rinc_appArg(argv[i]); /* (a folder: its app) */
  }
  rinc_time = rinc_now;
  rinc_inputPoll = rinc_typedInputPoll; /* (a window's own, once it's open) */
  windowed = rinc_SDL && !out && !frames; /* (a window shows what goes wrong; without one, it ends rinc) */
  rinc_boardWanted = !turbo && (windowed || board); /* (board speed, unless the turbo setting's on: in a window, and -frames with -board; -turbo never) */
  rinc_boardSpeed = rinc_boardWanted > 0;
  rinc_platformProcs = rinc_desktopProcs; /* (the desktop module: board setup) */
  rinc_exportTurbo = turbo; /* (with -export or -web: the game's turbo, a setting in its bundle) */
  rinc_stickSave = rinc_stickSaveFile; /* (the stick's commands: new, and downloaded as a zip) */
  if (rinc_meterFile) rinc_meterOut = rinc_meterLine;
  if (exp || web) { /* a bundle of the apps, as a program or a page */
    if (!napps && (exp || !storage)) { fprintf(stderr, "rinc: -export takes the apps to bundle (rinc a.rio b.rio -export game), and -web too, but for an empty page with a storage name of its own (rinc -name rinc-empty -web empty.html)\n"); return 2; }
    if (!napps) { rinc_webEmpty = 1; rinc_nested = 1; home = "home"; } /* (an empty page: the player with the compiler, for what's dropped) */
    if (forSystem) { /* (-for: a release's runner, by its system) */
      static char forPath[4200];
      if (runner) { fprintf(stderr, "rinc: -for or -runner, not both\n"); return 2; }
      if (!exp) { fprintf(stderr, "rinc: -for is for -export (a page is for every system)\n"); return 2; }
      if (!rinc_runnerFor(forSystem, forPath, sizeof forPath)) return 1;
      runner = forPath;
    }
    rinc_storageStart("rinc");
    if (!(size = rinc_makeBundle(apps, napps, home, storage, docs, ndocs, carry, ncarry))) return 1;
    if (exp && (runner ? forSystem && strlen(runner) > 4 && !strcmp(runner + strlen(runner) - 4, ".exe") : rinc_WINDOWS)) {
      /* (a Windows program, this one's or -for's: game.exe, for a name with no extension of its own) */
      static char withExe[1100]; const char *base = exp + strlen(exp);
      while (base > exp && base[-1] != '/' && base[-1] != '\\') base--;
      if (!strchr(base, '.') && snprintf(withExe, sizeof withExe, "%s.exe", exp) < (int)sizeof withExe) exp = withExe;
    }
    if (exp && rinc_exportNative(exp, runner, size)) return 1;
    if (web) { rinc_bundleRead(rinc_bundleBuf, size); return rinc_exportWeb(web, rinc_appFor("home"), size); }
    return 0;
  }
  if (napps > 1) { fprintf(stderr, "rinc: several apps are for a bundle: -export or -web\n"); return 2; }
  app = napps ? apps[0] : 0;
  if (!app && !named) { /* an exported program: the bundle it carries */
    if ((self = (char *)rinc_selfSection(0, &size)) && !rinc_bundleRead(self, size)) { named = "home"; play = 1; } /* (the end of the file read, not all of it) */
    else size = 0;
  }
  if (play) rinc_boardSlack = 1.2; /* (an exported game plays: a frame the board just makes isn't dropped here) */
  if (data) root = rinc_storageAt(data); /* (apps, and their save spaces) */
  else root = rinc_storageStart(named && size ? (*rinc_bundleName() ? rinc_bundleName() : "game") : "rinc");
  rinc_root = root;
  if (stick && rinc_stickFrom(stick)) return 2;
  if (ninstall) {
    int bad = 0;
    for (i = 0; i < ninstall; i++) bad |= rinc_install(installs[i], root);
    return bad;
  }
  if (rinc_start(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, rinc_put)) { fprintf(stderr, "rinc: can't start: %s\n", rio_error(&rinc_vm)); return 1; }
  if (!app && !named && !repl && rinc_hasHome()) named = "home"; /* (plain rinc: home, if it's installed) */
  if (!app && !named && !repl) { /* nothing installed: a window that says so, and takes a bundle dropped on it */
    char text[400];
    rinc_showLog = 1;
    rinc_noHome(text, sizeof text, "Drop a bundle of apps on this window to install it: a release's rinc-system-apps.zip has home and the rest. An app's folder works too. (Or, in a terminal: rinc -install rinc-system-apps.zip)");
    rinc_say(text);
    if (drop) rinc_drop(drop);
    drop = 0;
    if (rinc_launch) { /* (a home now: on to it, below) */
      rinc_launch = 0;
      named = "home";
    } else {
#if rinc_SDL
      if (windowed) return rinc_window("rinc");
#endif
      if (out && rinc_savePpm(out)) fprintf(stderr, "rinc: can't write %s\n", out);
      return 1;
    }
  }
  if (named) { /* (a failure to start: on the screen in a window, else the end) */
    if (app) { fprintf(stderr, "rinc: an app's file, or -app, not both\n"); return 2; }
    if (strcmp(named, "home")) rinc_setHome(named); /* (rinc -app name: home for this session) */
    if (rinc_openApp(named) && !windowed) return 1;
    if (memReport) { /* (-m -app name: as for an app's file, the same for the same app on every Rinc; started from
                          its cached image, not compiled: what the image says, its memory free and native code) */
      static char text[1024];
      uint32_t freeBytes, native;
      if (rinc_lastUsage()) {
        rio_usageText(rinc_lastUsage(), text, sizeof text);
        printf("%s: fits in the 256 KB app space\n%s", named, text);
        return 0;
      }
      if (!rinc_appMemory(&freeBytes, &native)) { fprintf(stderr, "rinc: %s: memory not known\n", named); return 1; }
      printf("%s: memory: %lu bytes free running, native code %lu (from its image)\n", named, (unsigned long)freeBytes, (unsigned long)native);
      return 0;
    }
    app = named;
    opened = 1;
  }
  if (app) {
    if (!opened) {
      FILE *f = fopen(app, "rb");
      if (!f) { fprintf(stderr, "rinc: can't open %s\n", app); return 2; }
      fclose(f); /* (read a part at a time, as it compiles) */
      rinc_stem(app, stem, sizeof stem);
      rinc_setAppName(stem);
      snprintf(rinc_hostHome, sizeof rinc_hostHome, "%s", stem); /* (home for this session: system+Esc comes back to it) */
      rinc_hostApp = app;
      rinc_setHome(stem);
      if (img) {
        if (!(size = rinc_makeImage(app, 1))) return 1;
        return rinc_writeFile(img, rinc_image, size, 0, 0, 0, 0);
      }
      if (memReport) { /* -m: how near its limits it came, compiling and running, as on every Rinc */
        static char text[1024];
        if (rinc_compileApp(app)) return 1;
        rio_usageText(&rinc_usage, text, sizeof text);
        printf("%s: fits in the 256 KB app space\n%s", app, text);
        return 0;
      }
      if ((rinc_appBegin(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, stem, rinc_put) ||
           rinc_appRunHost(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, stem, rinc_useFolder(app))) && !windowed) return 1;
    }
#if rinc_SDL
    if (!out && !frames) return rinc_window(app);
#endif
    if (drop) { /* (-drop, with an app running: as if dropped on its window) */
      rinc_drop(drop);
      if (rinc_launch) rinc_switch();
    }
    for (i = 0; i < frames; i++) { /* a game, without a window: A held for the first frames (to start it) */
      rinc_buttons = i < 3 && !rinc_typing && !rinc_holding && rinc_lettersAsButtons() ? rinc_Button_a : 0; /* (not when typing: the typing is what drives it; nor a pointer app's, where A is Enter) */
      rinc_buttons |= rinc_held(i);
      rinc_clicks(i);
      rinc_typeMore();
      if (!rinc_sysFrames && rinc_shotOverlay) rinc_systemKey(rinc_holdingSys(i), 0, 0, 0); /* (-hold's sys: the system key held, alone; and the overlay kept each frame, as a window's is, notices and all) */
      if (rinc_sysFrames) { /* (-type's \s: the system key with its key, then let go) */
        int held = rinc_sysFrames-- == 2;
        if (rinc_systemKey(held, rinc_typedSysShift, 0, held ? rinc_typedSys : 0)) rinc_launch = 1;
        rinc_modsHeld = -1; /* (-type's modifiers come with its keys: whether one's held, it can't tell) */
      }
      rinc_frameNow = i;
      rinc_heldPresses(i); /* (as they'd come, between frames: pc.pressTime) */
      if (rinc_ctrlFrames || rinc_shiftFrames || rinc_altFrames) rinc_modsHeld = (i < rinc_ctrlFrames ? 2 : 0) | (i < rinc_shiftFrames ? 1 : 0) | (i < rinc_altFrames ? 4 : 0);
      if (rinc_gameFrame(&rinc_vm) < 0) return 1; /* (it said why) */
      if (out) rinc_keepShown();
      if (rinc_launch) rinc_switch();
      { static int16_t heard[rinc_RATE / 60 * 2]; /* (a frame's worth of sound, each frame: into -wav's, else let go, so sound's time goes on as it would heard: a song's) */
        rinc_audioMix(wavout && i < 60 * 60 ? rinc_wav + i * (rinc_RATE / 60) * 2 : heard, rinc_RATE / 60); }
    }
    if (rinc_boardSpeed) { char said[200]; rinc_frameSummary(said, sizeof said); fputs(said, stderr); } /* (-board: as the board's frame says) */
    rinc_appLeave(&rinc_vm); /* (Rinc stopping: the app keeps where it is, as when it gives way) */
    if (wavout && rinc_saveWav(wavout, (uint32_t)(frames < 3600 ? frames : 3600) * (rinc_RATE / 60))) { fprintf(stderr, "rinc: can't write %s\n", wavout); return 1; }
  } else {
    int c;
    if (!repl) fprintf(stderr, "(no home app here yet: rinc -install rinc-system-apps.zip, from a release; or rinc app.rio)\n");
    if (rinc_replBegin(&rinc_repl, &rinc_vm, rinc_replScratch, sizeof rinc_replScratch)) { fprintf(stderr, "rinc: %s\n", rio_error(&rinc_vm)); return 1; }
    rinc_repl.echo = 0;
    while ((c = getchar()) != EOF) rinc_replChar(&rinc_repl, c);
    rinc_put("\n", 1);
  }
  return out && rinc_savePpm(out) ? 1 : 0;
}
