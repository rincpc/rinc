/* Xbox controllers on the Fruit Jam's USB-A ports, wired: a TinyUSB host class driver for their two
   protocols, told apart by the interface they offer (so a controller is recognized whatever its maker):
     360 (XInput): class 0xFF, subclass 0x5D, protocol 0x01. 20-byte reports: buttons, triggers, sticks.
     One and Series (GIP): class 0xFF, subclass 0x47, protocol 0xD0. Silent until told to power on;
       then input messages (0x20) with the same things in another layout, and the Xbox button apart (0x07).
   The first controller plugged in is player 1's: its buttons join the keyboard's in rinc_buttons, and
   its sticks and triggers go to rinc_axes. The Xbox button is kept for the system (rinc_padGuide). */
#include <string.h>
#include "pico/time.h"
#include "tusb.h"
#include "host/usbh_pvt.h"
#include "rinc.h"
#include "gamepad.h"

#define rinc_PADS 4
enum { rinc_PadKind_none, rinc_PadKind_x360, rinc_PadKind_xone, rinc_PadKind_hid }; /* (hid: a HID gamepad, keyboard.c's, read below) */
typedef struct {
  uint8_t dev, itf, kind, ep_in, ep_out, seq; uint16_t in_size;
  uint16_t buttons; int16_t axes[6]; uint8_t guide, heard; /* (heard: a report's come, noted once) */
  CFG_TUH_MEM_ALIGN uint8_t in[64], out[64];
} rinc_Pad;
CFG_TUH_MEM_SECTION static rinc_Pad rinc_pads[rinc_PADS];
uint16_t rinc_padButtons; uint8_t rinc_padGuide, rinc_padCount;
static void (*note_fn)(const char *fmt, unsigned a, unsigned b, unsigned c);
void rinc_padNotes(void (*note)(const char *fmt, unsigned a, unsigned b, unsigned c)) { note_fn = note; }
#define rinc_NOTE(f, a, b, c) do { if (note_fn) note_fn(f, a, b, c); } while (0)

static rinc_Pad *rinc_find(uint8_t dev, uint8_t ep) {
  int k;
  for (k = 0; k < rinc_PADS; k++)
    if (rinc_pads[k].kind && rinc_pads[k].kind != rinc_PadKind_hid && rinc_pads[k].dev == dev && (!ep || rinc_pads[k].ep_in == ep || rinc_pads[k].ep_out == ep)) return &rinc_pads[k];
  return 0;
}
static bool rinc_receive(rinc_Pad *p) {
  if (!usbh_edpt_claim(p->dev, p->ep_in)) return false;
  if (!usbh_edpt_xfer(p->dev, p->ep_in, p->in, p->in_size)) { usbh_edpt_release(p->dev, p->ep_in); return false; }
  return true;
}
static bool rinc_send(rinc_Pad *p, const uint8_t *msg, uint16_t len) {
  if (!p->ep_out || !usbh_edpt_claim(p->dev, p->ep_out)) return false;
  memcpy(p->out, msg, len);
  if (!usbh_edpt_xfer(p->dev, p->ep_out, p->out, len)) { usbh_edpt_release(p->dev, p->ep_out); return false; }
  return true;
}
static int16_t rinc_rd16(const uint8_t *b) { return (int16_t)(b[0] | b[1] << 8); }
static int16_t rinc_flip(int16_t v) { return (int16_t)(v == -32768 ? 32767 : -v); } /* (up is + on the controller, - on the screen) */
/* each 360 button bit, then each One one: as Rinc's */
static const uint16_t rinc_x360Map[16] = {rinc_Button_up, rinc_Button_down, rinc_Button_left, rinc_Button_right, rinc_Button_start, rinc_Button_back, rinc_Button_ls, rinc_Button_rs,
  rinc_Button_lb, rinc_Button_rb, 0 /* (Xbox button) */, 0, rinc_Button_a, rinc_Button_b, rinc_Button_x, rinc_Button_y};
static const uint16_t rinc_xoneMap[16] = {0, 0, rinc_Button_start, rinc_Button_back, rinc_Button_a, rinc_Button_b, rinc_Button_x, rinc_Button_y,
  rinc_Button_up, rinc_Button_down, rinc_Button_left, rinc_Button_right, rinc_Button_lb, rinc_Button_rb, rinc_Button_ls, rinc_Button_rs};
static uint16_t rinc_mapped(uint16_t bits, const uint16_t *map) { uint16_t b = 0; int i; for (i = 0; i < 16; i++) if (bits >> i & 1) b |= map[i]; return b; }

static void rinc_input(rinc_Pad *p, const uint8_t *r, uint32_t n) {
  uint16_t was = p->buttons; uint8_t guide = p->guide;
  if (p->heard < 2 && n && r[0] == 0x00 && p->kind == rinc_PadKind_x360) { p->heard = 2; rinc_NOTE("[usb] device %u: buttons heard (%u bytes)\r\n", p->dev, (unsigned)n, 0); }
  if (!p->heard) { p->heard = 1; rinc_NOTE("[usb] device %u: its first report, %u bytes, kind %02x\r\n", p->dev, (unsigned)n, n ? r[0] : 0); }
  if (p->kind == rinc_PadKind_x360 && n >= 14 && r[0] == 0x00) {
    uint16_t bits = (uint16_t)(r[2] | r[3] << 8);
    p->buttons = rinc_mapped(bits, rinc_x360Map); p->guide = bits >> 10 & 1;
    p->axes[4] = (int16_t)(r[4] * 32767 / 255); p->axes[5] = (int16_t)(r[5] * 32767 / 255);
    p->axes[0] = rinc_rd16(r + 6); p->axes[1] = rinc_flip(rinc_rd16(r + 8)); p->axes[2] = rinc_rd16(r + 10); p->axes[3] = rinc_flip(rinc_rd16(r + 12));
  } else if (p->kind == rinc_PadKind_xone && n >= 18 && r[0] == 0x20) {
    p->buttons = rinc_mapped((uint16_t)(r[4] | r[5] << 8), rinc_xoneMap);
    p->axes[4] = (int16_t)((r[6] | r[7] << 8) * 32767 / 1023); p->axes[5] = (int16_t)((r[8] | r[9] << 8) * 32767 / 1023);
    p->axes[0] = rinc_rd16(r + 10); p->axes[1] = rinc_flip(rinc_rd16(r + 12)); p->axes[2] = rinc_rd16(r + 14); p->axes[3] = rinc_flip(rinc_rd16(r + 16));
  } else if (p->kind == rinc_PadKind_xone && n >= 5 && r[0] == 0x07) {
    p->guide = r[4] & 1;
    if (r[1] & 0x10) { const uint8_t ack[] = {0x01, 0x20, r[2], 0x09, 0x00, 0x07, 0x20, 0x02, 0, 0, 0, 0, 0}; rinc_send(p, ack, sizeof ack); }
  }
  rinc_pressesAt(was, p->buttons, (int)(p - rinc_pads), (double)time_us_64() / 1e6); /* (each newly pressed, as the report came: pc.pressTime, its slot's player's) */
  if (was != p->buttons || guide != p->guide) rinc_inputCount++; /* (a button pressed or let go: rinc_inputPoll's; not the sticks, which wander) */
}

/* ---------------------------------------------------------------- HID gamepads
   Any other controller (a SNES pad, most cheap ones): a HID gamepad or joystick, its report read as its
   report descriptor says. Its buttons by number (HID's button page), its X and Y (and Z and Rz: a second
   stick) and a hat switch, if it has one. With no hat, X and Y are the d-pad (as a SNES pad's), and the
   left stick too. Its button numbers as Rinc's: by a table for the controllers known (0079:0011, the
   usual USB SNES pad), else the most usual order: each as its letter says */
typedef struct { uint16_t at; uint8_t size, id; int32_t min, max; } rinc_HidField; /* (signed if min is below 0; id: its report's, + 16 for an up-down axis) */
#define rinc_HID_AXES 6 /* (f[0] to f[5]: the axes, in the order they come; f[6] the hat) */
#define rinc_HID_HAT 6
#define rinc_HID_FIELDS 7
#define rinc_HID_BUTTONS 16
typedef struct {
  uint8_t dev, instance, ids, rested, still; const uint16_t *map; /* (rested: its first report seen; still: the axes that rested far from the middle, not axes then) */
  uint8_t bId, bCount; uint16_t bAt; /* (the buttons: bCount of them, bits in a row from bAt, button 1 first, in report bId) */
  rinc_HidField f[rinc_HID_FIELDS];
} rinc_HidPad;
/* (kept in its slot's transfer buffers, which only an Xbox controller uses: no RAM of its own) */
typedef char rinc_hidFits[sizeof(rinc_HidPad) <= sizeof rinc_pads[0].in + sizeof rinc_pads[0].out ? 1 : -1];
#define rinc_hid(k) ((rinc_HidPad *)(void *)rinc_pads[k].in)
/* HID button n (1 on) as Rinc's: the usual order (1 to 4 the face buttons, 5 and 6 the shoulders, 9
   Select, 10 Start, 11 and 12 the sticks pressed); 0079:0011's: 1 X, 2 A, 3 B, 4 Y, 5 L, 6 R, each as
   its letter says (a SNES pad's A, on the right, is Rinc's A) */
static const uint16_t rinc_hidUsual[rinc_HID_BUTTONS] = {rinc_Button_x, rinc_Button_a, rinc_Button_b, rinc_Button_y, rinc_Button_lb, rinc_Button_rb, 0, 0,
  rinc_Button_back, rinc_Button_start, rinc_Button_ls, rinc_Button_rs, 0, 0, 0, 0};
static const struct { uint16_t vid, pid; const uint16_t *map; } rinc_hidKnown[] = {{0x0079, 0x0011, rinc_hidUsual}};

/* the descriptor's input fields, as wanted: 1 if it has buttons or X and Y */
static int rinc_hidParse(rinc_HidPad *h, const uint8_t *d, uint16_t len) {
  uint16_t at[16] = {0}, usages[rinc_HID_BUTTONS + 8]; int nu = 0, umin = -1, umax = -1, page = 0, size = 0, count = 0, id = 0, found = 0;
  int32_t lmin = 0, lmax = 0; uint16_t i = 0; int axes = 0;
  memset(h, 0, sizeof *h);
  while (i < len) {
    uint8_t p = d[i], n = p & 3, type = p >> 2 & 3, tag = p >> 4; uint32_t u = 0; int32_t s = 0; int k;
    if (p == 0xFE) { if (i + 1 >= len) break; i = (uint16_t)(i + 3 + d[i + 1]); continue; } /* (a long item: skipped) */
    if (n == 3) n = 4;
    if (i + 1 + n > len) break;
    for (k = 0; k < n; k++) u |= (uint32_t)d[i + 1 + k] << (8 * k);
    s = n == 1 ? (int8_t)u : n == 2 ? (int16_t)u : (int32_t)u;
    i = (uint16_t)(i + 1 + n);
    if (type == 1) { /* global */
      if (tag == 0) page = (int)u;
      else if (tag == 1) lmin = s;
      else if (tag == 2) lmax = lmin < 0 ? s : (int32_t)u;
      else if (tag == 7) size = (int)u;
      else if (tag == 8) { id = (int)u & 15; h->ids = 1; }
      else if (tag == 9) count = (int)u;
    } else if (type == 2) { /* local */
      if (tag == 0 && nu < (int)(sizeof usages / sizeof usages[0])) usages[nu++] = (uint16_t)(n == 4 ? u & 0xFFFF : u);
      else if (tag == 1) umin = (int)u;
      else if (tag == 2) umax = (int)u;
    } else if (type == 0) { /* main */
      if (tag == 8) { /* input: count fields, size bits each */
        int c, constant = u & 1;
        for (c = 0; c < count; c++) {
          int usage = umin >= 0 ? (umin + c <= umax ? umin + c : -1) : c < nu ? usages[c] : nu ? usages[nu - 1] : -1;
          rinc_HidField fd; fd.at = at[id]; fd.size = (uint8_t)size; fd.id = (uint8_t)id; fd.min = lmin; fd.max = lmax;
          if (!constant && size > 0 && size <= 16) {
            if (page == 9 && usage == 1 && size == 1 && !h->bCount) { h->bAt = at[id]; h->bId = (uint8_t)id; h->bCount = (uint8_t)(count - c < rinc_HID_BUTTONS ? count - c : rinc_HID_BUTTONS); found |= 1; }
            else if (page == 1 && usage == 0x39 && !h->f[rinc_HID_HAT].size) h->f[rinc_HID_HAT] = fd;
            else if (page == 1 && usage >= 0x30 && usage <= 0x35 && axes < rinc_HID_AXES) { /* (X Z Rx across, Y Rz Ry up and down) */
              if (usage == 0x31 || usage == 0x34 || usage == 0x35) fd.id |= 16;
              h->f[axes++] = fd; found |= 2;
            }
          }
          at[id] = (uint16_t)(at[id] + size);
        }
      }
      nu = 0; umin = umax = -1;
    }
  }
  return found != 0;
}
static int32_t rinc_hidValue(const rinc_HidField *f, const uint8_t *r, uint16_t len) {
  uint32_t v = 0; int k;
  for (k = 0; k < f->size; k++) {
    int bit = f->at + k;
    if (bit / 8 < len && (r[bit / 8] >> (bit % 8) & 1)) v |= 1u << k;
  }
  if (f->min < 0 && f->size < 32 && (v >> (f->size - 1) & 1)) return (int32_t)(v | ~0u << f->size);
  return (int32_t)v;
}
/* an axis from its range to -32767 to 32767 */
static int16_t rinc_hidAxis(const rinc_HidField *f, const uint8_t *r, uint16_t len) {
  int32_t v = rinc_hidValue(f, r, len), lo = f->min, hi = f->max;
  if (hi <= lo) { lo = 0; hi = (1 << f->size) - 1; }
  if (v < lo) v = lo;
  if (v > hi) v = hi;
  return (int16_t)(((int64_t)(v - lo) * 65534) / (hi - lo) - 32767);
}
int rinc_hidPadMount(uint8_t dev, uint8_t instance, const uint8_t *desc, uint16_t len, uint16_t vid, uint16_t pid) {
  rinc_HidPad h; int k, slot = -1; unsigned i;
  if (!rinc_hidParse(&h, desc, len)) return 0;
  for (k = 0; k < rinc_PADS && slot < 0; k++) if (!rinc_pads[k].kind) slot = k;
  if (slot < 0) return 0;
  h.dev = dev; h.instance = instance; h.map = rinc_hidUsual;
  for (i = 0; i < sizeof rinc_hidKnown / sizeof rinc_hidKnown[0]; i++) if (rinc_hidKnown[i].vid == vid && rinc_hidKnown[i].pid == pid) h.map = rinc_hidKnown[i].map;
  memset(&rinc_pads[slot], 0, sizeof rinc_pads[slot]);
  memcpy(rinc_hid(slot), &h, sizeof h);
  rinc_pads[slot].kind = rinc_PadKind_hid; rinc_pads[slot].dev = dev; rinc_pads[slot].itf = instance;
  rinc_padCount++;
  { /* (what it was read as: for a controller new to it) */
    rinc_NOTE("[usb] %u: player %u, %u buttons", dev, (unsigned)slot, h.bCount);
    { unsigned n = 0; for (i = 0; i < rinc_HID_AXES; i++) n += h.f[i].size != 0;
      rinc_NOTE(", %u axes, hat %u\r\n", n, h.f[rinc_HID_HAT].size, 0); } }
  return 1;
}
static int rinc_hidSlot(uint8_t dev, uint8_t instance) {
  int k;
  for (k = 0; k < rinc_PADS; k++) if (rinc_pads[k].kind == rinc_PadKind_hid && rinc_hid(k)->dev == dev && rinc_hid(k)->instance == instance) return k;
  return -1;
}
int rinc_hidPadReport(uint8_t dev, uint8_t instance, const uint8_t *r, uint16_t len) {
  int k = rinc_hidSlot(dev, instance), i, id = 0; rinc_HidPad *h; rinc_Pad *p; uint16_t b = 0;
  if (k < 0) return 0;
  h = rinc_hid(k); p = &rinc_pads[k];
  if (h->ids) { if (!len) return 1; id = r[0] & 15; r++; len--; }
  for (i = 0; i < rinc_HID_BUTTONS; i++)
    if (i < h->bCount && h->bId == id && (h->bAt + i) / 8 < len && (r[(h->bAt + i) / 8] >> ((h->bAt + i) % 8) & 1)) b |= h->map[i];
  if (h->f[rinc_HID_HAT].size && (h->f[rinc_HID_HAT].id & 15) == id) { /* (0 up, then clockwise in eighths; outside: none) */
    int v = rinc_hidValue(&h->f[rinc_HID_HAT], r, len) - h->f[rinc_HID_HAT].min;
    static const uint8_t dirs[8] = {4, 4 | 2, 2, 2 | 8, 8, 8 | 1, 1, 1 | 4}; /* (rinc_Button_up 4, right 2, down 8, left 1) */
    if (v >= 0 && v < 8) b |= dirs[v];
  }
  { /* the axes: one that rested far from the middle when the first report came isn't one (a SNES pad has
       such, its d-pad on others). With a hat, the first across and up-down are the left stick, the next
       the right; with none, they're the d-pad (as a stick too, a SNES pad's would move the pointer) */
    int n[2] = {0, 0}, hat = h->f[rinc_HID_HAT].size != 0;
    memset(p->axes, 0, 4 * sizeof p->axes[0]);
    for (i = 0; i < rinc_HID_AXES; i++) {
      const rinc_HidField *f = &h->f[i]; int16_t v; int down = f->id >> 4 & 1;
      if (!f->size || (f->id & 15) != id || (h->still >> i & 1)) continue;
      v = rinc_hidAxis(f, r, len);
      if (!h->rested && (v < -16000 || v > 16000)) { h->still |= (uint8_t)(1 << i); continue; }
      if (hat) { if (n[down] < 2) p->axes[n[down]++ * 2 + down] = v; }
      else b |= down ? (v < -16000 ? rinc_Button_up : 0) | (v > 16000 ? rinc_Button_down : 0) : (v < -16000 ? rinc_Button_left : 0) | (v > 16000 ? rinc_Button_right : 0);
    }
    h->rested = 1;
  }
  rinc_pressesAt(p->buttons, b, k, (double)time_us_64() / 1e6); /* (each newly pressed, as the report came: pc.pressTime) */
  if (b != p->buttons) rinc_inputCount++; /* (rinc_inputPoll's) */
  p->buttons = b;
  return 1;
}
void rinc_hidPadGone(uint8_t dev, uint8_t instance) {
  int k = rinc_hidSlot(dev, instance);
  if (k >= 0) { rinc_pads[k].kind = rinc_PadKind_none; rinc_padCount--; }
}

/* the class driver */
static bool rinc_padInit(void) { memset(rinc_pads, 0, sizeof rinc_pads); return true; }
static bool rinc_padDeinit(void) { return true; }
static bool rinc_padOpen(uint8_t rhport, uint8_t dev, tusb_desc_interface_t const *itf, uint16_t max_len) {
  const uint8_t *d = (const uint8_t *)itf, *end = d + max_len; rinc_Pad *p = 0; int k, kind = rinc_PadKind_none, eps = 0;
  (void)rhport;
  if (itf->bInterfaceClass == 0xFF && itf->bInterfaceSubClass == 0x5D && itf->bInterfaceProtocol == 0x01) kind = rinc_PadKind_x360;
  if (itf->bInterfaceClass == 0xFF && itf->bInterfaceSubClass == 0x47 && itf->bInterfaceProtocol == 0xD0) kind = rinc_PadKind_xone;
  rinc_NOTE("[usb] device %u: interface class %02x subclass %02x", dev, itf->bInterfaceClass, itf->bInterfaceSubClass);
  rinc_NOTE(" protocol %02x\r\n", itf->bInterfaceProtocol, 0, 0);
  if (kind == rinc_PadKind_none || itf->bNumEndpoints < 1) return false;
  if (kind == rinc_PadKind_xone && rinc_find(dev, 0)) return false; /* (a One's other interfaces: audio and such) */
  for (k = 0; k < rinc_PADS && !p; k++) if (!rinc_pads[k].kind) p = &rinc_pads[k];
  if (!p) return false;
  memset(p, 0, sizeof *p);
  for (d = tu_desc_next(d); d < end && eps < itf->bNumEndpoints; d = tu_desc_next(d)) {
    if (tu_desc_type(d) == TUSB_DESC_INTERFACE) break;
    if (tu_desc_type(d) == TUSB_DESC_ENDPOINT) {
      const tusb_desc_endpoint_t *ep = (const tusb_desc_endpoint_t *)(const void *)d;
      if (ep->bmAttributes.xfer != TUSB_XFER_INTERRUPT || !tuh_edpt_open(dev, ep)) continue;
      if (tu_edpt_dir(ep->bEndpointAddress) == TUSB_DIR_IN) { p->ep_in = ep->bEndpointAddress; p->in_size = tu_edpt_packet_size(ep); }
      else p->ep_out = ep->bEndpointAddress;
      eps++;
    }
  }
  if (!p->ep_in) return false;
  if (p->in_size > sizeof p->in) p->in_size = sizeof p->in;
  p->dev = dev; p->itf = itf->bInterfaceNumber; p->kind = (uint8_t)kind;
  rinc_NOTE(kind == rinc_PadKind_x360 ? "[usb] device %u: an Xbox 360 controller\r\n" : "[usb] device %u: an Xbox One controller\r\n", dev, 0, 0);
  return true;
}
static bool rinc_padSetConfig(uint8_t dev, uint8_t itf) {
  rinc_Pad *p = rinc_find(dev, 0);
  if (p && p->itf == itf) {
    if (p->kind == rinc_PadKind_x360) { const uint8_t led[] = {0x01, 0x03, (uint8_t)(0x06 + (p - rinc_pads))}; rinc_send(p, led, sizeof led); } /* (the ring: its player's, 1 to 4) */
    rinc_receive(p);
    rinc_padCount++;
    rinc_NOTE("[usb] device %u: player %u\r\n", dev, (unsigned)(p - rinc_pads), 0);
  } else rinc_NOTE("[usb] device %u: configured, interface %u not a pad's\r\n", dev, itf, 0);
  usbh_driver_set_config_complete(dev, itf);
  return true;
}
static bool rinc_padXfer(uint8_t dev, uint8_t ep, xfer_result_t result, uint32_t n) {
  rinc_Pad *p = rinc_find(dev, ep);
  if (!p) return false;
  if (ep == p->ep_in) {
    if (result == XFER_RESULT_SUCCESS) rinc_input(p, p->in, n);
    rinc_receive(p);
  }
  return true;
}
static void rinc_padClose(uint8_t dev) {
  int k;
  for (k = 0; k < rinc_PADS; k++)
    if (rinc_pads[k].kind && rinc_pads[k].kind != rinc_PadKind_hid && rinc_pads[k].dev == dev) {
      rinc_pads[k].kind = rinc_PadKind_none; rinc_padCount--;
      rinc_NOTE("[usb] device %u: gone (player %u)\r\n", dev, (unsigned)k, 0);
    }
}
static const usbh_class_driver_t rinc_driver = {
  .name = "XBOX", .init = rinc_padInit, .deinit = rinc_padDeinit, .open = rinc_padOpen, .set_config = rinc_padSetConfig,
  .xfer_cb = rinc_padXfer, .close = rinc_padClose};
usbh_class_driver_t const *usbh_app_driver_get_cb(uint8_t *count) { *count = 1; return &rinc_driver; }

/* once set up: a One needs telling to start (after the 360's LED message, nothing else waits) */
void rinc_padTask(void) {
  int k;
  for (k = 0; k < rinc_PADS; k++) {
    rinc_Pad *p = &rinc_pads[k];
    if (p->kind == rinc_PadKind_xone && p->seq == 0 && p->ep_out && !usbh_edpt_busy(p->dev, p->ep_out)) {
      const uint8_t powerOn[] = {0x05, 0x20, 0x00, 0x01, 0x00};
      if (rinc_send(p, powerOn, sizeof powerOn)) p->seq = 1;
    }
  }
}

/* each slot a player's (a controller keeps its slot while it's plugged in): the first, player 0's, with
   the keyboard's (rinc_padButtons, rinc_axes), the others rinc_playerButtons and rinc_playerAxes. The
   Xbox button, any controller's */
void rinc_padRead(void) {
  int k;
  rinc_padButtons = 0; rinc_padGuide = 0; rinc_padsOn = 0;
  memset(rinc_axes, 0, sizeof rinc_axes); memset(rinc_playerButtons, 0, sizeof rinc_playerButtons); memset(rinc_playerAxes, 0, sizeof rinc_playerAxes);
  for (k = 0; k < rinc_PADS && k < rinc_PLAYERS; k++) {
    const rinc_Pad *p = &rinc_pads[k];
    if (!p->kind) continue;
    rinc_padsOn |= (uint8_t)(1 << k);
    rinc_padGuide |= p->guide;
    if (k == 0) { rinc_padButtons = p->buttons; memcpy(rinc_axes, p->axes, sizeof rinc_axes); }
    else { rinc_playerButtons[k] = p->buttons; memcpy(rinc_playerAxes[k], p->axes, sizeof rinc_playerAxes[k]); }
  }
}
