/* USB keyboards on the Fruit Jam's USB-A ports: TinyUSB's host stack over PIO-USB (D+ on GPIO 1, D- on
   GPIO 2, port power switched by GPIO 11), boot-protocol reports. Keys become characters for the REPL
   (with repeat when held), and the set of keys held down is kept for games. A keyboard's volume knob
   or keys (HID consumer control: volume up, down, mute, sent as 16-bit usages, the usual way) set the
   system volume. */
#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "pio_usb.h"
#include "tusb.h"
#include "keyboard.h"
#include "gamepad.h"
#include "rinc.h"

#define rinc_REPEAT_DELAY_US 500000
#define rinc_REPEAT_EVERY_US 40000

static const uint8_t rinc_ascii[128][2] = {HID_KEYCODE_TO_ASCII};
static void rinc_note(const char *fmt, unsigned a, unsigned b, unsigned c);
static char rinc_queue[64];
static volatile unsigned rinc_qhead, rinc_qtail;
static hid_keyboard_report_t rinc_last;
static uint8_t rinc_repeatKey, rinc_repeatMods; static uint64_t rinc_repeatAt;
static uint8_t rinc_capsLock, rinc_leds; /* (Caps Lock: on or off, a press each; leds: its light, sent to each keyboard) */
uint8_t rinc_keysDown[32]; /* bit k: HID usage k is held */

static void rinc_push(int c) {
  unsigned next = (rinc_qhead + 1) % sizeof rinc_queue;
  if (next != rinc_qtail) { rinc_queue[rinc_qhead] = (char)c; rinc_qhead = next; }
}
/* editing keys, as xterm sends them, with the modifiers held (m: 1 + 1 Shift, 2 Alt, 4 Ctrl): ESC [ and a
   letter (arrows, Home, End: ESC [ 1 ; m C with modifiers), or n ~ (Delete, Page Up and Down: n ; m ~).
   And the keys a terminal sends no differently with modifiers: Shift+Tab as ESC [ Z, and Tab, Enter,
   Backspace and Ctrl+letter with other modifiers, and any other character with Ctrl or Alt (as Shift
   types it: Ctrl+Shift+= is + with Ctrl), as ESC [ 27 ; m ; key ~ */
static int rinc_editing(uint8_t key, uint8_t mods) {
  int shift = (mods & (KEYBOARD_MODIFIER_LEFTSHIFT | KEYBOARD_MODIFIER_RIGHTSHIFT)) != 0;
  int ctrl = (mods & (KEYBOARD_MODIFIER_LEFTCTRL | KEYBOARD_MODIFIER_RIGHTCTRL)) != 0;
  int alt = (mods & (KEYBOARD_MODIFIER_LEFTALT | KEYBOARD_MODIFIER_RIGHTALT)) != 0;
  int m = 1 + shift + 2 * alt + 4 * ctrl, n = 0, k = 0;
  char letter = key == HID_KEY_ARROW_UP ? 'A' : key == HID_KEY_ARROW_DOWN ? 'B' : key == HID_KEY_ARROW_RIGHT ? 'C' :
    key == HID_KEY_ARROW_LEFT ? 'D' : key == HID_KEY_HOME ? 'H' : key == HID_KEY_END ? 'F' : 0;
  char seq[24];
  if (key >= HID_KEY_F1 && key <= HID_KEY_F12) { static const uint8_t fn[12] = {11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 23, 24}; n = fn[key - HID_KEY_F1]; } /* (n ~, as a console sends them) */
  else if (key == HID_KEY_PRINT_SCREEN) { rinc_push(27); for (k = 0; "[57361u"[k]; k++) rinc_push("[57361u"[k]); return 1; } /* (as kitty's keyboard protocol sends it: the screen saved) */
  else if (key == HID_KEY_DELETE) n = 3;
  else if (key == HID_KEY_PAGE_UP) n = 5;
  else if (key == HID_KEY_PAGE_DOWN) n = 6;
  else if (key == HID_KEY_TAB && shift && !ctrl && !alt) letter = 'Z';
  else if (key == HID_KEY_TAB && (ctrl || alt)) k = 9;
  else if ((key == HID_KEY_ENTER || key == HID_KEY_KEYPAD_ENTER) && (ctrl || alt)) k = 13;
  else if (key == HID_KEY_BACKSPACE && (ctrl || alt)) k = 8;
  else if (key >= HID_KEY_A && key <= HID_KEY_Z && ((ctrl && (shift || alt || key == HID_KEY_H || key == HID_KEY_I || key == HID_KEY_M)) || (alt && !ctrl)))
    k = 'a' + key - HID_KEY_A; /* (and Ctrl+H, I and M alone: a byte would be Backspace, Tab and Enter; and Alt with a letter) */
  else if ((ctrl || alt) && !(key >= HID_KEY_A && key <= HID_KEY_Z) && key < 128 && rinc_ascii[key][0] >= 32 && rinc_ascii[key][0] < 127)
    k = rinc_ascii[key][shift]; /* (a digit, a mark, Space, the keypad's: as Shift types it) */
  if (letter == 'Z') snprintf(seq, sizeof seq, "[Z");
  else if (letter && m > 1) snprintf(seq, sizeof seq, "[1;%d%c", m, letter);
  else if (letter) snprintf(seq, sizeof seq, "[%c", letter);
  else if (n) snprintf(seq, sizeof seq, m > 1 ? "[%d;%d~" : "[%d~", n, m);
  else if (k) snprintf(seq, sizeof seq, "[27;%d;%d~", m, k);
  else return 0;
  rinc_push(27);
  for (k = 0; seq[k]; k++) rinc_push(seq[k]);
  return 1;
}
/* a key press as a character: ASCII, Enter as \r, Backspace as 8, Ctrl+letter as its control code */
static int rinc_character(uint8_t key, uint8_t mods) {
  int shift = mods & (KEYBOARD_MODIFIER_LEFTSHIFT | KEYBOARD_MODIFIER_RIGHTSHIFT), c;
  if (key == HID_KEY_ENTER || key == HID_KEY_KEYPAD_ENTER) return '\r';
  if (key == HID_KEY_BACKSPACE) return 8;
  if (key >= 128) return -1;
  c = rinc_ascii[key][rinc_hidShifted(key, shift != 0, rinc_capsLock)];
  if (!c) return -1;
  if (mods & (KEYBOARD_MODIFIER_LEFTCTRL | KEYBOARD_MODIFIER_RIGHTCTRL)) {
    if (c >= 'a' && c <= 'z') return c - 'a' + 1;
    if (c >= 'A' && c <= 'Z') return c - 'A' + 1;
  }
  return c == '\n' ? '\r' : c;
}

/* a keyboard's Caps Lock light, as rinc_capsLock is (sent when it changes, and to a keyboard plugged in) */
static void rinc_capsLight(uint8_t dev, uint8_t instance) {
  rinc_leds = rinc_capsLock ? KEYBOARD_LED_CAPSLOCK : 0;
  tuh_hid_set_report(dev, instance, 0, HID_REPORT_TYPE_OUTPUT, &rinc_leds, 1);
}
static void rinc_report(uint8_t dev, uint8_t instance, const hid_keyboard_report_t *r) {
  int i, j;
  if (r->keycode[0] == 1) return; /* (a rollover's report, every key 1, ErrorRollOver: too many down to say which; what's held stays) */
  if (memcmp(r, &rinc_last, sizeof *r)) rinc_inputCount++; /* (a key pressed or let go: rinc_inputPoll's) */
  memset(rinc_keysDown, 0, sizeof rinc_keysDown);
  rinc_keysDown[0xE0 >> 3] = r->modifier; /* (the modifiers, Ctrl Shift Alt and GUI left then right, are keys 0xE0-0xE7: a byte of their own) */
  for (i = 0; i < 6; i++) {
    uint8_t k = r->keycode[i], was = 0;
    if (!k) continue;
    rinc_keysDown[k >> 3] |= (uint8_t)(1u << (k & 7));
    for (j = 0; j < 6; j++) if (rinc_last.keycode[j] == k) was = 1;
    if (!was && k == HID_KEY_CAPS_LOCK) { rinc_capsLock = !rinc_capsLock; rinc_capsLight(dev, instance); continue; }
    if (!was) { /* newly pressed: type it, and repeat it if held; a button's, stamped as it came (pc.pressTime) */
      int c, letters = rinc_lettersAsButtons();
      int b = k == HID_KEY_ARROW_LEFT ? 0 : k == HID_KEY_ARROW_RIGHT ? 1 : k == HID_KEY_ARROW_UP ? 2 : k == HID_KEY_ARROW_DOWN ? 3 :
              !letters ? -1 : k == HID_KEY_V ? 4 : k == HID_KEY_C ? 5 : k == HID_KEY_X ? 6 : k == HID_KEY_Z ? 7 : -1;
      if (k == HID_KEY_TAB && (r->modifier & (KEYBOARD_MODIFIER_LEFTALT | KEYBOARD_MODIFIER_RIGHTALT)) &&
          !(r->modifier & (KEYBOARD_MODIFIER_LEFTCTRL | KEYBOARD_MODIFIER_RIGHTCTRL))) continue; /* (Alt+Tab: the system's, switching apps) */
      if (r->modifier & (KEYBOARD_MODIFIER_LEFTGUI | KEYBOARD_MODIFIER_RIGHTGUI)) continue; /* (with the system key: the system's,
        not typed: it's seen a frame later, so a key typed now got to the app first, Sys+Tab a Tab in Edit) */
      c = rinc_editing(k, r->modifier) ? -1 : rinc_character(k, r->modifier); /* (after those: an editing key queues its sequence as it's read) */
      if (b >= 0) rinc_pressAt(b, 0, (double)time_us_64() / 1e6);
      if (c >= 0) rinc_push(c);
      rinc_repeatKey = k; rinc_repeatMods = r->modifier; rinc_repeatAt = time_us_64() + rinc_REPEAT_DELAY_US;
    }
  }
  for (i = 0; i < 6 && rinc_repeatKey; i++) if (r->keycode[i] == rinc_repeatKey) break;
  if (i == 6) rinc_repeatKey = 0; /* let go */
  rinc_last = *r;
}

/* consumer control (volume) reports: for each device's HID interface, its report id + 1 (1: the
   reports have no id), or 0 for none; and which of up, down, mute were held last time */
#define rinc_NDEV (CFG_TUH_DEVICE_MAX + 2)
static uint8_t rinc_consumer[rinc_NDEV][CFG_TUH_HID], rinc_held[rinc_NDEV][CFG_TUH_HID];
static void rinc_consumerReport(uint8_t dev, uint8_t instance, const uint8_t *r, uint16_t len) {
  int id = rinc_consumer[dev][instance] - 1, now = 0, i;
  if (id > 0) { if (!len || r[0] != id) return; r++; len--; }
  for (i = 0; i + 1 < len; i += 2) { /* (16-bit usages, pressed) */
    int u = r[i] | r[i + 1] << 8;
    now |= u == HID_USAGE_CONSUMER_VOLUME_INCREMENT ? 1 : u == HID_USAGE_CONSUMER_VOLUME_DECREMENT ? 2 : u == HID_USAGE_CONSUMER_MUTE ? 4 : 0;
  }
  i = now & ~rinc_held[dev][instance]; /* newly pressed */
  if (i & 1) rinc_audioVolume(1);
  if (i & 2) rinc_audioVolume(-1);
  if (i & 4) rinc_audioVolume(0);
  rinc_held[dev][instance] = (uint8_t)now;
}

/* the mouse with full reports (rinc_hidMouseLayout's): the last plugged in that has a wheel; dev 0: none */
static rinc_MouseLayout rinc_mouse; static uint8_t rinc_mouseDev, rinc_mouseInstance;
static void rinc_mouseLayout(uint8_t dev, uint8_t instance, uint8_t const *d, uint16_t len) {
  rinc_MouseLayout m;
  if (rinc_hidMouseLayout(d, len, &m)) { rinc_mouse = m; rinc_mouseDev = dev; rinc_mouseInstance = instance; }
  else if (rinc_mouseDev == dev && rinc_mouseInstance == instance) rinc_mouseDev = 0;
}
static int rinc_fullMouse(uint8_t dev, uint8_t instance) { return dev && rinc_mouseDev == dev && rinc_mouseInstance == instance; }
/* a mouse interface that carries a keyboard's volume keys (rinc_consumer's): not a mouse */
static int rinc_volumeKeys(uint8_t dev, uint8_t instance) { return dev < rinc_NDEV && instance < CFG_TUH_HID && rinc_consumer[dev][instance]; }
void tuh_hid_mount_cb(uint8_t dev, uint8_t instance, uint8_t const *desc, uint16_t len) {
  tuh_hid_report_info_t info[8]; uint8_t p = tuh_hid_interface_protocol(dev, instance), n, k;
  rinc_note("[usb] device %u: hid %u, protocol %u (1 keyboard, 2 mouse)\r\n", dev, instance, p);
  if (dev < rinc_NDEV && instance < CFG_TUH_HID) {
    rinc_consumer[dev][instance] = rinc_held[dev][instance] = 0;
    n = tuh_hid_parse_report_descriptor(info, 8, desc, len);
    for (k = 0; k < n; k++)
      if (info[k].usage_page == HID_USAGE_PAGE_CONSUMER && info[k].usage == HID_USAGE_CONSUMER_CONTROL) {
        rinc_consumer[dev][instance] = (uint8_t)(info[k].report_id + 1);
        rinc_note("[usb] device %u: hid %u has volume keys\r\n", dev, instance, 0);
      }
  }
  /* (a mouse interface that carries the volume keys too has been set to the boot protocol, which has
     only the mouse: once the whole device is set up, it goes back to full reports; see
     tuh_mount_cb) */
  if (p == HID_ITF_PROTOCOL_KEYBOARD && rinc_capsLock) rinc_capsLight(dev, instance); /* (Caps Lock's on: its light too) */
  if (p == HID_ITF_PROTOCOL_NONE) { /* (a gamepad or joystick: a player's controller) */
    uint16_t vid = 0, pid = 0;
    tuh_vid_pid_get(dev, &vid, &pid);
    if (rinc_hidPadMount(dev, instance, desc, len, vid, pid)) { tuh_hid_receive_report(dev, instance); return; }
  }
  if (p == HID_ITF_PROTOCOL_MOUSE && !rinc_volumeKeys(dev, instance)) {
    rinc_mouseLayout(dev, instance, desc, len);
    if (rinc_fullMouse(dev, instance)) return; /* (its full reports asked for once the device is set up: rinc_fullReports) */
  }
  if (p == HID_ITF_PROTOCOL_KEYBOARD || p == HID_ITF_PROTOCOL_MOUSE && !rinc_volumeKeys(dev, instance) ||
      (dev < rinc_NDEV && instance < CFG_TUH_HID && rinc_consumer[dev][instance] && p != HID_ITF_PROTOCOL_MOUSE))
    tuh_hid_receive_report(dev, instance);
}
/* the next of a device's interfaces that needs full reports, its volume keys' or a wheel mouse's (one request at a time) */
static void rinc_fullReports(uint8_t dev, uint8_t from) {
  uint8_t i;
  for (i = from; dev < rinc_NDEV && i < CFG_TUH_HID; i++)
    if ((rinc_consumer[dev][i] || rinc_fullMouse(dev, i)) && tuh_hid_interface_protocol(dev, i) == HID_ITF_PROTOCOL_MOUSE) {
      if (tuh_hid_set_protocol(dev, i, HID_PROTOCOL_REPORT)) return;
      tuh_hid_receive_report(dev, i);
    }
}
void tuh_hid_set_protocol_complete_cb(uint8_t dev, uint8_t instance, uint8_t protocol) {
  (void)protocol; tuh_hid_receive_report(dev, instance); rinc_fullReports(dev, (uint8_t)(instance + 1));
}
void tuh_hid_umount_cb(uint8_t dev, uint8_t instance) {
  if (tuh_hid_interface_protocol(dev, instance) == HID_ITF_PROTOCOL_MOUSE && !rinc_volumeKeys(dev, instance)) { rinc_mouseButtons(0); rinc_mouseGone(); } /* (a mouse unplugged: nothing held, the pointer hidden) */
  if (dev < rinc_NDEV && instance < CFG_TUH_HID) rinc_consumer[dev][instance] = rinc_held[dev][instance] = 0;
  rinc_hidPadGone(dev, instance);
  rinc_repeatKey = 0; memset(rinc_keysDown, 0, sizeof rinc_keysDown);
}
/* a mouse's report, in the boot protocol (TinyUSB's for a mouse): its buttons (1 primary, 2 secondary, 4
   middle, as rinc_mouseButtons takes them), how far it moved (counts, -127 to 127 each), and its wheel
   when a fourth byte's sent (as most do, though the boot protocol hasn't one): + up, as rinc_mouseWheel */
static void rinc_mouseReport(uint8_t dev, uint8_t instance, uint8_t const *r, uint16_t len) {
  float dx, dy, fast; int buttons, wheel = 0;
  int full = rinc_fullMouse(dev, instance) && tuh_hid_get_protocol(dev, instance) == HID_PROTOCOL_REPORT;
  if (len < 3 || (full && rinc_mouse.id && r[0] != rinc_mouse.id)) return; /* (another report of its: not the mouse's) */
  if (!rinc_held[dev][instance]) { /* (its first report: what it sends, for the log) */
    rinc_note("[usb] device %u: mouse, %u bytes a report, full %u\r\n", dev, len, (unsigned)full); /* (full 1: its own layout, its wheel too) */
    rinc_held[dev][instance] = 0x80;
  }
  if (full) {
    dx = (float)rinc_hidField(r, len, rinc_mouse.xAt, rinc_mouse.xSize); dy = (float)rinc_hidField(r, len, rinc_mouse.yAt, rinc_mouse.ySize);
    wheel = rinc_hidField(r, len, rinc_mouse.wheelAt, rinc_mouse.wheelSize);
    buttons = rinc_mouse.buttons ? rinc_hidField(r, len, rinc_mouse.buttonAt, rinc_mouse.buttons) & 7 : 0;
  } else { dx = (float)(int8_t)r[1]; dy = (float)(int8_t)r[2]; buttons = r[0] & 7; } /* (the boot protocol's: buttons, X, Y) */
  fast = (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
  fast = 0.35f + 0.025f * (fast < 28 ? fast : 28); /* (a third of a pixel a count, up to one as it's moved faster) */
  if (dx || dy || wheel || buttons != (rinc_held[dev][instance] & 7)) rinc_inputCount++; /* (it did something: rinc_inputPoll's) */
  if (dx || dy) rinc_mouseBy(dx * fast, dy * fast);
  if (buttons != (rinc_held[dev][instance] & 7)) rinc_mouseButtons(buttons);
  rinc_held[dev][instance] = (uint8_t)(0x80 | buttons);
  if (wheel) rinc_mouseWheel(0, (float)wheel); /* (+ up, as both take it) */
}
void tuh_hid_report_received_cb(uint8_t dev, uint8_t instance, uint8_t const *r, uint16_t len) {
  if (rinc_hidPadReport(dev, instance, r, len)) {} /* (a controller's) */
  else if (tuh_hid_interface_protocol(dev, instance) == HID_ITF_PROTOCOL_MOUSE && !rinc_volumeKeys(dev, instance)) {
    if (dev < rinc_NDEV && instance < CFG_TUH_HID) rinc_mouseReport(dev, instance, r, len);
  }
  else if (tuh_hid_interface_protocol(dev, instance) == HID_ITF_PROTOCOL_KEYBOARD && len >= sizeof(hid_keyboard_report_t))
    rinc_report(dev, instance, (const hid_keyboard_report_t *)(const void *)r);
  else if (dev < rinc_NDEV && instance < CFG_TUH_HID && rinc_consumer[dev][instance]) rinc_consumerReport(dev, instance, r, len);
  tuh_hid_receive_report(dev, instance);
}

/* before stdio_init_all: starting the USB serial port starts TinyUSB, host side included */
void rinc_keyboardSetup(void) {
  static pio_usb_configuration_t cfg = PIO_USB_DEFAULT_CONFIG;
  gpio_init(11); gpio_set_dir(11, GPIO_OUT); gpio_put(11, 1); /* power the USB-A ports */
  cfg.pin_dp = 1;
  cfg.tx_ch = 11; /* a DMA channel well past the video's */
  cfg.alarm_pool = alarm_pool_get_default(); /* (its 1 ms timer on the SDK's own pool, made without malloc: its own would calloc, and the board has no heap) */
  tuh_configure(BOARD_TUH_RHPORT, TUH_CFGID_RPI_PIO_USB_CONFIGURATION, &cfg);
}
void rinc_keyboardStart(void) { rinc_padNotes(rinc_note); if (!tuh_inited()) tuh_init(BOARD_TUH_RHPORT); }

/* what's plugged in: kept, since it happens before a serial terminal can be there to see it */
static char rinc_events[640];
static int rinc_nevents;
static void rinc_note(const char *fmt, unsigned a, unsigned b, unsigned c) { /* (the latest kept: when it's full, its older half goes) */
  char line[96];
  int n = snprintf(line, sizeof line, fmt, a, b, c);
  if (n <= 0) return;
  if (n >= (int)sizeof line) n = (int)sizeof line - 1;
  if (rinc_nevents + n >= (int)sizeof rinc_events) {
    int half = rinc_nevents / 2;
    memmove(rinc_events, rinc_events + half, (size_t)(rinc_nevents - half));
    rinc_nevents -= half;
  }
  memcpy(rinc_events + rinc_nevents, line, (size_t)n);
  rinc_nevents += n;
}
const char *rinc_keyboardEvents(void) { rinc_events[rinc_nevents] = 0; return rinc_events; }
void tuh_mount_cb(uint8_t dev) {
  uint16_t vid = 0, pid = 0;
  tuh_vid_pid_get(dev, &vid, &pid);
  rinc_note("[usb] device %u: %04x:%04x\r\n", dev, vid, pid);
  rinc_fullReports(dev, 0);
}
void tuh_umount_cb(uint8_t dev) { rinc_note("[usb] device %u gone\r\n", dev, 0, 0); }

void rinc_keyboardPoll(void) { tuh_task(); rinc_padTask(); }
int rinc_keyboardChar(void) {
  int c;
  rinc_keyboardPoll();
  if (rinc_repeatKey && time_us_64() >= rinc_repeatAt) {
    int r = rinc_editing(rinc_repeatKey, rinc_repeatMods) ? -1 : rinc_character(rinc_repeatKey, rinc_repeatMods);
    if (r >= 0) rinc_push(r);
    rinc_repeatAt = time_us_64() + rinc_REPEAT_EVERY_US;
  }
  if (rinc_qtail == rinc_qhead) return -1;
  c = (unsigned char)rinc_queue[rinc_qtail]; rinc_qtail = (rinc_qtail + 1) % sizeof rinc_queue;
  return c;
}

/* the keys held (rinc_keysDown, HID usages), as pc.keyHeld knows them: each one's key as typed without
   modifiers (US layout, as typing is), and the editing keys by their codes */
void rinc_keysHeldFromHid(void) {
  int u;
  rinc_keyHold(-1, 0);
  for (u = 0; u < 256; u++) {
    int k = 0;
    if (!(rinc_keysDown[u >> 3] >> (u & 7) & 1)) continue;
    if (u == HID_KEY_ENTER || u == HID_KEY_KEYPAD_ENTER) k = 13;
    else if (u == HID_KEY_BACKSPACE) k = 8;
    else if (u == HID_KEY_TAB) k = 9;
    else if (u == HID_KEY_ESCAPE) k = 27;
    else if (u >= HID_KEY_F1 && u <= HID_KEY_F12) k = 140 + u - HID_KEY_F1;
    else if (u == HID_KEY_ARROW_LEFT) k = 128;
    else if (u == HID_KEY_ARROW_RIGHT) k = 129;
    else if (u == HID_KEY_ARROW_UP) k = 130;
    else if (u == HID_KEY_ARROW_DOWN) k = 131;
    else if (u == HID_KEY_HOME) k = 132;
    else if (u == HID_KEY_END) k = 133;
    else if (u == HID_KEY_DELETE) k = 134;
    else if (u == HID_KEY_PAGE_UP) k = 135;
    else if (u == HID_KEY_PAGE_DOWN) k = 136;
    else if (u < 128 && rinc_ascii[u][0] >= 32 && rinc_ascii[u][0] < 127) k = rinc_ascii[u][0];
    if (k) rinc_keyHold(k, 1);
  }
  rinc_keysKnown = 1;
}
