/* The board's USB keyboard (src/rp2350/keyboard.c itself, run on the desktop over tests/usbhost's TinyUSB
   and SDK stand-ins), its boot reports replayed: a key with the system key (Sys) or Alt+Tab is the
   system's, so it isn't typed too (an editing key's sequence once was, Sys+Left a Left in Edit); and a
   rollover's report (every key 1: too many down) is ignored, so the keys held stay held and none is
   typed again after it */
#define _CRT_SECURE_NO_WARNINGS
#include "../src/rp2350/keyboard.c"

/* (the controllers' side, gamepad.c's: none here) */
void rinc_padNotes(void (*note)(const char *fmt, unsigned a, unsigned b, unsigned c)) { (void)note; }
void rinc_padTask(void) {}
int rinc_hidPadMount(uint8_t dev, uint8_t instance, const uint8_t *desc, uint16_t len, uint16_t vid, uint16_t pid) {
  (void)dev; (void)instance; (void)desc; (void)len; (void)vid; (void)pid; return 0;
}
int rinc_hidPadReport(uint8_t dev, uint8_t instance, const uint8_t *r, uint16_t len) { (void)dev; (void)instance; (void)r; (void)len; return 0; }
void rinc_hidPadGone(uint8_t dev, uint8_t instance) { (void)dev; (void)instance; }

#define R(...) do { uint8_t r_[8] = {__VA_ARGS__}; tuh_hid_report_received_cb(1, 0, r_, 8); } while (0) /* (modifiers, 0, keys) */
#define SHIFT 2
#define ALT 4
#define GUI 8
static char out[64];
static const char *typed(void) {
  int n = 0, c;
  while ((c = rinc_keyboardChar()) >= 0 && n < (int)sizeof out - 1) out[n++] = (char)c;
  out[n] = 0;
  return out;
}
static int held(int usage) { return rinc_keysDown[usage >> 3] >> (usage & 7) & 1; }
static int failed;
static void check(int ok, const char *what) { printf("%s%s\n", ok ? "ok   " : "FAIL ", what); failed += !ok; }

int main(void) {
  R(0, 0, HID_KEY_ARROW_LEFT); R(0);
  check(!strcmp(typed(), "\33[D"), "Left: ESC [ D");
  R(GUI); R(GUI, 0, HID_KEY_ARROW_LEFT); R(GUI); R(0);
  check(!strcmp(typed(), ""), "Sys+Left: the system's, not typed");
  R(GUI); R(GUI, 0, HID_KEY_F1); R(GUI); R(0);
  check(!strcmp(typed(), ""), "Sys+F1: not typed");
  R(ALT); R(ALT, 0, HID_KEY_TAB); R(ALT); R(0);
  check(!strcmp(typed(), ""), "Alt+Tab: the system's, not typed");
  R(SHIFT); R(SHIFT, 0, HID_KEY_A);
  check(!strcmp(typed(), "A"), "Shift+A: A");
  R(SHIFT, 0, 1, 1, 1, 1, 1, 1);
  check(held(HID_KEY_A) && held(0xE1) && !held(1), "a rollover: A and Shift still held");
  R(SHIFT, 0, HID_KEY_A, HID_KEY_C);
  check(!strcmp(typed(), "C"), "after it: only C typed, not A again");
  R(0);
  check(!held(HID_KEY_A) && !held(0xE1), "all let go");
  if (!failed) printf("board keys: all came through\n");
  return failed != 0;
}
