/* TinyUSB's host side, as much as src/rp2350/keyboard.c uses, for tests/boardkeys.c to run it on the desktop:
   every interface a keyboard's, nothing sent anywhere */
#ifndef rinc_TEST_TUSB_H
#define rinc_TEST_TUSB_H
#include <stdint.h>
#include <stdbool.h>
typedef struct { uint8_t modifier, reserved, keycode[6]; } hid_keyboard_report_t;
typedef struct { uint8_t report_id, usage; uint16_t usage_page; } tuh_hid_report_info_t;
#define CFG_TUH_DEVICE_MAX 4
#define CFG_TUH_HID 4
#define BOARD_TUH_RHPORT 1
#define TUH_CFGID_RPI_PIO_USB_CONFIGURATION 100
enum { KEYBOARD_MODIFIER_LEFTCTRL = 1, KEYBOARD_MODIFIER_LEFTSHIFT = 2, KEYBOARD_MODIFIER_LEFTALT = 4, KEYBOARD_MODIFIER_LEFTGUI = 8,
       KEYBOARD_MODIFIER_RIGHTCTRL = 16, KEYBOARD_MODIFIER_RIGHTSHIFT = 32, KEYBOARD_MODIFIER_RIGHTALT = 64, KEYBOARD_MODIFIER_RIGHTGUI = 128 };
enum { KEYBOARD_LED_CAPSLOCK = 2, HID_REPORT_TYPE_OUTPUT = 2, HID_PROTOCOL_REPORT = 1 };
enum { HID_ITF_PROTOCOL_NONE, HID_ITF_PROTOCOL_KEYBOARD, HID_ITF_PROTOCOL_MOUSE };
enum { HID_USAGE_PAGE_CONSUMER = 0x0C, HID_USAGE_CONSUMER_CONTROL = 1, HID_USAGE_CONSUMER_MUTE = 0xE2,
       HID_USAGE_CONSUMER_VOLUME_INCREMENT = 0xE9, HID_USAGE_CONSUMER_VOLUME_DECREMENT = 0xEA };
enum { HID_KEY_A = 0x04, HID_KEY_C = 0x06, HID_KEY_H = 0x0B, HID_KEY_I = 0x0C, HID_KEY_M = 0x10, HID_KEY_V = 0x19, HID_KEY_X = 0x1B,
       HID_KEY_Z = 0x1D, HID_KEY_ENTER = 0x28, HID_KEY_ESCAPE = 0x29, HID_KEY_BACKSPACE = 0x2A, HID_KEY_TAB = 0x2B, HID_KEY_CAPS_LOCK = 0x39,
       HID_KEY_F1 = 0x3A, HID_KEY_F12 = 0x45, HID_KEY_PRINT_SCREEN = 0x46, HID_KEY_HOME = 0x4A, HID_KEY_PAGE_UP = 0x4B,
       HID_KEY_DELETE = 0x4C, HID_KEY_END = 0x4D, HID_KEY_PAGE_DOWN = 0x4E, HID_KEY_ARROW_RIGHT = 0x4F, HID_KEY_ARROW_LEFT = 0x50,
       HID_KEY_ARROW_DOWN = 0x51, HID_KEY_ARROW_UP = 0x52, HID_KEY_KEYPAD_ENTER = 0x58 };
/* (the letters and Tab: all the test types) */
#define HID_KEYCODE_TO_ASCII [4] = {'a', 'A'}, {'b', 'B'}, {'c', 'C'}, {'d', 'D'}, [0x28] = {'\r', '\r'}, {27, 27}, {8, 8}, {9, 9}, {' ', ' '}
static inline bool tuh_hid_set_report(uint8_t dev, uint8_t instance, uint8_t id, uint8_t type, void *r, uint16_t len) {
  (void)dev; (void)instance; (void)id; (void)type; (void)r; (void)len; return true;
}
static inline uint8_t tuh_hid_interface_protocol(uint8_t dev, uint8_t instance) { (void)dev; (void)instance; return HID_ITF_PROTOCOL_KEYBOARD; }
static inline uint8_t tuh_hid_get_protocol(uint8_t dev, uint8_t instance) { (void)dev; (void)instance; return 0; }
static inline bool tuh_hid_set_protocol(uint8_t dev, uint8_t instance, uint8_t p) { (void)dev; (void)instance; (void)p; return false; }
static inline bool tuh_hid_receive_report(uint8_t dev, uint8_t instance) { (void)dev; (void)instance; return true; }
static inline uint8_t tuh_hid_parse_report_descriptor(tuh_hid_report_info_t *info, uint8_t n, const uint8_t *d, uint16_t len) {
  (void)info; (void)n; (void)d; (void)len; return 0;
}
static inline bool tuh_vid_pid_get(uint8_t dev, uint16_t *vid, uint16_t *pid) { (void)dev; *vid = *pid = 0; return true; }
static inline bool tuh_configure(uint8_t port, uint32_t id, const void *cfg) { (void)port; (void)id; (void)cfg; return true; }
static inline bool tuh_inited(void) { return true; }
static inline bool tuh_init(uint8_t port) { (void)port; return true; }
static inline void tuh_task(void) {}
#endif
