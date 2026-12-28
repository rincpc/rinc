/* Rinc: what every platform shares. The screen is plain memory that apps draw into through the host
   procs registered here; a platform shows it (the Fruit Jam over DVI, the desktop in a window or a
   file) and feeds keys to the REPL. No allocation: the platform hands over every buffer. */
#ifndef rinc_CORE_H
#define rinc_CORE_H
#include <stddef.h>
#include <stdint.h>
#include "rio.h"

#define rinc_W 320
#define rinc_H 240

extern uint8_t rinc_screen[rinc_H][rinc_W]; /* 8 bits per pixel: an index into rinc_palette */
/* the app's screen mode (pc.screen): rinc_zoom 0 full, 1 half, 2 quarter. It draws into the top left
   rinc_appW by rinc_appH of rinc_screen, which is shown 2 or 4 times as big; each app starts full (as the
   console's text does: rinc_consoleClear) */
extern int rinc_zoom, rinc_appW, rinc_appH;
void rinc_setZoom(int zoom);
static inline uint8_t rinc_appAt(int x, int y) { return rinc_screen[y >> rinc_zoom][x >> rinc_zoom]; } /* (as shown) */
extern uint16_t rinc_palette[256];        /* RGB565: PICO-8's 32, 12 hues' bands, tints, grays */
uint32_t rinc_rgb(int i);                 /* the same, as 0xRRGGBB */
/* pictures as PNG files (png.c), in storage: indexed, with the palette as their colors and 0 see-through
   (pc.imageRead and imageWrite). pngWrite: w * h pixels, a byte each, row by row: 0, or -1. pngRead: into
   out (cap bytes), the pixels, each the palette's nearest color (exactly the same, for a PNG
   of the palette's colors), its width and height in size, and the room it takes in need: 0; or -1, no such
   file or a PNG it can't read; or -2, out too small (size and need still given: the PNG's rows as they
   come, each with its filter byte, (w + 1) * h bytes for one of the palette's).
   notes: an app's text about the picture (a sprite sheet's sprite size, say), kept in the PNG in a tEXt
   chunk named Rinc (up to rinc_PNG_NOTES bytes; n 0: none), which other programs keep or ignore;
   pngNotes reads them back into out: how many bytes, or -1 (no such file, not a PNG, or none). solid:
   color 0 drawn as the rest are (the screen), not see-through (a sprite sheet) */
#define rinc_PNG_NOTES 512
extern int rinc_pngTrue; /* (set: rinc_pngWrite's picture in true colour, its colour 0 row by row in pc.colorList's: Print Screen's, with one) */
/* (sheet: as a sprite sheet, the colors it uses its own palette, at as few bits as hold them, 1, 2, 4 or 8,
   its rows uncompressed, a stored block each, so a row can be read in place: plans/sheets.md) */
int rinc_pngWrite(const char *path, const uint8_t *pixels, int w, int h, const char *notes, int n, int solid, const int32_t *flags, int flagCount, int sheet);
extern int rinc_pngStride; /* (the next rinc_pngWrite's bytes from a row to the next: 0, w; the screen's, rinc_W) */
/* a sprite sheet's flags (rinc_pngWrite's: x, y, flags, 3 Ints each, by a sprite's top left pixel), from the
   rnFg chunk: into out, 3 Ints each, as many as fit in cap Ints; or, with sprite w and h given, into bytes, a
   byte a sprite (its flags, counted across the rows), *sprites of them (as many as the picture has: none
   written if that's over cap). How many records the picture has, or -1 */
int rinc_pngFlags(const char *path, int32_t *out, uint32_t cap, int w, int h, uint8_t *bytes, uint32_t *sprites);
/* a picture read into out (its room, cap): a byte a pixel, Rinc's colors; or (packed) an indexed one of 1, 2
   or 4 bits as it is, its rows packed, then its palette (2^depth bytes: index -> Rinc's color), *depthOut its
   depth (else 8). The bytes added, or -1 (not read), or -2 (no room: *need says how much) */
/* (part, if given: x, y, w, h, just that of a sheet saved uncompressed (its size, clipped, in size); -3 if
   it isn't one) */
int rinc_pngRead(const char *path, uint8_t *out, uint32_t cap, uint32_t size[2], uint32_t *need, int packed, int *depthOut, const int32_t *part);
int rinc_pngNotes(const char *path, char *out, uint32_t cap);
/* raw deflate data (a zip's file, size bytes of it) from read, inflated into out: its length, or -1 */
int rinc_inflateRaw(int (*read)(char *buf, int n), uint32_t size, uint8_t *out, uint32_t cap);
/* a bundle of apps, as a zip (zip.c: a release's rinc-system-apps.zip): its apps/ and help/ files,
   under rinc/ in it or at its top, into storage (rinc_fs), each stored or deflated. Nothing else in
   storage changes: projects and saves stay. Every name's checked first: one that would land outside
   apps/ or help/ (or a file packed another way, or bigger than work) installs nothing. read: n bytes
   of the zip from at (n, else it's short); tell: what went wrong, a line. Then files, and apps (" home
   edit ..."): what came. 0, or 1 (told why) */
typedef struct {
  uint32_t size;
  int (*read)(uint32_t at, uint8_t *buf, uint32_t n);
  const char *name; /* (for what's told) */
  void (*tell)(int err, const char *text);
  uint8_t *work; /* (0: each file malloc'd, as big as it is) */
  uint32_t cap;
  const char *into; /* (0: apps, help and the library, into /rinc; a folder, /stick say: every file, into it) */
  int (*put)(const char *rel, const uint8_t *data, uint32_t n); /* (given: each file to it, as under /rinc, apps/x/x.rio say, not into storage: 0, or -1 to stop, told already) */
  int files;
  char apps[400];
} rinc_Zip;
int rinc_zipInstall(rinc_Zip *zip);
/* the stick (plans/drives.md): a zip, whole in memory (malloc'd: the stick keeps it, freed when another's
   in or it's taken out, zip 0), at /stick (written to in memory), its name (the zip's file name) for what's said; "/"
   lists rinc, and stick while one's in. 0, or -1 if it isn't a zip (nothing changed). rinc_stickIn: its
   name, or 0 when none's in */
#if defined(rio_METER) && !defined(__wasm__) /* (the desktop: the web's stick is in its storage, the board's a thumb drive) */
#define rinc_ZIP_STICK 1
#endif
/* a folder, all of it, through rinc_fs: deleted (0); and as a zip (malloc'd: the caller frees it; its files
   stored, folders with nothing in them kept), its size in *size, 0 if it can't be */
int rinc_treeDelete(const char *path);
uint8_t *rinc_treeZip(const char *path, uint32_t *size);
int rinc_stickMount(uint8_t *zip, uint32_t size, const char *name);
const char *rinc_stickIn(void);
/* the desktop's other stick: a folder on this computer (rinc -stick folder, or one dropped), /stick's paths
   in it (files.c), written to as they're made; in place of a zip in. rinc_stickFolder: it, or 0 */
void rinc_stickFolderSet(const char *dir, const char *name);
const char *rinc_stickFolder(void);
/* a new, empty stick (name: what it's called, a zip's name when it's downloaded), in place of any in */
void rinc_stickNew(const char *name);
/* the stick, all of it, as a zip (malloc'd: the caller frees it), its size in *size; 0 if it can't be */
uint8_t *rinc_stickZipped(uint32_t *size);
/* the platform's way to hand the stick's zip out (the web: a download; the desktop: a file): set where
   there's one, and then the command list has the stick's commands (new, and download) */
extern void (*rinc_stickSave)(const uint8_t *zip, uint32_t size, const char *name);
/* the board's thumb drive: its reads, writes and flushes since last asked, a line (the firmware console's stick) */
extern void (*rinc_stickStats)(char *said, size_t cap);
/* a notice at the bottom left for a few seconds: what, then name (32 at most) */
void rinc_noticeShow(const char *what, const char *name);
/* after a drop on the screen (bad: nothing installed): home, if there is one now (rinc_launch), else
   it says what to do */
void rinc_dropped(int bad);
extern double (*rinc_time)(void);         /* seconds since start, from the platform (a double: a float since the board started loses microseconds within the hour) */
/* board speed (rinc.c): the costs counted (rinc_charge), by kind (boardcost.h's), for the desktop and the web */
#define rinc_COST_KINDS(X) X(cls) X(rect) X(rectRows) X(pset) X(pget) X(blit) X(blitPacked) X(blitScaled) X(blitBlocks) X(print) X(printFont) X(textSize) \
  X(fileRead) X(fileWrite) X(dir) X(imageLoad) X(imageWrite) \
  X(shape) X(line) X(gradRepeat) X(gradLinear) X(gradRadial) X(gradNoise) X(gradPoint) X(shade) X(shadeBlit) X(edges) \
  X(tm) X(tmFast) X(tmSlow) X(tmRead) X(rows) X(rowsFast) X(rowsSlow) X(rowsWrap) \
  X(clsRows) X(blitMapped) X(badge) X(rectNarrow)
/* (each a path the board's drawing takes, its own cost: a shape's rows walked (shape), a line's pixels a
   step (line), a gradient's pixels by how they're worked out (rows or 4 pixels repeated; each stepped
   along; radial; noise; a pixel on its own), a colour table's (shade; on a blit, its pixels no longer copied straight: shadeBlit), a polygon's or a path's
   edges, each walked once a band of rows (edges), a transformed blit's rows (tm) and
   pixels (the interpolator's: a byte-a-pixel picture with rows a power of two wide, its row inside it; a
   pixel at a time; read through a packed picture or a colour map), blitRows' rows and pixels likewise;
   cls a row at a time (a half or quarter screen's, a target's: clsRows), a byte-a-pixel picture through a
   colour map (blitMapped); a filled rect's rows, their first 8 pixels each (rectNarrow: a short row's
   bytes cost more each). Text: its layout by its bytes (textSize, print's too), then each glyph, by the
   pixels its loops walk: Rinc's own font's, its rows with ink by its columns inside the clip (print); a
   sheet font's, a glyph it has, its rows inside the clip by its width (printFont); a button's badge,
   any of its rows inside the clip (badge)) */
#ifdef rio_METER
extern uint32_t rinc_glyphWalked; /* (console.c's rinc_charRows: the pixels an app's glyph walked, for board speed) */
#endif
#define rinc_COST_ENUM(k) rinc_Cost_##k,
#define rinc_COST_NAME(k) #k,
extern double rinc_boardSlack; /* a frame skipped only past this many of the board's 60ths: 1 (exact, as a developer sees it), 1.2 playing (an exported game, a page) */
extern int rinc_boardSpeed;  /* 1: the desktop and the web as fast as the board (rinc_turboLoad, each app's start) */
extern int rinc_boardWanted; /* the platform's: 1, board speed unless the turbo setting's on (a window, the web, rinc -board); 0 never (the board itself, a test run, rinc -turbo) */
void rinc_turboLoad(void);
extern int (*rinc_platformProcs)(rio_Vm *vm); /* a platform's own host procs and modules, after pc's (the desktop's: desktop.setup): its apps' folders' desktop.txt lists them only there */
#ifdef rio_METER
extern int rinc_meterJit;    /* 0: no code counted as the board's JIT would compile it (-nojit) */
extern void (*rinc_meterOut)(const char *line); /* the counts, a line at each pc.appTime and each frame's end (-meter) */
#endif
/* calls fn(arg) on a stack big enough for compiling (pc.checkRio's), from the platform: the board's
   main stack is small; 0 (elsewhere): called as it is */
extern void (*rinc_onBigStack)(void (*fn)(void *), void *arg);
/* new input, during long work (Edit's check, pc.checkRio): the platform's poll runs its input (the board's
   USB host; a window's events, looked at, left for its loop) and counts each key, mouse or controller
   event that came (rinc_inputCount += 1, wrapping); the work stops once it's counted one since it
   began, and the event's the app's as usual, after it. 0: none (nothing comes in during work: the web) */
extern void (*rinc_inputPoll)(void);
extern uint8_t rinc_inputCount;
/* buttons held: bit 0 left, 1 right, 2 up, 3 down, then the face buttons, named as on an Xbox
   controller and in order of importance: 4 A (V key), 5 B (C), 6 X (X), 7 Y (Z), then the
   controller's others: 8 LB, 9 RB, 10 left stick, 11 right stick (pressed in), 12 Start, 13 Back.
   Each platform sets them from its keys and controllers before a frame */
extern uint16_t rinc_buttons;
/* a press as it arrives, for pc.pressTime: button b (0 to 13, rinc_buttons' bit) of player p, at time
   when on rinc_time's clock (a key or controller event's own time; the board's USB report's). Kept in a
   ring of the latest 16; a press the platform doesn't stamp is stamped as the frame finds it held. And
   rinc_pressesAt: each button in now that wasn't in was (a controller's report) */
void rinc_pressAt(int b, int p, double when);
void rinc_pressesAt(unsigned was, unsigned now, int p, double when);
/* the keys held down, by the key code pc.key gives (without the modifiers; letters lower case): bit k of
   rinc_keysHeld, set by each platform before a frame (rinc_keyHold); rinc_keysKnown 0 where it can't tell */
extern uint8_t rinc_keysHeld[32];
extern int rinc_keysKnown;
void rinc_keyHold(int k, int down); /* (k -1: none held) */
/* whether a keyboard's V, C, X and Z are A, B, X and Y too (as its arrows are the d-pad): for a game, not
   for a pointer app (pc.Pointer.ui), whose keyboard types only. There a controller's A and B, with the
   pointer hidden, are Enter and Esc too */
int rinc_lettersAsButtons(void);
/* a controller's sticks and triggers, also set by the platform: 0 left stick x, 1 its y, 2 and 3 the
   right stick's (-32767 to 32767; y is + down, as on the screen), 4 left trigger, 5 right (0 to 32767) */
extern int16_t rinc_axes[6];
/* players 1 to 3 (pc.btn(b, player) and the rest): their controllers' buttons and axes, as rinc_buttons'
   and rinc_axes' (index 0 unused: player 0's are those, the keyboard's with the first controller's), set
   by the platform before a frame. And which controllers are there: bit k player k's
   (each keeps its number while it's plugged in; a new one takes the lowest free) */
#define rinc_PLAYERS 4
extern uint16_t rinc_playerButtons[rinc_PLAYERS];
extern int16_t rinc_playerAxes[rinc_PLAYERS][6];
extern uint8_t rinc_padsOn;
/* the sound held, silent, where it is (while the command list is up): rinc_audioMix gives silence */
extern volatile int rinc_audioHeld;
/* typed text, for an app's key() (docs/spec/input.md): the platform passes what's typed, as a terminal
   sends it: printable ASCII, 13 Enter (or \n), 8 Backspace (or 127), 9 Tab, Ctrl+letter as 1-26, and
   editing keys as ESC [ sequences, which become the key codes below. A key that isn't a character
   (these, Tab, Enter, Backspace, Ctrl+letter) carries the modifiers held with it, as bits: as a
   terminal sends them, ESC [ 1 ; 5 C for Ctrl+right, ESC [ Z for Shift+Tab, ESC [ 27 ; m ; key ~
   for the rest */
/* key() (docs/spec/input.md#typed-text): typed text as its code points (below 0x110000), the keys that type
   none from 0x110000 (past Unicode), the modifiers held as bits 22 to 24, and an app's commands from bit 25 */
enum { rinc_Key_base = 0x110000, rinc_Key_left = rinc_Key_base, rinc_Key_right, rinc_Key_up, rinc_Key_down, rinc_Key_home,
       rinc_Key_end, rinc_Key_delete, rinc_Key_pageUp, rinc_Key_pageDown, rinc_Key_f1 = rinc_Key_base + 12 /* (F1 to F12) */ };
enum { rinc_Mod_shift = 1 << 22, rinc_Mod_ctrl = 1 << 23, rinc_Mod_alt = 1 << 24, rinc_Key_command = 1 << 25 };
#define rinc_KEY_MASK (rinc_Mod_shift - 1) /* (a key without its modifiers) */
void rinc_textPush(int c);
void rinc_textEsc(void);    /* the Esc key itself, for key() (the platform knows it from a terminal escape) */
void rinc_textKey(int key); /* a key code itself (rinc_Key_*, with rinc_Mod_*), from a platform that knows the key */
int rinc_textMods(int shift, int ctrl, int alt); /* the rinc_Mod_* bits for these */
int rinc_modded(int ch, int mods); /* a character typed with Ctrl or Alt, as key() gives it (0: not a character) */
int rinc_textRoom(void);    /* how many more can wait: a platform reads its serial port no faster */
enum { rinc_Button_left = 1, rinc_Button_right = 2, rinc_Button_up = 4, rinc_Button_down = 8, rinc_Button_a = 16, rinc_Button_b = 32, rinc_Button_x = 64, rinc_Button_y = 128,
       rinc_Button_lb = 256, rinc_Button_rb = 512, rinc_Button_ls = 1024, rinc_Button_rs = 2048, rinc_Button_start = 4096, rinc_Button_back = 8192 };

/* set up rio in the given memory (the app space: code and data both live there), with log output
   going to put and the host procs apps call, in module pc (auto-imported; src/core/pc.rio declares
   them): cls(c), pset(x, y, c), pget(x, y) -> c, rect(x, y, w, h, c), print(s, x, y, c),
   btn(i) -> Int (1 held), time() -> Float */
int rinc_start(rio_Vm *vm, void *mem, uint32_t memsize, void (*put)(const char *s, int n));
/* just the host procs, registered as pc.cls and so on (rinc_start does this, and auto-imports pc) */
int rinc_hostProcs(rio_Vm *vm);
/* an app compiled as every Rinc compiles one (docs/spec/memory.md), after rinc_start, the compiler in
   the app space (where the program's memory is still zero): its source read a part at a time, from
   path in storage (or, host, path in rinc_hostFolder), as its other files are; or (rinc_compile) a
   source in memory, outside the app space, as a bundle's is. 0, or -1 (rio_error says why) */
int rinc_compileFile(rio_Vm *vm, void *space, uint32_t size, const char *path, int host);
const char *rinc_errorPart(rio_Vm *vm); /* the file an error's in, if not the app's own (else 0) */
int rinc_compile(rio_Vm *vm, void *space, uint32_t size, const char *src, uint32_t len);
int rinc_atLimit(const char *error); /* is this compile error about running out of something? */
/* the system key (docs/spec/apps.md): the Windows key or a controller's guide button, held (sysDown), or
   Ctrl and Shift tapped together, for the next combination. With it: Esc (or a controller's Back) home,
   Tab the switcher of recent apps (Tab and Shift+Tab move, and a controller's RB and LB; letting go,
   or Enter switches, Esc doesn't; no time limits), Q back to the app before (this one forgotten, its
   stash dropped), R this app again (its stash dropped), P the command list (the app's commandList*
   and Rinc's own), M the performance strip, Enter the whole display (rinc_fullscreen). And the locks: Shift, Ctrl or Alt
   tapped twice locks it, for every key typed, until it's tapped again. Call each frame with what's down
   (mods: 1 Shift, 2 Ctrl, 4 Alt; otherDown: any other key, the system key's own aside; keys:
   rinc_SysKey_* bits): 1 to start rinc_launchName now. While the system key is on (rinc_systemHeld),
   what's typed isn't the app's */
enum { rinc_SysKey_esc = 1, rinc_SysKey_tab = 2, rinc_SysKey_q = 4, rinc_SysKey_p = 8, rinc_SysKey_enter = 16,
       rinc_SysKey_next = 32, rinc_SysKey_prev = 64, rinc_SysKey_r = 128, /* (next, prev: a controller's RB and LB, as Tab and Shift+Tab) */
       rinc_SysKey_left = 256, rinc_SysKey_right = 512, rinc_SysKey_up = 1024, rinc_SysKey_down = 2048, /* the pointer's: the arrows (the d-pad) move it, */
       rinc_SysKey_a = 4096, rinc_SysKey_b = 8192, /* V and C (A and B) its buttons */
       rinc_SysKey_pointer = 0x3f00, rinc_SysKey_h = 0x4000 /* H: the app's help */, rinc_SysKey_l = 0x8000 /* L: sleep */, rinc_SysKey_o = 0x10000 /* O: the app's log */,
       rinc_SysKey_m = 0x20000 /* M: the performance strip (P: the command list) */ };
/* the pointer's system keys from buttons held (rinc_Button_*: the arrows, V and C, a controller's d-pad, A and B) */
static inline int rinc_pointerKeys(int buttons) {
  return (buttons & 1 ? rinc_SysKey_left : 0) | (buttons & 2 ? rinc_SysKey_right : 0) | (buttons & 4 ? rinc_SysKey_up : 0) |
         (buttons & 8 ? rinc_SysKey_down : 0) | (buttons & 16 ? rinc_SysKey_a : 0) | (buttons & 32 ? rinc_SysKey_b : 0);
}
extern int rinc_altTabs; /* (set: Alt+Tab switches apps, as Sys+Tab: the board's) */
int rinc_systemKey(int sysDown, int mods, int otherDown, int keys);
extern int rinc_modsHeld; /* the mods rinc_systemKey last had (-1: none yet, or a host that can't tell): pc.modsHeld */
/* a mouse's, from the platform: where it is in screen pixels (fractions as they come), the buttons held
   (1 primary, 2 secondary, 4 middle), and its wheel (steps, + right and up) */
void rinc_mouseMove(float x, float y);
void rinc_mouseBy(float dx, float dy);
/* a window's mouse, where it is in screen pixels, which may be past the screen's edges (the margins of a
   window or a full screen the screen doesn't fill): over the screen, as rinc_mouseMove; past it, the
   pointer hidden as when it leaves the window (the system's own then shown over the margins), unless a
   button's held (a drag: kept at the edge). 1 if it's Rinc's pointer, over the screen or dragging */
int rinc_mouseOver(float x, float y); /* (a mouse that says how far it moved, not where it is: a board's USB one) */
void rinc_mouseButtons(int held);
void rinc_mouseWheel(float dx, float dy);
void rinc_mouseGone(void); /* it left the window: the pointer hides, unless a button's held (dragging) */
int rinc_systemHeld(void);
extern int rinc_fullscreen; /* whether the screen should fill the display (Sys+Enter): a platform that can, follows */
/* Sys+L: asleep, for the display to rest (nothing's locked or turned off; apps go on): the screen black
   (rinc_shownAt), the sound silent (rinc_audioMix), and on a board the video signal stopped, so the
   monitor goes to standby. Once every key's let go, any key or button wakes it, and isn't the app's */
extern int rinc_sleeping;
void rinc_logSave(void); /* the running app's log (in its cache space, as log), written now: as Rinc stops */
/* the overlay: Rinc's own over the screen's bottom rows, apart from the app's screen: a strip while the
   system key is on (what it does; the switcher) or the performance strip is, and the locks' badges.
   Where it's rinc_SEE_THROUGH, the screen shows; a platform shows each pixel as rinc_shownAt gives it */
#define rinc_OVERLAY_H 11
#define rinc_SEE_THROUGH 255
extern uint8_t rinc_overlay[rinc_OVERLAY_H][rinc_W];
extern volatile int rinc_overlayOn;
/* the pointer, over all that while it's shown: its image's top left corner is its point */
extern volatile int rinc_pointerOnScreen;
extern int rinc_pointerAtX, rinc_pointerAtY;
extern uint8_t rinc_pointerImage[8][8];
/* colour 0's list (pc.colorList): what the app draws in colour 0, shown in the app's own list (static:
   Rinc keeps a view of it, nothing copied), n colours (0xRRGGBB) spread evenly from its from to its to (down
   the whole screen, unless it says), each a band, exactly: nothing blended, so the app says how many bands
   and where, while rinc_colorListOn; the overlay's, the pointer's and the command list's colour 0 stay the
   palette's (rinc_color0). Where a pixel is in it (at its middle): p, p0 at the screen's top left pixel, dx
   a pixel across, dy one down (the screen's 320x240, the app's pixels zoomed), in 65536ths: down the screen
   (dx 0), of a colour (0 .. n: one a row, exactly, if there are 240); at an angle, of a step of
   rinc_LIST_STEPS along it, each the colour at its middle, a pair of pixels at a time (the board's video
   makes those once a frame, then a pair's a step; past the first or last, the first or last; under the
   overlay, the line's middle's). A platform shows it as it shows a frame: rinc_shownColor, or (the
   board's) a line at a time, the list as the frame began */
#define rinc_LIST_STEPS 256
typedef struct { const int32_t *c; int32_t n, p0, dx, dy; } rinc_ColorList;
extern rinc_ColorList rinc_colorList;
extern volatile int rinc_colorListOn; /* (0 while the command list's up: it's drawn over the app's screen) */
extern uint16_t rinc_color0; /* (the palette's colour 0: the board's rinc_palette[0] is each line's) */
static inline uint16_t rinc_listColor(const int32_t *c, int n, int32_t p) { /* the colour at p (its band's), RGB565 */
  uint32_t a = (uint32_t)c[p < 0 ? 0 : p >> 16 >= n ? n - 1 : p >> 16];
  return (uint16_t)((a >> 8 & 0xF800) | (a >> 5 & 0x7E0) | (a & 0xFF) >> 3);
}
static inline int32_t rinc_listStepAt(const rinc_ColorList *l, int j) { /* step j of rinc_LIST_STEPS: its middle, in 65536ths of a colour */
  return (2 * j + 1) * l->n << (16 - 9); /* ((j + 1/2) / 256 of n colours) */
}
static inline uint16_t rinc_listStep(const rinc_ColorList *l, int j) { return rinc_listColor(l->c, l->n, rinc_listStepAt(l, j)); }
static inline uint16_t rinc_listAt(const rinc_ColorList *l, int x, int y) { /* (at an angle: a pair of pixels at a time, x even) */
  int32_t p = l->p0 + y * l->dy + (l->dx ? x & ~1 : x) * l->dx, j = p >> 16;
  return !l->dx ? rinc_listColor(l->c, l->n, p) : rinc_listStep(l, j < 0 ? 0 : j >= rinc_LIST_STEPS ? rinc_LIST_STEPS - 1 : j);
}
static inline uint16_t rinc_appColor(uint8_t c, int x, int y) { return c == 0 && rinc_colorListOn ? rinc_listAt(&rinc_colorList, x, y) : rinc_palette[c]; }
static inline uint8_t rinc_shownAt(int x, int y) {
  uint8_t o;
  if (rinc_sleeping) return 0; /* (black) */
  if (rinc_pointerOnScreen && (unsigned)(x - rinc_pointerAtX) < 8 && (unsigned)(y - rinc_pointerAtY) < 8 &&
      (o = rinc_pointerImage[y - rinc_pointerAtY][x - rinc_pointerAtX]) != rinc_SEE_THROUGH) return o;
  if (!rinc_overlayOn || y < rinc_H - rinc_OVERLAY_H) return rinc_appAt(x, y);
  o = rinc_overlay[y - (rinc_H - rinc_OVERLAY_H)][x];
  return o == rinc_SEE_THROUGH ? rinc_appAt(x, y) : o;
}
/* pixel x, y as shown, RGB565: rinc_shownAt's, through the palette, and colour 0's rows where it's the app's */
static inline uint16_t rinc_shownColor(int x, int y) {
  uint8_t o;
  if (rinc_sleeping) return rinc_color0;
  if (rinc_pointerOnScreen && (unsigned)(x - rinc_pointerAtX) < 8 && (unsigned)(y - rinc_pointerAtY) < 8 &&
      (o = rinc_pointerImage[y - rinc_pointerAtY][x - rinc_pointerAtX]) != rinc_SEE_THROUGH) return o ? rinc_palette[o] : rinc_color0;
  if (rinc_overlayOn && y >= rinc_H - rinc_OVERLAY_H && (o = rinc_overlay[y - (rinc_H - rinc_OVERLAY_H)][x]) != rinc_SEE_THROUGH) return o ? rinc_palette[o] : rinc_color0;
  return rinc_appColor(rinc_appAt(x, y), x, y);
}
/* one frame of a game: the app's update* and then draw* (each optional). 0: ran, 1: the app has
   neither (it isn't a game), -1: a runtime error (rio_error says) */
int rinc_frame(rio_Vm *vm);
/* a USB keyboard's key (a HID usage) typed shifted: with Shift, or with Caps Lock on a letter (A to Z:
   4 to 29), not both, as the desktop's and the browser's typing has it (the board's keyboard.c) */
int rinc_hidShifted(int key, int shift, int capsLock);
/* a USB mouse's full reports, laid out (a board's: keyboard.c): its report id (0: none), its buttons (up
   to 3, from bit buttonAt), and X, Y and its wheel, each so many bits from bit so-and-so */
typedef struct { uint8_t id, buttons, xSize, ySize, wheelSize; uint16_t buttonAt, xAt, yAt, wheelAt; } rinc_MouseLayout;
int rinc_hidMouseLayout(const uint8_t *desc, uint32_t len, rinc_MouseLayout *m);
int rinc_hidField(const uint8_t *report, uint32_t len, uint32_t at, uint32_t size);
float rinc_msSince(double t0); /* milliseconds since t0 (rinc_clock's), kept apart in double: a Float of seconds since start loses them */
void rinc_frameSummary(char *said, size_t cap); /* the frames' times since last asked, a line (the firmware console's frame) */
/* Print Screen, as a platform sees it: the screen saved after this frame (/rinc/shots/<app>-<n>.png) */
void rinc_shotAsk(void);
/* starting an app, the same on every Rinc: rinc_appBegin (0, or -1), then rinc_appRun with its source
   in memory or its image (or rinc_appRunHost, its main file in rinc_hostFolder; 0: running, or done; -1). rinc_appFail is a reason it can't start (name, then why). What goes wrong goes on the screen
   (rinc_say: and to put), with the way home. Each frame after, rinc_gameFrame: a game's frame, and its
   error on the screen if it fails (0: ran, 1 nothing running, -1 it failed) */
extern int rinc_game;    /* the app has frames to run (update*, draw*) */
extern int rinc_frameHeld; /* the last frame not to be shown (pc.holdFrame): the one before it stays on the screen */
extern int rinc_showLog; /* what's logged goes on the screen too: while an app starts, and once it's stopped */
int rinc_appBegin(rio_Vm *vm, void *space, uint32_t size, const char *name, void (*put)(const char *s, int n));
/* the app running, about to give way (rinc_appBegin calls it), or Rinc about to stop (the desktop's window closed): its leaving*, to keep where it is (docs/spec/apps.md#leaving) */
void rinc_appLeave(rio_Vm *vm);
int rinc_appRun(rio_Vm *vm, void *space, uint32_t size, const char *name, const char *src, uint32_t len, const void *image);
int rinc_appRunHost(rio_Vm *vm, void *space, uint32_t size, const char *name, const char *path);
const rio_Usage *rinc_lastUsage(void); /* the last app compiled (not the console's typing), how near its limits it came: 0 if none since the start */
int rinc_appMemory(uint32_t *free, uint32_t *native); /* the app running's memory free, running, and its native code's (as compiled, or as its cached image says): 0 if not known */
/* or, for an app by name (after rinc_appBegin): from storage, else the bundle, through its cached
   compiled image while that's still its source's (rinc_appRun's the rest). 0, or -1 */
int rinc_appStart(rio_Vm *vm, void *space, uint32_t size, const char *name);
/* the platform's: an app's vm set to make its native procs machine code as it compiles (and to load an
   image's), before it does (the Fruit Jam's: rio_jit), or NULL (native procs stay bytecode). 0, or -1 */
extern int (*rinc_nativeSetup)(rio_Vm *vm);
/* and once it's loaded, what else it needs (the desktop's: rinc_meterApp, counting what the board runs
   as machine code), or NULL. 0 or more, or -1 if it can't */
extern int (*rinc_native)(rio_Vm *vm);
/* cached images: rinc_cacheTrust 1 on a Rinc whose storage changes only through Rinc while it runs
   (then an app's checked once a start, not each time it's opened); the platform calls
   rinc_storageChanged(path) for each file it writes or removes; rinc_cacheDrop drops an app's image.
   rinc_buildId: this build's (build_id.c): another build's images are compiled again */
extern int rinc_cacheTrust;
/* set once a compile imports Rinc's library appfiles: an app that writes apps (the desktop's export: its page needs the compiler) */
extern int rinc_importsAppfiles;
/* an app run from the host's own files (the desktop's rinc game/): its files come from this folder,
   through rinc_hostRead (path in it: up to n bytes from byte at, how many, 0 at its end, or -1 if it
   isn't there), not storage */
extern int (*rinc_hostRead)(const char *path, char *buf, uint32_t at, uint32_t n);
#ifndef rinc_HOST_FOLDER
#define rinc_HOST_FOLDER 512 /* (the board runs no app from a host's files: 1 there, its RAM kept) */
#endif
extern char rinc_hostFolder[rinc_HOST_FOLDER];
/* an app's own file (/rinc/apps/<app>/...), when it runs from the host's folder: where it is there, into out
   (storage's reads look there first); 0 for any other */
int rinc_hostOwn(const char *path, char *out, uint32_t cap);
void rinc_storageChanged(const char *path);
void rinc_cacheDrop(const char *name);
extern const char rinc_buildId[];
/* where this build came from (build_id.c, tools/buildid.cmake): "rinc <commit>\nrio <commit>\nbuilt <UTC time>\n",
   a + after a commit built with changes not committed; /sys/version.txt has it, with a bundle's own
   version.txt after it (Studio's: its commit), and rinc -version prints that */
extern const char rinc_version[];
const char *rinc_versionText(void);
void rinc_appFail(const char *name, const char *why);
void rinc_say(const char *s);
/* a builder argument, Blob[..] (where its length is, where its bytes start, its capacity): rinc_into
   finds its end, where more go, and the room past it (0 for a bad one); rinc_outAdd counts n more bytes
   in it */
typedef struct { rio_Val len[2]; uint8_t *end; uint32_t room; } rinc_Out;
uint8_t *rinc_into(rio_Vm *v, const rio_Val *b, rinc_Out *o);
void rinc_outAdd(rio_Vm *v, rinc_Out *o, uint32_t n);
/* what every Rinc says with no home app to start, into out: how, the platform's way to install apps */
void rinc_noHome(char *out, int size, const char *how);
/* whether there's a home app to start (storage's, or the bundle's); and, where there's none, that on
   the screen (rinc_noHome), and to put, with no app running */
int rinc_hasHome(void);
void rinc_noHomeShow(void (*put)(const char *s, int n), const char *how);
int rinc_gameFrame(rio_Vm *vm);

/* sound (audio.c): rinc_VOICES voices mixed to rinc_RATE frames a second of 16-bit stereo. Host procs,
   in pc: sound(voice, data, bits, channels, rate), soundRate(voice, rate), soundVolume(voice, 0..1),
   soundPan(voice, -1..1), soundLoop(voice, start, end), soundStop(voice), soundPlaying(voice) -> Int.
   A platform pulls samples with rinc_audioMix, and sets rinc_audioLock when that runs on another
   thread or in an interrupt (called with 1 before a host proc changes a voice, 0 after) */
#define rinc_RATE 48000
#ifndef rinc_VOICES /* (a build may try more: -Drinc_VOICES=16) */
#define rinc_VOICES 16
#endif
/* how long mixing takes, where the platform measures it (the board: the firmware console's audio says):
   microseconds in all, the most for one block, and blocks of rinc_mixFrames frames, since last asked */
extern volatile uint32_t rinc_mixUs, rinc_mixPeak, rinc_mixBlocks, rinc_mixFrames;
extern void (*rinc_videoStats)(char *said, size_t cap); /* (the board's: how long a line's pixels took to make, and core 1's stack) */
#ifdef rinc_HOT_SECTION /* where code that runs all the time goes: the RP2350 puts it in RAM, not flash */
#define rinc_HOT __attribute__((section(rinc_HOT_SECTION)))
#else
#define rinc_HOT
#endif
#define rinc_ADPCM_BLOCK 256 /* sound(..., 4, ...): ADPCM blocks of this many bytes a channel (505 frames) */
void rinc_audioMix(int16_t *stereo, int frames);
void rinc_audioReset(void); /* every voice stops */
#define rinc_VOLUME_STEPS 16
void rinc_audioVolume(int step); /* the system volume: +1 or -1 steps (2.5 dB), 0 to mute or unmute */
int rinc_audioLevel(void);       /* 0 to rinc_VOLUME_STEPS (full), or -1 muted */
int rinc_audioStep(void);        /* 0 to rinc_VOLUME_STEPS, muted or not */
void rinc_audioSet(int level, int muted); /* the system volume, at once: a step, and muted or not */
/* the system volume, kept in the settings (/rinc/settings/volume: "12", or "12 muted"), so it's the
   same after a restart: read as Rinc starts (once storage is there), and written a second after it
   last changed (a knob turned is many steps: one write), from a platform's frame */
void rinc_volumeRead(void);
void rinc_volumeKeep(void);
extern void (*rinc_audioLock)(int on);
int rinc_audioProcs(rio_Vm *vm);

/* text: the 5x8 font (ASCII 32-126, bit 0 leftmost) in 6x9 cells, and a console of 53x26 of them
   that scrolls the screen (console.c) */
extern const uint8_t rinc_fontSheet[]; /* Rinc's own font, a sheet's PNG (font.c: tools/fontsheet.py) */
extern const uint32_t rinc_fontSheetLen;
int rinc_fontBit(int c, int x, int y); /* (pixel x, y of c's cell, compact, in it: 1, drawn) */
int rinc_fontHeight(void), rinc_fontTopRows(void); /* (its glyphs' rows, and those above every ASCII one) */
void rinc_charRows(int c, int x, int y, int fg, int bg, int top, int rows); /* (rows of c's cell from row top; | rinc_CLIPPED: in pc.clip's) */
#define rinc_CLIPPED 0x10000
extern int rinc_clipX0, rinc_clipY0, rinc_clipX1, rinc_clipY1; /* (pc.clip: where an app draws) */
void rinc_clipReset(void);
/* where an app draws (pc.target): the screen, or an image in its memory, its rows rinc_tgtStride bytes
   apart; and the colour table drawing goes through (pc.shade): c drawn over u is
   rinc_shade[(c - rinc_shadeFirst) * 256 + u], for rinc_shadeKeys colours from rinc_shadeFirst */
extern uint8_t *rinc_tgt;
extern int rinc_tgtStride, rinc_tgtW, rinc_tgtH;
extern const uint8_t *rinc_shade;
extern uint32_t rinc_shadeKeys;
extern int rinc_shadeFirst;
#define rinc_ROW(y) (rinc_tgt + (size_t)(y) * (size_t)rinc_tgtStride)
/* pc.gradient: on, shapes, lines, pset and text take each pixel's colour from it (rinc_gradAt) */
extern int rinc_gradOn;
int rinc_gradAt(int x, int y);
static inline uint8_t rinc_shaded(int c, uint8_t under) {
  uint32_t k = (uint32_t)(c - rinc_shadeFirst);
  return rinc_shade && k < rinc_shadeKeys ? rinc_shade[k * 256 + under] : (uint8_t)c;
}
extern uint8_t rinc_textFg, rinc_textBg;
void rinc_char(int c, int x, int y, int fg, int bg); /* bg < 0: transparent */
void rinc_consolePut(const char *s, int n);
void rinc_consoleClear(int bg);
/* the theme (pc.theme): read from the theme setting, and a role's color (pc.Role's order: 0 bg, 2 text) */
void rinc_themeLoad(void);
int rinc_themeColor(int role);

/* files, where the platform has storage (else rinc_fs is NULL): one open at a time. open: 0 or -1
   (how: rinc_READ; rinc_REPLACE, writing it anew; rinc_UPDATE, reading and writing it as it is, made
   empty if it isn't there. Writing makes the directories along the path); read: bytes read, 0 at its
   end, -1 failed; write: n, or -1; seek: reading or writing on from byte at (its end, at most): 0 or
   -1; size: the open file's length, or -1; list: each entry of a directory, with whether it's one too.
   Apps live in /rinc/apps/<name>/<name>.rio */
/* an app's name, 1 to 32 letters, digits, _ and -: the installed app, /rinc/apps/<name>; with a +
   after it (chord+), its project, /rinc/projects/<name>, the app in work. rinc_REF holds either */
#define rinc_REF 34
#define rinc_PROJECT '+' /* what marks a project's name: chord+ */
/* an app's dev folder: its maker's, not the app's (a project's own saves, dev/save; its tests, dev/test.rio;
   notes), left out of installing, copying it as a project, bundles and exports (docs/spec/apps.md#storage) */
#define rinc_DEV "dev"
enum { rinc_READ, rinc_REPLACE, rinc_UPDATE };
typedef struct {
  int (*open)(const char *path, int how);
  int (*read)(char *buf, int n);
  int (*write)(const char *buf, int n);
  int (*close)(void);
  int (*list)(const char *dir, void (*each)(const char *name, int dir, void *ud), void *ud);
  int (*remove)(const char *path); /* a file, or an empty directory: 0 or -1 */
  int (*copy)(const char *from, const char *to); /* a file, whole (to's directories made, it replaced): 0 or -1 */
  int (*rename)(const char *from, const char *to); /* a file or a directory, to a name not taken (in a directory there): 0 or -1 */
  int (*mkdir)(const char *path); /* a directory, the ones along the way too: 0 or -1 */
  int (*seek)(uint32_t at);
  int32_t (*size)(void);
} rinc_Fs;
extern const rinc_Fs *rinc_fs;
/* an app asked to switch (pc.launch): to the app named rinc_launchName, which may be a built-in one,
   "home" or "console". The platform does it, after the frame, and sets rinc_launch back to 0 */
extern int rinc_launch;
extern char rinc_launchName[rinc_REF];
/* the apps a Rinc carries with it, its bundle (docs/spec/apps.md#bundles), in one format everywhere:
   the Fruit Jam's firmware has one built in (RINC_BUNDLE: home and the console, by default), an exported
   desktop program has one at its end, and a web page has one in it. Storage, where there is some, comes
   first, by name. Each app is a source, or (image: 1) a compiled Rio image; info is its description
   (for a source, its first line, without the #) */
#define rinc_BUNDLE_MAGIC "RINCBUN1"
/* a bundle is files, by path as in storage without /rinc/ (apps/chord/chord.rio, apps/chord/assets/...):
   an app is apps/name/name.rio (a source), or apps/name/name.rioi (a compiled image, its description in
   apps/name/name.info) */
typedef struct { const char *path, *data; uint32_t len; } rinc_File;
typedef struct { char name[33], info[97]; const char *data; uint32_t len; int image; } rinc_App;
/* takes a bundle, which stays where it is: 0, or -1 if it isn't one */
int rinc_bundleRead(const void *bundle, uint32_t size);
/* the bytes a bundle of these files takes (0 past 4 GB): what rinc_bundleWrite needs, no fixed most */
uint32_t rinc_bundleSize(const rinc_File *files, int n);
/* writes one: name, its storage folder's name ("" for Rinc's own); home, its home app's name. Its size,
   or 0 if it doesn't fit in cap */
uint32_t rinc_bundleWrite(uint8_t *out, uint32_t cap, const char *name, const char *home, const rinc_File *files, int n);
const rinc_File *rinc_bundleFile(const char *path); /* NULL if the bundle has no such file */
/* Rinc's library, built in (tools/library.cmake: library's .rio files), each by its file's name; ended by one with no path */
extern const rinc_File rinc_library[];
const rinc_App *rinc_bundled(const char *name); /* NULL if the bundle has no such app */
const char *rinc_bundleName(void); /* the bundle's storage folder's name ("": Rinc's own) */
/* the app "home" means (rinc_homeName): the session's home, if the platform set one (rinc_setHome: the
   desktop's rinc whatever), else a bundle's home app, if the bundle carries apps, else the home
   setting (/rinc/settings/home), else home; and any other name, itself */
const char *rinc_appFor(const char *name);
const char *rinc_homeName(void);
void rinc_setHome(const char *name); /* for this session only (NULL: none) */
/* an app's source from storage, read into buf: its length, -1 if storage has no such app, or -2 if it
   doesn't fit */
int rinc_readApp(const char *name, char *buf, uint32_t cap);
/* the app running now, by name: its save space is /rinc/save/<name> (save:name, to the app's file calls) */
void rinc_setAppName(const char *name);

/* a REPL over any text stream: feed it characters, it echoes them and runs each complete input.
   Besides rio, it knows a few commands, each a line on its own: run (the game loop, for what's been
   typed), home (back home, where there is one), and with storage: ls (the apps), load name (an app's source, as if typed, into a fresh
   session: restart gives one), run name (load, then run), save name (what's typed next, until
   Ctrl-D, becomes the app's source; Ctrl-C gives up), put path (any file under /rinc, such as
   apps/chord/parts/sound.rio or help/rinc/README.md: hex digits until Ctrl-D, any bytes, anything else
   between the digits ignored; for tools/install.py), delete name (its source and folder, if that's
   all the folder holds) */
typedef struct {
  rio_Vm *vm;
  void (*put)(const char *s, int n);
  char acc[4096];
  int n, line0; /* acc holds the unfinished input; the current line starts at line0 */
  int echo;      /* echo typed characters (serial terminals don't; a desktop terminal already did) */
  int run;       /* the line "run" asks for the game loop: the platform runs frames while it's set */
  /* editing: the cursor (in acc), where the screen's cursor is (from line0), a key's escape sequence
     arriving, the color state at the line's end (mode, and where its unfinished word starts) */
  int cur, scr, esc, escn, mode, word, numdot; const char *wp; /* wp: the unfinished word's color now; numdot: a number's dot, for now */
  int autoind; /* spaces of the current line's auto indent that typed spaces can still take the place of */
  char hist[1024], draft[256]; int hlen, back, draftn; /* lines typed before, and the one being typed */
  int (*restart)(void); /* a fresh rio session, for load (0: done) */
  int loading, errors, saving, saved, cr; char out[256]; int nout; /* load and save as they go */
  int hex, half; /* put: the file comes as hex digits; half, a byte's first digit (or -1) */
} rinc_Repl;
int rinc_replBegin(rinc_Repl *r, rio_Vm *vm, void *scratch, uint32_t size);
void rinc_replStop(rinc_Repl *r, const char *why); /* the game loop ended (why: NULL, or a message) */
void rinc_replChar(rinc_Repl *r, int c);
/* a fresh session with an app from storage, or with source from memory (home), running:
   0, or -1 (what went wrong is said) */
int rinc_replApp(rinc_Repl *r, const char *name, int run);
int rinc_replSource(rinc_Repl *r, const char *src, int len);

#endif
