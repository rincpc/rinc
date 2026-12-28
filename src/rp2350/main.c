/* Rinc on the RP2350 (Adafruit Fruit Jam): it runs one app at a time, starting at home. Every
   app, home and the console included, is an app on the SD card, compiled whole into the app space
   (docs/spec/running.md); the system key, or Ctrl-C over USB serial, switches. With no home or
   console app there, the firmware's own console (rinc_fwBegin) takes their place.

   Memory, of the RP2350's 520 KB of SRAM:
     app space            256 KB  (Rio: an app's code and data, its native procs' Thumb-2 machine code
                                   among its tables, by rio_jit; the compiler's room while it compiles,
                                   reading its source from the SD card a part at a time)
     screen               150 KB  (drawn into, and the copy being shown)
     rio's interpreter     10 KB  (its loop runs from SRAM: see RINC_RIO_IN_RAM)
     USB, console, stacks  the rest (no heap: nothing calls malloc, PIO-USB's timer on the SDK's own pool, and stdout has no buffer) */
#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/watchdog.h"
#include "rinc.h"
void rinc_stickIdle(void); /* the thumb drive: its cache flushed once it's quiet (sd.c) */
#include "video.h"
#include "keyboard.h"
#include "gamepad.h"
void rinc_sdSetup(void); /* sd.c: the SD card, as rinc_fs */
extern const uint8_t rinc_firmwareBundle[]; extern const uint32_t rinc_firmwareBundleSize; /* (bundle.c, from RINC_BUNDLE) */
#include "rinc_audio.h"
#include "tusb.h" /* (HID key codes) */

#define rinc_APP_SPACE (256 << 10) /* the app space */

static _Alignas(16) uint8_t rinc_appSpace[rinc_APP_SPACE]; /* (SRAM: it runs the native code there too) */
static rio_Vm rinc_vm;
/* log output: to the serial port (and, while an app starts and once it's stopped, the screen: rinc_say) */
static void rinc_put(const char *s, int n) { fwrite(s, 1, (size_t)n, stdout); fflush(stdout); }
#define rinc_DOWN(k) (rinc_keysDown[(k) >> 3] >> ((k) & 7) & 1)

/* the system key (rinc_systemKey): the Windows key, a controller's Xbox button, or Ctrl and Shift tapped
   together; and the locks. With Esc (or the controller's Back), Tab, Q, R, H, O, L, P, M or Enter: 1 to start
   rinc_launchName */
static int rinc_systemKeys(void) {
  int k, other = rinc_padButtons != 0, m = rinc_keysDown[0xE0 >> 3]; /* (the modifiers: Ctrl Shift Alt GUI, left then right) */
  int mods = (m & 0x22 ? 1 : 0) | (m & 0x11 ? 2 : 0) | (m & 0x44 ? 4 : 0);
  int keys = (rinc_DOWN(HID_KEY_ESCAPE) || (rinc_padButtons & rinc_Button_back) ? rinc_SysKey_esc : 0) | (rinc_DOWN(HID_KEY_TAB) ? rinc_SysKey_tab : 0) |
             (rinc_DOWN(HID_KEY_Q) ? rinc_SysKey_q : 0) | (rinc_DOWN(HID_KEY_P) ? rinc_SysKey_p : 0) | (rinc_DOWN(HID_KEY_R) ? rinc_SysKey_r : 0) | (rinc_DOWN(HID_KEY_H) ? rinc_SysKey_h : 0) |
             (rinc_DOWN(HID_KEY_L) ? rinc_SysKey_l : 0) | (rinc_DOWN(HID_KEY_O) ? rinc_SysKey_o : 0) | (rinc_DOWN(HID_KEY_M) ? rinc_SysKey_m : 0) |
             (rinc_DOWN(HID_KEY_ENTER) || rinc_DOWN(HID_KEY_KEYPAD_ENTER) ? rinc_SysKey_enter : 0) |
             (rinc_padButtons & rinc_Button_rb ? rinc_SysKey_next : 0) | (rinc_padButtons & rinc_Button_lb ? rinc_SysKey_prev : 0) |
             rinc_pointerKeys(rinc_padButtons | rinc_DOWN(HID_KEY_ARROW_LEFT) * rinc_Button_left | rinc_DOWN(HID_KEY_ARROW_RIGHT) * rinc_Button_right |
                              rinc_DOWN(HID_KEY_ARROW_UP) * rinc_Button_up | rinc_DOWN(HID_KEY_ARROW_DOWN) * rinc_Button_down |
                              rinc_DOWN(HID_KEY_V) * rinc_Button_a | rinc_DOWN(HID_KEY_C) * rinc_Button_b); /* (the pointer's) */
  for (k = 0; k < 32; k++) if (k != (0xE0 >> 3)) other |= rinc_keysDown[k]; /* (all but the modifiers) */
  rinc_altTabs = 1; /* (Alt+Tab as Sys+Tab: nothing else on the board takes it) */
  k = rinc_systemKey(rinc_DOWN(HID_KEY_GUI_LEFT) || rinc_DOWN(HID_KEY_GUI_RIGHT) || rinc_padGuide, mods, other, keys);
  rinc_videoSleep(rinc_sleeping); /* (Sys+L: the monitor's signal stopped, until it wakes) */
  return k;
}

/* an app's native procs as Thumb-2 machine code, made as it compiles (and kept in its cached image), in the
   app space with its tables */
static int rinc_jitApp(rio_Vm *vm) { return rio_jit(vm); }

/* an app, by name, started (rinc_appBegin, rinc_appStart): from the SD card, else the firmware's
   bundle, compiled whole (or its cached image, while it's still its source's); its top-level code,
   then main; then, if it's a game, its frames. What goes wrong stays on the screen */
static void rinc_fwBegin(const char *why);
static rinc_Repl *rinc_fw; /* the firmware's own console, while it's on (rinc_fwBegin) */
static void rinc_open(const char *name) {
  rinc_fw = 0; /* (its memory is the app's now) */
  rinc_drawing = 0; /* (a frame held, as an app left: not kept back) */
  int home = !strcmp(name, "home");
  name = rinc_appFor(name); /* (home: rinc_homeName's) */
  if ((home || !strcmp(name, "console")) && rinc_readApp(name, 0, 0) == -1 && !rinc_bundled(name)) {
    char why[400];
    if (home) rinc_noHome(why, sizeof why, "Copy apps to rinc/apps on the SD card: a release's rinc-system-apps.zip, unzipped onto the card's top, has home and the rest. (Or, over USB: uv run tools/install.py)");
    else snprintf(why, sizeof why, "No console app on the SD card: Rinc's own console.\r\n\r\n");
    rinc_fwBegin(why);
    return;
  }
  if (rinc_appBegin(&rinc_vm, rinc_appSpace, rinc_APP_SPACE, name, rinc_put)) return;
  rinc_appStart(&rinc_vm, rinc_appSpace, rinc_APP_SPACE, name);
}

/* the firmware's own console (rinc_Repl, as the desktop's terminal has): when the card has no home or
   no console app, or on Ctrl-B over serial. It runs Rio, and it puts files on the card (put: how
   tools/install.py fills it). On the screen and over serial, typed at from either. It and its rio
   session live in the app space, since no app runs meanwhile */
#define rinc_FW_MEM (128 << 10)
static void rinc_fwPut(const char *s, int n) { rinc_put(s, n); rinc_consolePut(s, n); }
static void rinc_fwBegin(const char *why) {
  rinc_drawing = 0; /* (a frame held, as an app left: not kept back) */
  uint32_t k = (sizeof(rinc_Repl) + 15) & ~15u;
  if (!rinc_fw && rinc_vm.ready) rinc_appLeave(&rinc_vm); /* (the app running gives way as to any other: its leaving*, keeping what's not kept yet) */
  rinc_game = 0; rinc_showLog = 1;
  rinc_themeLoad();
  rinc_consoleClear(rinc_themeColor(0));
  rinc_fw = (rinc_Repl *)(void *)rinc_appSpace;
  rinc_fwPut(why, (int)strlen(why));
  if (rinc_start(&rinc_vm, rinc_appSpace + k, rinc_FW_MEM, rinc_fwPut) ||
      rinc_replBegin(rinc_fw, &rinc_vm, rinc_appSpace + k + rinc_FW_MEM, rinc_APP_SPACE - k - rinc_FW_MEM)) {
    const char *e = rio_error(&rinc_vm);
    rinc_fwPut(e, (int)strlen(e));
    rinc_fw = 0;
    return;
  }
  rinc_fw->put = rinc_fwPut;
}

/* typing, from the USB keyboard and the serial port, for pc.key() (or the firmware's console, while
   it's on); over serial (a developer's tools, such as send.py; not the keyboard's), Ctrl-C opens the
   console app, in place of whatever's running: 1; and Ctrl-B the firmware's own console: 2 */
static int rinc_type(void) {
  int c;
  if (rinc_fw) {
    while ((c = rinc_keyboardChar()) >= 0) if (!rinc_systemHeld()) rinc_replChar(rinc_fw, c);
    while (rinc_fw && (c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
      if (c == 2) return 2; /* (a fresh one) */
      if (c == 3 && (rinc_readApp("console", 0, 0) != -1 || rinc_bundled("console"))) return 1;
      rinc_replChar(rinc_fw, c);
    }
    if (rinc_fw && rinc_fw->run) rinc_replStop(rinc_fw, "(run is for the desktop's terminal: here, apps run from home)");
    return 0;
  }
  while (rinc_textRoom() > 8 && (c = rinc_keyboardChar()) >= 0) {
    if (rinc_systemHeld()) continue; /* (a combination with the system key: not the app's typing) */
    if (c == 27) { /* (Esc itself, or the start of an editing key's escape: ESC [ ...) */
      int d = rinc_keyboardChar();
      if (d == '[') { rinc_textPush(27); rinc_textPush('['); continue; }
      rinc_textEsc();
      c = d;
      if (c < 0) continue;
    }
    rinc_textPush(c);
  }
  while (rinc_textRoom() > 8 && (c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
    if (c == 3) return 1;
    if (c == 2) return 2;
    rinc_textPush(c);
  }
  return 0;
}

/* a frame, at each vertical blank, right after the screen was copied for showing */
static void rinc_frameNow(void) {
  static uint32_t last; static int wasConnected; int stop = 0, connected;
  rinc_stickIdle(); /* (the thumb drive's cache flushed, once it's been quiet a moment: sd.c) */
  while (rinc_frames == last) { rinc_keyboardPoll(); stop |= rinc_type(); } /* (the USB host runs all the while) */
  last = rinc_frames;
  rinc_volumeKeep(); /* (the volume keys' level, kept a second after it last changed) */
  stop |= rinc_type();
  if ((connected = stdio_usb_connected()) && !wasConnected) printf("%s", rinc_keyboardEvents()); /* (a terminal arrived: what's plugged in) */
  wasConnected = connected;
  rinc_padRead();
  if (stop & 2) { rinc_fwBegin("Rinc's own console (Ctrl-B).\r\n\r\n"); rinc_launch = 0; return; }
  if (stop & 1) { strcpy(rinc_launchName, "console"); rinc_launch = 1; }
  if (rinc_systemKeys()) rinc_launch = 1; /* (the one key no app gets: to rinc_launchName) */
  if (rinc_launch) { rinc_launch = 0; rinc_open(rinc_launchName); return; }
  if (!rinc_game) return;
  rinc_keysHeldFromHid();
  rinc_buttons = rinc_padButtons | (uint16_t)(rinc_DOWN(HID_KEY_ARROW_LEFT) * rinc_Button_left | rinc_DOWN(HID_KEY_ARROW_RIGHT) * rinc_Button_right |
    rinc_DOWN(HID_KEY_ARROW_UP) * rinc_Button_up | rinc_DOWN(HID_KEY_ARROW_DOWN) * rinc_Button_down |
    (rinc_lettersAsButtons() ? rinc_DOWN(HID_KEY_V) * rinc_Button_a | rinc_DOWN(HID_KEY_C) * rinc_Button_b | rinc_DOWN(HID_KEY_X) * rinc_Button_x |
                               rinc_DOWN(HID_KEY_Z) * rinc_Button_y : 0)); /* (a game's: a pointer app's keyboard types) */
  if (rinc_systemHeld()) { rinc_buttons = 0; memset(rinc_playerButtons, 0, sizeof rinc_playerButtons); } /* (a system combination: not the app's) */
  { uint32_t copies = rinc_shownCopies;
    rinc_drawing = 1; /* (until it's done, the screen shown stays the last whole frame) */
    rinc_gameFrame(&rinc_vm); /* (an error goes on the screen) */
    rinc_drawing = rinc_frameHeld; /* (a held frame: not copied for showing, the last whole one staying, till the next is done) */
    /* a frame longer than the display's (a copy onto a thumb drive, say), with none shown since it began:
       this one shown before the next begins (at most a 60th of a second), else frames back to back would
       leave the screen as it was, the display only ever finding one under way */
    if (!rinc_frameHeld) rinc_waitShown(copies, rinc_keyboardPoll);
  }
  if (rinc_launch) { rinc_launch = 0; rinc_open(rinc_launchName); } /* (pc.launch: after the frame) */
}

static double rinc_now(void) { return (double)time_us_64() / 1e6; }

/* compiling on a stack of its own (pc.checkRio's: the compiler, the SD card's reader under it, from inside
   an app's call), as the 4 KB main stack, in scratch Y, isn't enough from there; and with MSPLIM moved to its bottom,
   since the core faults on a stack pointer below MSPLIM. Interrupts that come meanwhile use it too */
static _Alignas(8) uint8_t rinc_bigStack[6 << 10]; /* (a check of the editor itself takes ~2.2 KB) */
extern int rinc_bigStackMost, rinc_bigStackSize;
static void rinc_onStack(void (*fn)(void *), void *arg) {
  uint32_t top = (uint32_t)(uintptr_t)(rinc_bigStack + sizeof rinc_bigStack), bottom = (uint32_t)(uintptr_t)rinc_bigStack;
  size_t i;
  memset(rinc_bigStack, 0xA5, sizeof rinc_bigStack); /* (to see how much of it's used: the most, kept) */
  __asm volatile(
    "mrs r4, msplim\n"
    "mov r5, sp\n"
    "msr msplim, %[bottom]\n"
    "mov sp, %[top]\n"
    "mov r0, %[arg]\n"
    "blx %[fn]\n"
    "mov sp, r5\n"
    "msr msplim, r4\n"
    :
    : [fn] "r"(fn), [arg] "r"(arg), [top] "r"(top), [bottom] "r"(bottom)
    : "r0", "r1", "r2", "r3", "r4", "r5", "r12", "lr", "memory", "cc");
  for (i = 0; i < sizeof rinc_bigStack && rinc_bigStack[i] == 0xA5; i++) {}
  if ((int)(sizeof rinc_bigStack - i) > rinc_bigStackMost) rinc_bigStackMost = (int)(sizeof rinc_bigStack - i);
  rinc_bigStackSize = (int)sizeof rinc_bigStack;
}

/* a crash (a fault: a bad address, an instruction that can't be, an unaligned access): where, kept in RAM a
   reboot leaves as it is, then the board started again (the watchdog's reboot: no one need reset it), and
   at the start, said (on the screen, over serial), once. tools: arm-none-eabi-addr2line -e build-rio/rinc.elf
   <pc> says which line */
typedef struct { uint32_t magic, pc, lr, cfsr, hfsr, mmfar, bfar, sp; } rinc_Crash;
static rinc_Crash __uninitialized_ram(rinc_crash);
#define rinc_CRASHED 0x52494e43u
void rinc_crashSave(uint32_t *frame) {
  rinc_crash.pc = frame[6]; rinc_crash.lr = frame[5]; rinc_crash.sp = (uint32_t)(uintptr_t)frame;
  rinc_crash.cfsr = *(volatile uint32_t *)0xE000ED28; rinc_crash.hfsr = *(volatile uint32_t *)0xE000ED2C;
  rinc_crash.mmfar = *(volatile uint32_t *)0xE000ED34; rinc_crash.bfar = *(volatile uint32_t *)0xE000ED38;
  rinc_crash.magic = rinc_CRASHED;
  watchdog_reboot(0, 0, 0);
  for (;;) {}
}
void __attribute__((naked)) isr_hardfault(void) { /* (the frame the fault pushed: on the stack it was on) */
  __asm volatile("tst lr, #4\n ite eq\n mrseq r0, msp\n mrsne r0, psp\n b rinc_crashSave\n");
}
extern char rinc_crashText[200];
static void rinc_crashSay(void) {
  char *said = rinc_crashText; /* (kept: the firmware console's frame says it again) */
  if (rinc_crash.magic != rinc_CRASHED) return;
  rinc_crash.magic = 0;
  snprintf(said, sizeof rinc_crashText, "Rinc stopped last time: a fault at %08lx (from %08lx; cfsr %08lx, hfsr %08lx, address %08lx %08lx, stack %08lx), and started again\r\n\r\n",
           (unsigned long)rinc_crash.pc, (unsigned long)rinc_crash.lr, (unsigned long)rinc_crash.cfsr, (unsigned long)rinc_crash.hfsr,
           (unsigned long)rinc_crash.mmfar, (unsigned long)rinc_crash.bfar, (unsigned long)rinc_crash.sp);
  rinc_consolePut(said, (int)strlen(said));
  printf("%s", said);
}

int main(void) {
  set_sys_clock_khz(252000, true); /* 10x the 25.2 MHz pixel clock of 640x480 DVI; fine at the default core voltage */
  rinc_keyboardSetup();
  stdio_init_all();
  setvbuf(stdout, 0, _IONBF, 0); /* (so no buffer from the heap: the SDK's heap is its least, 256 bytes) */
  rinc_time = rinc_now;
  rinc_onBigStack = rinc_onStack;
  rinc_inputPoll = rinc_keyboardPoll; /* (the USB host, during long work: a key stops Edit's check, and isn't lost) */
  rinc_consoleClear(rinc_themeColor(0)); /* (the theme's defaults: the card isn't read yet) */
  rinc_consolePut("Rinc\r\n\r\n", 8);
  rinc_crashSay();
  rinc_audioSetup();
  rinc_videoStart(); /* (core 1: video, then sound) */
  rinc_keyboardStart();
  rinc_sdSetup();
  rinc_volumeRead(); /* (as it was last: the volume keys' level, kept) */
#ifndef RINC_NO_JIT /* (a build without the JIT, to time the bytecode itself: -DRINC_NO_JIT) */
  rinc_nativeSetup = rinc_jitApp;
#else
  rinc_nativeSetup = 0;
#endif
  rinc_cacheTrust = 1; /* (the card changes only through Rinc while it runs: a remount drops what's checked) */
  rinc_bundleRead(rinc_firmwareBundle, rinc_firmwareBundleSize); /* (none, by default: the apps are on the card; a bundled one gives way to the card's) */
  rinc_open("home"); /* (the board starts at home) */
  for (;;) rinc_frameNow();
}
