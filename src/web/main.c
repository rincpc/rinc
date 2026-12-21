/* Rinc in a browser, as wasm: the page (rinc -web) hands over a bundle of apps
   (docs/spec/apps.md#bundles), then calls frame() 60 times a second and draws the screen. Imports from
   the page: put (text out), now (seconds), and storage (fs_*: the browser's localStorage, a key for each
   file). No emscripten: plain clang/zig wasm32, with only the C library rio needs. Built with
   rio_NO_COMPILER, it runs compiled apps (images) only, and the wasm is a quarter the size; with the
   compiler, sources too, and Rio inside an app (the console). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rinc.h"

/* exported to the page under name (the C function is rinc_web<Name>) */
#define rinc_EXPORT(name) __attribute__((export_name(#name)))
#define rinc_IMPORT(name) __attribute__((import_module("env"), import_name(#name)))
rinc_IMPORT(put) extern void js_put(const char *s, int n);
rinc_IMPORT(now) extern double js_now(void);
/* storage: a file is a key in localStorage, its path (as rinc_Fs gives it) under the storage name */
rinc_IMPORT(fs_open) extern int js_fsOpen(const char *key, int n, int write);
rinc_IMPORT(fs_read) extern int js_fsRead(char *buf, int n);
rinc_IMPORT(fs_write) extern int js_fsWrite(const char *buf, int n);
rinc_IMPORT(fs_close) extern int js_fsClose(void);
rinc_IMPORT(fs_seek) extern int js_fsSeek(uint32_t at);
rinc_IMPORT(fs_size) extern int32_t js_fsSize(void);
rinc_IMPORT(fs_list) extern int js_fsList(const char *key, int n, char *out, int cap); /* "d name\n" or "f name\n" each: how long, or -1 */
rinc_IMPORT(fs_remove) extern int js_fsRemove(const char *key, int n);
rinc_IMPORT(fs_copy) extern int js_fsCopy(const char *from, int n, const char *to, int m);
rinc_IMPORT(fs_rename) extern int js_fsRename(const char *from, int n, const char *to, int m);

static _Alignas(16) uint8_t rinc_appSpace[256 << 10]; /* the same app space as on the board */
static char *rinc_src; /* the bundle: room for it as big as the page's (source(len)) */
static rio_Vm rinc_vm;
static uint32_t rinc_rgba[rinc_W * rinc_H];
static int16_t rinc_sound[2048 * 2];

static void rinc_put(const char *s, int n) { js_put(s, n); }
/* letters() -> whether the keyboard's V, C, X and Z are buttons too, now (a game's: a pointer app's keyboard types) */
rinc_EXPORT(letters) int rinc_webLetters(void) { return rinc_lettersAsButtons(); }

/* ------------------------------------------------------------------ storage */

static char rinc_store[33] = "rinc"; /* the storage name: the bundle's, else rinc */
static int rinc_key(const char *path, char *key, int cap) { /* /rinc/apps/x -> rinc/apps/x (and /rinc, rinc); /stick/x -> rinc:stick/x */
  if (!strcmp(path, "/rinc")) return snprintf(key, (size_t)cap, "%s", rinc_store);
  if (!strcmp(path, "/stick")) return snprintf(key, (size_t)cap, "%s:stick", rinc_store); /* (the stick's own key: its name, while it's in) */
  if (!strncmp(path, "/stick/", 7) && !strstr(path, "..")) return snprintf(key, (size_t)cap, "%s:stick/%s", rinc_store, path + 7);
  if (strncmp(path, "/rinc/", 6) || strstr(path, "..")) return -1;
  return snprintf(key, (size_t)cap, "%s/%s", rinc_store, path + 6);
}
static int rinc_open(const char *path, int how) {
  char k[160]; int n = rinc_key(path, k, sizeof k);
  if (how != rinc_READ) rinc_storageChanged(path);
  return n < 0 ? -1 : js_fsOpen(k, n, how);
}
static int rinc_read(char *buf, int n) { return js_fsRead(buf, n); }
static int rinc_write(const char *buf, int n) { return js_fsWrite(buf, n); }
static int rinc_close(void) { return js_fsClose(); }
static int rinc_seek(uint32_t at) { return js_fsSeek(at); }
static int32_t rinc_size(void) { return js_fsSize(); }
const char *rinc_stickIn(void);
static int rinc_list(const char *dir, void (*each)(const char *name, int dir, void *ud), void *ud) {
  static char out[4096]; char k[160], *p, *e; int n, got;
  if (!strcmp(dir, "/")) { each("rinc", 1, ud); if (rinc_stickIn()) each("stick", 1, ud); return 0; } /* (/: Rinc's, and the stick) */
  if (!strcmp(dir, "/stick") && !rinc_stickIn()) return -1;
  n = rinc_key(dir, k, sizeof k);
  if (n < 0 || (got = js_fsList(k, n, out, (int)sizeof out - 1)) < 0) return strcmp(dir, "/stick") ? -1 : 0; /* (the stick, in, with nothing on it) */
  out[got] = 0;
  for (p = out; *p; p = e + 1) {
    if (!(e = strchr(p, '\n'))) break;
    *e = 0;
    if (p[0] && p[1] == ' ') each(p + 2, p[0] == 'd', ud);
  }
  return 0;
}
static int rinc_remove(const char *path) { char k[160]; int n = rinc_key(path, k, sizeof k); rinc_storageChanged(path); return n < 0 ? -1 : js_fsRemove(k, n); }
static int rinc_copy(const char *from, const char *to) {
  char a[160], b[160]; int n = rinc_key(from, a, sizeof a), m = rinc_key(to, b, sizeof b);
  rinc_storageChanged(to);
  return n < 0 || m < 0 ? -1 : js_fsCopy(a, n, b, m);
}
static int rinc_rename(const char *from, const char *to) {
  char a[160], b[160]; int n = rinc_key(from, a, sizeof a), m = rinc_key(to, b, sizeof b);
  rinc_storageChanged(from); rinc_storageChanged(to);
  return n < 0 || m < 0 ? -1 : js_fsRename(a, n, b, m);
}
static int rinc_makeDir(const char *path) { /* (storage here is files: a folder, a file in it, .folder, which lists don't show) */
  char inside[160], k[160]; int n;
  if (snprintf(inside, sizeof inside, "%s/.folder", path) >= (int)sizeof inside || (n = rinc_key(inside, k, sizeof k)) < 0) return -1;
  rinc_storageChanged(path);
  if (js_fsOpen(k, n, 1)) return -1;
  return js_fsClose();
}
/* the stick (plans/drives.md): its files in storage too, under rinc:stick/ (IndexedDB: kept through a
   reload, as big as the browser allows); rinc:stick, its name, says it's in. A zip dropped is unpacked onto
   it; downloaded, it's zipped again (rinc_treeZip) */
static char rinc_stickName[64];
const char *rinc_stickIn(void) {
  int n; char k[48];
  n = snprintf(k, sizeof k, "%s:stick", rinc_store);
  if (js_fsOpen(k, n, rinc_READ)) return 0;
  n = js_fsRead(rinc_stickName, (int)sizeof rinc_stickName - 1); js_fsClose();
  rinc_stickName[n > 0 ? n : 0] = 0;
  return rinc_stickName;
}
void rinc_stickNew(const char *name) {
  int n; char k[48];
  rinc_treeDelete("/stick");
  n = snprintf(k, sizeof k, "%s:stick", rinc_store);
  if (!js_fsOpen(k, n, 1)) { js_fsWrite(name, (int)strlen(name)); js_fsClose(); }
}
uint8_t *rinc_stickZipped(uint32_t *size) { return rinc_stickIn() ? rinc_treeZip("/stick", size) : 0; }
int rinc_stickMount(uint8_t *zip, uint32_t size, const char *name) { (void)zip; (void)size; (void)name; return -1; } /* (the desktop's: a zip in memory) */
static const rinc_Fs rinc_webFs = {rinc_open, rinc_read, rinc_write, rinc_close, rinc_list, rinc_remove, rinc_copy, rinc_rename, rinc_makeDir, rinc_seek, rinc_size};

/* ------------------------------------------------------------------ apps */

rinc_EXPORT(source) char *rinc_webSource(int len) { free(rinc_src); return rinc_src = (char *)malloc(len > 0 ? (size_t)len : 1); } /* (0: no room) */
/* an app, by name, started (rinc_appBegin, rinc_appRun): from storage (with the compiler), else the
   bundle: an image (or, with the compiler, a source too). Whatever goes wrong is on the screen */
static void rinc_webOpen(const char *name) {
#ifndef rio_NO_COMPILER /* (an empty page, till a bundle's dropped on it: it has the compiler) */
  if (!strcmp(name, "home") && !rinc_hasHome()) {
    rinc_noHomeShow(rinc_put, "Drop a bundle of apps on this page to install it: a release's rinc-system-apps.zip has home and the rest.");
    return;
  }
#endif
  name = rinc_appFor(name);
  if (rinc_appBegin(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, name, rinc_put)) return;
  rinc_appStart(&rinc_vm, rinc_appSpace, sizeof rinc_appSpace, name);
}
#ifndef rio_NO_COMPILER
static void rinc_webStickSave(const uint8_t *zip, uint32_t size, const char *name); /* (below) */
#endif
/* start the bundle in source() at its home app: 0, or -1 if it's no bundle (error() says why) */
rinc_EXPORT(start) int rinc_webStart(int len) {
  rinc_time = js_now;
  rinc_boardSpeed = rinc_boardWanted = 1; /* (as fast as the board, but the turbo setting's: plans/board-speed.md) */
#ifndef rio_NO_COMPILER
  rinc_stickSave = rinc_webStickSave; /* (the stick's commands: new, and downloaded as a zip) */
#endif
  rinc_boardSlack = 1.2; /* (a page is for playing: a frame the board just makes isn't dropped here) */
  if (!rinc_src || rinc_bundleRead(rinc_src, (uint32_t)len)) return -1;
  if (*rinc_bundleName()) snprintf(rinc_store, sizeof rinc_store, "%s", rinc_bundleName());
  rinc_fs = &rinc_webFs;
  rinc_keysKnown = 1; /* (the page says each key down and up: rinc_webHeld) */
  rinc_webOpen("home");
  return 0;
}
/* a frame with these buttons held (keys, for the system key: 1 Shift, 2 another key, 4 Esc or a
   controller's Back, 8 its guide button, 16 Tab, 32 Q, 64 P, 128 Enter, 256 Ctrl, 512 Alt, 1024 R, 2048 H, 4096 L, 8192 O, 16384 M; 2 is any
   key but those modifiers): 0 a game's frame ran, 1 nothing's running (the page keeps
   calling, for the system key). An app's error goes on the screen; then any switch, to an app or
   (Sys+Esc) home */
/* a key held down, or let go (k as pc.key gives it, without the modifiers; -1: none held), for pc.keyHeld */
rinc_EXPORT(held) int rinc_webHeld(int k, int down) {
  rinc_keyHold(k, down);
  rinc_keysKnown = 1;
  return 0;
}
rinc_EXPORT(frame) int rinc_webFrame(int buttons, int keys) {
  int sys = (keys & 4 ? rinc_SysKey_esc : 0) | (keys & 16 ? rinc_SysKey_tab : 0) | (keys & 32 ? rinc_SysKey_q : 0) |
            (keys & 64 ? rinc_SysKey_p : 0) | (keys & 128 ? rinc_SysKey_enter : 0) | (keys & 1024 ? rinc_SysKey_r : 0) | (keys & 2048 ? rinc_SysKey_h : 0) | (keys & 4096 ? rinc_SysKey_l : 0) | (keys & 8192 ? rinc_SysKey_o : 0) | (keys & 16384 ? rinc_SysKey_m : 0) |
            (buttons & rinc_Button_rb ? rinc_SysKey_next : 0) | (buttons & rinc_Button_lb ? rinc_SysKey_prev : 0) | /* (a controller's RB, LB) */
            rinc_pointerKeys(buttons); /* (the pointer's: the arrows, V and C, the d-pad, A and B) */
  if (rinc_systemKey(keys & 8, (keys & 1) | (keys & 256 ? 2 : 0) | (keys & 512 ? 4 : 0), keys & 2, sys)) rinc_launch = 1; /* (to rinc_launchName) */
  else {
    rinc_buttons = rinc_systemHeld() ? 0 : (uint16_t)buttons; /* (a system combination: not the app's) */
    if (rinc_systemHeld()) memset(rinc_playerButtons, 0, sizeof rinc_playerButtons);
    rinc_gameFrame(&rinc_vm);
  }
  if (rinc_launch) { rinc_launch = 0; rinc_webOpen(rinc_launchName); }
  return !rinc_game;
}
/* a zip (named dropName()) dropped on the page, size bytes, which zip_read gives: on a Rinc with home,
   the stick (/stick, read only, till another's dropped); with nothing installed, a bundle of apps,
   installed into storage (rinc_zipInstall, in the app space: the app stops), then home. With the compiler
   only, as apps from storage run from source */
rinc_IMPORT(zip_read) extern int js_zipRead(uint32_t at, uint8_t *buf, uint32_t n);
#ifndef rio_NO_COMPILER
rinc_IMPORT(stick_save) extern void js_stickSave(const uint8_t *zip, uint32_t size, const char *name); /* (the browser saves it) */
#endif
#ifndef rio_NO_COMPILER
static void rinc_webStickSave(const uint8_t *zip, uint32_t size, const char *name) { js_stickSave(zip, size, name); }
#endif
static char rinc_dropName[64];
rinc_EXPORT(dropName) char *rinc_webDropName(void) { return rinc_dropName; }
static void rinc_told(int err, const char *text) { /* (the screen's line breaks are \r\n) */
  char line[700]; int n = 0;
  (void)err;
  for (; *text && n < (int)sizeof line - 3; text++) { if (*text == '\n') line[n++] = '\r'; line[n++] = *text; }
  line[n] = 0;
  rinc_say(line);
}
rinc_EXPORT(drop) void rinc_webDrop(uint32_t size) {
  static rinc_Zip z; char done[500]; size_t n = strlen(rinc_dropName); int bad;
  rinc_game = 0; rinc_audioReset(); rinc_showLog = 1;
  rinc_say("\r\n");
#ifdef rio_NO_COMPILER
  (void)size; (void)z; (void)done; (void)n; (void)bad;
  rinc_say("(this page runs its own apps: the whole Rinc's page installs bundles)\r\n");
#else
  if (n < 4 || (strcmp(rinc_dropName + n - 4, ".zip") && strcmp(rinc_dropName + n - 4, ".ZIP"))) { rinc_dropped(1); return; }
  if (rinc_hasHome()) { /* (a Rinc with apps: the zip's a stick plugged in, its files unpacked onto /stick: plans/drives.md) */
    rinc_stickNew(rinc_dropName);
    z.size = size; z.read = js_zipRead; z.name = rinc_dropName; z.tell = rinc_told; z.work = 0; z.cap = 0; z.into = "/stick";
    if (rinc_zipInstall(&z)) { rinc_say("(the stick: what came of it, the rest left out)\r\n"); }
    rinc_noticeShow("In, as /stick: ", rinc_dropName);
    snprintf(done, sizeof done, "%s is in, as /stick (Files)\n", rinc_dropName); rinc_told(0, done);
    rinc_dropped(0); /* (home again) */
    return;
  }
  z.size = size; z.read = js_zipRead; z.name = rinc_dropName; z.tell = rinc_told; z.work = rinc_appSpace; z.cap = sizeof rinc_appSpace; z.into = 0;
  bad = rinc_zipInstall(&z);
  if (!bad) { snprintf(done, sizeof done, "installed %d files from %s:%s\n", z.files, rinc_dropName, *z.apps ? z.apps : " no apps"); rinc_told(0, done); }
  rinc_dropped(bad);
#endif
}
/* the storage name: what's under it in localStorage is this page's (its Reset clears it) */
rinc_EXPORT(storeName) const char *rinc_webStoreName(void) { return rinc_store; }
rinc_EXPORT(error) const char *rinc_webError(void) { return rio_error(&rinc_vm); }
/* whether the page should fill the display (Sys+Enter) */
rinc_EXPORT(fullscreen) int rinc_webFullscreen(void) { return rinc_fullscreen; }
/* a character typed, and an editing key (rinc_Key_*, Ctrl+letter), for key(): not while the system key
   is held */
rinc_EXPORT(typed) void rinc_webTyped(int c) { if (!rinc_systemHeld()) { if (c < 0x80) rinc_textPush(c); else rinc_textKey(c); } } /* (a character, by its code point: past ASCII, as it is) */
rinc_EXPORT(shot) void rinc_webShot(void) { rinc_shotAsk(); }
rinc_EXPORT(key) void rinc_webKey(int k) { if (!rinc_systemHeld()) { if (k == 27) rinc_textEsc(); else rinc_textKey(k); } }
/* the mouse, over the canvas: where (in screen pixels), the buttons held (1 primary, 2 secondary, 4
   middle), its wheel (steps, + right and up) */
rinc_EXPORT(mouseMove) void rinc_webMouseMove(float x, float y) { rinc_mouseMove(x, y); }
rinc_EXPORT(mouseButtons) void rinc_webMouseButtons(int held) { rinc_mouseButtons(held); }
rinc_EXPORT(mouseWheel) void rinc_webMouseWheel(float dx, float dy) { rinc_mouseWheel(dx, dy); }
rinc_EXPORT(mouseGone) void rinc_webMouseGone(void) { rinc_mouseGone(); }
/* a controller's sticks and triggers, before a frame (as in rinc_axes) */
rinc_EXPORT(axes) void rinc_webAxes(int lx, int ly, int rx, int ry, int lt, int rt) {
  rinc_axes[0] = (int16_t)lx; rinc_axes[1] = (int16_t)ly; rinc_axes[2] = (int16_t)rx; rinc_axes[3] = (int16_t)ry; rinc_axes[4] = (int16_t)lt; rinc_axes[5] = (int16_t)rt;
}
/* another player's controller (1 to 3), before a frame: its buttons, sticks and triggers; and which
   controllers are there (bit k player k's) */
rinc_EXPORT(player) void rinc_webPlayer(int p, int buttons, int lx, int ly, int rx, int ry, int lt, int rt) {
  if (p < 1 || p >= rinc_PLAYERS) return;
  rinc_playerButtons[p] = (uint16_t)buttons;
  rinc_playerAxes[p][0] = (int16_t)lx; rinc_playerAxes[p][1] = (int16_t)ly; rinc_playerAxes[p][2] = (int16_t)rx; rinc_playerAxes[p][3] = (int16_t)ry;
  rinc_playerAxes[p][4] = (int16_t)lt; rinc_playerAxes[p][5] = (int16_t)rt;
}
rinc_EXPORT(padsOn) void rinc_webPadsOn(int on) { rinc_padsOn = (uint8_t)on; }
/* a button pressed (0 to 12, as rinc_buttons' bits) by player p, at when (now's clock: the event's own time), for pc.pressTime */
rinc_EXPORT(press) void rinc_webPress(int b, int p, double when) { rinc_pressAt(b, p, when); }
/* the next frames of sound (at most 2048), as 16-bit stereo */
rinc_EXPORT(mix) int16_t *rinc_webMix(int frames) { rinc_audioMix(rinc_sound, frames < 2048 ? frames : 2048); return rinc_sound; }
/* the screen as RGBA bytes for a canvas (with the system overlay, while it's up) */
rinc_EXPORT(pixels) uint32_t *rinc_webPixels(void) {
  int i;
  if (rinc_frameHeld) return rinc_rgba; /* (a held frame: the last one shown stays) */
  for (i = 0; i < rinc_W * rinc_H; i++) {
    uint16_t c = rinc_shownColor(i % rinc_W, i / rinc_W);
    uint32_t r = (uint32_t)(c >> 11) * 255 / 31, g = (uint32_t)(c >> 5 & 63) * 255 / 63, b = (uint32_t)(c & 31) * 255 / 31;
    rinc_rgba[i] = 0xFF000000u | b << 16 | g << 8 | r;
  }
  return rinc_rgba;
}
